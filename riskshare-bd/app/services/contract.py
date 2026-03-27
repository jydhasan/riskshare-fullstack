"""
RiskShare BD — Contract Service
চুক্তি পরিচালনা: তৈরি, ডেলিভারি, ডিফল্ট, সময় বৃদ্ধি
"""

from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models import (
    Bid, BidStatus, Listing, ListingStatus,
    Contract, ContractStatus, TimeExtension, ExtensionStatus,
    PlatformFee
)
from app.services import wallet as wallet_svc
from app.config import settings


def create_contract_from_bid(db: Session, bid: Bid) -> Contract:
    """
    বিড গ্রহণ করলে চুক্তি তৈরি হয়।
    - listing কে BID_LOCKED করুন
    - প্ল্যাটফর্ম ফি হিসাব করুন
    - ডেলিভারির সময়সীমা নির্ধারণ করুন
    """
    listing = bid.listing
    extra_days = bid.requested_extra_days or 0
    total_days = listing.delivery_days + extra_days
    deadline = datetime.utcnow() + timedelta(days=total_days)

    platform_fee = round(
        (bid.bid_price / 1000) * settings.PLATFORM_FEE_PER_THOUSAND, 2
    )

    contract = Contract(
        listing_id=listing.id,
        bid_id=bid.id,
        seller_id=listing.seller_id,
        buyer_id=bid.buyer_id,
        agreed_price=bid.bid_price,
        seller_security=listing.security_amount,
        buyer_security=bid.security_amount,
        platform_fee=platform_fee,
        delivery_deadline=deadline,
        status=ContractStatus.ACTIVE,
    )
    db.add(contract)

    # listing বন্ধ করুন
    listing.status = ListingStatus.BID_LOCKED

    # অন্য সব pending bid প্রত্যাখ্যান করুন এবং জামানত ফেরত দিন
    other_bids = (
        db.query(Bid)
        .filter(Bid.listing_id == listing.id, Bid.id != bid.id, Bid.status == BidStatus.PENDING)
        .all()
    )
    for other_bid in other_bids:
        other_bid.status = BidStatus.REJECTED
        other_bid.resolved_at = datetime.utcnow()
        other_bid.seller_note = "অন্য বিড গৃহীত হয়েছে"
        wallet_svc.release_security(
            db, other_bid.buyer_id, other_bid.security_amount,
            "বিড প্রত্যাখ্যান — অন্য বিড গৃহীত হয়েছে", ref_bid_id=other_bid.id
        )

    db.commit()
    db.refresh(contract)
    return contract


def confirm_delivery(db: Session, contract_id: int, buyer_id: int) -> Contract:
    """
    ক্রেতা ডেলিভারি নিশ্চিত করলে:
    - উভয় জামানত মুক্ত করুন
    - প্ল্যাটফর্ম ফি কাটুন
    - চুক্তি DELIVERED করুন
    """
    contract = _get_active_contract(db, contract_id)

    if contract.buyer_id != buyer_id:
        raise HTTPException(status_code=403, detail="শুধুমাত্র ক্রেতা নিশ্চিত করতে পারবেন")

    now = datetime.utcnow()

    # বিক্রেতার জামানত মুক্ত
    wallet_svc.release_security(
        db, contract.seller_id, contract.seller_security,
        "ডেলিভারি সম্পন্ন — বিক্রেতার জামানত মুক্ত", ref_contract_id=contract.id
    )

    # ক্রেতার জামানত মুক্ত
    wallet_svc.release_security(
        db, contract.buyer_id, contract.buyer_security,
        "ডেলিভারি সম্পন্ন — ক্রেতার জামানত মুক্ত", ref_contract_id=contract.id
    )

    # প্ল্যাটফর্ম ফি কাটুন
    fee = wallet_svc.charge_platform_fee(
        db, contract.seller_id, contract.agreed_price, ref_contract_id=contract.id
    )

    # রেকর্ড
    platform_fee_record = PlatformFee(
        contract_id=contract.id,
        amount=fee,
        transaction_value=contract.agreed_price,
    )
    db.add(platform_fee_record)

    contract.status = ContractStatus.DELIVERED
    contract.delivered_at = now
    contract.listing.status = ListingStatus.COMPLETED

    db.commit()
    db.refresh(contract)
    return contract


def handle_seller_default(db: Session, contract: Contract):
    """
    বিক্রেতা সময়মতো ডেলিভারি দেয়নি:
    বিক্রেতার জামানত → ক্রেতার কাছে
    ক্রেতার জামানত মুক্ত
    """
    wallet_svc.forfeit_security(
        db,
        from_user_id=contract.seller_id,
        to_user_id=contract.buyer_id,
        amount=contract.seller_security,
        description="বিক্রেতা সময়মতো ডেলিভারি দেননি",
        ref_contract_id=contract.id,
    )
    wallet_svc.release_security(
        db, contract.buyer_id, contract.buyer_security,
        "ডেলিভারি ব্যর্থ — ক্রেতার জামানত মুক্ত", ref_contract_id=contract.id
    )
    contract.status = ContractStatus.SELLER_DEFAULT
    contract.defaulted_at = datetime.utcnow()
    contract.listing.status = ListingStatus.EXPIRED
    db.commit()


def handle_buyer_default(db: Session, contract: Contract):
    """
    ক্রেতা সময়মতো পণ্য নেয়নি:
    ক্রেতার জামানত → বিক্রেতার কাছে
    বিক্রেতার জামানত মুক্ত
    """
    wallet_svc.forfeit_security(
        db,
        from_user_id=contract.buyer_id,
        to_user_id=contract.seller_id,
        amount=contract.buyer_security,
        description="ক্রেতা সময়মতো পণ্য নেননি",
        ref_contract_id=contract.id,
    )
    wallet_svc.release_security(
        db, contract.seller_id, contract.seller_security,
        "ক্রেতা ডিফল্ট — বিক্রেতার জামানত মুক্ত", ref_contract_id=contract.id
    )
    contract.status = ContractStatus.BUYER_DEFAULT
    contract.defaulted_at = datetime.utcnow()
    contract.listing.status = ListingStatus.EXPIRED
    db.commit()


def request_extension(
    db: Session, contract_id: int, requester_id: int, extra_days: int, reason: str
) -> TimeExtension:
    """ডেলিভারি সময় বাড়ানোর অনুরোধ"""
    contract = _get_active_contract(db, contract_id)

    if requester_id not in (contract.seller_id, contract.buyer_id):
        raise HTTPException(status_code=403, detail="শুধুমাত্র চুক্তির পক্ষগণ অনুরোধ করতে পারবেন")

    # আগে কোনো pending extension আছে কিনা চেক করুন
    pending = (
        db.query(TimeExtension)
        .filter(
            TimeExtension.contract_id == contract_id,
            TimeExtension.status == ExtensionStatus.PENDING
        )
        .first()
    )
    if pending:
        raise HTTPException(status_code=400, detail="ইতিমধ্যে একটি সময় বৃদ্ধির অনুরোধ বিচারাধীন আছে")

    ext = TimeExtension(
        contract_id=contract_id,
        requested_by_id=requester_id,
        extra_days=extra_days,
        reason=reason,
    )
    db.add(ext)
    db.commit()
    db.refresh(ext)
    return ext


def resolve_extension(
    db: Session, extension_id: int, responder_id: int, action: str
) -> TimeExtension:
    """
    সময় বৃদ্ধির অনুরোধে সাড়া দিন।
    - approve: deadline বাড়ুন
    - reject: যদি ক্রেতার অনুরোধ ছিল এবং বিক্রেতা reject করেছেন → ক্রেতাকে ডেলিভারি নিতে হবে
    """
    ext = db.query(TimeExtension).filter(TimeExtension.id == extension_id).first()
    if not ext:
        raise HTTPException(status_code=404, detail="অনুরোধ পাওয়া যায়নি")

    if ext.status != ExtensionStatus.PENDING:
        raise HTTPException(status_code=400, detail="এই অনুরোধ ইতিমধ্যে সমাধান হয়েছে")

    contract = ext.contract
    # অপর পক্ষকে সিদ্ধান্ত নিতে হবে
    other_party = (
        contract.seller_id if ext.requested_by_id == contract.buyer_id
        else contract.buyer_id
    )
    if responder_id != other_party:
        raise HTTPException(status_code=403, detail="শুধুমাত্র অপর পক্ষ সিদ্ধান্ত নিতে পারবেন")

    now = datetime.utcnow()
    ext.responded_at = now

    if action == "approve":
        ext.status = ExtensionStatus.APPROVED
        new_dl = contract.delivery_deadline + timedelta(days=ext.extra_days)
        ext.new_deadline = new_dl
        contract.delivery_deadline = new_dl
    else:
        ext.status = ExtensionStatus.REJECTED
        # reject হলে: যদি বিক্রেতা ক্রেতার অনুরোধ reject করেছে,
        # ক্রেতাকে এখন ডেলিভারি নিতে হবে (deadline বাড়বে না)
        # deadline পার হলে scheduler handle করবে

    db.commit()
    db.refresh(ext)
    return ext


# ─── Helper ───

def _get_active_contract(db: Session, contract_id: int) -> Contract:
    contract = db.query(Contract).filter(Contract.id == contract_id).first()
    if not contract:
        raise HTTPException(status_code=404, detail="চুক্তি পাওয়া যায়নি")
    if contract.status != ContractStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="এই চুক্তি আর সক্রিয় নয়")
    return contract

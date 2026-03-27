"""
RiskShare BD — Bids Router
বিড তৈরি, গ্রহণ, প্রত্যাখ্যান
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from datetime import datetime
from typing import List
from app.database import get_db
from app.models import (
    Bid, BidStatus, Listing, ListingStatus, User, UserType
)
from app.schemas import BidCreate, BidOut, BidResolve
from app.services.auth import get_approved_user
from app.services import wallet as wallet_svc
from app.services.contract import create_contract_from_bid

router = APIRouter(prefix="/api/bids", tags=["Bids"])


@router.get("/my-sent", response_model=List[BidOut])
def my_sent_bids(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """আমার করা বিড"""
    return (
        db.query(Bid)
        .filter(Bid.buyer_id == current_user.id)
        .order_by(Bid.created_at.desc())
        .all()
    )


@router.get("/my-received", response_model=List[BidOut])
def my_received_bids(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """আমার পণ্যে পাওয়া বিড"""
    seller_listing_ids = [
        l.id for l in db.query(Listing.id).filter(Listing.seller_id == current_user.id)
    ]
    return (
        db.query(Bid)
        .options(joinedload(Bid.buyer))
        .filter(Bid.listing_id.in_(seller_listing_ids))
        .order_by(Bid.created_at.desc())
        .all()
    )


@router.get("/listing/{listing_id}", response_model=List[BidOut])
def listing_bids(
    listing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """একটি লিস্টিংয়ের সব বিড — শুধুমাত্র বিক্রেতা দেখতে পারবেন"""
    listing = db.query(Listing).filter(Listing.id == listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="পণ্য অফার পাওয়া যায়নি")
    if listing.seller_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="শুধুমাত্র বিক্রেতা দেখতে পারবেন")
    return db.query(Bid).filter(Bid.listing_id == listing_id).all()


@router.post("/", response_model=BidOut, status_code=201)
def place_bid(
    data: BidCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """ক্রেতা বিড করুন"""

    # শুধুমাত্র buyer/both
    if current_user.user_type == UserType.SELLER:
        raise HTTPException(status_code=403, detail="শুধুমাত্র ক্রেতারা বিড করতে পারবেন")

    listing = db.query(Listing).filter(Listing.id == data.listing_id).first()
    if not listing:
        raise HTTPException(status_code=404, detail="পণ্য অফার পাওয়া যায়নি")

    # নিজের listing-এ বিড করা যাবে না
    if listing.seller_id == current_user.id:
        raise HTTPException(status_code=400, detail="নিজের পণ্যে বিড করা যাবে না")

    # শুধুমাত্র নিজের জেলার মধ্যে
    if listing.seller.zone_id != current_user.zone_id:
        raise HTTPException(
            status_code=403,
            detail="আপনি শুধুমাত্র আপনার নিজের জেলার মধ্যে লেনদেন করতে পারবেন"
        )

    if listing.status != ListingStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="এই পণ্যে বর্তমানে বিড করা যাচ্ছে না")

    # একই ব্যবহারকারী একই listing-এ দুটো pending bid করতে পারবেন না
    existing = db.query(Bid).filter(
        Bid.listing_id == data.listing_id,
        Bid.buyer_id == current_user.id,
        Bid.status == BidStatus.PENDING,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="আপনার ইতিমধ্যে একটি বিড বিবেচনাধীন আছে")

    security = wallet_svc.calculate_security(data.bid_price)
    wallet_svc.lock_security(
        db, current_user.id, security,
        f"বিড জামানত: Listing #{data.listing_id}",
        ref_bid_id=None,
    )

    bid = Bid(
        listing_id=data.listing_id,
        buyer_id=current_user.id,
        bid_price=data.bid_price,
        security_amount=security,
        requested_extra_days=data.requested_extra_days or 0,
        note=data.note,
        status=BidStatus.PENDING,
    )
    db.add(bid)
    db.commit()
    db.refresh(bid)
    return bid


@router.patch("/{bid_id}/resolve", response_model=BidOut)
def resolve_bid(
    bid_id: int,
    data: BidResolve,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """
    বিক্রেতা বিডের সিদ্ধান্ত নিন:
    - accept: চুক্তি তৈরি হবে
    - reject: ক্রেতার জামানত ফেরত
    - counter: পাল্টা মূল্য পাঠানো হবে
    """
    bid = db.query(Bid).options(joinedload(Bid.listing)).filter(Bid.id == bid_id).first()
    if not bid:
        raise HTTPException(status_code=404, detail="বিড পাওয়া যায়নি")
    if bid.listing.seller_id != current_user.id:
        raise HTTPException(status_code=403, detail="শুধুমাত্র বিক্রেতা সিদ্ধান্ত নিতে পারবেন")
    if bid.status != BidStatus.PENDING:
        raise HTTPException(status_code=400, detail="এই বিড ইতিমধ্যে সমাধান হয়েছে")

    now = datetime.utcnow()

    if data.action == "accept":
        bid.status = BidStatus.ACCEPTED
        bid.resolved_at = now
        bid.seller_note = data.seller_note
        create_contract_from_bid(db, bid)

    elif data.action == "reject":
        bid.status = BidStatus.REJECTED
        bid.resolved_at = now
        bid.seller_note = data.seller_note
        # জামানত ফেরত দিন
        wallet_svc.release_security(
            db, bid.buyer_id, bid.security_amount,
            "বিড প্রত্যাখ্যাত — জামানত মুক্ত", ref_bid_id=bid.id
        )
        db.commit()

    elif data.action == "counter":
        bid.status = BidStatus.COUNTERED
        bid.counter_price = data.counter_price
        bid.seller_note = data.seller_note
        bid.resolved_at = now
        # counter হলে ক্রেতার জামানত মুক্ত করুন
        wallet_svc.release_security(
            db, bid.buyer_id, bid.security_amount,
            "পাল্টা অফার — আগের জামানত মুক্ত", ref_bid_id=bid.id
        )
        db.commit()

    else:
        raise HTTPException(status_code=400, detail="অবৈধ পদক্ষেপ। accept/reject/counter ব্যবহার করুন")

    db.refresh(bid)
    return bid

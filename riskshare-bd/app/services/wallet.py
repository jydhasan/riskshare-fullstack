"""
RiskShare BD — Wallet Service
সকল আর্থিক লেনদেন এখানে পরিচালিত হয়
"""

from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.models import Wallet, WalletTransaction, TxnType, User
from app.config import settings


def get_or_create_wallet(db: Session, user_id: int) -> Wallet:
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if not wallet:
        wallet = Wallet(user_id=user_id, balance=0.0, locked_balance=0.0)
        db.add(wallet)
        db.commit()
        db.refresh(wallet)
    return wallet


def _record_txn(
    db: Session,
    wallet: Wallet,
    txn_type: TxnType,
    amount: float,
    description: str,
    ref_listing_id=None,
    ref_bid_id=None,
    ref_contract_id=None,
):
    txn = WalletTransaction(
        wallet_id=wallet.id,
        txn_type=txn_type,
        amount=amount,
        balance_after=wallet.balance,
        description=description,
        ref_listing_id=ref_listing_id,
        ref_bid_id=ref_bid_id,
        ref_contract_id=ref_contract_id,
    )
    db.add(txn)


def deposit(db: Session, user_id: int, amount: float) -> Wallet:
    """ওয়ালেটে টাকা জমা করুন"""
    wallet = get_or_create_wallet(db, user_id)
    wallet.balance += amount
    wallet.total_deposited += amount
    _record_txn(db, wallet, TxnType.DEPOSIT, amount, f"৳{amount:.0f} জমা হয়েছে")
    db.commit()
    db.refresh(wallet)
    return wallet


def withdraw(db: Session, user_id: int, amount: float) -> Wallet:
    """ওয়ালেট থেকে টাকা উত্তোলন করুন"""
    wallet = get_or_create_wallet(db, user_id)
    available = wallet.balance - wallet.locked_balance
    if available < amount:
        raise HTTPException(
            status_code=400,
            detail=f"অপর্যাপ্ত ব্যালেন্স। উপলব্ধ: ৳{available:.0f}"
        )
    wallet.balance -= amount
    wallet.total_withdrawn += amount
    _record_txn(db, wallet, TxnType.WITHDRAWAL, amount, f"৳{amount:.0f} উত্তোলন")
    db.commit()
    db.refresh(wallet)
    return wallet


def lock_security(
    db: Session,
    user_id: int,
    amount: float,
    description: str,
    ref_listing_id=None,
    ref_bid_id=None,
) -> Wallet:
    """জামানত লক করুন (listing বা bid তৈরিতে)"""
    wallet = get_or_create_wallet(db, user_id)
    available = wallet.balance - wallet.locked_balance
    if available < amount:
        raise HTTPException(
            status_code=400,
            detail=f"জামানতের জন্য অপর্যাপ্ত ব্যালেন্স। প্রয়োজন: ৳{amount:.0f}, উপলব্ধ: ৳{available:.0f}"
        )
    wallet.locked_balance += amount
    _record_txn(
        db, wallet, TxnType.SECURITY_LOCK, amount, description,
        ref_listing_id=ref_listing_id, ref_bid_id=ref_bid_id
    )
    db.commit()
    db.refresh(wallet)
    return wallet


def release_security(
    db: Session,
    user_id: int,
    amount: float,
    description: str,
    ref_bid_id=None,
    ref_contract_id=None,
) -> Wallet:
    """জামানত মুক্ত করুন (bid reject হলে ফেরত)"""
    wallet = get_or_create_wallet(db, user_id)
    wallet.locked_balance = max(0.0, wallet.locked_balance - amount)
    _record_txn(
        db, wallet, TxnType.SECURITY_RELEASE, amount, description,
        ref_bid_id=ref_bid_id, ref_contract_id=ref_contract_id
    )
    db.commit()
    db.refresh(wallet)
    return wallet


def forfeit_security(
    db: Session,
    from_user_id: int,
    to_user_id: int,
    amount: float,
    description: str,
    ref_contract_id=None,
):
    """
    জামানত বাজেয়াপ্ত করুন এবং অন্য পক্ষকে দিন।
    যেমন: বিক্রেতা ডেলিভারি না দিলে → বিক্রেতার জামানত ক্রেতার কাছে যাবে
    """
    from_wallet = get_or_create_wallet(db, from_user_id)
    to_wallet = get_or_create_wallet(db, to_user_id)

    # from_user: locked থেকে কাটুন
    from_wallet.locked_balance = max(0.0, from_wallet.locked_balance - amount)
    from_wallet.balance = max(0.0, from_wallet.balance - amount)
    _record_txn(
        db, from_wallet, TxnType.SECURITY_FORFEITED, amount,
        f"জামানত বাজেয়াপ্ত: {description}", ref_contract_id=ref_contract_id
    )

    # to_user: ব্যালেন্সে যোগ করুন
    to_wallet.balance += amount
    _record_txn(
        db, to_wallet, TxnType.SECURITY_RELEASE, amount,
        f"জামানত প্রাপ্তি: {description}", ref_contract_id=ref_contract_id
    )

    db.commit()


def charge_platform_fee(
    db: Session,
    seller_id: int,
    transaction_amount: float,
    ref_contract_id=None,
) -> float:
    """
    প্ল্যাটফর্ম ফি কাটুন: ১ টাকা প্রতি ১০০০ টাকায়
    """
    fee = (transaction_amount / 1000) * settings.PLATFORM_FEE_PER_THOUSAND
    fee = round(fee, 2)
    if fee <= 0:
        return 0.0

    wallet = get_or_create_wallet(db, seller_id)
    # ফি কাটতে যথেষ্ট ব্যালেন্স না থাকলেও কাটুন (নেতিবাচক না হলে)
    wallet.balance = max(0.0, wallet.balance - fee)
    _record_txn(
        db, wallet, TxnType.PLATFORM_FEE, fee,
        f"প্ল্যাটফর্ম ফি (৳{transaction_amount:.0f} × ১/১০০০)",
        ref_contract_id=ref_contract_id
    )
    db.commit()
    return fee


def calculate_security(price: float) -> float:
    """মূল্যের ১% জামানত"""
    return round(price * settings.SECURITY_DEPOSIT_PERCENT / 100, 2)

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import User, WalletTransaction
from app.schemas import WalletOut, DepositRequest, WithdrawRequest, TxnOut
from app.services.auth import get_approved_user
from app.services import wallet as wallet_svc

router = APIRouter(prefix="/api/wallet", tags=["Wallet"])


@router.get("/", response_model=WalletOut)
def get_wallet(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    return wallet_svc.get_or_create_wallet(db, current_user.id)


@router.post("/deposit", response_model=WalletOut)
def deposit(
    data: DepositRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """ওয়ালেটে টাকা জমা করুন"""
    return wallet_svc.deposit(db, current_user.id, data.amount)


@router.post("/withdraw", response_model=WalletOut)
def withdraw(
    data: WithdrawRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """ওয়ালেট থেকে টাকা উত্তোলন করুন"""
    return wallet_svc.withdraw(db, current_user.id, data.amount)


@router.get("/transactions", response_model=List[TxnOut])
def get_transactions(
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """লেনদেনের ইতিহাস"""
    wallet = wallet_svc.get_or_create_wallet(db, current_user.id)
    return (
        db.query(WalletTransaction)
        .filter(WalletTransaction.wallet_id == wallet.id)
        .order_by(WalletTransaction.created_at.desc())
        .limit(limit)
        .all()
    )

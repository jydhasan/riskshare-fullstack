from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from app.database import get_db
from app.models import User, Wallet, AccountStatus, UserType
from app.schemas import UserRegister, UserOut, Token, LoginRequest
from app.services.auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: UserRegister, db: Session = Depends(get_db)):
    """নতুন ব্যবহারকারী নিবন্ধন — অ্যাডমিন অনুমোদনের অপেক্ষায় থাকবে"""

    # জেলা যাচাই
    from app.models import Zone, Market
    zone = db.query(Zone).filter(Zone.id == data.zone_id, Zone.is_active == True).first()
    if not zone:
        raise HTTPException(status_code=400, detail="নির্বাচিত জেলায় সেবা চালু নেই")

    market = db.query(Market).filter(
        Market.id == data.market_id,
        Market.zone_id == data.zone_id,
        Market.is_active == True
    ).first()
    if not market:
        raise HTTPException(status_code=400, detail="নির্বাচিত মার্কেট পাওয়া যায়নি")

    # ডুপ্লিকেট চেক
    if db.query(User).filter(User.mobile == data.mobile).first():
        raise HTTPException(status_code=400, detail="এই মোবাইল নম্বর দিয়ে ইতিমধ্যে নিবন্ধন করা হয়েছে")

    if data.email and db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="এই ইমেইল দিয়ে ইতিমধ্যে নিবন্ধন করা হয়েছে")

    user = User(
        zone_id=data.zone_id,
        market_id=data.market_id,
        full_name=data.full_name,
        mobile=data.mobile,
        email=data.email,
        hashed_password=hash_password(data.password),
        user_type=data.user_type,
        nid_number=data.nid_number,
        trade_license=data.trade_license,
        tin_number=data.tin_number,
        business_address=data.business_address,
        status=AccountStatus.PENDING,
    )
    db.add(user)
    db.flush()

    # ওয়ালেট তৈরি করুন
    wallet = Wallet(user_id=user.id, balance=0.0, locked_balance=0.0)
    db.add(wallet)

    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    """লগইন করুন — JWT টোকেন পাবেন"""
    user = db.query(User).filter(User.mobile == data.mobile).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="মোবাইল নম্বর বা পাসওয়ার্ড ভুল")

    if user.status == AccountStatus.PENDING:
        raise HTTPException(
            status_code=403,
            detail="আপনার অ্যাকাউন্ট এখনও অনুমোদিত হয়নি। ৩ কার্যদিবস অপেক্ষা করুন।"
        )
    if user.status == AccountStatus.REJECTED:
        raise HTTPException(status_code=403, detail="আপনার আবেদন বাতিল হয়েছে।")
    if user.status == AccountStatus.SUSPENDED:
        raise HTTPException(status_code=403, detail="আপনার অ্যাকাউন্ট স্থগিত করা হয়েছে।")

    token = create_access_token({"sub": str(user.id)})
    return Token(
        access_token=token,
        user_id=user.id,
        user_type=user.user_type,
        is_admin=user.is_admin,
    )

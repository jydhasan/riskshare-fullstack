"""
RiskShare BD — Admin Router
অ্যাডমিন কার্যক্রম: অনুমোদন, জেলা, মার্কেট, পণ্য ব্যবস্থাপনা
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, date
from typing import List
from app.database import get_db
from app.models import (
    User, Zone, Market, ProductType, Contract, Listing,
    PlatformFee, AccountStatus, ContractStatus, ListingStatus
)
from app.schemas import (
    ZoneCreate, ZoneOut, ZoneUpdate,
    MarketCreate, MarketOut,
    ProductTypeCreate, ProductTypeOut,
    UserOut, UserApproval, AdminStats
)
from app.services.auth import get_admin_user

router = APIRouter(prefix="/api/admin", tags=["Admin"])


# ─────────────────────────────────────────────
# STATS
# ─────────────────────────────────────────────

@router.get("/stats", response_model=AdminStats)
def get_stats(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    today = date.today()

    total_revenue = db.query(func.sum(PlatformFee.amount)).scalar() or 0.0
    today_revenue = (
        db.query(func.sum(PlatformFee.amount))
        .filter(func.date(PlatformFee.collected_at) == today)
        .scalar() or 0.0
    )

    return AdminStats(
        total_users=db.query(User).filter(User.is_admin == False).count(),
        pending_approvals=db.query(User).filter(User.status == AccountStatus.PENDING).count(),
        active_listings=db.query(Listing).filter(Listing.status == ListingStatus.ACTIVE).count(),
        active_contracts=db.query(Contract).filter(Contract.status == ContractStatus.ACTIVE).count(),
        total_revenue=total_revenue,
        today_revenue=today_revenue,
        total_zones=db.query(Zone).count(),
        active_zones=db.query(Zone).filter(Zone.is_active == True).count(),
        total_markets=db.query(Market).count(),
        total_product_types=db.query(ProductType).count(),
    )


# ─────────────────────────────────────────────
# USER APPROVAL
# ─────────────────────────────────────────────

@router.get("/pending-users", response_model=List[UserOut])
def get_pending_users(db: Session = Depends(get_db), admin: User = Depends(get_admin_user)):
    """অনুমোদনের অপেক্ষায় থাকা ব্যবহারকারীদের তালিকা"""
    return db.query(User).filter(User.status == AccountStatus.PENDING).all()


@router.get("/users", response_model=List[UserOut])
def get_all_users(
    status: str = None,
    zone_id: int = None,
    market_id: int = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    q = db.query(User).filter(User.is_admin == False)
    if status:
        q = q.filter(User.status == status)
    if zone_id:
        q = q.filter(User.zone_id == zone_id)
    if market_id:
        q = q.filter(User.market_id == market_id)
    return q.order_by(User.created_at.desc()).all()


@router.patch("/users/{user_id}/approve", response_model=UserOut)
def approve_user(
    user_id: int,
    data: UserApproval,
    db: Session = Depends(get_db),
    admin: User = Depends(get_admin_user),
):
    """ব্যবহারকারীর আবেদন অনুমোদন বা প্রত্যাখ্যান"""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="ব্যবহারকারী পাওয়া যায়নি")
    if user.status != AccountStatus.PENDING:
        raise HTTPException(status_code=400, detail="এই আবেদন ইতিমধ্যে সমাধান হয়েছে")

    user.status = data.status
    user.admin_note = data.admin_note
    user.approved_by = admin.id
    user.approved_at = datetime.utcnow()
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}/suspend", response_model=UserOut)
def suspend_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="ব্যবহারকারী পাওয়া যায়নি")
    user.status = AccountStatus.SUSPENDED
    db.commit()
    db.refresh(user)
    return user


# ─────────────────────────────────────────────
# ZONE MANAGEMENT (জেলা)
# ─────────────────────────────────────────────

@router.get("/zones", response_model=List[ZoneOut])
def list_zones(db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    return db.query(Zone).order_by(Zone.id).all()


@router.post("/zones", response_model=ZoneOut, status_code=201)
def create_zone(data: ZoneCreate, db: Session = Depends(get_db), _: User = Depends(get_admin_user)):
    if db.query(Zone).filter(Zone.name == data.name).first():
        raise HTTPException(status_code=400, detail="এই জেলা ইতিমধ্যে আছে")
    zone = Zone(**data.model_dump())
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return zone


@router.patch("/zones/{zone_id}", response_model=ZoneOut)
def update_zone(
    zone_id: int, data: ZoneUpdate,
    db: Session = Depends(get_db), _: User = Depends(get_admin_user)
):
    zone = db.query(Zone).filter(Zone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="জেলা পাওয়া যায়নি")
    if data.is_active is not None:
        zone.is_active = data.is_active
    db.commit()
    db.refresh(zone)
    return zone


# ─────────────────────────────────────────────
# MARKET MANAGEMENT (মার্কেট)
# ─────────────────────────────────────────────

@router.get("/markets", response_model=List[MarketOut])
def list_markets(
    zone_id: int = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    q = db.query(Market)
    if zone_id:
        q = q.filter(Market.zone_id == zone_id)
    return q.all()


@router.post("/markets", response_model=MarketOut, status_code=201)
def create_market(
    data: MarketCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    zone = db.query(Zone).filter(Zone.id == data.zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="জেলা পাওয়া যায়নি")
    market = Market(**data.model_dump())
    db.add(market)
    db.commit()
    db.refresh(market)
    return market


@router.patch("/markets/{market_id}/toggle", response_model=MarketOut)
def toggle_market(
    market_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    market = db.query(Market).filter(Market.id == market_id).first()
    if not market:
        raise HTTPException(status_code=404, detail="মার্কেট পাওয়া যায়নি")
    market.is_active = not market.is_active
    db.commit()
    db.refresh(market)
    return market


# ─────────────────────────────────────────────
# PRODUCT TYPE MANAGEMENT (পণ্যের ধরন)
# ─────────────────────────────────────────────

@router.get("/product-types", response_model=List[ProductTypeOut])
def list_product_types(
    market_id: int = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    q = db.query(ProductType)
    if market_id:
        q = q.filter(ProductType.market_id == market_id)
    return q.all()


@router.post("/product-types", response_model=ProductTypeOut, status_code=201)
def create_product_type(
    data: ProductTypeCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    market = db.query(Market).filter(Market.id == data.market_id, Market.is_active == True).first()
    if not market:
        raise HTTPException(status_code=404, detail="মার্কেট পাওয়া যায়নি")
    pt = ProductType(**data.model_dump())
    db.add(pt)
    db.commit()
    db.refresh(pt)
    return pt


@router.patch("/product-types/{pt_id}/toggle", response_model=ProductTypeOut)
def toggle_product_type(
    pt_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    pt = db.query(ProductType).filter(ProductType.id == pt_id).first()
    if not pt:
        raise HTTPException(status_code=404, detail="পণ্যের ধরন পাওয়া যায়নি")
    pt.is_active = not pt.is_active
    db.commit()
    db.refresh(pt)
    return pt


# ─────────────────────────────────────────────
# REVENUE
# ─────────────────────────────────────────────

@router.get("/revenue")
def get_revenue(
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user)
):
    """মাসিক আয়ের বিস্তারিত"""
    fees = db.query(PlatformFee).order_by(PlatformFee.collected_at.desc()).limit(100).all()
    total = db.query(func.sum(PlatformFee.amount)).scalar() or 0.0
    return {
        "total_revenue": total,
        "recent_fees": [
            {
                "id": f.id,
                "contract_id": f.contract_id,
                "amount": f.amount,
                "transaction_value": f.transaction_value,
                "collected_at": f.collected_at,
            }
            for f in fees
        ]
    }

"""
RiskShare BD — Listings Router
বিক্রেতার পণ্য অফার পরিচালনা
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from datetime import datetime, timedelta
from typing import List, Optional
from app.database import get_db
from app.models import (
    Listing, ListingStatus, ProductType, User, UserType, AccountStatus
)
from app.schemas import ListingCreate, ListingOut
from app.services.auth import get_approved_user
from app.services import wallet as wallet_svc

router = APIRouter(prefix="/api/listings", tags=["Listings"])


@router.get("/", response_model=List[ListingOut])
def get_listings(
    market_id: Optional[int] = None,
    product_type_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """পাবলিক — সকলে দেখতে পাবেন"""
    q = (
        db.query(Listing)
        .options(joinedload(Listing.product_type), joinedload(Listing.seller))
        .filter(Listing.status != ListingStatus.CANCELLED)
    )
    if market_id:
        q = q.join(ProductType).filter(ProductType.market_id == market_id)
    if product_type_id:
        q = q.filter(Listing.product_type_id == product_type_id)
    if status:
        q = q.filter(Listing.status == status)
    return q.order_by(Listing.created_at.desc()).all()


@router.get("/my", response_model=List[ListingOut])
def my_listings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """লগইনকৃত বিক্রেতার পণ্য তালিকা"""
    return (
        db.query(Listing)
        .options(joinedload(Listing.product_type))
        .filter(Listing.seller_id == current_user.id)
        .order_by(Listing.created_at.desc())
        .all()
    )


@router.get("/{listing_id}", response_model=ListingOut)
def get_listing(listing_id: int, db: Session = Depends(get_db)):
    listing = (
        db.query(Listing)
        .options(joinedload(Listing.product_type), joinedload(Listing.seller))
        .filter(Listing.id == listing_id)
        .first()
    )
    if not listing:
        raise HTTPException(status_code=404, detail="পণ্য অফার পাওয়া যায়নি")
    return listing


@router.post("/", response_model=ListingOut, status_code=201)
def create_listing(
    data: ListingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """বিক্রেতা পণ্য অফার তৈরি করুন"""
    # শুধুমাত্র seller/both
    if current_user.user_type == UserType.BUYER:
        raise HTTPException(status_code=403, detail="শুধুমাত্র বিক্রেতারা পণ্য পোস্ট করতে পারবেন")

    # পণ্যের ধরন যাচাই — বিক্রেতার মার্কেটে আছে কিনা
    pt = db.query(ProductType).filter(
        ProductType.id == data.product_type_id,
        ProductType.is_active == True,
        ProductType.market_id == current_user.market_id,
    ).first()
    if not pt:
        raise HTTPException(
            status_code=400,
            detail="এই পণ্যের ধরন আপনার মার্কেটে নেই অথবা সক্রিয় নয়"
        )

    # জামানত হিসাব ও লক করুন
    security = wallet_svc.calculate_security(data.total_price)
    wallet_svc.lock_security(
        db,
        current_user.id,
        security,
        f"পণ্য অফার জামানত: {pt.name} {data.quantity}{pt.unit}",
    )

    listing = Listing(
        seller_id=current_user.id,
        product_type_id=data.product_type_id,
        quantity=data.quantity,
        total_price=data.total_price,
        security_amount=security,
        description=data.description,
        delivery_days=data.delivery_days,
        status=ListingStatus.ACTIVE,
        expires_at=datetime.utcnow() + timedelta(days=30),
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing


@router.delete("/{listing_id}", status_code=204)
def cancel_listing(
    listing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """বিক্রেতা পণ্য অফার বাতিল করুন — জামানত ফেরত পাবেন"""
    listing = db.query(Listing).filter(
        Listing.id == listing_id,
        Listing.seller_id == current_user.id,
    ).first()
    if not listing:
        raise HTTPException(status_code=404, detail="পণ্য অফার পাওয়া যায়নি")
    if listing.status != ListingStatus.ACTIVE:
        raise HTTPException(
            status_code=400,
            detail="শুধুমাত্র সক্রিয় অফার বাতিল করা যাবে"
        )

    listing.status = ListingStatus.CANCELLED
    wallet_svc.release_security(
        db, current_user.id, listing.security_amount,
        "পণ্য অফার বাতিল — জামানত মুক্ত",
    )
    db.commit()

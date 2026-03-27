from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import Zone, Market, ProductType
from app.schemas import ZoneOut, MarketOut, ProductTypeOut

router = APIRouter(prefix="/api/public", tags=["Public"])


@router.get("/zones", response_model=List[ZoneOut])
def active_zones(db: Session = Depends(get_db)):
    """সক্রিয় জেলার তালিকা"""
    return db.query(Zone).filter(Zone.is_active == True).all()


@router.get("/markets", response_model=List[MarketOut])
def active_markets(zone_id: int = None, db: Session = Depends(get_db)):
    """সক্রিয় মার্কেট তালিকা"""
    q = db.query(Market).filter(Market.is_active == True)
    if zone_id:
        q = q.filter(Market.zone_id == zone_id)
    return q.all()


@router.get("/product-types", response_model=List[ProductTypeOut])
def active_product_types(market_id: int = None, db: Session = Depends(get_db)):
    """সক্রিয় পণ্যের ধরন"""
    q = db.query(ProductType).filter(ProductType.is_active == True)
    if market_id:
        q = q.filter(ProductType.market_id == market_id)
    return q.all()

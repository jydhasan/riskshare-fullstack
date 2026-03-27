"""
RiskShare BD — Contracts Router
চুক্তি, ডেলিভারি নিশ্চিতকরণ, সময় বৃদ্ধি
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import Contract, TimeExtension, User, ContractStatus
from app.schemas import (
    ContractOut, DeliveryConfirm, ExtensionRequest, ExtensionResolve, ExtensionOut
)
from app.services.auth import get_approved_user, get_admin_user
from app.services.contract import confirm_delivery, request_extension, resolve_extension

router = APIRouter(prefix="/api/contracts", tags=["Contracts"])


@router.get("/my", response_model=List[ContractOut])
def my_contracts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """আমার চুক্তি (বিক্রেতা ও ক্রেতা উভয়ের)"""
    return (
        db.query(Contract)
        .filter(
            (Contract.seller_id == current_user.id) |
            (Contract.buyer_id == current_user.id)
        )
        .order_by(Contract.created_at.desc())
        .all()
    )


@router.get("/{contract_id}", response_model=ContractOut)
def get_contract(
    contract_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    contract = db.query(Contract).filter(Contract.id == contract_id).first()
    if not contract:
        raise HTTPException(status_code=404, detail="চুক্তি পাওয়া যায়নি")
    if current_user.id not in (contract.seller_id, contract.buyer_id) and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="এই চুক্তি দেখার অনুমতি নেই")
    return contract


@router.post("/{contract_id}/confirm-delivery", response_model=ContractOut)
def confirm(
    contract_id: int,
    data: DeliveryConfirm,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """
    ক্রেতা ডেলিভারি নিশ্চিত করলে:
    - উভয়ের জামানত মুক্ত হবে
    - প্ল্যাটফর্ম ফি কাটবে
    - চুক্তি DELIVERED হবে
    """
    if not data.confirmed:
        raise HTTPException(status_code=400, detail="নিশ্চিতকরণ প্রয়োজন")
    return confirm_delivery(db, contract_id, current_user.id)


# ─── TIME EXTENSION ───

@router.post("/{contract_id}/request-extension", response_model=ExtensionOut)
def req_extension(
    contract_id: int,
    data: ExtensionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """ডেলিভারির সময় বাড়ানোর অনুরোধ করুন"""
    return request_extension(
        db, contract_id, current_user.id, data.extra_days, data.reason
    )


@router.patch("/extensions/{extension_id}/resolve", response_model=ExtensionOut)
def res_extension(
    extension_id: int,
    data: ExtensionResolve,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    """
    সময় বৃদ্ধির অনুরোধে সাড়া দিন।
    - approve: deadline বাড়বে
    - reject: deadline বাড়বে না, মূল deadline প্রযোজ্য
    """
    if data.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="approve বা reject লিখুন")
    return resolve_extension(db, extension_id, current_user.id, data.action)


@router.get("/{contract_id}/extensions", response_model=List[ExtensionOut])
def list_extensions(
    contract_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_approved_user),
):
    contract = db.query(Contract).filter(Contract.id == contract_id).first()
    if not contract:
        raise HTTPException(status_code=404, detail="চুক্তি পাওয়া যায়নি")
    if current_user.id not in (contract.seller_id, contract.buyer_id):
        raise HTTPException(status_code=403, detail="অনুমতি নেই")
    return db.query(TimeExtension).filter(TimeExtension.contract_id == contract_id).all()


# ─── ADMIN: force default ───

@router.post("/{contract_id}/force-seller-default")
def force_seller_default(
    contract_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_admin_user),
):
    """অ্যাডমিন জরুরি ভিত্তিতে seller default প্রয়োগ করতে পারবেন"""
    from app.services.contract import handle_seller_default
    contract = db.query(Contract).filter(
        Contract.id == contract_id,
        Contract.status == ContractStatus.ACTIVE
    ).first()
    if not contract:
        raise HTTPException(status_code=404, detail="সক্রিয় চুক্তি পাওয়া যায়নি")
    handle_seller_default(db, contract)
    return {"message": "Seller default প্রয়োগ হয়েছে"}

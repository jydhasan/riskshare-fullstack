"""
RiskShare BD — Pydantic Schemas (Request & Response)
"""

from pydantic import BaseModel, EmailStr, field_validator, model_validator
from typing import Optional, List
from datetime import datetime
from app.models import (
    UserType, AccountStatus, ListingStatus, BidStatus,
    ContractStatus, ExtensionStatus, TxnType, DocType
)


# ─────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    user_type: UserType
    is_admin: bool


class LoginRequest(BaseModel):
    mobile: str
    password: str


# ─────────────────────────────────────────────
# ZONE
# ─────────────────────────────────────────────

class ZoneCreate(BaseModel):
    name: str
    name_en: str

class ZoneUpdate(BaseModel):
    is_active: Optional[bool] = None

class ZoneOut(BaseModel):
    id: int
    name: str
    name_en: str
    is_active: bool
    created_at: datetime
    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# MARKET
# ─────────────────────────────────────────────

class MarketCreate(BaseModel):
    zone_id: int
    name: str
    name_en: str
    description: Optional[str] = None
    icon: Optional[str] = "🏪"

class MarketOut(BaseModel):
    id: int
    zone_id: int
    name: str
    name_en: str
    description: Optional[str]
    icon: str
    is_active: bool
    zone: Optional[ZoneOut] = None
    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# PRODUCT TYPE
# ─────────────────────────────────────────────

class ProductTypeCreate(BaseModel):
    market_id: int
    name: str
    name_en: str
    unit: str
    icon: Optional[str] = "📦"

class ProductTypeOut(BaseModel):
    id: int
    market_id: int
    name: str
    name_en: str
    unit: str
    icon: str
    is_active: bool
    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# USER
# ─────────────────────────────────────────────

class UserRegister(BaseModel):
    zone_id: int
    market_id: int
    full_name: str
    mobile: str
    email: Optional[EmailStr] = None
    password: str
    user_type: UserType
    nid_number: str
    trade_license: str
    tin_number: Optional[str] = None
    business_address: str

    @field_validator("mobile")
    @classmethod
    def validate_mobile(cls, v):
        v = v.strip().replace("-", "").replace(" ", "")
        if not v.startswith("01") or len(v) != 11:
            raise ValueError("বাংলাদেশের মোবাইল নম্বর দিন (01XXXXXXXXX)")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError("পাসওয়ার্ড কমপক্ষে ৬ অক্ষরের হতে হবে")
        return v


class UserOut(BaseModel):
    id: int
    full_name: str
    mobile: str
    email: Optional[str]
    user_type: UserType
    status: AccountStatus
    zone_id: int
    market_id: int
    business_address: str
    is_admin: bool
    created_at: datetime
    model_config = {"from_attributes": True}


class UserApproval(BaseModel):
    status: AccountStatus                  # approved / rejected
    admin_note: Optional[str] = None


# ─────────────────────────────────────────────
# WALLET
# ─────────────────────────────────────────────

class WalletOut(BaseModel):
    id: int
    balance: float
    locked_balance: float
    available_balance: float
    total_deposited: float
    total_withdrawn: float
    model_config = {"from_attributes": True}


class DepositRequest(BaseModel):
    amount: float

    @field_validator("amount")
    @classmethod
    def must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("পরিমাণ অবশ্যই ধনাত্মক হতে হবে")
        return v


class WithdrawRequest(BaseModel):
    amount: float

    @field_validator("amount")
    @classmethod
    def must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("পরিমাণ অবশ্যই ধনাত্মক হতে হবে")
        return v


class TxnOut(BaseModel):
    id: int
    txn_type: TxnType
    amount: float
    balance_after: float
    description: Optional[str]
    created_at: datetime
    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# LISTING
# ─────────────────────────────────────────────

class ListingCreate(BaseModel):
    product_type_id: int
    quantity: float
    total_price: float
    description: Optional[str] = None
    delivery_days: int

    @field_validator("quantity", "total_price")
    @classmethod
    def must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("মান অবশ্যই শূন্যের চেয়ে বেশি হতে হবে")
        return v

    @field_validator("delivery_days")
    @classmethod
    def valid_days(cls, v):
        if v < 1 or v > 60:
            raise ValueError("ডেলিভারির সময় ১-৬০ দিনের মধ্যে হতে হবে")
        return v


class ListingOut(BaseModel):
    id: int
    seller_id: int
    product_type_id: int
    quantity: float
    total_price: float
    security_amount: float
    description: Optional[str]
    delivery_days: int
    status: ListingStatus
    expires_at: datetime
    created_at: datetime
    # Nested
    product_type: Optional[ProductTypeOut] = None
    seller: Optional[UserOut] = None
    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# BID
# ─────────────────────────────────────────────

class BidCreate(BaseModel):
    listing_id: int
    bid_price: float
    requested_extra_days: Optional[int] = 0
    note: Optional[str] = None

    @field_validator("bid_price")
    @classmethod
    def must_be_positive(cls, v):
        if v <= 0:
            raise ValueError("বিড মূল্য অবশ্যই ধনাত্মক হতে হবে")
        return v


class BidResolve(BaseModel):
    action: str                              # "accept" / "reject" / "counter"
    seller_note: Optional[str] = None
    counter_price: Optional[float] = None   # counter হলে পাল্টা মূল্য

    @model_validator(mode="after")
    def validate_counter(self):
        if self.action == "counter" and not self.counter_price:
            raise ValueError("পাল্টা অফারে মূল্য দিতে হবে")
        return self


class BidOut(BaseModel):
    id: int
    listing_id: int
    buyer_id: int
    bid_price: float
    security_amount: float
    requested_extra_days: int
    note: Optional[str]
    status: BidStatus
    seller_note: Optional[str]
    counter_price: Optional[float]
    created_at: datetime
    resolved_at: Optional[datetime]
    buyer: Optional[UserOut] = None
    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# CONTRACT
# ─────────────────────────────────────────────

class ContractOut(BaseModel):
    id: int
    listing_id: int
    bid_id: int
    seller_id: int
    buyer_id: int
    agreed_price: float
    seller_security: float
    buyer_security: float
    platform_fee: float
    delivery_deadline: datetime
    status: ContractStatus
    delivered_at: Optional[datetime]
    defaulted_at: Optional[datetime]
    created_at: datetime
    model_config = {"from_attributes": True}


class DeliveryConfirm(BaseModel):
    """ক্রেতা ডেলিভারি নিশ্চিত করলে"""
    confirmed: bool = True


# ─────────────────────────────────────────────
# TIME EXTENSION
# ─────────────────────────────────────────────

class ExtensionRequest(BaseModel):
    extra_days: int
    reason: Optional[str] = None

    @field_validator("extra_days")
    @classmethod
    def valid_days(cls, v):
        if v < 1 or v > 30:
            raise ValueError("অতিরিক্ত সময় ১-৩০ দিনের মধ্যে হতে হবে")
        return v


class ExtensionResolve(BaseModel):
    action: str    # "approve" / "reject"


class ExtensionOut(BaseModel):
    id: int
    contract_id: int
    requested_by_id: int
    extra_days: int
    reason: Optional[str]
    status: ExtensionStatus
    new_deadline: Optional[datetime]
    created_at: datetime
    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# ADMIN STATS
# ─────────────────────────────────────────────

class AdminStats(BaseModel):
    total_users: int
    pending_approvals: int
    active_listings: int
    active_contracts: int
    total_revenue: float
    today_revenue: float
    total_zones: int
    active_zones: int
    total_markets: int
    total_product_types: int

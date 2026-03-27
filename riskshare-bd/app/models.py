"""
RiskShare BD — সম্পূর্ণ ডেটাবেজ মডেল

টেবিল কাঠামো:
  zones          → জেলা (ঢাকা, চট্টগ্রাম...)
  markets        → প্রতিটি জেলার মার্কেট (কৃষি, নির্মাণ...)
  product_types  → মার্কেটের পণ্যের ধরন (পেঁয়াজ, সিমেন্ট...)
  users          → ক্রেতা/বিক্রেতা অ্যাকাউন্ট
  user_documents → জমা দেওয়া কাগজপত্র
  wallets        → ব্যবহারকারীর ওয়ালেট
  wallet_txns    → প্রতিটি লেনদেনের রেকর্ড
  listings       → বিক্রেতার পণ্য অফার
  bids           → ক্রেতার বিড
  contracts      → গৃহীত বিড থেকে তৈরি চুক্তি
  time_extensions→ ডেলিভারি সময় বাড়ানোর অনুরোধ
  platform_fees  → প্ল্যাটফর্মের আয়ের রেকর্ড
"""

import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime,
    ForeignKey, Text, Enum as SAEnum, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from app.database import Base


# ─────────────────────────────────────────────
# ENUMS
# ─────────────────────────────────────────────

class UserType(str, enum.Enum):
    SELLER = "seller"
    BUYER = "buyer"
    BOTH = "both"
    ADMIN = "admin"


class AccountStatus(str, enum.Enum):
    PENDING = "pending"        # অনুমোদনের অপেক্ষায়
    APPROVED = "approved"      # অনুমোদিত
    REJECTED = "rejected"      # বাতিল
    SUSPENDED = "suspended"    # স্থগিত


class ListingStatus(str, enum.Enum):
    ACTIVE = "active"          # উন্মুক্ত — বিড নেওয়া যাচ্ছে
    BID_LOCKED = "bid_locked"  # বিড গৃহীত — নতুন বিড বন্ধ
    COMPLETED = "completed"    # ডেলিভারি সম্পন্ন
    EXPIRED = "expired"        # মেয়াদোত্তীর্ণ — ক্রেতার জামানত বিক্রেতার
    CANCELLED = "cancelled"    # বিক্রেতা বাতিল করেছেন


class BidStatus(str, enum.Enum):
    PENDING = "pending"        # বিড করা হয়েছে — সিদ্ধান্ত বাকি
    ACCEPTED = "accepted"      # গৃহীত → চুক্তি তৈরি হয়েছে
    REJECTED = "rejected"      # প্রত্যাখ্যাত → জামানত ফেরত
    COUNTERED = "countered"    # পাল্টা অফার এসেছে
    EXPIRED = "expired"        # মেয়াদ শেষ


class ContractStatus(str, enum.Enum):
    ACTIVE = "active"          # চুক্তি চলছে
    DELIVERED = "delivered"    # পণ্য বুঝে পাওয়া গেছে
    SELLER_DEFAULT = "seller_default"  # বিক্রেতা ডেলিভারি দেয়নি → ক্রেতা জামানত পাবে
    BUYER_DEFAULT = "buyer_default"    # ক্রেতা নেয়নি → বিক্রেতা জামানত পাবে
    DISPUTED = "disputed"      # বিবাদ


class ExtensionStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class TxnType(str, enum.Enum):
    DEPOSIT = "deposit"                    # টাকা জমা
    WITHDRAWAL = "withdrawal"              # উত্তোলন
    SECURITY_LOCK = "security_lock"        # জামানত লক হয়েছে
    SECURITY_RELEASE = "security_release"  # জামানত মুক্ত হয়েছে
    SECURITY_FORFEITED = "security_forfeited"  # জামানত বাজেয়াপ্ত
    PLATFORM_FEE = "platform_fee"          # প্ল্যাটফর্ম ফি কাটা


class DocType(str, enum.Enum):
    NID = "nid"
    TRADE_LICENSE = "trade_license"
    TIN = "tin"
    OTHER = "other"


# ─────────────────────────────────────────────
# ZONE (জেলা)
# ─────────────────────────────────────────────

class Zone(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)       # ঢাকা
    name_en = Column(String(100), unique=True, nullable=False)    # Dhaka
    is_active = Column(Boolean, default=False)                    # অ্যাডমিন সক্রিয় করলে True
    created_at = Column(DateTime, default=datetime.utcnow)

    markets = relationship("Market", back_populates="zone")
    users = relationship("User", back_populates="zone")


# ─────────────────────────────────────────────
# MARKET (মার্কেট)
# ─────────────────────────────────────────────

class Market(Base):
    __tablename__ = "markets"

    id = Column(Integer, primary_key=True)
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False)
    name = Column(String(150), nullable=False)                    # কৃষি বাজার
    name_en = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    icon = Column(String(10), default="🏪")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    zone = relationship("Zone", back_populates="markets")
    product_types = relationship("ProductType", back_populates="market")
    users = relationship("User", back_populates="market")

    __table_args__ = (
        UniqueConstraint("zone_id", "name", name="uq_market_zone_name"),
    )


# ─────────────────────────────────────────────
# PRODUCT TYPE (পণ্যের ধরন)
# ─────────────────────────────────────────────

class ProductType(Base):
    __tablename__ = "product_types"

    id = Column(Integer, primary_key=True)
    market_id = Column(Integer, ForeignKey("markets.id"), nullable=False)
    name = Column(String(100), nullable=False)          # পেঁয়াজ
    name_en = Column(String(100), nullable=False)
    unit = Column(String(20), nullable=False)           # কেজি / টন / ব্যাগ / পিস
    icon = Column(String(10), default="📦")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    market = relationship("Market", back_populates="product_types")
    listings = relationship("Listing", back_populates="product_type")


# ─────────────────────────────────────────────
# USER (ব্যবহারকারী)
# ─────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False)
    market_id = Column(Integer, ForeignKey("markets.id"), nullable=False)

    full_name = Column(String(200), nullable=False)
    mobile = Column(String(15), unique=True, nullable=False)
    email = Column(String(200), unique=True, nullable=True)
    hashed_password = Column(String(300), nullable=False)

    user_type = Column(SAEnum(UserType), nullable=False)
    status = Column(SAEnum(AccountStatus), default=AccountStatus.PENDING)

    # ব্যবসায়িক তথ্য
    nid_number = Column(String(20), nullable=False)
    trade_license = Column(String(50), nullable=False)
    tin_number = Column(String(30), nullable=True)
    business_address = Column(Text, nullable=False)

    # অ্যাডমিন নোট
    admin_note = Column(Text, nullable=True)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)

    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    zone = relationship("Zone", back_populates="users")
    market = relationship("Market", back_populates="users")
    documents = relationship("UserDocument", back_populates="user")
    wallet = relationship("Wallet", back_populates="user", uselist=False)
    listings = relationship("Listing", back_populates="seller", foreign_keys="Listing.seller_id")
    bids = relationship("Bid", back_populates="buyer", foreign_keys="Bid.buyer_id")

    __table_args__ = (
        Index("ix_users_mobile", "mobile"),
        Index("ix_users_status", "status"),
    )


# ─────────────────────────────────────────────
# USER DOCUMENTS (কাগজপত্র)
# ─────────────────────────────────────────────

class UserDocument(Base):
    __tablename__ = "user_documents"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doc_type = Column(SAEnum(DocType), nullable=False)
    doc_number = Column(String(100), nullable=False)
    file_path = Column(String(500), nullable=True)     # আপলোড করা ফাইলের পাথ
    is_verified = Column(Boolean, default=False)
    verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="documents")


# ─────────────────────────────────────────────
# WALLET (ওয়ালেট)
# ─────────────────────────────────────────────

class Wallet(Base):
    __tablename__ = "wallets"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    balance = Column(Float, default=0.0)           # উপলব্ধ ব্যালেন্স
    locked_balance = Column(Float, default=0.0)    # জামানত হিসেবে লক হয়েছে
    total_deposited = Column(Float, default=0.0)
    total_withdrawn = Column(Float, default=0.0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="wallet")
    transactions = relationship("WalletTransaction", back_populates="wallet")

    @property
    def available_balance(self):
        return self.balance - self.locked_balance


# ─────────────────────────────────────────────
# WALLET TRANSACTIONS (লেনদেন)
# ─────────────────────────────────────────────

class WalletTransaction(Base):
    __tablename__ = "wallet_transactions"

    id = Column(Integer, primary_key=True)
    wallet_id = Column(Integer, ForeignKey("wallets.id"), nullable=False)
    txn_type = Column(SAEnum(TxnType), nullable=False)
    amount = Column(Float, nullable=False)
    balance_after = Column(Float, nullable=False)
    description = Column(Text, nullable=True)
    ref_listing_id = Column(Integer, ForeignKey("listings.id"), nullable=True)
    ref_bid_id = Column(Integer, ForeignKey("bids.id"), nullable=True)
    ref_contract_id = Column(Integer, ForeignKey("contracts.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    wallet = relationship("Wallet", back_populates="transactions")


# ─────────────────────────────────────────────
# LISTING (বিক্রেতার পণ্য অফার)
# ─────────────────────────────────────────────

class Listing(Base):
    __tablename__ = "listings"

    id = Column(Integer, primary_key=True)
    seller_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    product_type_id = Column(Integer, ForeignKey("product_types.id"), nullable=False)

    quantity = Column(Float, nullable=False)           # পরিমাণ
    total_price = Column(Float, nullable=False)        # মোট মূল্য
    security_amount = Column(Float, nullable=False)    # জামানত (১%)
    description = Column(Text, nullable=True)

    delivery_days = Column(Integer, nullable=False)    # ডেলিভারির সময়সীমা (দিন)
    status = Column(SAEnum(ListingStatus), default=ListingStatus.ACTIVE)

    # Expiry — listing কতদিন সক্রিয় থাকবে (default 30 দিন)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    seller = relationship("User", back_populates="listings", foreign_keys=[seller_id])
    product_type = relationship("ProductType", back_populates="listings")
    bids = relationship("Bid", back_populates="listing")
    contract = relationship("Contract", back_populates="listing", uselist=False)

    __table_args__ = (
        Index("ix_listings_status", "status"),
        Index("ix_listings_seller", "seller_id"),
    )


# ─────────────────────────────────────────────
# BID (ক্রেতার বিড)
# ─────────────────────────────────────────────

class Bid(Base):
    __tablename__ = "bids"

    id = Column(Integer, primary_key=True)
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=False)
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    bid_price = Column(Float, nullable=False)           # ক্রেতার প্রস্তাবিত মূল্য
    security_amount = Column(Float, nullable=False)     # ক্রেতার জামানত (১% of bid_price)
    requested_extra_days = Column(Integer, default=0)  # অতিরিক্ত দিনের অনুরোধ
    note = Column(Text, nullable=True)                 # ক্রেতার বার্তা

    status = Column(SAEnum(BidStatus), default=BidStatus.PENDING)
    seller_note = Column(Text, nullable=True)           # বিক্রেতার মন্তব্য

    # Counter offer
    counter_price = Column(Float, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    listing = relationship("Listing", back_populates="bids")
    buyer = relationship("User", back_populates="bids", foreign_keys=[buyer_id])
    contract = relationship("Contract", back_populates="bid", uselist=False)

    __table_args__ = (
        Index("ix_bids_listing", "listing_id"),
        Index("ix_bids_buyer", "buyer_id"),
        Index("ix_bids_status", "status"),
    )


# ─────────────────────────────────────────────
# CONTRACT (চুক্তি)
# ─────────────────────────────────────────────

class Contract(Base):
    __tablename__ = "contracts"

    id = Column(Integer, primary_key=True)
    listing_id = Column(Integer, ForeignKey("listings.id"), unique=True, nullable=False)
    bid_id = Column(Integer, ForeignKey("bids.id"), unique=True, nullable=False)
    seller_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    buyer_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    agreed_price = Column(Float, nullable=False)
    seller_security = Column(Float, nullable=False)
    buyer_security = Column(Float, nullable=False)
    platform_fee = Column(Float, nullable=False)       # ১ টাকা প্রতি ১০০০

    # ডেলিভারির সময়সীমা
    delivery_deadline = Column(DateTime, nullable=False)
    status = Column(SAEnum(ContractStatus), default=ContractStatus.ACTIVE)

    # ডেলিভারি সম্পন্ন হলে
    delivered_at = Column(DateTime, nullable=True)
    defaulted_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    listing = relationship("Listing", back_populates="contract")
    bid = relationship("Bid", back_populates="contract")
    extensions = relationship("TimeExtension", back_populates="contract")

    __table_args__ = (
        Index("ix_contracts_status", "status"),
        Index("ix_contracts_deadline", "delivery_deadline"),
    )


# ─────────────────────────────────────────────
# TIME EXTENSION (সময় বাড়ানোর অনুরোধ)
# ─────────────────────────────────────────────

class TimeExtension(Base):
    __tablename__ = "time_extensions"

    id = Column(Integer, primary_key=True)
    contract_id = Column(Integer, ForeignKey("contracts.id"), nullable=False)
    requested_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    extra_days = Column(Integer, nullable=False)
    reason = Column(Text, nullable=True)
    status = Column(SAEnum(ExtensionStatus), default=ExtensionStatus.PENDING)

    responded_at = Column(DateTime, nullable=True)
    new_deadline = Column(DateTime, nullable=True)    # অনুমোদিত হলে নতুন সময়সীমা
    created_at = Column(DateTime, default=datetime.utcnow)

    contract = relationship("Contract", back_populates="extensions")


# ─────────────────────────────────────────────
# PLATFORM FEE (প্ল্যাটফর্মের আয়)
# ─────────────────────────────────────────────

class PlatformFee(Base):
    __tablename__ = "platform_fees"

    id = Column(Integer, primary_key=True)
    contract_id = Column(Integer, ForeignKey("contracts.id"), nullable=False)
    amount = Column(Float, nullable=False)              # ১ টাকা প্রতি ১০০০
    transaction_value = Column(Float, nullable=False)   # চুক্তির মোট মূল্য
    collected_at = Column(DateTime, default=datetime.utcnow)

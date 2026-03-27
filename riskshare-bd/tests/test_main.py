"""
RiskShare BD — Test Suite
মূল ব্যবসায়িক লজিক পরীক্ষা করুন

চালানোর নিয়ম:
    pytest tests/ -v
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.models import Zone, Market, ProductType, User, Wallet, AccountStatus, UserType
from app.services.auth import hash_password

# ─── Test Database (SQLite in-memory) ───
TEST_DB_URL = "sqlite:///./test_riskshare.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    # Zone
    zone = Zone(name="ঢাকা", name_en="Dhaka", is_active=True)
    db.add(zone)
    db.flush()

    # Market
    market = Market(
        zone_id=zone.id, name="কৃষি বাজার", name_en="Agriculture Market",
        icon="🌾", is_active=True
    )
    db.add(market)
    db.flush()

    # Product Type
    pt = ProductType(
        market_id=market.id, name="পেঁয়াজ", name_en="Onion",
        unit="কেজি", icon="🧅", is_active=True
    )
    db.add(pt)
    db.flush()

    # Admin
    admin = User(
        zone_id=zone.id, market_id=market.id,
        full_name="অ্যাডমিন", mobile="01700000000", email="admin@test.com",
        hashed_password=hash_password("admin123"),
        user_type=UserType.ADMIN, status=AccountStatus.APPROVED,
        nid_number="ADMIN000", trade_license="ADMIN-LIC",
        business_address="ঢাকা", is_admin=True
    )
    db.add(admin)
    db.flush()
    db.add(Wallet(user_id=admin.id, balance=0.0))

    # Seller
    seller = User(
        zone_id=zone.id, market_id=market.id,
        full_name="বিক্রেতা", mobile="01711111111",
        hashed_password=hash_password("test123"),
        user_type=UserType.SELLER, status=AccountStatus.APPROVED,
        nid_number="SELLER000", trade_license="SELLER-LIC",
        business_address="ঢাকা"
    )
    db.add(seller)
    db.flush()
    db.add(Wallet(user_id=seller.id, balance=5000.0))

    # Buyer
    buyer = User(
        zone_id=zone.id, market_id=market.id,
        full_name="ক্রেতা", mobile="01722222222",
        hashed_password=hash_password("test123"),
        user_type=UserType.BUYER, status=AccountStatus.APPROVED,
        nid_number="BUYER000", trade_license="BUYER-LIC",
        business_address="ঢাকা"
    )
    db.add(buyer)
    db.flush()
    db.add(Wallet(user_id=buyer.id, balance=5000.0))

    db.commit()
    db.close()

    yield

    Base.metadata.drop_all(bind=engine)


def get_token(mobile, password):
    r = client.post("/api/auth/login", json={"mobile": mobile, "password": password})
    assert r.status_code == 200, f"Login failed: {r.text}"
    return r.json()["access_token"]


def auth_header(mobile, password):
    return {"Authorization": f"Bearer {get_token(mobile, password)}"}


# ─────────────────────────────────────────────
# AUTH TESTS
# ─────────────────────────────────────────────

class TestAuth:
    def test_register_success(self):
        db = TestingSessionLocal()
        zone = db.query(Zone).first()
        market = db.query(Market).first()
        db.close()

        r = client.post("/api/auth/register", json={
            "zone_id": zone.id,
            "market_id": market.id,
            "full_name": "নতুন ব্যবহারকারী",
            "mobile": "01799999999",
            "password": "pass123",
            "user_type": "seller",
            "nid_number": "NEW000001",
            "trade_license": "NEW-LIC-001",
            "business_address": "ঢাকা",
        })
        assert r.status_code == 201
        data = r.json()
        assert data["status"] == "pending"
        assert data["mobile"] == "01799999999"

    def test_register_duplicate_mobile(self):
        db = TestingSessionLocal()
        zone = db.query(Zone).first()
        market = db.query(Market).first()
        db.close()

        payload = {
            "zone_id": zone.id, "market_id": market.id,
            "full_name": "টেস্ট", "mobile": "01711111111",
            "password": "pass123", "user_type": "seller",
            "nid_number": "DUP001", "trade_license": "DUP-LIC",
            "business_address": "ঢাকা",
        }
        r = client.post("/api/auth/register", json=payload)
        assert r.status_code == 400
        assert "মোবাইল" in r.json()["detail"]

    def test_login_success(self):
        r = client.post("/api/auth/login", json={"mobile": "01711111111", "password": "test123"})
        assert r.status_code == 200
        assert "access_token" in r.json()

    def test_login_wrong_password(self):
        r = client.post("/api/auth/login", json={"mobile": "01711111111", "password": "wrong"})
        assert r.status_code == 401

    def test_login_pending_user(self):
        db = TestingSessionLocal()
        zone = db.query(Zone).first()
        market = db.query(Market).first()
        db.close()

        client.post("/api/auth/register", json={
            "zone_id": zone.id, "market_id": market.id,
            "full_name": "অপেক্ষমান", "mobile": "01788888888",
            "password": "pass123", "user_type": "buyer",
            "nid_number": "PEND001", "trade_license": "PEND-LIC",
            "business_address": "ঢাকা",
        })
        r = client.post("/api/auth/login", json={"mobile": "01788888888", "password": "pass123"})
        assert r.status_code == 403
        assert "অনুমোদিত" in r.json()["detail"]


# ─────────────────────────────────────────────
# ADMIN TESTS
# ─────────────────────────────────────────────

class TestAdmin:
    def test_get_stats(self):
        headers = auth_header("01700000000", "admin123")
        r = client.get("/api/admin/stats", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert "total_users" in data
        assert "pending_approvals" in data

    def test_approve_user(self):
        # নতুন user রেজিস্টার করুন
        db = TestingSessionLocal()
        zone = db.query(Zone).first()
        market = db.query(Market).first()
        db.close()

        client.post("/api/auth/register", json={
            "zone_id": zone.id, "market_id": market.id,
            "full_name": "অনুমোদন টেস্ট", "mobile": "01755555555",
            "password": "pass123", "user_type": "seller",
            "nid_number": "APP001", "trade_license": "APP-LIC",
            "business_address": "ঢাকা",
        })

        db = TestingSessionLocal()
        user = db.query(User).filter(User.mobile == "01755555555").first()
        user_id = user.id
        db.close()

        headers = auth_header("01700000000", "admin123")
        r = client.patch(f"/api/admin/users/{user_id}/approve", json={
            "status": "approved",
            "admin_note": "কাগজপত্র যাচাই সম্পন্ন"
        }, headers=headers)
        assert r.status_code == 200
        assert r.json()["status"] == "approved"

    def test_create_zone(self):
        headers = auth_header("01700000000", "admin123")
        r = client.post("/api/admin/zones", json={
            "name": "রাজশাহী", "name_en": "Rajshahi"
        }, headers=headers)
        assert r.status_code in (201, 400)  # 400 if already exists

    def test_create_market(self):
        db = TestingSessionLocal()
        zone = db.query(Zone).first()
        db.close()

        headers = auth_header("01700000000", "admin123")
        r = client.post("/api/admin/markets", json={
            "zone_id": zone.id,
            "name": "মৎস্য বাজার",
            "name_en": "Fish Market",
            "icon": "🐟"
        }, headers=headers)
        assert r.status_code == 201

    def test_create_product_type(self):
        db = TestingSessionLocal()
        market = db.query(Market).first()
        db.close()

        headers = auth_header("01700000000", "admin123")
        r = client.post("/api/admin/product-types", json={
            "market_id": market.id,
            "name": "টমেটো",
            "name_en": "Tomato",
            "unit": "কেজি",
            "icon": "🍅"
        }, headers=headers)
        assert r.status_code == 201

    def test_non_admin_blocked(self):
        headers = auth_header("01711111111", "test123")
        r = client.get("/api/admin/stats", headers=headers)
        assert r.status_code == 403


# ─────────────────────────────────────────────
# WALLET TESTS
# ─────────────────────────────────────────────

class TestWallet:
    def test_get_wallet(self):
        headers = auth_header("01711111111", "test123")
        r = client.get("/api/wallet/", headers=headers)
        assert r.status_code == 200
        data = r.json()
        assert data["balance"] == 5000.0
        assert data["locked_balance"] == 0.0

    def test_deposit(self):
        headers = auth_header("01711111111", "test123")
        r = client.post("/api/wallet/deposit", json={"amount": 1000.0}, headers=headers)
        assert r.status_code == 200
        assert r.json()["balance"] == 6000.0

    def test_withdraw_success(self):
        headers = auth_header("01711111111", "test123")
        r = client.post("/api/wallet/withdraw", json={"amount": 500.0}, headers=headers)
        assert r.status_code == 200
        assert r.json()["balance"] == 4500.0

    def test_withdraw_insufficient(self):
        headers = auth_header("01711111111", "test123")
        r = client.post("/api/wallet/withdraw", json={"amount": 99999.0}, headers=headers)
        assert r.status_code == 400
        assert "অপর্যাপ্ত" in r.json()["detail"]

    def test_transactions_history(self):
        headers = auth_header("01711111111", "test123")
        client.post("/api/wallet/deposit", json={"amount": 500.0}, headers=headers)
        r = client.get("/api/wallet/transactions", headers=headers)
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# ─────────────────────────────────────────────
# LISTING TESTS
# ─────────────────────────────────────────────

class TestListings:
    def _get_product_type_id(self):
        db = TestingSessionLocal()
        pt = db.query(ProductType).first()
        pt_id = pt.id
        db.close()
        return pt_id

    def test_create_listing(self):
        headers = auth_header("01711111111", "test123")
        pt_id = self._get_product_type_id()
        r = client.post("/api/listings/", json={
            "product_type_id": pt_id,
            "quantity": 500.0,
            "total_price": 35000.0,
            "description": "ভালো মানের পেঁয়াজ",
            "delivery_days": 7,
        }, headers=headers)
        assert r.status_code == 201
        data = r.json()
        assert data["status"] == "active"
        assert data["security_amount"] == 350.0  # 1% of 35000

    def test_buyer_cannot_create_listing(self):
        headers = auth_header("01722222222", "test123")
        pt_id = self._get_product_type_id()
        r = client.post("/api/listings/", json={
            "product_type_id": pt_id,
            "quantity": 100.0,
            "total_price": 10000.0,
            "delivery_days": 5,
        }, headers=headers)
        assert r.status_code == 403

    def test_get_public_listings(self):
        r = client.get("/api/listings/")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_cancel_listing(self):
        headers = auth_header("01711111111", "test123")
        pt_id = self._get_product_type_id()

        # Create listing
        r = client.post("/api/listings/", json={
            "product_type_id": pt_id,
            "quantity": 100.0,
            "total_price": 10000.0,
            "delivery_days": 5,
        }, headers=headers)
        assert r.status_code == 201
        listing_id = r.json()["id"]

        # জামানত লক হয়েছে কিনা চেক করুন (1% of 10000 = 100)
        w_locked = client.get("/api/wallet/", headers=headers).json()["locked_balance"]
        assert w_locked == 100.0

        # Cancel
        r = client.delete(f"/api/listings/{listing_id}", headers=headers)
        assert r.status_code == 204

        # জামানত মুক্ত — locked_balance শূন্য হওয়া উচিত
        w_after = client.get("/api/wallet/", headers=headers).json()["locked_balance"]
        assert w_after == 0.0


# ─────────────────────────────────────────────
# BID TESTS
# ─────────────────────────────────────────────

class TestBids:
    def _create_listing(self):
        headers = auth_header("01711111111", "test123")
        db = TestingSessionLocal()
        pt_id = db.query(ProductType).first().id
        db.close()
        r = client.post("/api/listings/", json={
            "product_type_id": pt_id,
            "quantity": 500.0,
            "total_price": 35000.0,
            "delivery_days": 7,
        }, headers=headers)
        return r.json()["id"]

    def test_place_bid(self):
        listing_id = self._create_listing()
        headers = auth_header("01722222222", "test123")
        r = client.post("/api/bids/", json={
            "listing_id": listing_id,
            "bid_price": 32000.0,
            "requested_extra_days": 2,
            "note": "একটু কম দামে নেওয়া সম্ভব?",
        }, headers=headers)
        assert r.status_code == 201
        data = r.json()
        assert data["status"] == "pending"
        assert data["security_amount"] == 320.0  # 1% of 32000

    def test_seller_cannot_bid_own_listing(self):
        listing_id = self._create_listing()
        headers = auth_header("01711111111", "test123")
        r = client.post("/api/bids/", json={
            "listing_id": listing_id,
            "bid_price": 30000.0,
        }, headers=headers)
        assert r.status_code in (400, 403)

    def test_accept_bid_creates_contract(self):
        listing_id = self._create_listing()

        # ক্রেতা বিড করুন
        buyer_headers = auth_header("01722222222", "test123")
        r = client.post("/api/bids/", json={
            "listing_id": listing_id,
            "bid_price": 33000.0,
        }, headers=buyer_headers)
        bid_id = r.json()["id"]

        # বিক্রেতা গ্রহণ করুন
        seller_headers = auth_header("01711111111", "test123")
        r = client.patch(f"/api/bids/{bid_id}/resolve", json={
            "action": "accept",
            "seller_note": "ঠিক আছে"
        }, headers=seller_headers)
        assert r.status_code == 200
        assert r.json()["status"] == "accepted"

        # চুক্তি তৈরি হয়েছে কিনা চেক করুন
        r = client.get("/api/contracts/my", headers=seller_headers)
        assert r.status_code == 200
        contracts = r.json()
        assert len(contracts) > 0
        assert contracts[0]["agreed_price"] == 33000.0

    def test_reject_bid_refunds_security(self):
        listing_id = self._create_listing()

        buyer_headers = auth_header("01722222222", "test123")
        w_before = client.get("/api/wallet/", headers=buyer_headers).json()["balance"]

        r = client.post("/api/bids/", json={
            "listing_id": listing_id,
            "bid_price": 30000.0,
        }, headers=buyer_headers)
        bid_id = r.json()["id"]

        w_after_bid = client.get("/api/wallet/", headers=buyer_headers).json()["locked_balance"]
        assert w_after_bid == 300.0  # 1% locked

        # বিক্রেতা প্রত্যাখ্যান করুন
        seller_headers = auth_header("01711111111", "test123")
        client.patch(f"/api/bids/{bid_id}/resolve", json={
            "action": "reject",
            "seller_note": "দাম কম"
        }, headers=seller_headers)

        # জামানত মুক্ত হওয়া উচিত
        w_final = client.get("/api/wallet/", headers=buyer_headers).json()["locked_balance"]
        assert w_final == 0.0


# ─────────────────────────────────────────────
# CONTRACT & DELIVERY TESTS
# ─────────────────────────────────────────────

class TestContracts:
    def _create_contract(self):
        db = TestingSessionLocal()
        pt_id = db.query(ProductType).first().id
        db.close()

        seller_h = auth_header("01711111111", "test123")
        buyer_h = auth_header("01722222222", "test123")

        listing = client.post("/api/listings/", json={
            "product_type_id": pt_id,
            "quantity": 100.0,
            "total_price": 20000.0,
            "delivery_days": 5,
        }, headers=seller_h).json()

        bid = client.post("/api/bids/", json={
            "listing_id": listing["id"],
            "bid_price": 19000.0,
        }, headers=buyer_h).json()

        client.patch(f"/api/bids/{bid['id']}/resolve", json={
            "action": "accept"
        }, headers=seller_h)

        contracts = client.get("/api/contracts/my", headers=seller_h).json()
        return contracts[0]["id"]

    def test_delivery_confirmation(self):
        contract_id = self._create_contract()
        buyer_h = auth_header("01722222222", "test123")
        seller_h = auth_header("01711111111", "test123")

        w_buyer_before = client.get("/api/wallet/", headers=buyer_h).json()["locked_balance"]
        assert w_buyer_before == 190.0  # 1% of 19000

        r = client.post(f"/api/contracts/{contract_id}/confirm-delivery", json={
            "confirmed": True
        }, headers=buyer_h)
        assert r.status_code == 200
        assert r.json()["status"] == "delivered"

        # উভয়ের locked balance শূন্য হওয়া উচিত
        buyer_locked = client.get("/api/wallet/", headers=buyer_h).json()["locked_balance"]
        seller_locked = client.get("/api/wallet/", headers=seller_h).json()["locked_balance"]
        assert buyer_locked == 0.0
        assert seller_locked == 0.0

    def test_extension_request_and_approve(self):
        contract_id = self._create_contract()
        buyer_h = auth_header("01722222222", "test123")
        seller_h = auth_header("01711111111", "test123")

        # ক্রেতা সময় বাড়ানোর অনুরোধ
        r = client.post(f"/api/contracts/{contract_id}/request-extension", json={
            "extra_days": 3,
            "reason": "পণ্য নেওয়ার ব্যবস্থা হচ্ছে"
        }, headers=buyer_h)
        assert r.status_code == 200
        ext_id = r.json()["id"]

        # বিক্রেতা অনুমোদন দেন
        r = client.patch(f"/api/contracts/extensions/{ext_id}/resolve", json={
            "action": "approve"
        }, headers=seller_h)
        assert r.status_code == 200
        assert r.json()["status"] == "approved"
        assert r.json()["new_deadline"] is not None


# ─────────────────────────────────────────────
# PUBLIC API TESTS
# ─────────────────────────────────────────────

class TestPublic:
    def test_active_zones(self):
        r = client.get("/api/public/zones")
        assert r.status_code == 200
        zones = r.json()
        assert any(z["name_en"] == "Dhaka" for z in zones)

    def test_active_markets(self):
        r = client.get("/api/public/markets")
        assert r.status_code == 200

    def test_product_types(self):
        r = client.get("/api/public/product-types")
        assert r.status_code == 200
        pts = r.json()
        assert len(pts) > 0

    def test_health(self):
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

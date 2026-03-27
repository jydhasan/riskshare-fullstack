"""
RiskShare BD — Seed Script
প্রাথমিক ডেটা: জেলা, মার্কেট, পণ্যের ধরন এবং সুপার অ্যাডমিন তৈরি করুন

চালানোর নিয়ম:
    python seed.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, engine, Base
from app.models import Zone, Market, ProductType, User, Wallet, AccountStatus, UserType
from app.services.auth import hash_password

Base.metadata.create_all(bind=engine)
db = SessionLocal()


def seed():
    print("🌱 ডেটাবেজ সীড করা হচ্ছে...")

    # ─── ZONES (জেলা) ───
    zones_data = [
        {"name": "ঢাকা", "name_en": "Dhaka", "is_active": True},
        {"name": "চট্টগ্রাম", "name_en": "Chittagong", "is_active": False},
        {"name": "রাজশাহী", "name_en": "Rajshahi", "is_active": False},
        {"name": "খুলনা", "name_en": "Khulna", "is_active": False},
        {"name": "সিলেট", "name_en": "Sylhet", "is_active": False},
        {"name": "বরিশাল", "name_en": "Barishal", "is_active": False},
        {"name": "রংপুর", "name_en": "Rangpur", "is_active": False},
        {"name": "ময়মনসিংহ", "name_en": "Mymensingh", "is_active": False},
    ]

    zones = {}
    for z in zones_data:
        existing = db.query(Zone).filter(Zone.name == z["name"]).first()
        if not existing:
            zone = Zone(**z)
            db.add(zone)
            db.flush()
            zones[z["name_en"]] = zone
            print(f"  ✅ জেলা: {z['name']}")
        else:
            zones[z["name_en"]] = existing

    db.commit()

    # ─── MARKETS (মার্কেট) — শুধু ঢাকার জন্য ───
    dhaka = zones["Dhaka"]
    markets_data = [
        {
            "zone_id": dhaka.id,
            "name": "কৃষি বাজার",
            "name_en": "Agriculture Market",
            "description": "কৃষি পণ্য যেমন সবজি, শস্য, ডাল ইত্যাদি",
            "icon": "🌾",
        },
        {
            "zone_id": dhaka.id,
            "name": "নির্মাণ সামগ্রী বাজার",
            "name_en": "Construction Materials Market",
            "description": "সিমেন্ট, রড, ইট, বালি ইত্যাদি",
            "icon": "🏗️",
        },
        {
            "zone_id": dhaka.id,
            "name": "মশলা বাজার",
            "name_en": "Spice Market",
            "description": "মরিচ, হলুদ, আদা, রসুন ইত্যাদি",
            "icon": "🌶️",
        },
    ]

    markets = {}
    for m in markets_data:
        existing = db.query(Market).filter(
            Market.name == m["name"], Market.zone_id == m["zone_id"]
        ).first()
        if not existing:
            market = Market(**m)
            db.add(market)
            db.flush()
            markets[m["name_en"]] = market
            print(f"  ✅ মার্কেট: {m['name']}")
        else:
            markets[m["name_en"]] = existing

    db.commit()

    # ─── PRODUCT TYPES (পণ্যের ধরন) ───
    agri = markets["Agriculture Market"]
    const = markets["Construction Materials Market"]
    spice = markets["Spice Market"]

    product_types_data = [
        # কৃষি বাজার
        {"market_id": agri.id, "name": "পেঁয়াজ", "name_en": "Onion", "unit": "কেজি", "icon": "🧅"},
        {"market_id": agri.id, "name": "আলু", "name_en": "Potato", "unit": "কেজি", "icon": "🥔"},
        {"market_id": agri.id, "name": "রসুন", "name_en": "Garlic", "unit": "কেজি", "icon": "🧄"},
        {"market_id": agri.id, "name": "ধান", "name_en": "Paddy", "unit": "টন", "icon": "🌾"},
        {"market_id": agri.id, "name": "গম", "name_en": "Wheat", "unit": "টন", "icon": "🌾"},
        {"market_id": agri.id, "name": "ডাল", "name_en": "Lentil", "unit": "কেজি", "icon": "🫘"},

        # নির্মাণ সামগ্রী
        {"market_id": const.id, "name": "সিমেন্ট", "name_en": "Cement", "unit": "ব্যাগ", "icon": "🪨"},
        {"market_id": const.id, "name": "রড", "name_en": "Rod", "unit": "টন", "icon": "🔩"},
        {"market_id": const.id, "name": "ইট", "name_en": "Brick", "unit": "হাজার পিস", "icon": "🧱"},
        {"market_id": const.id, "name": "বালি", "name_en": "Sand", "unit": "ট্রাক", "icon": "⛏️"},
        {"market_id": const.id, "name": "পাথর", "name_en": "Stone", "unit": "ট্রাক", "icon": "🪨"},

        # মশলা বাজার
        {"market_id": spice.id, "name": "মরিচ", "name_en": "Chili", "unit": "কেজি", "icon": "🌶️"},
        {"market_id": spice.id, "name": "হলুদ", "name_en": "Turmeric", "unit": "কেজি", "icon": "🟡"},
        {"market_id": spice.id, "name": "আদা", "name_en": "Ginger", "unit": "কেজি", "icon": "🫚"},
        {"market_id": spice.id, "name": "ধনিয়া", "name_en": "Coriander", "unit": "কেজি", "icon": "🌿"},
    ]

    for pt in product_types_data:
        existing = db.query(ProductType).filter(
            ProductType.name == pt["name"], ProductType.market_id == pt["market_id"]
        ).first()
        if not existing:
            product_type = ProductType(**pt)
            db.add(product_type)
            print(f"  ✅ পণ্য: {pt['name']} ({pt['unit']})")

    db.commit()

    # ─── SUPER ADMIN ───
    admin_mobile = "01700000000"
    existing_admin = db.query(User).filter(User.mobile == admin_mobile).first()
    if not existing_admin:
        admin = User(
            zone_id=dhaka.id,
            market_id=agri.id,
            full_name="সুপার অ্যাডমিন",
            mobile=admin_mobile,
            email="admin@riskshare.bd",
            hashed_password=hash_password("admin123"),
            user_type=UserType.ADMIN,
            nid_number="ADMIN0000000000000",
            trade_license="ADMIN-LICENSE",
            business_address="ঢাকা, বাংলাদেশ",
            status=AccountStatus.APPROVED,
            is_admin=True,
        )
        db.add(admin)
        db.flush()

        wallet = Wallet(user_id=admin.id, balance=0.0)
        db.add(wallet)
        db.commit()
        print(f"\n  👤 সুপার অ্যাডমিন তৈরি হয়েছে:")
        print(f"     মোবাইল: {admin_mobile}")
        print(f"     পাসওয়ার্ড: admin123")
        print(f"     ⚠️  প্রথম লগইনের পরে পাসওয়ার্ড পরিবর্তন করুন!")
    else:
        print(f"\n  ℹ️  অ্যাডমিন ইতিমধ্যে আছেন")

    # ─── TEST USERS (Development only) ───
    test_users = [
        {
            "full_name": "মো. কামরুল হাসান (টেস্ট বিক্রেতা)",
            "mobile": "01711111111",
            "user_type": UserType.SELLER,
            "zone_id": dhaka.id,
            "market_id": agri.id,
        },
        {
            "full_name": "মো. সালাউদ্দিন (টেস্ট ক্রেতা)",
            "mobile": "01722222222",
            "user_type": UserType.BUYER,
            "zone_id": dhaka.id,
            "market_id": agri.id,
        },
    ]

    print("\n  🧪 টেস্ট ব্যবহারকারী:")
    for u in test_users:
        if not db.query(User).filter(User.mobile == u["mobile"]).first():
            user = User(
                **u,
                email=None,
                hashed_password=hash_password("test123"),
                nid_number="TEST000000000000",
                trade_license=f"TEST-{u['mobile'][-4:]}",
                business_address="ঢাকা, বাংলাদেশ",
                status=AccountStatus.APPROVED,
            )
            db.add(user)
            db.flush()
            wallet = Wallet(user_id=user.id, balance=10000.0)
            db.add(wallet)
            db.commit()
            print(f"     ✅ {u['full_name']} | মোবাইল: {u['mobile']} | পাসওয়ার্ড: test123 | ব্যালেন্স: ৳১০,০০০")

    db.commit()
    print("\n✅ সীড সম্পন্ন হয়েছে!")
    print("\n📌 লগইন তথ্য:")
    print("   অ্যাডমিন  → মোবাইল: 01700000000  | পাসওয়ার্ড: admin123")
    print("   বিক্রেতা  → মোবাইল: 01711111111  | পাসওয়ার্ড: test123")
    print("   ক্রেতা    → মোবাইল: 01722222222  | পাসওয়ার্ড: test123")


if __name__ == "__main__":
    try:
        seed()
    finally:
        db.close()

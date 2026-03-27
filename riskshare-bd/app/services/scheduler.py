"""
RiskShare BD — Background Scheduler
প্রতি ঘণ্টায় মেয়াদোত্তীর্ণ চুক্তি স্বয়ংক্রিয়ভাবে পরিচালনা করে
"""

from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models import Contract, ContractStatus, Listing, ListingStatus
from app.services.contract import handle_seller_default, handle_buyer_default
import logging

logger = logging.getLogger(__name__)


def check_expired_contracts():
    """
    প্রতি ঘণ্টায় চলে:
    - delivery_deadline পার হয়ে গেছে কিনা চেক করে
    - বিক্রেতা ডেলিভারি না দিলে seller_default
    - ক্রেতা পণ্য না নিলে buyer_default
    """
    db: Session = SessionLocal()
    try:
        now = datetime.utcnow()
        overdue = (
            db.query(Contract)
            .filter(
                Contract.status == ContractStatus.ACTIVE,
                Contract.delivery_deadline < now,
            )
            .all()
        )

        for contract in overdue:
            logger.info(f"চুক্তি #{contract.id} মেয়াদোত্তীর্ণ — ডিফল্ট প্রক্রিয়া শুরু")
            # ব্যবসায়িক নিয়ম:
            # এই platform-এ seller-ই পণ্য আগে পাঠাবে,
            # তারপর buyer confirm করবে।
            # deadline পার → seller default ধরা হবে।
            handle_seller_default(db, contract)

        if overdue:
            logger.info(f"{len(overdue)}টি মেয়াদোত্তীর্ণ চুক্তি পরিচালনা করা হয়েছে")

    except Exception as e:
        logger.error(f"Scheduler error: {e}")
        db.rollback()
    finally:
        db.close()


def check_expired_listings():
    """
    বিড না পাওয়া listing স্বয়ংক্রিয়ভাবে expired করুন
    এবং বিক্রেতার জামানত মুক্ত করুন
    """
    from app.services.wallet import release_security

    db: Session = SessionLocal()
    try:
        now = datetime.utcnow()
        expired = (
            db.query(Listing)
            .filter(
                Listing.status == ListingStatus.ACTIVE,
                Listing.expires_at < now,
            )
            .all()
        )

        for listing in expired:
            listing.status = ListingStatus.EXPIRED
            release_security(
                db,
                listing.seller_id,
                listing.security_amount,
                f"Listing #{listing.id} মেয়াদোত্তীর্ণ — জামানত মুক্ত",
                ref_listing_id=listing.id,
            )
            logger.info(f"Listing #{listing.id} expired, জামানত মুক্ত")

        if expired:
            db.commit()

    except Exception as e:
        logger.error(f"Listing expiry scheduler error: {e}")
        db.rollback()
    finally:
        db.close()


def start_scheduler():
    scheduler = BackgroundScheduler()

    # প্রতি ঘণ্টায় চুক্তি চেক করুন
    scheduler.add_job(
        check_expired_contracts,
        trigger=IntervalTrigger(hours=1),
        id="check_contracts",
        name="মেয়াদোত্তীর্ণ চুক্তি পরিচালনা",
        replace_existing=True,
    )

    # প্রতি ৬ ঘণ্টায় listing চেক করুন
    scheduler.add_job(
        check_expired_listings,
        trigger=IntervalTrigger(hours=6),
        id="check_listings",
        name="মেয়াদোত্তীর্ণ listing পরিচালনা",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("Scheduler চালু হয়েছে")
    return scheduler

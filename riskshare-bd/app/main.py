"""
RiskShare BD — Main Application
বাংলাদেশের ব্যবসায়িক ঝুঁকি শেয়ারিং প্ল্যাটফর্ম
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.database import engine, Base
from app.routers import auth, admin, listings, bids, contracts, wallet, public
from app.services.scheduler import start_scheduler

# সব টেবিল তৈরি করুন
Base.metadata.create_all(bind=engine)

scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global scheduler
    scheduler = start_scheduler()
    print("✅ RiskShare BD চালু হয়েছে")
    print(f"📖 API Docs: http://localhost:8000/docs")
    yield
    # Shutdown
    if scheduler:
        scheduler.shutdown()
        print("🛑 Scheduler বন্ধ হয়েছে")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## RiskShare BD — বাংলাদেশের ব্যবসায়িক ঝুঁকি শেয়ারিং প্ল্যাটফর্ম

### মূল বৈশিষ্ট্য:
- **জামানত ব্যবস্থা**: প্রতিটি চুক্তিতে ১% জামানত
- **বিড সিস্টেম**: ক্রেতা দাম নিয়ে আলোচনা করতে পারবেন
- **স্বয়ংক্রিয় ডিফল্ট**: মেয়াদোত্তীর্ণ চুক্তিতে জামানত স্থানান্তর
- **সময় বৃদ্ধি**: ডেলিভারির সময় বাড়ানোর অনুরোধ
- **প্ল্যাটফর্ম ফি**: প্রতি ১,০০০ টাকায় ১ টাকা
    """,
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production-এ নির্দিষ্ট domain দিন
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(auth.router)
app.include_router(public.router)
app.include_router(listings.router)
app.include_router(bids.router)
app.include_router(contracts.router)
app.include_router(wallet.router)
app.include_router(admin.router)


@app.get("/", tags=["Root"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "চলছে ✅",
        "docs": "/docs",
        "message": "বাংলাদেশের ব্যবসায়িক ঝুঁকি শেয়ারিং প্ল্যাটফর্মে স্বাগতম"
    }


@app.get("/health", tags=["Root"])
def health():
    return {"status": "ok"}

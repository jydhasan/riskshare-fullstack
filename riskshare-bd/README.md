# ⚖️ RiskShare BD — বাংলাদেশের ব্যবসায়িক ঝুঁকি শেয়ারিং প্ল্যাটফর্ম

বাংলাদেশী ব্যবসায়ীদের জন্য একটি peer-to-peer মার্কেট ঝুঁকি শেয়ারিং প্ল্যাটফর্ম।
বিক্রেতা ও ক্রেতা উভয়ই জামানত দিয়ে পণ্যের ভবিষ্যৎ মূল্য নিশ্চিত করেন।

---

## 🏗️ প্রযুক্তি স্ট্যাক

| স্তর | প্রযুক্তি |
|------|-----------|
| Backend Framework | FastAPI (Python 3.12) |
| Database | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 |
| Migration | Alembic |
| Auth | JWT (python-jose) |
| Password | bcrypt (passlib) |
| Scheduler | APScheduler |
| Test | pytest + TestClient |
| Container | Docker + Docker Compose |

---

## 📁 প্রজেক্ট কাঠামো

```
riskshare-bd/
├── app/
│   ├── main.py              # FastAPI অ্যাপ এন্ট্রিপয়েন্ট
│   ├── config.py            # সেটিংস (.env থেকে)
│   ├── database.py          # DB সংযোগ
│   ├── models.py            # SQLAlchemy মডেল (সব টেবিল)
│   ├── schemas.py           # Pydantic স্কিমা
│   ├── routers/
│   │   ├── auth.py          # নিবন্ধন, লগইন
│   │   ├── admin.py         # অ্যাডমিন: অনুমোদন, জেলা, মার্কেট
│   │   ├── listings.py      # পণ্য অফার
│   │   ├── bids.py          # বিড করা ও সিদ্ধান্ত
│   │   ├── contracts.py     # চুক্তি, ডেলিভারি, সময় বৃদ্ধি
│   │   ├── wallet.py        # ওয়ালেট, জমা, উত্তোলন
│   │   └── public.py        # পাবলিক API
│   └── services/
│       ├── auth.py          # JWT, পাসওয়ার্ড, dependencies
│       ├── wallet.py        # আর্থিক লেনদেন লজিক
│       ├── contract.py      # চুক্তি লজিক, ডিফল্ট হ্যান্ডলিং
│       └── scheduler.py     # স্বয়ংক্রিয় মেয়াদ চেক
├── alembic/                 # ডেটাবেজ মাইগ্রেশন
├── tests/
│   └── test_main.py         # সম্পূর্ণ টেস্ট স্যুট
├── seed.py                  # প্রাথমিক ডেটা
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

---

## 🚀 চালু করার নিয়ম

### পদ্ধতি ১: Docker Compose (সহজ)

```bash
# রেপো ক্লোন করুন
git clone <repo-url>
cd riskshare-bd

# চালু করুন (DB + API + Seed একসাথে)
docker-compose up --build

# API: http://localhost:8000
# Docs: http://localhost:8000/docs
```

### পদ্ধতি ২: Local (ম্যানুয়াল)

```bash
# ১. PostgreSQL চালু করুন
# ২. ভার্চুয়াল এনভায়রনমেন্ট
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows

# ৩. ডিপেন্ডেন্সি ইনস্টল
pip install -r requirements.txt

# ৪. .env ফাইল তৈরি করুন
cp .env.example .env
# .env সম্পাদনা করুন — DATABASE_URL ও SECRET_KEY পরিবর্তন করুন

# ৫. ডেটাবেজ মাইগ্রেশন
alembic upgrade head

# ৬. প্রাথমিক ডেটা
python seed.py

# ৭. সার্ভার চালু করুন
uvicorn app.main:app --reload --port 8000
```

---

## 🔑 ডিফল্ট লগইন তথ্য

| ভূমিকা | মোবাইল | পাসওয়ার্ড |
|--------|--------|-----------|
| সুপার অ্যাডমিন | 01700000000 | admin123 |
| টেস্ট বিক্রেতা | 01711111111 | test123 |
| টেস্ট ক্রেতা | 01722222222 | test123 |

> ⚠️ Production-এ পাসওয়ার্ড পরিবর্তন করুন!

---

## 📡 API Endpoints

### Auth
| Method | URL | বিবরণ |
|--------|-----|-------|
| POST | `/api/auth/register` | নিবন্ধন |
| POST | `/api/auth/login` | লগইন → JWT Token |

### Public (লগইন ছাড়া)
| Method | URL | বিবরণ |
|--------|-----|-------|
| GET | `/api/public/zones` | সক্রিয় জেলা |
| GET | `/api/public/markets` | সক্রিয় মার্কেট |
| GET | `/api/public/product-types` | পণ্যের ধরন |
| GET | `/api/listings/` | সব লিস্টিং |

### Wallet
| Method | URL | বিবরণ |
|--------|-----|-------|
| GET | `/api/wallet/` | ব্যালেন্স দেখুন |
| POST | `/api/wallet/deposit` | জমা করুন |
| POST | `/api/wallet/withdraw` | উত্তোলন করুন |
| GET | `/api/wallet/transactions` | লেনদেন ইতিহাস |

### Listings (পণ্য অফার)
| Method | URL | বিবরণ |
|--------|-----|-------|
| POST | `/api/listings/` | পণ্য অফার দিন (বিক্রেতা) |
| GET | `/api/listings/my` | আমার অফার |
| DELETE | `/api/listings/{id}` | অফার বাতিল |

### Bids (বিড)
| Method | URL | বিবরণ |
|--------|-----|-------|
| POST | `/api/bids/` | বিড করুন (ক্রেতা) |
| GET | `/api/bids/my-sent` | আমার করা বিড |
| GET | `/api/bids/my-received` | পাওয়া বিড (বিক্রেতা) |
| PATCH | `/api/bids/{id}/resolve` | গ্রহণ/প্রত্যাখ্যান/পাল্টা অফার |

### Contracts (চুক্তি)
| Method | URL | বিবরণ |
|--------|-----|-------|
| GET | `/api/contracts/my` | আমার চুক্তি |
| POST | `/api/contracts/{id}/confirm-delivery` | ডেলিভারি নিশ্চিত |
| POST | `/api/contracts/{id}/request-extension` | সময় বৃদ্ধির অনুরোধ |
| PATCH | `/api/contracts/extensions/{id}/resolve` | সময় বৃদ্ধির সিদ্ধান্ত |

### Admin
| Method | URL | বিবরণ |
|--------|-----|-------|
| GET | `/api/admin/stats` | সার্বিক পরিসংখ্যান |
| GET | `/api/admin/pending-users` | অনুমোদন অপেক্ষমান |
| PATCH | `/api/admin/users/{id}/approve` | অনুমোদন/বাতিল |
| POST | `/api/admin/zones` | নতুন জেলা |
| PATCH | `/api/admin/zones/{id}` | জেলা সক্রিয়/নিষ্ক্রিয় |
| POST | `/api/admin/markets` | নতুন মার্কেট |
| POST | `/api/admin/product-types` | নতুন পণ্যের ধরন |
| GET | `/api/admin/revenue` | আয়ের বিস্তারিত |

---

## 🧪 টেস্ট চালানো

```bash
pytest tests/ -v
# অথবা নির্দিষ্ট ক্লাস:
pytest tests/test_main.py::TestBids -v
```

---

## 💼 ব্যবসায়িক নিয়ম সারসংক্ষেপ

### জামানত ব্যবস্থা
- বিক্রেতা পণ্য পোস্ট করলে **মূল্যের ১%** জামানত লক হয়
- ক্রেতা বিড করলে **বিডের ১%** জামানত লক হয়
- বিড গৃহীত না হলে জামানত **স্বয়ংক্রিয়ভাবে** ফেরত আসে

### ডিফল্ট নিয়ম
| পরিস্থিতি | ফলাফল |
|-----------|-------|
| বিক্রেতা সময়মতো দেয়নি | বিক্রেতার জামানত → ক্রেতা |
| ক্রেতা সময়মতো নেয়নি | ক্রেতার জামানত → বিক্রেতা |
| উভয় সফল হলে | উভয়ের জামানত মুক্ত |

### প্ল্যাটফর্ম আয়
- সফল চুক্তিতে **প্রতি ১,০০০ টাকায় ১ টাকা** ফি
- বাতিল বা ডিফল্টে কোনো ফি নেই

### ভৌগোলিক সীমাবদ্ধতা
- ব্যবহারকারী শুধুমাত্র **নিজের জেলার** মধ্যে লেনদেন করতে পারবেন
- একটি মার্কেটে **একাধিক পণ্যে** অংশগ্রহণ করা যাবে

---

## 🔒 Security Notes (Production)

```bash
# .env এ অবশ্যই পরিবর্তন করুন:
SECRET_KEY=<32+ char random string>
DATABASE_URL=<production DB URL>
DEBUG=False

# CORS সেট করুন app/main.py তে:
allow_origins=["https://yourdomain.com"]
```

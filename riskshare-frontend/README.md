# ⚖️ RiskShare BD — Frontend (React)

## চালু করার নিয়ম

### Development (সবচেয়ে সহজ)

```bash
cd riskshare-frontend

# ডিপেন্ডেন্সি ইনস্টল
npm install

# Dev server চালু করুন (backend localhost:8000 এ চলতে হবে)
npm start

# Browser: http://localhost:3000
```

> `package.json` এ `"proxy": "http://localhost:8000"` সেট আছে,
> তাই `/api/*` সব request স্বয়ংক্রিয়ভাবে backend এ যাবে।

---

### Docker দিয়ে (Backend এর সাথে একসাথে)

Backend এর `docker-compose.yml` এ এটা যোগ করুন:

```yaml
  frontend:
    build: ./riskshare-frontend
    container_name: riskshare_frontend
    ports:
      - "3000:80"
    depends_on:
      - api
```

তারপর:
```bash
docker-compose up --build
# http://localhost:3000
```

---

## পেজ সমূহ

| URL | বিবরণ |
|-----|-------|
| `/` | হোম — ব্যাখ্যা ও CTA |
| `/login` | লগইন |
| `/register` | নিবন্ধন |
| `/market` | পণ্য খুঁজুন, বিড করুন |
| `/dashboard` | ব্যবহারকারীর সব কিছু |
| `/admin` | অ্যাডমিন প্যানেল |

## ডিফল্ট লগইন

| | মোবাইল | পাসওয়ার্ড |
|--|--|--|
| অ্যাডমিন | 01700000000 | admin123 |
| বিক্রেতা | 01711111111 | test123 |
| ক্রেতা | 01722222222 | test123 |

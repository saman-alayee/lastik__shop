# آماده‌سازی Production — لاستیک بازار

## چک‌لیست قبل از انتشار

### ۱) سرور
- Ubuntu 22.04+
- Node.js 20+
- MySQL/MariaDB
- Nginx + Certbot
- PM2
- حداقل پیشنهادی: ۲ vCPU / ۴ GB RAM / ۸۰ GB SSD (+ ۲ GB Swap)

### ۲) Backend (`backend/.env`)
```env
NODE_ENV=production
PORT=3001
HOST=127.0.0.1
DATABASE_URL="mysql://USER:PASS@127.0.0.1:3306/DB_NAME"
REDIS_DISABLED=true
JWT_SECRET=<حداقل ۳۲ کاراکتر تصادفی قوی>
OTP_DEV_MODE=false
SMS_PROVIDER=melipayamak
MELIPAYAMAK_USERNAME=...
MELIPAYAMAK_API_KEY=...
MELIPAYAMAK_SENDER=...
MELIPAYAMAK_ADMIN_PHONES=09051770091
ZIBAL_MERCHANT=<کد مرچنت واقعی زیبال — نه zibal>
FRONTEND_URL=https://YOUR_DOMAIN
API_PUBLIC_URL=https://YOUR_DOMAIN
ZIBAL_CALLBACK_URL=https://YOUR_DOMAIN/api/payments/zibal/callback
CORS_ORIGIN=https://YOUR_DOMAIN
ADMIN_PHONES=09051770091
ADMIN_PASSWORD=<رمز قوی ادمین>
ORDER_FLOW=standard
```

### ۳) Frontend
```env
NUXT_PUBLIC_API_BASE=/api
NUXT_PUBLIC_SITE_URL=https://YOUR_DOMAIN
NUXT_PUBLIC_FORCE_DEMO_CATALOG=false
```

سپس:
```bash
cd frontend
npm ci
# SPA static output:
npx nuxi build
# خروجی قابل سرو: frontend/.output/public
```

فایل‌های `.output/public` را روی مسیر وب Nginx بریزید (نه نیاز به Node برای فرانت).

### ۴) Build و اجرا
```bash
cd backend
npm ci
npx prisma generate
npx prisma db push   # یا migrate deploy
npm run build
mkdir -p ../logs
cd ..
pm2 start ecosystem.config.cjs
pm2 save
```

### ۵) Nginx (خلاصه)
- `/` → static frontend
- `/api` و `/uploads` → `http://127.0.0.1:3001`
- HTTPS با Certbot

نمونه در `deploy/vps/nginx-kiaakala.conf` موجود است؛ دامنه و مسیرها را با پروژه فعلی هماهنگ کنید.

### ۶) امنیت
- `.env` را در گیت commit نکنید
- `OTP_DEV_MODE=false`
- JWT قوی
- مرچنت واقعی زیبال
- فایروال فقط 22 / 80 / 443
- بکاپ روزانه MySQL + `backend/uploads`

### ۷) تست دود پس از استقرار
1. `GET /api/health` → 200
2. صفحه اصلی و فروشگاه لود شود
3. ورود OTP پیامک شود
4. افزودن به سبد → چک‌اوت → ریدایرکت زیبال
5. آپلود تصویر در ادمین
6. پنل ادمین `/admin/login`

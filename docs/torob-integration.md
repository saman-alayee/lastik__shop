# اتصال RubberBazar به ترب

داکیومنت رسمی: [Torob-Sync Product API v3](https://github.com/torob/Torob-Sync/blob/main/product_api_v3.md)

پنل فروشگاه: `https://panel.torob.com/s/shopIntegrationGuide?instance_id=549505`

## آدرس‌هایی که در پنل ترب ثبت کنید

### ۱) حالت API (پیشنهادی / فروشگاه بزرگ)

```
https://rubberbazar.com/torob_api/v3/products
```

- متد: `POST`
- هدرها: `X-Torob-Token` + `X-Torob-Token-Version: 1`
- احراز هویت با کلید عمومی EdDSA ترب (پیاده‌سازی شده)

### ۲) حالت فید XML (ساده / گوگل شاپینگ)

```
https://rubberbazar.com/torob/feed.xml
```

این URL را در بخش افزودن فید پنل ترب وارد کنید.

## رفتار کاتالوگ

- فقط محصولات `isActive`
- موجودی صفر یا «فروش بسته» → `availability=false` و قیمت `0`
- قیمت‌ها به تومان
- لینک محصول: `https://rubberbazar.com/products/{slug}`
- تصاویر با URL مطلق

## تست محلی

```bash
cd backend
set TOROB_SKIP_AUTH=true
npm run dev
curl -X POST http://127.0.0.1:3001/torob_api/v3/products -H "Content-Type: application/json" -d "{\"page\":1,\"sort\":\"date_added_desc\"}"
curl http://127.0.0.1:3001/torob/feed.xml
```

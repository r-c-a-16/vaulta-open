# Vaulta | فولتا

مساحة تخزين شخصية مبنية فوق تيليجرام. ترفع ملفاتك من واجهة ويب أنيقة، وتُحفظ في حسابك على تيليجرام (الرسائل المحفوظة أو قناة خاصة).
Personal cloud storage on top of Telegram: a clean web UI, your files live in your own Telegram account.

> هذا المستودع **كود فقط**. لا يوجد سيرفر مشترك ولا مفاتيح. كل شخص ينشر نسخته الخاصة بحسابه الخاص.
> This repo is **code only**. There is no shared server and no keys. Everyone deploys their own copy with their own account.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/r-c-a-16/vaulta-open)

---

## العربية

### المميزات
- رفع وتحميل ملفات حتى 2GB (4GB مع تيليجرام Premium)
- مجلدات، بحث، ترتيب، عرض شبكي وقائمة، تحديد متعدد، نقل وحذف وإعادة تسمية
- معاينة الصور والفيديو والصوت وملفات PDF
- رفع بالسحب والإفلات ورفع مجلد كامل
- بطاقة المساحة (المستخدمة والمتبقية) ومؤشر حالة السيرفر
- واجهة عربية RTL بثيم فاتح، وملف HTML واحد بدون أدوات بناء
- بلا قاعدة بيانات: كل ملف رسالة في تيليجرام، واسمه ومجلده في الـ caption

### كيف يعمل
```
المتصفح (index.html)  ──►  السيرفر (main.py: FastAPI + Telethon)  ──►  تيليجرام
```
السيرفر يدخل حسابك عبر `SESSION_STRING` ويخزّن الملفات في `STORAGE_CHAT`. الواجهة تتكلم مع السيرفر بكلمة سر تحددها أنت.

### النشر (مرة واحدة)

**1) احصل على API_ID و API_HASH**
ادخل https://my.telegram.org ← API development tools ← أنشئ تطبيقاً.

**2) ولّد SESSION_STRING** على جهازك (أو Termux):
```bash
pip install telethon
python gen_session.py
```
> `SESSION_STRING` يعطي وصولاً كاملاً لحسابك. لا تنشره ولا ترفعه على GitHub.

**3) انشر السيرفر على Render**
اعمل Fork لهذا المستودع، ثم في Render: New ← Blueprint ← اختر المستودع (يقرأ `render.yaml` تلقائياً). أو يدوياً:
- Build: `pip install -r requirements.txt`
- Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Environment: `API_ID` · `API_HASH` · `SESSION_STRING` · `APP_PASSWORD` (كلمة سر قوية) · `STORAGE_CHAT` (`me` أو رقم قناة)

بعد النشر افتح رابط Render، فالسيرفر يقدّم الواجهة من نفس الرابط.

**4) (اختياري) واجهة على رابط آخر**
ارفع `index.html` وحده على Cloudflare Pages أو GitHub Pages، وعند الدخول ضع رابط سيرفرك في خانة "رابط السيرفر".

### التشغيل محلياً
```bash
cp .env.example .env        # املأ القيم
pip install -r requirements.txt
set -a; . ./.env; set +a
uvicorn main:app --port 8000
```
ثم افتح http://localhost:8000

### التخصيص
- **السعة المعروضة:** في `index.html` غيّر `const QUOTA=1024**4;` (تيليجرام نفسه بلا حد فعلي، والرقم للعرض فقط)
- **الألوان:** المتغيرات في أول `<style>` (`--ac` هو اللون الأساسي)
- **الشعار:** مضمّن في `index.html` كثابت `LOGO`، استبدله بصورتك (PNG بصيغة base64)
- **رابط سيرفر مسبق:** غيّر `const DEFAULT_API=""`

### الأمان (اقرأه قبل النشر)
- اجعل `APP_PASSWORD` قوية وطويلة. من يعرفها يصل لكل ملفاتك.
- لا ترفع `.env` أو `SESSION_STRING` أبداً. الملف `.gitignore` يستثني `.env`.
- الواجهة تمرر رمز الدخول في الرابط لعرض الصور والفيديو، فلا تشارك روابط الصفحات التي تفتحها.
- CORS مفتوح (`*`) لأن الدخول برمز Bearer بلا كوكيز. إن أردت تقييده بنطاقك، عدّل `allow_origins` في `main.py`.
- هذا المشروع للاستعمال الشخصي. افحص شروط استخدام تيليجرام، فالاستعمال المفرط (تيرابايتات) قد يعرّض الحساب للتقييد. احتفظ بنسخة احتياطية لما هو مهم. المشروع غير تابع لتيليجرام ولا مدعوم منه.

### ملاحظات
- Render المجاني ينام بعد ~15 دقيقة من عدم الاستعمال، وأول دخول قد يأخذ دقيقة.
- الملفات الكبيرة تمر مؤقتاً على قرص السيرفر قبل تيليجرام، وقد لا تتسع في الخطط المجانية.
- لا تعدّل الـ captions بصيغة JSON يدوياً في تيليجرام، فهي التي تحفظ الأسماء والمجلدات.

### المساهمة
المشاريع المفتوحة ترحب بك: Fork ← عدّل ← Pull Request. أفكار: رفع مجزأ للملفات الأكبر من 2GB، مشاركة ملف برابط مؤقت، سلة محذوفات، دعم لغات أخرى.

---

## English

**Vaulta** stores your files in your own Telegram account (Saved Messages or a private channel) behind a clean web UI. Python backend (FastAPI + Telethon/MTProto), single-file HTML frontend, no database, no build step.

### Features
- Upload/download up to 2 GB per file (4 GB with Telegram Premium)
- Folders, search, sort, grid/list view, multi-select, move/rename/delete
- Preview images, video, audio and PDF; drag & drop and folder upload
- Storage card (used / remaining, nominal quota) and live server status
- Arabic RTL, light theme, one HTML file

### Deploy
1. Get `API_ID` and `API_HASH` from https://my.telegram.org (API development tools).
2. Run `python gen_session.py` locally to get a `SESSION_STRING`. **Treat it like a password.**
3. Fork this repo, then on Render choose **New → Blueprint** (reads `render.yaml`), or create a Web Service with:
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - Env: `API_ID`, `API_HASH`, `SESSION_STRING`, `APP_PASSWORD`, `STORAGE_CHAT` (`me` or a channel id)
4. Open the Render URL. Optionally host `index.html` on Cloudflare/GitHub Pages and enter your server URL at login.

Run locally: copy `.env.example` to `.env`, fill it in, then `set -a; . ./.env; set +a; uvicorn main:app --port 8000`.

### Configuration
`QUOTA` (displayed capacity) and `DEFAULT_API` (prefilled server URL) are constants at the top of the script in `index.html`. Colors are CSS variables at the top of the stylesheet.

### Security
Use a strong `APP_PASSWORD`, never commit `.env` or `SESSION_STRING`, and note that media previews pass the session token in the URL. Personal use only: review Telegram's Terms of Service. Not affiliated with or endorsed by Telegram.

### License
[MIT](LICENSE)

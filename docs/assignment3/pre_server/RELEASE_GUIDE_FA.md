# ‏نشر، Digest و بازتولید

‏هیچ Push یا Login در PRE-SERVER انجام نشده است. مقصدها جای‌خالی‌اند و باید با repository مجاز واقعی جایگزین شوند. گیت‌های Live هنوز بازند. Source اصلی بدون `.git` هم قابل اجراست؛ Bundle برای بازیابی تاریخچه است و Patch روی Source نهایی دوباره اعمال نشود.

## ‏Git و تاریخچه

‏از ریشه بسته، با Git موجود:

```bash
git clone git/A3_PRE_SERVER_HISTORY.bundle recovered-a3
cd recovered-a3
git switch fix/assignment3-pre-server
```

‏برای اتصال به مقصد تأییدشده، فقط پس از مجوز صریح Push:

```bash
git remote add delivery https://github.com/OWNER/REPOSITORY.git
git push delivery fix/assignment3-pre-server
```

‏OWNER/REPOSITORY نمونه‌اند؛ remote مبهم یا main را تغییر ندهید. احراز هویت از credential manager/SSH مجاز باشد؛ Token در URL، چت، تاریخچه Shell یا ZIP قرار نگیرد. در این بسته Origin قدیمی فقط Bundle ورودی محلی بوده است، نه GitHub متصل.

## ‏Docker Hub؛ همان Image آزموده‌شده

‏اجرای کامل `run_w2.sh --keep-running` یک Tag تازه برای همان Run می‌سازد. پس از استقرار، Image ID و Reference و Ready بودن تمام workloadها تطبیق داده می‌شوند. Source Fingerprint شامل Dockerfile، requirements، constraints و کد/config بسته است. پس از E01–E07، SEC و scrape چهار سرویس، همان proof دوباره بررسی می‌شود. `--existing` بدون binding Image مجوز نشر نیست.

‏دستور نشر فقط با مقصد و Login امن تأییدشده:

```bash
IMAGE_REF=OWNER/REPOSITORY:IMMUTABLE_RELEASE_TAG \
VERIFIED_EVIDENCE_DIR=evidence/live/runs/ACTUAL_RUN_DIRECTORY \
bash scripts/assignment3/publish.sh
```

‏Script شواهد ریز هر E، Summary، امنیت، Metrics، Image proof و Source فعلی را کنترل می‌کند. صرف exit=0 یا یک JSON دارای عبارت PASS_LIVE کافی نیست. Source تغییریافته یا Image ID نامشخص رد می‌شود. Image دوباره Build نمی‌شود؛ همان ID محلی Tag/Push می‌شود. اگر daemon یا Image محلی پس از گیت از دست رفت، نتیجه قبلی را به Build تازه نسبت ندهید؛ دوباره آزمون لازم است.

‏بعد از Push، RepoDigest واقعی را ثبت و جای `OWNER/REPOSITORY@sha256:REAL_DIGEST` قرار دهید:

```bash
BANK_IMAGE_REF=OWNER/REPOSITORY@sha256:REAL_DIGEST \
  python scripts/assignment3/render.py
```

‏این کار فقط فایل Manifest را تولید می‌کند؛ انتشار/استقرار جدید خودکار نیست. پیش از apply، Guard و server dry-run، rollout و Smoke/Oracle مربوط را اجرا کنید. Local config digest و Registry manifest digest ممکن است دو شناسه متفاوت باشند؛ نگاشت معتبر را ثبت کنید و تطابق را از تشابه ظاهر آن‌ها نتیجه نگیرید. Profile آزمایشی را بدون برنامه به Image جدید یا Tag mutable برنگردانید.

## ‏بازتولید و محدودیت‌ها

‏constraints-runtime.txt هجده وابستگی Runtime نصب‌شده و آزموده‌شده در Linux/Python 3.12 را Pin می‌کند؛ resolver dry-run موفق است. Dockerfile همین constraints را استفاده می‌کند، اما Build در این مرحله اجرا نشده است. Base Imageهای نسخه‌دار همچنان ممکن است tag متغیر باشند؛ Digest عمومی دیده‌شده فقط candidate است تا همان Image واقعاً Build و تست شود. Hash و پلتفرم‌های مشاهده‌شده در evidence/pre_server/dependencies/official-check.json ثبت‌اند.

‏ورک‌فلو `.github/workflows/pre-server.yml` برای Regression/Static QA آماده است، ولی GitHub CI اجرا نشده و هیچ اعتبارنامه یا Publish در آن نیست. از موفقیت آفلاین، موفقیت CI یا Kubernetes نتیجه نگیرید.

## ‏بازسازی گزارش بعد از Live؛ بدون بازگشت به Work

‏ابزارهای گزارش برای بانکداری لازم نیستند. روی Host مجاز، در صورت نبود آن‌ها، نصب زیر صریحاً Host را تغییر می‌دهد:

```bash
sudo apt-get install -y pandoc poppler-utils
.w2-venv/bin/python -m pip install -r requirements-report.txt
.w2-venv/bin/python scripts/assignment3/build_pre_server_report.py \
  --live-run evidence/live/runs/ACTUAL_RUN_DIRECTORY
.w2-venv/bin/python -m weasyprint \
  docs/assignment3/pre_server/TECHNICAL_REPORT_FA.html \
  docs/assignment3/pre_server/TECHNICAL_REPORT_FA.pdf
pdfinfo docs/assignment3/pre_server/TECHNICAL_REPORT_FA.pdf
```

‏قبل از تغییر گزارش، نسخه قبلی را در مسیر آرشیو جدید حفظ کنید. پس از چاپ، فارسی/RTL و تعداد صفحه حداکثر ۱۵ را با رندر تصویری بررسی کنید. ورودی Live نامعتبر پذیرفته نمی‌شود؛ اگر قالب Image ID متفاوت است یا Metrics/ریز Eها نیستند، ابتدا همان مشکل را حل و دوباره شاهد تولید کنید. افزودن ضمیمه معتبر Live، اجرا‌نشدن تاریخی کارهای Kubernetes در دور آفلاین را پاک یا بازنویسی نمی‌کند.

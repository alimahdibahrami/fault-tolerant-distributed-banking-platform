# ‏یافته‌ها و تغییرات مستقل PRE-SERVER

‏Baseline واقعی تحویل W2 برابر `0238aca7e531807f7233a6b19f6c43d17f543486` است؛ `d441af6` Commit اصلی کد پیش از Commit مستندات بود. Snapshot ورودی با نسخه کامل W2 در همه فایل‌های موجود برابر بود. فونت حذف‌شده از Snapshot از تاریخچه اصلی و همراه مجوز موجود بازیابی شد. هیچ Patch قدیمی دوباره روی Source اعمال نشد.

| یافته | تغییر کوچک / دلیل | Regression / مرز |
|---|---|---|
| Gateway پاسخ مالی را به اندازه کافی به درخواست نمی‌بست | UUID و تصمیم و Ackهای Commit کنترل؛ Abort و Status نامرتبط رد؛ local keyed reply ID کنترل | test_finance.py؛ پاسخ نامعتبر به UNKNOWN_OUTCOME می‌رود؛ DB/Journal تغییر نکرد |
| امکان اشتباه context هم‌نام و namespace بی‌برچسب | Guard Profile/Node/Namespace، حتی در bootstrap؛ Collection فقط پس از scope معتبر | test_scope_privacy.py؛ کلاستر واقعی هنوز اجرا نشده |
| شکست جزئی Deploy و Collector می‌توانست cleanup را ناقص کند | مراحل start/build/secrets/deploy مجزا؛ finally مستقل برای Forward، export و stop احرازشده؛ interrupt ثبت می‌شود | test_runner_lifecycle.py، mock خطاهای build/deploy/experiment/collection/interrupt |
| تداخل نام پوشه Run در یک ثانیه | microsecond + UUID؛ خروجی فقط زیر evidence؛ بازنویسی Run قدیمی رد | دو اجرا با ساعت ثابت و دو summary مستقل |
| Tag ثابت و ID میزبان، نسخه در حال اجرا را کافی اثبات نمی‌کرد | Tag یکتا، Reference/Ready/Image ID چهار workload، Fingerprint و کنترل دوباره بعد آزمون | test_release_manifest.py؛ قالب CRI ناشناخته fail-closed؛ Publish همان ID بدون Build تازه |
| متریک زنده در زنجیره پذیرش کامل الزام نشده بود | scrape چهار سرویس و State Coordinator؛ live proof بدون metrics رد می‌شود | کد/قرارداد آماده؛ scrape واقعی LIVE_PENDING |
| Collector می‌توانست فایل نامنتظر یا symlink را export کند | allowlist، حذف symlink/hidden path، Redact JSON دارای prefix و PEM | test_scope_privacy.py؛ هیچ credential واقعی برای تست استفاده نشد |
| Partial Secret و Namespace تازه | ensure-secrets؛ ساخت فقط bootstrap کامل بدون credential قبلی؛ حالت ناقص توقف | تطبیق مسیر خطا و Guard؛ live API رفتار نیازمند سرور |
| Pin گذراهای Python مشخص نبود | constraints-runtime.txt از ۱۸ نسخه نصب و تست‌شده، بدون upgrade؛ استفاده در Dockerfile | resolver dry-run + pytest؛ Docker Build هنوز اجرا نشده |
| bash -n چند فایل، همه را مستقل بررسی نمی‌کرد | حلقه syntax برای تک‌تک shellهای assignment3 | خروجی command ledger نهایی؛ shellها اجرا نشدند |
| Matrix برای نتیجه تازه نیاز به ویرایش دستی داشت | ابزار matrix_from_evidence، خواندن ریزشواهد، Security/Metrics، Image/Source binding | بدون --live-run همه Liveها BLOCKED_ENV؛ override وضعیت وجود ندارد |
| اسناد اولین Host و آینده ناقص بود | SERVER_FIRST_RUN، Operations، Troubleshooting، Release، Version ADR، Oracle، Demo و Bonus design | اسناد/قالب‌ها آماده؛ دستورات تغییر Host در Work اجرا نشدند |

## ‏آزمون نگرانی Sync Replay

‏در یک آزمایش واقعی، ابتدا Prepared ساخته شد، Standby replay متوقف و Commit اصلی و Duplicate هم‌زمان ارسال شدند. Commit اصلی منتظر ماند و Duplicate پاسخ موفق زودهنگام نداد؛ پس از Resume، Retry COMMITTED بود. منبع PostgreSQL 17 در twophase.c نیز انتظار Sync قبل از خروج از ProcArray را توضیح می‌دهد. چون نگرانی با این شواهد تأیید نشد، تغییر حدسی در الگوریتم Commit/Receipt انجام نشد. این نتیجه RPO مربوط به VM loss یا اپراتور نیست.

## ‏شکست‌ها و اصلاح در همین مأموریت

- دو آزمون fixture تاریخی بعد از Guard سخت‌گیرانه Gateway رد شدند؛ Fake Coordinator، UUID/ack قرارداد واقعی را کامل نمی‌داد. fixture اصلاح شد، نه معیار مالی. لاگ اولیه FAIL حفظ شد.
- اجرای exploratory از فایل موقت ابتدا مسیر نسبی __file__ نامناسب داشت و قبل از شروع DB متوقف شد؛ مسیر اصلاح و آزمون asserted داخل local_lab.py قرار گرفت. نتیجه نهایی فقط از postgres-final محاسبه می‌شود.
- فرمان اولیه بررسی checksum به اشتباه نام SHA256SUMS.txt را به‌جای SHA256SUMS هدف گرفته بود؛ گیت فقط خروجی فرمان صحیح در release_checks/vendor.log است. این ایراد ابزار بررسی بود، نه تغییر vendor.

‏CI آماده ولی اجرا نشده است؛ نشر، ویدیو و Kubernetes همچنان Pending/Blocked هستند. هیچ ورودی/شاهد W1 یا W2 برای سبزشدن این مرحله تغییر نکرد.

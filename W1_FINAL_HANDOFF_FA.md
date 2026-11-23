# ‏تحویل نهایی W1 — تکلیف سوم سیستم‌های توزیع‌شده

‏تاریخ: ۲۴ نوامبر ۲۰۲۶، تهران. وضعیت نهایی: **CORE_IMPLEMENTED_VERIFICATION_BLOCKED**؛ این تحویل گواه CORE_VERIFIED نیست. بونوس‌های تکلیف سوم پیاده‌سازی نشده‌اند.

## ‏آنچه تحویل شده است

‏سورس A2 مستقیماً توسعه یافته است: مسیریابی از Service DNS، Receipt اتمیک و Idempotency برای mutationهای محلی، الزام UUID برای Clientهای A3، Readiness مستقل از Liveness، سنجش Primary و Standby همگام، جلوگیری از نویسنده هم‌زمان Journal، متریک HTTP و State تراکنش و اجرای I/O مالی در Thread Pool. CLI نیز UUID را پیش از ارسال نمایش می‌دهد، گزینه --transaction-id برای Retry و فرمان status دارد.

‏Manifestهای قابل بازتولید شامل دو شارد با دو Replica اپلیکیشن و دو instance PostgreSQL واقعی در هر شارد، Gateway، Coordinator تک‌نمونه با PVC، ConfigMap، Migration Job، HPA، PDB، NodePort و NetworkPolicy هستند. CloudNativePG 1.27.4 به صورت vendored با هش همراه است. تنظیم Sync strict عمداً در نبود Standby پاسخ Commit را متوقف می‌کند. Single Writer اپراتور در Kubernetes هنوز تأیید عملی نشده است.

## ‏نتایج واقعی

| بررسی | نتیجه | شاهد |
|---|---|---|
| هش تمام ورودی‌ها | PASS | inputs-checksums.log در evidence/w1 |
| Baseline A2 | ۲۶۳ PASS | baseline-core-pytest.log |
| Regression نهایی + هفت تست A3 | ۲۷۰ PASS، یک هشدار ثالث | final-pytest.log |
| A1 در کپی مستقل | ۳۸ PASS با وابستگی‌های محیط A2 | a1-regression.log |
| PostgreSQL واقعی | هفت گروه PASS | local-postgres/results.json |
| CRD آفلاین CNPG | دو Cluster معتبر، ۲۵ Resource خوانده شد | manifest-validation.json |
| E01–E07 روی Kubernetes | BLOCKED_ENV | evidence/assignment3/E01.json تا E07.json |
| Build Image | BLOCKED_ENV؛ اجرا نشده | environment.json |
| انتشار GitHub/Docker Hub | BLOCKED_EXTERNAL؛ اتصال مجاز موجود نبود | environment.json؛ git-provenance.txt |
| NetworkPolicy enforced، HPA، Rollout واقعی | BLOCKED_ENV | Summary و Acceptance Matrix |
| ویدیوی دمو | NOT_RUN؛ سناریو تحویل شد | DEMO_FA.md |

‏همه شواهد جدول، مگر موارد با مسیر صریح، در evidence/w1 هستند. تست محلی از PostgreSQL 17.12 استفاده می‌کند؛ Image Manifest برابر PostgreSQL 17.6 است. هیچ تست محلی، جایگزین آزمایش Minikube نیست.

‏هفت گروه محلی شامل Seed تکرارپذیر، Retry موازی عملیات محلی و تعارض UUID، ۹۰ عملیات مختلط با معادله پول، Crash فرایند Coordinator در سه gate، توقف پاسخ بدون Standby و افت Readiness، قرارداد HTTP با DB واقعی، و حفظ Receipt/Prepared در ارتقای Standby است. SQL و Replication واقعی‌اند؛ HTTP قرارداد از ASGI و موتور از MockTransport برای رساندن درخواست استفاده می‌کند. جزئیات Transport در شواهد ثبت شده است.

## ‏نقشه فایل‌ها

- `README.md`: نقطه ورود جاری A3؛ README قبلی در `README_A2_HISTORY.md` حفظ شده است.
- `bank_platform/` و `database/`: کد و Schema مشتق از A2.
- `k8s/banking.yaml` و `k8s/vendor/`: منابع استقرار و اپراتور تثبیت‌شده.
- `scripts/assignment3/cluster.sh`: up/build/deploy/status/access/down؛ down فقط پروفایل را متوقف می‌کند.
- `scripts/assignment3/experiments.py`: Runner هفت آزمایش با Snapshot DB و خروجی Summary دوفرمتی.
- `scripts/assignment3/security.py`: بررسی مثبت/منفی Policy؛ هنوز اجرا نشده است.
- `scripts/assignment3/local_lab.py`: آزمایش مستقل PostgreSQL واقعی و Crashهای فرایندی.
- `scripts/assignment3/check.sh`: Regression، CRD، Syntax و Compile.
- `docs/assignment3/`: گزارش ۸ صفحه‌ای PDF همراه HTML/Markdown، Runbook، Demo، ADR، ماتریس پذیرش JSON/CSV/MD و چک‌لیست W2.
- پوشه `reference` در ریشه بسته: ورودی‌های اصلی بدون تغییر و قرارداد مأموریت.
- پوشه `git` در ریشه بسته: Bundle تاریخچه، Patch نسبت به Export A2 و فهرست Commitها.

## ‏شروع در محیط مقصد

‏در ریشه source و Bash:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-assignment3.txt
bash scripts/assignment3/check.sh
bash scripts/assignment3/cluster.sh up
bash scripts/assignment3/cluster.sh status
# در ترمینال مستقل باز بماند:
bash scripts/assignment3/cluster.sh access
# در ترمینال دیگر:
python3 scripts/assignment3/experiments.py
python3 scripts/assignment3/security.py > evidence/assignment3/security.json
```

‏Runbook تمام پیش‌نیازها و فرمان‌های DB را دارد. اعتبار Secret موجود را بی‌دلیل عوض نکنید. برای توقف قابل بازیابی از `cluster.sh down` استفاده کنید؛ Namespace و PVC را حذف نکنید.

## ‏Git و بازگردانی

‏ورودی `.git` نداشت؛ Branch محلی `feat/assignment3-kubernetes` ساخته شد. Remote متصل وجود ندارد و Push/Merge انجام نشده است. Commitهای دقیق در `evidence/w1/git-provenance.txt` و `git/A3_W1.commits.txt` قرار دارند. Bundle با فرمان زیر یک مخزن دارای تاریخچه می‌سازد:

```bash
git clone ../git/A3_W1_HISTORY.bundle recovered-a3
# مسیر Bundle را مطابق محل فعلی خود تنظیم کنید.
```

‏Patch از Commit پایه Import A2 به Commit نهایی تولید شده است. آن را روی کپی تمیز Export A2 با `git apply --check` و سپس `git apply` اعمال کنید؛ برای برگشت از `git apply -R` استفاده شود. Patch روی سورس نهایی دوباره اعمال نشود. این بازگردانی فایل‌های کد است؛ Schema و Journal مالی نباید بدون برنامه به نسخه قدیمی برگردانده شوند. جدول Receipt به صورت افزایشی اضافه شده و حذف آن تضمین Retry را از بین می‌برد.

## ‏ریسک‌های باز برای W2

‏اعتبارسنجی Live Admission اپراتور، دسترسی non-root به PVC Journal، failover ایمن و تک‌نویسندگی DB، Prepared Transaction پس از failover اپراتور، Service Endpointها، enforce شدن Policy، HPA و Rollout همگی نیازمند اجرای کلاسترند. quorum failover نسخه 1.27 آزمایشی است. Image اپلیکیشن هنوز Build یا منتشر نشده و Digest واقعی در اختیار نیست.

‏فضای UUID بین شاردها و بین مسیر Local و Coordinator یک Registry سراسری ندارد؛ قرارداد Client الزام می‌کند UUID تازه برای هر عملیات منطقی بسازد و فقط Payload یکسان را با همان UUID تکرار کند. حالت Compose قدیمی درخواست بدون UUID را می‌پذیرد و در آن حالت Idempotency ادعا نمی‌شود. تحمل از دست رفتن Node/دیسک و HA Coordinator در دامنه این تحویل نیست.

‏**یک اقدام لازم برای ادامه:** همین بسته را در محیط آزمایشی دارای Docker و Minikube اجرا کنید تا Runner شواهد E01–E07 و Security را تولید کند. برای این کار نیازی به ارسال رمز یا توکن در گفت‌وگو نیست. پس از رفع این بلاکر، اعتبارسنجی و سپس انتشار از حساب مجاز انجام شود.

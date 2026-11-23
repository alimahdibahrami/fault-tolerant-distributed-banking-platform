# ‏تحویل نهایی W2 — ممیزی و تکمیل تکلیف سوم

```text
STATUS: VERIFICATION_BLOCKED
W1_BASELINE_COMMIT: 1db657c
W1_BASELINE_SHA256: 732fb75794ca247c2ce982a98f19e5082426b2227c0c7fa9f697efc45d4647c3
W2_BRANCH: fix/assignment3-w2
W2_CODE_COMMIT: d441af6
```

‏تاریخ: ۲۴ نوامبر ۲۰۲۶، تهران. Core هنوز پذیرش Live ندارد؛ این مأموریت برچسب CORE_VERIFIED نمی‌گیرد. بونوس‌های B1/B2 اجرا نشده‌اند. ورودی W1 بدون تغییر استخراج، ۲۴۲ فایل آن تأیید و Branch W2 از تاریخچه همان Bundle ساخته شد؛ پروژه از نو نوشته نشد.

## ‏نتیجه تازه و قابل استناد

| قلم | نتیجه واقعی | شاهد نسبت به source |
|---|---|---|
| Baseline W1 | ۲۷۰ PASS_LOCAL | evidence/w2/baseline-pytest.log |
| سورس نهایی و ۱۸ تست تازه | ۲۸۸ PASS_LOCAL؛ یک هشدار ثالث | evidence/w2/final-pytest.log |
| مرجع A1 در کپی مستقل | ۳۸ PASS_LOCAL با محیط وابستگی A2 | evidence/w2/a1-regression.log |
| PostgreSQL 17.12 واقعی | ۸ گروه PASS_LOCAL | evidence/w2/postgres-release/results.json |
| Schema آفلاین CNPG | ۲ Cluster معتبر؛ ۲۵ Resource | evidence/w2/manifests.json |
| Syntax / compile / patch / package | نتایج مستقل در فایل‌های شاهد | evidence/w2/ و SHA256SUMS ریشه بسته |
| Docker/containerd، Build و Minikube | تلاش واقعی؛ BLOCKED_ENV | evidence/w2/docker-daemon-attempt.json؛ runtime-after-install.json |
| اجرای Toolkit و جمع‌آوری ZIP | مسیر بلاکر واقعاً اجرا شد | evidence/w2/toolkit-verified-blocker/؛ فایل EVIDENCE.zip کنار آن |
| گزارش و سناریوی دمو | PDF فارسی ۹ صفحه، MD/HTML و راهنما آماده | docs/assignment3/ |
| ویدیوی واقعی | NOT_RUN | docs/assignment3/DEMO_FA.md |

‏هشت گروه DB شامل Seed بدون Reset، Retry عملیات محلی، هم‌زمانی و پول، سه Crash فرایندی Coordinator، قطع Standby و افت Readiness، قرارداد ASGI با DB، مشخص‌کردن دامنه UUID و توقف Coordinator با Prepared دوطرفه هنگام ارتقای DB هستند. SQL و WAL و فرایندها واقعی‌اند؛ ارسال فراخوانی‌ها از MockTransport/ASGI استفاده می‌کند و معادل Kubernetes نیست.

## ‏وضعیت هر الزام و آزمایش

| شناسه | الزام | وضعیت |
|---|---|---|
| C01 | Deployment، DNS، Storage و ورودی | BLOCKED_ENV |
| C02 | Primary/Standby پایدار، Failover و Single Writer اپراتور | BLOCKED_ENV |
| C03 | Self-healing و Probeهای زنده | BLOCKED_ENV |
| C04 | HPA خودکار زیر بار | BLOCKED_ENV |
| C05 | Rolling Update و Rollback زیر بار | BLOCKED_ENV |
| C06 | Config/Secret، امنیت enforce‌شده و مشاهده‌پذیری کلاستر | BLOCKED_ENV |
| C07 | تضمین صحت تراکنش هنگام تغییرات کلاستر | BLOCKED_ENV |
| E01 | Application Pod Failure | BLOCKED_ENV |
| E02 | Primary Database Failure | BLOCKED_ENV |
| E03 | Concurrent Transactions | BLOCKED_ENV |
| E04 | Coordinator Interruption | BLOCKED_ENV |
| E05 | Autoscaling Under Load | BLOCKED_ENV |
| E06 | Rolling Update Under Load | BLOCKED_ENV |
| E07 | Repeated Client Requests | BLOCKED_ENV |
| SEC | NetworkPolicy مثبت/منفی | BLOCKED_ENV |
| HUB | نشر Docker Hub | BLOCKED_EXTERNAL |
| GITHUB | نشر Remote | BLOCKED_EXTERNAL |
| DOC | گزارش و راهنمای دمو | PASS_LOCAL |
| VIDEO | ضبط ویدیوی واقعی | NOT_RUN |

‏برای هر گیت، مسیر کد، فرمان و شاهد در `docs/assignment3/ACCEPTANCE_MATRIX.json/csv/md` ثبت شده است. باقی‌ماندن گیت‌ها نتیجه مانع اجرای کلاستر است؛ PASS محلی جایگزین آن‌ها نشده است.

## ‏تغییرات اصلی نسبت به W1

‏Recovery اولیه Coordinator به task پس‌زمینه منتقل شد؛ Liveness مستقل است و درخواست مالی تازه تا پایان sweep پذیرفته نمی‌شود. خطای موقت sweep Retry دارد. قفل Journal حتی پس از شکست Startup آزاد می‌شود؛ مشکل W1 با Traceback نگه‌داشته‌شده مستقلاً بازتولید شد. Histogram Duration، آخرین Readiness و Inflight و شمارنده خطاهای 500 اضافه شدند.

‏Runner بقای ردیف کامل Receipt، Payload درخواست، هر حساب، Prepared و legهای 2PC را کنترل می‌کند. E02 برای هر دو شارد و با تصمیم COMMIT پایدار و دو Prepared آماده شد. بار مالی HPA/Update تا پایان رویداد ادامه دارد. E06 release یکتا، Event واقعی Readiness 404 و Rollback در finally دارد. Probe مثبت Security از Gateway موجود اجرا می‌شود تا Pod آزمایش عضو Service بیرونی نشود.

‏Preflight، نصب clientهای Pinشده، اجرای یک‌فرمانی با Port Forward تحت مالکیت خودش و Collector با خروجی ZIP افزوده شدند. خطای واقعی docker info --format با کد صفر و Server خالی تشخیص و اصلاح شد. Evidence مسیر تازه دارد و بازنویسی نمی‌شود. نشر Image فقط با شواهد Live موفق و همان Image ID انجام می‌شود و Build مجدد ندارد. جزئیات ۱۴ یافته در `W2_FINDINGS_FA.md` است.

## ‏ایمنی داده و ریسک‌های باز

| موضوع | تصمیم / وضعیت |
|---|---|
| Failover اپراتور و Single Writer | Blocked؛ تست محلی Primary واقعاً متوقف و Standby بازسازی شد، اما اپراتور اجرا نشده |
| Journal non-root روی PVC | Blocked؛ قفل و Recovery محلی موفق، UID/fsGroup و PVC نیازمند Live |
| UUID سراسری | Open؛ همان UUID در Local-A/Local-B/Coordinator برای درخواست متفاوت پذیرفته می‌شود. Retry همان Payload در همان دامنه یک اثر دارد |
| StatefulSet | توضیح معماری Resolved؛ CNPG Custom Pod Controller دارد. مشاهده Cluster/Pod/PVC واقعی هنوز Blocked |
| امنیت CNI و HPA/Rollout | Blocked؛ YAML/Runner و آزمون‌های محلی جای enforce شدن واقعی را نمی‌گیرند |
| نسخه اپراتور | Pin W1 حفظ شد؛ 1.27.4 خارج از پشتیبانی است، ارتقای بدون محیط تست انجام نشد |

‏هیچ Volume/PVC مهمی حذف نشد؛ موجودی یا تصمیم 2PC برای ترمیم نتیجه دستی عوض نشد. فرایندهای DB آزمایش در پوشه‌های موقت مستقل ساخته و متوقف شدند. Secret یا kubeconfig واقعی ساخته/دریافت/آرشیو نشد. مقصدی برای Push مشخص نبود و Push/Merge انجام نشد.

## ‏فایل‌ها، بازگردانی و شروع

‏`README.md` نقطه ورود جاری، `docs/assignment3/RUNBOOK_FA.md` راهنمای کامل و `DEMO_FA.md` سناریوی حداکثر بیست دقیقه است. شواهد W1 از W2 مجزا هستند. در ریشه ZIP، reference شامل مأموریت‌ها، PDF رسمی و ZIP اصلی W1 است؛ git شامل Bundle کامل، Patch W2 نسبت به W1، Patch تجمعی نسبت به A2 و Commitهاست. Patch روی سورس نهایی دوباره اعمال نشود.

‏برای بازیابی تاریخچه، از ریشه بسته:

```bash
git clone git/A3_W2_HISTORY.bundle recovered-a3
cd recovered-a3
git switch fix/assignment3-w2
```

‏برای انتقال Delta، `git apply --check` و `git apply` فقط روی کپی تمیز W1؛ برای برگشت کد `git apply -R` موجود است. Apply/Reverse و انطباق دو درخت در `evidence/w2/patch-verification.json` بررسی می‌شوند. Rollback فایل کد، مجوز حذف Schema/Receipt/Journal یا تغییر تصمیم مالی نیست. Hashهای کل فایل‌ها و VERIFY_PACKAGE.py داخل ZIP هستند؛ نتیجه TestZip/Hash نیز ثبت شده است.

## ‏OWNER_ACTION_REQUIRED

| بلاکر | یک اقدام مشخص |
|---|---|
| محیط Kubernetes | بسته را در Ubuntu/WSL2 آزمایشی دارای Docker سالم باز کنید، از source فرمان زیر را اجرا و فایل EVIDENCE.zip چاپ‌شده را برای ممیزی ارسال کنید |
| GitHub | پس از بسته‌شدن گیت‌ها، Remote مجاز و مجوز صریح Push را تعیین کنید؛ رمز خام نفرستید |
| Docker Hub | پس از گیت Live، repository مجاز و Login امن را فراهم کنید؛ ابزار نشر فقط Image ID همان اجرا را می‌پذیرد |

```bash
bash scripts/assignment3/run_w2.sh
```

‏مسیر موفقیت کامل این فرمان هنوز NOT_RUN است؛ مسیر بلاکر و تولید ZIP واقعاً آزمایش شدند. برای دمو `--keep-running` بدهید. در حالت معمول پس از گرفتن شواهد کلاستر متوقف می‌شود؛ داده‌ها باقی می‌مانند.

# ‏Handoff نهایی W2-PRE-SERVER

‏وضعیت کار آفلاین: **PRE_SERVER_READY**؛ وضعیت تکلیف در Kubernetes: **LIVE_VERIFICATION_PENDING**. این بسته CORE_VERIFIED نیست.

## ‏مبدأ، تاریخچه و راستی‌آزمایی

‏مبدأ دقیق W2 برابر `0238aca7e531807f7233a6b19f6c43d17f543486` است؛ `d441af6` commit کد W2 و مبدأ کوتاه ذکرشده در دستور بسته بود. تطابق همه فایل‌های snapshot با تاریخچه اصلی بررسی شد: صفر اختلاف. Bundle واقعی تحویل قبلی بازیابی شد؛ تاریخچه ساختگی نیست. commit کد این دور `c5fad29` است. commit نهایی مستندات و سورس بسته، مقدار دقیق `final_commit` در `../MANIFEST.json` و `../git/FINAL_COMMIT.txt` است؛ SHA خود ZIP در پاسخ تحویل اعلام می‌شود، چون درج هش خود فایل داخل همان فایل ممکن نیست. Hash ورودی: `84646c1dbe3c3ee255c2daa41666feeca57765397eee7e398e0a06bb6dbb2e77`.

‏از ریشه بسته اجرا کنید: `python3 VERIFY_DELIVERY.py`. سپس برای بازسازی تاریخچه، `git clone git/A3_PRE_SERVER_HISTORY.bundle recovered` و `git -C recovered switch fix/assignment3-pre-server`. Patch فقط بین W2 تمیز و commit نهایی است؛ روش بازسازی در `../git/RESTORE_FA.md`. شواهد اجرای قبلی W1/W2 حفظ شده‌اند؛ شواهد این دور در `evidence/pre_server/` با کپی بسته در `../evidence/pre_server/` هستند.

## ‏کار تکمیل‌شده و چرایی تغییر

‏پاسخ Gateway برای transfer، status و Local write اکنون به UUID و تصمیم و ack واقعی دو participant مقید است؛ پاسخ نامنطبق UNKNOWN_OUTCOME می‌شود. الگوریتم Journal/2PC، موجودی، schema و replication policy برای ساده‌شدن عملیات تغییر نکردند. ADR و Timeline در `docs/assignment3/pre_server/ADR_UUID_AND_SAFETY_FA.md` و `FAILURE_ORACLES_FA.md` است.

‏Runner به Run یکتا، تصویر متناظر همان سورس، guard پروفایل/Node/namespace و نگهداری Credential موجود مقید شد؛ Failure/Interrupt پاکسازی Port Forward خود Run را انجام می‌دهد. Collector فقط خروجی‌های مجاز را با حذف رشته‌های حساس صادر می‌کند. Publish همان Image ID آزموده را مصرف می‌کند. Runbook Ubuntu، عیب‌یابی، rollback امن، Dependency closure، Workflow CI بدون انتشار، Matrix خودکار و گزارش/دمو آماده‌اند. شرح فایل و انگیزه/Regression در `FINDINGS_AND_CHANGELOG_FA.md` و فهرست تغییرات Git است. تمام تغییرهای فایل‌های این دور در Patch و `../git/CHANGED_FILES.txt` ثبت‌اند.

## ‏آزمون واقعاً اجراشده

‏از ریشه source، فرمان `.venv/bin/python -m pytest tests -q` با مفسر محیط ثبت‌شده در ledger اجرا شد: **۳۱۶ PASS**، Exit Code صفر، یک DeprecationWarning وابستگی Starlette. فرمان دقیق و زمان/Exit Code تمام ۱۱ کنترل نهایی در `evidence/pre_server/final_check/commands.json` و خروجی مستقل هرکدام همان‌جاست. اعتبارسنجی manifests، vendor checksum، compile، pip check و syntax تک‌تک Shellها هم Exit Code صفر داشتند. مسیر `.venv` صرفاً مفسر محیط Worker است و داخل بسته نیست؛ روی سرور `.w2-venv` ساخته می‌شود.

‏آزمایش واقعی PostgreSQL 17.12 با `PG_BIN=... PG_SHARE=... python scripts/assignment3/local_lab.py --output evidence/pre_server/postgres-final` اجرا شد، Exit Code صفر: **۹ گروه PASS_LOCAL**. فرمان کامل در `postgres-command.json`، نتیجه هر گروه و before/after DB در `postgres-final/results.json` و لاگ‌های primary/standby/coordinator موجود است. آزمون جدید replay-paused ثابت کرد ACK موفق زودرس دیده نشد؛ فرض خطا رد شد و منطق 2PC بی‌جهت تغییر نکرد. سناریوی واقعی SIGSTOP Coordinator، قطع primary، promote standby، بازسازی sync standby و recovery تصمیم COMMIT توسط خود سرویس حفظ و اجرا شد؛ تصمیم یا موجودی دستی تعمیر نشد.

‏۲۸۸ PASS baseline جداگانه ثبت شده؛ آزمون‌های قدیمی A1 فقط شواهد تاریخی W2 هستند و در شمارش تازه نیستند. Failureهای میانی، از جمله fixture قدیمی فاقد public_state کامل، در لاگ‌ها حفظ و علت/اصلاح ثبت شده‌اند. fixture اصلاح شد، منطق بونوس اجرا/توسعه نشد. آزمایش‌های Mock Runner از Kubernetes مستقل‌اند؛ PASS_LIVE ساختگی در شواهد تحویل نیست. manifest index سه Image و checksum vendor عمومی بررسی شد؛ Pull/Build/اجرای Image اثبات نشده. PDF ۱۰ صفحه‌ای رندر و چیدمان فارسی بازبینی شد.

## ‏وضعیت الزامات و هفت آزمایش

| الزام | وضعیت واقعی | اقدام باقی‌مانده |
|---|---|---|
| C01 Deploy/Discovery/PVC | BLOCKED_ENV / LIVE_PENDING | استقرار واقعی و بررسی Pod/Service/PVC |
| C02 Sync/failover | BLOCKED_ENV / LIVE_PENDING | هر دو شارد، role/LSN، fencing و یک Writer |
| C03 Probes/self-healing | BLOCKED_ENV / LIVE_PENDING | قطع Pod و مشاهده recovery/traffic |
| C04 HPA | BLOCKED_ENV / LIVE_PENDING | Scale-up/down واقعی زیر Load |
| C05 Rolling update/rollback | BLOCKED_ENV / LIVE_PENDING | revision و عدم خطای مالی زیر Load |
| C06 Policy/Metrics/Config | BLOCKED_ENV / LIVE_PENDING | اتصال مثبت/منفی و scrape واقعی |
| C07 صحت مالی | PASS_LOCAL محدود؛ LIVE_PENDING | DB/Receipt/Journal oracle واقعی در K8s |
| E01 خرابی Pod اپلیکیشن | BLOCKED_ENV | اجرای Injection و Oracle |
| E02 خرابی Primary دیتابیس | BLOCKED_ENV | اجرای Injection و Oracle |
| E03 تراکنش همزمان | BLOCKED_ENV | اجرای Load و Oracle |
| E04 قطع Coordinator | BLOCKED_ENV | اجرای 2PC recovery در Kubernetes |
| E05 Autoscaling زیر بار | BLOCKED_ENV | HPA و DB evidence |
| E06 Rolling update زیر بار | BLOCKED_ENV | Rollout/rollback و DB evidence |
| E07 درخواست تکراری | BLOCKED_ENV | Retry و Receipts واقعی |
| SEC | BLOCKED_ENV | اثبات Enforcement با allow و deny |
| IMAGE | BLOCKED_ENV | Build و اتصال Image ID به Podهای آزموده |
| GitHub / Docker Hub | BLOCKED_EXTERNAL | مقصد و مجوز انتشار؛ Push نشده |
| PDF / Runbook / Demo script | PASS_STATIC | PDF ۱۰ صفحه؛ سناریوی ضبط آماده |
| VIDEO / GitHub CI | NOT_RUN | ضبط واقعی / اجرای Workflow در مقصد مجاز |
| B1 / B2 | OUT_OF_SCOPE | فقط BONUS_READINESS_FA.md؛ هیچ بونوسی PASS نیست |

‏ماتریس دقیق C/E و شواهد/فرمان‌ها در `ACCEPTANCE_MATRIX.{md,json,csv}`؛ P01–P14 در `OFFLINE_TASK_MATRIX_FA.md` است. تکرار شکست نصب/اجرای Docker/Minikube انجام نشد؛ Host همین محیط cgroup لازم را ندارد و preflight نتیجه UNSUPPORTED داد. آماده‌بودن ابزار با اجرای زنده یکی نیست.

## ‏محدودیت‌های باز

‏UUID در Registry سراسری نگهداری نمی‌شود؛ بین endpoint/شارد می‌تواند با payload مستقل پذیرفته شود. قرارداد فعلی UUID تازه برای هر عملیات منطقی و retry همان عملیات با payload و مسیر ثابت است. این محدودیت characterization و ADR دارد، رفع global dedup و resharding ادعا نمی‌شود. Sync WAL و تصمیم durable تضمین مورد بررسی‌اند؛ صحت fencing واقعی، PVC، CNI، Operator و تصویر به سرور وابسته‌اند. Pins قدیمی Kubernetes 1.33.1 / CNPG 1.27.4 / PG image 17.6 بی‌گواه ارتقا داده نشدند؛ نیاز به ارزیابی چرخه پشتیبانی و ارتقای مجزا با Live دارد. Strict Image ID binding ممکن است به adapter معتبر config/manifest digest در CRI نیاز داشته باشد؛ در شکست آن guard را حذف نکنید.

## ‏NEXT_OWNER_ACTION

‏روی Ubuntu 24.04، کاربر غیرroot، Python 3.12، Docker Engine محلی مجاز و cgroup/systemd، حداقل ۴ vCPU، حداقل ۹ GiB RAM آزاد و ۳۵ GiB فضای آزاد (۱۲ GiB RAM میزبان پیشنهاد می‌شود)، ZIP را استخراج و وارد `source/` شوید. **اولین فرمان** فقط بررسی است:

```bash
bash scripts/assignment3/host_preflight.sh
```

‏ACTION_REQUIRED/UNSUPPORTED را با مسیر `docs/assignment3/SERVER_FIRST_RUN_FA.md` حل کنید. نصب Docker/Clientها در آن سند صریح و اختیاری است؛ script preflight چیزی نصب نمی‌کند. بعد از READY:

```bash
bash scripts/assignment3/run_w2.sh --keep-running
```

‏خروجی خود Runner، مسیر Run و Evidence ZIP را چاپ می‌کند: `evidence/live/runs/<timestamp-uuid>/` و فایل هم‌سطح `<timestamp-uuid>_EVIDENCE.zip`. برای تشخیص شکست:

```bash
cat evidence/live/runs/ACTUAL_RUN_DIRECTORY/run-summary.json
python3 scripts/assignment3/collect_evidence.py evidence/live/runs/ACTUAL_RUN_DIRECTORY
```

‏ACTUAL_RUN_DIRECTORY را با نام چاپ‌شده جایگزین کنید؛ خطای قدم در همان `<step>.log` است. ابزار جمع‌آوری فقط با scope معتبر از کلاستر می‌خواند. پس از شواهد کامل از matrix_from_evidence.py --live-run و مسیر ساخت گزارش در RELEASE_GUIDE_FA.md استفاده کنید. توقف امن پس از کار: `minikube stop -p banking-a3`؛ بازیابی با `minikube start -p banking-a3` و Runbook. profile/PVC حذف نشوند. Docker group دسترسی سطح root می‌دهد؛ عضویت را فقط روی Host مجاز اعمال کنید؛ هیچ chmod666 یا reset/prune/PVC delete پیشنهاد نشده. Rollback اپلیکیشن نیاز به بررسی سازگاری Schema/Receipt/Journal دارد؛ journal/balance دستی، pg_resetwal و پاک‌کردن Volume روش برگشت نیستند. جزئیات پیامد و بازیابی زیرساخت در OPERATIONS_FA.md و TROUBLESHOOTING_FA.md است.

‏برای B1/B2 فعلاً فقط BONUS_READINESS_FA.md شامل failure domain، VM، storage/network، backup/WAL، fencing و control-plane آماده است. اقدام فعلی ساخت VM یا اجرای بونوس نیست.

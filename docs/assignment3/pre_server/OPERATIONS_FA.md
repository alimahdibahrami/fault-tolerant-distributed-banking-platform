# ‏عملیات، نگهداری و انتقال دانش

‏همه فرمان‌ها از ریشه source، در Bash و فقط برای context/namespace `banking-a3` هستند. موارد این سند روی سرور اجرا نشده‌اند. گام صفر خواندنی `bash scripts/assignment3/host_preflight.sh` است. برای نصب مرحله‌ای و پیش‌نیازها به SERVER_FIRST_RUN_FA.md مراجعه کنید.

## ‏فرمان‌ها بر حسب فاز

| فاز | فرمان | اثر / انتظار / شاهد |
|---|---|---|
| بررسی Host | `bash scripts/assignment3/host_preflight.sh` | بدون نصب؛ READY/ACTION_REQUIRED/UNSUPPORTED |
| ابزار client | `bash scripts/assignment3/install_client_tools.sh` | دانلود kubectl/Minikube در پوشه ابزار محلی با checksum؛ daemon نصب نمی‌کند |
| تست آفلاین | `bash scripts/assignment3/check.sh` | pytest، CRD، syntax تک‌تک shellها و compile؛ PASS_LIVE نیست |
| استقرار و آزمون کامل | `bash scripts/assignment3/run_w2.sh --keep-running` | ساخت پروفایل/Secret/Image، استقرار، E01–E07، SEC/Metrics و export؛ اثرات در Runbook اصلی |
| وضعیت | `bash scripts/assignment3/cluster.sh status` | خواندن Pods/Services/Deployments/HPA/PVC/Cluster/Job/EndpointSlice |
| ورودی محلی | `bash scripts/assignment3/cluster.sh access` | Port Forward روی 127.0.0.1:18081؛ این ترمینال باز بماند |
| آزمون تکی | `python scripts/assignment3/experiments.py --only E04` | خرابی مجاز در کلاستر آزمایشی؛ مسیر خروجی تازه؛ آزمون‌های دیگر خودبه‌خود PASS نمی‌شوند |
| امنیت | `python scripts/assignment3/security.py` | Probe مثبت از Gateway، Pod منفی یکتا و cleanup خودش |
| جمع‌آوری | `python scripts/assignment3/collect_evidence.py evidence/live/runs/ACTUAL_RUN` | فقط فایل‌های مجاز و لاگ‌های scope احرازشده؛ export سانیتایزشده |
| نشر | `IMAGE_REF=OWNER/REPO:IMMUTABLE VERIFIED_EVIDENCE_DIR=ACTUAL_RUN bash scripts/assignment3/publish.sh` | تنها با مقصد/مجوز واقعی؛ همان Image ID بدون Build تازه؛ placeholder را جایگزین کنید |
| توقف | `bash scripts/assignment3/cluster.sh down` | Minikube stop؛ PVC/Journal حفظ می‌شوند |
| ادامه | `minikube start -p banking-a3` | سپس status، Ready/Sync و Snapshot DB بررسی شود |

## ‏بانکداری و قرارداد Client

```bash
python -m client.main --server http://127.0.0.1:18081 balance A0001
python -m client.main --server http://127.0.0.1:18081 deposit A0001 1
python -m client.main --server http://127.0.0.1:18081 withdraw A0001 1
python -m client.main --server http://127.0.0.1:18081 transfer A0001 A0002 1
python -m client.main --server http://127.0.0.1:18081 transfer A0001 A1001 1
```

‏UUID پیش از ارسال چاپ می‌شود. Retry فقط همان درخواست با `--transaction-id UUID` است؛ تغییر مقصد/مبلغ/مسیر با UUID قبلی مجاز نیست. `status UUID` فقط برای انتقال بین شاردی است. UNKNOWN/PENDING و Timeout به معنی رد یا موفقیت قطعی نیست؛ UUID تازه برای جبران درخواست نامعلوم نسازید. درخواست موفق Gateway باید Receipt معتبر همان شناسه و تصمیم داشته باشد.

## ‏بازرسی واقعی DB و Journal؛ فقط SELECT

```bash
PRIMARY=$(kubectl --context banking-a3 -n banking-a3 get cluster db-a -o jsonpath='{.status.currentPrimary}')
kubectl --context banking-a3 -n banking-a3 exec "$PRIMARY" -c postgres -- psql -X -d bank_a -c "SELECT account_id,balance FROM accounts WHERE account_id IN ('A0001','A0002') ORDER BY account_id"
kubectl --context banking-a3 -n banking-a3 exec "$PRIMARY" -c postgres -- psql -X -d bank_a -c 'SELECT transaction_id,payload,result,error_code FROM local_operation_receipts ORDER BY created_at DESC LIMIT 10'
kubectl --context banking-a3 -n banking-a3 exec "$PRIMARY" -c postgres -- psql -X -d bank_a -c 'SELECT * FROM pg_prepared_xacts'
kubectl --context banking-a3 -n banking-a3 exec "$PRIMARY" -c postgres -- psql -X -d bank_a -c 'SELECT application_name,state,sync_state,replay_lsn FROM pg_stat_replication'
kubectl --context banking-a3 -n banking-a3 exec deployment/coordinator -- python -c "import sqlite3; c=sqlite3.connect('file:/app/state/coordinator.sqlite3?mode=ro',uri=True); print(c.execute('SELECT transaction_id,state,a_ack,b_ack FROM transactions ORDER BY created_at DESC LIMIT 10').fetchall())"
```

‏برای B فقط Cluster را db-b و database را bank_b کنید. Prepared نشانگر خطا یا مجوز commit دستی نیست. تصمیم Journal مرجع است؛ بعد از برقراری ارتباط، Recovery خود موتور باید آن را حل کند. Snapshot همه حساب‌ها و Receiptها در JSON هر E ثبت می‌شود. `UPDATE accounts` یا تغییر state Journal روش عیب‌یابی نیست.

## ‏توقف، Restart و Rollback

‏برای اپلیکیشن‌های stateless، `kubectl --context banking-a3 -n banking-a3 rollout restart deployment/gateway deployment/shard-a deployment/shard-b` با ثبت before/after و UUIDها مجاز است. Coordinator از Recreate استفاده می‌کند؛ Journal باقی می‌ماند و مدت توقف 2PC ممکن است بیشتر باشد. Rollback کاربردی از `rollout undo deployment/shard-a` بعد از ثبت revision و بررسی اثرات نسخه انجام شود. Patch Source با `git apply -R` فقط فایل کد را برمی‌گرداند؛ مجوز حذف Receipt، Schema یا Journal نیست.

‏Stateful DB/Operator را با روش rolling اپلیکیشن تغییر ندهید. Core مسیر backup/restore فاجعه‌آزمایی‌شده ندارد. قبل از تغییر stateful، نسخه پشتیبان معتبر و طرح مستقل لازم است؛ `pg_dump` تنها، Preparedها و Journal چندشاردی را برای Disaster Recovery تضمین نمی‌کند. فایل پشتیبان واقعی نباید داخل Evidence ارسالی باشد. طرح نیازمندی در BONUS_READINESS_FA.md است.

## ‏برنامه اجرای پس از رسیدن سرور

| کار باقی‌مانده | بازه برنامه‌ریزی، نه اندازه‌گیری | شرط پایان |
|---|---|---|
| Host و پیش‌نیازها | ۱۵–۴۵ دقیقه بسته به وضعیت سرور | preflight قابل قبول، کاربر عادی و Docker Server |
| Build، registry pull و bootstrap DB | ۱۰–۴۰ دقیقه با شبکه سالم | Image ID و چهار workload، دو Cluster و Jobها آماده |
| E01/E03/E07 | حدود ۵–۱۵ دقیقه | Oracle حساب/Receipt/Status درست |
| E02 هر دو شارد و E04 | حدود ۱۰–۳۰ دقیقه؛ در Failover کند بیشتر | Prepared تعیین تکلیف، یک Writer مشاهده‌شده، Journal پایدار |
| E05/E06 | حدود ۱۰–۲۵ دقیقه | HPA خودکار، رویداد Readiness و rollback + Oracle |
| SEC/Metrics/Review | ۵–۱۵ دقیقه | Policy واقعی و scrape چهار سرویس |
| نشر و ضبط | وابسته به مقصد/شبکه؛ ضبط حداکثر ۲۰ دقیقه | digest واقعی و ویدیوی مستقل |

‏مجموع معمول برای برنامه‌ریزی حدود یک تا سه ساعت است؛ تست‌ها هنوز روی سرور اجرا نشده‌اند و بازه‌ها وعده زمان نیستند. اگر Host محدود باشد یا image pull شکست بخورد، زمان رفع پیش‌نیاز جدا است.

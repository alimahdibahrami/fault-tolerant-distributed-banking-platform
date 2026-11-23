# ‏راهنمای اجرای A3 از صفر

‏تمام فرمان‌ها در Bash و ریشه همین سورس اجرا می‌شوند. در Windows از Ubuntu/WSL2 دارای Docker استفاده کنید. این مسیر فقط پروفایل تازه `banking-a3` را هدف می‌گیرد؛ سرویس‌های قبلی دست‌کاری نمی‌شوند.

## ‏پیش‌نیاز

‏Docker Engine سالم، Minikube، kubectl سازگار با Kubernetes 1.33، Python 3.12 و دسترسی به Registryها لازم‌اند. حداقل پیشنهادی ماشین: ۴ CPU، ۸ GiB RAM اختصاصی Minikube و ۳۰ GiB دیسک؛ چهار PostgreSQL مجموعاً حداقل ۱ GiB درخواست حافظه دارند. Limit مجموع اپلیکیشن‌ها در HPA حداکثری بالاتر از ظرفیت یک ماشین کوچک است؛ بار و ظرفیت واقعی را کنترل کنید.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-assignment3.txt
bash scripts/assignment3/check.sh
bash scripts/assignment3/cluster.sh up
bash scripts/assignment3/cluster.sh status
```

‏اسکریپت up کلاستر را با Calico، Metrics Server و Kubernetes v1.33.1 می‌سازد، اپراتور vendored را نصب و Image محلی را بارگذاری می‌کند. Secretهای تازه فقط بار اول ساخته می‌شوند. اجرای دوباره secrets با وجود هرکدام از دو Secret رد می‌شود؛ رمز دیتابیس فعال را تصادفی عوض نکنید. هیچ Secret واقعی در آرشیو نیست.

‏اگر Build/Registry شکست خورد، همان خطا را رفع کنید؛ استقرار Skeleton را آماده فرض نکنید. `Cluster Ready`، تکمیل هر دو Migration Job و Rollout چهار Deployment باید تأیید شوند. Migration روی حساب موجود Reset انجام نمی‌دهد. برای تکرار Migration بعد از تغییر schema فقط Job همان شارد را حذف و Manifest را دوباره apply کنید؛ PVCها را حذف نکنید.

## ‏ورودی بیرونی و بانکداری

‏ترمینال ۱:

```bash
bash scripts/assignment3/cluster.sh access
```

‏ترمینال ۲:

```bash
curl -fsS http://127.0.0.1:18081/ready
curl -fsS http://127.0.0.1:18081/api/v1/accounts/A0001/balance
python3 - <<'PY'
import httpx,uuid
url='http://127.0.0.1:18081/api/v1/operations'
for b in [
 {'action':'deposit','account':'A0001','amount':10},
 {'action':'withdraw','account':'A0001','amount':5},
 {'action':'transfer','from_account':'A0001','to_account':'A0002','amount':2},
 {'action':'transfer','from_account':'A0001','to_account':'A1001','amount':3}]:
 b['transaction_id']=str(uuid.uuid4())
 r=httpx.post(url,json=b,timeout=30)
 print(b['transaction_id'],r.status_code,r.json())
PY
```

‏NodePort برابر 30081 است. Port Forward مسیر قابل اتکای Docker Driver روی Windows است؛ سرویس Gateway خارجی NodePort نیز در Manifest تعریف شده است. Timeout، 202 یا UNKNOWN_OUTCOME موفقیت نیست. برای انتقال بین شاردی `/api/v1/transactions/{uuid}` را Query کنید؛ برای عملیات محلی همان درخواست و UUID را دوباره بفرستید و Receipt در DB را بررسی کنید. UUID را بین دو Payload یا دو نوع مسیر دوباره استفاده نکنید. Ledger بدون سیاست حذف حفظ می‌شود؛ حذف آن تضمین Retry را از بین می‌برد.

## ‏اجرای شواهد اجباری

```bash
python3 scripts/assignment3/experiments.py
python3 scripts/assignment3/security.py > evidence/assignment3/security.json
```

‏Runner فقط روی context صریح banking-a3 و Namespace با برچسب isolated-lab اجرا می‌شود. کلاستر تازه با Seed اولیه توصیه می‌شود. هر اجرا موجودی‌ها را از DB فعلی می‌خواند و انتظار را بر همان اساس می‌سازد؛ از Reset حساب استفاده نمی‌کند. اجرای بارهای سنگین پی‌درپی ممکن است منابع یا موجودی حساب بار را کاهش دهد؛ قبل از آزمایش آن‌ها را بررسی کنید. اگر آزمون FAIL شود، بقیه برای جلوگیری از مخلوط‌شدن شواهد BLOCKED_ENV می‌شوند؛ علت شکست قبلی در Summary مشخص است. حالت تکی با `--only E04` موجود است.

‏خروجی هر E شامل فرمان‌های kubectl، Snapshot همه موجودی‌ها، Receiptها، Preparedها و وضعیت تراکنش است. PASS فقط پس از تطبیق موجودی تک‌تک حساب‌ها داده می‌شود. خروجی Summary هم JSON و هم Markdown است. Security Script یک Pod مجاز و یک Pod غیرمجاز می‌سازد؛ فقط موفقیت دسترسی مجاز و Timeout شبکه برای غیرمجاز پذیرفته می‌شود؛ خطای DNS موفقیت امنیتی نیست.

## ‏بازرسی DB و Replication

```bash
kubectl --context banking-a3 -n banking-a3 get clusters,pods,pvc
PRIMARY=$(kubectl --context banking-a3 -n banking-a3 get cluster db-a -o jsonpath='{.status.currentPrimary}')
kubectl --context banking-a3 -n banking-a3 exec "$PRIMARY" -c postgres -- psql -X -d bank_a -c 'SELECT application_name,state,sync_state FROM pg_stat_replication'
kubectl --context banking-a3 -n banking-a3 exec "$PRIMARY" -c postgres -- psql -X -d bank_a -c 'SELECT * FROM pg_prepared_xacts'
kubectl --context banking-a3 -n banking-a3 exec "$PRIMARY" -c postgres -- psql -X -d bank_a -c 'SELECT transaction_id,payload,result,error_code FROM local_operation_receipts ORDER BY created_at DESC LIMIT 10'
kubectl --context banking-a3 -n banking-a3 logs deployment/coordinator --tail=100
kubectl --context banking-a3 -n banking-a3 top pods
kubectl --context banking-a3 -n banking-a3 get hpa -w
```

‏در E02 حذف واقعی Pod دیتابیس با Node سالم انجام می‌شود؛ ارتقا به عهده اپراتور است. در Node جداشده یا نامعلوم از force-delete یا promote دستی استفاده نکنید؛ نبود شاهد Fencing به معنی توقف آزمایش است. synchronous_commit را برای تسریع به local/off تغییر ندهید. برای 2PC هر Prepared باید از تصمیم Journal تعیین تکلیف شود؛ COMMIT/ROLLBACK دستی و اصلاح موجودی ممنوع است.

## ‏بازیابی و توقف قابل بازگشت

```bash
# Restart stateless applications only; no DB rollout here.
kubectl --context banking-a3 -n banking-a3 rollout restart deployment/gateway deployment/shard-a deployment/shard-b
# Journal persists; coordinator uses Recreate and refuses concurrent writers.
kubectl --context banking-a3 -n banking-a3 rollout restart deployment/coordinator
# Preserve cluster, journal, database PVCs and images.
bash scripts/assignment3/cluster.sh down
# Resume without recreating credentials or disk.
minikube start -p banking-a3
bash scripts/assignment3/cluster.sh status
```

‏برای Rollback کد از `kubectl rollout undo deployment/shard-a` و بررسی Rollout استفاده کنید. E06 این کار را زیر بار اجرا می‌کند. تغییر نسخه دیتابیس از این مسیر انجام نشود. برای تغییر Image منتشرشده، همه Deploymentها باید به Digest واقعی یک Build اشاره کنند؛ دستور publish صرفاً با حساب مجاز و Login موجود اجرا شود. هیچ Push یا انتشار در این مأموریت انجام نشده است.

## ‏بازتولید آزمایش محلی PostgreSQL

‏PostgreSQL 17 server/client شامل initdb، pg_ctl، pg_basebackup و مسیر share متناظر لازم است. با کاربر غیر root اجرا کنید. همه DBها در پوشه موقت تازه ساخته می‌شوند، فقط روی loopback گوش می‌دهند و پایان تست خاموش می‌شوند. احراز هویت trust صرفاً برای این آزمایش ایزوله است؛ برای استقرار واقعی استفاده نشود.

```bash
PG_BIN=/usr/lib/postgresql/17/bin \
PG_SHARE=/usr/share/postgresql/17 \
python3 scripts/assignment3/local_lab.py
```

‏هویت کاربر DB آزمایش agent است و initdb آن را صریحاً می‌سازد. این مسیر به Minikube، Docker یا DB موجود وابسته نیست. خروجی `evidence/w1/local-postgres/results.json` هفت گروه آزمون مستقل دارد؛ هیچ‌یک نتیجه Kubernetes نیست.

## ‏Client خط فرمان

‏فرمان‌های `python -m client.main --server http://127.0.0.1:18081 deposit A0001 1` و `transfer A0001 A1001 1` شناسه را قبل از ارسال چاپ می‌کنند. برای Retry گزینه `--transaction-id UUID` را با همان Payload بدهید. فرمان `status UUID` برای انتقال بین شاردی است. خروجی Load این CLI تشخیص مقدماتی است؛ مرجع پذیرش همچنان Runner دارای DB Oracle است.

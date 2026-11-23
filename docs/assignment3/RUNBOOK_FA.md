# ‏راهنمای اجرایی W2 — Ubuntu / WSL2

‏وضعیت این تحویل **VERIFICATION_BLOCKED** است. به علت منع Unix Socket، Docker/containerd در محیط Work اجرا نشد. مسیر زیر برای محیط آزمایشی مستقل دارای Docker سالم است؛ هیچ Volume یا Namespace خارج از banking-a3 را تغییر نمی‌دهد.

## ‏پیش‌نیاز و اجرای یک‌فرمانی

‏Ubuntu/WSL2، Python 3.12 با venv، curl، git و Docker Engine یا Docker Desktop با WSL Integration فعال لازم‌اند. حداقل پیشنهاد W1: ۴ CPU و ۸ GiB حافظه اختصاصی Minikube، ۳۰ GiB دیسک و حافظه اضافی برای Host. Docker باید با حساب معمول کار کند؛ کل اسکریپت را با sudo اجرا نکنید. Minikube 1.36.0 و kubectl 1.33.1 در صورت نبود ابزار، از منبع رسمی و همراه کنترل checksum نصب می‌شوند.

‏از ریشه سورس:

```bash
bash scripts/assignment3/run_w2.sh
```

‏این مسیر Python dependencies را ایزوله نصب می‌کند، Server واقعی Docker را بررسی، Regression و Schema را اجرا، Minikube را راه‌اندازی، Image را Build/Load، CRD و منابع را apply و Port Forward موقت را خودش مدیریت می‌کند. سپس E01–E07 و Security اجرا و یک فایل `*_EVIDENCE.zip` در پوشه اجرا تولید می‌شود. نتیجه روی کنسول چاپ می‌شود. در حالت معمول پس از جمع‌آوری شواهد پروفایل متوقف می‌شود؛ PVC، Journal و داده حذف نمی‌شوند.

‏برای بازماندن کلاستر برای دمو:

```bash
bash scripts/assignment3/run_w2.sh --keep-running
```

‏برای کلاستر از قبل مستقر و دارای برچسب isolated-lab:

```bash
bash scripts/assignment3/run_w2.sh --existing --keep-running
```

‏حالت existing Image تازه نمی‌سازد؛ برای نشر Image تأییدشده باید اجرای کامل Build/Deploy انجام شده باشد. مسیر موفقیت کامل toolkit در Work اجرا نشده است؛ مسیر تشخیص بلاکر و تولید ZIP واقعاً بررسی شده است. اگر نصب Python dependencies پیش از شروع runner شکست بخورد، خروجی خطا را نگه دارید و اتصال بسته‌ها را رفع کنید.

## ‏مسیر مرحله‌ای و بررسی وضعیت

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-assignment3.txt
bash scripts/assignment3/check.sh
bash scripts/assignment3/cluster.sh up
bash scripts/assignment3/cluster.sh status
bash scripts/assignment3/cluster.sh access
```

‏آخرین فرمان در ترمینال خودش باز می‌ماند و پورت 18081 را فقط روی loopback باز می‌کند. برای توقف قابل بازگشت: `bash scripts/assignment3/cluster.sh down`. برای ادامه: `minikube start -p banking-a3` سپس status. هیچ دستور delete Namespace، حذف PVC یا prune در این مسیر وجود ندارد.

‏Image محلی `banking-a3:w2` است و هنوز Registry Digest منتشرشده ندارد. با متغیر BANK_IMAGE_REF می‌توان نام Image را به طور یکسان در Build و مولد Manifest تعیین کرد. پس از apply، Cluster Ready، دو Job مهاجرت complete و چهار Deployment available باید تأیید شوند. fsGroup Coordinator و دسترسی Journal روی PVC از موارد ضروری بررسی Live هستند.

## ‏بانکداری و UUID

```bash
python -m client.main --server http://127.0.0.1:18081 balance A0001
python -m client.main --server http://127.0.0.1:18081 deposit A0001 1
python -m client.main --server http://127.0.0.1:18081 transfer A0001 A0002 1
python -m client.main --server http://127.0.0.1:18081 transfer A0001 A1001 1
```

‏Client شناسه را پیش از ارسال چاپ می‌کند. در Timeout فقط همان Payload و UUID را با `--transaction-id UUID` تکرار کنید. UUID برای هر عملیات منطقی تازه باشد؛ بین شارد یا Local/Coordinator دوباره استفاده نشود. برای انتقال بین شاردی فرمان `status UUID` موجود است. UNKNOWN_OUTCOME و PENDING موفقیت نیستند. برای عملیات محلی همان درخواست را با UUID تکرار و Receipt آن را در DB بررسی کنید. Schema idempotent است و موجودی حساب قبلی را Reset نمی‌کند.

## ‏آزمون‌ها و شواهد

```bash
python scripts/assignment3/experiments.py
python scripts/assignment3/security.py
# اجرای تکی؛ خروجی خودکار تازه است:
python scripts/assignment3/experiments.py --only E02
```

‏در حالت پیش‌فرض، خروجی هر اجرا مسیر تازه دارد؛ فایل شواهد قبلی بازنویسی نمی‌شود. برای انتخاب مسیر از `--output` استفاده کنید. در صورت FAIL، بقیه سناریوها NOT_RUN می‌شوند؛ ابتدا وضعیت را بررسی کنید. هر UUID، همه موجودی‌ها، Payload/Result Receiptهای قبلی، legهای Commit و Preparedها مبنای Oracle هستند. توزیع زمانی درخواست‌ها و نمونه‌های HPA/Role نیز ثبت می‌شوند.

‏E02 هر شارد را با دو Prepared و تصمیم COMMIT پایدار آزمایش می‌کند. Coordinator به کمک فایل fault مختص UUID به طور موقت SIGSTOP می‌شود و در finally با SIGCONT ادامه می‌یابد؛ Liveness نیز ممکن است آن را Restart کند. هیچ تصمیم یا موجودی از طریق SQL اصلاح نمی‌شود. روی Node نامعلوم یا جداشده Force Delete/Promote نکنید. آزمایش تک‌نود بودن و Ready بودن Node را کنترل می‌کند؛ اثبات تحمل Network Partition یا نابودی دیسک از دامنه این مأموریت خارج است.

‏برای جمع‌آوری مجدد فقط شواهد مجاز:

```bash
python scripts/assignment3/collect_evidence.py evidence/w2/runs/NAME_OF_RUN
```

‏Collector از Secret، kubeconfig، Docker auth، env واقعی یا DB dump شخصی خروجی نمی‌گیرد. فقط منابع بانکی Namespace تست، Events و Logs انتخاب‌شده را ثبت و رشته‌های حساس شناخته‌شده را حذف می‌کند. خروجی مالی fixture باقی می‌ماند. ZIP تشخیصی را برای ممیزی مجدد ارسال کنید.

## ‏بررسی Replication، Journal و Metrics

```bash
kubectl --context banking-a3 -n banking-a3 get clusters,pods,pvc,statefulsets
PRIMARY=$(kubectl --context banking-a3 -n banking-a3 get cluster db-a -o jsonpath='{.status.currentPrimary}')
kubectl --context banking-a3 -n banking-a3 exec "$PRIMARY" -c postgres -- psql -X -d bank_a -c 'SELECT application_name,state,sync_state,replay_lsn FROM pg_stat_replication'
kubectl --context banking-a3 -n banking-a3 exec "$PRIMARY" -c postgres -- psql -X -d bank_a -c 'SELECT * FROM pg_prepared_xacts'
kubectl --context banking-a3 -n banking-a3 logs deployment/coordinator --tail=100
kubectl --context banking-a3 -n banking-a3 get hpa
kubectl --context banking-a3 -n banking-a3 top pods
curl -fsS http://127.0.0.1:18081/metrics
```

‏CNPG از StatefulSet استفاده نمی‌کند؛ لیست خالی را پنهان نکنید و Cluster CR، Pod و PVC واقعی را نشان دهید. sync strict را شل نکنید. اگر Prepared باقی ماند، فقط Recovery موتور و Journal باید آن را تعیین تکلیف کنند.

## ‏آزمایش PostgreSQL مستقل و انتشار

```bash
PG_BIN=/usr/lib/postgresql/17/bin PG_SHARE=/usr/share/postgresql/17 \
python scripts/assignment3/local_lab.py
```

‏با حساب غیر root اجرا شود؛ فقط DBهای موقت تازه و پورت loopback خودش را استفاده می‌کند. هشت گروه شامل مشخص‌کردن دامنه UUID هستند؛ موفقیت گروه برخورد به معنی رفع یکتایی سراسری نیست. احراز هویت trust فقط در این آزمایش مصنوعی است.

‏نشر GitHub/Docker Hub در Work انجام نشد. publish.sh فقط با مقصد مجاز IMAGE_REF و مسیر VERIFIED_EVIDENCE_DIR دارای هفت PASS_LIVE و Security موفق، همان Image ID ساخته و تست‌شده را Tag/Push می‌کند؛ Build دوباره ندارد. Login از جریان امن و موجود باشد؛ رمز یا توکن را در چت/ZIP نگذارید. پس از دریافت Digest واقعی، Manifest را با همان Digest رندر و استقرار را دوباره بررسی کنید. Git Push تنها پس از تعیین Remote و مجوز صریح انجام شود.

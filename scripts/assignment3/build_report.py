#!/usr/bin/env python3
"""Build the W2 editable report; render HTML with WeasyPrint separately."""
import json,re,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2];D=R/'docs/assignment3';E=R/'evidence/w2'
count=int(re.search(r'(\d+) passed',(E/'final-pytest.log').read_text()).group(1))
local=json.loads((E/'postgres-release/results.json').read_text())['results']
assert len(local)==8 and all(x['status']=='PASS_LOCAL' for x in local)
last=local[-1]['evidence'];tx=last['transaction']['transaction_id']
pages=[('۱. نتیجه واقعی مأموریت W2',f'''این گزارش، خروجی W1 را پس از بازاجرای مستقل و اصلاح کد شرح می‌دهد. مبنا Commit 1db657c و PDF رسمی تکلیف سوم است. فایل ورودی W1 و ۲۴۲ فایل داخل آن بدون مغایرت Hash تأیید شدند. بونوس‌های B1/B2 در دامنه نیستند.

**وضعیت نهایی: VERIFICATION_BLOCKED.** پروژه هنوز CORE_VERIFIED نیست؛ هیچ گیت Kubernetes با تست محلی جایگزین نشده است. همه فعالیت‌های قابل انجام در محیط حاضر تکمیل و بسته اجرای مستقل مقصد آماده شده است.

| بررسی تازه W2 | نتیجه | شاهد در evidence/w2 |
|---|---|---|
| Baseline سورس W1 | ۲۷۰ تست موفق | baseline-pytest.log |
| سورس نهایی و Regression جدید | {count} تست موفق | final-pytest.log |
| مرجع A1 در کپی مستقل | ۳۸ تست موفق | a1-regression.log |
| PostgreSQL واقعی | ۸ گروه PASS_LOCAL | postgres-release/results.json |
| CNPG CRD آفلاین | ۲ Cluster، ۲۵ Resource | manifests.json |
| E01–E07 و SEC | BLOCKED_ENV | kubernetes-final؛ security-verified-blocker.json |
| Build Image / انتشار | BLOCKED_ENV / BLOCKED_EXTERNAL | runtime-after-install.json |

شواهد W1 بدون تغییر نگه داشته شدند؛ نتیجه تازه در evidence/w2 است. هشت گروه PostgreSQL شامل یک تست مشخص‌کردن محدودیت UUID هستند؛ موفقیت آن به معنی رفع یکتایی سراسری نیست. گزارش حداکثر ۱۵ صفحه خواسته شده و این نسخه ۹ صفحه A4 دارد. تاریخ: ۲۴ نوامبر ۲۰۲۶، تهران؛ زمان فایل‌های ماشین‌خوان UTC است.'''),
('۲. معماری و تطبیق منابع Kubernetes', '''![معماری طراحی‌شده؛ اجرای کلاستر تأیید نشده است](assets/architecture.svg)

Client به Gateway می‌رسد. Gateway مالک حساب A0001..A1000 را شارد A و A1001..A2000 را شارد B تشخیص می‌دهد. عملیات محلی از Service همان شارد و انتقال بین شاردها از Coordinator و مشارکت‌کنندگان عبور می‌کند. IP ثابت Pod در مسیر اصلی وجود ندارد؛ کنترل هویت شارد و حساب حفظ شده است.

Gateway و هر شارد دو Replica اپلیکیشن دارند و HPA تا شش Replica مجاز است. Coordinator تک‌نمونه، بدون HPA و دارای Recreate و PVC مستقل است. منابع Namespace، Deployment، Service/NodePort، ConfigMap، Secret زمان استقرار، Job مهاجرت، PVC، HPA، PDB و NetworkPolicy تعریف شده‌اند.

هر دیتابیس از CR نوع Cluster اپراتور CloudNativePG استفاده می‌کند. طبق مستند رسمی، این اپراتور Pod/PVC را با Custom Pod Controller مدیریت می‌کند و StatefulSet نمی‌سازد. در گزارش و دمو نباید StatefulSet ساخته‌شده ادعا شود؛ نوع واقعی منابع باید نشان داده شود. مشاهده زنده این منابع همچنان مسدود است.

Image محلی طراحی‌شده banking-a3:w2 است؛ برچسب Registry منتشرشده نیست. BANK_IMAGE_REF به مولد Manifest و Build مشترک است. فایل k8s/banking.yaml از render.py ساخته می‌شود؛ نسخه اپراتور 1.27.4 به همراه Hash vendored است.'''),
('۳. Replication، دوام و Prepared Transaction',f'''برای هر شارد دو instance PostgreSQL با PVC مستقل ۲ GiB طراحی شده است. برنامه به Service با پسوند rw متصل می‌شود. سیاست دوام remote_apply، یک Standby همگام و dataDurability=required است. نبود Standby تأیید Commit را متوقف می‌کند و Readiness شارد نیز افت می‌کند. این هزینه availability آگاهانه پذیرفته شده است.

max_prepared_transactions برابر ۱۰۰ است. Schema و Seed افزایشی و idempotent هستند؛ ایجاد دوباره Pod، حساب موجود را Reset نمی‌کند. Receipt محلی همراه تغییر حساب و Receipt مشارکت‌کننده داخل Prepared Transaction ثبت می‌شوند. Journal تصمیم قبل از تحویل COMMIT پایدار است.

در آزمایش تازه PostgreSQL 17.12، Coordinator پس از تصمیم COMMIT واقعاً SIGSTOP شد؛ هر دو مشارکت‌کننده Prepared بودند. Primary A با توقف immediate خاموش و Standby ارتقا یافت. قبل از ادامه نوشتن، Standby همگام تازه ساخته شد. سپس فرایند Coordinator ادامه یافت و موتور Recovery خود سیستم، انتقال را COMMITTED کرد.

شناسه شاهد: `{tx}`. تعداد Receiptهای محلی حفظ‌شده در شارد A: **{last['acknowledged_receipts']}**. Payload و Result آن‌ها پیش و پس از ارتقا برابر بودند. موجودی منبع چهار واحد کم و مقصد چهار واحد زیاد شد؛ Prepared رهاشده باقی نماند. هیچ تصمیم یا موجودی با SQL ترمیم نشد.

این آزمایش فرایندهای واقعی و Replication واقعی دارد، ولی failover اپراتور Kubernetes نیست. Image Manifest PostgreSQL 17.6 است و هنوز Build/Pull/Run تأییدشده ندارد. quorum failover نسخه 1.27 آزمایشی است؛ annotation آن به تنهایی اثبات Fencing یا Single Writer نیست.'''),
('۴. Coordinator، سلامت و دامنه Idempotency', '''موتور 2PC و قرارداد Journal از W1 حفظ شد. NEW پس از Crash بدون تصمیم COMMIT به ABORT می‌رود؛ تصمیم COMMIT پایدار برگشت‌پذیر نیست. Receipt مشارکت‌کننده و Abort Tombstone مانع اثر تکراری و Prepare دیررس پس از ABORT می‌شوند. UNKNOWN/PENDING موفق اعلام نمی‌شوند.

در W1، Startup پیش از پاسخ‌گویی منتظر Recovery بود. W2 sweep اولیه را در task پس‌زمینه اجرا می‌کند تا /health قابل پاسخ باشد؛ /ready و درخواست مالی تازه تا پایان sweep مسدود می‌مانند. خطای موقت sweep با تأخیر و Log دوباره تلاش می‌شود. خطای Startup قفل Journal را در finally آزاد می‌کند؛ بازتولید W1 نشان داد Traceback نگه‌داشته‌شده می‌توانست نویسنده بعدی را مسدود کند.

Coordinator تک‌نمونه و تک‌نویسنده است. قفل فایل و Recovery محلی بررسی شدند؛ دسترسی UID 10001، fsGroup و SQLite روی PVC واقعی هنوز نیازمند کلاستر است. HA Coordinator ارائه نشده است.

Receipt عملیات محلی با UUID و Payload یکتا در همان شارد پایدار می‌شود. Retry همان درخواست در همان دامنه اثر تازه ندارد و Payload متفاوت در همان دامنه رد می‌شود. آزمایش مستقل نشان داد همان UUID در Local-A، Local-B و Coordinator برای درخواست‌های منطقی متفاوت پذیرفته می‌شود؛ Registry سراسری وجود ندارد.

این محدودیت Open است. Client باید برای هر عملیات منطقی UUID تازه بسازد و فقط همان Payload را در همان مسیر Retry کند. افزودن Registry مرکزی بدون طرح مهاجرت و آزمون Live می‌توانست مسیر Recovery و availability را تغییر دهد و انجام نشد. بنابراین ادعای یکتایی سراسری UUID ارائه نمی‌شود.'''),
('۵. اصلاح Runner و کیفیت شواهد', '''Oracle جدید فقط مجموع پول را نمی‌سنجد: موجودی تک‌تک حساب‌ها، نبود مقدار منفی، خالی‌شدن Preparedها، بقای Payload/Result Receiptهای قبلی، تطابق Receipt جدید با درخواست و legهای debit/credit هر COMMIT را بررسی می‌کند. تراکنش ABORTED نباید leg کامیت‌شده داشته باشد. Abort معتبر از معادله اثر مالی حذف می‌شود؛ نتیجه نامعلوم موجب موفقیت آزمون نمی‌شود.

E01 درخواست خواندن از Replica سالم و EndpointSliceها را هنگام حذف Pod ثبت می‌کند. تلاش‌های ناموفق خواندن پنهان نمی‌شوند. E02 هر دو شارد را آزمایش می‌کند، دو Prepared و COMMIT پایدار را پیش از تزریق ثبت و Role/LSN را نمونه‌برداری می‌کند. UID قدیم، Primary تازه و بازگشت Standby باید تأیید شوند. نمونه‌برداری، اثبات همه وضعیت‌های میان دو نمونه یا تحمل Partition نیست.

E04 سه gate واقعی Crash، Status نهایی، نبود Prepared و بازایجاد Pod Coordinator با Journal پایدار را بررسی می‌کند. E07 انقضای مهلت Caller حین درخواست، Retryهای هم‌زمان با UUID ثابت و رد Payload متعارض در همان دامنه را ثبت می‌کند.

هر اجرا مسیر تازه دارد؛ شواهد قدیمی بازنویسی نمی‌شود. سناریوی شکست‌خورده FAIL و وابسته‌های اجرا‌نشده NOT_RUN می‌شوند. E01–E07 فقط پس از اجرای واقعی روی context/namespace آزمایش و گذر از Oracle می‌توانند PASS_LIVE شوند. اجرای حاضر همه آن‌ها را BLOCKED_ENV ثبت کرد.

تست‌های جدید Oracle عمداً موارد «مجموع درست ولی حساب غلط»، «Receipt گم‌شده/عوض‌شده»، «Payload غلط»، «Prepared باقی‌مانده» و «leg کامیت برای ABORTED» را رد کردند. این تست‌ها PASS_LOCAL هستند و اجرای کلاستر را شبیه‌سازی‌شده قبول نکرده‌اند.'''),
('۶. HPA، Update، امنیت و Metrics', '''HPA فقط اپلیکیشن‌های Stateless را هدف می‌گیرد. CPU request هر اپلیکیشن 100m، حافظه request برابر 96Mi و limit برابر 256Mi است؛ حداقل/حداکثر Replica برابر ۲/۶ و هدف CPU برابر ۶۰٪ است. در E05 بار مالی دو شارد و 2PC تا پایان Scale-Up و Scale-Down ادامه دارد؛ بار خواندن جداگانه، خطا و duration و نمونه‌های desired/current ثبت می‌کند. تغییر دستی Replica ملاک پذیرش نیست.

E06 با release یکتا واقعاً revision تازه می‌سازد. نسخه بعدی Readiness عمداً خراب دارد و باید Event با HTTP 404 مشاهده شود. Rollback در finally اجرا می‌شود؛ تست واحد، اجرای cleanup حتی با شکست بررسی revision را تأیید کرد. PreStop، grace period و UUID برای درخواست قطع‌شده حفظ شدند. دیتابیس از این مسیر update نمی‌شود.

Probe مثبت امنیت از Gateway موجود انجام می‌شود؛ Pod آزمایش با app=gateway ساخته نمی‌شود تا وارد Service بیرونی نشود. Pod غیرمجاز نام و برچسب یکتا دارد. DNS failure یا Crash، قطع NetworkPolicy محسوب نمی‌شود؛ هم دسترسی مثبت و هم Timeout شبکه منفی لازم است. enforce شدن Policy هنوز BLOCKED_ENV است.

متریک‌ها شامل شمارنده HTTP/error، Histogram زمان تا Header، آخرین نتیجه Readiness، Inflight و State تراکنش Coordinator هستند. Gauge آمادگی وضعیت آخرین Probe است؛ پیش‌بینی سلامت آینده نیست. Label حساب یا UUID در Metrics وجود ندارد. Logs بازیابی و تصمیمات باقی هستند.

Secretها فقط زمان استقرار ساخته می‌شوند. Collector از Secret، kubeconfig یا Docker auth خروجی نمی‌گیرد و متن‌های حساس شناخته‌شده را Redact می‌کند. تست واحد، رمز مصنوعی داخل JSON تو در تو را حذف و داده مالی را حفظ کرد.'''),
('۷. آزمون‌های محلی مستقل و دامنه آن‌ها', '''Baseline W1 در W2 دوباره ۲۷۰ تست موفق داشت. سورس نهایی با ۱۸ تست جدید مجموعاً ۲۸۸ تست موفق و یک DeprecationWarning کتابخانه ثالث دارد. مرجع A1 در کپی جدا ۳۸ تست موفق داشت؛ وابستگی‌ها محیط A2 هستند، نه قفل دقیق A1.

| گروه PostgreSQL تازه | نتیجه |
|---|---|
| Seed مجدد پس از واریز واقعی، بدون Reset | PASS_LOCAL |
| Retry موازی واریز/برداشت/انتقال و تعارض UUID | PASS_LOCAL |
| ۹۰ عملیات مختلط و معادله پول | PASS_LOCAL |
| Crash فرایند Coordinator در سه gate و Recovery | PASS_LOCAL |
| توقف پاسخ و افت Readiness بدون Standby | PASS_LOCAL |
| قرارداد HTTP Gateway/Shard/Coordinator با DB واقعی | PASS_LOCAL |
| مشخص‌کردن دامنه برخورد UUID | PASS_LOCAL؛ یکتایی سراسری برقرار نیست |
| Prepared دوطرفه، توقف Coordinator و ارتقای DB | PASS_LOCAL |

PostgreSQL و WAL و فرایندهای Crash/Stop واقعی‌اند. انتقال فراخوانی Engine به Participant از MockTransport و قرارداد HTTP از ASGI درون‌فرایندی استفاده می‌کند؛ این به معنی تست Service DNS، Container یا Kubernetes نیست. داده‌ها fixture تازه و ایزوله‌اند. مقدار اولیه شارد B مطابق سورس A2 برابر ۹۹۹۵۰۰ است؛ Oracle از مقدار واقعی شروع می‌کند.

نتایج خام در evidence/w2/postgres-release/results.json، Logs Primary/Standby و paused-coordinator.log هستند. تست‌های محلی مراحل خرابی Kubernetes، امنیت CNI، PVC، HPA یا Rollout را PASS نکرده‌اند.'''),
('۸. وضعیت الزامات و هفت آزمایش', '''| الزام Core | وضعیت |
|---|---|
| C01 استقرار، Service Discovery و ورودی | BLOCKED_ENV |
| C02 Primary/Standby پایدار و Failover اپراتور | BLOCKED_ENV |
| C03 Self-healing و Probeها در کلاستر | BLOCKED_ENV |
| C04 HPA خودکار زیر بار | BLOCKED_ENV |
| C05 Update و Rollback زیر بار | BLOCKED_ENV |
| C06 Config/Secret، Policy و مشاهده‌پذیری زنده | BLOCKED_ENV |
| C07 تضمین تراکنش هنگام تغییرات کلاستر | BLOCKED_ENV |

| آزمایش الزامی | وضعیت |
|---|---|
| E01 خرابی Pod اپلیکیشن | BLOCKED_ENV |
| E02 خرابی Primary دیتابیس | BLOCKED_ENV |
| E03 تراکنش‌های هم‌زمان | BLOCKED_ENV |
| E04 وقفه Coordinator | BLOCKED_ENV |
| E05 Autoscaling زیر بار | BLOCKED_ENV |
| E06 Rolling Update و Rollback | BLOCKED_ENV |
| E07 درخواست‌های تکراری | BLOCKED_ENV |

SEC نیز BLOCKED_ENV است. ماتریس پذیرش کامل در سه قالب JSON/CSV/Markdown مسیر کد، فرمان و شاهد هر ردیف را دارد. این جدول وجود کد را انکار نمی‌کند؛ نشان می‌دهد شرط پذیرش Live هنوز تحقق نیافته است. هیچ درصد حدسی یا نمره استاد از تعداد تست‌ها محاسبه نشده است.'''),
('۹. بلاکر، تحویل و اقدام مالک', '''ابزارهای kubectl 1.33.1، Minikube 1.36.0 و Docker 27.5.1 نصب شدند. Docker/containerd در محیط ایزوله امتحان شد و با منع mount و ساخت Unix Socket شکست خورد. Docker build کد ۱ و Minikube پس از نصب ابزار کد ۶۹ گرفت؛ پیام مشترک socket: operation not permitted بود. Server dry-run نیز به علت نبود context واقعی ممکن نشد.

یک خطای واقعی تشخیص محیط نیز اصلاح شد: docker info --format با وجود خطای اتصال در این محیط کد صفر می‌داد. Preflight اکنون JSON واقعی Server.Version را می‌سنجد و مقدار null/خالی را نمی‌پذیرد. بازاجرای toolkit پس از اصلاح، BLOCKED_ENV و ZIP تشخیصی معتبر تولید کرد؛ تلاش ناموفق قبلی حذف نشد.

**اقدام اصلی مالک:** بسته را روی Ubuntu/WSL2 آزمایشی دارای Docker سالم استخراج و از ریشه source فرمان `bash scripts/assignment3/run_w2.sh` را اجرا و فایل EVIDENCE.zip چاپ‌شده را برای ممیزی برگرداند. Runner Port Forward را خودش مدیریت می‌کند؛ توقف پایان کار PVC و Journal را حذف نمی‌کند. مسیر کامل موفقیت toolkit هنوز NOT_RUN است.

انتشار GitHub و Docker Hub جداگانه BLOCKED_EXTERNAL است: مقصد و اتصال مجاز مشخص نشده و گیت Live هم بسته نشده است. publish.sh فقط همان Image ID ساخته‌شده و تأییدشده با E01–E07 و Security موفق را Tag/Push می‌کند. ویدیو NOT_RUN است؛ سناریوی حداکثر بیست دقیقه طبق ترتیب PDF تحویل شده است. هیچ رمز یا توکن در گفت‌وگو درخواست نشده است.

منابع رسمی بررسی‌شده: cloudnative-pg.io/docs/1.27/controller، failover و release_notes/v1.27 و CHANGELOG مخزن kubernetes/minikube. CNPG 1.27.4 طبق Release Notes خارج از پشتیبانی است؛ Pinهای W1 برای آزمایش بازتولیدپذیر حفظ شدند و ارتقای بدون محیط تست انجام نشد. PDF رسمی مرجع نهایی پذیرش باقی است.''')]
assert len(pages)==9
D.mkdir(parents=True,exist_ok=True)
(D/'TECHNICAL_REPORT_FA.md').write_text('\n\n---\n\n'.join('# ‏'+title+'\n\n'+body for title,body in pages))
css="""@font-face{font-family:Report;src:url('assets/NotoNaskhArabic-Regular.ttf')}@page{size:A4;margin:16mm}*{box-sizing:border-box}body{font-family:Report,serif;font-size:12.1pt;line-height:1.65;color:#193e44;margin:0;direction:rtl}section{break-after:page}section:last-child{break-after:auto}h1{font-size:21pt;border-bottom:2px solid #b77751;padding-bottom:8px;margin:0 0 12px}p{margin:9px 0;text-align:justify}table{border-collapse:collapse;width:100%;font-size:10.3pt;margin:10px 0}th,td{border:1px solid #c3d4d6;padding:5px 7px;text-align:right}th{background:#e6f0f1}img{max-width:100%;max-height:80mm;display:block;margin:auto}code{font-size:8.5pt;direction:ltr}footer{border-top:1px solid #cad9db;padding-top:8px;margin-top:16px;color:#6b7478;font-size:10pt}strong{color:#915c3b}"""
sections=[]
for i,(title,body) in enumerate(pages,1):
 content=subprocess.run(['pandoc','-f','markdown','-t','html'],input=body,capture_output=True,text=True,check=True).stdout
 sections.append(f'<section><h1>{title}</h1>{content}<footer>تکلیف سوم سیستم‌های توزیع‌شده | W2 | {i} / ۹</footer></section>')
(D/'TECHNICAL_REPORT_FA.html').write_text('<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><title>گزارش فنی W2</title><style>'+css+'</style><body>'+''.join(sections)+'</body></html>')
print('Built 9 report sections; print and inspect PDF separately.')

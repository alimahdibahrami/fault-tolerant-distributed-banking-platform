from pathlib import Path
import subprocess,html,json
r=Path('docs/assignment3')
svg='''<svg xmlns="http://www.w3.org/2000/svg" width="740" height="360" viewBox="0 0 740 360"><defs><marker id="a" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0,0 L6,3 L0,6" fill="none" stroke="#176570"/></marker></defs><rect width="740" height="360" rx="12" fill="#eef5f5"/><g stroke="#176570" stroke-width="2" fill="none" marker-end="url(#a)"><path d="M120 175H210"/><path d="M330 175H400V80H450"/><path d="M400 175V270H450"/><path d="M570 80H615"/><path d="M570 270H615"/><path d="M270 200V270H300"/><path d="M370 270V110H450"/><path d="M370 270H450"/></g>'''
for x,y,w,h,t in [(20,150,100,50,'Client'),(210,150,120,50,'Gateway ×2+'),(450,55,120,50,'Shard A ×2+'),(450,245,120,50,'Shard B ×2+'),(615,35,105,90,'DB A: P + S'),(615,225,105,90,'DB B: P + S'),(225,270,130,55,'Coordinator ×1')]:
 svg+=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="white" stroke="#176570"/><text x="{x+w/2}" y="{y+h/2+5}" text-anchor="middle" font-family="sans-serif" font-size="13" fill="#16383e">{t}</text>'
svg+='<text x="280" y="343" text-anchor="middle" font-family="sans-serif" font-size="12">SQLite Journal · PVC · exclusive lock</text><text x="660" y="157" text-anchor="middle" font-family="sans-serif" font-size="12">sync WAL</text><text x="660" y="177" text-anchor="middle" font-family="sans-serif" font-size="12">separate PVCs</text></svg>'
(r/'assets/architecture.svg').write_text(svg)
pages=[('۱. دامنه و نتیجه واقعی', '''این گزارش تکلیف سوم را بر پایه سورس تکلیف دوم شرح می‌دهد. صورت رسمی PDF مرجع الزامات است؛ بونوس Multi-VM و از دست رفتن دائمی VM در دامنه W1 نیستند. فایل‌های ورودی درجا تغییر نکردند و هش همه آن‌ها تأیید شد.

**وضعیت تحویل: CORE_IMPLEMENTED_VERIFICATION_BLOCKED.** سورس و مسیر اجرای الزامات پایه آماده شده‌اند، ولی Core هنوز روی Kubernetes تأیید نشده است. وجود Manifest یا موفقیت تست محلی معادل پذیرش Core نیست.

| نوع بررسی | نتیجه واقعی | شاهد |
|---|---|---|
| Regression ورودی A2 | ۲۶۳ تست موفق | baseline-core-pytest.log |
| Regression نهایی و قراردادهای A3 | ۲۷۰ تست موفق | final-pytest.log |
| آزمایش محلی PostgreSQL | ۷ گروه موفق | local-postgres/results.json |
| schema دو Cluster اپراتور | معتبر در CRD آفلاین | manifest-validation.json |
| E01 تا E07 در Kubernetes | BLOCKED_ENV | assignment3/summary.json |
| Image Build / Docker Hub | BLOCKED_ENV / BLOCKED_EXTERNAL | environment.json |

همه مسیرهای شاهد نسبت به پوشه evidence هستند؛ فایل‌های واحد در evidence/w1 قرار دارند. Docker، kubectl و Minikube در محیط اجرا موجود نبودند. PostgreSQL 17.12 مستقل در پوشه آزمایشی نصب و اجرا شد. هیچ انتشار، Push، ادعای ضبط ویدیو یا درصد پیشرفت حدسی انجام نشده است.

تاریخ گزارش: ۲۴ نوامبر ۲۰۲۶، تهران. راهنمای بازتولید، ماتریس پذیرش و Handoff در همین بسته قرار دارند.'''),
('۲. معماری و استقرار', '''![معماری](assets/architecture.svg)

Gateway مالک حساب را با بازه‌های ثابت A0001..A1000 و A1001..A2000 تعیین می‌کند. خواندن و عملیات داخل شارد به Service همان شارد می‌روند. انتقال بین شاردها به Coordinator و سپس دو مشارکت‌کننده می‌رسد. هیچ مسیر اصلی به Pod IP ثابت وابسته نیست.

برای Gateway و هر شارد ابتدا دو Replica اپلیکیشن تعریف شده است. HPA می‌تواند آن‌ها را تا شش Replica افزایش دهد. در حالت Service Discovery هویت Replica می‌تواند نام Pod باشد؛ هویت شارد و حساب همچنان اعتبارسنجی می‌شود. در Compose کنترل قبلی A1/A2 باقی است.

منابع شامل Namespace، چهار Deployment، Service داخلی و NodePort، ConfigMap، دو Cluster CR، Migration Job، PVC Journal، HPA، PDB و NetworkPolicy هستند. اپراتور CNPG به جای StatefulSet، Pod و PVC دیتابیس‌ها را مدیریت می‌کند؛ این معادل انتخابی برای بار stateful است.

همه منابع در k8s/banking.yaml و مولد آن در scripts/assignment3/render.py هستند. اپراتور کامل نسخه 1.27.4 همراه هش در vendor نگهداری می‌شود. Image محلی اپلیکیشن banking-a3:w1 و Image دیتابیس ghcr.io/cloudnative-pg/postgresql:17.6 است؛ Build و تطابق اجرایی این Imageها در این محیط اثبات نشده‌اند.'''),
('۳. داده، Replication و Fencing', '''هر شارد دو instance PostgreSQL با PVC مستقل ۲ GiB دارد: یک Primary و یک Standby واقعی مبتنی بر WAL Streaming. اپلیکیشن‌ها فقط از Service با پسوند rw استفاده می‌کنند. تنظیم max_prepared_transactions برابر ۱۰۰ است؛ Schema و Receiptهای مالی نیز WAL می‌شوند.

سیاست دوام remote_apply با یک Standby و dataDurability: required انتخاب شده است. نبود Standby باید تأیید Commit را متوقف کند. این تصمیم هزینه availability دارد و عامدانه از تنزل به Replication ناهمگام اجتناب می‌کند. Schema و Seed از A2 حفظ و جدول Receipt محلی به صورت افزایشی اضافه شده‌اند؛ Restart حساب موجود را دوباره مقداردهی نمی‌کند.

ارتقا و بازپیوستن Primary قبلی در Kubernetes به اپراتور واگذار شده است. قابلیت quorum failover نسخه 1.27 به صورت آزمایشی فعال است؛ این annotation گواه ایمنی نیست. در E02 باید Primary جدید، بازگشت Standby و فقط یک Writer واقعاً مشاهده شوند. حذف اجباری Pod روی Node جداشده یا ارتقای دستی بدون Fencing مجاز نیست.

در آزمایش محلی، Primary واقعاً با توقف immediate خاموش شد؛ وجود نداشتن postmaster.pid قدیمی بررسی شد، Standby ارتقا یافت و قبل از پذیرش نوشتن، Standby همگام تازه از Primary جدید ساخته شد. ۹۸ Receipt محلی و یک تراکنش Prepared حفظ شدند. Commit Prepared پس از ارتقا فقط یک‌بار موجودی را چهار واحد کاهش داد.

این آزمایش با PostgreSQL 17.12 و مدیریت مستقیم فرایند اجرا شده است؛ رفتار اپراتور، PVC یا failover واقعی Kubernetes را تأیید نمی‌کند. قطع Standby در آزمایش جدا نیز نشان داد پاسخ نویسنده حداقل یک ثانیه متوقف ماند و بعد از بازگشت Standby یک اثر مالی ثبت شد.'''),
('۴. صحت تراکنش و بازیابی Coordinator', '''موتور 2PC تکلیف دوم حفظ شده است. Journal ابتدا NEW و مشخصات مشارکت‌کنندگان را پایدار می‌کند. پس از Prepare، تصمیم COMMIT یا ABORT با SQLite synchronous=FULL پیش از ارسال ثبت می‌شود. تصمیم COMMIT برگشت‌پذیر نیست؛ رکورد NEW بعد از Crash با ABORT بازیابی می‌شود.

Receipt مشارکت‌کننده داخل همان Prepared Transaction قرار دارد. Tombstone مربوط به ABORT مانع از موفق‌شدن Prepare دیررس پس از تأیید لغو است. نتیجه ناتمام PENDING می‌ماند؛ حالت UNKNOWN موفق اعلام نمی‌شود. موتور در Startup و دوره‌ای تصمیم‌های ناتمام را دوباره تحویل می‌دهد.

Journal روی PVC مستقل ۱ GiB قرار دارد. Coordinator فقط یک Replica با Recreate است و HPA ندارد. قفل فایل انحصاری مانع شروع نویسنده دوم روی همان فایل می‌شود؛ HA Coordinator ارائه نشده است. توقف موقت آن پذیرفته می‌شود تا تصمیم‌ها از بین نروند.

برای واریز، برداشت و انتقال داخل شارد جدول local_operation_receipts افزوده شد. UUID، Payload و نتیجه یا خطای قطعی همراه تغییر حساب‌ها در یک تراکنش Commit می‌شوند. Insert یکتا و قفل ردیف، Retry هم‌زمان را سری می‌کنند؛ Payload متفاوت با همان شناسه رد می‌شود. قفل حساب‌ها در ترتیب ثابت گرفته می‌شود.

Gateway در Kubernetes شناسه UUID را برای همه mutationها لازم می‌داند. Compose قبلی برای سازگاری همچنان درخواست بدون شناسه را می‌پذیرد؛ آن حالت تضمین Retry ندارد. محدوده یکتایی Receipt محلی، شارد است و Journal فضای جدا دارد؛ Client باید برای هر عملیات منطقی UUID تازه بسازد و فقط Payload یکسان را تکرار کند. شناسه سراسری مشترک بین همه مسیرها enforce نشده است.'''),
('۵. Self-healing، مقیاس و تغییر نسخه', '''Probe سلامت پردازش از آمادگی بانکداری جدا است. /health وابسته به DB نیست؛ /ready شارد هویت، کامل‌بودن حساب‌ها و writable بودن Primary را بررسی می‌کند. در استقرار A3 وجود Standby همگام هم بررسی می‌شود؛ نقش bank فقط برای مشاهده آمار Replication عضو pg_read_all_stats است. Readiness Coordinator به وجود Engine و دسترسی Journal وابسته است. Gateway آمادگی شاردها و Coordinator را ترکیب می‌کند.

Probe Startup زمان شروع می‌دهد، Liveness خرابی پردازش را تشخیص می‌دهد و Readiness Pod ناسالم را از مسیر Service خارج می‌کند. دسترسی مالی مسدودکننده در endpointهای async به Thread Pool منتقل شده است. Statement Timeout و Lock Timeout کران انتظار DB را محدود می‌کنند، اما لغو انتظار به تنهایی شکست قطعی Commit را ثابت نمی‌کند.

اپلیکیشن‌ها CPU request برابر 100m، حافظه request برابر 96Mi و limit برابر 256Mi دارند. HPA از CPU utilization هدف ۶۰٪ با حداقل ۲ و حداکثر ۶ Replica استفاده می‌کند. Metrics Server در پروفایل Minikube فعال می‌شود. E05 باید افزایش و کاهش واقعی Replica را همراه Snapshot موجودی نشان دهد؛ عملکرد، throughput یا latency کلاستر هنوز اندازه‌گیری نشده است.

Rolling Update اپلیکیشن با maxUnavailable=0 و maxSurge=1 انجام می‌شود. PreStop پنج ثانیه، Termination Grace پنجاه ثانیه و مهلت خاتمه Uvicorn سی‌وپنج ثانیه است. درخواستی که پاسخ نگیرد باید با UUID بازیابی شود؛ موفقیت برای درخواست نیمه‌تمام فرض نمی‌شود.

E06 revision سالم را زیر بار اعمال می‌کند، سپس Readiness نسخه بعدی را عمداً خراب و Rollback می‌کند. قبل، حین و بعد از تزریق بار مالی ادامه دارد. دیتابیس از این مسیر Rolling Update نمی‌شود و primaryUpdateStrategy آن supervised است.'''),
('۶. امنیت و مشاهده‌پذیری', '''Shard Map و SQL در ConfigMap هستند؛ نام کاربر و رمز هر شارد در Secret زمان راه‌اندازی ساخته می‌شوند. Secret واقعی و فایل env فعال در خروجی نیست. اسکریپت ایجاد Secret از چرخش ضمنی رمز موجود جلوگیری می‌کند. Image اپلیکیشن از کاربر غیر root، فایل‌سیستم فقط‌خواندنی و حذف Capability استفاده می‌کند؛ Journal و tmp محل‌های نوشتن مشخص هستند.

Calico برای اعمال NetworkPolicy انتخاب شده است. Policy نمونه ورود به اپلیکیشن هر شارد را فقط از Podهای Gateway و Coordinator همان Namespace می‌پذیرد. همه شبکه به صورت deny-all تعریف نشده است؛ ارتباط‌های لازم اپراتور و DB محدود به این Policy نیستند. این بسته احراز هویت کاربردی یا TLS سرتاسری Client را ادعا نمی‌کند.

Security Runner ابتدا DNS را حل می‌کند، دسترسی Pod مجاز را تأیید و سپس Timeout شبکه از Pod فاقد برچسب مجاز را بررسی می‌کند. خطای DNS، Crash یا نبود Image PASS تلقی نمی‌شود. نتیجه اعمال Policy هنوز BLOCKED_ENV است.

متریک bank_http_requests_total بر حسب مسیر ثابت و Status HTTP و متریک bank_coordinator_transactions بر حسب State در /metrics ارائه می‌شوند. Label حساب و UUID در متریک وجود ندارد. Logهای A2 از تغییر سلامت Replica، Prepare، تصمیم پایدار، Recovery و عدم قطعیت خروجی می‌دهند. شناسه حساب‌های fixture در بعضی Logها دیده می‌شود؛ رمز و توکن لاگ نمی‌شوند.

برای مشاهده عملی باید Logs، Events، top pods، HPA و Snapshot DB کنار هم ثبت شوند. هیچ ادعای enforce شدن امنیت، عملکرد HPA یا صحت probeها در کلاستر صرفاً از روی فایل YAML ارائه نشده است.'''),
('۷. روش آزمون و شواهد واقعی', '''آزمون ورودی A2 در محدوده tests برابر ۲۶۳ PASS بود. اجرای اولیه pytest روی کل Export به علت نام‌های ماژول تکراری آزمایشگاه قدیمی بونوس در جمع‌آوری خطا داشت؛ دامنه Regression معتبر به صورت صریح tests تعیین شد. سورس A1 بدون تغییر در یک کپی مستقل نیز با ۳۸ تست موفق بررسی شد؛ نسخه وابستگی‌ها مطابق محیط A2 بود، نه قفل دقیق A1. پس از هفت تست جدید، نتیجه نهایی ۲۷۰ PASS با یک DeprecationWarning کتابخانه ثالث است.

| آزمایش محلی با DB واقعی | نتیجه |
|---|---|
| Schema/Seed مجدد بدون Reset | PASS |
| Retry موازی واریز، برداشت و انتقال محلی + تعارض UUID | PASS |
| ۹۰ عملیات موازی؛ مجموع واریز منهای برداشت = ۳۰ | PASS |
| Crash فرایند Coordinator در سه gate و بازیابی Journal | PASS |
| توقف تأیید نوشتن هنگام نبود Standby | PASS |
| قرارداد HTTP Gateway/Shard/Coordinator با DB واقعی | PASS |
| ارتقای Standby پس از توقف Primary و بازیابی Prepared | PASS |

در gate پس از Prepare اول، خروج فرایند ۸۶ و بازیابی نهایی ABORTED مشاهده شد؛ بعد از تصمیم پایدار و بعد از Ack اول، بازیابی COMMITTED بود. هیچ Prepared رهاشده پس از Recovery باقی نماند. مسیر HTTP در آزمون قرارداد ASGI درون‌فرایندی است؛ در آزمون Engine از MockTransport برای ارسال استفاده می‌شود، اما SQL، WAL، Replication و Crash واقعی هستند.

فایل local-postgres/results.json وضعیت حساب‌ها، مجموع پول، GID و Status تراکنش‌ها را ثبت می‌کند. Total اولیه A برابر ۱۰۰۰۰۰۰ و B برابر ۹۹۹۵۰۰ بود؛ اختلاف Seed موجود A2 حفظ شد. Oracle همیشه از Snapshot اولیه همان اجرا استفاده می‌کند و همه حساب‌ها را در آزمایش‌های Kubernetes تطبیق می‌دهد؛ فرض ۱۰۰۰ برای همه حساب‌ها ندارد.'''),
('۸. آزمایش‌های اجباری و ادامه پذیرش', '''| شناسه | مسیر قابل بازتولید | وضعیت واقعی |
|---|---|---|
| E01 | حذف Pod شارد حین بار مالی | BLOCKED_ENV |
| E02 | خرابی Primary، مشاهده ارتقا و Single Writer | BLOCKED_ENV |
| E03 | عملیات موازی مختلط و Oracle همه حساب‌ها | BLOCKED_ENV |
| E04 | سه Crash حساس و بازایجاد Pod Coordinator | BLOCKED_ENV |
| E05 | CPU load، Scale-Up/Down خودکار و DB oracle | BLOCKED_ENV |
| E06 | revision سالم، شکست Readiness و Rollback زیر بار | BLOCKED_ENV |
| E07 | انقضای مهلت Client و Retry همان UUID | BLOCKED_ENV |

Runner فایل مستقل JSON برای هر سناریو و Summary ماشین‌خوان و انسانی تولید می‌کند. Snapshot DB، فرمان تزریق و خروجی kubectl کنار هم ثبت می‌شوند. در این اجرا نبود kubectl و Minikube مانع همه سناریوها بود؛ آزمایش محلی جای آن‌ها ثبت نشده است.

Build Image نیز به علت نبود Docker انجام نشد. اتصال مجاز Docker Hub و Remote GitHub در اختیار نبود؛ انتشار BLOCKED_EXTERNAL است. Branch و تاریخچه محلی همراه Patch و Git Bundle برای تحویل وجود دارد. ویدیو ضبط نشده؛ سناریوی ترتیبی حداکثر بیست دقیقه و Runbook آماده است.

**اقدام لازم برای ادامه:** بسته را در محیط آزمایشی دارای Docker/Minikube اجرا کنید؛ ابتدا cluster.sh up و سپس experiments.py و security.py. اگر نتیجه FAIL بود، قبل از تغییر Status باید خطا رفع و شواهد دوباره تولید شوند. W2 باید non-root PVC، webhook/CRD، HPA، Fencing و Policy را مستقل بررسی کند.

منابع طراحی: PDF رسمی ورودی؛ سورس A1/A2؛ مستندات رسمی نسخه 1.27 CloudNativePG در مسیرهای replication، failover، installation_upgrade و failure_modes در cloudnative-pg.io/docs/1.27. نسخه اپراتور vendored است؛ quorum failover آن آزمایشی است. این گزارش ۸ صفحه دارد و فاقد ادعای CORE_VERIFIED است.''')]
md='\n\n---\n\n'.join('# ‏'+title+'\n\n'+text for title,text in pages)
(r/'TECHNICAL_REPORT_FA.md').write_text(md)
css='''@font-face{font-family:Report;src:url('assets/NotoNaskhArabic-Regular.ttf')}@page{size:A4;margin:16mm}*{box-sizing:border-box}body{font-family:Report,'Noto Naskh Arabic',serif;font-size:12.1pt;line-height:1.65;color:#193e44;margin:0;direction:rtl}section{break-after:page;position:relative}section:last-child{break-after:auto}h1{font-size:21pt;border-bottom:2px solid #b77751;padding-bottom:8px;margin:0 0 12px}p{margin:9px 0;text-align:justify}table{border-collapse:collapse;width:100%;font-size:10.3pt;margin:10px 0}th,td{border:1px solid #c3d4d6;padding:5px 7px;text-align:right}th{background:#e6f0f1}img{max-width:100%;max-height:85mm;display:block;margin:auto}code{font-size:9pt;direction:ltr;unicode-bidi:isolate}footer{border-top:1px solid #cad9db;padding-top:8px;margin-top:16px;color:#6b7478;font-size:10pt}strong{color:#915c3b}'''
sections=[]
for i,(title,text) in enumerate(pages,1):
 content=subprocess.run(['pandoc','-f','markdown','-t','html'],input=text,text=True,capture_output=True,check=True).stdout
 sections.append(f'<section><h1>{title}</h1>{content}<footer>تکلیف سوم سیستم‌های توزیع‌شده | W1 | {i} / ۸</footer></section>')
(r/'TECHNICAL_REPORT_FA.html').write_text('<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><title>گزارش فنی W1</title><style>'+css+'</style><body>'+''.join(sections)+'</body></html>')

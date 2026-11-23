# ‏ممیزی و تغییرات W2

‏مبنای تغییر: سورس نهایی W1 در Commit `1db657c`؛ هش ZIP ورودی `732fb75794ca247c2ce982a98f19e5082426b2227c0c7fa9f697efc45d4647c3`. هیچ Patch روی سورس نهایی دوباره اعمال نشد. تاریخ بررسی: ۲۴ نوامبر ۲۰۲۶، تهران. وضعیت نهایی **VERIFICATION_BLOCKED** است.

| شناسه | یافته و اثر | اصلاح / تصمیم | وضعیت و شاهد |
|---|---|---|---|
| F01 · P0 | Docker runtime و Kubernetes موجود نبودند؛ نصب client کافی نبود | kubectl 1.33.1، Minikube 1.36.0 و Docker 27.5.1 نصب و شروع واقعی امتحان شد؛ containerd به علت منع Unix Socket و mount شروع نشد | Blocked؛ runtime-after-install.json و docker-daemon-attempt.json |
| F02 · P1 | Startup Coordinator منتظر Recovery بود؛ health قبل از پایان آن پاسخ نمی‌داد | Recovery اولیه در task پس‌زمینه؛ Liveness فعال، Readiness و درخواست مالی تا پایان sweep مسدود | Resolved locally؛ test_liveness_survives_slow_initial_recovery؛ Live blocked |
| F03 · P2 | خطای Startup می‌توانست قفل Journal را با Traceback نگه دارد | finally بیرونی برای آزادسازی همیشگی قفل | Resolved؛ بازتولید واقعی W1 در w1-startup-reproduction.log و Regression جدید |
| F04 · P2 | Duration فقط در Header بود و gauge آمادگی وجود نداشت | Histogram زمان تا Header، شمارنده خطای 500، gauge آخرین Readiness و Inflight؛ exporter روی event loop | Resolved locally؛ تست metrics؛ Live scrape blocked |
| F05 · P1 | Oracle حفظ Payload/Result Receiptهای قبلی را نمی‌سنجید | مقایسه ردیف کامل Receiptهای پیشین، Payload جدید، هر حساب، Prepared و legهای 2PC | Resolved locally؛ تست‌های جهش Receipt/Account/Prepared/Abort؛ اجرای Oracle روی کلاستر blocked |
| F06 · P1 | E02 فقط شارد A و حالت نهایی Writer را می‌سنجید | هر دو شارد، نمونه‌برداری Role/LSN، دو Prepared و تصمیم COMMIT قبل خرابی، شاهد UID قدیم و برگشت Standby | Implemented / Live blocked؛ hook توقف واقعی در آزمایش PostgreSQL بررسی شد |
| F07 · P1 | بار مالی E05 می‌توانست قبل از Scale تمام شود | بار مالی پیوسته دو شارد و 2PC طی Scale-Up و Scale-Down؛ ثبت متریک و خطاهای بار خواندن | Implemented / Live blocked |
| F08 · P1 | E06 با BANK_RELEASE ثابت در اجرای بعدی ممکن بود revision نسازد؛ خطای تست نسخه خراب را باقی می‌گذاشت | release یکتا، نسل جدید، Event واقعی Readiness 404 و Rollback در finally | Cleanup در unit بررسی شد؛ Live blocked |
| F09 · P2 | Pod مجاز Security با app=gateway ممکن بود وارد Service بیرونی شود | Probe مثبت از Gateway موجود؛ Pod غیرمجاز با نام یکتا و برچسب جدا؛ Guard Namespace | Implemented / Live blocked؛ گیت محیط قبل از mutation تست شد |
| F10 · P1 | UUID بین شاردها و Local/Coordinator Registry سراسری ندارد | دامنه Retry با آزمایش برخورد مشخص شد؛ Registry سراسری بدون برنامه مهاجرت/بازیابی اضافه نشد | Open؛ postgres-release/results.json، global_uniqueness_enforced=false |
| F11 · P2 | خروجی docker info --format در همین محیط با وجود خطای Socket کد صفر می‌داد | بررسی JSON واقعی Server.Version و رد null/خالی در preflight و toolkit | Resolved؛ تست null-server و toolkit-verified-blocker |
| F12 · P2 | توقف بعدی Runner با شکست قبلی به صورت BLOCKED_ENV گزارش می‌شد | سناریوی اجراشده FAIL؛ وابسته‌های اجرا‌نشده NOT_RUN؛ مسیر خروجی تازه و حفظ شواهد قبلی | Resolved locally؛ Live path همچنان اجرا نشده |
| F13 · P2 | تحویل نیازمند چند ترمینال و جمع‌آوری دستی بود | run_w2.sh/run_w2.py با Port Forward تحت مالکیت خودش، خروجی ZIP تشخیصی، توقف غیرحذفی اختیاری | مسیر بلاکر واقعاً اجرا شد؛ مسیر کامل موفقیت NOT_RUN |
| F14 · P2 | publish.sh قبلی Image را مجدداً Build و بدون بررسی گیت‌ها Push می‌کرد | نیاز به E01–E07 و Security موفق، Image ID ساخته‌شده و تست‌شده، Tag همان Image بدون Build دوباره | Guard واحد PASS_LOCAL؛ انتشار BLOCKED_EXTERNAL |

‏مسیر شاهدهای کوتاه جدول نسبت به `evidence/w2/` است. «Resolved locally» به معنی تأیید Kubernetes نیست. کد 18 تست جدید در `tests/assignment3/test_w2_audit.py` قرار دارد؛ مجموع سورس نهایی ۲۸۸ تست موفق است.

## ‏ریسک‌های W1

| ریسک | تصمیم | دلیل |
|---|---|---|
| Failover و Single Writer اپراتور | Blocked | آزمایش محلی توقف Primary، Sync و بازیابی 2PC موفق است؛ اپراتور واقعی هنوز اجرا نشده |
| Journal روی PVC با UID 10001 | Blocked | قفل و Recovery محلی موفق‌اند؛ fsGroup، PVC و Recreate روی کلاستر نیاز به شاهد دارند |
| UUID و Retry | Open / محدود به قرارداد روشن | یک UUID تازه برای هر عملیات منطقی؛ تکرار فقط همان Payload در همان مسیر. برخورد بین دامنه‌ها سراسری رد نمی‌شود |
| StatefulSet | توضیح معماری Resolved؛ مشاهده Live Blocked | مستند رسمی CNPG استفاده از Custom Pod Controller و PVC را تأیید می‌کند؛ StatefulSet جعلی اضافه نشد. در دمو لیست StatefulSet و Cluster/Pod/PVC واقعی نشان داده شود |
| Security enforcement | Blocked | Policy و Probe موجودند؛ CNI و اتصال ممنوع هنوز زنده بررسی نشده‌اند |
| نسخه‌های زیرساخت | Open برای ارتقای آینده | نسخه‌های W1 برای بازتولید حفظ شدند. مستند رسمی CNPG 1.27.4 را آخرین نسخه و خارج از پشتیبانی معرفی می‌کند؛ ارتقای بدون محیط آزمایش انجام نشد |

## ‏معنی نتیجه UUID

‏در تست برخورد، یک UUID در Local-A، Local-B و Coordinator برای سه درخواست منطقی متفاوت پذیرفته شد. Retry جداگانه همان درخواست در هر دامنه اثر جدید نداشت. نتیجه آزمون، اثبات دامنه تضمین است؛ اثبات یکتایی سراسری نیست. افزودن Registry مرکزی به Gateway وابستگی تازه، مهاجرت شناسه‌های قبلی و مسیر Recovery جدید ایجاد می‌کند؛ در محیط فاقد Live Test این تغییر پرریسک انجام نشد.

## ‏منابع طراحی بررسی‌شده

- PDF رسمی داخل reference/inputs: الزامات Core و هفت سناریو مرجع پذیرش‌اند.
- https://cloudnative-pg.io/docs/1.27/controller/ — کنترل Pod و PVC بدون StatefulSet.
- https://cloudnative-pg.io/docs/1.27/failover/ — فرایند failover و آزمایشی بودن quorum.
- https://cloudnative-pg.io/docs/1.27/release_notes/v1.27/ — نسخه 1.27.4 و وضعیت پشتیبانی.
- https://github.com/kubernetes/minikube/blob/master/CHANGELOG.md — اضافه شدن پشتیبانی Kubernetes 1.33.1 در Minikube 1.36.0.

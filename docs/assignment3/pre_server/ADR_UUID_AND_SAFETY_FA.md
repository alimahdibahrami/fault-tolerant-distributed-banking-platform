# ‏تصمیم‌ها و ممیزی مالی PRE-SERVER

| تصمیم | دلیل و شواهد | محدودیت |
|---|---|---|
| ADR-P01: حفظ موتور 2PC و Schema | آزمایش‌های واقعی Crash/Prepared/Sync؛ تصمیم پیش از Ack پایدار است | اثبات Failover اپراتور و VM loss نداریم |
| ADR-P02: رد پاسخ مالی بدون binding | W2 می‌توانست COMMITTED با UUID دیگر، تصمیم ناسازگار یا Ack ناقص را موفق بشمارد؛ Regression این پاسخ‌ها را رد می‌کند | اعتماد مالی از پاسخ نامعتبر ساخته نمی‌شود؛ نتیجه UNKNOWN_OUTCOME می‌ماند |
| ADR-P03: قرارداد UUID حفظ شد | PDF عدم اثر تکراری Retry می‌خواهد؛ همان Payload همیشه به همان شارد مالک ثابت می‌رود. Retry همان دامنه با Receipt/Journal اثبات شده است | UUID تازه برای هر عملیات منطقی؛ برخورد بین Local-A/Local-B/Coordinator سراسری رد نمی‌شود |
| ADR-P04: عدم افزودن Registry مرکزی | نیازمند مهاجرت شناسه‌های قبلی، دوام و Recovery مستقل، رفتار هنگام قطع Registry و آزمون Crash/Failover است | این محدودیت حذف نشده؛ در دامنه Core فعلی به عنوان محدودیت قرارداد نگه داشته شد، نه ادعای پذیرش مالک |
| ADR-P05: strict Sync بدون تغییر | availability قربانی correctness می‌شود؛ نبود Standby نوشتن را متوقف می‌کند | مسیر چندماشینی و از دست رفتن دیسک تضمین نشده |
| ADR-P06: Guard چندلایه | نام context کافی نبود؛ Profile/Node/Namespace قبل از mutation/collection بررسی می‌شوند | Adapter پروفایل/CRI روی اولین سرور باید با شواهد کنترل شود |
| ADR-P07: Tag یکتا و Image/Source proof | Tag ثابت و صرف Image ID میزبان، نسخه در حال اجرا را اثبات نمی‌کرد | اگر runtime digest نوع دیگری نشان دهد، ابزار متوقف می‌شود؛ رفع با شاهد لازم است |
| ADR-P08: حفظ Pinهای زیرساخت | CNPG 1.27.4 و K8s 1.33.1 قدیمی‌اند؛ تغییر بدون Live می‌تواند Recovery/CRD را بشکند | UPGRADE_CANDIDATE_NEEDS_LIVE؛ برای Production توصیه نسخه جاری محسوب نمی‌شوند |

## ‏دامنه enforce‌شده UUID

‏Gateway استقرار A3، transaction_id را برای mutation لازم می‌داند. UUIDv4 و Payload معتبر بررسی می‌شوند. همان شناسه و Payload در همان Local domain از Receipt خوانده و در 2PC از Journal بازیابی می‌شود؛ Payload متعارض همان دامنه رد می‌شود. API داخلی و Compose قدیمی برای سازگاری می‌توانند مسیرهای بدون UUID داشته باشند؛ آن حالت تضمین Retry ندارد و نباید مبنای کلاینت A3 باشد.

‏یک UUID برای سه درخواست منطقی متفاوت در سه دامنه می‌تواند سه اثر مستقل بسازد. این نقض قرارداد Client است، نه Retry همان درخواست. شواهد characterization این حالت را پنهان نمی‌کنند. تغییر owner/shard map آنلاین یا همگام‌کردن Registry بین دامنه‌ها از Core این مأموریت خارج است و نیاز به طرح جدا دارد. هیچ عبارت «global uniqueness fixed» یا «exactly once across arbitrary domains» مجاز نیست.

## ‏یافته‌های اصلاح‌شده و Regression

- پاسخ Commit/Abort/Status با شناسه دیگر و Commit با تصمیم/ack نامعتبر → نتیجه نامعلوم؛ tests/pre_server/test_finance.py.
- Namespace موجود بدون برچسب حتی در bootstrap، context شبیه‌سازی‌شده تولیدی → Guard رد می‌کند؛ test_scope_privacy.py.
- شکست build/deploy/experiment، KeyboardInterrupt و شکست Collector → cleanup فرایند تحت مالکیت و تلاش stop پروفایل احرازشده؛ test_runner_lifecycle.py.
- دو اجرای هم‌زمان زمانی → دو پوشه مستقل؛ log قدیمی بازنویسی نمی‌شود.
- JSON حاوی رمز در متن دارای prefix، کلید خصوصی و symlink/فایل credential → export رد/حذف می‌کند؛ test_scope_privacy.py.
- Summary سبز بدون E record کامل یا Image ID/Reference/Ready ناقص → proof رد می‌شود؛ test_release_manifest.py.

‏در بازاجرای اولیه پس از سخت‌گیری Gateway، دو fixture تاریخی آزمون مهاجرت که Ack و UUID پاسخ واقعی Coordinator را نداشتند رد شدند. fixtureها با قرارداد واقعی public_state منطبق شدند؛ کد بونوس تغییر نکرد و شرط ایمنی Gateway ضعیف نشد. لاگ شکست و بازآزمون محفوظ است.

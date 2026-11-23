# ‏تصمیم‌های معماری W1

‏مرجع: PDF رسمی چهارصفحه‌ای بسته ورودی؛ تاریخ کار: ۲۴ نوامبر ۲۰۲۶، تهران. بونوس‌ها اجرا نشده‌اند.

| شناسه | تصمیم و دلیل | هزینه / محدودیت |
|---|---|---|
| ADR-01 | ادامه مستقیم A2؛ حفظ API، مرزبندی A/B و موتور 2PC | کد تاریخی مهاجرت و بونوس‌ها حفظ شده اما در استقرار A3 فعال نیست |
| ADR-02 | یک Service DNS برای هر شارد، با `BANK_SERVICE_DISCOVERY=1` | Gateway دیگر هویت یک Pod خاص را از Service انتظار ندارد؛ مالکیت حساب و شناسه شارد همچنان کنترل می‌شود |
| ADR-03 | دو instance واقعی PostgreSQL با CloudNativePG 1.27.4 در هر شارد | خود اپراتور StatefulSet نمی‌سازد؛ Pod/PVC را از CR نوع Cluster مدیریت می‌کند. سازگاری اجرایی Minikube هنوز آزموده نشده |
| ADR-04 | `remote_apply`، یک Standby همگام و `dataDurability: required` | قطع Standby می‌تواند نوشتن را متوقف کند. این هزینه آگاهانه دوام است؛ مقدار preferred مجاز نیست |
| ADR-05 | quorum failover آزمایشی اپراتور فعال؛ عدم promotion دستی در Runner | ایمنی Kubernetes و Single Writer باید با E02 تأیید شود؛ تست محلی جایگزین آن نیست |
| ADR-06 | SQLite Journal روی PVC، Deployment تک‌نمونه با Recreate، بدون HPA و با flock | HA برای Coordinator ارائه نشده؛ جایگزینی آن موقتاً سرویس 2PC را متوقف می‌کند. force-delete روی Node جداشده مجاز نیست |
| ADR-07 | Receipt اتمیک برای عملیات محلی با UUID، Payload و نتیجه/خطای قطعی | شناسه‌ها در محدوده شارد و مسیر عملیات محلی یا Coordinator هستند؛ Client باید برای هر عملیات منطقی UUID تازه بسازد و فقط همان درخواست را Retry کند |
| ADR-08 | الزام UUID روی Gateway استقرار A3؛ Compose قدیمی همچنان حالت سازگاری دارد | Clientهای قدیمی برای mutation در Kubernetes باید transaction_id بفرستند. Retry بدون شناسه در Compose ایمن فرض نمی‌شود |
| ADR-09 | HPA فقط Gateway و دو Shard App؛ DB و Coordinator scale نمی‌شوند | بار CPU باید در محیط واقعی ایجاد و افزایش خودکار مشاهده شود؛ YAML به تنهایی شاهد نیست |
| ADR-10 | NetworkPolicy ورودی شارد فقط از Gateway/Coordinator؛ Calico در Minikube | آزمایش مثبت/منفی جدا دارد؛ RBAC یا احراز هویت کاربردی کامل خارج از این محدودسازی نمونه است |
| ADR-11 | Probe سلامت پردازش مستقل از آمادگی بانکداری؛ خاتمه ۵۰ ثانیه‌ای | درخواست قطع‌شده نتیجه نامعلوم دارد؛ UUID و Receipt/Journal بازیابی آن را ممکن می‌کنند |
| ADR-12 | اعتبارسنجی آفلاین CRD و آزمایش محلی PostgreSQL در نبود Docker/K8s | هیچ‌یک E01–E07 را PASS نمی‌کند؛ وضعیت کل CORE_IMPLEMENTED_VERIFICATION_BLOCKED است |

## ‏یافته‌های ممیزی

‏دو Replica اپلیکیشن در Compose به یک DB هر شارد وصل می‌شدند؛ این Replication دیتابیس نبود. Seed قبلی idempotent بود و حفظ شد. Journal تصمیم پیش از تحویل COMMIT پایدار می‌شود؛ NEW پس از Crash به ABORT می‌رود. Receipt کامیت مشارکت‌کننده در همان Prepared Transaction نوشته می‌شود و Abort Tombstone از Prepare دیررس جلوگیری می‌کند. این سازوکارها بازنویسی نشدند.

‏در Router قبلی هویت A1/A2 با آدرس ثابت سنجیده می‌شد. حالت Service این شرط را فقط برای شناسه Replica منعطف می‌کند، نه شارد، حساب یا نوع مقدار موجودی. در حالت Compose قواعد قبلی برقرارند. Poll ابتدایی تکراری پس از refresh زمان startup حذف شد؛ Probe دوره‌ای از فاصله بعدی آغاز می‌شود.

‏فراخوانی‌های مالی مسدودکننده در endpointهای async به Thread Pool منتقل شدند. اتصال DB دارای timeout برای Statement و Lock است؛ قطع انتظار به معنی ABORT قطعی نیست. پاسخ موفق فقط پس از بازگشت Commit است؛ برای ابهام باید با همان UUID Retry یا Status بررسی شود.

‏تست جمع‌آوری سراسری اولیه به علت نام‌های تکراری ماژول در آزمایشگاه قدیمی بونوس با خطا روبه‌رو شد. محدوده معتبر Regression برابر `python -m pytest tests -q` است و ۲۶۳ تست ورودی در آن موفق شدند؛ پوشه labs الزام A3 نیست.

## ‏مرز ایمنی

‏این طراحی برای پروفایل تک‌نود Minikube است؛ تحمل نابودی دیسک، Node Partition و بونوس Multi-VM ادعا نمی‌شود. تست محلی Primary را واقعاً متوقف می‌کند، سپس Standby را ارتقا می‌دهد و پیش از پذیرش نوشتن، Standby همگام تازه می‌سازد. این آزمایش الگوریتم failover اپراتور را اجرا نمی‌کند.

‏پس از تکمیل محیط، ۳۸ تست A1 نیز در کپی مستقل موفق شد. وابستگی‌های API و pytest همان محیط A2 بود؛ این نتیجه بازتولید دقیق قفل نسخه A1 نیست.
‏Readiness شارد در A3 به وجود Standby همگام نیز وابسته است؛ نقش bank با عضویت pg_read_all_stats اجازه مشاهده آمار Replication دارد.

# ‏آمادگی آینده B1/B2 — صرفاً طراحی

‏هیچ VM یا Bonus در PRE-SERVER ساخته/آزمایش نشده است؛ هیچ Bonus PASS وجود ندارد. ابتدا Core باید با E01–E07 و SEC روی Minikube واقعی و مدارک DB پذیرفته شود.

| موضوع | Core فعلی | نیاز اضافی B1 / B2 |
|---|---|---|
| توپولوژی | یک Node Minikube، دو شارد | B1: سه VM، کنترل‌پلین مستقل و دو Worker؛ پخش برنامه بین Workerها |
| Replication | Primary + یک Standby هر شارد | B1: standby محلی و standby Worker دیگر با storage مستقل و backup مستقل |
| Storage | PVC محلی همان Minikube | نابودی Node نباید همه نسخه‌های داده را ببرد؛ failure domain واقعی و recovery volume لازم است |
| Coordinator | SQLite تک‌نویسنده روی PVC | از دست رفتن دائم محل Journal ممکن است تصمیم‌های مالی را از بین ببرد؛ طراحی durability/backup/leader fencing مستقل لازم است |
| Fencing | Failover اپراتور هنوز Live تأیید نشده | شبکه partition، Node برگشته و Writer قدیم باید بدون split brain مهار شوند |
| Backup | مسیر disaster restore اثبات نشده | backup فیزیکی/WAL و Journal با طرح سازگاری، retention، integrity، رمزنگاری و آزمون restore لازم است |
| Worker loss | در دامنه Core نیست | نابودی VM و دیسک حین تراکنش، حفظ Ackها، تکمیل 2PC و بازسازی redundancy بدون repair دستی |
| Control-plane loss | در دامنه Core نیست | backup/restore etcd یا مسیر معتبر بازسازی management، certificate/secret recovery امن و scheduling مجدد |
| ارزیابی | فقط داده مصنوعی | RPO/RTO، رخدادهای غیرقابل پیش‌بینی، trace UUID و proof بقای Commit، نه فقط Pod Ready |

‏pg_dump تنها، backup کامل 2PC/Journaling چندشاردی نیست. فایل restore شخصی یا Secret نباید در Evidence اشتراکی قرار گیرد. قبل از هر آزمایش نابودی، محیط تازه و داده غیرتولیدی، مجوز روشن، و طرح restore آزموده‌شده لازم است. این سند وابستگی‌های آینده را مشخص می‌کند؛ هیچ قابلیت اجرای این سناریوها به بسته Core نسبت داده نمی‌شود.

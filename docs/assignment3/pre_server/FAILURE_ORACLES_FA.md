# ‏خرابی، تصمیم و Oracle

‏منبع الزام PDF رسمی است: صحت از DB/Transaction State باید ثابت شود. هیچ E در PRE-SERVER اجراشده روی Kubernetes معرفی نشده است.

| E | پیش‌شرط و تزریق | مشاهده/شاهد لازم | Oracle و دلیل رد |
|---|---|---|---|
| E01 | چند Replica سالم؛ حذف Pod شارد زیر بار | EndpointSlice، درخواست سالم، Pod تازه و زمان‌های پاسخ | همه حساب‌ها و Receiptها؛ پاسخ صرف HTTP کافی نیست |
| E02 | یک Node سالم؛ هر شارد در نوبت خودش؛ دو Prepared و COMMIT پایدار؛ خرابی Primary | Role/LSN نمونه‌برداری‌شده، UID قدیم، Primary تازه، Sync Standby | Receiptهای قبلی با Payload/Result، دو leg، نبود Prepared؛ sample نقش اثبات همه لحظه‌ها یا Partition نیست |
| E03 | بار هم‌زمان واریز/برداشت/انتقال با UUIDهای مستقل | دستورها، outcome هر UUID و Snapshot | هر حساب مطابق اثر Commit؛ واریز خالص منهای برداشت در حفاظت پول لحاظ شود |
| E04 | Crash بعد Prepare اول، بعد تصمیم، بعد Ack اول؛ بازایجاد Pod | Journal روی PVC، Logs Crash و وضعیت UUID بعد Recovery | NEW→ABORTED؛ COMMIT پایدار→COMMITTED؛ هیچ انتقال نهایی جزئی و Prepared رهاشده |
| E05 | CPU load واقعی و بار مالی پیوسته | HPA desired/current و metrics/زمان‌بندی Scale-Up/Down | همان Oracle مالی طی تغییر Replica؛ تغییر دستی مجاز نیست |
| E06 | revision یکتا، سپس Readiness خراب، rollback در finally | Event 404، نسل Deployment، Undo و زمان‌های بار | Receiptها و تمام موجودی‌ها؛ رد در rollback ناقص یا نتیجه نامعلوم |
| E07 | مهلت Caller منقضی حین درخواست؛ تکرار همان UUID و Payload | هر UUID، رسید یکتا و تعارض Payload همان دامنه | اثر دقیقاً یک‌بار؛ ABORT معتبر اثر صفر؛ ID بین دامنه‌ها Registry سراسری ندارد |

## ‏Fault Timeline موتور

| نقطه وقفه | تصمیم پایدار | حالت مجاز پس از Restart | اقدام موتور |
|---|---|---|---|
| پیش از NEW | هیچ | UNKNOWN | موفق اعلام نشود؛ Client همان UUID را نگه دارد |
| پس از Prepare اول، پیش از تصمیم | NEW | PENDING سپس ABORTED | ثبت ABORT و تحویل با Tombstone؛ Late Prepare احیا نشود |
| پس از تصمیم COMMIT، پیش از تحویل | COMMIT | PENDING سپس COMMITTED | فقط تکرار COMMIT؛ برگشت به ABORT ممنوع |
| پس از Ack اول | COMMIT + یک Ack | PENDING سپس COMMITTED | همان تصمیم برای مشارکت‌کننده دیگر؛ Debit قبلی تکرار نشود |
| هنگام Sync Replication Wait | تصمیم/Receipt ممکن است در مسیر Commit باشد | Timeout/نامعلوم تا Ack معتبر | Primary/Prepared locks و WAL؛ هیچ موفقیت زودهنگام فرض نشود |

‏در تست واقعی تازه، Standby replay موقتاً متوقف شد؛ Commit اصلی منتظر ماند و Duplicate پاسخ موفق زودهنگام نداد. پس از Resume، Retry به COMMITTED رسید. این بررسی یک نگرانی را رد کرد؛ الگوریتم 2PC برای آن تغییر داده نشد. جزئیات در evidence/pre_server/postgres-final/results.json است. مدیریت اتصال از ASGI/MockTransport است؛ PostgreSQL، WAL، Crash و SIGSTOP واقعی‌اند، Service DNS/Operator/PVC نیستند.

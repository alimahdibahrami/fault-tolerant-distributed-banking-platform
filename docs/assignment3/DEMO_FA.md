# ‏دموی W2 — سقف ۲۰ دقیقه، ترتیب PDF رسمی

‏ویدیویی در Work ضبط نشده است. این متن سناریوی ضبط است و نتیجه Live ادعا نمی‌کند. ابتدا `bash scripts/assignment3/run_w2.sh --keep-running` را روی محیط آزمایشی اجرا کنید. پس از موفقیت واقعی گیت‌ها، ضبط را شروع و انتظارهای طولانی را با برش صریح کوتاه کنید؛ نتیجه اجرای قبلی را به اجرای تازه نسبت ندهید.

| بازه | نمایش | شاهد / فرمان |
|---|---|---|
| ۰۰ تا ۰۲ | Minikube، Pods، Services، Cluster، PVC و StatefulSet | `cluster.sh status` و `kubectl --context banking-a3 -n banking-a3 get statefulsets`؛ CNPG StatefulSet ندارد، Cluster+Pod+PVC واقعی را نشان دهید |
| ۰۲ تا ۰۴ | Balance، Deposit، Withdraw، انتقال داخل و بین شارد | فرمان‌های CLI در Runbook؛ UUID چاپ‌شده، مالک حساب، Status و Receipt واقعی |
| ۰۴ تا ۰۶ | Replication Standby | pg_stat_replication، sync_state، Role و LSN؛ دو PVC مستقل هر شارد؛ هزینه توقف نوشتن بدون Standby |
| ۰۶ تا ۱۰ | خرابی اپلیکیشن، Primary و Coordinator | E01، E02 و E04 به صورت تکی با خروجی تازه؛ قبل/بعد DB و UUID؛ دو Prepared و COMMIT پایدار در E02؛ Recovery خود موتور |
| ۱۰ تا ۱۴ | HPA زیر بار واقعی | E05، `get hpa -w` و top pods، desired/current، زمان‌های درخواست مالی طی Scale-Up/Down؛ بدون تغییر دستی replicas |
| ۱۴ تا ۱۷ | Rolling Update و Rollback | E06، revision یکتا، Event Readiness 404، undo در finally و Oracle حساب‌ها |
| ۱۷ تا ۱۹ | Retry و امنیت | E07 با Client timeout و UUID ثابت، یک Receipt؛ Probe مثبت از Gateway و Timeout ممنوعه در security.py |
| ۱۹ تا ۲۰ | نتیجه و محدودیت‌ها | Summary واقعی E01–E07 و SEC؛ وضعیت نشر/ویدیو مستقل؛ محدودیت دامنه UUID؛ بونوس‌ها نمایش داده نشوند |

‏برای ضبط تکی یک سناریو، Port Forward مرحله‌ای Runbook را در ترمینال دوم باز کنید و مثلاً `python scripts/assignment3/experiments.py --only E02` را اجرا کنید. خروجی به مسیر تازه می‌رود. اجرای همان E02 ممکن است چند دقیقه زمان ببرد؛ زمان انتظار واقعی را حفظ یا آشکارا برش دهید.

‏هیچ Secret، kubeconfig، فایل env، Token یا Docker auth ضبط نشود. اگر Live test شکست خورد، شکست و علت را نشان دهید و نتیجه را PASS معرفی نکنید. Preparedها، Journal یا موجودی‌ها برای زیباترشدن دمو دست‌کاری نشوند.

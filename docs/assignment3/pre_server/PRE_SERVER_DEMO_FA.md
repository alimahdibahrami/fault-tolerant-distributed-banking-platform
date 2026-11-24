# ‏طرح ضبط پس از رسیدن سرور — حداکثر ۲۰ دقیقه

‏این فایل سناریو است؛ ویدیویی ساخته یا ضبط نشده است. بعد از اجرای موفق Live و نگه‌داشتن کلاستر، به ترتیب صفحه چهار PDF رسمی ضبط کنید. انتظارهای طولانی را با برش صریح کوتاه کنید و شواهد اجرای قبلی را نتیجه اجرای تازه معرفی نکنید.

| دقیقه | فرمان/نمایش | تصویر و شاهد DB لازم |
|---|---|---|
| ۰–۲ | cluster.sh status؛ get statefulsets,clusters,pods,pvc | Node/Profile، ورودی و PVCها؛ CNPG StatefulSet ندارد و همان واقعیت توضیح داده شود |
| ۲–۴ | CLI balance/deposit/withdraw/دو انتقال طبق OPERATIONS | UUID چاپ‌شده، مالک A/B و Receipt/Status؛ مبلغ قبل/بعد |
| ۴–۶ | pg_stat_replication و Role/LSN روی دو عضو | Sync واقعی، دو storage و هزینه نبود Standby؛ فقط YAML کافی نیست |
| ۶–۱۰ | E01، E02، E04 تکی با مسیر تازه | حذف App، دو Prepared/COMMIT قبل DB failure، Role نمونه‌ها، Journal/PVC و Recovery بعد Crash |
| ۱۰–۱۴ | E05 و get hpa -w / top pods | Scale-Up/Down خودکار، بار مالی در تمام بازه، حساب‌ها و Receiptها |
| ۱۴–۱۷ | E06، Events، history و rollback | revision یکتا، Readiness 404 و Undo، Oracle بدون تغییر دستی داده |
| ۱۷–۱۹ | E07 و Security/Metrics | اثر یکتا همان UUID، conflict همان دامنه، allowed succeeds و denied Timeout واقعی؛ scrape چهار سرویس |
| ۱۹–۲۰ | Summary و محدودیت‌ها | خروجی واقعی ماتریس، مقصد نشر/Digest در صورت انجام؛ UUID سراسری و Bonusها ادعا نشوند |

‏پیش‌نیاز فرمان‌های تکی: `cluster.sh access` در ترمینال دوم و Python محیط آماده باشد. تصاویر Secret، kubeconfig، Token، env واقعی و Docker auth ضبط نشوند. متن کامل فرمان‌های بانکی/SQL در OPERATIONS_FA.md است. اگر تست FAIL شد، همان شکست را گزارش و علت/بازآزمون را ثبت کنید؛ برای ویدیو داده یا تصمیم ترمیم نشود.

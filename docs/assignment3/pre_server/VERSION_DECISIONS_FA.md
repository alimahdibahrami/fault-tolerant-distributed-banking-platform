# ‏نسخه‌ها و وابستگی‌ها

| جزء | تصمیم PRE-SERVER | شاهد / مرز |
|---|---|---|
| Python برنامه | 3.12؛ Base tag همان 3.12-slim-bookworm | Registry index موجود؛ Build/Run pending |
| Runtime Python | ۱۸ بسته مستقیم/گذرا در constraints-runtime.txt | از محیط تست موجود، بدون upgrade؛ pip dry-run و Regression موفق |
| PostgreSQL Image | 17.6 CNPG و 17.6-bookworm Migration حفظ شد | Manifest عمومی/Platformها و digest بررسی شدند؛ Image اجرا نشده |
| PostgreSQL آزمایش محلی | 17.12 | نه گروه تازه؛ معادل اجرای Image 17.6 نیست |
| CloudNativePG | 1.27.4 vendored حفظ شد | Hash محلی و فایل رسمی دقیقاً برابر؛ CRD آفلاین معتبر؛ خارج از پشتیبانی |
| Kubernetes | 1.33.1 حفظ شد | از مجموعه پشتیبانی تاریخی CNPG 1.27؛ اکنون قدیمی و نیازمند ارتقای برنامه‌ریزی‌شده |
| Minikube | client 1.36.0 | checksum در installer؛ پشتیبانی تاریخی K8s 1.33.1؛ اجرای تازه تکرار نشد |
| Calico / Metrics Server | مسیر نصب قبلی Minikube حفظ شد | نسخه resolved در Live از image references و addon ثبت شود؛ Pin قطعی جدید ادعا نمی‌شود |
| Docker Host | Server سالم با نسخه ثبت‌شده لازم است | انتخاب و نصب روی سرور واقعی؛ هیچ Daemon اینجا دوباره نصب نشد |

‏نتیجه Registry، `PASS_STATIC` دسترس‌پذیری است؛ Pull/Start یا سازگاری CRD/Kernel/CNI را ثابت نمی‌کند. توکن anonymous registry فقط در حافظه استفاده و ذخیره/لاگ نشد. فایل JSON شاهد فقط آدرس عمومی، tag، digest و platform دارد.

## ‏UPGRADE_CANDIDATE_NEEDS_LIVE

‏برای استفاده فراتر از آزمایش آموزشی، یک مجموعه پشتیبانی‌شده Kubernetes/CNPG/PostgreSQL باید به عنوان آزمایش جدا انتخاب شود. ترتیب: بررسی release notes و سازگاری CRD، backup/restore معتبر، staging تازه، بررسی Prepared/Journal/Sync و E01–E07/SEC، سپس برنامه مهاجرت. بالا بردن فقط یک نسخه یا کاهش dataDurability برای Deploy سریع پذیرفته نیست. در PRE-SERVER نسخه‌های stateful کورکورانه عوض نشدند.

‏منابع رسمی بررسی‌شده: docs.docker.com/engine/install/ubuntu/، cloudnative-pg.io/docs/1.27/supported_releases/، cloudnative-pg.io/docs/1.27/release_notes/v1.27/ و Registry HTTP API عمومی ghcr.io و registry-1.docker.io. تاریخ بررسی ۲۴ نوامبر ۲۰۲۶ است؛ پاسخ‌های واقعی در Evidence هستند.

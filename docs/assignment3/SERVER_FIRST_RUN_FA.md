# ‏اولین اجرای سرور Ubuntu — راهنمای عملیاتی PRE-SERVER

‏این سند مسیر اجرای **آزموده‌نشده روی Kubernetes** را برای W2-LIVE آماده می‌کند. کد و آزمون‌های آفلاین بررسی شده‌اند؛ Docker/Minikube محدودشده Work دوباره نصب یا اجرا نشده‌اند. تمام فرمان‌ها از ریشه `source/` همین بسته و با Bash اجرا می‌شوند، مگر مسیر دیگری صریح آمده باشد.

## ‏۰. اولین فرمان؛ بدون نصب یا تغییر Host

```bash
bash scripts/assignment3/host_preflight.sh
```

‏خروجی `READY / ACTION_REQUIRED / UNSUPPORTED` است. READY فقط آمادگی میزبان است. برنامه CPU، RAM آزاد، دیسک، inode، cgroup، systemd، iptables، Python، Docker Server واقعی و نوع endpoint را می‌خواند؛ نصب، sudo، تغییر سرویس یا حذف داده ندارد. برای بررسی DNS اختیاری `--network` بدهید. در UNSUPPORTED، به‌خصوص cgroup مخفی یا VPS محدود به کانتینر، ادامه ندهید؛ از ارائه‌دهنده VM دارای Docker nesting مجاز بگیرید. k3s یا حالت force جایگزین خودکار نیست.

‏مقصد پیشنهادی بازتولید: Ubuntu 24.04 با Python 3.12، کاربر عادی اختصاصی، حداقل ۴ vCPU، ۸ GiB برای Minikube و حافظه اضافه Host؛ معمولاً ۱۲ GiB RAM و حداقل ۴۰ GiB فضای آزاد راحت‌تر است. این ظرفیت توصیه برنامه‌ریزی است، نه نتیجه بنچمارک. Host Preflight حداقل ۹ GiB حافظه در دسترس و ۳۵ GiB دیسک آزاد را می‌سنجد. دیسک/Volume موجود باید شناخته‌شده و دارای سیاست پشتیبان باشد.

## ‏۱. کاربر، Docker و شبکه؛ فقط اگر پیش‌نیاز ناقص است

‏اگر SSH با root است، ابتدا یک کاربر آزمایشگاهی عادی بسازید. نمونه زیر تغییر Host است و فقط روی سرور آزمایشی تازه‌ای که اختیار مدیریت آن را دارید اجرا شود. حساب موجود را حذف/بازسازی نکنید:

```bash
sudo adduser banklab
sudo usermod -aG sudo banklab
# ورود مجدد از نشست banklab؛ انتقال کلید SSH با روش امن معمول خودتان.
```

‏اگر Docker سالم از قبل نصب است، نصب مجدد لازم نیست. پیش از نصب، `docker version`، `systemctl status docker --no-pager` و `dpkg -l '*docker*' '*containerd*'` را ببینید. روی میزبان دارای سرویس یا دیتای مهم، بسته‌های موجود را با دستورهای purge/remove حذف نکنید. نصب نمونه زیر فقط برای Ubuntu آزمایشی تمیز است؛ مبنا راهنمای رسمی https://docs.docker.com/engine/install/ubuntu/ است:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl python3 python3-venv git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
```

‏سپس repository رسمی را مطابق نسخه واقعی Ubuntu تعریف کنید؛ این فرمان فایل repository Docker را ایجاد می‌کند:

```bash
. /etc/os-release
printf 'Types: deb\nURIs: https://download.docker.com/linux/ubuntu\nSuites: %s\nComponents: stable\nArchitectures: %s\nSigned-By: /etc/apt/keyrings/docker.asc\n' \
  "${UBUNTU_CODENAME:-$VERSION_CODENAME}" "$(dpkg --print-architecture)" \
  | sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null
sudo apt-get update
apt-cache madison docker-ce
```

‏نسخه موجود و مجاز Docker را از فهرست انتخاب و ثبت کنید؛ نصب خودکار latest در این بسته وجود ندارد. سازگاری نهایی نسخه Host با Minikube نیازمند همین اجرای Live است. متغیر زیر جای‌خالی است، نه نسخه تأییدشده:

```bash
export DOCKER_APT_VERSION='REPLACE_WITH_REVIEWED_APT_VERSION'
sudo apt-get install -y docker-ce="$DOCKER_APT_VERSION" docker-ce-cli="$DOCKER_APT_VERSION" \
  containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker banklab
# از SSH خارج و با banklab دوباره وارد شوید؛ socket را chmod 666 نکنید.
docker version --format '{{json .Server}}'
```

‏عضویت docker اختیار مدیریتی بالایی دارد؛ فقط به کاربر مجاز آزمایش بدهید. Minikube را با sudo/force شروع نکنید. روی WSL2، Docker Desktop integration یا Docker Engine مجاز باید فعال باشد؛ تفاوت VM/Host را از خروجی preflight تشخیص دهید. iptables را flush و firewall سرور را برای «حل سریع» خاموش نکنید. قبل از ادامه، DNS، HTTPS و proxy برای ghcr.io، registry-1.docker.io، dl.k8s.io و github.com لازم‌اند. رمز یا Token را در خط فرمان، فایل env ارسالی یا لاگ نگذارید.

## ‏۲. صحت بسته، ابزار و بررسی نسخه

‏در ریشه بسته، `python3 VERIFY_PACKAGE.py`؛ سپس وارد source شوید. Git Bundle و Patch در `../git/` هستند. Patch روی سورس نهایی اعمال نشود. ابزارهای kubectl 1.33.1 و Minikube 1.36.0 در صورت نبود، با checksum از منابع رسمی توسط run_w2.sh نصب می‌شوند. نصب صریح مستقل:

```bash
bash scripts/assignment3/install_client_tools.sh
export PATH="$PWD/.tools/bin:$PATH"
bash scripts/assignment3/host_preflight.sh --network
```

‏CNPG 1.27.4، Kubernetes 1.33.1 و PostgreSQL 17.6 برای حفظ مبنای W2 تغییر نسخه ندادند. این مجموعه قدیمی است و CNPG/Kubernetes آن خارج از چرخه جاری پشتیبانی‌اند؛ برنامه ارتقا در VERSION_DECISIONS_FA.md با برچسب UPGRADE_CANDIDATE_NEEDS_LIVE ثبت شده است. ترکیب نسخه را وسط آزمون عوض نکنید.

## ‏۳. اجرای کامل؛ اثرات جانبی روشن

```bash
bash scripts/assignment3/run_w2.sh --keep-running
```

‏این فرمان محیط Python مجزا ایجاد می‌کند، پیش‌نیازها و تست‌ها را می‌سنجد، **فقط** پروفایل `banking-a3` را شروع و اپراتور/منابع را داخل همان کلاستر نصب می‌کند. Secretها فقط زمان bootstrap در API ساخته می‌شوند. Image با Tag یکتای همان اجرا ساخته و بارگذاری می‌شود. تطبیق Image ID واقعی Podها و Source Fingerprint شرط ادامه است. هیچ Login، Push، حذف PVC یا اصلاح موجودی انجام نمی‌شود.

‏Guard قبل از تغییرات، Minikube Running/Configured، یک Node با برچسب مخصوص همین پروفایل و Namespace دارای isolated-lab=true را کنترل می‌کند؛ نام context به‌تنهایی کافی نیست. Namespace غایب فقط در bootstrap مجاز است؛ Namespace موجودِ بدون برچسب پذیرفته نمی‌شود. وجود فقط یکی از Secretها توقف ایمن است، نه مجوز ساخت رمز تازه برای دیتابیس دارای داده.

‏در نبود `--keep-running`، پس از جمع‌آوری شواهد پروفایل تحت مالکیت اجرا متوقف می‌شود؛ داده‌ها باقی می‌مانند. اگر وضعیت پروفایل قابل احراز نباشد، ابزار برای پاکسازی نامطمئن اقدام نمی‌کند و خطای cleanup را ثبت می‌کند. در حالت `--existing` کلاستر ساخته/متوقف نمی‌شود؛ این حالت برای تشخیص/بازاجرای آزمون است و بدون binding Image، انتشار یا تأیید همین Source مجاز نیست.

## ‏۴. شروط توقف و شواهد هر مرحله

| مرحله | انتظار | توقف در صورت | شاهد / ادامه امن |
|---|---|---|---|
| preflight | Docker Server Version واقعی و منابع کافی | null/خالی، permission، Host نامناسب | preflight و رفع همان پیش‌نیاز؛ نصب مکرر Daemon نکنید |
| bootstrap | Cluster Ready، Job complete، PVC Bound | Secret ناقص، PVC/CRD/Permission failure | جدول Troubleshooting؛ داده‌ها پاک نشوند |
| image | Tag یکتا و Image ID همسان روی چهار workload | ID متفاوت یا format نامشخص CRI | image-verification.json؛ inspect config digest؛ Guard را دور نزنید |
| E01–E07 | هر آزمون، فرمان خرابی و DB Oracle | اختلاف حساب/Receipt/Prepared یا نتیجه نامعلوم | FAIL محفوظ؛ وابسته‌ها NOT_RUN؛ علت را رفع و آزمون مربوط را با خروجی تازه تکرار کنید |
| SEC و Metrics | دسترسی مجاز، Timeout ممنوعه، scrape چهار سرویس | DNS failure، Pod crash یا metric ناقص | خطا موفقیت امنیتی نیست |
| release | E01–E07/SEC/Metrics و Image/Source binding | شواهد ناقص، Source تغییرکرده، مقصد نامعلوم | هیچ Push انجام نشود |

‏ماتریس و گزارش را با مسیر واقعی Run به‌روز کنید:

```bash
.w2-venv/bin/python scripts/assignment3/matrix_from_evidence.py \
  --live-run evidence/live/runs/ACTUAL_RUN_DIRECTORY \
  --output docs/assignment3/pre_server/LIVE_ACCEPTANCE_MATRIX
```

‏ابزار هیچ گزینه‌ای برای Override دستی PASS ندارد. در فقدان پرونده کامل هر آزمایش، Security، Metrics یا binding معتبر رد می‌شود. نمونه‌های placeholder نباید عیناً اجرا شوند. برای جزئیات شواهد DB و توقف/بازیابی به OPERATIONS_FA.md، TROUBLESHOOTING_FA.md و FAILURE_ORACLES_FA.md مراجعه کنید.

## ‏۵. توقف و ادامه

```bash
bash scripts/assignment3/cluster.sh status
bash scripts/assignment3/cluster.sh down
minikube start -p banking-a3
bash scripts/assignment3/cluster.sh status
```

‏down همان stop پروفایل است؛ نه delete. آماده‌شدن مجدد Readiness و Sync را پیش از درخواست مالی بررسی کنید. Seed مجدد موجودی را Reset نمی‌کند. ترمیم دستی Prepared، Journal یا حساب ممنوع است. تغییر دیتابیس، نسخه اپراتور، Storage یا Backup بدون طرح و آزمون مستقل انجام نشود. انتشار و ضبط ویدیو دو مرحله جدا در RELEASE_GUIDE_FA.md و PRE_SERVER_DEMO_FA.md هستند.

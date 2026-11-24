#!/usr/bin/env python3
"""Render editable PRE-SERVER report. Optional complete live proof adds an evidence appendix."""
import argparse,json,subprocess,sys
from pathlib import Path
from matrix_from_evidence import build
ROOT=Path(__file__).resolve().parents[2];E=ROOT/'evidence/pre_server';D=ROOT/'docs/assignment3/pre_server'
p=argparse.ArgumentParser();p.add_argument('--live-run');a=p.parse_args()
meta=json.loads((E/'summary.json').read_text());pg=json.loads((E/'postgres-final/results.json').read_text())['results']
rows=build(a.live_run);state='CORE_VERIFIED (IMPORTED LIVE EVIDENCE)' if a.live_run else 'PRE_SERVER_READY / LIVE_VERIFICATION_PENDING'
gate_table='| گیت | وضعیت |\n|---|---|\n'+'\n'.join(f"| {r['id']} · {r['requirement']} | {r['status']} |" for r in rows if r['id'].startswith(('C','E')))
pages=[('۱. نتیجه و محدوده مأموریت',f'''این مرحله از نسخه نهایی W2 ادامه یافته است. Snapshot با تاریخچه کامل موجود تطبیق داشت؛ HEAD واقعی W2 برابر 0238aca و Commit اصلی کد آن d441af6 بود. هیچ پروژه‌ای بازنویسی و هیچ Patch قبلی دوباره Apply نشد. شواهد W1/W2 محفوظ‌اند.

**وضعیت این خروجی: {state}.** آماده‌بودن PRE-SERVER فقط پایان کارهای آفلاین است و پذیرش Kubernetes نیست. تا اجرای واقعی سرور، C01–C07، E01–E07 و SEC تأیید نشده‌اند. بونوس‌ها اجرا نشدند.

| بررسی تازه | نتیجه واقعی |
|---|---|
| Baseline W2 | ۲۸۸ تست موفق |
| Regression نهایی | {meta['fresh_tests']} PASS_LOCAL |
| PostgreSQL واقعی | {len(pg)} گروه PASS_LOCAL |
| CRD/Manifest/Label و checksum | PASS_STATIC |
| Runtime closure | ۱۸ نسخه موجود، resolver موفق |
| Registryهای عمومی و vendor رسمی | PASS_STATIC؛ دسترس‌پذیری، نه اجرای Image |
| میزبان فعلی | {meta['host_preflight_status']} |
| Kubernetes/Build/Publish/Video | Pending/Blocked یا NOT_RUN |

فرمان‌ها و Exit Codeهای تازه در evidence/pre_server/final_check/commands.json و شواهد DB در postgres-final هستند. هیچ تلاش نصب یا اجرای مجدد Docker/Minikube محدودشده انجام نشد. تاریخ گزارش: ۲۴ نوامبر ۲۰۲۶، تهران؛ timestampهای ماشین‌خوان UTC هستند.'''),
('۲. معماری و مرز اعتماد', '''![معماری طراحی‌شده؛ Live Pending](../assets/architecture.svg)

Client از Gateway به شارد مالک یا Coordinator می‌رسد. A0001..A1000 متعلق به A و A1001..A2000 متعلق به B است. Pod IP ثابت مسیر اصلی نیست؛ Service DNS و کنترل هویت شارد حفظ شدند. هر شارد دو Replica اپلیکیشن و Primary/Standby واقعی طراحی‌شده دارد؛ Replica اپلیکیشن جایگزین Standby نیست.

Coordinator تک‌نویسنده است؛ SQLite Journal روی PVC، Recreate، بدون HPA و با قفل فایل. CNPG از Cluster CR و Custom Pod Controller/PVC استفاده می‌کند و StatefulSet نمی‌سازد. این تفاوت پنهان نشده و در دمو باید منابع واقعی نشان داده شوند.

در PRE-SERVER، Guard قبل از mutation/collection به Profile Running/Configured، Node برچسب‌دار همان Minikube و Namespace ایزوله وابسته شد. Namespace موجود بدون برچسب حتی در bootstrap رد می‌شود؛ نام context به تنهایی شاهد ایمنی نیست. این Guard برای Core تک‌نود است؛ اثبات Partition یا VM loss نیست.

اپراتور و Host مدیریتی مورد اعتمادند. فایل fault فقط به دست اپراتور در Volume ساخته می‌شود، نه از API عمومی. داده‌های آزمون مصنوعی‌اند. احراز هویت کامل یک محصول بانکی یا کنترل مهاجم دارای مجوز مدیریت کلاستر در دامنه این تکلیف ادعا نمی‌شود.'''),
('۳. ممیزی مالی و پاسخ‌های نامعتبر', '''در W2، Gateway می‌توانست پاسخ COMMITTED با UUID دیگر، تصمیم ناسازگار یا Ack ناقص را موفق بپذیرد. PRE-SERVER binding شناسه/تصمیم/دو Ack معتبر را کنترل می‌کند. Abort و Status نامرتبط و پاسخ Local دارای UUID دیگر نیز پذیرفته نمی‌شوند. پاسخ مشکوک به UNKNOWN_OUTCOME می‌رود؛ Client همان UUID را نگه می‌دارد.

تغییر در Schema، مبلغ، مالکیت حساب یا تصمیم‌های 2PC داده نشد. دو fixture تاریخی پس از این سخت‌گیری رد شدند، زیرا پاسخ Fake با قرارداد واقعی public_state کامل نبود. fixture با تولیدکننده واقعی منطبق شد؛ معیار ایمنی ضعیف نشد. لاگ شکست و بازآزمون موجود است.

نگرانی دیگر، موفقیت زودهنگام Replay هنگام Sync Wait بود. در PostgreSQL واقعی ابتدا Prepared ساخته و بازپخش Standby متوقف شد. Commit اصلی منتظر ماند و Duplicate موفقیت زودهنگام نداد؛ پس از Resume، Retry به COMMITTED رسید. بررسی منبع PostgreSQL 17 نیز انتظار Sync قبل از خروج Prepared از ProcArray را نشان داد. چون ایراد تأیید نشد، تغییر حدسی در الگوریتم Commit اعمال نشد.

این تست فقط همان شرایط محلی را ثابت می‌کند. نتیجه آن، No-Loss پس از نابودی VM یا صحت failover اپراتور نیست. دستورهای مشاهده DB/Journal در OPERATIONS_FA.md فقط SELECT/read-only هستند؛ داده یا تصمیم برای ترمیم آزمون دست‌کاری نشده است.'''),
('۴. UUID، Recovery و دوام', '''PDF عدم اثر تکراری در Retry را می‌خواهد و الزام صریح Registry مرکزی UUID ندارد. با مالکیت ثابت، همان Payload به همان شارد می‌رود. Receipt محلی و Journal برای Retry همان درخواست در همان دامنه اثر یکتا دارند و Payload متعارض همان دامنه رد می‌شود. Gateway A3 شناسه UUIDv4 را برای mutation لازم می‌داند.

یک UUID برای درخواست‌های منطقی متفاوت در Local-A، Local-B و Coordinator می‌تواند اثر مستقل بسازد؛ Registry سراسری وجود ندارد. این محدودیت با characterization تازه مشخص و در ADR حفظ شد. Client باید برای هر عملیات منطقی UUID تازه بسازد و فقط همان Payload/مسیر را Retry کند. Compose قدیمی بدون UUID تضمین Retry ندارد.

افزودن Registry مرکزی به مهاجرت شناسه‌های قدیمی، دوام خود Registry و Recovery در قطع آن وابسته است. این تغییر معماری بدون محیط Live انجام نشد؛ رفع سراسری ادعا نمی‌شود. برای resharding یا تغییر دامنه تضمین، طرح و آزمون مستقل لازم است.

Journal تصمیم را پیش از Ack پایدار می‌کند؛ NEW بی‌تصمیم پس از Crash به ABORT می‌رود، COMMIT پایدار فقط تکرار می‌شود. Receipt مشارکت‌کننده داخل Prepared Transaction و Abort Tombstone مانع اثر دوباره/Prepare دیررس‌اند. remote_apply و dataDurability=required حفظ شدند. نبود Standby می‌تواند نوشتن را متوقف کند؛ این هزینه availability عمداً پذیرفته شده است.'''),
('۵. مقاوم‌سازی ابزار اجرا و شواهد', '''مراحل start، build، ensure-secrets و deploy جدا شدند تا شکست نیمه‌تمام قابل ردیابی باشد. Guard، Secret ناقص یا Namespace نامطمئن را به جای credential rotation متوقف می‌کند. cleanup فرایند Port Forward، export و stop پروفایل مستقل‌اند؛ شکست Collector مانع تلاش cleanup مجاز نمی‌شود. پروفایل احرازنشده با force پاکسازی نمی‌شود.

نام Run از microsecond و UUID ساخته می‌شود. تست دو اجرا با ساعت ثابت، حفظ دو خروجی مستقل را نشان داد. فقط فرایند تحت مالکیت همین اجرا terminate می‌شود. حالت existing پروفایل را نمی‌سازد/متوقف نمی‌کند و بدون Image binding مجوز نشر نیست.

Tag Image یکتای هر Run، Image ID/Reference و Ready بودن چهار workload را به Build وصل می‌کند. Fingerprint شامل Dockerfile، requirements، constraints، کد و config است؛ قبل و بعد آزمون proof کنترل می‌شود. شناسه CRI ناشناخته به جای پذیرش حدسی باعث توقف می‌شود. آن adapter هنوز باید روی اولین سرور تأیید شود.

Collector فقط فایل‌های مجاز را export می‌کند، symlink و مسیر مخفی/credential را کنار می‌گذارد و JSON دارای prefix و PEM را Redact می‌کند. هیچ Secret/kubeconfig/auth config یا DB dump واقعی خوانده و صادر نمی‌شود. تست‌های failure lifecycle و privacy، Mock/Subprocess لایه خودشان هستند و شواهد Live ساختگی محسوب نشده‌اند.'''),
('۶. مسیر سرور و آمادگی عملیاتی', '''اولین فرمان از ریشه source:

```bash
bash scripts/assignment3/host_preflight.sh
```

این بررسی نصب یا تغییر Host ندارد. CPU، RAM آزاد، فضای دیسک و inode، cgroup، systemd، iptables، کاربر غیر root، Python 3.12 و Docker Server واقعی/endpoint را کنترل می‌کند. READY صرفاً آمادگی Host است؛ ACTION_REQUIRED اقدام مشخص و UNSUPPORTED محدودیت جدی محیط را نشان می‌دهد. Docker/Minikube محدود Work دوباره امتحان نشد.

پس از آماده‌شدن Ubuntu/WSL2 آزمایشی و مرور اثرات، مسیر یک‌فرمانی `bash scripts/assignment3/run_w2.sh --keep-running` است. این فرمان پیش‌نیازها، Build/Load، استقرار و هفت سناریو و امنیت/metrics را اجرا و Evidence ZIP تولید می‌کند. موفقیت کامل این مسیر هنوز در سرور مشاهده نشده است.

SERVER_FIRST_RUN_FA.md نصب مشروط رسمی، کاربر، شبکه، stop/restart و شروط توقف را توضیح می‌دهد. OPERATIONS، TROUBLESHOOTING و FAILURE_ORACLES برای هر فاز، فرمان، خروجی مورد انتظار، شاهد، شرط رد و Recovery دارند. نصب خودکار Host، پاک‌کردن PVC یا repair مالی در مسیر استاندارد نیست.

زمان برنامه‌ریزی سرور حدود یک تا سه ساعت بسته به شبکه/منابع است؛ اندازه‌گیری واقعی نیست. Core مسیر backup/restore فاجعه‌آزمایی‌شده ندارد. Rollback فایل یا Deployment مجوز حذف Schema، Receipt یا Journal نیست.'''),
('۷. نسخه‌ها، Static QA و انتشار', '''نسخه‌های stateful برای حفظ مبنای W2 تغییر نکردند: Kubernetes 1.33.1، CNPG 1.27.4 و PostgreSQL Image 17.6. checksum فایل vendored با نسخه رسمی برابر بود. Manifest index عمومی Python، PostgreSQL و CNPG با digest و platform ثبت شد؛ این PASS_STATIC دسترس‌پذیری است، نه Pull/Run یا سازگاری Kernel/CNI.

هجده وابستگی مستقیم/گذرا از همان محیط Linux/Python 3.12 آزموده‌شده در constraints-runtime.txt ثبت و Dockerfile به آن مقید شد. هیچ نسخه Python package ارتقا داده نشد؛ pip resolver dry-run و pip check موفق‌اند. Build واقعی Image همچنان اجرا نشده است.

CNPG/Kubernetes این مجموعه قدیمی‌اند؛ UPGRADE_CANDIDATE_NEEDS_LIVE با ترتیب بررسی release notes، staging، backup/restore، Prepared/Journal/Sync و E01–E07/SEC ثبت شده است. کاهش دوام یا تعویض کورکورانه اپراتور برای Deploy انجام نشد.

انتشار نیازمند مقصد و Login مجاز است. publish.sh مجموعه ریزشواهد E01–E07، امنیت، scrape چهار سرویس و Source/Image proof را می‌سنجد؛ همان Image ID را بدون Build تازه Tag/Push می‌کند. Source تغییرکرده یا Summary تنها کافی نیست. CI GitHub آماده ولی اجرا نشده است؛ Push، Login، Digest منتشرشده و ویدیو ادعا نشده‌اند.'''),
('۸. نتایج و روش آزمون',f'''تعداد تازه pytest برابر {meta['fresh_tests']} است، در برابر ۲۸۸ تست Baseline W2. یک DeprecationWarning کتابخانه ثالث باقی است. همه فرمان‌های final_check Exit Code صفر دارند؛ syntax هر Shell مستقل بررسی شد، چون bash -n با چند نام فایل همه را جداگانه بررسی نمی‌کند.

| گروه PostgreSQL واقعی | وضعیت |
|---|---|
| Seed پس از واریز، بدون Reset | PASS_LOCAL |
| توقف replay و جلوگیری از Ack زودهنگام | PASS_LOCAL |
| Retry موازی mutation و conflict | PASS_LOCAL |
| ۹۰ عملیات مختلط و معادله پول | PASS_LOCAL |
| سه Crash حساس Coordinator | PASS_LOCAL |
| قطع Standby، افت Readiness و توقف Ack | PASS_LOCAL |
| قرارداد Gateway/Shard/Coordinator با DB | PASS_LOCAL |
| characterization دامنه UUID | PASS_LOCAL؛ Registry سراسری رفع نشده |
| Prepared دوطرفه و ارتقای DB پس از توقف Coordinator | PASS_LOCAL |

PostgreSQL 17.12، WAL و فرایندها واقعی‌اند؛ dispatch از ASGI/MockTransport است. این‌ها Service DNS، PVC، CNI، Operator یا Kubernetes نیستند. ۳۸ تست A1 فقط نتیجه تاریخی W2 هستند و در این مرحله بی‌دلیل بازاجرا/به‌عنوان شاهد تازه شمرده نشدند. همه داده‌های جدید fixture مستقل‌اند.'''),
('۹. گیت‌های Live و قالب افزودن شواهد',gate_table+'''

SEC و IMAGE نیز تا اجرای کامل Pending هستند؛ GitHub/Docker Hub به مقصد و اتصال مجاز و VIDEO به ضبط واقعی نیاز دارند. ماتریس JSON/CSV/Markdown بین implemented، offline verification و Live تفاوت می‌گذارد.

پس از سرور، `matrix_from_evidence.py --live-run ACTUAL_RUN` فقط پرونده کامل و Source/Image معتبر را می‌پذیرد. برای گزارش نیز همین گزینه در build_pre_server_report.py موجود است؛ شواهد معتبر یک ضمیمه واقعی اضافه می‌کنند. هیچ پارامتر Override برای PASS وجود ندارد. در این تحویل، گزینه Live استفاده نشده است.'''),
('۱۰. تحویل، محدودیت و اقدام بعدی', '''بسته شامل Source مشتق از W2، Patch دقیق نسبت به W2، تاریخچه قابل بازیابی، آزمون‌ها و شواهد تازه، گزارش قابل ویرایش و PDF، Runbook سرور، عیب‌یابی، ADR، Matrix و Demo است. Hash/TestZip و ابزار verify باید نتیجه نهایی بسته را تأیید کنند؛ Hash خود ZIP جدا از Hash فایل‌های داخل آن گزارش می‌شود.

NEXT_OWNER_ACTION: بسته را روی سرور آزمایشی باز کنید، از source ابتدا host_preflight.sh را اجرا و نقص‌های اعلام‌شده را رفع کنید. سپس run_w2.sh --keep-running و Evidence ZIP چاپ‌شده را برای ممیزی برگردانید. Secret، Token، kubeconfig یا DB dump نفرستید.

محدودیت‌های باز: اجرای واقعی C01–C07/E01–E07/SEC، UID/fsGroup و Journal روی PVC، Fencing/Single Writer اپراتور، قالب Image ID runtime، ظرفیت HPA و Rollback تحت بار. UUID سراسری هنوز تضمین نمی‌شود؛ fresh UUID per logical operation و same UUID+same payload on retry قرارداد جاری است.

BONUS_READINESS فقط نیازمندی‌های سه VM، storage و failure domain مستقل، backup/WAL/Journal و control-plane restore و Fencing را توضیح می‌دهد. هیچ VM، Bonus یا سناریوی نابودی دیسک در این مأموریت اجرا نشده است. دمو متن آماده ضبط حداکثر بیست دقیقه است، نه ویدیوی موجود.

منابع: PDF رسمی؛ منابع W2؛ مستندات رسمی Docker Ubuntu و CNPG 1.27؛ Registry HTTP API؛ منبع PostgreSQL 17 twophase.c. URLها و evidence در اسناد Version/ADR هستند. ساختار این گزارش برای افزودن نتایج سرور آماده است، ولی نتیجه اجرا‌نشده ندارد.''')]
if a.live_run:
 pages.append(('ضمیمه. شواهد Live واردشده',f'این ضمیمه از Run معتبر `{a.live_run}` تولید شد. هفت E، Security/Metrics و Source/Image binding از روی فایل‌های ریز تأیید شدند. نشر و ویدیو همچنان مستقل‌اند.\n\n'+gate_table))
D.mkdir(parents=True,exist_ok=True)
(D/'TECHNICAL_REPORT_FA.md').write_text('\n\n---\n\n'.join('# ‏'+t+'\n\n'+body for t,body in pages))
css="""@font-face{font-family:Report;src:url('../assets/NotoNaskhArabic-Regular.ttf')}@page{size:A4;margin:16mm}*{box-sizing:border-box}body{font-family:Report,serif;font-size:12pt;line-height:1.65;color:#193e44;margin:0;direction:rtl}section{break-after:page}section:last-child{break-after:auto}h1{font-size:21pt;border-bottom:2px solid #b77751;padding-bottom:8px;margin:0 0 12px}p{margin:9px 0;text-align:justify}table{border-collapse:collapse;width:100%;font-size:10.2pt;margin:10px 0}th,td{border:1px solid #c3d4d6;padding:5px 7px;text-align:right}th{background:#e6f0f1}img{max-width:100%;max-height:80mm;display:block;margin:auto}code,pre{font-size:8.5pt;direction:ltr;text-align:left;white-space:pre-wrap}footer{border-top:1px solid #cad9db;padding-top:8px;margin-top:16px;color:#6b7478;font-size:10pt}strong{color:#915c3b}"""
sections=[]
for i,(title,body) in enumerate(pages,1):
 html=subprocess.run(['pandoc','-f','markdown','-t','html'],input=body,text=True,capture_output=True,check=True).stdout
 sections.append(f'<section><h1>{title}</h1>{html}<footer>Assignment 3 | PRE-SERVER | {i} / {len(pages)}</footer></section>')
(D/'TECHNICAL_REPORT_FA.html').write_text('<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><title>PRE-SERVER report</title><style>'+css+'</style><body>'+''.join(sections)+'</body></html>')
print(len(pages),'report sections built; render and visually check the PDF')

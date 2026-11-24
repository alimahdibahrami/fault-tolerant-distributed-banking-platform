# ‏عیب‌یابی بدون تغییر دستی داده

‏پیش از هر اقدام، context و scope را با `python scripts/assignment3/guard_scope.py` بررسی کنید. اگر scope قابل احراز نیست، دستور mutation اجرا نکنید. فرمان‌های زیر از source و فقط در محیط آزمایشی‌اند.

| نشانه | تشخیص خواندنی | علت/اقدام کم‌خطر | شرط توقف / شاهد |
|---|---|---|---|
| Docker permission / Server null | `docker version --format '{{json .Server}}'`، `id` | سرویس/مجوز کاربر را طبق نصب رسمی بررسی؛ login مجدد بعد از گروه docker | socket را عمومی نکنید؛ روی Sandbox محدود نصب را تکرار نکنید |
| Minikube provider یا nesting error | preflight Host، `minikube -p banking-a3 status -o json` | cgroup، منابع و مجوز VM را از ارائه‌دهنده بررسی | force یا مهاجرت خودکار به k3s مجاز نیست |
| scope اشتباه | guard، `kubectl config get-contexts -o name` | context تولیدی را صرفاً به اسم banking-a3 تغییر ندهید؛ کلاستر مستقل لازم است | هیچ apply/delete تا احراز Node/Profile/Namespace |
| ImagePullBackOff | `kubectl --context banking-a3 -n banking-a3 describe pod POD` | DNS، معماری، registry و نام Image/Load را بررسی | Secret واقعی registry در Log/ZIP نیاید |
| FailedScheduling / Pending | describe pod، get events، `kubectl ... top pods` | request/limit، فضای PVC و ظرفیت را بررسی | منابع را کورکورانه کم نکنید و replica را برای پاس HPA دستی زیاد نکنید |
| CRD/Webhook/CNPG آماده نیست | rollout اپراتور در cnpg-system و get events | rollout کامل و CRD نسخه vendored را کنترل | Database Version را وسط کار عوض نکنید |
| PVC Pending / permission | `kubectl ... get pvc` و describe؛ `kubectl ... exec deployment/coordinator -- id` | storageClass، provisioning، UID 10001/fsGroup را بررسی | PVC/Journal حذف و chmod 777 نشود |
| Partial Secret state | `kubectl ... get secret db-a-app db-b-app -o name` | بررسی کنید DB/PVC ساخته شده یا نه؛ Secret اصلی از مسیر امن بازیابی شود | Secret تازه به جای رمز DB موجود نسازید |
| Readiness 503 ولی health زنده | /ready، Logs شارد، Role/Sync SQL | DB، هویت شارد، Standby Sync و Journal را بررسی | Liveness را به DB وصل نکنید؛ strict durability شل نشود |
| Service بدون Endpoint | EndpointSlices، Pod labels و readiness | selector و Ready شدن؛ Pod IP ثابت ننویسید | از bypass مستقیم DB برای ساخت PASS استفاده نکنید |
| Image ID mismatch | image-verification.json، Pod imageID، docker image inspect | digest نوع config و manifest را با runtime مقایسه کنید | Guard را خاموش نکنید؛ اگر قالب CRI متفاوت است اصلاح adapter با Regression لازم است |
| HPA Unknown / بالا نرفتن | get/describe hpa، top pods، metrics-server Logs | CPU request، CPU metric و بار واقعی را بررسی | زیادکردن دستی replicas موفقیت E05 نیست |
| نسخه خراب rollout | rollout history/status و Events | E06 باید undo در finally اجرا کند؛ سپس readiness و موجودی را ببینید | Pod خراب را به جای rollback با reset داده جبران نکنید |
| Coordinator pending | query read-only Journal + pg_prepared_xacts + logs | اتصال مشارکت‌کنندگان و Watchdog را برگردانید؛ همان UUID را Query کنید | هیچ COMMIT/ABORT دستی یا SQL repair |
| Primary بعد failover نامشخص | role_sample، Cluster status، Node Ready، LSN | توقف ایمن و شواهد؛ تصمیم promotion به اپراتور و طرح Fencing معتبر وابسته است | روی Node جداشده force-delete/promote نکنید |
| Security probe fail | allowed/denied JSON و DNS/Pod events | CNI اعمال‌کننده Policy و selectorها را بررسی | DNS failure، Crash یا نبود image معادل deny نیست |
| Metric ناقص | /metrics چهار سرویس، metrics.json | Histogram/HTTP/Readiness و State Coordinator بررسی | Header duration جای metric scrape نیست |
| Port Forward قطع شد | port-forward.log و process exit | ابزار فقط فرایند خودش را terminate می‌کند؛ اجرای تازه مسیر تازه دارد | فرایندها/پورت‌های دیگر Host را kill نکنید |
| Collector خطا داد | run-summary/collection_error | cleanup همچنان تلاش می‌شود؛ export مجدد فقط از Run اختصاصی | کل Home، kubeconfig یا DB dump را ZIP نکنید |
| Publish رد شد | release proof و Source Fingerprint | شواهد کامل، همان Source و Image ID لازم است | status را با دست ویرایش نکنید؛ Build دوباره بعد از گیت ممنوع |

‏در شکست واقعی، ابتدا علت را رفع، سپس آزمون هدفمند را با `--only E##` و خروجی تازه تکرار کنید. برای پذیرش/نشر نهایی، Run کامل یکپارچه و بدون مخلوط‌کردن شواهد اجراهای متفاوت لازم است. ابزار Matrix از مجموعه ناقص نتیجه سبز نمی‌سازد. اگر کد تغییر کرد، Regression و سناریوی مرتبط باید دوباره اجرا شوند.

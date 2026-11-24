# ‏ماتریس پذیرش آفلاین P01–P14

‏PASSها فقط به محدوده توضیح‌داده‌شده مربوط‌اند. مسیر شواهد از ریشه source است؛ اسناد بدون مسیر در همین پوشه یا docs/assignment3 هستند.

| شناسه | وضعیت | شاهد | حد پذیرش |
|---|---|---|---|
| P01 | PASS_LOCAL | evidence/pre_server/provenance.json; baseline-tests.log | Snapshot برابر با HEAD واقعی W2؛ ۲۸۸ تست مبنا |
| P02 | PASS_LOCAL | evidence/pre_server/postgres-final/results.json; tests/pre_server/test_finance.py | ۹ گروه واقعی PostgreSQL؛ پاسخ مالی نامنطبق هرگز Success نمی‌شود |
| P03 | PASS_LOCAL | ADR_UUID_AND_SAFETY_FA.md; postgres-final/results.json | برخورد UUID بین دامنه‌ها مشخص شد؛ تضمین سراسری ادعا نمی‌شود |
| P04 | PASS_LOCAL | host-preflight-final.json; tests/pre_server/test_scope_privacy.py | Read-only اجرا شد؛ Host فعلی UNSUPPORTED؛ آمادگی Ubuntu آینده تایید نشده |
| P05 | PASS_LOCAL | tests/pre_server/test_runner_lifecycle.py; final_check/pytest.log | مسیرهای Failure/Interrupt/rerun با Mock؛ اجرای Runner روی K8s معلق |
| P06 | PASS_STATIC | final_check/cnpg.json; tests/pre_server/test_release_manifest.py | ۲۵ Resource و ۲ Cluster؛ اجرای Operator معلق |
| P07 | PASS_STATIC | constraints-runtime.txt; dependencies/official-check.json; runtime-lock-resolution.log | ۱۸ نسخه runtime؛ index عمومی و vendor بررسی شد؛ image اجرا نشده |
| P08 | PASS_STATIC | FAILURE_ORACLES_FA.md | هفت Injection/Oracle و معیار رد آماده؛ اجرای هفت آزمایش معلق |
| P09 | PASS_LOCAL | tests/pre_server/test_scope_privacy.py; final_check/pytest.log | Sanitization/allowlist/guard تست شد؛ NetworkPolicy واقعی معلق |
| P10 | PASS_STATIC | SERVER_FIRST_RUN_FA.md; OPERATIONS_FA.md; TROUBLESHOOTING_FA.md | Runbook و ۲۰ مورد عیب‌یابی؛ فرمان‌های نصب روی Ubuntu آینده اجرا نشده |
| P11 | PASS_STATIC | TECHNICAL_REPORT_FA.pdf; PRE_SERVER_DEMO_FA.md | PDF ده صفحه A4 رندر و بازبینی شد؛ VIDEO اجرا نشده |
| P12 | PASS_LOCAL | release_proof.py; tests/pre_server/test_release_manifest.py; RELEASE_GUIDE_FA.md | انتشار به شاهد معتبر مقید شد؛ Push/Build/Publish اجرا نشده |
| P13 | PASS_STATIC | report/PACKAGE_QA.json; MANIFEST.json; SHA256SUMS.txt | تکمیل مشروط به کنترل نهایی بسته؛ نتیجه واقعی در PACKAGE_QA؛ CI اجرا نشده |
| P14 | PASS_STATIC | BONUS_READINESS_FA.md | فقط پیش‌نیازهای B1/B2؛ اجرای بونوس خارج از محدوده |

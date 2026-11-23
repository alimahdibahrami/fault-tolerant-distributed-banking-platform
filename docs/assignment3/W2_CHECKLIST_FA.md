# ‏گیت‌های باقی‌مانده پس از W2

‏کارهای محلی W2 در Handoff و Findings ثبت شده‌اند. این فهرست فقط پذیرش باقی‌مانده است:

1. اجرای toolkit روی Ubuntu/WSL2 با Docker سالم؛ Build واقعی Image و Ready شدن Deployment/Cluster/Job/PVC.
2. بررسی non-root Journal روی PVC، Recreate و تک‌نویسندگی؛ هیچ Journal حذف نشود.
3. E01–E07 و Security با خروجی تازه؛ فقط PASS_LIVE همراه DB Oracle مجاز است.
4. نقش و LSN هر DB، حفظ Receipt و Prepared هنگام failover اپراتور، بازگشت Standby و فقط یک Writer مشاهده شود. Force Promotion در وضعیت نامطمئن ممنوع است.
5. به دامنه UUID توجه شود؛ Registry سراسری وجود ندارد. Same-payload Retry را با برخورد منطقی متفاوت اشتباه نگیرید.
6. پس از موفقیت واقعی، PDF و ماتریس با همان شواهد به‌روز و دمو حداکثر بیست دقیقه ضبط شود.
7. نشر فقط با مقصد و مجوز معتبر؛ Image ID تأییدشده Tag/Push و Digest واقعی در Manifest ثبت شود. GitHub Push نیز مستقل از تحویل Bundle نیازمند مجوز است.
8. بونوس‌های B1/B2 هنوز خارج از دامنه‌اند. وضعیت فعلی VERIFICATION_BLOCKED است؛ ۲۸۸ تست محلی یا هشت گروه PostgreSQL آن را CORE_VERIFIED نمی‌کند.

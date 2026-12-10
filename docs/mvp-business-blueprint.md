<!-- نص وثيقة MVP Business Blueprint v1.0 كما وصل من صاحب المشروع في رسالة واتساب بتاريخ 9 ديسمبر 2026 (نص فقط، بدون تعديل). -->

> **إشعار حالة الوثيقة — أُضيف 2026-12-11 (معالجة التوثيق بعد إعادة التصميم). هذا الإشعار ليس جزءًا من الوثيقة الأصلية.**
>
> **الحالة: مؤرشفة كوثيقة مصدر.** هذه وثيقة المؤسس الأصلية بتاريخ 9 ديسمبر 2026، محفوظة حرفيًا كدليل تاريخي على مصدر خطة العمل. لم تعد هي المرجع المعتمد للقرارات المعمارية: المرجع المعتمد اليوم هو `docs/architecture/master-architecture-blueprint.md` (وثيقة المعمارية الموحدة)، وحالة التنفيذ في `docs/master-implementation-checklist.md`.
>
> **ما الذي تجاوزته القرارات المعتمدة في هذه الوثيقة:**
>
> - افتراض ملف العميل المثالي (القسم 2.2) أن نظام المحاسبة عند العميل "QuickBooks / Xero / Zoho / Odoo / Excel قابل للترحيل": القرار المعتمد هو أن **ERPNext هو النظام المحاسبي المعتمد لكل عميل** — Site مستقل لكل عميل بقاعدة بيانات مستقلة (وقد يضم أكثر من كيان قانوني لنفس العميل)، مستضاف ومشغَّل بواسطة شركتنا ذاتيًا، وليس عبر بنية ERPNext الخارجية ولا عبر خوادم العميل. QuickBooks وXero وZoho (وadapter الـ Odoo الموجود دون أي اتصال) ليست بدائل مكافئة داخل نطاق الـ MVP، ولا يجوز وصفها إلا كتكاملات مستقبلية محتملة.
> - ما ورد عن عملاء السوق الدولي الذين يستخدمون "أنظمتها المحاسبية المعتمدة" (القسم 2.1)، وعن "تحديد نظام المحاسبة المستهدف" كبند مفتوح في خطة التسعين يومًا (القسم 12، المرحلة الأولى): هذا البند مُحسوم لصالح ERPNext، وخطة المؤسس (المرحلة الأولى، القسمان 5 و6) تنظم بناء adapter التكامل ونظام تجهيز مواقع ERPNext.
> - المنصة المركزية هي مستوى التحكم التشغيلي للشركة وليست دفتر أستاذ محاسبيًا؛ لا يُبنى داخلها دفتر أستاذ موازٍ، وكل ترحيل فعلي يحدث في موقع ERPNext الخاص بالعميل ويُتحقق منه من الموقع نفسه، ومعرّف الترحيل المدخل يدويًا ليس دليلًا على ترحيل فعلي.
>
> **حدود واضحة:**
>
> - **نطاق الـ MVP:** إتمام البنية الأساسية (بنود العمل من 1 إلى 7 في قائمة التنفيذ): المعمارية، فصل الوكلاء، عزل الـ instances، إدارة الأسرار، adapter الـ ERPNext، التجهيز، وتهيئة العملاء.
> - **المعمارية المعتمدة:** كاملةً في `docs/architecture/master-architecture-blueprint.md`.
> - **التوسع المستقبلي:** تكاملات محاسبية أخرى (QuickBooks / Xero / Zoho) لعملاء يستخدمونها، وأسواق جديدة، وخدمات متخصصة — بعد إثبات الـ MVP.
> - **مؤجل أو خارج النطاق:** تنفيذ المدفوعات (خارج نطاق الوكلاء نهائيًا)، التدقيق القانوني والتصديق والإقرارات الضريبية (حصرًا لمهنيين مرخصين)، وبناء منتج محاسبي موازٍ (FAD-08).
>
> كل ما بعد الفاصل التالي هو النص الأصلي كما وصل، دون أي تغيير.
>
> ---

اتاكد ان المشروع بيقدر يعمل كدة "AI Finance Operations Agency
MVP Business Blueprint | Version 1.0
MVP Strategy
Egypt + International
AI-Native Company
Flexible Pricing

اعتمدت اختياراتك الأربعة كأساس للتصميم:
القرار  الاختيار المعتمد
السوق   مصر والأسواق الدولية
العملاء جميع أنواع الشركات، مع تحديد قطاعات ذات أولوية للإطلاق
الخدمات دورة مالية ومحاسبية متكاملة
التموضع Flexible، باقات حسب حجم وتعقيد العميل

القرار الاستراتيجي الأهم: هنصمم شركة تقدر تخدم قطاعات مختلفة، لكن مش هنبدأ بالتسويق لكل القطاعات بنفس القوة.

فيه فرق بين إن الشركة تستطيع خدمة جميع الشركات، وإنها تستهدف جميع الشركات من أول يوم. التخصص في البداية يقلل تكلفة اكتساب العميل، ويجعل إجراءات التشغيل والـ Agents أكثر دقة، ثم نوسع القطاعات بعد إثبات نجاح النموذج.

هنبني الشركة على نموذج:

AI-Powered Finance Outsourcing as a Service

العميل لا يشتري ساعات عمل أو عدد موظفين، بل يشتري دورة مالية محددة، ومخرجات متفقًا عليها، ومواعيد تسليم، ومستوى جودة ورقابة.

1. Business Model
1.1 مصادر الإيرادات
الشركة سيكون لديها خمسة مصادر رئيسية للدخل:
مصدر الإيراد    طريقة التحصيل
Monthly Subscription    اشتراك شهري مقابل الخدمات المتكررة
Setup & Onboarding Fee  رسوم تأسيس وتهيئة مرة واحدة
Additional Transactions رسوم إضافية عند تجاوز حدود الباقة
Special Projects        مشروعات مستقلة مثل تنظيف الدفاتر أو إعادة بناء الحسابات
Premium Financial Services      خدمات التحليل والتوقعات والميزانيات المتقدمة

1.2 نموذج التعاقد
أقترح أن يكون التعاقد على أساس ثلاثة عناصر:
1. Base Subscription: مقابل القدرة التشغيلية والخدمات الأساسية.
2. Volume Allowance: حجم المعاملات المشمول في الباقة.
3. Complexity Add-ons: رسوم إضافية للفروع والكيانات والعملات والتكاملات والخدمات المتخصصة.
بهذه الطريقة، العميل الصغير لا يتحمل تكلفة شركة كبيرة، والعميل الذي لديه 5 فروع و3 حسابات بنكية لا يحصل على نفس سعر شركة بسيطة ذات حساب واحد.
1.3 القيمة التي نبيعها
لا تسوّق الشركة نفسها باعتبارها مجرد شركة تستخدم AI.

القيمة التجارية هي:
- انتظام الدفاتر المحاسبية.
- معالجة الفواتير والمصروفات.
- إدارة أرصدة العملاء والموردين.
- تسويات بنكية موثقة.
- إقفالات شهرية منظمة.
- تقارير مالية إدارية.
- متابعة السيولة والربحية.
- تقليل الأعمال اليدوية والتكاليف التشغيلية للعميل.
الرسالة التسويقية المقترحة:
Your Finance Department, Powered by AI.
Accurate Books. Controlled Operations. Clear Financial Insights.

2. Target Market & Ideal Customer Profile (ICP)
2.1 السوق الجغرافي
هنقسم السوق إلى مسارين تجاريين، لكن بتشغيل مركزي واحد.










Market A: Egypt

الشركات الصغيرة والمتوسطة التي تحتاج خدمات محاسبية مستمرة، ومتابعة الفواتير الإلكترونية، والتسويات والتقارير المالية.

Currency: EGP · Language: Arabic / English













Market B: International

شركات أجنبية تحتاج Bookkeeping وFinance Operations عن بُعد، مع استخدام أنظمتها المحاسبية المعتمدة.

Currency: USD / GBP / EUR · Language: English



التوصية التشغيلية: ابدأ بمصر وبسوق دولي واحد يتم اختياره بعد اختبار الطلب، بدل إطلاق حملات دولية في عشرات الدول في وقت واحد.
2.2 Ideal Customer Profile
العميل المثالي في البداية:
الخاصية المواصفات المستهدفة
Business Size   Small to Medium Business
Accounting System       QuickBooks / Xero / Zoho / Odoo / Excel قابل للترحيل
Monthly Transactions    50–500 في البداية
Legal Entities  كيان واحد في الباقة الأساسية
Bank Accounts   1–3
Accounting Team لا يوجد فريق داخلي متكامل أو يوجد فريق صغير
Reporting       تقارير شهرية مطلوبة
Data Availability       مستندات وسجلات قابلة للمشاركة بصورة منظمة
Buyer   Business Owner / CEO / Finance Manager

هذه مواصفات استهداف أولية وليست شروطًا مطلقة لقبول العملاء.
2.3 القطاعات المستهدفة
لنبدأ بالقطاعات التالية:
القطاع  الأولوية        سبب الاستهداف
Consulting & Professional Services      مرتفعة  عمليات متكررة نسبيًا وبنية تكاليف مفهومة
Marketing & Digital Agencies    مرتفعة  فواتير العملاء والموردين ومصاريف المشاريع
IT & Software Companies مرتفعة  إيرادات متكررة، اشتراكات، وتحليل الربحية
Trading & Distribution  مرتفعة  AP/AR والمخزون وتسويات الموردين
E-commerce      مرتفعة  حجم معاملات كبير ومطابقة المدفوعات والطلبات
Real Estate     متوسطة  تعقيد أعلى في العقود والإيرادات
Manufacturing   متوسطة  تكاليف إنتاج ومخزون وتكاليف غير مباشرة
Healthcare      لاحقًا  حساسية البيانات ومتطلبات القطاع
Financial Services      لاحقًا  تنظيم ورقابة أعلى

2.4 العميل الذي ينبغي رفضه أو تسعيره بشكل خاص
- شركة ترفض تقديم المستندات الأصلية.
- شركة لديها أرصدة افتتاحية غير موثوقة ولا تريد تنفيذ Cleanup.
- نشاط يعتمد على معاملات نقدية غير موثقة.
- عميل يطلب تنفيذ مدفوعات دون موافقات.
- عميل يريد ضمان نتائج ضريبية أو مراجعة قانونية دون مختص مؤهل.
- شركة لا تسمح بالفصل بين صلاحيات الإعداد والموافقة.
3. Service Catalog & Scope of Services
سنقدم دورة مالية متكاملة، لكن نفصل الخدمات إلى Modules حتى يمكن تركيبها داخل باقات مختلفة.
Module  الخدمات المخرجات
FIN-01 Bookkeeping      Data Entry, Classification, Journal Preparation General Ledger
FIN-02 Accounts Payable Invoice Processing, Vendor Reconciliation, Aging        AP Register
FIN-03 Accounts Receivable      Invoicing, Receipt Matching, Collection Tracking        AR Register
FIN-04 Bank Reconciliation      Bank Statement Matching Reconciliation Statements
FIN-05 General Ledger   Accruals, Prepayments, Fixed Assets, Intercompany       Adjusted Trial Balance
FIN-06 Month-End Close  Closing Checklist, Adjustments, Trial Balance   Closing Pack
FIN-07 Financial Statements     Income Statement, Balance Sheet, Cash Flow      Financial Reporting Pack
FIN-08 Management Reporting     KPIs, Variance Analysis, Financial Insights     Management Report
FIN-09 Treasury Cash Position, Cash Flow Forecast       Treasury Report
FIN-10 FP&A     Budgeting, Forecasting, Profitability   FP&A Pack
FIN-11 Payroll  Payroll Calculations, Payroll Journal   Payroll Register
FIN-12 Tax Support      Tax Data Preparation, Reconciliation, Draft Calculations        Tax Supporting File

3.1 ما الذي يعنيه Full-Service؟
Full-Service لا يعني أن كل عميل سيحصل على كل الخدمات دون حدود.

بل يعني أن الشركة تملك القدرة على إدارة دورة المحاسبة والمالية بالكامل، والعميل يختار نطاق الخدمة المناسب له.

مثلًا:
- شركة صغيرة قد تحتاج Bookkeeping وBank Reconciliation فقط.
- شركة تجارية قد تحتاج AP وAR وGL وInventory Analysis.
- شركة تقنية قد تحتاج Revenue Reporting وFP&A وCash Flow Forecasting.
3.2 حدود المسؤولية
مشمول في الخدمات الأساسية: إعداد السجلات والتسويات والتقارير والمستندات المساندة حسب نطاق العقد.

خدمات إضافية: إعداد بيانات الرواتب، الحسابات الضريبية المقترحة، التكاليف الصناعية، والتقارير المتقدمة.

خدمات غير داخلة ضمن صلاحيات الوكالة المستقلة: التدقيق النظامي، التصديق المهني، التوقيع على الإقرارات أو التقارير المحجوزة لمهني مرخص، واعتماد أو تنفيذ المدفوعات البنكية نيابة عن العميل دون تفويض صالح.
3.3 Client Deliverables
كل عميل يحصل حسب باقته على:
1. Monthly Transaction Register.
2. Accounts Payable & Receivable Reports.
3. Bank Reconciliation Schedules.
4. Trial Balance.
5. Income Statement.
6. Balance Sheet.
7. Cash Flow Report.
8. Monthly Management Commentary.
9. Outstanding Exceptions Report.
10. Closing Status Report.
يتم تحديد التقارير المطلوبة والعملة وأساس إعدادها وسياسات الاعتراف المحاسبي في اتفاقية العميل.

4. Market Positioning & Competitive Advantage
4.1 المنافسة
أنت هتنافس مع أربع فئات:
المنافس نقطة قوته       نقطة تميزك الممكنة
Traditional Accounting Firms    الخبرة المهنية والعلاقات        سرعة التشغيل والأتمتة
Bookkeeping Outsourcing تقديم خدمات محاسبية مستمرة      تكامل العمليات والتقارير
Freelance Accountants   السعر والمرونة  استمرارية العملية والأنظمة
AI Accounting Software  المعالجة الآلية خدمة متكاملة وليست مجرد برنامج

في السوق الأمريكي، توجد مؤشرات منشورة لأسعار تبدأ من نحو $99 وتصل إلى $995 أو أكثر شهريًا حسب نطاق الخدمة، كما يعرض أحد تحليلات الأسعار لعام 2026 متوسطًا وسيطًا للسعر المنشور لخدمات Bookkeeping عند نحو $399 شهريًا. في بريطانيا توجد عروض متفاوتة من خدمات صغيرة إلى مقاعد Outsourcing كاملة. هذه ليست مقارنة مباشرة بين خدمات متماثلة، لكنها تساعدنا في وضع نقطة بداية للتسعير. 
SF Business Solutions+2


وفي مصر، توجد عروض منشورة تبدأ من EGP 3,500 و7,500 و15,000 بحسب الباقة، كما توجد خدمة Finance Administration منشورة بسعر يبدأ من EGP 15,000 شهريًا. دي أسعار معلنة لمزودين محددين وليست متوسطًا ممثلًا للسوق كله. 
Motabaqa+1

4.2 نقاط التميز التي نريد بناءها
1. AI-first operations مع مراجعة مستقلة.
2. Client-specific operating procedures.
3. محاسبة وتقارير من مصدر البيانات حتى المخرجات.
4. تسعير واضح مرتبط بحجم المعاملات والتعقيد.
5. تقارير شهرية موحدة لكل العملاء.
6. قابلية التوسع من غير زيادة مماثلة في عدد الموظفين.
7. فصل بيانات وصلاحيات كل عميل.
8. دعم العمل باللغتين العربية والإنجليزية.
لكن لا تستخدم عبارة 100% Error-Free أو Fully Autonomous Accounting؛ الأفضل أن تعد العميل بعمليات موثقة، وضوابط، ومراجعة، ومؤشرات جودة قابلة للقياس.
5. Pricing Strategy & Service Packages
هنا هنضع أسعار إطلاق مقترحة، وليست أسعارًا نهائية مثبتة بالسوق. لازم نختبرها مع العملاء المحتملين ونقيس تكلفة تنفيذ كل باقة.
5.1 Egypt Pricing
Essential
EGP 7,500–10,000
شهريًا، قبل الضرائب المطبقة

للشركات الصغيرة
- حتى 100 معاملة شهرية.
- كيان قانوني واحد.
- حساب بنكي واحد.
- Bookkeeping.
- AP / AR Recording.
- Bank Reconciliation.
- ملخص مالي شهري.


Growth · Recommended
EGP 15,000–22,000
شهريًا، قبل الضرائب المطبقة

للشركات النامية
- حتى 300 معاملة شهرية.
- كيان واحد.
- حتى 3 حسابات بنكية.
- جميع خدمات Essential.
- Vendor / Customer Reconciliation.
- Monthly Closing.
- Trial Balance.
- Financial Statements.
- Management Reporting.


Finance Partner
EGP 30,000–45,000
شهريًا، قبل الضرائب المطبقة

للشركات الأكثر تعقيدًا
- حتى 800 معاملة شهرية.
- كيان واحد.
- حتى 5 حسابات بنكية.
- جميع خدمات Growth.
- Accruals & Prepayments.
- Fixed Assets.
- Cash Flow Forecast.
- Budget vs Actual.
- Profitability Analysis.
- Enhanced Management Reporting.

حدود المعاملات مبدئية، وتُعرّف في العقد وفق طريقة احتساب موحدة للمعاملة. تجاوز الحدود يُسعّر بشكل منفصل.
5.2 International Pricing
Essential
$250–400
Monthly subscription

Small businesses
- Up to 100 monthly transactions.
- One legal entity.
- One bank account.
- Bookkeeping.
- AP / AR tracking.
- Bank reconciliation.
- Monthly summary.


Growth · Recommended
$500–850
Monthly subscription

Growing businesses
- Up to 300 monthly transactions.
- One legal entity.
- Up to 3 bank accounts.
- Full Essential services.
- AP / AR reconciliation.
- Monthly close.
- Financial statements.
- Management reporting.


Finance Partner
$1,000–1,800
Monthly subscription

More complex businesses
- Up to 800 monthly transactions.
- One legal entity.
- Up to 5 bank accounts.
- Full Growth services.
- Accruals & Prepayments.
- Cash Flow Forecasting.
- Budget vs Actual.
- Profitability Reporting.
- Monthly Financial Insights.


مهم: الباقات الدولية أسعار اختبار أولي لعملاء B2B، وليست أسعارًا مناسبة تلقائيًا لكل دولة. يجب إعادة ضبطها بعد اختيار أول سوق أجنبي، وتحديد البرنامج المحاسبي المحلي، ومتطلبات الضرائب والتقارير.
5.3 Additional Charges
الخدمة الإضافية طريقة التسعير
Onboarding      رسوم تأسيس مرة واحدة
Historical Bookkeeping Cleanup  حسب الأشهر وحجم التراكم
Additional 100 Transactions     زيادة على الاشتراك
Additional Bank Account رسم شهري إضافي
Additional Legal Entity رسم منفصل لكل كيان
Inventory Accounting    حسب عدد الأصناف وحجم الحركة
Payroll Processing      حسب عدد الموظفين
Tax Preparation Support حسب الإقرار والدولة
Budgeting & Forecasting Projects        سعر مشروع
ERP Integration رسوم تنفيذ وتكامل
Urgent Closing  رسوم خدمة عاجلة متفق عليها

5.4 Onboarding Fees
الأسعار المبدئية المقترحة:
- Egypt: EGP 5,000–15,000.
- International: $150–500.
تُحدد الرسوم بعد فحص الأرصدة الافتتاحية، ودليل الحسابات، وحجم المستندات التاريخية، ودرجة نظافة البيانات.

لا تخلط بين Onboarding العادي وبين Bookkeeping Cleanup. إعادة بناء دفاتر سنة سابقة مشروع مستقل.
5.5 Contracting Policy
- الاشتراك يُحصّل مقدمًا كل شهر.
- أول شهر يتضمن رسوم الإعداد إن وجدت.
- الحد الأدنى الأولي للتعاقد: 3 أشهر.
- نطاق الخدمة وحجم العمليات موثق في العقد.
- الزيادة في حجم المعاملات تُعاد مراجعتها شهريًا.
- تجديد الاشتراك يتم وفق العقد.
- الخصومات السنوية لا تتجاوز 5–10% في البداية إلا بعد حساب التكلفة الفعلية.

6. Service Level Agreement (SLA)
الـ SLA هو تعهد الشركة بمستوى محدد من الخدمة. لازم نفرق بين وقت استجابة الشركة ووقت حل المشكلة، وبين تأخر ناتج عن نقص المستندات من العميل.
6.1 Onboarding SLA
النشاط  المستهدف
إرسال مستندات التأسيس المطلوبة  خلال يوم عمل
فحص المستندات   يوم عمل
إعداد Client Profile    يومي عمل
إعداد Accounting Setup  2–3 أيام عمل
إعداد Workflow والربط   2–4 أيام عمل
إتمام التهيئة   5–10 أيام عمل

يبدأ احتساب المدة بعد استلام المستندات والصلاحيات والمعلومات المطلوبة كاملة.
6.2 Transaction Processing SLA
الخدمة  المستهدف
Document Processing     يوم عمل من استلام مستند مكتمل
Invoice Classification  يوم عمل
AP / AR Recording       خلال يومي عمل
Exception Identification        خلال يوم عمل
Bank Reconciliation     خلال 5 أيام عمل من توافر كشوف البنك والدفاتر
Vendor / Customer Reconciliation        خلال 3 أيام عمل من استلام البيانات المكتملة

6.3 Month-End Closing SLA
النشاط  الموعد المستهدف
استلام مستندات نهاية الشهر      حتى يوم العمل الثالث
استكمال تسجيل المعاملات يوم العمل الخامس
التسويات والمخصصات      يوم العمل السابع
Trial Balance Review    يوم العمل الثامن
Independent QA  يوم العمل التاسع
Financial Closing Pack  يوم العمل العاشر
Management Report       يوم العمل الثاني عشر

هذه مواعيد مستهدفة وليست ضمانًا مطلقًا، ويجب أن تتغير وفق حجم العميل وطبيعة النشاط.
6.4 Support Response SLA
الأولوية        الحالة  وقت الاستجابة الأولية
P1 Critical     تسريب بيانات أو توقف نظام أساسي أو خطر مالي عاجل        خلال ساعة عمل
P2 High تعطل خدمة رئيسية أو مشكلة تؤثر على التسليم      خلال 4 ساعات عمل
P3 Normal       مشكلة تشغيلية عادية     يوم عمل
P4 Low  استفسار أو طلب تحسين    يومي عمل

الاستجابة لا تعني بالضرورة حل المشكلة خلال نفس المدة.
6.5 SLA Exclusions
لا تحتسب التأخيرات التالية ضد الشركة إذا كانت خارج سيطرتها ومحددة في العقد:
- مستندات غير مكتملة.
- تأخر العميل في الرد على الاستفسارات.
- انقطاع نظام العميل أو البنك.
- عدم توفر صلاحيات الوصول.
- تغييرات مفاجئة في نطاق الخدمة.
- ظروف قاهرة أو تغييرات تنظيمية مؤثرة.
لا تقدم 24/7 Support في البداية. الأفضل اعتماد ساعات عمل محددة لكل سوق، مع وجود مراقبة تقنية آلية طوال الوقت.

7. Cost Structure & Operating Budget
هنا لازم نكون واقعيين: شركة بدون موظفين بشريين لا تعني شركة بدون مصروفات.

التكلفة الأساسية ستكون في التكنولوجيا، وتشغيل النماذج، والتكاملات، والأمان، والحصول على العملاء، والمراجعة المهنية عند الحاجة.
7.1 Technology Costs
بند التكلفة     الاستخدام
AI API  تشغيل الوكلاء وتحليل المستندات والتقارير
Workflow Automation     تشغيل وربط العمليات
Cloud Hosting   تشغيل النظام المركزي
Database        تخزين سجلات العملاء والمهام
Document Processing     استخراج البيانات من المستندات
Storage & Backups       حفظ الملفات والنسخ الاحتياطية
CRM & Email     التواصل وإدارة العملاء
Monitoring      مراقبة النظام والوكلاء
Security        حماية الوصول والبيانات

مثال مهم: n8n لديه باقة Starter معلنة بـ €20 شهريًا وباقة Pro بـ €50 شهريًا عند الفوترة السنوية، كما توجد Community Edition للاستضافة الذاتية. هذه رسوم أداة واحدة وليست تكلفة الشركة بالكامل. 
n8n.io+1


كذلك OpenAI API يُحاسب حسب استخدام النموذج وحجم المدخلات والمخرجات، وليس حسب عدد المسميات الوظيفية. لذلك يجب تسجيل استهلاك كل عميل وكل Agent بدل وضع تكلفة افتراضية موحدة لكل موظف. 
OpenAI API

7.2 Direct Cost per Client
الأرقام التالية افتراضات تخطيطية أولية، وليست فواتير فعلية أو عروض أسعار من الموردين.
الباقة  مصر: تكلفة تشغيل متغيرة الدولية: تكلفة تشغيل متغيرة
Essential       EGP 2,500–4,000 $80–140
Growth  EGP 5,000–8,000 $180–300
Finance Partner EGP 10,000–16,000       $400–650

تشمل هذه التقديرات مخصصًا لاستهلاك AI، المعالجة والتخزين، التكاملات، التكاليف المتغيرة، ومراجعة أو تدخل إضافي عند الاستثناءات.

لا تشمل كل تكاليف التأسيس أو المصروفات الإدارية الثابتة أو رواتب المالك.
7.3 Fixed Operating Costs
أنصح بتقسيمها إلى:
البند   طبيعة التكلفة
Core Infrastructure     شهرية
Security & Backup       شهرية
CRM & Communication     شهرية
Marketing & Lead Generation     شهرية
Legal & Compliance      تأسيسية ودورية
External Professional Services  حسب الحاجة أو التعاقد
Payment Processing      مرتبطة بالإيرادات
Insurance       حسب التغطية والسوق

للتخطيط الأولي، خصص ميزانية تشغيلية ثابتة في حدود EGP 30,000–45,000 شهريًا، لكن لا تعتبرها تكلفة مؤكدة. يجب استبدالها بعروض الأسعار والفواتير الفعلية بعد بناء النظام.

والأفضل أن يدفع العميل اشتراك برنامج المحاسبة الخاص به مباشرة، أو أن يكون الترخيص واضحًا داخل عقدك، بدل تحمل تراخيص غير محسوبة لكل عميل.
7.4 Cost Control Rules
كل Agent يجب أن يكون له:
- Monthly Token Budget.
- Maximum Cost per Task.
- Maximum Retry Count.
- Allowed Model List.
- Daily Execution Limit.
- Escalation Threshold.
- Cost Attribution per Client.
ولا يُسمح للوكلاء بتشغيل عمليات متكررة بلا حدود عند فشل Workflow أو تكامل خارجي.

8. Revenue, Profitability & Break-Even Model
8.1 نموذج ربحية العميل الواحد
مثال افتراضي لباقة Growth داخل مصر:
سعر الاشتراك الوسطي المفترض
EGP 17,500

إيراد الاشتراك

17,500

تكلفة التشغيل المتغيرة المفترضة

6,500


Gross Profit
11,000

Gross Margin

62.9%

قبل المصروفات الثابتة والضرائب ومقابل وقت المؤسس. الأرقام لتوضيح طريقة الحساب وليست ربحًا مضمونًا.
8.2 مثال محفظة من 10 عملاء في مصر
نفترض التوزيع التالي:
عدد العملاء     الباقة  السعر   إجمالي الإيراد
4       Essential       EGP 8,500       EGP 34,000
4       Growth  EGP 17,500      EGP 70,000
2       Finance Partner EGP 32,500      EGP 65,000
        Total           EGP 169,000

Monthly Recurring Revenue
EGP 169,000
من 10 عملاء، دون رسوم الإعداد أو المشروعات الإضافية.

البند   القيمة
Revenue 169,000
Direct Costs    65,200
Gross Profit    103,800
Gross Margin    61.4%
Fixed Costs (assumed)   30,000–45,000


Operating Profit قبل ضرائب الشركة ومقابل المالك
EGP 58,800–73,800

هذا المثال يفترض أن كل العملاء يدفعون في الموعد، وأن حجم عملهم مطابق لحدود الباقات، وأن تقديرات التكاليف صحيحة.
8.3 Break-Even
مع متوسط مساهمة تشغيلية يقارب EGP 10,380 لكل عميل في المثال السابق:
- Fixed Costs: EGP 30,000 تعني نحو 3 عملاء مكافئين من حيث المساهمة.
- Fixed Costs: EGP 45,000 تعني نحو 5 عملاء مكافئين.
إذن نقطة التعادل التشغيلية التقريبية بين 3 و5 عملاء بهذا المزيج.

لكن لا تحسب نقطة التعادل على هذا الأساس فقط قبل إدراج التكاليف القانونية والتأسيسية ومقابل وقتك الفعلي.
8.4 Profitability Targets
المؤشر  هدف أولي
Gross Margin    55–65%
Rework Rate     أقل من 5% بعد استقرار التشغيل
Recurring Revenue       70%+ من إجمالي الإيراد
Client Retention        90%+ سنويًا كهدف
On-Time Delivery        95%+
Unapproved Financial Actions    صفر

دي أهداف إدارية نريد اختبار إمكانية تحقيقها، وليست نتائج حالية.
8.5 أهم قاعدة مالية
لا تقيس ربحية الشركة بعدد الـ Agents أو عدد المعاملات التي عالجوها.

قِس:

Contribution Margin per Client

فقد يكون عندك عميل يدفع EGP 30,000 شهريًا، لكنه يحتاج تدخلات بشرية وتصحيحات وتكاملات كثيرة، وبالتالي يكون أقل ربحية من عميل يدفع EGP 12,000.

9. Legal, Tax & Regulatory Framework
Critical pre-launch requirement
بما إن الشركة هتشتغل في مصر وعلى عملاء دوليين، لازم نفصل بين تشغيل الشركة تقنيًا وبين حقها القانوني في تقديم كل خدمة.
9.1 مصر: مزاولة المحاسبة والمراجعة
قانون المحاسبة والمراجعة رقم 133 لسنة 1951 ما زال مدرجًا كسارٍ لدى وزارة المالية المصرية. وتنص المادة الأولى على قيد من يزاول المهنة في السجل العام، مع تنظيم مزاولتها بالصفة الشخصية ومنع الممارسة باسم شخص معنوي أو مكتب محاسبة ومراجعة. 
Arab Republic of Egypt+1


وده يخلق سؤالًا قانونيًا جوهريًا بالنسبة لشركتك:

هل تقديم Bookkeeping وGL Processing وFinancial Reporting كخدمة Outsourcing بواسطة كيان تجاري يعمل بالـ AI يقع ضمن الممارسة المنظمة للمهنة، أم يمكن تقديم بعض هذه الأنشطة بوصفها خدمات تشغيل ومعالجة بيانات مالية؟

لازم تحصل على رأي قانوني مكتوب قبل تسويق الخدمات المحاسبية أو توقيع أول عقد.

الرأي القانوني يجب أن يحدد:
- الشكل القانوني المناسب للشركة.
- الأنشطة التي يسمح للشركة تقديمها.
- الأنشطة التي تتطلب محاسبًا مقيدًا أو متخصصًا مرخصًا.
- طبيعة العقود والفواتير التي ستصدرها الشركة.
- حدود إعداد القوائم والتقارير والقيود المحاسبية.
- هل يجوز استخدام اسم الوكالة التجارية في تقديم الخدمات المقترحة؟
لا تفترض أن مجرد وجود AI أو عدم تقديم Audit يحل جميع مسائل الترخيص.
9.2 حماية البيانات الشخصية في مصر
قانون حماية البيانات الشخصية رقم 151 لسنة 2020 ولائحته التنفيذية بقرار 816 لسنة 2025 أصبحا من المتطلبات المهمة لتشغيل نموذج شركتك.

وزارة الاتصالات أشارت إلى انتهاء فترة توفيق الأوضاع في 1 نوفمبر 2026، أي أنها انتهت بالفعل اعتبارًا من تاريخ إعداد هذه الوثيقة، 9 ديسمبر 2026. 
Ministry of Communications+1


لازم تقييم وضع الشركة قبل معالجة بيانات العملاء، خصوصًا:
- بيانات الموظفين والمرتبات.
- بيانات الموردين والعملاء.
- البيانات البنكية.
- بيانات التعريف الشخصية الموجودة على الفواتير.
- تخزين المعلومات خارج مصر.
- الاستعانة بمزودي AI وخدمات سحابية.
ويجب تحديد متطلبات التسجيل والتراخيص والتصاريح ومسؤول حماية البيانات ونقل البيانات عبر الحدود حسب طبيعة المعالجة الفعلية. بعض حالات النقل الخارجي تستلزم تصاريح وموافقات محددة وفق اللائحة. 
English+1

9.3 الفاتورة الإلكترونية والضرائب المصرية
مصلحة الضرائب المصرية توضح إلزام جميع الممولين بالانضمام إلى منظومة الفاتورة الإلكترونية للمعاملات بين الشركات، أما الإيصال الإلكتروني للمعاملات مع المستهلك النهائي فيرتبط بقرارات الإلزام الخاصة بالممول. 
مصلحة الضرائب المصرية+1


أما الخدمات المصدرة، فتوجد تعليمات مصلحة الضرائب رقم 45 لسنة 2025 التي توضح المعاملة الضريبية للخدمات المصدرة. وقد تكون الخدمة المقدمة عن بُعد لشركة غير مقيمة مؤهلة للضريبة بسعر صفر في حالة استيفاء الشروط، ومنها طبيعة الخدمة والمستفيد والأدلة التعاقدية وإثبات السداد. لا تعتبر كل فاتورة أجنبية تصدير خدمة مؤهلًا تلقائيًا. 
eta.gov.eg+1


كذلك، معدل ضريبة الدخل على أرباح الشركات في مصر يبلغ 22.5% وفق مراجعة PwC المنشورة في أغسطس 2026، مع ضرورة مراجعة المعاملة حسب نوع الكيان والظروف الضريبية. 
Taxes on corporate income

9.4 الأسواق الدولية
كل سوق له التزاماته الخاصة.

على سبيل المثال، عند معالجة بيانات شخصية تخص أشخاصًا في الاتحاد الأوروبي، فإن المادة 28 من GDPR تتطلب اتفاقية معالجة بيانات بين Controller وProcessor، وتحدد التزامات المعالج والـ Sub-processors. 
EUR-Lex


لا تقدم خدمات الضرائب المحلية أو الرواتب أو الإقرارات النظامية في دولة أجنبية قبل تحديد المتطلبات المهنية والتنظيمية فيها.

التوصية: ابدأ بتقديم خدمات المعالجة المحاسبية والإدارة المالية ضمن حدود قانونية محددة، ثم أضف الخدمات المنظمة من خلال ترتيبات مهنية مناسبة بعد مراجعتها قانونيًا.

10. Risk Register & Mitigation Plan
دي المخاطر الأساسية التي يمكن أن توقف الشركة أو تؤثر في سمعتها.
Risk    Severity        Required Control
Licensing / Professional Restrictions   Critical        Legal Opinion قبل الإطلاق
Client Data Leakage     Critical        Tenant Isolation + Encryption
Unauthorized Payments   Critical        منع صلاحية الدفع المستقل
Incorrect Accounting Treatment  High    Independent QA + Accounting Policies
AI Hallucinations       High    Source Evidence + Validation
Prompt Injection        High    Untrusted Input Isolation
Cross-Border Data Violations    Critical        Data Transfer Assessment
Client Document Delays  Medium  Client Input SLA
Agent or API Failure    High    Retry Limits + Fallback
Pricing Below Actual Cost       High    Customer-Level Cost Monitoring
Founder Bottleneck      High    Delegation + Escalation Policy
Customer Concentration  Medium  Diversified Client Portfolio
Scope Creep     High    Contract Scope and Volume Limits
Currency & Collection Risk      Medium  Advance Billing + Currency Policy

10.1 أهم الضوابط التي يجب تطبيقها
Financial Controls

لا يستطيع Agent تحويل أموال أو تعديل بيانات بنكية حساسة دون موافقة بشرية مناسبة.

Accounting Controls

كل قيد يجب أن يرتبط بمصدر وسبب ومستند أو دليل مناسب.

AI Controls

كل مخرجات AI المهمة تمر عبر قواعد Validation مستقلة عن النموذج الذي أنشأها.

Security Controls

لا تستخدم تسجيل دخول العميل الشخصي أو بياناته السرية داخل Prompts بصورة غير منضبطة. استخدم تكاملات وصلاحيات مخصصة، ويفضل الوصول للقراءة فقط في البداية.

Business Continuity

لو OpenAI API أو n8n أو نظام محاسبي توقف، يجب أن تتحول العمليات إلى حالة Blocked أو Queued، لا أن تعتبر Completed.

11. Go-To-Market Strategy
الآن نحدد كيف سنحصل على أول عميل يدفع للشركة.
11.1 Initial Target
أقترح إطلاقًا تجريبيًا يتكون من:
2
Egyptian Clients

عميلان تجريبيان بمقابل مادي.


1
International Client

عميل تجريبي من سوق دولي واحد.



ده يساعد في اختبار اختلاف اللغة والعملة والأنظمة المحاسبية ومستندات العملاء.
11.2 Customer Acquisition Channels
القناة  الوظيفة
LinkedIn        الوصول إلى أصحاب الشركات والمديرين الماليين
Cold Email      التواصل الموجه مع العملاء المحتملين
Business Website        عرض الخدمات واستقبال الطلبات
Referral Partnerships   شراكات مع مستشارين ومزودي ERP
Accounting Software Partners    الوصول إلى مستخدمي أنظمة المحاسبة
Industry Communities    بناء الثقة والوصول إلى قطاعات محددة

11.3 Sales Funnel
100 Target Companies


30 Qualified Prospects


15 Discovery Opportunities


8 Proposals


3
New Paying Clients

ده Funnel افتراضي للتخطيط، وليس توقع تحويل مضمونًا.
11.4 Marketing Strategy
أقترح 4 أنواع محتوى:
1. Financial Education: أخطاء التسويات والإقفالات وإدارة السيولة.
2. Business Insights: تحليلات الأداء والربحية والتكاليف.
3. Automation Demonstrations: توضيح كيف تتحول العمليات اليدوية إلى Workflows آلية.
4. Case Studies: نتائج مشاريع تجريبية بعد إخفاء بيانات العميل والحصول على موافقته.
لا تبدأ بإعلانات ضخمة قبل التحقق من Conversion Rate وتكلفة اكتساب العميل.

12. First 90 Days Launch Plan
خطة تأسيس مقترحة، لا تعني تشغيل الشركة كاملة قبل إتمام المتطلبات القانونية والتقنية.
1. Days 1–15 | Commercial & Legal Validation
   - تحديد الشكل القانوني ونطاق الخدمات المسموح بها.
   - مراجعة حماية البيانات.
   - إجراء 10–15 مقابلة مع عملاء محتملين.
   - اختبار الأسعار والباقات.
   - اختيار أول سوق دولي.
   - تحديد نظام المحاسبة المستهدف.
2. Days 16–30 | Operating Design
   - تحويل الباقات إلى SOPs.
   - تحديد Transaction Counter.
   - كتابة Agent Specifications الأساسية.
   - بناء Authority Matrix.
   - بناء Client Onboarding Process.
   - تحديد قاعدة البيانات والفصل بين العملاء.
3. Days 31–50 | Technical MVP
   - بناء AI Company Operating System الأساسي.
   - تشغيل Chief of Staff.
   - تشغيل Commercial Agents.
   - تشغيل Finance Operations Agents.
   - بناء Approval & Exception Management.
   - إعداد Founder Dashboard.
4. Days 51–70 | Internal Testing
   - اختبار المستندات.
   - اختبار المعالجة المحاسبية.
   - اختبار التسويات.
   - اختبار Month-End Closing.
   - اختبار فشل الأدوات.
   - اختبار العزل والأمان.
   - مقارنة مخرجات AI مع نتائج مراجعة مستقلة.
5. Days 71–90 | Paid Pilot
   - استقبال عملاء تجريبيين بموجب عقود واضحة.
   - تشغيل الخدمة بنطاق محدود.
   - مراجعة كافة المخرجات المهمة.
   - قياس تكلفة كل عميل.
   - قياس زمن التنفيذ والدقة.
   - تحديث الأسعار والإجراءات.
   - اتخاذ قرار التوسع أو إعادة التصميم.

12.1 Go / No-Go Criteria
لا نعتبر الـ MVP جاهزًا للبيع المستمر إلا بعد تحقق التالي:
شرط الإطلاق     معيار النجاح
Legal Readiness تحديد قانونية الخدمات وهيكل تقديمها
Data Protection استيفاء المتطلبات المطبقة قبل المعالجة
Client Isolation        اجتياز اختبارات عدم تسرب البيانات
Accounting Testing      اجتياز الحالات المحاسبية الاختبارية
Reconciliation  إمكانية تتبع الفروق إلى مصادرها
Approval System منع العمليات غير المعتمدة
Reporting       اتساق التقارير مع ميزان المراجعة
Cost Measurement        معرفة التكلفة الفعلية لكل عميل
Service Delivery        تنفيذ دورة شهرية كاملة
Commercial Validation   الحصول على عملاء مستعدين للدفع


13. KPI Dashboard for the Founder
دي المؤشرات اللي ستتابعها يوميًا وشهريًا.
Founder KPI Dashboard Specification
Metric  المعنى  التكرار
MRR     الإيراد الشهري المتكرر  شهري
Gross Margin    هامش الربح الإجمالي     شهري
Client Acquisition Cost تكلفة اكتساب العميل     شهري
Client Retention        الاحتفاظ بالعملاء       شهري
On-Time Delivery        التسليم في الموعد       أسبوعي
Rework Rate     إعادة تنفيذ العمل       أسبوعي
Cost per Transaction    تكلفة المعاملة  أسبوعي
Agent Failure Rate      معدل فشل المهام يومي
Unresolved Exceptions   الاستثناءات المفتوحة    يومي
Pending Approvals       الموافقات المطلوبة منك  يومي
Client Profitability    ربحية كل عميل   شهري


لازم الـ Dashboard يعرض الأرقام الفعلية من قاعدة البيانات، وليس أرقامًا يكتبها الـ Agents عن أدائهم دون تحقق.

14. القرارات التي نعتمدها في الإصدار الأول
البند   القرار
Company Model   AI-Powered Finance Outsourcing
Human Workforce Founder Only
AI Workforce    Hierarchical Multi-Agent Organization
Target Markets  Egypt + International
Target Clients  SMEs across multiple sectors
Initial Focus   Services, Agencies, IT, Trading
Core Services   Bookkeeping, AP, AR, GL, Reconciliation, Reporting
Advanced Services       FP&A, Treasury, Payroll, Tax Support
Pricing Flexible Subscription + Setup + Add-ons
Billing Monthly Advance Payment
Initial Pilot   2 Egypt + 1 International Client
Initial Human Approvals Founder and authorized client representatives
Technology      OpenAI API + Agent Framework + Workflow Engine + Central Database
Quality Policy  Independent Validation and Traceable Evidence
Expansion       Based on profitability and proven operational capacity

15. الخلاصة التجارية
الـ MVP المقترح مش برنامج محاسبي جديد، ومش مكتب محاسبة تقليدي بيستخدم ChatGPT.

هو شركة بتقدم خدمات مالية مستمرة للعملاء، وكل دورة العمل فيها مصممة بحيث تتوزع على موظفين افتراضيين متخصصين، بإدارة مركزية ومراجعة مستقلة.

المكسب الحقيقي هيكون في تحويل دورة المحاسبة إلى منتج خدمي متكرر، له سعر وتكلفة ومخرجات ومعايير جودة.

الهدف الأول مش 100 عميل. الهدف الأول هو 3 عملاء يدفعوا، وتقدر تدير عملياتهم من البداية للنهاية، مع إثبات الجودة والربحية والالتزام القانوني.

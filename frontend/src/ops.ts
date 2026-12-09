/* ==========================================================================
   طبقة التشغيل — من وثيقة SERVICE DELIVERY BLUEPRINT (SDB-001).
   بتوصف إزاي الخدمة بتتعمل وتتسلّم، مش تنفيذ فعلي. كل الـruns هنا أمثلة.
   ========================================================================== */

export type WfId = 'WF-00' | 'WF-01' | 'WF-02' | 'WF-03' | 'WF-04' | 'WF-05' | 'WF-06' | 'WF-07' | 'WF-08' | 'WF-09';

export type Run = { client: string; stage: number; state: string; task: string; note?: string };

export type Wf = {
  id: WfId;
  en: string;
  ar: string;
  service: string;
  owner: string;
  supervisor?: string;
  exec: string[];
  review: string[];
  phase: 1 | 2 | 3;
  objective: string;
  run?: Run;
};

/* 1.3 — سلسلة المراحل الثابتة */
export const STAGES = [
  { en: 'Trigger', ar: 'التحفيز' },
  { en: 'Intake', ar: 'الاستلام' },
  { en: 'Validation', ar: 'التحقق' },
  { en: 'Processing', ar: 'المعالجة' },
  { en: 'Review', ar: 'المراجعة' },
  { en: 'Approval', ar: 'الاعتماد' },
  { en: 'Delivery', ar: 'التسليم' },
  { en: 'Archiving', ar: 'الأرشفة' },
];

/* 1.3 — 12 حالة لدورة العمل (مختلفة عن حالات المهام) */
export const WF_STATES = [
  { en: 'Created', ar: 'منشأة' },
  { en: 'Awaiting Input', ar: 'بانتظار مدخلات' },
  { en: 'Input Validation', ar: 'تحقق من المدخلات' },
  { en: 'Ready for Processing', ar: 'جاهزة للمعالجة' },
  { en: 'In Progress', ar: 'قيد التنفيذ' },
  { en: 'Under Review', ar: 'قيد المراجعة' },
  { en: 'Awaiting Approval', ar: 'بانتظار الاعتماد' },
  { en: 'Blocked', ar: 'معلّقة' },
  { en: 'Rejected', ar: 'مرفوضة' },
  { en: 'Completed', ar: 'مكتملة' },
  { en: 'Delivered', ar: 'مُسلَّمة' },
  { en: 'Archived', ar: 'مؤرشفة' },
];

export const WORKFLOWS: Wf[] = [
  {
    id: 'WF-00', en: 'Client Data Intake', ar: 'استلام وتهيئة بيانات العميل', service: 'Onboarding',
    owner: 'FO-02 Finance Workflow Manager', exec: ['FO-04', 'FO-05', 'FO-06', 'FO-03', 'TA-06'], review: ['RC-02', 'RC-08'], phase: 1,
    objective: 'تجميع مستندات التأسيس، واستخراج دليل الحسابات والأرصدة الافتتاحية والسياسات، وبناء Client Accounting Profile قبل أي تشغيل.',
    run: { client: 'CL-05', stage: 5, state: 'Awaiting Approval', task: 'TR-2026-0152', note: 'بانتظار اعتماد العميل لدليل الحسابات' },
  },
  {
    id: 'WF-01', en: 'Bookkeeping & Transaction Processing', ar: 'القيود ومعالجة المعاملات', service: 'FIN-01',
    owner: 'FO-02 Finance Workflow Manager', exec: ['FO-04', 'FO-05', 'FO-06', 'FO-19'], review: ['RC-02', 'RC-05'], phase: 1,
    objective: 'تحويل المستندات المالية إلى معاملات محاسبية مصنّفة وموثّقة، من الاستلام للترحيل المعتمد.',
    run: { client: 'CL-01', stage: 5, state: 'Awaiting Approval', task: 'TR-2026-0148', note: 'القيد جاهز ومتوازن، والترحيل مستني اعتماد العميل' },
  },
  {
    id: 'WF-02', en: 'Accounts Payable', ar: 'الحسابات الدائنة (الموردين)', service: 'FIN-02',
    owner: 'FO-07 AP Manager Agent', exec: ['FO-08', 'FO-09', 'FO-10', 'FO-11'], review: ['RC-02', 'RC-03'], phase: 1,
    objective: 'تسجيل فواتير الموردين، ومنع التكرار، ومطابقة أمر الشراء، وتقادم الأرصدة، ومقترح الدفع.',
    run: { client: 'CL-02', stage: 4, state: 'Under Review', task: 'TR-2026-0150', note: 'مراجعة مستقلة قبل مقترح الدفع' },
  },
  {
    id: 'WF-03', en: 'Accounts Receivable & Revenue', ar: 'الحسابات المدينة والإيرادات', service: 'FIN-03',
    owner: 'FO-12 AR Manager Agent', exec: ['FO-13', 'FO-14', 'FO-15', 'FO-16', 'FO-17'], review: ['RC-02', 'RC-03'], phase: 1,
    objective: 'إعداد فواتير العملاء، وتطبيق التحصيلات، ومطابقة أرصدة العملاء، ومتابعة التحصيل.',
    run: { client: 'CL-04', stage: 3, state: 'In Progress', task: 'TR-2026-0153', note: 'تطبيق تحصيلات على 290 معاملة' },
  },
  {
    id: 'WF-04', en: 'Bank Reconciliation', ar: 'التسوية البنكية', service: 'FIN-04',
    owner: 'FO-20 Bank Reconciliation Agent', supervisor: 'FO-18 GL Manager', exec: ['FO-20'], review: ['RC-03', 'RC-05'], phase: 1,
    objective: 'مطابقة كشوف البنك مع الدفاتر وتحديد البنود غير المتطابقة والمكرّرة والناقصة وغير المعتادة.',
    run: { client: 'CL-06', stage: 6, state: 'Delivered', task: 'TR-2026-0141', note: 'اتسلّمت مع فرقين موضّحين' },
  },
  {
    id: 'WF-05', en: 'General Ledger & Period-End Adjustments', ar: 'الأستاذ العام وتسويات نهاية الفترة', service: 'FIN-05',
    owner: 'FO-18 GL Manager Agent', exec: ['FO-19', 'FO-21', 'FO-22', 'FO-23', 'FO-25'], review: ['RC-02', 'RC-04'], phase: 2,
    objective: 'الاستحقاقات والمقدّمة، والأصول الثابتة، والتسويات بين الشركات، وميزان المراجعة المعدّل.',
  },
  {
    id: 'WF-06', en: 'Month-End & Year-End Closing', ar: 'الإقفال الشهري والسنوي', service: 'FIN-06',
    owner: 'FO-24 Month-End Closing Agent', supervisor: 'FO-18 GL Manager', exec: ['FO-24', 'FO-02'], review: ['RC-02', 'RC-04', 'RC-05'], phase: 2,
    objective: 'تنسيق كل أنشطة الإقفال الشهري أو السنوي وتسلسلها حتى حزمة الإقفال.',
  },
  {
    id: 'WF-07', en: 'Financial Statements & Management Reporting', ar: 'القوائم المالية والتقارير الإدارية', service: 'FIN-07 / FIN-08',
    owner: 'FO-35 Management Reporting Agent', supervisor: 'FO-30 FP&A Manager', exec: ['FO-25', 'FO-29', 'FO-33', 'FO-34'], review: ['RC-04'], phase: 2,
    objective: 'تحويل ميزان المراجعة المعدّل إلى قوائم مالية وتقارير إدارية مصنّفة بحسب حالة اعتمادها.',
  },
  {
    id: 'WF-08', en: 'Financial Planning & Analysis', ar: 'التخطيط والتحليل المالي', service: 'FIN-10',
    owner: 'FO-30 FP&A Manager Agent', exec: ['FO-31', 'FO-32', 'FO-33', 'FO-34', 'FO-35'], review: ['RC-04'], phase: 3,
    objective: 'الموازنة والتوقعات وتحليل الانحرافات وربحية العملاء، بافتراضات معتمدة من العميل.',
  },
  {
    id: 'WF-09', en: 'Treasury & Cash Management', ar: 'الخزينة وإدارة النقدية', service: 'FIN-09',
    owner: 'FO-26 Treasury Manager Agent', exec: ['FO-27', 'FO-28', 'FO-29'], review: ['RC-04', 'RC-05'], phase: 3,
    objective: 'المركز النقدي، وتوقع التدفقات، وتحليل السيولة — قراءة وتخطيط، مش تنفيذ مدفوعات.',
  },
];

/* 1.4 — سجل المهمة القياسي (18 حقل) */
export const TASK_RECORD: { en: string; ar: string; value: string; note?: string }[] = [
  { en: 'Task ID', ar: 'رقم المهمة', value: 'TR-2026-0148' },
  { en: 'Client ID', ar: 'العميل', value: 'CL-01 — النيل للتجارة والتوزيع' },
  { en: 'Engagement ID', ar: 'التعاقد', value: 'ENG-2026-004' },
  { en: 'Workflow ID', ar: 'دورة العمل', value: 'WF-01 — القيود ومعالجة المعاملات' },
  { en: 'Reporting Period', ar: 'الفترة', value: 'نوفمبر 2026' },
  { en: 'Responsible Agent', ar: 'الوكيل المسؤول', value: 'FO-19 Journal Entry Agent' },
  { en: 'Supervising Manager', ar: 'المدير المشرف', value: 'FO-18 GL Manager' },
  { en: 'Task Priority', ar: 'الأولوية', value: 'عالية' },
  { en: 'Creation Date', ar: 'تاريخ الإنشاء', value: '1 ديسمبر 2026' },
  { en: 'Due Date', ar: 'تاريخ الاستحقاق', value: '5 ديسمبر 2026 (يوم العمل الخامس)' },
  { en: 'Source Document IDs', ar: 'مستندات المصدر', value: 'DOC-3321, DOC-3322, DOC-3327, DOC-3330' },
  { en: 'Required Inputs', ar: 'المدخلات المطلوبة', value: '4 فواتير + كشف بنكي + دليل حسابات العميل' },
  { en: 'Processing Status', ar: 'حالة المعالجة', value: 'مكتملة' },
  { en: 'Validation Status', ar: 'حالة التحقق', value: 'تم — القيد متوازن ومطابق للمستندات' },
  { en: 'Approval Status', ar: 'حالة الاعتماد', value: 'بانتظار اعتماد العميل', note: 'الاعتماد مش بيد الوكيل' },
  { en: 'Final Output', ar: 'المخرج النهائي', value: 'JE-2026-1187 (مسوّدة قيد)' },
  { en: 'Exception Reference', ar: 'مرجع الاستثناء', value: 'EXC-2026-031 — فرق 240 جنيه في سطر بنكي' },
  { en: 'Audit Trail', ar: 'سجل التتبع', value: '7 أحداث مسجّلة من الاستلام للاعتماد' },
];

/* 3.4 Stage F — الحالات الخمس للترحيل */
export const POSTING_STATES = [
  { en: 'Prepared', ar: 'مُعدّ', by: 'FO-19', done: true },
  { en: 'Reviewed', ar: 'مُراجَع', by: 'RC-02 (مراجعة مستقلة)', done: true },
  { en: 'Approved', ar: 'معتمد', by: 'ممثل العميل المعتمد', done: false },
  { en: 'Posted', ar: 'مُرحَّل', by: 'نظام العميل المحاسبي', done: false },
  { en: 'Rejected', ar: 'مرفوض', by: '—', done: false },
];

/* 14.2 — بوابات المراجعة الإلزامية */
export const GATES = [
  { n: 1, en: 'Input Validation', ar: 'تحقق المدخلات', desc: 'المستندات والبيانات المطلوبة كاملة.' },
  { n: 2, en: 'Accounting Validation', ar: 'تحقق محاسبي', desc: 'النتيجة المحاسبية تتبع سياسات موثقة ومدعومة بدليل.' },
  { n: 3, en: 'Calculation Validation', ar: 'تحقق الحساب', desc: 'مراجعة الحسابات المؤثرة وأرصدة الحسابات.' },
  { n: 4, en: 'Reconciliation Validation', ar: 'تحقق المطابقة', desc: 'الأرصدة متطابقة أو الفروق موضّحة.' },
  { n: 5, en: 'Reporting Validation', ar: 'تحقق التقارير', desc: 'الفترة والعملة والاتساق الداخلي والجداول المساندة.' },
  { n: 6, en: 'Release Validation', ar: 'تحقق الإفراج', desc: 'المخرج معتمد للمستلم المستهدف ومفيش قيد مانع.' },
];

export const DELIVERY_STATUSES = ['Draft', 'Internally Reviewed', 'Approved for Delivery', 'Delivered', 'Delivered with Disclosed Exceptions', 'On Hold'];
export const DELIVERY_STATUSES_AR = ['مسوّدة', 'مراجعة داخلية', 'معتمد للتسليم', 'مُسلّم', 'مُسلّم مع استثناءات موضّحة', 'موقوف'];

export const REVIEW_TRIGGERS = [
  'قيود يدوية',
  'تقديرات جوهرية',
  'معاملات غير معتادة',
  'تغيير بيانات مورد أو بنك',
  'بنود بنكية غير متطابقة وجوهرية',
  'اعتراف إيراد غير معتاد',
  'شطب كبير لعميل أو مورد',
  'فروق بين الشركات',
  'تعديل فترات سابقة',
  'أي بند معلّم كنشاط مشتبه فيه',
];

/* 16 — عدّ المعاملات */
export const FPU_EXAMPLES = [
  'فاتورة مورد واحدة',
  'فاتورة بيع واحدة',
  'معاملة مصروف واحدة',
  'تحصيل من عميل',
  'سجل دفع لمورد',
  'قيد يومية مستقل',
];

export const COMPLEXITY = [
  'أكتر من كيان قانوني',
  'أكتر من عملة',
  'أكتر من فرع',
  'عدد كبير من الحسابات البنكية',
  'تعقيد المخزون',
  'نسبة استثناءات عالية',
  'سجلات تاريخية ضعيفة الجودة',
  'تكامل يدوي مع الأنظمة',
  'اعتراف إيراد معقّد',
  'متطلبات تقارير موسّعة',
];

export const PHASES: { n: number; ar: string; items: string[] }[] = [
  { n: 1, ar: 'المحاسبة الأساسية', items: ['WF-00 استلام البيانات', 'WF-01 القيود', 'WF-02 الدائنة', 'WF-03 المدينة', 'WF-04 التسوية البنكية', 'GL أساسي'] },
  { n: 2, ar: 'الإقفال والتقارير', items: ['WF-05 الأستاذ والتسويات', 'WF-06 الإقفال', 'WF-07 القوائم والتقارير'] },
  { n: 3, ar: 'العمليات المالية المتقدمة', items: ['WF-08 التخطيط والتحليل', 'WF-09 الخزينة'] },
  { n: 4, ar: 'خدمات متخصصة (محتاجة مواصفات منفصلة)', items: ['Payroll', 'Tax Support', 'Cost Accounting', 'Inventory', 'Intercompany Consolidation', 'Multi-Entity Reporting', 'Advanced Budgeting', 'Project & Contract Accounting'] },
];

/* العميل: إعداد محاسبي مستقل لكل عميل (WF-00) */
export type ClientConfig = {
  id: string;
  framework: string;
  currency: string;
  period: string;
  coa: string;
  coaAccounts: number;
  policies: string[];
  status: 'جاهز' | 'قيد الإعداد';
};

export const CLIENT_CONFIGS: ClientConfig[] = [
  { id: 'CL-01', framework: 'IFRS (مبسّط)', currency: 'EGP', period: 'نوفمبر 2026', coa: 'دليل حسابات التوزيع — نسخة العميل', coaAccounts: 142, policies: ['إيراد على الاستحقاق', 'مخزون FIFO', 'إهلاك خطي'], status: 'جاهز' },
  { id: 'CL-02', framework: 'IFRS (مبسّط)', currency: 'EGP', period: 'نوفمبر 2026', coa: 'دليل حسابات الوكالة', coaAccounts: 96, policies: ['إيراد على الاستحقاق', 'عقود مشاريع'], status: 'جاهز' },
  { id: 'CL-03', framework: 'EAS', currency: 'EGP', period: 'نوفمبر 2026', coa: 'دليل حسابات التوريدات', coaAccounts: 118, policies: ['مخزون متوسط مرجّح', 'خصومات موردين'], status: 'جاهز' },
  { id: 'CL-04', framework: 'IFRS', currency: 'EGP', period: 'نوفمبر 2026', coa: 'دليل حسابات التجارة الإلكترونية', coaAccounts: 134, policies: ['إيراد عند التسليم', 'مرتجعات', 'بوابات دفع'], status: 'جاهز' },
  { id: 'CL-05', framework: 'EAS', currency: 'EGP', period: 'نوفمبر 2026', coa: 'دليل حسابات البرمجيات', coaAccounts: 88, policies: ['إيراد اشتراكات', 'رسملة تطوير'], status: 'جاهز' },
  { id: 'CL-06', framework: 'IFRS', currency: 'USD', period: 'November 2026', coa: 'Consulting CoA — client copy', coaAccounts: 104, policies: ['Revenue accrual', 'Multi-currency'], status: 'جاهز' },
  { id: 'CL-07', framework: 'IFRS', currency: 'USD', period: 'November 2026', coa: 'Agency CoA — client copy', coaAccounts: 121, policies: ['Revenue accrual', 'WIP by project'], status: 'قيد الإعداد' },
];

/* القرارات التصميمية الثلاثة (من نص صاحب المشروع في نهاية الوثيقة) */
export const PRINCIPLES = [
  {
    n: 1,
    ar: 'المعالجة المحاسبية مش اعتماد محاسبي',
    desc: 'الوكيل يعدّ القيد، ويتأكد إنه متوازن، ويراجع المستندات — لكن الترحيل والاعتماد بيخضعوا لصلاحيات العميل وسياسة التفويض.',
  },
  {
    n: 2,
    ar: 'كل عميل له إعداد محاسبي مستقل',
    desc: 'نفس وكيل الأستاذ العام ممكن يشتغل لأكتر من عميل، لكن ممنوع دليل حسابات أو سياسة أو بيانات عميل تنتقل لسياق عميل تاني.',
  },
  {
    n: 3,
    ar: 'الاختبار قبل التشغيل على بيانات حقيقية',
    desc: 'نبدأ بالـworkflows الأساسية ونتستها على بيانات افتراضية واقعية، والتفعيل على بيانات عملاء بعد استكمال المتطلبات القانونية والأمنية.',
  },
];

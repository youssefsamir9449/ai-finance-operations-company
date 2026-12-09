export type AuthorityLevel = 1 | 2 | 3 | 4;

export type Division = { id: string; ar: string; en: string; chief: string; roles: number; active: number };
export type Role = {
  id: string; ar: string; en: string; div: string; unit: string;
  reportsTo: string; auth: AuthorityLevel; active: boolean; agent: string | null;
};
export type Agent = {
  id: string; ar: string; roles: string[]; status: string;
  success: number; cost: number; tokens: number; failed: number; alerts: number;
};
export type TaskStatus = { id: string; ar: string; color: string };
export type Task = {
  id: string; title: string; role: string; status: string; prio: string; due: string;
  inputs: string[]; outputs: string[]; approval: string; note?: string;
};
export type Approval = {
  id: string; activity: string; level: AuthorityLevel;
  prep: string | null; review: string | null; reviewerActive: string | null;
  authority: string; who: string; amount: number | null; risk: string;
  evidence: string; status: string; decidedAt: string | null; exec: string;
  conflict: boolean; note?: string;
};
export type MemoryNote = { id: string; role: string; note: string; date: string };
export type Kpi = { id: string; ar: string; value: string; delta: string; sub: string };
export type DeptRow = { div: string; kpi: string; value: string; tasks: number; cost: number; dev: string; report: string };
export type Escalation = { id: string; kind: string; count: number; note: string };
export type FeedItem = { time: string; text: string; role: string };
export type Handoff = { id: string; from: string; to: string; what: string; task: string };
export type Phase1Row = { n: number; label: string; id: string };
export type AuthLevel = { n: number; ar: string; desc: string };
export type Rule = { n: number; ar: string; desc: string };

export const DIVISIONS: Division[] = [
 {
  "id": "exec",
  "ar": "المكتب التنفيذي",
  "en": "Executive Office",
  "chief": "EX-01",
  "roles": 4,
  "active": 1
 },
 {
  "id": "cg",
  "ar": "النمو التجاري",
  "en": "Commercial & Growth",
  "chief": "CG-01",
  "roles": 10,
  "active": 6
 },
 {
  "id": "cx",
  "ar": "تجربة العميل",
  "en": "Client Experience",
  "chief": "CX-01",
  "roles": 7,
  "active": 3
 },
 {
  "id": "fo",
  "ar": "العمليات المالية",
  "en": "Finance Operations",
  "chief": "FO-01",
  "roles": 38,
  "active": 8
 },
 {
  "id": "rc",
  "ar": "المخاطر والجودة والالتزام",
  "en": "Risk, Quality & Compliance",
  "chief": "RC-01",
  "roles": 8,
  "active": 1
 },
 {
  "id": "ta",
  "ar": "التقنية والذكاء الاصطناعي",
  "en": "Technology & AI",
  "chief": "TA-01",
  "roles": 10,
  "active": 1
 },
 {
  "id": "cs",
  "ar": "الخدمات المساندة",
  "en": "Corporate Services",
  "chief": "CS-01",
  "roles": 6,
  "active": 0
 }
];

export const ROLES: Role[] = [
 {
  "id": "EX-01",
  "ar": "مدير مكتب المؤسس",
  "en": "Chief of Staff Agent",
  "div": "exec",
  "unit": "الإدارة التنفيذية",
  "reportsTo": "المؤسس والمدير التنفيذي",
  "auth": 2,
  "active": true,
  "agent": "AG-01"
 },
 {
  "id": "EX-02",
  "ar": "الاستراتيجية وذكاء الأعمال",
  "en": "Strategy & Business Intelligence Agent",
  "div": "exec",
  "unit": "الإدارة التنفيذية",
  "reportsTo": "EX-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "EX-03",
  "ar": "أداء الأعمال",
  "en": "Business Performance Agent",
  "div": "exec",
  "unit": "الإدارة التنفيذية",
  "reportsTo": "EX-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "EX-04",
  "ar": "تحليل قرارات الإدارة",
  "en": "Executive Decision Analyst Agent",
  "div": "exec",
  "unit": "الإدارة التنفيذية",
  "reportsTo": "EX-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "CG-02",
  "ar": "ذكاء السوق",
  "en": "Market Intelligence Agent",
  "div": "cg",
  "unit": "فريق العمل التجاري",
  "reportsTo": "CG-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "CG-03",
  "ar": "ملف العميل المثالي",
  "en": "Ideal Customer Profile Agent",
  "div": "cg",
  "unit": "فريق العمل التجاري",
  "reportsTo": "CG-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "CG-04",
  "ar": "توليد العملاء المحتملين",
  "en": "Lead Generation Agent",
  "div": "cg",
  "unit": "فريق العمل التجاري",
  "reportsTo": "CG-01",
  "auth": 1,
  "active": true,
  "agent": "AG-02"
 },
 {
  "id": "CG-05",
  "ar": "تقييم العملاء المحتملين",
  "en": "Lead Qualification Agent",
  "div": "cg",
  "unit": "فريق العمل التجاري",
  "reportsTo": "CG-01",
  "auth": 1,
  "active": true,
  "agent": "AG-02"
 },
 {
  "id": "CG-06",
  "ar": "التواصل البيعي",
  "en": "Sales Engagement Agent",
  "div": "cg",
  "unit": "فريق العمل التجاري",
  "reportsTo": "CG-01",
  "auth": 2,
  "active": true,
  "agent": "AG-02"
 },
 {
  "id": "CG-07",
  "ar": "استكشاف احتياجات العميل",
  "en": "Sales Discovery Agent",
  "div": "cg",
  "unit": "فريق العمل التجاري",
  "reportsTo": "CG-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "CG-08",
  "ar": "العروض والتسعير",
  "en": "Proposal & Pricing Agent",
  "div": "cg",
  "unit": "فريق العمل التجاري",
  "reportsTo": "CG-01",
  "auth": 3,
  "active": true,
  "agent": "AG-02"
 },
 {
  "id": "CG-09",
  "ar": "التسويق والمحتوى",
  "en": "Marketing & Content Agent",
  "div": "cg",
  "unit": "فريق العمل التجاري",
  "reportsTo": "CG-01",
  "auth": 2,
  "active": false,
  "agent": null
 },
 {
  "id": "CG-10",
  "ar": "إدارة علاقات العملاء وعمليات الإيراد",
  "en": "CRM & Revenue Operations Agent",
  "div": "cg",
  "unit": "فريق العمل التجاري",
  "reportsTo": "CG-01",
  "auth": 2,
  "active": true,
  "agent": "AG-02"
 },
 {
  "id": "CX-02",
  "ar": "تأهيل العملاء الجدد",
  "en": "Client Onboarding Agent",
  "div": "cx",
  "unit": "فريق تجربة العميل",
  "reportsTo": "CX-03",
  "auth": 2,
  "active": true,
  "agent": "AG-03"
 },
 {
  "id": "CX-03",
  "ar": "إدارة حساب العميل",
  "en": "Client Account Manager Agent",
  "div": "cx",
  "unit": "فريق تجربة العميل",
  "reportsTo": "CX-01",
  "auth": 2,
  "active": true,
  "agent": "AG-03"
 },
 {
  "id": "CX-04",
  "ar": "التواصل مع العملاء",
  "en": "Client Communication Agent",
  "div": "cx",
  "unit": "فريق تجربة العميل",
  "reportsTo": "CX-03",
  "auth": 2,
  "active": false,
  "agent": null
 },
 {
  "id": "CX-05",
  "ar": "الدعم والتذاكر",
  "en": "Client Support & Ticketing Agent",
  "div": "cx",
  "unit": "فريق تجربة العميل",
  "reportsTo": "CX-03",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "CX-06",
  "ar": "متابعة اتفاقيات مستوى الخدمة",
  "en": "SLA Monitoring Agent",
  "div": "cx",
  "unit": "فريق تجربة العميل",
  "reportsTo": "CX-03",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "CX-07",
  "ar": "صحة العميل والاحتفاظ",
  "en": "Client Health & Retention Agent",
  "div": "cx",
  "unit": "فريق تجربة العميل",
  "reportsTo": "CX-03",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-04",
  "ar": "فهم المستندات",
  "en": "Document Intelligence Agent",
  "div": "fo",
  "unit": "وحدة معالجة المعاملات",
  "reportsTo": "FO-01",
  "auth": 1,
  "active": true,
  "agent": "AG-04"
 },
 {
  "id": "FO-05",
  "ar": "تصنيف المعاملات",
  "en": "Transaction Classification Agent",
  "div": "fo",
  "unit": "وحدة معالجة المعاملات",
  "reportsTo": "FO-01",
  "auth": 1,
  "active": true,
  "agent": "AG-04"
 },
 {
  "id": "FO-06",
  "ar": "استثناءات المعاملات",
  "en": "Transaction Exception Agent",
  "div": "fo",
  "unit": "وحدة معالجة المعاملات",
  "reportsTo": "FO-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-07",
  "ar": "مدير الحسابات الدائنة",
  "en": "AP Manager Agent",
  "div": "fo",
  "unit": "وحدة الحسابات الدائنة",
  "reportsTo": "FO-01",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-08",
  "ar": "معالجة فواتير الموردين",
  "en": "Supplier Invoice Processing Agent",
  "div": "fo",
  "unit": "وحدة الحسابات الدائنة",
  "reportsTo": "FO-07",
  "auth": 1,
  "active": true,
  "agent": "AG-04"
 },
 {
  "id": "FO-09",
  "ar": "مطابقة أوامر الشراء",
  "en": "Purchase Order Matching Agent",
  "div": "fo",
  "unit": "وحدة الحسابات الدائنة",
  "reportsTo": "FO-07",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-10",
  "ar": "تسوية حسابات الموردين",
  "en": "Vendor Reconciliation Agent",
  "div": "fo",
  "unit": "وحدة الحسابات الدائنة",
  "reportsTo": "FO-07",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-11",
  "ar": "أعمار الدائنة واقتراح الدفع",
  "en": "AP Aging & Payment Proposal Agent",
  "div": "fo",
  "unit": "وحدة الحسابات الدائنة",
  "reportsTo": "FO-07",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-12",
  "ar": "مدير الحسابات المدينة",
  "en": "AR Manager Agent",
  "div": "fo",
  "unit": "وحدة الحسابات المدينة والإيراد",
  "reportsTo": "FO-01",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-13",
  "ar": "فواتير العملاء",
  "en": "Customer Invoice Agent",
  "div": "fo",
  "unit": "وحدة الحسابات المدينة والإيراد",
  "reportsTo": "FO-12",
  "auth": 2,
  "active": true,
  "agent": "AG-04"
 },
 {
  "id": "FO-14",
  "ar": "تطبيق النقد ومطابقة التحصيل",
  "en": "Cash Application & Receipt Matching Agent",
  "div": "fo",
  "unit": "وحدة الحسابات المدينة والإيراد",
  "reportsTo": "FO-12",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-15",
  "ar": "تسوية حسابات العملاء",
  "en": "Customer Reconciliation Agent",
  "div": "fo",
  "unit": "وحدة الحسابات المدينة والإيراد",
  "reportsTo": "FO-12",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-16",
  "ar": "متابعة التحصيل",
  "en": "Collection Follow-up Agent",
  "div": "fo",
  "unit": "وحدة الحسابات المدينة والإيراد",
  "reportsTo": "FO-12",
  "auth": 2,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-17",
  "ar": "محاسبة الإيراد",
  "en": "Revenue Accounting Agent",
  "div": "fo",
  "unit": "وحدة الحسابات المدينة والإيراد",
  "reportsTo": "FO-12",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-18",
  "ar": "مدير الأستاذ العام",
  "en": "GL Manager Agent",
  "div": "fo",
  "unit": "وحدة الأستاذ العام والإقفال",
  "reportsTo": "FO-01",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-19",
  "ar": "قيود اليومية",
  "en": "Journal Entry Agent",
  "div": "fo",
  "unit": "وحدة الأستاذ العام والإقفال",
  "reportsTo": "FO-18",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-20",
  "ar": "تسوية البنك",
  "en": "Bank Reconciliation Agent",
  "div": "fo",
  "unit": "وحدة الأستاذ العام والإقفال",
  "reportsTo": "FO-18",
  "auth": 1,
  "active": true,
  "agent": "AG-04"
 },
 {
  "id": "FO-21",
  "ar": "المستحقات والمصروفات المقدمة",
  "en": "Accruals & Prepayments Agent",
  "div": "fo",
  "unit": "وحدة الأستاذ العام والإقفال",
  "reportsTo": "FO-18",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-22",
  "ar": "الأصول الثابتة",
  "en": "Fixed Assets Agent",
  "div": "fo",
  "unit": "وحدة الأستاذ العام والإقفال",
  "reportsTo": "FO-18",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-23",
  "ar": "التسوية بين الشركات",
  "en": "Intercompany Reconciliation Agent",
  "div": "fo",
  "unit": "وحدة الأستاذ العام والإقفال",
  "reportsTo": "FO-18",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-24",
  "ar": "الإقفال الشهري والسنوي",
  "en": "Month-End & Year-End Closing Agent",
  "div": "fo",
  "unit": "وحدة الأستاذ العام والإقفال",
  "reportsTo": "FO-18",
  "auth": 3,
  "active": true,
  "agent": "AG-04"
 },
 {
  "id": "FO-25",
  "ar": "تحليل ميزان المراجعة",
  "en": "Trial Balance Analysis Agent",
  "div": "fo",
  "unit": "وحدة الأستاذ العام والإقفال",
  "reportsTo": "FO-18",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-26",
  "ar": "مدير الخزينة",
  "en": "Treasury Manager Agent",
  "div": "fo",
  "unit": "وحدة الخزينة وإدارة النقد",
  "reportsTo": "FO-01",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-27",
  "ar": "المركز النقدي",
  "en": "Cash Position Agent",
  "div": "fo",
  "unit": "وحدة الخزينة وإدارة النقد",
  "reportsTo": "FO-26",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-28",
  "ar": "توقع التدفق النقدي",
  "en": "Cash Flow Forecast Agent",
  "div": "fo",
  "unit": "وحدة الخزينة وإدارة النقد",
  "reportsTo": "FO-26",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-29",
  "ar": "تحليل السيولة",
  "en": "Liquidity Analysis Agent",
  "div": "fo",
  "unit": "وحدة الخزينة وإدارة النقد",
  "reportsTo": "FO-26",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-30",
  "ar": "مدير التخطيط والتحليل المالي",
  "en": "FP&A Manager Agent",
  "div": "fo",
  "unit": "وحدة التخطيط والتحليل المالي",
  "reportsTo": "FO-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-31",
  "ar": "الموازنات",
  "en": "Budgeting Agent",
  "div": "fo",
  "unit": "وحدة التخطيط والتحليل المالي",
  "reportsTo": "FO-30",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-32",
  "ar": "التوقعات المالية",
  "en": "Financial Forecasting Agent",
  "div": "fo",
  "unit": "وحدة التخطيط والتحليل المالي",
  "reportsTo": "FO-30",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-33",
  "ar": "تحليل الانحرافات",
  "en": "Variance Analysis Agent",
  "div": "fo",
  "unit": "وحدة التخطيط والتحليل المالي",
  "reportsTo": "FO-30",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-34",
  "ar": "تحليل الربحية",
  "en": "Profitability Analysis Agent",
  "div": "fo",
  "unit": "وحدة التخطيط والتحليل المالي",
  "reportsTo": "FO-30",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-35",
  "ar": "التقارير الإدارية",
  "en": "Management Reporting Agent",
  "div": "fo",
  "unit": "وحدة التخطيط والتحليل المالي",
  "reportsTo": "FO-30",
  "auth": 3,
  "active": true,
  "agent": "AG-04"
 },
 {
  "id": "FO-36",
  "ar": "معالجة الرواتب",
  "en": "Payroll Processing Agent",
  "div": "fo",
  "unit": "خدمات مالية متخصصة",
  "reportsTo": "FO-01",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-37",
  "ar": "محاسبة التكاليف",
  "en": "Cost Accounting Agent",
  "div": "fo",
  "unit": "خدمات مالية متخصصة",
  "reportsTo": "FO-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-38",
  "ar": "بحث وإعداد الضرائب",
  "en": "Tax Research & Preparation Agent",
  "div": "fo",
  "unit": "خدمات مالية متخصصة",
  "reportsTo": "FO-01",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "RC-02",
  "ar": "مراجع جودة المحاسبة",
  "en": "Accounting Quality Reviewer Agent",
  "div": "rc",
  "unit": "فريق المخاطر والجودة",
  "reportsTo": "RC-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "RC-03",
  "ar": "تدقيق التسويات",
  "en": "Reconciliation Audit Agent",
  "div": "rc",
  "unit": "فريق المخاطر والجودة",
  "reportsTo": "RC-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "RC-04",
  "ar": "مراجع التقارير المالية",
  "en": "Financial Reporting Reviewer Agent",
  "div": "rc",
  "unit": "فريق المخاطر والجودة",
  "reportsTo": "RC-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "RC-05",
  "ar": "اختبار الضوابط الداخلية",
  "en": "Internal Controls Testing Agent",
  "div": "rc",
  "unit": "فريق المخاطر والجودة",
  "reportsTo": "RC-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "RC-06",
  "ar": "كشف الاحتيال والشذوذ",
  "en": "Fraud & Anomaly Detection Agent",
  "div": "rc",
  "unit": "فريق المخاطر والجودة",
  "reportsTo": "RC-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "RC-07",
  "ar": "بحث الالتزام",
  "en": "Compliance Research Agent",
  "div": "rc",
  "unit": "فريق المخاطر والجودة",
  "reportsTo": "RC-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "RC-08",
  "ar": "الخصوصية وحماية البيانات",
  "en": "Privacy & Data Protection Agent",
  "div": "rc",
  "unit": "فريق المخاطر والجودة",
  "reportsTo": "RC-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "TA-02",
  "ar": "مدير القوى العاملة الذكية",
  "en": "AI Workforce Manager Agent",
  "div": "ta",
  "unit": "فريق التقنية والذكاء الاصطناعي",
  "reportsTo": "TA-01",
  "auth": 3,
  "active": true,
  "agent": "AG-06"
 },
 {
  "id": "TA-03",
  "ar": "تصميم الوكلاء",
  "en": "Agent Architecture & Design Agent",
  "div": "ta",
  "unit": "فريق التقنية والذكاء الاصطناعي",
  "reportsTo": "TA-02",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "TA-04",
  "ar": "تنسيق سير العمل",
  "en": "Workflow Orchestration Agent",
  "div": "ta",
  "unit": "فريق التقنية والذكاء الاصطناعي",
  "reportsTo": "TA-02",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "TA-05",
  "ar": "الأتمتة والتكامل",
  "en": "Automation & Integration Agent",
  "div": "ta",
  "unit": "فريق التقنية والذكاء الاصطناعي",
  "reportsTo": "TA-02",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "TA-06",
  "ar": "هندسة البيانات",
  "en": "Data Engineering Agent",
  "div": "ta",
  "unit": "فريق التقنية والذكاء الاصطناعي",
  "reportsTo": "TA-02",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "TA-07",
  "ar": "تقييم ومتابعة الوكلاء",
  "en": "AI Evaluation & Monitoring Agent",
  "div": "ta",
  "unit": "فريق التقنية والذكاء الاصطناعي",
  "reportsTo": "TA-02",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "TA-08",
  "ar": "الهوية والأمن السيبراني",
  "en": "Identity & Cybersecurity Agent",
  "div": "ta",
  "unit": "فريق التقنية والذكاء الاصطناعي",
  "reportsTo": "TA-02",
  "auth": 2,
  "active": false,
  "agent": null
 },
 {
  "id": "TA-09",
  "ar": "موثوقية البنية التحتية",
  "en": "Infrastructure Reliability Agent",
  "div": "ta",
  "unit": "فريق التقنية والذكاء الاصطناعي",
  "reportsTo": "TA-02",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "TA-10",
  "ar": "المعرفة والتوثيق",
  "en": "Knowledge & Documentation Agent",
  "div": "ta",
  "unit": "فريق التقنية والذكاء الاصطناعي",
  "reportsTo": "TA-02",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "CS-02",
  "ar": "المحاسبة الداخلية",
  "en": "Internal Accounting Agent",
  "div": "cs",
  "unit": "فريق الخدمات المساندة",
  "reportsTo": "CS-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "CS-03",
  "ar": "الفوترة وإدارة الإيراد",
  "en": "Billing & Revenue Administration Agent",
  "div": "cs",
  "unit": "فريق الخدمات المساندة",
  "reportsTo": "CS-01",
  "auth": 2,
  "active": false,
  "agent": null
 },
 {
  "id": "CS-04",
  "ar": "الموردين والمشتريات",
  "en": "Vendor & Procurement Agent",
  "div": "cs",
  "unit": "فريق الخدمات المساندة",
  "reportsTo": "CS-01",
  "auth": 2,
  "active": false,
  "agent": null
 },
 {
  "id": "CS-05",
  "ar": "الشؤون القانونية والعقود",
  "en": "Legal & Contract Administration Agent",
  "div": "cs",
  "unit": "فريق الخدمات المساندة",
  "reportsTo": "CS-01",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "CS-06",
  "ar": "التخطيط المالي الداخلي",
  "en": "Internal Financial Planning Agent",
  "div": "cs",
  "unit": "فريق الخدمات المساندة",
  "reportsTo": "CS-01",
  "auth": 1,
  "active": false,
  "agent": null
 },
 {
  "id": "CG-01",
  "ar": "مدير النمو التجاري",
  "en": "Chief Growth Officer Agent",
  "div": "cg",
  "unit": "قيادة قسم النمو التجاري",
  "reportsTo": "المؤسس والمدير التنفيذي",
  "auth": 3,
  "active": true,
  "agent": "AG-02"
 },
 {
  "id": "CX-01",
  "ar": "مدير تجربة العميل",
  "en": "Chief Client Experience Agent",
  "div": "cx",
  "unit": "قيادة قسم تجربة العميل",
  "reportsTo": "المؤسس والمدير التنفيذي",
  "auth": 2,
  "active": true,
  "agent": "AG-03"
 },
 {
  "id": "FO-01",
  "ar": "مدير العمليات المالية",
  "en": "Chief Finance Operations Agent",
  "div": "fo",
  "unit": "قيادة قسم العمليات المالية",
  "reportsTo": "المؤسس والمدير التنفيذي",
  "auth": 3,
  "active": true,
  "agent": "AG-04"
 },
 {
  "id": "FO-02",
  "ar": "مدير سير عمل المالية",
  "en": "Finance Workflow Manager Agent",
  "div": "fo",
  "unit": "إدارة سير عمل المالية",
  "reportsTo": "FO-01",
  "auth": 2,
  "active": false,
  "agent": null
 },
 {
  "id": "FO-03",
  "ar": "سياسات وإجراءات المحاسبة",
  "en": "Accounting Policy & Procedures Agent",
  "div": "fo",
  "unit": "سياسات وإجراءات المحاسبة",
  "reportsTo": "FO-01",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "RC-01",
  "ar": "مدير المخاطر والجودة",
  "en": "Chief Risk & Quality Agent",
  "div": "rc",
  "unit": "قيادة قسم المخاطر والجودة",
  "reportsTo": "المؤسس والمدير التنفيذي",
  "auth": 3,
  "active": true,
  "agent": "AG-05"
 },
 {
  "id": "TA-01",
  "ar": "مدير التقنية والذكاء الاصطناعي",
  "en": "Chief Technology & AI Agent",
  "div": "ta",
  "unit": "قيادة قسم التقنية والذكاء الاصطناعي",
  "reportsTo": "المؤسس والمدير التنفيذي",
  "auth": 3,
  "active": false,
  "agent": null
 },
 {
  "id": "CS-01",
  "ar": "مدير الخدمات المساندة",
  "en": "Chief Corporate Services Agent",
  "div": "cs",
  "unit": "قيادة قسم الخدمات المساندة",
  "reportsTo": "المؤسس والمدير التنفيذي",
  "auth": 3,
  "active": false,
  "agent": null
 }
];

export const AGENTS: Agent[] = [
 {
  "id": "AG-01",
  "ar": "وكيل مكتب المؤسس",
  "roles": [
   "EX-01"
  ],
  "status": "نشط",
  "success": 98,
  "cost": 1.4,
  "tokens": 96000,
  "failed": 0,
  "alerts": 0
 },
 {
  "id": "AG-02",
  "ar": "وكيل النمو التجاري",
  "roles": [
   "CG-01",
   "CG-04",
   "CG-05",
   "CG-06",
   "CG-08",
   "CG-10"
  ],
  "status": "نشط",
  "success": 94,
  "cost": 4.6,
  "tokens": 310000,
  "failed": 1,
  "alerts": 1
 },
 {
  "id": "AG-03",
  "ar": "وكيل تجربة العميل",
  "roles": [
   "CX-01",
   "CX-02",
   "CX-03"
  ],
  "status": "نشط",
  "success": 96,
  "cost": 2.3,
  "tokens": 155000,
  "failed": 0,
  "alerts": 0
 },
 {
  "id": "AG-04",
  "ar": "وكيل العمليات المالية",
  "roles": [
   "FO-01",
   "FO-04",
   "FO-05",
   "FO-08",
   "FO-13",
   "FO-20",
   "FO-24",
   "FO-35"
  ],
  "status": "نشط",
  "success": 91,
  "cost": 9.8,
  "tokens": 640000,
  "failed": 2,
  "alerts": 2
 },
 {
  "id": "AG-05",
  "ar": "وكيل المخاطر والجودة",
  "roles": [
   "RC-01"
  ],
  "status": "نشط",
  "success": 99,
  "cost": 1.9,
  "tokens": 120000,
  "failed": 0,
  "alerts": 1
 },
 {
  "id": "AG-06",
  "ar": "وكيل التقنية والذكاء الاصطناعي",
  "roles": [
   "TA-02"
  ],
  "status": "نشط",
  "success": 95,
  "cost": 1.6,
  "tokens": 110000,
  "failed": 0,
  "alerts": 0
 }
];

export const TASK_STATUSES: TaskStatus[] = [
 {
  "id": "created",
  "ar": "منشأة",
  "color": "#9db0d6"
 },
 {
  "id": "assigned",
  "ar": "مسندة",
  "color": "#8fb6ff"
 },
 {
  "id": "accepted",
  "ar": "مقبولة",
  "color": "#7fb8e8"
 },
 {
  "id": "in_progress",
  "ar": "قيد التنفيذ",
  "color": "#3ee0f0"
 },
 {
  "id": "validating",
  "ar": "قيد المراجعة",
  "color": "#6fd3ff"
 },
 {
  "id": "pending_approval",
  "ar": "بانتظار موافقة",
  "color": "#b79cff"
 },
 {
  "id": "completed",
  "ar": "مكتملة",
  "color": "#7fe0b0"
 },
 {
  "id": "rejected",
  "ar": "مرفوضة",
  "color": "#ff8f8f"
 },
 {
  "id": "archived",
  "ar": "مؤرشفة",
  "color": "#8a97b4"
 },
 {
  "id": "blocked",
  "ar": "معلقة",
  "color": "#ffc46b"
 },
 {
  "id": "escalated",
  "ar": "مصعدة",
  "color": "#ff9f6b"
 },
 {
  "id": "failed",
  "ar": "فاشلة",
  "color": "#ff7a7a"
 },
 {
  "id": "cancelled",
  "ar": "ملغاة",
  "color": "#7d8798"
 },
 {
  "id": "awaiting_client",
  "ar": "بانتظار العميل",
  "color": "#d0a6ff"
 }
];

export const TASKS: Task[] = [
 {
  "id": "TSK-M1",
  "title": "المرحلة 1 من TIS-001",
  "role": "EX-01",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "مواصفة TIS-001"
  ],
  "outputs": [
   ".م١ مكتملة"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-M2",
  "title": "المرحلة 2 من TIS-001",
  "role": "EX-01",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "مواصفة TIS-001"
  ],
  "outputs": [
   ".م٢ مكتملة"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-M3",
  "title": "المرحلة 3 من TIS-001",
  "role": "EX-01",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "مواصفة TIS-001"
  ],
  "outputs": [
   ".م٣ مكتملة"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-M4",
  "title": "المرحلة 4 من TIS-001",
  "role": "EX-01",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "مواصفة TIS-001"
  ],
  "outputs": [
   ".م٤ مكتملة"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-M5",
  "title": "المرحلة 5 من TIS-001",
  "role": "EX-01",
  "status": "in_progress",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "المراحل 1-4 مقفولة"
  ],
  "outputs": [
   "باقي بنود المرحلة 5"
  ],
  "approval": "مستوى 3: قرار مؤسس في أي توسيع"
 },
 {
  "id": "TSK-ODOO",
  "title": "محوّل Odoo",
  "role": "TA-05",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "مواصفة التكامل",
   "بيانات تجريبية"
  ],
  "outputs": [
   "محوّل مغطّى باختبارات"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-MC",
  "title": "عزل الشركات (multi-company)",
  "role": "TA-08",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "موديل الشركات"
  ],
  "outputs": [
   "عزل متحقق واختباراته في الحزمة"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-0031",
  "title": "الهجرة 0031 في شكلها النهائي",
  "role": "TA-06",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "مراجعة TIS-001 للاعتمادات"
  ],
  "outputs": [
   "draft/approved/retired + فهرس فريد جزئي + تحقق بثلاث أكواد"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-11.6",
  "title": "Part 11.6: التنقية والاحتفاظ ومحو التشفير (اختيار b)",
  "role": "RC-08",
  "status": "in_progress",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "متطلبات Part 11.6"
  ],
  "outputs": [
   "8 من 9 اختبارات عدّت"
  ],
  "approval": "مستوى 3: قرار الاحتفاظ والمحو"
 },
 {
  "id": "TSK-11.6-3",
  "title": "Part 11.6 test 3",
  "role": "RC-08",
  "status": "blocked",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "object store ومسار نسخ احتياطي"
  ],
  "outputs": [
   "تشغيل الاختبار التالت"
  ],
  "approval": "مستوى 3: موقوف على التجهيز",
  "note": "محتاج التجهيز (BLK-02)"
 },
 {
  "id": "TSK-FO05",
  "title": "FO-05: التصنيف ومسار الاستخراج",
  "role": "FO-05",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "بيانات تصنيف",
   "stub للموديل"
  ],
  "outputs": [
   "مسار استخراج شغّال لحد نداء الموديل"
  ],
  "approval": "مفيش — مستوى 1",
  "note": "اتحقق على stub، النداء الحقيقي لسه"
 },
 {
  "id": "TSK-BFB",
  "title": "BFB-001 المرحلة 1: الجرد v1.1",
  "role": "TA-10",
  "status": "in_progress",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "جرد المرحلة 1",
   "تصحيح حكم بيانات العميل"
  ],
  "outputs": [
   "الجرد v1.1",
   "بوابة متوصلة بالمستندات والمالية والجلسات"
  ],
  "approval": "مستوى 2: مراجعة الامتثال",
  "note": "الناقص: مشية التغطية"
 },
 {
  "id": "TSK-DFC1",
  "title": "إصلاح توليد task_code",
  "role": "TA-06",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "بلاغ تعارض أكواد"
  ],
  "outputs": [
   "هجرة 0035: تسلسل وفهرس فريد ومولّد مشترك"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-DFC2",
  "title": "إصلاح ميتاداتا app/shared/models.py",
  "role": "TA-06",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "بلاغ ستة جداول ناقصة من الميتاداتا"
  ],
  "outputs": [
   "هجرة 0036 + سكربت انحراف كفحص"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-OPENAI",
  "title": "نداء موديل حقيقي",
  "role": "TA-05",
  "status": "blocked",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "مفتاح OpenAI"
  ],
  "outputs": [
   "أول نداء حقيقي"
  ],
  "approval": "مستوى 3: محتاج مفتاح منك",
  "note": "BLK-01"
 },
 {
  "id": "TSK-PROV",
  "title": "التجهيز: object store ومسار النسخ الاحتياطي",
  "role": "TA-09",
  "status": "blocked",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "قرار بنية تحتية"
  ],
  "outputs": [
   "تجهيز شغّال"
  ],
  "approval": "مستوى 3: محتاج قرار منك",
  "note": "BLK-02"
 },
 {
  "id": "TSK-PG19",
  "title": "التحقق على PostgreSQL 19",
  "role": "TA-09",
  "status": "blocked",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "قاعدة PostgreSQL 19"
  ],
  "outputs": [
   "تشغيل الحزمة عليها"
  ],
  "approval": "مستوى 3: مش متصرّح بيه"
 },
 {
  "id": "TSK-DRIFT",
  "title": "بنود انحراف المخطط",
  "role": "TA-06",
  "status": "assigned",
  "prio": "متوسطة",
  "due": "—",
  "inputs": [
   "سكربت الانحراف"
  ],
  "outputs": [
   "10 جداول مش متخططة (سايبينها مش مبنية)",
   "46 عمود مش متخطّط",
   "23 تعارض nullability"
  ],
  "approval": "مستوى 2"
 },
 {
  "id": "TSK-PERM",
  "title": "مستوى خطر الـ40 صلاحية في permission_catalog",
  "role": "RC-07",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "permission_catalog"
  ],
  "outputs": [
   "مستوى خطر لكل صلاحية"
  ],
  "approval": "مستوى 2: مفيش وثيقة بتحدده"
 },
 {
  "id": "TSK-RLS",
  "title": "تغطية RLS على كل الجداول",
  "role": "TA-08",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "جداول الشركات"
  ],
  "outputs": [
   "فحص تغطية RLS على كل جدول"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-AUDIT",
  "title": "إسناد التدقيق والذرّية",
  "role": "TA-08",
  "status": "completed",
  "prio": "عالية",
  "due": "—",
  "inputs": [
   "سجلات التدقيق"
  ],
  "outputs": [
   "اختبارات إسناد وذرّية"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-BODY",
  "title": "مشية الجسم على المسارات المحمية",
  "role": "TA-08",
  "status": "completed",
  "prio": "متوسطة",
  "due": "—",
  "inputs": [
   "مسارات الكتابة"
  ],
  "outputs": [
   "تغطية جسم كل مسار محمي"
  ],
  "approval": "مفيش — مستوى 1"
 }
];


export const APPROVALS: Approval[] = [
 {
  "id": "APR-T01",
  "activity": "مفتاح OpenAI لتشغيل نداء موديل حقيقي",
  "level": 3,
  "prep": "TA-05",
  "review": "RC-01",
  "reviewerActive": "RC-01",
  "authority": "قرار مؤسس",
  "who": "المؤسس",
  "amount": null,
  "risk": "عالي",
  "evidence": "الاستخراج اتحقق على stub بس، ومفيش نداء موديل اتعمل ولا مرة",
  "status": "بانتظار القرار",
  "decidedAt": null,
  "exec": "متوقف",
  "conflict": false,
  "note": "BLK-01"
 },
 {
  "id": "APR-T02",
  "activity": "التجهيز: object store ومسار نسخ احتياطي",
  "level": 3,
  "prep": "TA-09",
  "review": "RC-01",
  "reviewerActive": "RC-01",
  "authority": "قرار مؤسس",
  "who": "المؤسس",
  "amount": null,
  "risk": "عالي",
  "evidence": "Part 11.6 test 3 والتحقق على PostgreSQL 19 مستنيين التجهيز",
  "status": "بانتظار القرار",
  "decidedAt": null,
  "exec": "متوقف",
  "conflict": false,
  "note": "BLK-02"
 },
];


export const MEMORY: MemoryNote[] = [
 {
  "id": "MEM-01",
  "role": "TA-05",
  "note": "محوّل Odoo متسلّم ومغطّى باختبارات من الـ442 اللي عدّت",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-02",
  "role": "TA-08",
  "note": "عزل الشركات متحقق، وحارس تغطية RLS شغّال عليه دلوقتي",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-03",
  "role": "TA-06",
  "note": "الهجرة 0031: draft وapproved وretired، فهرس فريد جزئي، المنشئ ما يكونش المعتمد، تحقق بثلاث أكواد",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-04",
  "role": "RC-08",
  "note": "Part 11.6: التنقية والاحتفاظ ومحو التشفير (اختيار b). 8 من 9 اختبارات عدّت، والتاسع اسمه test 3 وموقوف على التجهيز",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-05",
  "role": "FO-05",
  "note": "التصنيف ومسار الاستخراج اتحققوا على stub لأن مفيش مفتاح OpenAI",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-06",
  "role": "TA-10",
  "note": "BFB-001 المرحلة 1 الجرد v1.1: تصحيح حكم بيانات العميل، والبوابة متوصلة بالمستندات والمالية والجلسات. الناقص مشية التغطية",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-07",
  "role": "TA-06",
  "note": "عيب task_code: كان بيتولّد بعدّ الصفوف ومفيش قيد فريد. اتصلح بهجرة 0035: تسلسل وفهرس فريد ومولّد مشترك",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-08",
  "role": "TA-06",
  "note": "عيب الميتاداتا: ستة جداول كانت في قاعدة البيانات ومش في موديلات Alembic. اتصلح بهجرة 0036، وسكربت الانحراف بقى فحص",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-09",
  "role": "TA-06",
  "note": "انحراف المخطط: 10 جداول مش متخططة وسايبينها مش مبنية، 46 عمود مش متخطّط، 23 تعارض nullability",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-10",
  "role": "RC-07",
  "note": "مستوى خطر الـ40 صلاحية في permission_catalog: اتقرر واتنفّذ بعمود nullable وانحراف مؤرخ في الوثيقة واختبار حارس",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-11",
  "role": "TA-08",
  "note": "إسناد التدقيق والذرّية: صف تدقيق واحد بفاعل واحد هو دور الوكيل، وإنشاء مرفوض بعد flush ما بيسيبش مهمة ولا صف تدقيق، والإنشاء الناجح بيكتب صف واحد. كوميت 28efa30 واختبارين",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-12",
  "role": "TA-06",
  "note": "عيب تغطية RLS: ops.task_dependencies وknowledge.knowledge_versions كان فيهم client_id بدون RLS. اتصلح بهجرة 0037، وtests/test_rls_coverage.py بقى بيفشل لو أي جدول فيه client_id ناقصه RLS مفروض أو سياسة. 78 جدول كلهم عندهم الاتنين",
  "date": "9 ديسمبر"
 },
 {
  "id": "MEM-13",
  "role": "TA-08",
  "note": "مشية الجسم: عشرة مسارات بتقرا tenant id من الجسم، كلهم مقفولين، وخمسة منهم بمساعد محلي. اتضاف test_body_tenant_guards.py واختبار تاني بيحرس المشية نفسها، ومسار الموافقة بقى على الحارس المشترك وبيرجع 404 عبر الشركات. كوميت 50fd44d",
  "date": "9 ديسمبر"
 }
];


export const KPIS: Kpi[] = [
 {
  "id": "milestones",
  "ar": "المراحل",
  "value": "4 / 5",
  "delta": "",
  "sub": "المراحل 1-4 مكتملة، والمرحلة 5 قيد العمل"
 },
 {
  "id": "suite",
  "ar": "حزمة الاختبارات",
  "value": "459 / 1",
  "delta": "",
  "sub": "459 عدّت، 1 متخطّي"
 },
 {
  "id": "migrations",
  "ar": "رأس الهجرات",
  "value": "0037",
  "delta": "",
  "sub": "0035 و0036 و0037 النهاردة"
 },
 {
  "id": "delivered",
  "ar": "مسلّم النهاردة",
  "value": "9",
  "delta": "",
  "sub": "كل بند معاه دليله"
 },
 {
  "id": "defects",
  "ar": "عيوب اتكشفت واتصلحت",
  "value": "3",
  "delta": "",
  "sub": "task_code والميتاداتا وتغطية RLS"
 },
 {
  "id": "blockers",
  "ar": "مستني قرارك",
  "value": "2",
  "delta": "",
  "sub": "مفتاح OpenAI والتجهيز"
 }
];


export const DEPTS: DeptRow[] = DIVISIONS.map((d) => {
 const rows = TASKS.filter((t) => ROLES.find((r) => r.id === t.role)?.div === d.id);
 const open = rows.filter((t) => !['completed', 'archived', 'cancelled', 'rejected'].includes(t.status)).length;
 return {
  div: d.id,
  kpi: 'مهام المكتب',
  value: `${open} مفتوحة من ${rows.length}`,
  tasks: open,
  cost: 0,
  dev: 'مفيش بيانات تكلفة',
  report: 'مش مفعّل',
 };
});


export const ESCALATIONS: Escalation[] = [
 {
  "id": "ESC-01",
  "kind": "موافقات مستنية المؤسس",
  "count": 2,
  "note": "مفتاح OpenAI والتجهيز، والتفاصيل في تاب الموافقات"
 }
];



export const FEED: FeedItem[] = [
 {
  "time": "M1-4",
  "text": "المراحل 1 إلى 4 اتقفلت، والمرحلة 5 بقت قيد العمل",
  "role": "EX-01"
 },
 {
  "time": "0036",
  "text": "هجرة 0036: فهارس package_code وpermission_code والأعمدة NOT NULL الناقصة",
  "role": "TA-06"
 },
 {
  "time": "0035",
  "text": "هجرة 0035: تسلسل task_code وفهرس فريد ومولّد مشترك بعد ما اتكشف التعارض",
  "role": "TA-06"
 },
 {
  "time": "DFC-02",
  "text": "اتصلح عيب الميتاداتا: ستة جداول بقت في موديلات Alembic، وسكربت الانحراف بقى فحص",
  "role": "TA-06"
 },
 {
  "time": "DFC-01",
  "text": "اتصلح عيب task_code اللي كان بيتولّد بعدّ الصفوف",
  "role": "TA-06"
 },
 {
  "time": "11.6",
  "text": "التنقية والاحتفاظ ومحو التشفير: 8 من 9 عدّت، والتاسع test 3 موقوف على البنية التحتية",
  "role": "RC-08"
 },
 {
  "time": "BFB",
  "text": "الجرد v1.1 اتعاد إصداره بتصحيح حكم بيانات العميل، والبوابة اتوصلت بمسارات الكتابة",
  "role": "TA-10"
 },
 {
  "time": "FO-05",
  "text": "التصنيف ومسار الاستخراج اتحققوا على stub لأن مفيش مفتاح OpenAI",
  "role": "FO-05"
 },
 {
  "time": "0031",
  "text": "الهجرة 0031 في شكلها النهائي: draft وapproved وretired، وفهرس جزئي، وفصل المنشئ عن المعتمد",
  "role": "TA-03"
 },
 {
  "time": "ODOO",
  "text": "محوّل Odoo اتسلّم ومغطّى باختبارات، وعزل الشركات متحقق",
  "role": "TA-05"
 }
];


export const HANDOFFS: Handoff[] = [
 {
  "id": "ho-ta-rc",
  "from": "ta",
  "to": "rc",
  "what": "نتايج Part 11.6 (8 من 9) قبل التوقيع",
  "task": "11.6"
 },
 {
  "id": "ho-rc-ta",
  "from": "rc",
  "to": "ta",
  "what": "جرد انحراف المخطط: 10 جداول و46 عمود و23 تعارض",
  "task": "DRIFT"
 },
 {
  "id": "ho-ta-ex",
  "from": "ta",
  "to": "exec",
  "what": "تقفيلة المراحل 1-4 وحالة المرحلة 5",
  "task": "M1-4"
 }
];


export const PHASE1_MAP: Phase1Row[] = [
 {
  "n": 1,
  "label": "Chief of Staff",
  "id": "EX-01"
 },
 {
  "n": 2,
  "label": "Chief Growth Officer",
  "id": "CG-01"
 },
 {
  "n": 3,
  "label": "Lead Generation Agent",
  "id": "CG-04"
 },
 {
  "n": 4,
  "label": "Lead Qualification Agent",
  "id": "CG-05"
 },
 {
  "n": 5,
  "label": "Sales Engagement Agent",
  "id": "CG-06"
 },
 {
  "n": 6,
  "label": "Proposal & Pricing Agent",
  "id": "CG-08"
 },
 {
  "n": 7,
  "label": "CRM Agent",
  "id": "CG-10"
 },
 {
  "n": 8,
  "label": "Chief Client Experience Agent",
  "id": "CX-01"
 },
 {
  "n": 9,
  "label": "Client Onboarding Agent",
  "id": "CX-02"
 },
 {
  "n": 10,
  "label": "Client Account Manager",
  "id": "CX-03"
 },
 {
  "n": 11,
  "label": "Chief Finance Operations Agent",
  "id": "FO-01"
 },
 {
  "n": 12,
  "label": "Document Intelligence Agent",
  "id": "FO-04"
 },
 {
  "n": 13,
  "label": "Transaction Classification Agent",
  "id": "FO-05"
 },
 {
  "n": 14,
  "label": "AP Processing Agent",
  "id": "FO-08"
 },
 {
  "n": 15,
  "label": "AR Processing Agent",
  "id": "FO-13"
 },
 {
  "n": 16,
  "label": "GL & Closing Agent",
  "id": "FO-24"
 },
 {
  "n": 17,
  "label": "Bank Reconciliation Agent",
  "id": "FO-20"
 },
 {
  "n": 18,
  "label": "FP&A and Reporting Agent",
  "id": "FO-35"
 },
 {
  "n": 19,
  "label": "Chief Risk & Quality Agent",
  "id": "RC-01"
 },
 {
  "n": 20,
  "label": "AI Workforce / Technology Agent",
  "id": "TA-02"
 }
];

export const AUTH_LEVELS: AuthLevel[] = [
 {
  "n": 1,
  "ar": "تنفيذ ذاتي",
  "desc": "مهام روتينية قابلة للتراجع ومخاطرها منخفضة، جوه الصلاحيات المكتوبة."
 },
 {
  "n": 2,
  "ar": "تنفيذ مضبوط",
  "desc": "أفعال محددة تتنفّذ بس لو القواعد والضوابط المعتمدة متحققة."
 },
 {
  "n": 3,
  "ar": "موافقة إنسان أو عميل",
  "desc": "التزامات جوهرية أو تغيير بيانات حساسة أو قرار مالي بيد العميل."
 },
 {
  "n": 4,
  "ar": "إنسان فقط أو محترف مرخّص",
  "desc": "توقيعات قانونية، شهادات مهنية، رأي مراجعة قانونية، تمثيل منظّم."
 }
];

export const RULES: Rule[] = [
 {
  "n": 1,
  "ar": "المسمى الوظيفي وظيفة تنظيمية، مش وكيل",
  "desc": "وكيل واحد ممكن يغطي أكتر من دور، والدور الواحد ممكن يحتاج أكتر من نسخة حسب حجم العميل. ممنوع يتعمل مكتب لكل مسمى."
 },
 {
  "n": 2,
  "ar": "إدارة المهام وسير العمل هي العمود الفقري",
  "desc": "مفيش محادثة مفتوحة بين الوكلاء. أي تواصل بين وكيلين معلّق على مهمة لها مالك وموعد ومخرجات."
 },
 {
  "n": 3,
  "ar": "موافقة وكيل مش بديل عن التحكم الحقيقي",
  "desc": "العمليات المحاسبية الحساسة محتاجة قواعد تحقق مستقلة، وأحيانًا موافقة العميل أو محترف مرخّص."
 }
];

export const roleById = (id: string) => ROLES.find((r) => r.id === id) ?? null;
export const agentById = (id: string | null) => (id ? AGENTS.find((a) => a.id === id) ?? null : null);
export const divById = (id: string) => DIVISIONS.find((d) => d.id === id) ?? null;
export const statusById = (id: string) => TASK_STATUSES.find((s) => s.id === id) ?? TASK_STATUSES[0];
export const agentOfRole = (id: string | null) => {
  if (!id) return null;
  const role = roleById(id);
  return role ? role.agent : null;
};
export const totalCost = AGENTS.reduce((s, a) => s + a.cost, 0);
export const totalTokens = AGENTS.reduce((s, a) => s + a.tokens, 0);
export const roleCount = ROLES.length;
export const activeCount = ROLES.filter((r) => r.active).length;

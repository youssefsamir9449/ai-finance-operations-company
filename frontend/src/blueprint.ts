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
  "id": "TSK-1001",
  "title": "تجهيز ملف عميل جديد: شركة النيل للتجارة",
  "role": "FO-04",
  "status": "created",
  "prio": "متوسطة",
  "due": "12 ديسمبر",
  "inputs": [
   "عقد موقّع",
   "قائمة مستندات العميل",
   "بيانات الاتصال"
  ],
  "outputs": [
   "ملف عميل مفهرس",
   "قائمة فجوات المستندات"
  ],
  "approval": "مفيش — مستوى 1: تنفيذ ذاتي"
 },
 {
  "id": "TSK-1002",
  "title": "استخراج بيانات 42 فاتورة مورد لشهر نوفمبر",
  "role": "FO-04",
  "status": "assigned",
  "prio": "عالية",
  "due": "10 ديسمبر",
  "inputs": [
   "ملفات PDF من بريد الموردين"
  ],
  "outputs": [
   "جدول بيانات مستخرج",
   "تقرير جودة القراءة"
  ],
  "approval": "مفيش — مستوى 1"
 },
 {
  "id": "TSK-1003",
  "title": "تصنيف 168 معاملة بنكية على الحساب الجاري",
  "role": "FO-05",
  "status": "accepted",
  "prio": "متوسطة",
  "due": "10 ديسمبر",
  "inputs": [
   "كشف البنك CSV",
   "دليل الحسابات"
  ],
  "outputs": [
   "تصنيف مقترح",
   "قائمة معاملات غامضة"
  ],
  "approval": "مستوى 2: سياسة العميل المعتمدة"
 },
 {
  "id": "TSK-1004",
  "title": "تسوية حساب المورد «الشرق للتوريدات»",
  "role": "FO-10",
  "status": "in_progress",
  "prio": "عالية",
  "due": "11 ديسمبر",
  "inputs": [
   "كشف المورد",
   "فواتير الشهر"
  ],
  "outputs": [
   "مذكرة تسوية",
   "فرق موضح"
  ],
  "approval": "مستوى 1 ثم مراجعة"
 },
 {
  "id": "TSK-1005",
  "title": "مراجعة قيود اليومية قبل الترحيل (14 قيد)",
  "role": "FO-19",
  "status": "validating",
  "prio": "عالية",
  "due": "10 ديسمبر",
  "inputs": [
   "مسودة القيود",
   "مستندات التأييد"
  ],
  "outputs": [
   "قيود مراجعة",
   "ملاحظات المراجع"
  ],
  "approval": "مستوى 3: سياسة ترحيل معتمدة من العميل"
 },
 {
  "id": "TSK-1006",
  "title": "اقتراح دفعة موردين نوفمبر — 12,400 دولار",
  "role": "FO-11",
  "status": "pending_approval",
  "prio": "عالية",
  "due": "12 ديسمبر",
  "inputs": [
   "أعمار الدائنة",
   "فواتير مستحقة"
  ],
  "outputs": [
   "اقتراح دفعة",
   "بيان تدفق نقدي"
  ],
  "approval": "مستوى 3: ممثل العميل (APR-0005)"
 },
 {
  "id": "TSK-1007",
  "title": "تقرير المركز النقدي الأسبوعي",
  "role": "FO-27",
  "status": "completed",
  "prio": "متوسطة",
  "due": "9 ديسمبر",
  "inputs": [
   "أرصدة 3 حسابات بنكية"
  ],
  "outputs": [
   "تقرير مركز نقدي",
   "توقع 14 يوم"
  ],
  "approval": "مستوى 1"
 },
 {
  "id": "TSK-1008",
  "title": "قيد تسوية فرق 1,200 دولار على حساب 6290",
  "role": "FO-19",
  "status": "rejected",
  "prio": "متوسطة",
  "due": "9 ديسمبر",
  "inputs": [
   "مذكرة الفرق",
   "كشف البنك"
  ],
  "outputs": [
   "قيد مقترح"
  ],
  "approval": "رفضه المراجع: المستند ناقص",
  "note": "المراجع RC-01 رفض القيد وطلب مستند التأييد"
 },
 {
  "id": "TSK-1009",
  "title": "إقفال أكتوبر 2026 وترحيل الأرصدة",
  "role": "FO-24",
  "status": "archived",
  "prio": "عالية",
  "due": "5 ديسمبر",
  "inputs": [
   "ميزان المراجعة",
   "تسويات البنك"
  ],
  "outputs": [
   "دورة إقفال موثقة"
  ],
  "approval": "مستوى 3 ثم أرشفة"
 },
 {
  "id": "TSK-1010",
  "title": "فاتورة مورد بدون أمر شراء — 3,150 دولار",
  "role": "FO-09",
  "status": "blocked",
  "prio": "عالية",
  "due": "11 ديسمبر",
  "inputs": [
   "فاتورة المورد"
  ],
  "outputs": [
   "مطابقة أمر الشراء"
  ],
  "approval": "معلقة لحد ما أمر الشراء يوصل من العميل",
  "note": "مفيش أمر شراء مطابق"
 },
 {
  "id": "TSK-1011",
  "title": "فرق 8,900 دولار في تسوية البنك لشهر نوفمبر",
  "role": "FO-20",
  "status": "escalated",
  "prio": "عالية",
  "due": "9 ديسمبر",
  "inputs": [
   "كشف البنك",
   "دفتر الأستاذ"
  ],
  "outputs": [
   "تحليل الفرق",
   "توصية"
  ],
  "approval": "مصعدة للمؤسس — مستوى 3",
  "note": "فرق غير مفسر أكبر من حد التصعيد"
 },
 {
  "id": "TSK-1012",
  "title": "قراءة 6 فواتير PDF ممسوحة بجودة ضعيفة",
  "role": "FO-04",
  "status": "failed",
  "prio": "متوسطة",
  "due": "9 ديسمبر",
  "inputs": [
   "6 ملفات ممسوحة"
  ],
  "outputs": [
   "بيانات مستخرجة"
  ],
  "approval": "مفيش — مستوى 1",
  "note": "دقة القراءة أقل من الحد الأدنى، محتاجة نسخة أوضح"
 },
 {
  "id": "TSK-1013",
  "title": "إرسال عرض سعر لعميل انسحب من المناقشة",
  "role": "CG-08",
  "status": "cancelled",
  "prio": "منخفضة",
  "due": "8 ديسمبر",
  "inputs": [
   "نطاق الخدمة",
   "تقدير الساعات"
  ],
  "outputs": [
   "عرض سعر"
  ],
  "approval": "مستوى 3: المؤسس",
  "note": "العميل ألغى الطلب"
 },
 {
  "id": "TSK-1014",
  "title": "تأكيد أرصدة الافتتاح مع عميل جديد",
  "role": "CX-02",
  "status": "awaiting_client",
  "prio": "عالية",
  "due": "13 ديسمبر",
  "inputs": [
   "ميزان افتتاحي من العميل"
  ],
  "outputs": [
   "تأكيد مكتوب"
  ],
  "approval": "بانتظار رد العميل"
 }
];

export const APPROVALS: Approval[] = [
 {
  "id": "APR-0001",
  "activity": "استخراج فواتير الموردين",
  "level": 1,
  "prep": "FO-04",
  "review": "RC-02",
  "reviewerActive": "RC-01",
  "authority": "قواعد سير العمل المعتمدة",
  "who": "قواعد معتمدة",
  "amount": null,
  "risk": "منخفض",
  "evidence": "42 فاتورة PDF + تقرير جودة القراءة",
  "status": "موافَق عليه",
  "decidedAt": "09:20",
  "exec": "تم التنفيذ",
  "conflict": false
 },
 {
  "id": "APR-0002",
  "activity": "تصنيف المصروفات",
  "level": 2,
  "prep": "FO-05",
  "review": "RC-02",
  "reviewerActive": "RC-01",
  "authority": "سياسة العميل المعتمدة",
  "who": "سياسة العميل",
  "amount": 3400,
  "risk": "متوسط",
  "evidence": "تصنيف 168 معاملة + دليل الحسابات",
  "status": "موافَق عليه",
  "decidedAt": "09:35",
  "exec": "تم التنفيذ",
  "conflict": false
 },
 {
  "id": "APR-0003",
  "activity": "إعداد قيود اليومية",
  "level": 3,
  "prep": "FO-19",
  "review": "RC-02",
  "reviewerActive": "RC-01",
  "authority": "سياسة الترحيل المعتمدة من العميل",
  "who": "ممثل العميل",
  "amount": 12800,
  "risk": "عالي",
  "evidence": "14 قيد + مستندات التأييد",
  "status": "بانتظار القرار",
  "decidedAt": null,
  "exec": "لم يُنفّذ",
  "conflict": false
 },
 {
  "id": "APR-0004",
  "activity": "تسوية البنك",
  "level": 2,
  "prep": "FO-20",
  "review": "RC-03",
  "reviewerActive": "RC-01",
  "authority": "سياسة الضوابط المالية",
  "who": "سياسة الضوابط",
  "amount": null,
  "risk": "متوسط",
  "evidence": "كشف بنك نوفمبر + مذكرة الفرق",
  "status": "بانتظار القرار",
  "decidedAt": null,
  "exec": "لم يُنفّذ",
  "conflict": false
 },
 {
  "id": "APR-0005",
  "activity": "اقتراح دفعة الموردين",
  "level": 3,
  "prep": "FO-11",
  "review": "RC-01",
  "reviewerActive": "RC-01",
  "authority": "ممثل العميل",
  "who": "ممثل العميل",
  "amount": 12400,
  "risk": "عالي",
  "evidence": "أعمار الدائنة + 18 فاتورة مستحقة",
  "status": "بانتظار القرار",
  "decidedAt": null,
  "exec": "لم يُنفّذ",
  "conflict": false
 },
 {
  "id": "APR-0006",
  "activity": "تحويل بنكي",
  "level": 4,
  "prep": null,
  "review": null,
  "reviewerActive": null,
  "authority": "توقيع بشري من العميل — الوكلاء غير مصرّح لهم",
  "who": "توقيع بشري",
  "amount": 12400,
  "risk": "حرج",
  "evidence": "اقتراح الدفعة APR-0005",
  "status": "بانتظار القرار",
  "decidedAt": null,
  "exec": "بانتظار التوقيع",
  "conflict": false
 },
 {
  "id": "APR-0007",
  "activity": "التقرير الشهري",
  "level": 3,
  "prep": "FO-35",
  "review": "RC-04",
  "reviewerActive": "RC-01",
  "authority": "مستلم معتمد من العميل",
  "who": "ممثل العميل",
  "amount": null,
  "risk": "عالي",
  "evidence": "حزمة تقارير نوفمبر + ميزان المراجعة",
  "status": "بانتظار القرار",
  "decidedAt": null,
  "exec": "لم يُنفّذ",
  "conflict": false
 },
 {
  "id": "APR-0008",
  "activity": "عرض سعر جديد",
  "level": 3,
  "prep": "CG-08",
  "review": "CG-01",
  "reviewerActive": "RC-01",
  "authority": "المؤسس",
  "who": "المؤسس",
  "amount": 3900,
  "risk": "متوسط",
  "evidence": "نطاق الخدمة + تقدير الساعات",
  "status": "بانتظار القرار",
  "decidedAt": null,
  "exec": "لم يُنفّذ",
  "conflict": true,
  "note": "المراجع المصمم CG-01 بيشتغل على نفس الوكيل AG-02 اللي بيعمل العرض، فالمراجعة اتحولت لمكتب المخاطر"
 },
 {
  "id": "APR-0009",
  "activity": "عقد تجاري جديد",
  "level": 4,
  "prep": "CS-05",
  "review": "RC-01",
  "reviewerActive": "RC-01",
  "authority": "المؤسس والموقّع المعتمد",
  "who": "المؤسس + موقّع",
  "amount": 14800,
  "risk": "عالي",
  "evidence": "مسودة العقد + تقييم المخاطر",
  "status": "بانتظار القرار",
  "decidedAt": null,
  "exec": "بانتظار التوقيع",
  "conflict": false,
  "note": "دور الشؤون القانونية CS-05 لسه مخطط، فالمسودة مش جاهزة"
 },
 {
  "id": "APR-0010",
  "activity": "صلاحيات الوكلاء",
  "level": 3,
  "prep": "TA-02",
  "review": "RC-01",
  "reviewerActive": "RC-01",
  "authority": "حاكمية تقنية معتمدة",
  "who": "حاكمية تقنية",
  "amount": null,
  "risk": "عالي",
  "evidence": "مصفوفة الصلاحيات + سجل التغيير",
  "status": "موافَق عليه",
  "decidedAt": "08:10",
  "exec": "تم التنفيذ",
  "conflict": false
 },
 {
  "id": "APR-0011",
  "activity": "تغيير نظام كبير",
  "level": 3,
  "prep": "TA-03",
  "review": "TA-07",
  "reviewerActive": "RC-01",
  "authority": "المؤسس أو سياسة إصدار معتمدة",
  "who": "المؤسس",
  "amount": null,
  "risk": "عالي",
  "evidence": "خطة التغيير + اختبار التراجع",
  "status": "بانتظار القرار",
  "decidedAt": null,
  "exec": "لم يُنفّذ",
  "conflict": false,
  "note": "دور تصميم الوكلاء TA-03 وتقييم الوكلاء TA-07 لسه مخططين"
 }
];

export const MEMORY: MemoryNote[] = [
 {
  "id": "m-1",
  "role": "FO-04",
  "note": "مستندات العميل «شركة النيل» بتوصل PDF ممسوح، والقراءة بتنجح لو الدقة 300dpi أو أعلى.",
  "date": "9 ديسمبر"
 },
 {
  "id": "m-2",
  "role": "FO-05",
  "note": "دليل الحسابات المعتمد للعميل فيه 42 حساب، وأي معاملة مش لاقية حساب بتتحول لمراجعة يدوية.",
  "date": "9 ديسمبر"
 },
 {
  "id": "m-3",
  "role": "FO-11",
  "note": "حد الدفع الأسبوعي للعميل 15,000 دولار، وأي اقتراح فوقه محتاج موافقة ممثل العميل.",
  "date": "8 ديسمبر"
 },
 {
  "id": "m-4",
  "role": "FO-19",
  "note": "قيود التسوية فوق 5,000 دولار بتتحول لمستوى 3 وبتتحاج مستند تأييد مرفق.",
  "date": "8 ديسمبر"
 },
 {
  "id": "m-5",
  "role": "FO-20",
  "note": "البنك الأهلي بيطلع كشف بصيغة مختلفة عن بنك مصر، والفرق في صيغة التاريخ.",
  "date": "7 ديسمبر"
 },
 {
  "id": "m-6",
  "role": "FO-24",
  "note": "الإقفال الشهري بيبدأ يوم 3 وينتهي يوم 5، ومفيش ترحيل قبل مراجعة التسويات.",
  "date": "5 ديسمبر"
 },
 {
  "id": "m-7",
  "role": "FO-35",
  "note": "التقرير الشهري بيتسلّم PDF مع نسخة Excel، وممنوع يخرج قبل مراجعة RC.",
  "date": "9 ديسمبر"
 },
 {
  "id": "m-8",
  "role": "RC-01",
  "note": "أي فرق تسوية أكبر من 5,000 دولار بيتصعّد للمؤسس في نفس اليوم.",
  "date": "9 ديسمبر"
 },
 {
  "id": "m-9",
  "role": "CG-08",
  "note": "التسعير بيبدأ من التكلفة المباشرة ÷ (1 − هامش 55%)، وأي خصم فوق 10% للمؤسس.",
  "date": "9 ديسمبر"
 },
 {
  "id": "m-10",
  "role": "CG-04",
  "note": "أفضل قناة لجلب عملاء المحاسبة هي LinkedIn + إحالة من مكتب محاسبة تقليدي.",
  "date": "6 ديسمبر"
 },
 {
  "id": "m-11",
  "role": "CX-02",
  "note": "التأهيل بياخد 5 أيام عمل، وأول خطوة دايمًا تأكيد أرصدة الافتتاح كتابةً.",
  "date": "8 ديسمبر"
 },
 {
  "id": "m-12",
  "role": "TA-02",
  "note": "كل وكيل جديد بيبدأ بصلاحيات قراءة بس، والكتابة بتتفتح بعد أسبوع اختبار.",
  "date": "4 ديسمبر"
 }
];

export const KPIS: Kpi[] = [
 {
  "id": "clients",
  "ar": "عملاء نشطين",
  "value": "4",
  "delta": "+1",
  "sub": "منهم 2 في مرحلة تجريبية"
 },
 {
  "id": "mrr",
  "ar": "إيراد شهري متكرر",
  "value": "$14,800",
  "delta": "+$3,900",
  "sub": "عقود شهرية متجددة"
 },
 {
  "id": "contracts",
  "ar": "عقود جديدة",
  "value": "2",
  "delta": "+2",
  "sub": "هذا الشهر"
 },
 {
  "id": "cash",
  "ar": "المركز النقدي",
  "value": "$46,200",
  "delta": "−$4,100",
  "sub": "بعد التزامات الموردين"
 },
 {
  "id": "cost",
  "ar": "تكاليف التشغيل",
  "value": "$6,900",
  "delta": "+$620",
  "sub": "منها $21.60 تكلفة وكلاء"
 },
 {
  "id": "margin",
  "ar": "هامش الربح",
  "value": "58%",
  "delta": "−2%",
  "sub": "ربح إجمالي $7,900"
 }
];

export const DEPTS: DeptRow[] = [
 {
  "div": "exec",
  "kpi": "الالتزام بمواعيد التقارير",
  "value": "100%",
  "tasks": 3,
  "cost": 1.4,
  "dev": "0",
  "report": "جاهز"
 },
 {
  "div": "cg",
  "kpi": "عملاء محتملون مؤهلون",
  "value": "18",
  "tasks": 6,
  "cost": 4.6,
  "dev": "+2",
  "report": "جاهز"
 },
 {
  "div": "cx",
  "kpi": "الالتزام باتفاقية الخدمة",
  "value": "96%",
  "tasks": 4,
  "cost": 2.3,
  "dev": "−1",
  "report": "جاهز"
 },
 {
  "div": "fo",
  "kpi": "دقة الترحيل",
  "value": "99.2%",
  "tasks": 11,
  "cost": 9.8,
  "dev": "−0.3",
  "report": "متأخر يوم"
 },
 {
  "div": "rc",
  "kpi": "ملاحظات مفتوحة",
  "value": "2",
  "tasks": 5,
  "cost": 1.9,
  "dev": "0",
  "report": "جاهز"
 },
 {
  "div": "ta",
  "kpi": "جهوزية النظام",
  "value": "99.9%",
  "tasks": 2,
  "cost": 1.6,
  "dev": "0",
  "report": "جاهز"
 },
 {
  "div": "cs",
  "kpi": "—",
  "value": "—",
  "tasks": 0,
  "cost": 0.0,
  "dev": "—",
  "report": "مش مفعّل"
 }
];

export const ESCALATIONS: Escalation[] = [
 {
  "id": "ESC-01",
  "kind": "موافقات مستنية المؤسس",
  "count": 4,
  "note": "3 مالية + 1 تجاري، أعلاها 12,800 دولار"
 },
 {
  "id": "ESC-02",
  "kind": "حوادث حرجة",
  "count": 1,
  "note": "فرق تسوية 8,900 دولار في بنك مصر"
 },
 {
  "id": "ESC-03",
  "kind": "التزامات مالية",
  "count": 2,
  "note": "دفعة موردين 12,400 دولار + عقد 14,800 دولار"
 },
 {
  "id": "ESC-04",
  "kind": "استثناءات عالية المخاطر",
  "count": 1,
  "note": "تحويل بنكي مستوى 4 بانتظار توقيع العميل"
 }
];

export const FEED: FeedItem[] = [
 {
  "time": "09:35",
  "text": "APR-0002: تصنيف المصروفات اتراجع واتنفّذ",
  "role": "FO-05"
 },
 {
  "time": "09:20",
  "text": "APR-0001: استخراج 42 فاتورة اتراجع واتنفّذ",
  "role": "FO-04"
 },
 {
  "time": "08:10",
  "text": "APR-0010: صلاحيات الوكلاء اتعتمدت",
  "role": "TA-02"
 },
 {
  "time": "07:40",
  "text": "TSK-1011: فرق 8,900 دولار اتصعّد للمؤسس",
  "role": "FO-20"
 },
 {
  "time": "07:10",
  "text": "TSK-1005: 14 قيد يومية راحوا للمراجعة",
  "role": "FO-19"
 },
 {
  "time": "06:55",
  "text": "TSK-1012: قراءة 6 فواتير فشلت (جودة الصورة)",
  "role": "FO-04"
 },
 {
  "time": "06:30",
  "text": "TSK-1007: تقرير المركز النقدي اتسلّم",
  "role": "FO-27"
 },
 {
  "time": "06:05",
  "text": "TSK-1013: عرض سعر اتلغى بعد انسحاب العميل",
  "role": "CG-08"
 }
];

export const HANDOFFS: Handoff[] = [
 {
  "id": "ho-fo-rc",
  "from": "fo",
  "to": "rc",
  "what": "قيود اليومية مستحقة المراجعة قبل الترحيل",
  "task": "TSK-1005"
 },
 {
  "id": "ho-rc-fo",
  "from": "rc",
  "to": "fo",
  "what": "ملاحظات المراجعة على فرق التسوية",
  "task": "TSK-1011"
 },
 {
  "id": "ho-cg-cx",
  "from": "cg",
  "to": "cx",
  "what": "عميل جديد وقّع — تسليم للتأهيل",
  "task": "TSK-1001"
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

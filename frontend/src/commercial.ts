/* ==========================================================================
   الطبقة التجارية — من وثيقة "MVP Business Blueprint v1.0".
   الأسعار والحدود والتكاليف المتغيرة هي أرقام الوثيقة نفسها (نطاقات مش أرقام ثابتة).
   العملاء والقيم الحالية أمثلة. أي رقم مش في الوثيقة متعلّم "فرضية".
   ========================================================================== */

export type MarketId = 'eg' | 'intl';
export type TierId = 'essential' | 'growth' | 'partner';
export type Range = [number, number];

export type Market = { id: MarketId; ar: string; cur: 'EGP' | 'USD'; onboarding: Range; taxNote: string; marketNote: string };
export type Tier = {
  id: TierId; en: string; ar: string; audience: string; recommended: boolean;
  price: Range; cost: Range; tx: number; banks: number; entities: number;
  services: { name: string; from: TierId }[];
};

export const MARKETS: Market[] = [
  { id: 'eg', ar: 'مصر', cur: 'EGP', onboarding: [5000, 15000], taxNote: 'شهريًا، قبل الضرائب المطبقة', marketNote: 'أسعار إطلاق مقترحة مش نهائية. لازم تتجرب مع عملاء محتملين وتتقاس تكلفة تنفيذ كل باقة.' },
  { id: 'intl', ar: 'دولي', cur: 'USD', onboarding: [150, 500], taxNote: 'اشتراك شهري', marketNote: 'أسعار اختبار أولية لعملاء B2B. مش مناسبة تلقائيًا لكل دولة، وبتتظبط بعد اختيار أول سوق أجنبي.' },
];

const T = (id: TierId, en: string, ar: string, audience: string, recommended: boolean, price: Range, cost: Range,
  tx: number, banks: number, services: [string, TierId][]): Tier => ({
  id, en, ar, audience, recommended, price, cost, tx, banks, entities: 1,
  services: services.map(([name, from]) => ({ name, from })),
});

export const TIERS: Record<MarketId, Tier[]> = {
  eg: [
    T('essential', 'Essential', 'الأساسية', 'للشركات الصغيرة', false, [7500, 10000], [2500, 4000], 100, 1, [
      ['Bookkeeping', 'essential'], ['AP / AR Recording', 'essential'], ['Bank Reconciliation', 'essential'], ['ملخص مالي شهري', 'essential'],
    ]),
    T('growth', 'Growth', 'النمو', 'للشركات النامية', true, [15000, 22000], [5000, 8000], 300, 3, [
      ['Bookkeeping', 'essential'], ['AP / AR Recording', 'essential'], ['Bank Reconciliation', 'essential'], ['ملخص مالي شهري', 'essential'],
      ['Vendor / Customer Reconciliation', 'growth'], ['Monthly Closing', 'growth'], ['Trial Balance', 'growth'],
      ['Financial Statements', 'growth'], ['Management Reporting', 'growth'],
    ]),
    T('partner', 'Finance Partner', 'الشريك المالي', 'للشركات الأكثر تعقيدًا', false, [30000, 45000], [10000, 16000], 800, 5, [
      ['Bookkeeping', 'essential'], ['AP / AR Recording', 'essential'], ['Bank Reconciliation', 'essential'], ['ملخص مالي شهري', 'essential'],
      ['Vendor / Customer Reconciliation', 'growth'], ['Monthly Closing', 'growth'], ['Trial Balance', 'growth'],
      ['Financial Statements', 'growth'], ['Management Reporting', 'growth'],
      ['Accruals & Prepayments', 'partner'], ['Fixed Assets', 'partner'], ['Cash Flow Forecast', 'partner'],
      ['Budget vs Actual', 'partner'], ['Profitability Analysis', 'partner'], ['Enhanced Management Reporting', 'partner'],
    ]),
  ],
  intl: [
    T('essential', 'Essential', 'الأساسية', 'Small businesses', false, [250, 400], [80, 140], 100, 1, [
      ['Bookkeeping', 'essential'], ['AP / AR tracking', 'essential'], ['Bank reconciliation', 'essential'], ['Monthly summary', 'essential'],
    ]),
    T('growth', 'Growth', 'النمو', 'Growing businesses', true, [500, 850], [180, 300], 300, 3, [
      ['Bookkeeping', 'essential'], ['AP / AR tracking', 'essential'], ['Bank reconciliation', 'essential'], ['Monthly summary', 'essential'],
      ['AP / AR reconciliation', 'growth'], ['Monthly close', 'growth'], ['Financial statements', 'growth'], ['Management reporting', 'growth'],
    ]),
    T('partner', 'Finance Partner', 'الشريك المالي', 'More complex businesses', false, [1000, 1800], [400, 650], 800, 5, [
      ['Bookkeeping', 'essential'], ['AP / AR tracking', 'essential'], ['Bank reconciliation', 'essential'], ['Monthly summary', 'essential'],
      ['AP / AR reconciliation', 'growth'], ['Monthly close', 'growth'], ['Financial statements', 'growth'], ['Management reporting', 'growth'],
      ['Accruals & Prepayments', 'partner'], ['Cash Flow Forecasting', 'partner'], ['Budget vs Actual', 'partner'],
      ['Profitability Reporting', 'partner'], ['Monthly Financial Insights', 'partner'],
    ]),
  ],
};

export const TIER_ORDER: TierId[] = ['essential', 'growth', 'partner'];

export const CONTRACT_POLICY = [
  'الاشتراك بيتحصّل مقدمًا كل شهر. أول شهر فيه رسوم الإعداد لو فيه.',
  'الحد الأدنى للتعاقد في البداية: 3 شهور.',
  'نطاق الخدمة وحجم العمليات موثقين في العقد، وحدود المعاملات مبدئية.',
  'زيادة حجم المعاملات بتتراجع شهريًا، وتجاوز الحدود بيتسعّر لوحده.',
  'الخصومات السنوية متتعداش 5-10% في البداية إلا بعد حساب التكلفة الفعلية.',
];

export type Addon = { id: string; en: string; ar: string; basis: string; onboarding?: boolean };
export const ADDONS: Addon[] = [
  { id: 'onboarding', en: 'Onboarding', ar: 'التأسيس', basis: 'رسوم تأسيس مرة واحدة', onboarding: true },
  { id: 'cleanup', en: 'Historical Bookkeeping Cleanup', ar: 'تنضيف الدفاتر القديمة', basis: 'حسب الشهور وحجم التراكم' },
  { id: 'inventory', en: 'Inventory Accounting', ar: 'محاسبة المخزون', basis: 'حسب عدد الأصناف وحجم الحركة' },
  { id: 'payroll', en: 'Payroll Processing', ar: 'الرواتب', basis: 'حسب عدد الموظفين' },
  { id: 'tax', en: 'Tax Preparation Support', ar: 'دعم الإقرارات الضريبية', basis: 'حسب الإقرار والدولة' },
  { id: 'budget', en: 'Budgeting & Forecasting Project', ar: 'مشروع موازنة وتوقعات', basis: 'سعر مشروع' },
  { id: 'erp', en: 'ERP Integration', ar: 'ربط نظام ERP', basis: 'رسوم تنفيذ وتكامل' },
  { id: 'urgent', en: 'Urgent Closing', ar: 'إقفال عاجل', basis: 'رسوم خدمة عاجلة متفق عليها' },
];

export const EXTRA_UNITS = [
  { id: 'block', ar: 'كل 100 معاملة زيادة', basis: 'زيادة على الاشتراك' },
  { id: 'bank', ar: 'كل حساب بنكي إضافي', basis: 'رسم شهري إضافي' },
  { id: 'entity', ar: 'كل كيان قانوني إضافي', basis: 'رسم منفصل لكل كيان' },
];

export type Calc = {
  extras: number; extraCost: number;
  priceLo: number; priceHi: number; costLo: number; costHi: number;
  gmWorst: number; gmBest: number; gmMid: number; gpLo: number; gpHi: number;
  txLimit: number; bankLimit: number; entityLimit: number;
  minContractLo: number; minContractHi: number;
  exactGm: number | null; exactGp: number | null;
};

export function calcEstimate(t: Tier, o: {
  blocks: number; banks: number; entities: number;
  unitBlock: number; unitBank: number; unitEntity: number; extraCost: number;
  price: number | null; cost: number | null;
}): Calc {
  const extras = o.blocks * o.unitBlock + o.banks * o.unitBank + o.entities * o.unitEntity;
  const priceLo = t.price[0] + extras;
  const priceHi = t.price[1] + extras;
  const costLo = t.cost[0] + o.extraCost;
  const costHi = t.cost[1] + o.extraCost;
  const gmWorst = (priceLo - costHi) / priceLo;
  const gmBest = (priceHi - costLo) / priceHi;
  const pm = (priceLo + priceHi) / 2;
  const cm = (costLo + costHi) / 2;
  const exact = o.price && o.price > 0 && o.cost !== null && o.cost >= 0;
  return {
    extras, extraCost: o.extraCost, priceLo, priceHi, costLo, costHi,
    gmWorst, gmBest, gmMid: (pm - cm) / pm, gpLo: priceLo - costHi, gpHi: priceHi - costLo,
    txLimit: t.tx + o.blocks * 100, bankLimit: t.banks + o.banks, entityLimit: t.entities + o.entities,
    minContractLo: priceLo * 3, minContractHi: priceHi * 3,
    exactGm: exact ? (o.price! - o.cost!) / o.price! : null,
    exactGp: exact ? o.price! - o.cost! : null,
  };
}

export const fm = (cur: 'EGP' | 'USD', n: number) =>
  cur === 'EGP' ? `EGP ${Math.round(n).toLocaleString('en-US')}` : `$${Math.round(n).toLocaleString('en-US')}`;
export const pct = (x: number) => `${(x * 100).toFixed(1)}%`;

/* ---------- عملاء العينة ---------- */

export type SectorId = 'consulting' | 'marketing' | 'it' | 'trading' | 'ecommerce' | 'realestate' | 'manufacturing' | 'healthcare' | 'finservices';
export type Sector = { id: SectorId; en: string; ar: string; priority: 'مرتفعة' | 'متوسطة' | 'لاحقًا'; why: string };

export const SECTORS: Sector[] = [
  { id: 'consulting', en: 'Consulting & Professional Services', ar: 'الاستشارات والخدمات المهنية', priority: 'مرتفعة', why: 'عمليات متكررة نسبيًا وبنية تكاليف مفهومة' },
  { id: 'marketing', en: 'Marketing & Digital Agencies', ar: 'شركات التسويق والوكالات الرقمية', priority: 'مرتفعة', why: 'فواتير العملاء والموردين ومصاريف المشاريع' },
  { id: 'it', en: 'IT & Software Companies', ar: 'شركات التقنية والبرمجيات', priority: 'مرتفعة', why: 'إيرادات متكررة واشتراكات وتحليل الربحية' },
  { id: 'trading', en: 'Trading & Distribution', ar: 'التجارة والتوزيع', priority: 'مرتفعة', why: 'AP/AR والمخزون وتسويات الموردين' },
  { id: 'ecommerce', en: 'E-commerce', ar: 'التجارة الإلكترونية', priority: 'مرتفعة', why: 'حجم معاملات كبير ومطابقة المدفوعات والطلبات' },
  { id: 'realestate', en: 'Real Estate', ar: 'العقارات', priority: 'متوسطة', why: 'تعقيد أعلى في العقود والإيرادات' },
  { id: 'manufacturing', en: 'Manufacturing', ar: 'التصنيع', priority: 'متوسطة', why: 'تكاليف إنتاج ومخزون وتكاليف غير مباشرة' },
  { id: 'healthcare', en: 'Healthcare', ar: 'الرعاية الصحية', priority: 'لاحقًا', why: 'حساسية البيانات ومتطلبات القطاع' },
  { id: 'finservices', en: 'Financial Services', ar: 'الخدمات المالية', priority: 'لاحقًا', why: 'تنظيم ورقابة أعلى' },
];

export type Client = {
  id: string; name: string; sector: SectorId; market: MarketId; tier: TierId;
  mrr: number; cost: number; tx: number; extrasNote?: string;
  closeDone: number; waitingClient?: boolean; note?: string; costAboveRange?: boolean;
};

export const CLIENTS: Client[] = [
  { id: 'CL-01', name: 'النيل للتجارة والتوزيع', sector: 'trading', market: 'eg', tier: 'growth', mrr: 17500, cost: 6500, tx: 240, closeDone: 4,
    note: 'نفس مثال الوثيقة 8.1: اشتراك 17,500 وتكلفة 6,500' },
  { id: 'CL-02', name: 'دلتا للتسويق الرقمي', sector: 'marketing', market: 'eg', tier: 'essential', mrr: 12000, cost: 3200, tx: 190, closeDone: 4,
    extrasNote: 'اشتراك أساسي 10,000 + 2,000 زيادة معاملات وحساب بنكي (فرضية)' },
  { id: 'CL-03', name: 'القاهرة للتوريدات', sector: 'trading', market: 'eg', tier: 'partner', mrr: 30000, cost: 22000, tx: 780, closeDone: 2, waitingClient: true,
    costAboveRange: true, note: 'تكلفة فوق نطاق الباقة (10,000-16,000) بسبب تدخلات بشرية وتصحيحات وتكاملات كتير' },
  { id: 'CL-04', name: 'إسكندرية للتجارة الإلكترونية', sector: 'ecommerce', market: 'eg', tier: 'growth', mrr: 20000, cost: 7800, tx: 290, closeDone: 3 },
  { id: 'CL-05', name: 'جيزة سوفت', sector: 'it', market: 'eg', tier: 'essential', mrr: 8500, cost: 3250, tx: 90, closeDone: 5 },
  { id: 'CL-06', name: 'عميل تجريبي دولي: استشارات', sector: 'consulting', market: 'intl', tier: 'growth', mrr: 650, cost: 240, tx: 210, closeDone: 4 },
  { id: 'CL-07', name: 'عميل دولي: وكالة تسويق', sector: 'marketing', market: 'intl', tier: 'partner', mrr: 1400, cost: 560, tx: 700, closeDone: 4 },
];

export const CLOSING: { day: number; ar: string; en: string }[] = [
  { day: 3, ar: 'استلام مستندات نهاية الشهر', en: 'Client documents' },
  { day: 5, ar: 'استكمال تسجيل المعاملات', en: 'Entries' },
  { day: 7, ar: 'التسويات والمخصصات', en: 'Adjustments' },
  { day: 8, ar: 'مراجعة ميزان المراجعة', en: 'Trial Balance review' },
  { day: 9, ar: 'مراجعة جودة مستقلة', en: 'Independent QA' },
  { day: 10, ar: 'حزمة الإقفال المالي', en: 'Closing pack' },
  { day: 12, ar: 'التقرير الإداري', en: 'Management report' },
];
/* نقطة الإقفال الحالية في المثال (يوم العمل). مثال، مش تاريخ حقيقي. */
export const CLOSING_TODAY = 8;

/* مثال محفظة الوثيقة 8.2 (10 عملاء في مصر) */
export const DOC_PORTFOLIO = {
  rows: [
    { count: 4, tier: 'Essential', price: 8500 },
    { count: 4, tier: 'Growth', price: 17500 },
    { count: 2, tier: 'Finance Partner', price: 32500 },
  ],
  directCost: 65200,
  fixed: [30000, 45000] as Range,
};

export const KPI_SPEC: { id: string; en: string; ar: string; freq: 'يومي' | 'أسبوعي' | 'شهري'; target?: string }[] = [
  { id: 'mrr', en: 'MRR', ar: 'الإيراد الشهري المتكرر', freq: 'شهري' },
  { id: 'gm', en: 'Gross Margin', ar: 'هامش الربح الإجمالي', freq: 'شهري', target: 'هدف 55-65%' },
  { id: 'cac', en: 'Client Acquisition Cost', ar: 'تكلفة اكتساب العميل', freq: 'شهري' },
  { id: 'retention', en: 'Client Retention', ar: 'الاحتفاظ بالعملاء', freq: 'شهري', target: 'هدف 90%+ سنويًا' },
  { id: 'ontime', en: 'On-Time Delivery', ar: 'التسليم في الموعد', freq: 'أسبوعي', target: 'هدف 95%+' },
  { id: 'rework', en: 'Rework Rate', ar: 'إعادة تنفيذ العمل', freq: 'أسبوعي', target: 'هدف أقل من 5%' },
  { id: 'cpt', en: 'Cost per Transaction', ar: 'تكلفة المعاملة', freq: 'أسبوعي' },
  { id: 'fail', en: 'Agent Failure Rate', ar: 'معدل فشل المهام', freq: 'يومي' },
  { id: 'exc', en: 'Unresolved Exceptions', ar: 'الاستثناءات المفتوحة', freq: 'يومي' },
  { id: 'pend', en: 'Pending Approvals', ar: 'الموافقات المطلوبة منك', freq: 'يومي', target: 'إجراءات مالية بدون موافقة: صفر' },
  { id: 'prof', en: 'Client Profitability', ar: 'ربحية كل عميل', freq: 'شهري' },
];

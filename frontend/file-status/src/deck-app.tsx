import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { FileCard } from '@instinct/files';
import { PackagesView, ClientsView, KpiBoard } from './commercial-views';
import { OpsView } from './ops-views';
import { WorkforceView } from './workforce-views';
import { CLIENTS, fm } from './commercial';
import { OfficeScene, SceneDesk, SceneStatus } from './scene';
import {
  ROLES, DIVISIONS, AGENTS, TASK_STATUSES, TASKS, APPROVALS, MEMORY, DEPTS, ESCALATIONS, FEED, HANDOFFS,
  PHASE1_MAP, AUTH_LEVELS, RULES,
  roleById, agentById, divById, statusById, agentOfRole, totalCost, totalTokens, roleCount, activeCount,
  type Approval, type Role,
} from './blueprint';

/* ==========================================================================
   صفحة المؤسس — على بلاينت شركة العمليات المالية (AI Finance Operations Agency)
   كل الأرقام والطلبات والمهام هنا أمثلة على الهيكل الحقيقي، مش شغل مباشر.
   ========================================================================== */

const COPY = {
  updated: '9 ديسمبر 2026',
  sampleNote:
    'الصفحة دي عرض للهيكل الحقيقي اللي في البلابن: 83 دور مصمم، 20 منهم فعّالين في المرحلة الأولى. الأرقام والمهام والموافقات والعملاء أمثلة لحد ما يبقى فيه عملاء وشغل حقيقي. أسعار الباقات وحدودها وتكاليفها المتوقعة من وثيقة MVP، وهي نطاقات تخطيطية مش أسعار نهائية.',
  deviceNote:
    'قراراتك بتتحفظ على الجهاز ده بس، ومش بتوصل للمساعد لسه. لو فتحت الصفحة من جهاز تاني هتلاقي الطلبات زي ما هي.',
  sessionNote:
    'المتصفح هنا مانع التخزين المحلي، فقراراتك بتفضل في الصفحة دي بس لحد ما تقفلها أو تعمل تحديث. ومش بتوصل للمساعد لسه.',
  structureNote:
    'التبعية محسوبة من هيكل البلابن: رؤساء الأقسام بيرفعوا للمؤسس، ومديري الوحدات بيرفعوا لرئيس القسم، والمتخصصين لمدير وحدتهم.',
  authNote:
    'مستوى الصلاحية لكل دور = أقصى مستوى يقدر يشتغل فيه حسب الجزء 11.1 من البلابن (مستويات 1-4).',
  phase1Note:
    'المرحلة الأولى (الجزء 25) فيها 20 دور منطقي. البلابن بيسميهم بالمهمة (زي AP Processing Agent)، وكل واحد منهم مربوط هنا بالدور المصمم اللي بيقابله.',
  handoffNote: 'التسليمات دي أمثلة مكتوبة للتشغيل: كل تسليم معلّق على مهمة، وبيتشغّل مرة واحدة بالدور. لما مفيش تسليم شغّال كل الناس بتفضل قاعدين — مفيش مشي للزينة.',
  mapNote: 'الخريطة بتعرض 7 مكاتب: المكتب التنفيذي و6 أقسام. الـ 83 دور مش 83 مكتب.',
};

const DECISIONS_KEY = 'hq-decisions-v2';
const HANDOFF_TIMING = { walk: 2600, stand: 2000, rest: 700 };

type Tab = 'founder' | 'packages' | 'clients' | 'ops' | 'agents' | 'structure' | 'tasks' | 'approvals' | 'map';
type Decision = { state: 'approved' | 'rejected'; at: string };
type Decisions = Record<string, Decision>;
type FeedRow = { time: string; text: string; role: string };
type ActiveHandoff = { index: number; phase: 'walk' | 'stand' | 'back'; startedAt: number } | null;

const TABS: { id: Tab; ar: string }[] = [
  { id: 'founder', ar: 'لوحة المؤسس' },
  { id: 'packages', ar: 'الباقات' },
  { id: 'clients', ar: 'العملاء' },
  { id: 'ops', ar: 'العمليات' },
  { id: 'agents', ar: 'الوكلاء' },
  { id: 'structure', ar: 'الهيكل' },
  { id: 'tasks', ar: 'المهام' },
  { id: 'approvals', ar: 'الموافقات' },
  { id: 'map', ar: 'المكتب' },
];

const LEVEL_COLOR: Record<number, string> = { 1: '#7fe0b0', 2: '#3ee0f0', 3: '#ffc46b', 4: '#ff8f8f' };
const RISK_COLOR: Record<string, string> = { 'منخفض': '#7fe0b0', 'متوسط': '#3ee0f0', 'عالي': '#ffc46b', 'حرج': '#ff8f8f' };

function clockNow() {
  return new Date().toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', timeZone: 'Africa/Cairo' });
}
function fmtCost(n: number) {
  return `$${n.toFixed(2)}`;
}
function fmtTokens(n: number) {
  return n >= 1000 ? `${Math.round(n / 1000)} ألف` : String(n);
}
function norm(text: string) {
  return text
    .replace(/[\u064B-\u0652\u0640]/g, '')
    .replace(/[أإآ]/g, 'ا')
    .replace(/ى/g, 'ي')
    .replace(/ة/g, 'ه')
    .toLowerCase();
}
function canStore() {
  if (typeof window === 'undefined') return false;
  try {
    window.localStorage.setItem('__hq_probe__', '1');
    window.localStorage.removeItem('__hq_probe__');
    return true;
  } catch {
    return false;
  }
}
function loadDecisions(): Decisions {
  if (typeof window === 'undefined') return {};
  try {
    const raw = window.localStorage.getItem(DECISIONS_KEY);
    const parsed = raw ? (JSON.parse(raw) as Decisions) : {};
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}
function saveDecisions(value: Decisions) {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(DECISIONS_KEY, JSON.stringify(value));
  } catch {
    /* التخزين مقفول — القرار بيفضل في الصفحة */
  }
}

/* حالة القسم على الخريطة: بانتظار قرارك > فيه تعطّل > قيد العمل > جاهز */
function divStatus(div: string, decided: Decisions): SceneStatus {
  const roles = ROLES.filter((r) => r.div === div && r.active).map((r) => r.id);
  const roleSet = new Set(roles);
  const tasks = TASKS.filter((t) => roleSet.has(t.role));
  const openApproval = APPROVALS.some(
    (a) => !decided[a.id] && a.prep && roleSet.has(a.prep) && a.status === 'بانتظار القرار',
  );
  if (openApproval || tasks.some((t) => t.status === 'pending_approval' || t.status === 'awaiting_client')) return 'waiting';
  if (tasks.some((t) => t.status === 'failed' || t.status === 'escalated')) return 'failed';
  if (tasks.some((t) => t.status === 'in_progress' || t.status === 'validating')) return 'working';
  return 'idle';
}

const STATUS_META: Record<SceneStatus, { label: string; color: string; soft: string }> = {
  working: { label: 'قيد العمل', color: '#3ee0f0', soft: 'rgba(62, 224, 240, 0.13)' },
  idle: { label: 'جاهز', color: '#9db0d6', soft: 'rgba(157, 176, 214, 0.13)' },
  waiting: { label: 'بانتظار ردك', color: '#b79cff', soft: 'rgba(183, 156, 255, 0.16)' },
  failed: { label: 'فيه تعطّل', color: '#ff8f8f', soft: 'rgba(255, 143, 143, 0.14)' },
};

/* ---------- عناصر صغيرة ---------- */

function LevelBadge({ level }: { level: number }) {
  const info = AUTH_LEVELS.find((l) => l.n === level);
  return (
    <span className="hq-lvl" style={{ color: LEVEL_COLOR[level], borderColor: `${LEVEL_COLOR[level]}55`, background: `${LEVEL_COLOR[level]}14` }} title={info?.desc}>
      مستوى {level}
    </span>
  );
}

function RoleChip({ id }: { id: string | null }) {
  if (!id) return <span className="hq-role-chip hq-role-none">مفيش وكيل</span>;
  const role = roleById(id);
  if (!role) return <span className="hq-role-chip">{id}</span>;
  return (
    <span className="hq-role-chip" title={role.en}>
      <b>{role.id}</b> {role.ar}
    </span>
  );
}

function StatusChip({ id }: { id: string }) {
  const s = statusById(id);
  return (
    <span className="hq-tchip" style={{ color: s.color, borderColor: `${s.color}55`, background: `${s.color}14` }}>
      {s.ar}
    </span>
  );
}

/* ==========================================================================
   الصفحة
   ========================================================================== */

export function App() {
  const [tab, setTab] = useState<Tab>('founder');
  const [decisions, setDecisions] = useState<Decisions>(() => loadDecisions());
  const [storageOk] = useState(() => canStore());
  const [feedExtra, setFeedExtra] = useState<FeedRow[]>([]);
  const [memQuery, setMemQuery] = useState('');
  const [memOpen, setMemOpen] = useState(false);
  const [roleQuery, setRoleQuery] = useState('');
  const [activeOnly, setActiveOnly] = useState(false);
  const [openRole, setOpenRole] = useState<string | null>(null);
  const [taskFilter, setTaskFilter] = useState<string>('all');
  const [handoff, setHandoff] = useState<ActiveHandoff>(null);
  const [liveFeed, setLiveFeed] = useState<FeedRow | null>(null);
  const [waiting, setWaiting] = useState(0);
  const queueRef = useRef<number[]>([]);
  const playingRef = useRef(false);
  const startedRef = useRef(false);
  const timerRef = useRef<number[]>([]);
  const memRef = useRef<HTMLElement>(null);

  useEffect(() => {
    saveDecisions(decisions);
  }, [decisions]);

  /* التسليم على خريطة المكتب: واحد في المرة، وكل تسليم معلّق على مهمة.
     مفيش لوب زينة: التسليمات اللي في البيانات بتتشغّل مرة واحدة بالدور،
     ولما تخلص كل الناس بتقعد في مكانها. اللي عايز يشوف تسليم تاني بيدوس عليه. */
  const clearTimers = useCallback(() => {
    timerRef.current.forEach((t) => window.clearTimeout(t));
    timerRef.current = [];
  }, []);

  const playNext = useCallback(() => {
    clearTimers();
    const index = queueRef.current.shift();
    setWaiting(queueRef.current.length);
    if (index === undefined) {
      playingRef.current = false;
      setHandoff(null);
      return;
    }
    playingRef.current = true;
    const h = HANDOFFS[index];
    const from = divById(h.from);
    setHandoff({ index, phase: 'walk', startedAt: Date.now() });
    setLiveFeed({ time: clockNow(), text: `${from?.ar ?? ''} سلّمت ${h.what} — ${h.task}`, role: from?.ar ?? '' });
    const push = (ms: number, fn: () => void) => timerRef.current.push(window.setTimeout(fn, ms));
    push(HANDOFF_TIMING.walk, () => setHandoff({ index, phase: 'stand', startedAt: Date.now() }));
    push(HANDOFF_TIMING.walk + HANDOFF_TIMING.stand, () => setHandoff({ index, phase: 'back', startedAt: Date.now() }));
    push(HANDOFF_TIMING.walk * 2 + HANDOFF_TIMING.stand, () => setHandoff(null));
    push(HANDOFF_TIMING.walk * 2 + HANDOFF_TIMING.stand + HANDOFF_TIMING.rest, () => playNext());
  }, [clearTimers]);

  const startHandoffs = useCallback(
    (indices: number[]) => {
      clearTimers();
      queueRef.current = [...indices];
      playingRef.current = false;
      setHandoff(null);
      setWaiting(queueRef.current.length);
      playNext();
    },
    [clearTimers, playNext],
  );

  useEffect(() => {
    if (typeof window === 'undefined') return;
    if (startedRef.current) return;
    startedRef.current = true;
    startHandoffs(HANDOFFS.map((_, i) => i));
    return () => {
      clearTimers();
      playingRef.current = false;
      startedRef.current = false;
    };
  }, [startHandoffs, clearTimers]);

  useEffect(() => {
    if (!memOpen || !memRef.current) return;
    if (typeof window !== 'undefined' && window.innerWidth < 1020) {
      memRef.current.scrollIntoView({ block: 'center', behavior: 'smooth' });
    }
  }, [memOpen]);

  const approvalState = (a: Approval) => {
    const d = decisions[a.id];
    if (!d) return { status: a.status, exec: a.exec, at: a.decidedAt };
    if (d.state === 'approved') return { status: 'موافَق عليه', exec: 'جاهز للتنفيذ', at: d.at };
    return { status: 'مرفوض', exec: 'متوقف', at: d.at };
  };

  const pendingApprovals = APPROVALS.filter((a) => approvalState(a).status === 'بانتظار القرار');
  const openTasks = TASKS.filter((t) => !['completed', 'archived', 'cancelled', 'rejected'].includes(t.status));
  const escalated = TASKS.filter((t) => t.status === 'escalated' || t.status === 'failed').length;
  const failedTasks = TASKS.filter((t) => t.status === 'failed').length;
  const alerts = AGENTS.reduce((s, a) => s + a.alerts, 0);
  const successAvg = Math.round(AGENTS.reduce((s, a) => s + a.success, 0) / AGENTS.length);
  const egC = CLIENTS.filter((c) => c.market === 'eg');
  const inC = CLIENTS.filter((c) => c.market === 'intl');
  const gmOf = (rs: typeof CLIENTS) => rs.reduce((x, r) => x + r.mrr - r.cost, 0) / rs.reduce((x, r) => x + r.mrr, 0);
  const overviewKpis = [
    { id: 'clients', ar: 'عملاء نشطين', value: String(CLIENTS.length), delta: '', sub: `${egC.length} مصر و${inC.length} دولي (عينة)` },
    { id: 'mrr', ar: 'إيراد شهري متكرر', value: fm('EGP', egC.reduce((x, r) => x + r.mrr, 0)), delta: '', sub: `مصر. دولي ${fm('USD', inC.reduce((x, r) => x + r.mrr, 0))}. العملتين مش بتتجمع` },
    { id: 'contracts', ar: 'عقود جديدة', value: '2', delta: '', sub: 'هذا الشهر (نموذجي)' },
    { id: 'cash', ar: 'المركز النقدي', value: 'مش مُدخل', delta: '', sub: 'مفيش رقم في الوثيقة' },
    { id: 'cost', ar: 'تكاليف التشغيل', value: 'EGP 30,000 – 45,000', delta: '', sub: 'ثابتة مفترضة من الوثيقة، مش مؤكدة' },
    { id: 'margin', ar: 'هامش الربح الإجمالي', value: `${(gmOf(egC) * 100).toFixed(1)}%`, delta: '', sub: `مصر. دولي ${(gmOf(inC) * 100).toFixed(1)}%. هدف الوثيقة 55-65%` },
  ];
  const exceptionsOpen = TASKS.filter((t) => t.status === 'blocked' || t.status === 'escalated').length;
  const failRate = 100 - AGENTS.reduce((x, a) => x + a.success, 0) / AGENTS.length;
  const deviceNote = storageOk ? COPY.deviceNote : COPY.sessionNote;

  const decide = (a: Approval, state: 'approved' | 'rejected') => {
    const at = clockNow();
    setDecisions((prev) => ({ ...prev, [a.id]: { state, at } }));
    const role = a.prep ? roleById(a.prep) : null;
    setFeedExtra((prev) =>
      [
        {
          time: at,
          text: `${a.id}: ${state === 'approved' ? 'موافقتك على' : 'رفضك لـ'} ${a.activity}`,
          role: role?.ar ?? 'قرار مؤسس',
        },
        ...prev,
      ].slice(0, 6),
    );
  };

  const roleMatches = (r: Role) => {
    const q = norm(roleQuery.trim());
    if (activeOnly && !r.active) return false;
    if (!q) return true;
    return norm(`${r.id} ${r.ar} ${r.en} ${r.unit} ${divById(r.div)?.ar ?? ''}`).includes(q);
  };

  const memResults = useMemo(() => {
    const q = norm(memQuery.trim());
    if (!q) return MEMORY;
    return MEMORY.filter((m) => {
      const role = roleById(m.role);
      return norm(`${m.note} ${role?.id ?? ''} ${role?.ar ?? ''}`).includes(q);
    });
  }, [memQuery]);

  const sceneDesks: SceneDesk[] = [
    ...DIVISIONS.filter((d) => d.id !== 'exec').map((d) => ({
      id: d.id,
      short: d.ar,
      status: divStatus(d.id, decisions),
      accent: STATUS_META[divStatus(d.id, decisions)].color,
      manager: false,
      plant: d.id === 'fo' || d.id === 'ta',
    })),
    {
      id: 'exec',
      short: 'المكتب التنفيذي',
      status: divStatus('exec', decisions),
      accent: STATUS_META[divStatus('exec', decisions)].color,
      manager: true,
      plant: false,
    },
  ];
  const sceneLinks: [number, number][] = [
    [6, 0],
    [6, 3],
    [3, 4],
    [0, 1],
    [1, 2],
    [5, 6],
  ];
  const feedRows: { row: FeedRow; live: boolean }[] = [
    ...feedExtra.map((row) => ({ row, live: true })),
    ...(liveFeed ? [{ row: liveFeed, live: true }] : []),
    ...FEED.map((row) => ({ row, live: false })),
  ];

  return (
    <FileCard lang="ar" dir="rtl">
      <div className="hq">
        <header className="hq-top">
          <div className="hq-brand">
            <div className="hq-mark2">AI</div>
            <div>
              <h1 className="hq-title">وكالة العمليات المالية</h1>
              <p className="hq-sub">لوحة المؤسس — على بلاينت الشركة الأساسي</p>
            </div>
          </div>

          <div className="hq-top-side">
            <ul className="hq-stats">
              <li>
                <span className="hq-stat-n">{AGENTS.length}</span>
                <span className="hq-stat-l">وكيل نشط</span>
              </li>
              <li>
                <span className="hq-stat-n">{openTasks.length}</span>
                <span className="hq-stat-l">مهام مفتوحة</span>
              </li>
              <li>
                <button type="button" className="hq-stat-btn" onClick={() => setTab('approvals')} aria-label="افتح الموافقات">
                  <span className="hq-stat-n hq-stat-wait">{pendingApprovals.length}</span>
                  <span className="hq-stat-l">بانتظار موافقتك</span>
                </button>
              </li>
              <li>
                <span className="hq-stat-n hq-stat-cost">
                  <span dir="ltr">{fmtCost(totalCost)}</span>
                </span>
                <span className="hq-stat-l">تكلفة الوكلاء</span>
              </li>
            </ul>
            <button type="button" className="hq-ghost" onClick={() => setMemOpen((v) => !v)} aria-label="بحث في الذاكرة">
              <svg viewBox="0 0 20 20" width="16" height="16" aria-hidden="true">
                <circle cx="9" cy="9" r="5.6" fill="none" stroke="currentColor" strokeWidth="1.6" />
                <path d="M13.2 13.2L17 17" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
              </svg>
              <span>بحث في الذاكرة</span>
            </button>
          </div>
        </header>

        <p className="hq-note">
          <span className="hq-note-tag">نموذج</span>
          {COPY.sampleNote}
        </p>

        <nav className="hq-tabs" aria-label="أقسام اللوحة">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              className="hq-tab"
              data-active={tab === t.id ? 'true' : undefined}
              onClick={() => setTab(t.id)}
              aria-current={tab === t.id ? 'page' : undefined}
            >
              {t.ar}
            </button>
          ))}
        </nav>

        {memOpen && (
          <section className="hq-mem" ref={memRef} aria-label="بحث في الذاكرة">
            <div className="hq-mem-head">
              <h2 className="hq-h2">ذاكرة الوكلاء</h2>
              <button type="button" className="hq-x" onClick={() => setMemOpen(false)} aria-label="إغلاق البحث">
                ×
              </button>
            </div>
            <input
              className="hq-mem-input"
              type="search"
              value={memQuery}
              onChange={(e) => setMemQuery(e.target.value)}
              placeholder="مثال: التسوية، التسعير، أرصدة الافتتاح"
              aria-label="دوّر في ذاكرة الوكلاء"
              autoComplete="off"
            />
            <p className="hq-mem-count">
              {memQuery.trim()
                ? memResults.length
                  ? `${memResults.length} نتيجة لكلمة «${memQuery.trim()}»`
                  : `مفيش نتيجة لكلمة «${memQuery.trim()}»`
                : `${memResults.length} ملاحظة في ذاكرة الوكلاء`}
            </p>
            {memResults.length > 0 ? (
              <ul className="hq-mem-list">
                {memResults.map((m) => (
                  <li key={m.id}>
                    <span className="hq-mem-desk">{roleById(m.role)?.id} · {roleById(m.role)?.ar}</span>
                    {m.note}
                    <span className="hq-mem-date">{m.date}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="hq-hint">جرّب كلمة تانية، زي «التسوية» أو «التسعير» أو «الأرصدة».</p>
            )}
          </section>
        )}

        {tab === 'founder' && (
          <div className="hq-view">
            <section className="hq-rules" aria-label="قواعد التشغيل">
              <h2 className="hq-h2">قواعد التشغيل التلاتة</h2>
              <ul>
                {RULES.map((r) => (
                  <li key={r.n}>
                    <span className="hq-rule-n">{r.n}</span>
                    <span className="hq-rule-body">
                      <b>{r.ar}</b>
                      <span>{r.desc}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </section>

            <section className="hq-card2" aria-label="نظرة الشركة">
              <h2 className="hq-h2">نظرة الشركة</h2>
              <ul className="hq-kpis">
                {overviewKpis.map((k) => (
                  <li key={k.id}>
                    <span className="hq-kpi-l">{k.ar}</span>
                    <span className="hq-kpi-v">{/^[A-Z$\d]/.test(k.value) ? <span dir="ltr">{k.value}</span> : k.value}</span>
                    <span className="hq-kpi-d">
                      <span dir="ltr" data-dir={k.delta.startsWith('−') ? 'down' : 'up'}>{k.delta}</span>
                      <span className="hq-kpi-sub">{k.sub}</span>
                    </span>
                  </li>
                ))}
              </ul>
            </section>

            <KpiBoard pending={pendingApprovals.length} exceptions={exceptionsOpen} failRate={failRate} />

            <div className="hq-two">
              <section className="hq-card2" aria-label="أداء الأقسام">
                <h2 className="hq-h2">أداء الأقسام</h2>
                <div className="hq-scroll">
                  <table className="hq-table">
                    <thead>
                      <tr>
                        <th>القسم</th>
                        <th>المؤشر</th>
                        <th>مهام</th>
                        <th>تكلفة</th>
                        <th>انحراف</th>
                        <th>تقرير الرئيس</th>
                      </tr>
                    </thead>
                    <tbody>
                      {DEPTS.map((d) => (
                        <tr key={d.div}>
                          <td>{divById(d.div)?.ar}</td>
                          <td>
                            <span className="hq-cell-kpi">{d.value}</span> <span className="hq-cell-sub">{d.kpi}</span>
                          </td>
                          <td>{d.tasks}</td>
                          <td dir="ltr">{d.cost ? fmtCost(d.cost) : '—'}</td>
                          <td>{d.dev}</td>
                          <td>
                            <span className="hq-rep" data-state={d.report === 'جاهز' ? 'ok' : d.report === 'مش مفعّل' ? 'off' : 'late'}>
                              {d.report}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>

              <section className="hq-card2" aria-label="الموافقات والتصعيد">
                <h2 className="hq-h2">موافقات وتصعيد</h2>
                <ul className="hq-esc">
                  {ESCALATIONS.map((e) => (
                    <li key={e.id}>
                      <span className="hq-esc-n">{e.count}</span>
                      <span className="hq-esc-body">
                        <b>{e.kind}</b>
                        <span>{e.note}</span>
                      </span>
                    </li>
                  ))}
                </ul>
                <p className="hq-hint">
                  {escalated} مهمة مصعدة أو فاشلة، و{failedTasks} منها فاشلة. الموافقات المستنية قرارك في تاب الموافقات.
                </p>
              </section>
            </div>

            <section className="hq-card2" aria-label="القوى العاملة من الوكلاء">
              <h2 className="hq-h2">القوى العاملة من الوكلاء</h2>
              <div className="hq-wf">
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v">{AGENTS.filter((a) => a.status === 'نشط').length}</span>
                  <span className="hq-kpi-l">وكيل نشط</span>
                </div>
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v">0</span>
                  <span className="hq-kpi-l">وكيل موقوف</span>
                </div>
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v">{successAvg}%</span>
                  <span className="hq-kpi-l">متوسط نسبة النجاح</span>
                </div>
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v">{failedTasks}</span>
                  <span className="hq-kpi-l">مهام فاشلة</span>
                </div>
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v">{alerts}</span>
                  <span className="hq-kpi-l">تنبيهات</span>
                </div>
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v" dir="ltr">{fmtCost(totalCost)}</span>
                  <span className="hq-kpi-l">تكلفة الوكلاء / شهر</span>
                </div>
              </div>
              <div className="hq-scroll">
                <table className="hq-table">
                  <thead>
                    <tr>
                      <th>الوكيل</th>
                      <th>الأدوار اللي بيغطيها</th>
                      <th>نجاح</th>
                      <th>تكلفة</th>
                      <th>مهام فاشلة</th>
                      <th>تنبيهات</th>
                    </tr>
                  </thead>
                  <tbody>
                    {AGENTS.map((a) => (
                      <tr key={a.id}>
                        <td>
                          <b>{a.id}</b> {a.ar}
                        </td>
                        <td>
                          <span className="hq-agent-roles">
                            {a.roles.map((rid) => (
                              <span key={rid} className="hq-role-chip">
                                {rid}
                              </span>
                            ))}
                          </span>
                        </td>
                        <td>{a.success}%</td>
                        <td dir="ltr">{fmtCost(a.cost)}</td>
                        <td>{a.failed}</td>
                        <td>{a.alerts}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="hq-hint">
                {AGENTS.length} وكيل بيغطوا {activeCount} دور فعّال — الدور الوظيفة مش الوكيل. إجمالي التوكن: {fmtTokens(totalTokens)}.
              </p>
            </section>

            <section className="hq-card2" aria-label="آخر النشاط">
              <h2 className="hq-h2">آخر النشاط</h2>
              <ol className="hq-feed-list">
                {feedRows.slice(0, 10).map(({ row, live }, i) => (
                  <li key={`${row.time}-${i}`} className={live ? 'hq-feed-live' : undefined}>
                    <span className="hq-feed-time">{row.time}</span>
                    <span className="hq-feed-dot" aria-hidden="true" />
                    <span className="hq-feed-text">
                      {row.text}
                      <span className="hq-feed-desk">{row.role}</span>
                    </span>
                  </li>
                ))}
              </ol>
            </section>
          </div>
        )}

        {tab === 'packages' && <PackagesView />}
        {tab === 'clients' && <ClientsView />}
        {tab === 'ops' && <OpsView />}

        {tab === 'agents' && <WorkforceView />}

        {tab === 'structure' && (
          <div className="hq-view">
            <section className="hq-card2" aria-label="ملخص الهيكل">
              <div className="hq-struct-head">
                <h2 className="hq-h2">الهيكل التنظيمي</h2>
                <div className="hq-struct-filters">
                  <input
                    className="hq-mem-input"
                    type="search"
                    value={roleQuery}
                    onChange={(e) => setRoleQuery(e.target.value)}
                    placeholder="دوّر على دور أو قسم"
                    aria-label="بحث في الأدوار"
                  />
                  <button type="button" className="hq-toggle" data-on={activeOnly ? 'true' : undefined} onClick={() => setActiveOnly((v) => !v)}>
                    الفعّال بس
                  </button>
                </div>
              </div>
              <div className="hq-wf">
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v">{roleCount}</span>
                  <span className="hq-kpi-l">دور مصمم</span>
                </div>
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v">{activeCount}</span>
                  <span className="hq-kpi-l">فعّال (المرحلة 1)</span>
                </div>
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v">{roleCount - activeCount}</span>
                  <span className="hq-kpi-l">مخطط</span>
                </div>
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v">{DIVISIONS.length}</span>
                  <span className="hq-kpi-l">قسم + مكتب تنفيذي</span>
                </div>
                <div className="hq-wf-cell">
                  <span className="hq-kpi-v">{AGENTS.length}</span>
                  <span className="hq-kpi-l">وكيل بيغطي الفعّال</span>
                </div>
              </div>
              <p className="hq-hint">{COPY.phase1Note}</p>
              <p className="hq-hint">{COPY.structureNote}</p>
              <p className="hq-hint">{COPY.authNote}</p>
            </section>

            {DIVISIONS.map((d) => {
              const divRoles = ROLES.filter((r) => r.div === d.id && roleMatches(r));
              if (!divRoles.length) return null;
              const units = Array.from(new Set(divRoles.map((r) => r.unit)));
              return (
                <section className="hq-card2 hq-div" key={d.id} aria-label={d.ar}>
                  <div className="hq-div-head">
                    <h2 className="hq-h2">{d.ar}</h2>
                    <span className="hq-div-en">{d.en}</span>
                    <span className="hq-div-count">
                      {divRoles.filter((r) => r.active).length} فعّال / {divRoles.length}
                    </span>
                  </div>
                  {units.map((u) => (
                    <div className="hq-unit" key={u}>
                      <h3 className="hq-unit-h">{u}</h3>
                      <ul className="hq-roles">
                        {divRoles
                          .filter((r) => r.unit === u)
                          .map((r) => {
                            const agent = agentById(r.agent);
                            const open = openRole === r.id;
                            return (
                              <li key={r.id} className="hq-role" data-open={open ? 'true' : undefined}>
                                <button
                                  type="button"
                                  className="hq-role-btn"
                                  onClick={() => setOpenRole(open ? null : r.id)}
                                  aria-expanded={open}
                                >
                                  <span className="hq-role-id">{r.id}</span>
                                  <span className="hq-role-names">
                                    <b>{r.ar}</b>
                                    <span>{r.en}</span>
                                  </span>
                                  <LevelBadge level={r.auth} />
                                  <span className="hq-role-state" data-active={r.active ? 'true' : undefined}>
                                    {r.active ? 'فعّال' : 'مخطط'}
                                  </span>
                                  <span className="hq-role-agent">
                                    {r.active ? (agent ? agent.id : '—') : '—'}
                                  </span>
                                </button>
                                {open && (
                                  <div className="hq-role-body">
                                    <p>
                                      <span className="hq-lbl">يتبع:</span>{' '}
                                      {r.reportsTo.startsWith('المؤسس') ? r.reportsTo : `${r.reportsTo} — ${roleById(r.reportsTo)?.ar ?? ''}`}
                                    </p>
                                    <p>
                                      <span className="hq-lbl">الوحدة:</span> {r.unit}
                                    </p>
                                    <p>
                                      <span className="hq-lbl">الصلاحية:</span> مستوى {r.auth} — {AUTH_LEVELS.find((l) => l.n === r.auth)?.desc}
                                    </p>
                                    <p>
                                      <span className="hq-lbl">الوكيل:</span>{' '}
                                      {agent ? `${agent.id} — ${agent.ar} (بيغطي ${agent.roles.length} دور)` : 'لسه مش مفعّل في المرحلة الأولى'}
                                    </p>
                                    <p>
                                      <span className="hq-lbl">المهام:</span>{' '}
                                      {TASKS.filter((t) => t.role === r.id).length || 'مفيش مهام مسندة'}
                                    </p>
                                  </div>
                                )}
                              </li>
                            );
                          })}
                      </ul>
                    </div>
                  ))}
                </section>
              );
            })}

            <section className="hq-card2" aria-label="ترتيب المرحلة الأولى">
              <h2 className="hq-h2">المرحلة الأولى بالترتيب (الجزء 25)</h2>
              <ol className="hq-phase">
                {PHASE1_MAP.map((p) => (
                  <li key={p.n}>
                    <span className="hq-phase-n">{p.n}</span>
                    <span className="hq-phase-label">{p.label}</span>
                    <span className="hq-phase-role">
                      {p.id} — {roleById(p.id)?.ar}
                    </span>
                    <span className="hq-phase-agent">{agentOfRole(p.id) ?? '—'}</span>
                  </li>
                ))}
              </ol>
            </section>
          </div>
        )}

        {tab === 'tasks' && (
          <div className="hq-view">
            <section className="hq-card2" aria-label="حالات المهام">
              <h2 className="hq-h2">دورة حياة المهمة (الجزء 12.2)</h2>
              <ul className="hq-tchips">
                <li>
                  <button type="button" className="hq-tchip-btn" data-on={taskFilter === 'all' ? 'true' : undefined} onClick={() => setTaskFilter('all')}>
                    الكل ({TASKS.length})
                  </button>
                </li>
                {TASK_STATUSES.map((s) => {
                  const n = TASKS.filter((t) => t.status === s.id).length;
                  return (
                    <li key={s.id}>
                      <button
                        type="button"
                        className="hq-tchip-btn"
                        data-on={taskFilter === s.id ? 'true' : undefined}
                        style={taskFilter === s.id ? { borderColor: s.color, color: s.color } : undefined}
                        onClick={() => setTaskFilter(s.id)}
                      >
                        {s.ar} ({n})
                      </button>
                    </li>
                  );
                })}
              </ul>
              <p className="hq-hint">14 حالة من البلابن: 8 في الدورة الأساسية + 6 إضافية. كل مهمة ليها مالك وموعد وأولوية ومدخلات ومخرجات وقاعدة موافقة.</p>
            </section>

            <div className="hq-tasklist">
              {TASKS.filter((t) => taskFilter === 'all' || t.status === taskFilter).map((t) => {
                const role = roleById(t.role);
                const agent = agentById(role?.agent ?? null);
                return (
                  <article className="hq-task" key={t.id}>
                    <header className="hq-task-head">
                      <span className="hq-task-id">{t.id}</span>
                      <h3 className="hq-task-title">{t.title}</h3>
                      <StatusChip id={t.status} />
                    </header>
                    <div className="hq-task-meta">
                      <span>
                        <span className="hq-lbl">المالك:</span> {role?.id} — {role?.ar} ({agent?.id ?? 'مفيش وكيل'})
                      </span>
                      <span>
                        <span className="hq-lbl">الاستحقاق:</span> {t.due}
                      </span>
                      <span>
                        <span className="hq-lbl">الأولوية:</span> {t.prio}
                      </span>
                      <span>
                        <span className="hq-lbl">الصلاحية:</span> مستوى {role?.auth}
                      </span>
                    </div>
                    <div className="hq-task-cols">
                      <div>
                        <span className="hq-lbl">مدخلات مطلوبة</span>
                        <ul>
                          {t.inputs.map((x) => (
                            <li key={x}>{x}</li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <span className="hq-lbl">مخرجات متوقعة</span>
                        <ul>
                          {t.outputs.map((x) => (
                            <li key={x}>{x}</li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <span className="hq-lbl">قاعدة الموافقة</span>
                        <p>{t.approval}</p>
                        {t.note && <p className="hq-task-note">{t.note}</p>}
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          </div>
        )}

        {tab === 'approvals' && (
          <div className="hq-view">
            <section className="hq-card2" aria-label="قواعد الموافقة">
              <h2 className="hq-h2">الموافقات (الجزء 11.2 و11.3)</h2>
              <div className="hq-check" data-ok={APPROVALS.every((a) => !a.prep || !a.reviewerActive || agentOfRole(a.prep) !== agentOfRole(a.reviewerActive)) ? 'true' : 'false'}>
                <span className="hq-check-dot" aria-hidden="true" />
                <span>
                  التحقق: مفيش وكيل بيراجع شغله — {APPROVALS.filter((a) => a.prep && a.reviewerActive && agentOfRole(a.prep) !== agentOfRole(a.reviewerActive)).length} موافقة بمراجع مستقل،{' '}
                  {APPROVALS.filter((a) => !a.prep).length} بتحويل بشري بحت.
                </span>
              </div>
              <p className="hq-hint">
                كل بطاقة بتعرض التلات أطراف: الوكيل المجهّز، الوكيل المراجع، وجهة الموافقة. المستوى 3 و4 مبيتنفّذوش غير بموافقة المؤسس أو ممثل العميل أو محترف مرخّص.
              </p>
              <p className="hq-device-note">
                <span className="hq-device-tag">{storageOk ? 'على جهازك' : 'مؤقت'}</span>
                {deviceNote}
              </p>
            </section>

            <div className="hq-apr-list2">
              {APPROVALS.map((a) => {
                const st = approvalState(a);
                const pending = st.status === 'بانتظار القرار';
                const prepAgent = agentOfRole(a.prep);
                const revAgent = agentOfRole(a.reviewerActive);
                return (
                  <article className="hq-apr2" key={a.id} data-pending={pending ? 'true' : undefined}>
                    <header className="hq-apr2-head">
                      <span className="hq-apr2-id">{a.id}</span>
                      <h3 className="hq-apr2-title">{a.activity}</h3>
                      <LevelBadge level={a.level} />
                      <span className="hq-apr2-status" data-state={st.status === 'موافَق عليه' ? 'ok' : st.status === 'مرفوض' ? 'no' : 'wait'}>
                        {st.status}
                      </span>
                    </header>

                    <div className="hq-parties">
                      <div>
                        <span className="hq-lbl">الوكيل المجهّز</span>
                        <RoleChip id={a.prep} />
                        <span className="hq-party-agent">{prepAgent ?? 'مفيش وكيل مفعّل'}</span>
                      </div>
                      <div>
                        <span className="hq-lbl">الوكيل المراجع</span>
                        <RoleChip id={a.reviewerActive} />
                        <span className="hq-party-agent">
                          {revAgent ?? 'مفيش وكيل مفعّل'}
                          {a.review ? ` · المصمم ${a.review}` : ''}
                        </span>
                      </div>
                      <div>
                        <span className="hq-lbl">جهة الموافقة</span>
                        <span className="hq-auth">{a.authority}</span>
                        <span className="hq-party-agent">{a.who}</span>
                      </div>
                    </div>

                    <div className="hq-apr2-meta">
                      <span>
                        <span className="hq-lbl">المبلغ:</span> {a.amount ? <span dir="ltr">{`$${a.amount.toLocaleString('en-US')}`}</span> : 'مفيش مبلغ'}
                      </span>
                      <span>
                        <span className="hq-lbl">المخاطر:</span>{' '}
                        <b style={{ color: RISK_COLOR[a.risk] ?? '#eaf1ff' }}>{a.risk}</b>
                      </span>
                      <span>
                        <span className="hq-lbl">الدليل:</span> {a.evidence}
                      </span>
                      <span>
                        <span className="hq-lbl">قرار:</span> {st.at ?? 'لسه'}
                      </span>
                      <span>
                        <span className="hq-lbl">التنفيذ:</span> {st.exec}
                      </span>
                    </div>

                    {a.conflict && <p className="hq-warn">نفس الوكيل بيعمل الدورين، فمينفعش يراجع شغله — المراجعة اتحوّلت لمكتب المخاطر.</p>}
                    {a.note && !a.conflict && <p className="hq-task-note">{a.note}</p>}
                    {a.level >= 3 && (
                      <p className="hq-lvl-note">
                        مستوى {a.level}: محتاج {a.who} — مش تنفيذ ذاتي.
                      </p>
                    )}

                    {pending ? (
                      <div className="hq-apr2-actions">
                        <button type="button" className="hq-btn hq-btn-ok" onClick={() => decide(a, 'approved')}>
                          موافقة
                        </button>
                        <button type="button" className="hq-btn hq-btn-no" onClick={() => decide(a, 'rejected')}>
                          رفض
                        </button>
                      </div>
                    ) : (
                      <div className="hq-apr2-actions">
                        <button
                          type="button"
                          className="hq-undo"
                          onClick={() =>
                            setDecisions((prev) => {
                              const next = { ...prev };
                              delete next[a.id];
                              return next;
                            })
                          }
                        >
                          تراجع عن القرار
                        </button>
                      </div>
                    )}
                  </article>
                );
              })}
            </div>
          </div>
        )}

        {tab === 'map' && (
          <div className="hq-view">
            <section className="hq-card2" aria-label="خريطة المكتب">
              <div className="hq-stage-head">
                <h2 className="hq-h2">خريطة المكتب</h2>
                <span className="hq-stage-hint">7 مكاتب: المكتب التنفيذي و6 أقسام</span>
              </div>
              <p className="hq-hint">{COPY.mapNote}</p>
              <div className={`hq-ho-live${handoff ? ' is-live' : ''}`} role="status" aria-live="polite">
                <span className="hq-ho-live-dot" aria-hidden="true" />
                {handoff ? (
                  <>
                    <span className="hq-ho-live-tag">تسليم شغّال دلوقتي</span>
                    <span className="hq-ho-live-what">
                      {divById(HANDOFFS[handoff.index].from)?.ar} ← {divById(HANDOFFS[handoff.index].to)?.ar} ·{' '}
                      {HANDOFFS[handoff.index].what} · {HANDOFFS[handoff.index].task}
                    </span>
                    <span className="hq-ho-live-phase">
                      {handoff.phase === 'walk' ? 'في الطريق' : handoff.phase === 'stand' ? 'بيسلّم' : 'راجع مكتبه'}
                    </span>
                  </>
                ) : (
                  <>
                    <span className="hq-ho-live-tag">مفيش تسليم شغّال</span>
                    <span className="hq-ho-live-what">
                      كل الناس قاعدين في مكاتبهم. الحركة بتبدأ بس لما يبقى فيه تسليم بين مكتبين من البيانات.
                    </span>
                  </>
                )}
                {waiting > 0 && <span className="hq-ho-live-wait">وفي {waiting} تسليم مستني دوره</span>}
              </div>
              <div className="hq-scene">
                <div className="hq-scene-wide">
                  <OfficeScene
                    variant="wide"
                    desks={sceneDesks}
                    links={sceneLinks}
                    handoffs={HANDOFFS}
                    handoff={handoff}
                    selectedId={null}
                    onSelect={(id) => {
                      const d = divById(id);
                      if (d) setTab('structure');
                    }}
                  />
                </div>
                <div className="hq-scene-phone">
                  <OfficeScene
                    variant="phone"
                    desks={sceneDesks}
                    links={sceneLinks}
                    handoffs={HANDOFFS}
                    handoff={handoff}
                    selectedId={null}
                    onSelect={() => setTab('structure')}
                  />
                </div>
              </div>
              <ul className="hq-legend">
                <li>
                  <span className="hq-dot" style={{ background: STATUS_META.working.color }} />
                  قيد العمل
                </li>
                <li>
                  <span className="hq-dot" style={{ background: STATUS_META.idle.color }} />
                  جاهز
                </li>
                <li>
                  <span className="hq-dot" style={{ background: STATUS_META.waiting.color }} />
                  بانتظار ردك
                </li>
                <li>
                  <span className="hq-dot" style={{ background: STATUS_META.failed.color }} />
                  فيه تعطّل
                </li>
                <li className="hq-legend-envoy">
                  <span className="hq-dot" style={{ background: '#7ee7f5' }} />
                  موظف رايح قسم تاني على مهمة
                </li>
              </ul>
              <p className="hq-legend-note">{COPY.handoffNote}</p>
              <ul className="hq-handoffs">
                {HANDOFFS.map((h, i) => (
                  <li key={h.id} className={handoff?.index === i ? 'is-playing' : undefined}>
                    <span className="hq-ho-pair">
                      {divById(h.from)?.ar} ← {divById(h.to)?.ar}
                    </span>
                    <span className="hq-ho-what">{h.what}</span>
                    <span className="hq-ho-task">{h.task}</span>
                    <button type="button" className="hq-ho-play" onClick={() => startHandoffs([i])}>
                      شغّل التسليم
                    </button>
                  </li>
                ))}
              </ul>
              <button
                type="button"
                className="hq-ho-replay"
                onClick={() => startHandoffs(HANDOFFS.map((_, i) => i))}
              >
                شغّل التسليمات التلاتة من الأول
              </button>
            </section>
          </div>
        )}

        <footer className="hq-footer">
          <p>
            اللوحة دي عرض لهيكل البلابن (83 دور مصمم، 20 فعّال في المرحلة 1) بأرقام ومهام وموافقات نموذجية. مفيش اتصال
            مباشر بالوكلاء من الصفحة، والقرارات بتتحفظ على جهازك بس. آخر تحديث: {COPY.updated}.
          </p>
        </footer>
      </div>
    </FileCard>
  );
}

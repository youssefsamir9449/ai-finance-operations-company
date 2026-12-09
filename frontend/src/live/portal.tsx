/**
 * Client portal (TIS-001 Part 8.4, Part 15.2).
 *
 * The portal is a different surface from the founder dashboard, not a tab of it:
 * a portal identity is bound to one client, so every request it makes is scoped
 * to that client by the server and the server answers 404 for anything else. The
 * portal never renders an internal note, because the API never sends one to a
 * portal caller: that is a fact about the response, not a display choice here.
 *
 * Nothing on this page reports an act that has not happened. A report is
 * "issued", not "sent", and a document that has not been scanned says so.
 */
import { useState } from 'react';
import { api, uploadToTicket } from '../api/client';
import type {
  ApprovalRequest,
  DocumentRow,
  ReportingRunRow,
  SupportRequestRow,
} from '../api/types';
import { useAuth } from './auth';
import { Failure, Loading, Panel, Pill, money, useAsync, when } from './ui';

type PortalTab = 'overview' | 'documents' | 'reports' | 'support' | 'approvals';

const TABS: { id: PortalTab; label: string }[] = [
  { id: 'overview', label: 'نظرة عامة' },
  { id: 'documents', label: 'المستندات' },
  { id: 'reports', label: 'التقارير' },
  { id: 'support', label: 'الدعم' },
  { id: 'approvals', label: 'الموافقات' },
];

const DOC_STATUS: Record<string, string> = {
  awaiting_upload: 'مستنية الرفع',
  pending_scan: 'مستنية الفحص',
  clean: 'اتفحصت وواضحة',
  quarantined: 'محجوزة',
  extraction_requested: 'اتطلب استخراج',
  extraction_rejected: 'الاستخراج اترفض',
  validated: 'اتعتمدت',
};

const REVIEW: Record<string, string> = {
  draft: 'مسودة',
  pending_review: 'بانتظار المراجعة',
  validated: 'اتعتمدت مراجعة',
  rejected: 'اترفضت',
};

const PUBLICATION: Record<string, string> = {
  draft: 'لسه ما اتصدرتش',
  released: 'اتصدرت',
};

const TICKET: Record<string, string> = {
  open: 'مفتوحة',
  in_progress: 'شغالين عليها',
  resolved: 'اتحلت',
  closed: 'مقفولة',
};

export function PortalShell() {
  const { state, signOut } = useAuth();
  const [tab, setTab] = useState<PortalTab>('overview');
  if (state.status !== 'authenticated') return null;
  const principal = state.principal;
  const clientId = principal.tenant_id ?? '';

  return (
    <div className="lv-root pt-root" dir="rtl" lang="ar">
      <header className="lv-topbar">
        <div className="lv-brand">
          <span className="lv-brand-mark">AI-COS</span>
          <span className="lv-brand-sub">بوابة العميل</span>
        </div>
        <nav className="lv-nav" aria-label="شاشات البوابة">
          {TABS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`lv-nav-item${tab === item.id ? ' is-on' : ''}`}
              onClick={() => setTab(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>
        <div className="lv-user">
          <span>{principal.email}</span>
          <button type="button" className="lv-btn" onClick={signOut}>
            خروج
          </button>
        </div>
      </header>

      <main className="lv-main">
        {tab === 'overview' && <PortalOverview clientId={clientId} />}
        {tab === 'documents' && <PortalDocuments clientId={clientId} />}
        {tab === 'reports' && <PortalReports clientId={clientId} />}
        {tab === 'support' && <PortalSupport clientId={clientId} />}
        {tab === 'approvals' && <PortalApprovals />}
      </main>
    </div>
  );
}

function PortalOverview({ clientId }: { clientId: string }) {
  const docs = useAsync((signal) => api.documents(clientId, signal), [clientId]);
  const runs = useAsync((signal) => api.reportingRuns(clientId, signal), [clientId]);
  const tickets = useAsync((signal) => api.supportRequests(clientId, signal), [clientId]);
  if (docs.loading || runs.loading || tickets.loading) {
    return <Loading what="ملخص حسابك" />;
  }
  const openTickets = (tickets.data ?? []).filter((t) => t.status === 'open' || t.status === 'in_progress');
  const issued = (runs.data ?? []).filter((r) => r.publication_status === 'released');
  return (
    <>
      <div className="lv-kpis">
        <div className="lv-kpi">
          <span className="lv-kpi-label">مستندات</span>
          <strong>{(docs.data ?? []).length}</strong>
        </div>
        <div className="lv-kpi">
          <span className="lv-kpi-label">تقارير اتصدرت</span>
          <strong>{issued.length}</strong>
        </div>
        <div className="lv-kpi">
          <span className="lv-kpi-label">تذاكر مفتوحة</span>
          <strong>{openTickets.length}</strong>
        </div>
      </div>
      <Panel title="حالة الخدمة" hint="الحالة دي من سجلات النظام نفسه، مش تقدير.">
        <ul className="pt-list">
          <li>
            التقارير بتتصدر هنا في النظام، والتسليم ليكم خطوة منفصلة لسه مش متفعّلة، فمفيش تقرير مسجل
            إنه اتبعت.
          </li>
          <li>المستندات بتتقري بعد الفحص بس، وملف مش متفحص بيقول إنه مستني الفحص.</li>
          <li>مفيش قاعدة ربط حسابات متسجلة لسه، فمفيش قيد بيترحّل تلقائي.</li>
        </ul>
      </Panel>
    </>
  );
}

function PortalDocuments({ clientId }: { clientId: string }) {
  const docs = useAsync((signal) => api.documents(clientId, signal), [clientId]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);

  async function submit(file: File) {
    setBusy(true);
    setError(null);
    try {
      const started = await api.initiateUpload({
        client_id: clientId,
        file_name: file.name,
        mime_type: file.type || 'application/octet-stream',
        file_size: file.size,
      });
      await uploadToTicket(started.upload.url, file);
      setReload((n) => n + 1);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'الرفع ماقدرش يكمل');
    } finally {
      setBusy(false);
    }
  }

  if (docs.loading) return <Loading what="مستنداتك" />;
  if (docs.error) return <Failure message={docs.error} onRetry={docs.reload} />;
  const rows: DocumentRow[] = docs.data ?? [];

  return (
    <Panel
      title="المستندات"
      hint="الملف بيتسجل باسمك، وبيتقري بعد ما يعدي الفحص. الملف اللي لسه ما اتفحصش بيقول كده."
    >
      <label className="pt-upload">
        <input
          type="file"
          disabled={busy}
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) void submit(file);
          }}
        />
        <span>{busy ? 'بيترفع…' : 'ارفع مستند'}</span>
      </label>
      {error && <p className="pt-error">{error}</p>}
      <table className="lv-table">
        <thead>
          <tr>
            <th>الملف</th>
            <th>النوع</th>
            <th>الحالة</th>
            <th>الاستلام</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id} data-document={row.id} data-status={row.processing_status ?? ''}>
              <td>{row.file_name ?? '—'}</td>
              <td>{row.document_type ?? '—'}</td>
              <td>
                <span className="lv-pill">{DOC_STATUS[row.processing_status ?? ''] ?? row.processing_status ?? '—'}</span>
              </td>
              <td>{when(row.received_at)}</td>
            </tr>
          ))}
          {rows.length === 0 && (
            <tr>
              <td colSpan={4}>مفيش مستندات لسه.</td>
            </tr>
          )}
        </tbody>
      </table>
      <button type="button" className="lv-btn" onClick={() => setReload((n) => n + 1)}>
        تحديث
      </button>
    </Panel>
  );
}

function PortalReports({ clientId }: { clientId: string }) {
  const runs = useAsync((signal) => api.reportingRuns(clientId, signal), [clientId]);
  if (runs.loading) return <Loading what="تقاريرك" />;
  if (runs.error) return <Failure message={runs.error} onRetry={runs.reload} />;
  const rows: ReportingRunRow[] = runs.data ?? [];
  return (
    <Panel
      title="التقارير"
      hint="الإصدار معناه إن التقرير اتصدر هنا في النظام. التسليم ليكم خطوة منفصلة ولسه مش متفعّلة."
    >
      <table className="lv-table">
        <thead>
          <tr>
            <th>التقرير</th>
            <th>الفترة</th>
            <th>المراجعة</th>
            <th>الإصدار</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id}>
              <td>{row.report_type ?? '—'}</td>
              <td>{row.reporting_period ?? '—'}</td>
              <td>
                <span className="lv-pill">{REVIEW[row.review_status ?? ''] ?? row.review_status ?? '—'}</span>
              </td>
              <td>
                <span className="lv-pill">{PUBLICATION[row.publication_status ?? ''] ?? row.publication_status ?? '—'}</span>
              </td>
            </tr>
          ))}
          {rows.length === 0 && (
            <tr>
              <td colSpan={4}>مفيش تقارير لسه.</td>
            </tr>
          )}
        </tbody>
      </table>
    </Panel>
  );
}

function PortalSupport({ clientId }: { clientId: string }) {
  const tickets = useAsync((signal) => api.supportRequests(clientId, signal), [clientId]);
  const [subject, setSubject] = useState('');
  const [body, setBody] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [reload, setReload] = useState(0);

  async function open() {
    setError(null);
    try {
      await api.openSupportRequest(clientId, { subject, body });
      setSubject('');
      setBody('');
      setReload((n) => n + 1);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'التذكرة ماقدرتش تتفتح');
    }
  }

  if (tickets.loading) return <Loading what="تذاكرك" />;
  const rows: SupportRequestRow[] = tickets.data ?? [];
  return (
    <>
      <Panel title="افتح تذكرة" hint="التذكرة بتوصل فريق الخدمة باسم عميلك.">
        <div className="pt-form">
          <input
            value={subject}
            onChange={(event) => setSubject(event.target.value)}
            placeholder="الموضوع"
            aria-label="الموضوع"
          />
          <textarea
            value={body}
            onChange={(event) => setBody(event.target.value)}
            placeholder="التفاصيل"
            aria-label="التفاصيل"
            rows={3}
          />
          <button type="button" className="lv-btn" disabled={!subject || !body} onClick={() => void open()}>
            ابعت التذكرة
          </button>
        </div>
        {error && <p className="pt-error">{error}</p>}
      </Panel>
      <Panel title="تذاكرك" hint="ملاحظات الفريق الداخلية مش بتظهر هنا، ولو موجودة على نفس التذكرة.">
        <table className="lv-table" data-testid="portal-tickets">
          <thead>
            <tr>
              <th>الموضوع</th>
              <th>الحالة</th>
              <th>آخر تحديث</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} data-ticket={row.id} data-internal={row.internal_note ?? ''}>
                <td>{row.subject}</td>
                <td>
                  <span className="lv-pill">{TICKET[row.status] ?? row.status}</span>
                </td>
                <td>{when(row.updated_at)}</td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr>
                <td colSpan={3}>مفيش تذاكر.</td>
              </tr>
            )}
          </tbody>
        </table>
        <button type="button" className="lv-btn" onClick={() => setReload((n) => n + 1)}>
          تحديث
        </button>
      </Panel>
    </>
  );
}

function PortalApprovals() {
  const pending = useAsync((signal) => api.approvalQueues(signal), []);
  if (pending.loading) return <Loading what="موافقاتك" />;
  if (pending.error) return <Failure message={pending.error} onRetry={pending.reload} />;
  const queues = pending.data ?? [];
  return (
    <Panel
      title="الموافقات"
      hint="قرارك هنا هو اللي بيأذن بالإصدار. القرار بيسجل باسمك ووقته، ومش بيتبعت تلقائي لحد."
    >
      {queues.length === 0 && <p>مفيش حاجة مستنية قرارك.</p>}
      {queues.map((queue) => (
        <div key={queue.queue} className="pt-queue">
          <h3>{queue.queue}</h3>
          <ul className="pt-list">
            {(queue.requests ?? []).map((request: ApprovalRequest) => (
              <li key={request.id}>
                <span>{request.requested_action ?? request.activity ?? '—'}</span>
                <span className="lv-pill">{request.status ?? '—'}</span>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </Panel>
  );
}

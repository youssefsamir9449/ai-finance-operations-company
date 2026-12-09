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
  ContractRow,
  DocumentRow,
  ReconciliationRow,
  ReportingRunRow,
  SupportRequestRow,
} from '../api/types';
import { useAuth } from './auth';
import { Failure, Loading, Panel, Pill, money, useAsync, when } from './ui';

type PortalTab =
  | 'overview'
  | 'documents'
  | 'reports'
  | 'service'
  | 'reconciliations'
  | 'support'
  | 'approvals'
  | 'contract'
  | 'messages';

const TABS: { id: PortalTab; label: string }[] = [
  { id: 'overview', label: 'نظرة عامة' },
  { id: 'documents', label: 'المستندات' },
  { id: 'reports', label: 'التقارير' },
  { id: 'service', label: 'حالة الخدمة' },
  { id: 'reconciliations', label: 'المطابقات' },
  { id: 'support', label: 'الدعم' },
  { id: 'approvals', label: 'الموافقات' },
  { id: 'contract', label: 'العقد' },
  { id: 'messages', label: 'المراسلات' },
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
        {tab === 'service' && <PortalServiceStatus clientId={clientId} />}
        {tab === 'reconciliations' && <PortalReconciliations clientId={clientId} />}
        {tab === 'support' && <PortalSupport clientId={clientId} />}
        {tab === 'approvals' && <PortalApprovals />}
        {tab === 'contract' && <PortalContract clientId={clientId} />}
        {tab === 'messages' && <PortalMessages clientId={clientId} />}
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
      <BoundaryCheck clientId={clientId} />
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


/**
 * A visible proof of the tenant boundary.
 *
 * The portal asks the API for its own ticket list and then for a client id that
 * is not its own. The server answers 404 for the second, and the answer is shown
 * here rather than kept in a console: a client should be able to see that the
 * boundary is enforced, not take it on trust.
 */
function BoundaryCheck({ clientId }: { clientId: string }) {
  const [result, setResult] = useState<string | null>(null);
  const [running, setRunning] = useState(false);

  async function run() {
    setRunning(true);
    setResult(null);
    try {
      const own = await api.supportRequests(clientId);
      const stranger = '00000000-0000-7000-8000-000000000000';
      let strangerStatus = 0;
      try {
        await api.supportRequests(stranger);
        strangerStatus = 200;
      } catch (cause) {
        strangerStatus = (cause as { status?: number }).status ?? 0;
      }
      setResult(
        `تذاكرك: ${own.length} — طلب بيانات عميل تاني: ${
          strangerStatus === 404 ? 'مرفوض (404)' : `رقم ${strangerStatus}`
        }`,
      );
    } catch (cause) {
      setResult(cause instanceof Error ? cause.message : 'الفحص ماقدرش يكمل');
    } finally {
      setRunning(false);
    }
  }

  return (
    <Panel title="فحص حدود الوصول" hint="بيتأكد من السيرفر إن حسابك بيشوف بيانات عميلك بس.">
      <button type="button" className="lv-btn" disabled={running} onClick={() => void run()}>
        {running ? 'بيتفحص…' : 'شغّل الفحص'}
      </button>
      {result && (
        <p className="pt-check" data-testid="boundary-check">
          {result}
        </p>
      )}
    </Panel>
  );
}

const RECON: Record<string, string> = {
  draft: 'مسودة',
  in_progress: 'شغالة',
  completed: 'خلصت',
  balanced: 'متوازنة',
  exception: 'فيها فرق',
};

function PortalServiceStatus({ clientId }: { clientId: string }) {
  const docs = useAsync((signal) => api.documents(clientId, signal), [clientId]);
  const runs = useAsync((signal) => api.reportingRuns(clientId, signal), [clientId]);
  const tickets = useAsync((signal) => api.supportRequests(clientId, signal), [clientId]);
  if (docs.loading || runs.loading || tickets.loading) return <Loading what="حالة الخدمة" />;
  const documents = docs.data ?? [];
  const runsList = runs.data ?? [];
  const ticketsList = tickets.data ?? [];
  const latest = [documents[0]?.received_at, runsList[0]?.created_at, ticketsList[0]?.updated_at]
    .filter(Boolean)
    .sort()
    .pop();
  return (
    <Panel title="حالة الخدمة" hint="من سجلات النظام: اللي وصل، واللي اتصدر، واللي مستني.">
      <table className="lv-table">
        <tbody>
          <tr>
            <th>مستندات مستلمة</th>
            <td>{documents.length}</td>
          </tr>
          <tr>
            <th>مستندات مستنية الفحص</th>
            <td>{documents.filter((d) => d.processing_status === 'pending_scan').length}</td>
          </tr>
          <tr>
            <th>تقارير اتصدرت</th>
            <td>{runsList.filter((r) => r.publication_status === 'released').length}</td>
          </tr>
          <tr>
            <th>تقارير بانتظار المراجعة</th>
            <td>{runsList.filter((r) => r.review_status === 'pending_review').length}</td>
          </tr>
          <tr>
            <th>تذاكر مفتوحة</th>
            <td>{ticketsList.filter((t) => t.status === 'open' || t.status === 'in_progress').length}</td>
          </tr>
          <tr>
            <th>آخر حركة</th>
            <td>{when(latest ?? null)}</td>
          </tr>
        </tbody>
      </table>
      <p className="lv-hint">
        الحالة دي مش تقدير زمن تسليم: مفيش مواعيد متعهد بها في النظام، ومفيش تسليم للعميل متفعّل.
      </p>
    </Panel>
  );
}

function PortalReconciliations({ clientId }: { clientId: string }) {
  const rows = useAsync((signal) => api.reconciliations(clientId, signal), [clientId]);
  if (rows.loading) return <Loading what="مطابقاتك" />;
  if (rows.error) return <Failure message={rows.error} onRetry={rows.reload} />;
  const list: ReconciliationRow[] = rows.data ?? [];
  return (
    <Panel title="المطابقات" hint="كل مطابقة بأرصدتها وفرقها، والحالة من سجل النظام.">
      <table className="lv-table">
        <thead>
          <tr>
            <th>النوع</th>
            <th>الحساب</th>
            <th>الفترة</th>
            <th>رصيد المصدر</th>
            <th>رصيد الدفاتر</th>
            <th>الفرق</th>
            <th>الحالة</th>
          </tr>
        </thead>
        <tbody>
          {list.map((row) => (
            <tr key={row.id}>
              <td>{row.reconciliation_type ?? '—'}</td>
              <td>{row.account_reference ?? '—'}</td>
              <td>
                {row.period_start ?? '—'} ← {row.period_end ?? '—'}
              </td>
              <td>{money(row.source_balance, row.currency)}</td>
              <td>{money(row.book_balance, row.currency)}</td>
              <td>
                {row.difference !== null
                  ? money(row.difference, row.currency)
                  : row.source_balance !== null && row.book_balance !== null
                    ? `${money(
                        (Number(row.source_balance) - Number(row.book_balance)).toFixed(2),
                        row.currency,
                      )} (محسوب من الرصيدين)`
                    : '—'}
              </td>
              <td>
                <span className="lv-pill">{RECON[row.status ?? ''] ?? row.status ?? '—'}</span>
              </td>
            </tr>
          ))}
          {list.length === 0 && (
            <tr>
              <td colSpan={7}>مفيش مطابقات مسجلة لسه.</td>
            </tr>
          )}
        </tbody>
      </table>
    </Panel>
  );
}

function PortalContract({ clientId }: { clientId: string }) {
  const rows = useAsync((signal) => api.contracts(clientId, signal), [clientId]);
  if (rows.loading) return <Loading what="عقدك" />;
  if (rows.error) return <Failure message={rows.error} onRetry={rows.reload} />;
  const list: ContractRow[] = rows.data ?? [];
  return (
    <>
      <Panel title="العقد ونطاق الخدمة" hint="بيانات العقد زي ما هي مسجلة، من غير أي تفسير.">
        <table className="lv-table">
          <thead>
            <tr>
              <th>رقم العقد</th>
              <th>الحالة</th>
              <th>تاريخ التوقيع</th>
              <th>البداية</th>
              <th>النهاية</th>
            </tr>
          </thead>
          <tbody>
            {list.map((row) => (
              <tr key={row.id}>
                <td>{row.contract_number}</td>
                <td>
                  <span className="lv-pill">{row.contract_status}</span>
                </td>
                <td>{row.signed_date ?? '—'}</td>
                <td>{row.start_date ?? '—'}</td>
                <td>{row.end_date ?? '—'}</td>
              </tr>
            ))}
            {list.length === 0 && (
              <tr>
                <td colSpan={5}>مفيش عقد مسجل على حسابك.</td>
              </tr>
            )}
          </tbody>
        </table>
      </Panel>
      <Panel title="الفاتورة" hint="الحقيقة دلوقتي: مفيش فواتير في النظام.">
        <p>
          مفيش فواتير مسجلة، ومفيش تحصيل ولا مدفوعات في النظام. الشاشة دي مش هتقول إن فيه فاتورة
          أو إن فيه مبلغ مستحق قبل ما يبقى فيه سجل حقيقي.
        </p>
      </Panel>
    </>
  );
}

function PortalMessages({ clientId }: { clientId: string }) {
  const tickets = useAsync((signal) => api.supportRequests(clientId, signal), [clientId]);
  if (tickets.loading) return <Loading what="مراسلاتك" />;
  const list = tickets.data ?? [];
  const withNotes = list.filter((ticket) => ticket.client_note);
  return (
    <Panel
      title="المراسلات"
      hint="الملاحظات اللي الفريق كتبها ليك على تذاكرك. مفيش بريد أو محادثة متعددة الأطراف متبنية لسه."
    >
      <ul className="pt-list">
        {withNotes.map((ticket) => (
          <li key={ticket.id} data-message={ticket.id}>
            <strong>{ticket.subject}:</strong> {ticket.client_note}
          </li>
        ))}
      </ul>
      {withNotes.length === 0 && (
        <p>
          مفيش رسائل مسجلة ليك. المراسلات دلوقتي بتحصل على التذاكر بس، والبريد مش موصول بالنظام.
        </p>
      )}
    </Panel>
  );
}

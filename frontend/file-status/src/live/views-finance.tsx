/**
 * The finance-facing live screens: reports, documents and the ledger.
 *
 * Each screen reads the API on mount and shows what it returned. The two
 * reporting states are shown as two columns because the founder keeps them
 * separate: validated is a review outcome, released is an issuance state, and
 * release only happens once the recorded approvals exist.
 */
import { useState } from 'react';
import { api, ApiError, uploadToTicket } from '../api/client';
import type {
  AccountCodeMappingRow,
  ApprovalRequest,
  DocumentRow,
  ExtractionRow,
  JournalDraftRow,
  JournalEvidenceRow,
  ReportingRunRow,
  TransactionDraftRow,
} from '../api/types';
import { Failure, Loading, Panel, Pill, formFallback, money, num, statusLabel, useAsync, when } from './ui';

const REVIEW_LABEL: Record<string, string> = {
  draft: 'مسودة',
  pending_review: 'بانتظار المراجعة',
  validated: 'اتعتمدت مراجعة',
  rejected: 'مرفوضة',
};

const DELIVERY_LABEL: Record<string, string> = {
  draft: 'لسه ما اتصدرتش',
  released: 'اتصدرت',
};

const PROCESSING_LABEL: Record<string, string> = {
  awaiting_upload: 'بانتظار الملف',
  uploaded: 'الملف وصل',
  extraction_requested: 'اتطلب استخراج',
  validated: 'الاستخراج اتعتمد',
  extraction_rejected: 'الاستخراج اترفض',
  received: 'اتسجل',
};

function reviewTone(value: string | null): string {
  if (value === 'validated') return 'ok';
  if (value === 'rejected') return 'bad';
  if (value === 'pending_review') return 'warn';
  return 'mute';
}

function deliveryTone(value: string | null): string {
  return value === 'released' ? 'ok' : 'mute';
}

function useClientPicker() {
  const clients = useAsync((signal) => api.clients(signal));
  const [picked, setPicked] = useState('');
  const list = clients.data ?? [];
  const selected = picked || list[0]?.id || '';
  const current = list.find((row) => row.id === selected) ?? null;
  return { clients, list, selected, setPicked, current };
}

function ClientPicker({
  list,
  selected,
  onPick,
  clients,
}: {
  list: { id: string; client_code: string; legal_name: string }[];
  selected: string;
  onPick: (value: string) => void;
  clients: ReturnType<typeof useClientPicker>['clients'];
}) {
  if (clients.loading && !list.length) return <Loading what="العملاء" />;
  if (clients.error) return <Failure message={clients.error} onRetry={clients.reload} />;
  if (!list.length) {
    return <p className="lv-muted">مفيش عملاء مسجلين لسه، فمفيش بيانات تتعرض.</p>;
  }
  return (
    <label className="lv-picker">
      <span>العميل</span>
      <select value={selected} onChange={(event) => onPick(event.target.value)}>
        {list.map((row) => (
          <option key={row.id} value={row.id}>
            {row.client_code} — {row.legal_name}
          </option>
        ))}
      </select>
    </label>
  );
}

function Notice({ children, tone }: { children: React.ReactNode; tone?: 'warn' | 'info' }) {
  return <p className={`lv-notice lv-notice-${tone ?? 'info'}`}>{children}</p>;
}

function InlineError({ message }: { message: string }) {
  return (
    <div className="lv-failure" role="alert">
      <span>{message}</span>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Reports: two states, and the three actions                          */
/* ------------------------------------------------------------------ */

export function ReportsView() {
  const { clients, list, selected, setPicked, current } = useClientPicker();
  const runs = useAsync(
    (signal) => (selected ? api.reportingRuns(selected, signal) : Promise.resolve([])),
    [selected],
  );
  const approvals = useAsync((signal) => api.approvedApprovals(signal), []);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  const approved = approvals.data ?? [];

  function approvalFor(run: ReportingRunRow): ApprovalRequest | undefined {
    return approved.find(
      (request) => request.target_type === 'reporting_run' && request.target_id === run.id,
    );
  }

  async function run(key: string, label: string, action: () => Promise<unknown>) {
    setBusy(key);
    setError(null);
    setDone(null);
    try {
      await action();
      setDone(label);
      runs.reload();
      approvals.reload();
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : 'الطلب فشل.');
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="lv-view">
      <div className="lv-view-head">
        <div>
          <h2 className="lv-h2">التقارير</h2>
          <p className="lv-hint">
            حالتين منفصلتين زي ما اتفقنا: مراجعة (مسودة ← بانتظار المراجعة ← اتعتمدت أو اترفضت) وإصدار (مسودة ← اتصدرت).
            اعتماد المراجعة معناه إن التقرير عدّى المراجعة الفنية والجودة، ومش موافقة نهائية؛ الإصدار لسه محتاج الموافقات
            المسجلة من صاحب الصلاحية.
          </p>
        </div>
        <button type="button" className="lv-btn" onClick={runs.reload} disabled={runs.loading}>
          تحديث
        </button>
      </div>

      <ClientPicker list={list} selected={selected} onPick={setPicked} clients={clients} />

      {error && <InlineError message={error} />}
      {done && <Notice tone="info">{done}</Notice>}

      {runs.loading && !runs.data ? (
        <Loading what="التقارير" />
      ) : runs.error ? (
        <Failure message={runs.error} onRetry={runs.reload} />
      ) : !(runs.data ?? []).length ? (
        <p className="lv-muted">مفيش تقارير للعميل {current?.legal_name ?? ''} لسه.</p>
      ) : (
        <table className="lv-table">
          <thead>
            <tr>
              <th>التقرير</th>
              <th>الفترة</th>
              <th>المراجعة</th>
              <th>الإصدار</th>
              <th>اتعمل</th>
              <th>الإجراءات</th>
            </tr>
          </thead>
          <tbody>
            {(runs.data ?? []).map((row) => {
              const request = approvalFor(row);
              const review = row.review_status;
              const canSubmit = review === 'draft' || review === 'rejected';
              const canValidate = review === 'pending_review';
              const canRelease = review === 'validated' && row.publication_status === 'draft';
              return (
                <tr key={row.id}>
                  <td>
                    <b>{row.report_type ?? '—'}</b>
                    <span className="lv-muted" dir="ltr">
                      {' '}
                      {row.id.slice(0, 8)}
                    </span>
                  </td>
                  <td>{row.reporting_period ?? '—'}</td>
                  <td>
                    <span className={`lv-pill lv-pill-${reviewTone(review)}`}>
                      {REVIEW_LABEL[review ?? ''] ?? statusLabel(review)}
                    </span>
                  </td>
                  <td>
                    <span className={`lv-pill lv-pill-${deliveryTone(row.publication_status)}`}>
                      {DELIVERY_LABEL[row.publication_status ?? ''] ?? statusLabel(row.publication_status)}
                    </span>
                    {row.released_at && <div className="lv-muted">{when(row.released_at)}</div>}
                  </td>
                  <td>{when(row.created_at)}</td>
                  <td>
                    <div className="lv-row-actions">
                      {canSubmit && (
                        <button
                          type="button"
                          className="lv-btn lv-btn-small"
                          disabled={busy === `${row.id}-submit`}
                          onClick={() =>
                            run(`${row.id}-submit`, 'اتبعتت للمراجعة', () => api.submitReport(row.id))
                          }
                        >
                          ابعت للمراجعة
                        </button>
                      )}
                      {canValidate && (
                        <>
                          <button
                            type="button"
                            className="lv-btn lv-btn-small lv-btn-ok"
                            disabled={busy === `${row.id}-ok`}
                            onClick={() =>
                              run(`${row.id}-ok`, 'اتعتمدت المراجعة', () =>
                                api.validateReport(row.id, 'validated'),
                              )
                            }
                          >
                            اعتماد المراجعة
                          </button>
                          <button
                            type="button"
                            className="lv-btn lv-btn-small lv-btn-no"
                            disabled={busy === `${row.id}-no`}
                            onClick={() =>
                              run(`${row.id}-no`, 'اترفضت المراجعة', () =>
                                api.validateReport(row.id, 'rejected'),
                              )
                            }
                          >
                            رفض
                          </button>
                        </>
                      )}
                      {canRelease &&
                        (request ? (
                          <button
                            type="button"
                            className="lv-btn lv-btn-small lv-btn-primary"
                            disabled={busy === `${row.id}-release`}
                            onClick={() =>
                              run(`${row.id}-release`, 'اتصدرت', () =>
                                api.releaseReport(row.id, request.id),
                              )
                            }
                          >
                            إصدار للعميل
                          </button>
                        ) : (
                          <span className="lv-muted">الإصدار محتاج موافقة معتمدة على التقرير ده</span>
                        ))}
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}

      <Notice tone="warn">
        الاعتماد هنا مراجعة، مش موافقة نهائية. زر الإصدار بيظهر بس لما يبقى فيه طلب موافقة معتمد باسم التقرير ده؛ لو
        مفيش، السطر بيقول كده بدل ما يخفي السبب.
      </Notice>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Documents: upload through the ticket, versions, extraction state    */
/* ------------------------------------------------------------------ */

export function DocumentsView() {
  const { clients, list, selected, setPicked } = useClientPicker();
  const documents = useAsync(
    (signal) => (selected ? api.documents(selected, signal) : Promise.resolve([])),
    [selected],
  );
  const [pickedDoc, setPickedDoc] = useState<string>('');
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const [ticket, setTicket] = useState<string | null>(null);

  const rows = documents.data ?? [];
  const active: DocumentRow | undefined = rows.find((row) => row.id === pickedDoc) ?? rows[0];
  const versions = useAsync(
    (signal) => (active ? api.documentVersions(active.id, signal) : Promise.resolve([])),
    [active?.id],
  );
  const extractions = useAsync(
    (signal) => (active ? api.documentExtractions(active.id, signal) : Promise.resolve([])),
    [active?.id],
  );

  async function act(key: string, label: string, action: () => Promise<unknown>) {
    setBusy(key);
    setError(null);
    setDone(null);
    try {
      await action();
      setDone(label);
      documents.reload();
      versions.reload();
      extractions.reload();
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : 'الطلب فشل.');
    } finally {
      setBusy(null);
    }
  }

  async function upload() {
    if (!file || !selected) return;
    setBusy('upload');
    setError(null);
    setDone(null);
    try {
      const started = await api.initiateUpload({
        client_id: selected,
        file_name: file.name,
        mime_type: file.type || 'application/octet-stream',
        file_size: file.size,
      });
      await uploadToTicket(started.upload.url, file);
      setDone(`اترفع ${file.name} واتخزن كإصدار أول`);
      setFile(null);
      setPickedDoc(started.document.id);
      documents.reload();
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : 'الرفع فشل.');
    } finally {
      setBusy(null);
    }
  }

  // The embedded page cannot submit a form natively; see `formFallback`.
  const submit = formFallback(() => {
    void upload();
  });

  return (
    <div className="lv-view">
      <div className="lv-view-head">
        <div>
          <h2 className="lv-h2">المستندات</h2>
          <p className="lv-hint">
            الرفع بيمشي على رابط موقّت قصير العمر (PUT)، والتحميل كمان على رابط موقّت. الملف نفسه مبيتقراش إلا من الـ API.
          </p>
        </div>
        <button type="button" className="lv-btn" onClick={documents.reload} disabled={documents.loading}>
          تحديث
        </button>
      </div>

      <ClientPicker list={list} selected={selected} onPick={setPicked} clients={clients} />

      <form
        className="lv-upload"
        onSubmit={(event) => {
          event.preventDefault();
          void upload();
        }}
        {...submit.form}
      >
        <label className="lv-field">
          <span>ملف جديد</span>
          <input
            type="file"
            onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            disabled={!selected || busy === 'upload'}
          />
        </label>
        <button
          type="submit"
          className="lv-btn lv-btn-primary"
          disabled={!file || !selected || busy === 'upload'}
          {...submit.button}
        >
          ابدأ الرفع
        </button>
        <span className="lv-muted">أقصى حجم 25 ميجا، وبصمة الملف بتتحفظ وتتحقق بعد الرفع.</span>
      </form>

      {error && <InlineError message={error} />}
      {done && <Notice tone="info">{done}</Notice>}

      {documents.loading && !documents.data ? (
        <Loading what="المستندات" />
      ) : documents.error ? (
        <Failure message={documents.error} onRetry={documents.reload} />
      ) : !rows.length ? (
        <p className="lv-muted">مفيش مستندات للعميل ده لسه.</p>
      ) : (
        <div className="lv-grid">
          <Panel title="المستندات" hint={`${num(rows.length)} مستند`}>
            <table className="lv-table lv-table-tight">
              <thead>
                <tr>
                  <th>الملف</th>
                  <th>النوع</th>
                  <th>الحالة</th>
                  <th>الحجم</th>
                  <th>اتسجل</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr
                    key={row.id}
                    className={active?.id === row.id ? 'is-picked' : undefined}
                    onClick={() => {
                      setPickedDoc(row.id);
                      setTicket(null);
                    }}
                  >
                    <td>
                      <b>{row.file_name ?? '—'}</b>
                      <span className="lv-muted" dir="ltr">
                        {' '}
                        {row.document_code ?? ''}
                      </span>
                    </td>
                    <td>{row.document_type ?? '—'}</td>
                    <td>
                      <span className={`lv-pill lv-pill-${row.processing_status === 'uploaded' ? 'ok' : 'warn'}`}>
                        {PROCESSING_LABEL[row.processing_status ?? ''] ?? statusLabel(row.processing_status)}
                      </span>
                    </td>
                    <td>{row.file_size ? `${num(row.file_size)} بايت` : '—'}</td>
                    <td>{when(row.received_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>

          <Panel
            title="المستند المختار"
            hint={active ? (active.file_name ?? active.id) : 'اختار مستند من الجدول'}
            aside={
              active ? (
                <div className="lv-row-actions">
                  <button
                    type="button"
                    className="lv-btn lv-btn-small"
                    disabled={busy === 'extract' || !active.storage_key}
                    title={active.storage_key ? undefined : 'مفيش محتوى مخزّن، ارفع الملف الأول'}
                    onClick={() =>
                      act('extract', 'اتطلب الاستخراج', () => api.requestExtraction(active.id))
                    }
                  >
                    اطلب استخراج
                  </button>
                  <button
                    type="button"
                    className="lv-btn lv-btn-small lv-btn-ok"
                    disabled={busy === 'validate'}
                    onClick={() =>
                      act('validate', 'الاستخراج اتعتمد', () => api.validateExtraction(active.id, 'validated'))
                    }
                  >
                    اعتماد الاستخراج
                  </button>
                  <button
                    type="button"
                    className="lv-btn lv-btn-small"
                    disabled={busy === 'download' || !active.storage_key}
                    onClick={() =>
                      act('download', 'اتعمل رابط تحميل موقّت', async () => {
                        const issued = await api.downloadUrl(active.id);
                        setTicket(issued.url);
                        return issued;
                      })
                    }
                  >
                    رابط تحميل
                  </button>
                </div>
              ) : undefined
            }
          >
            {!active ? (
              <p className="lv-muted">اختار مستند لعرض الإصدارات والاستخراج.</p>
            ) : (
              <>
                <dl className="lv-facts">
                  <div>
                    <dt>الحالة</dt>
                    <dd>{PROCESSING_LABEL[active.processing_status ?? ''] ?? active.processing_status ?? '—'}</dd>
                  </div>
                  <div>
                    <dt>بصمة SHA-256</dt>
                    <dd dir="ltr">{active.checksum_sha256 ?? '—'}</dd>
                  </div>
                  <div>
                    <dt>المخزن</dt>
                    <dd dir="ltr">{active.storage_key ?? '—'}</dd>
                  </div>
                  <div>
                    <dt>التصنيف</dt>
                    <dd>{active.classification ?? '—'}</dd>
                  </div>
                </dl>

                {ticket && (
                  <Notice tone="info">
                    رابط التحميل جاهز وصالح لدقائق: <a href={ticket} target="_blank" rel="noreferrer">افتح الرابط</a>
                  </Notice>
                )}

                <h3 className="lv-subhead">الإصدارات</h3>
                {versions.loading && !versions.data ? (
                  <Loading what="الإصدارات" />
                ) : (versions.data ?? []).length ? (
                  <ul className="lv-list">
                    {(versions.data ?? []).map((row) => (
                      <li key={row.id}>
                        <span>إصدار {row.version_number ?? '—'}</span>
                        <span className="lv-muted" dir="ltr">
                          {(row.checksum_sha256 ?? '').slice(0, 16)}…
                        </span>
                        <span className="lv-muted">{when(row.created_at)}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="lv-muted">مفيش إصدارات مسجلة.</p>
                )}

                <h3 className="lv-subhead">الاستخراج</h3>
                {extractions.loading && !extractions.data ? (
                  <Loading what="الاستخراج" />
                ) : (extractions.data ?? []).length ? (
                  <ul className="lv-list">
                    {(extractions.data ?? []).map((row: ExtractionRow) => (
                      <li key={row.id}>
                        <Pill value={row.validation_status} />
                        <span className="lv-muted" dir="ltr">
                          {row.extraction_model ?? '—'}
                        </span>
                        <span className="lv-muted">{when(row.created_at)}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="lv-muted">مفيش استخراج مطلوب.</p>
                )}
              </>
            )}
          </Panel>
        </div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Ledger: prepared transactions, promotion state, evidence            */
/* ------------------------------------------------------------------ */

export function LedgerView() {
  const { clients, list, selected, setPicked } = useClientPicker();
  const transactions = useAsync(
    (signal) => (selected ? api.transactionDrafts(selected, signal) : Promise.resolve([])),
    [selected],
  );
  const journals = useAsync(
    (signal) => (selected ? api.journalDrafts(selected, signal) : Promise.resolve([])),
    [selected],
  );
  const mappings = useAsync((signal) => api.accountCodeMappings(signal), []);
  const approvals = useAsync((signal) => api.approvedApprovals(signal), []);
  const [openDraft, setOpenDraft] = useState<string>('');
  const evidence = useAsync(
    (signal) => (openDraft ? api.journalEvidence(openDraft, signal) : Promise.resolve([])),
    [openDraft],
  );
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<string | null>(null);

  const approved = approvals.data ?? [];

  function approvalFor(id: string): ApprovalRequest | undefined {
    return approved.find(
      (request) => request.target_type === 'transaction_staging' && request.target_id === id,
    );
  }

  async function promote(row: TransactionDraftRow) {
    const request = approvalFor(row.id);
    if (!request) return;
    setBusy(row.id);
    setError(null);
    setDone(null);
    try {
      const result = await api.promoteTransaction(row.id, request.id);
      setDone(`اترحّلت لمسودة قيد ${result.journal_reference ?? result.journal_draft_id.slice(0, 8)}`);
      transactions.reload();
      journals.reload();
    } catch (reason) {
      setError(reason instanceof ApiError ? reason.message : 'الترحيل فشل.');
    } finally {
      setBusy(null);
    }
  }

  const rules: AccountCodeMappingRow[] = mappings.data ?? [];

  return (
    <div className="lv-view">
      <div className="lv-view-head">
        <div>
          <h2 className="lv-h2">المعاملات والقيود</h2>
          <p className="lv-hint">
            المعاملة المجهزة بتتحول لمسودة قيد متوازنة بأكواد حسابات من جدول الربط، مش من الكود. الجدول بيبدأ فاضي، فلو
            مفيش قاعدة للبند الترحيل بيترفض ويقول الناقص.
          </p>
        </div>
        <button
          type="button"
          className="lv-btn"
          onClick={() => {
            transactions.reload();
            journals.reload();
            mappings.reload();
          }}
          disabled={transactions.loading}
        >
          تحديث
        </button>
      </div>

      <ClientPicker list={list} selected={selected} onPick={setPicked} clients={clients} />

      {error && <InlineError message={error} />}
      {done && <Notice tone="info">{done}</Notice>}

      {transactions.loading && !transactions.data ? (
        <Loading what="المعاملات المجهزة" />
      ) : transactions.error ? (
        <Failure message={transactions.error} onRetry={transactions.reload} />
      ) : !(transactions.data ?? []).length ? (
        <p className="lv-muted">مفيش معاملات مجهزة للعميل ده لسه.</p>
      ) : (
        <Panel title="المعاملات المجهزة" hint={`${num((transactions.data ?? []).length)} معاملة`}>
          <table className="lv-table">
            <thead>
              <tr>
                <th>المرجع</th>
                <th>النوع</th>
                <th>التاريخ</th>
                <th>المبلغ</th>
                <th>الحالة</th>
                <th>الترحيل</th>
                <th>الإجراء</th>
              </tr>
            </thead>
            <tbody>
              {(transactions.data ?? []).map((row) => {
                const request = approvalFor(row.id);
                return (
                  <tr key={row.id}>
                    <td>
                      <b>{row.reference_number ?? '—'}</b>
                      <span className="lv-muted" dir="ltr">
                        {' '}
                        {row.id.slice(0, 8)}
                      </span>
                    </td>
                    <td>{row.transaction_type ?? '—'}</td>
                    <td>{row.transaction_date ?? '—'}</td>
                    <td className="lv-num">{money(row.amount, row.currency)}</td>
                    <td>{row.transaction_status ? <Pill value={row.transaction_status} /> : <span className="lv-muted">—</span>}</td>
                    <td>
                      {row.journal_draft_id ? (
                        <span className="lv-pill lv-pill-ok">اترحّلت</span>
                      ) : (
                        <span className="lv-pill lv-pill-mute">لسه</span>
                      )}
                    </td>
                    <td>
                      {row.journal_draft_id ? (
                        <span className="lv-muted" dir="ltr">
                          {row.journal_draft_id.slice(0, 8)}
                        </span>
                      ) : request ? (
                        <button
                          type="button"
                          className="lv-btn lv-btn-small lv-btn-primary"
                          disabled={busy === row.id}
                          onClick={() => promote(row)}
                        >
                          رحّل لمسودة قيد
                        </button>
                      ) : (
                        <span className="lv-muted">محتاج موافقة معتمدة على المعاملة</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Panel>
      )}

      <Panel
        title="مسودات القيود والربط بالمستندات"
        hint="كل سطر قيد ومعاه المستند اللي بيتسند عليه، أو — لو مفيش."
      >
        {journals.loading && !journals.data ? (
          <Loading what="مسودات القيود" />
        ) : !(journals.data ?? []).length ? (
          <p className="lv-muted">مفيش مسودات قيود للعميل ده.</p>
        ) : (
          <ul className="lv-list lv-list-journal">
            {(journals.data ?? []).map((row: JournalDraftRow) => (
              <li key={row.id}>
                <button
                  type="button"
                  className="lv-btn lv-btn-small"
                  onClick={() => setOpenDraft(openDraft === row.id ? '' : row.id)}
                >
                  {openDraft === row.id ? 'إخفاء' : 'اعرض المستندات'}
                </button>
                <span>
                  <b>{row.journal_reference ?? '—'}</b>{' '}
                  <span className="lv-muted">{row.journal_date ?? '—'}</span>
                </span>
                <span className="lv-num">
                  {money(row.total_debits, row.currency)} / {money(row.total_credits, row.currency)}
                </span>
                <Pill value={row.journal_status} />
                {openDraft === row.id && (
                  <div className="lv-evidence">
                    {evidence.loading && !evidence.data ? (
                      <Loading what="المستندات" />
                    ) : (evidence.data ?? []).length ? (
                      <table className="lv-table lv-table-tight">
                        <thead>
                          <tr>
                            <th>السطر</th>
                            <th>الحساب</th>
                            <th>المستند</th>
                          </tr>
                        </thead>
                        <tbody>
                          {(evidence.data ?? []).map((line: JournalEvidenceRow) => (
                            <tr key={line.line_id}>
                              <td>{line.line_number ?? '—'}</td>
                              <td dir="ltr">{line.account_code ?? '—'}</td>
                              <td>{line.document ? line.document.file_name ?? line.document.id.slice(0, 8) : '—'}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    ) : (
                      <p className="lv-muted">مفيش سطور.</p>
                    )}
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </Panel>

      <Panel
        title="قواعد ربط أكواد الحسابات"
        hint="الجدول ده بيانات، وبيبدأ فاضي لحد ما المؤسس يحدد الخريطة."
      >
        {mappings.loading && !mappings.data ? (
          <Loading what="قواعد الربط" />
        ) : !rules.length ? (
          <Notice tone="warn">
            مفيش قواعد ربط. الترحيل هيفضل يترفض ويقول الناقص، ومش هنجتهد كود من عندنا.
          </Notice>
        ) : (
          <table className="lv-table lv-table-tight">
            <thead>
              <tr>
                <th>الحقل</th>
                <th>القيمة</th>
                <th>الجانب</th>
                <th>الحساب</th>
                <th>العميل</th>
                <th>العملة</th>
              </tr>
            </thead>
            <tbody>
              {rules.map((rule) => (
                <tr key={rule.id}>
                  <td dir="ltr">{rule.source_field}</td>
                  <td dir="ltr">{rule.source_value}</td>
                  <td>{rule.side === 'debit' ? 'مدين' : 'دائن'}</td>
                  <td dir="ltr">{rule.account_code}</td>
                  <td dir="ltr">{rule.client_id ? rule.client_id.slice(0, 8) : 'الكل'}</td>
                  <td dir="ltr">{rule.currency ?? 'الكل'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </div>
  );
}

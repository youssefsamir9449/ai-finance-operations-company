/**
 * The live founder screens. Every one of them reads the API on mount and shows
 * what the API returned; none of them falls back to sample data.
 */
import { useMemo, useState } from 'react';
import { api, ApiError } from '../api/client';
import type { ApprovalQueue, BudgetRow, ExceptionRow } from '../api/types';
import { Failure, Loading, Panel, Pill, money, num, statusLabel, useAsync, when } from './ui';

/* ------------------------------------------------------------------ */
/* F-01 Company overview                                               */
/* ------------------------------------------------------------------ */

export function OverviewView() {
  const state = useAsync((signal) => api.companyOverview(signal));
  if (state.loading && !state.data) return <Loading what="نظرة الشركة" />;
  if (state.error) return <Failure message={state.error} onRetry={state.reload} />;
  if (!state.data) return null;
  const data = state.data;

  const agentsActive = data.agents.by_status.active ?? 0;
  const clientsLive = (data.clients.by_status.live ?? 0) + (data.clients.by_status.active ?? 0);

  return (
    <div className="lv-view">
      <div className="lv-kpis">
        <Kpi label="الأقسام" value={num(data.departments)} hint="أقسام مسجّلة في قاعدة البيانات" />
        <Kpi
          label="الوكلاء"
          value={`${num(agentsActive)} / ${num(data.agents.total)}`}
          hint="فعّالين من إجمالي الأدوار"
        />
        <Kpi
          label="العملاء"
          value={`${num(clientsLive)} / ${num(data.clients.total)}`}
          hint="شغّالين من إجمالي العملاء"
        />
        <Kpi
          label="مهام مفتوحة"
          value={num(data.tasks.open)}
          hint={`${num(data.tasks.overdue)} متأخرة من ${num(data.tasks.total)}`}
          tone={data.tasks.overdue > 0 ? 'warn' : undefined}
        />
        <Kpi
          label="موافقات مستنية"
          value={num(data.approvals.pending)}
          hint={data.approvals.oldest_pending_at ? `أقدمها ${when(data.approvals.oldest_pending_at)}` : 'مفيش طلبات مستنية'}
          tone={data.approvals.pending > 0 ? 'warn' : undefined}
        />
        <Kpi
          label="استثناءات غير محلولة"
          value={num(data.exceptions.unresolved)}
          hint={`من ${num(data.exceptions.total)} استثناء`}
          tone={data.exceptions.unresolved > 0 ? 'bad' : undefined}
        />
        <Kpi
          label="تكلفة اليوم"
          value={money(data.costs.today, data.costs.currency)}
          hint={`${num(data.costs.runs_today)} تشغيل وكيل النهاردة`}
        />
        <Kpi
          label="تكلفة الشهر"
          value={money(data.costs.this_month, data.costs.currency)}
          hint={`${num(data.costs.input_tokens_this_month)} توكن داخل + ${num(data.costs.output_tokens_this_month)} خارج`}
        />
      </div>

      <div className="lv-grid">
        <Panel title="المهام حسب الحالة" hint="بيانات ديمو من الملف، مش من ops.tasks">
          <BreakdownTable rows={data.tasks.by_status} total={data.tasks.total} />
        </Panel>
        <Panel title="الوكلاء حسب الحالة" hint="بيانات ديمو من الملف، مش من core.agent_roles">
          <BreakdownTable rows={data.agents.by_status} total={data.agents.total} />
        </Panel>
        <Panel title="الموافقات" hint="TIS-001 Part 8.3 شاشة F-07">
          <BreakdownTable rows={data.approvals.by_type} total={data.approvals.pending} empty="مفيش موافقات مستنية" />
          <p className="lv-muted">
            اتحسم {num(data.approvals.decided)} طلب قبل كده.
          </p>
        </Panel>
        <Panel title="الاستثناءات" hint="TIS-001 Part 6.11">
          <BreakdownTable rows={data.exceptions.by_severity} total={data.exceptions.total} empty="مفيش استثناءات" />
        </Panel>
        <Panel title="صحة النظام" hint="TIS-001 Part 14.6">
          <ul className="lv-list">
            <li>
              <span>قاعدة البيانات</span>
              <b>{data.system_health.database === 'ok' ? 'سليمة' : data.system_health.database}</b>
            </li>
            <li>
              <span>مفاتيح الطوارئ المشغّلة</span>
              <b>
                {data.system_health.kill_switches_engaged.length
                  ? data.system_health.kill_switches_engaged.join('، ')
                  : 'مفيش'}
              </b>
            </li>
            <li>
              <span>عدد المفاتيح</span>
              <b>{num(data.system_health.kill_switch_count)}</b>
            </li>
          </ul>
        </Panel>
      </div>
      <p className="lv-muted lv-stamp">
        القراءة دي من الـ API وقت {when(data.generated_at)}. بداية اليوم في الحساب: {when(data.costs.windows.today_start)}.
      </p>
    </div>
  );
}

function Kpi({
  label,
  value,
  hint,
  tone,
}: {
  label: string;
  value: string;
  hint?: string;
  tone?: 'warn' | 'bad';
}) {
  return (
    <article className={`lv-kpi${tone ? ` lv-kpi-${tone}` : ''}`}>
      <span className="lv-kpi-label">{label}</span>
      <strong className="lv-kpi-value">{value}</strong>
      {hint && <span className="lv-kpi-hint">{hint}</span>}
    </article>
  );
}

function BreakdownTable({
  rows,
  total,
  empty = 'مفيش بيانات',
}: {
  rows: Record<string, number>;
  total: number;
  empty?: string;
}) {
  const entries = Object.entries(rows).sort((a, b) => b[1] - a[1]);
  if (!entries.length) return <p className="lv-muted">{empty}</p>;
  return (
    <table className="lv-table lv-table-tight">
      <tbody>
        {entries.map(([key, value]) => (
          <tr key={key}>
            <td>
              <Pill value={key} />
            </td>
            <td className="lv-num">{num(value)}</td>
            <td className="lv-bar-cell" aria-hidden="true">
              <span className="lv-bar" style={{ width: `${total ? Math.round((value / total) * 100) : 0}%` }} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/* ------------------------------------------------------------------ */
/* F-07 Approval center                                                */
/* ------------------------------------------------------------------ */

const QUEUE_LABEL: Record<string, string> = {
  founder_decisions: 'قرارات المؤسس',
  corporate_financial_commitments: 'التزامات مالية للشركة',
  client_approval_requests: 'موافقات العملاء',
  agent_activation_approvals: 'تفعيل وكلاء',
  production_change_approvals: 'تغييرات الإنتاج',
};

export function ApprovalsView() {
  const state = useAsync((signal) => api.approvalQueues(signal));
  const [busyId, setBusyId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  async function decide(id: string, decision: 'approved' | 'rejected') {
    setBusyId(id);
    setActionError(null);
    try {
      await api.decideApproval(id, decision);
      state.reload();
    } catch (error) {
      setActionError(error instanceof ApiError ? error.message : 'القرار ما اتنفذش.');
    } finally {
      setBusyId(null);
    }
  }

  if (state.loading && !state.data) return <Loading what="طوابير الموافقات" />;
  if (state.error) return <Failure message={state.error} onRetry={state.reload} />;
  const queues = state.data ?? [];
  const total = queues.reduce((sum, queue) => sum + queue.count, 0);

  return (
    <div className="lv-view">
      <div className="lv-view-head">
        <div>
          <h2 className="lv-h2">مركز الموافقات</h2>
          <p className="lv-hint">
            خمس طوابير من TIS-001 Part 8.3 شاشة F-07. العدد الكلي المعروض: {num(total)} طلب مستني.
          </p>
        </div>
        <button type="button" className="lv-btn" onClick={state.reload} disabled={state.loading}>
          تحديث
        </button>
      </div>

      {actionError && (
        <p className="lv-error" role="alert">
          {actionError}
        </p>
      )}

      {queues.filter((queue) => queue.requests.length === 0).length > 0 && (
        <p className="lv-muted">
          طوابير فاضية:{' '}
          {queues
            .filter((queue) => queue.requests.length === 0)
            .map((queue) => QUEUE_LABEL[queue.queue] ?? queue.queue)
            .join(' · ')}
        </p>
      )}

      {queues.filter((queue) => queue.requests.length > 0).map((queue) => (
        <Panel key={queue.queue} title={QUEUE_LABEL[queue.queue] ?? queue.queue} hint={`${num(queue.count)} طلب`}>
          {queue.requests.length === 0 ? (
            <p className="lv-muted">مفيش طلبات في الطابور ده.</p>
          ) : (
            <ul className="lv-approvals">
              {queue.requests.map((request) => (
                <li key={`${queue.queue}-${request.id}`} className="lv-approval">
                  <div className="lv-approval-main">
                    <div className="lv-approval-title">
                      <b>{request.activity}</b>
                      <span className="lv-approval-action" dir="ltr">
                        {request.requested_action}
                      </span>
                    </div>
                    <div className="lv-approval-meta">
                      <span>النوع: {statusLabel(request.approval_type)}</span>
                      <span>
                        المستهدف: <span dir="ltr">{request.target_type}</span>
                      </span>
                      <span>المبلغ: {request.amount ? money(request.amount, request.currency) : 'مفيش مبلغ'}</span>
                      <span>المخاطر: {request.risk_level ?? '—'}</span>
                      <span>اتعمل: {when(request.created_at)}</span>
                    </div>
                  </div>
                  <div className="lv-approval-actions">
                    <button
                      type="button"
                      className="lv-btn lv-btn-ok"
                      disabled={busyId === request.id}
                      onClick={() => decide(request.id, 'approved')}
                    >
                      موافقة
                    </button>
                    <button
                      type="button"
                      className="lv-btn lv-btn-no"
                      disabled={busyId === request.id}
                      onClick={() => decide(request.id, 'rejected')}
                    >
                      رفض
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      ))}
      <p className="lv-muted lv-stamp">
        كل قرار بيتبعت للـ API بـ Idempotency-Key، والـ API بيسجّل قرار الموافقة في approval_decisions.
      </p>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Task center                                                         */
/* ------------------------------------------------------------------ */

export function TasksView() {
  const state = useAsync((signal) => api.tasks(signal));
  const [filter, setFilter] = useState<string>('all');
  const rows = useMemo(() => {
    const all = state.data ?? [];
    return filter === 'all' ? all : all.filter((task) => task.status === filter);
  }, [state.data, filter]);
  const statuses = useMemo(() => {
    const seen = new Set<string>();
    (state.data ?? []).forEach((task) => seen.add(task.status));
    return ['all', ...Array.from(seen).sort()];
  }, [state.data]);

  if (state.loading && !state.data) return <Loading what="المهام" />;
  if (state.error) return <Failure message={state.error} onRetry={state.reload} />;

  return (
    <div className="lv-view">
      <div className="lv-view-head">
        <div>
          <h2 className="lv-h2">مركز المهام</h2>
          <p className="lv-hint">{num(state.data?.length ?? 0)} مهمة ديمو من الملف (مش من ops.tasks). الفلتر بيعمل على نفس البيانات المسحوبة من الـ API.</p>
        </div>
        <button type="button" className="lv-btn" onClick={state.reload} disabled={state.loading}>
          تحديث
        </button>
      </div>
      <div className="lv-chips">
        {statuses.map((status) => (
          <button
            key={status}
            type="button"
            className={`lv-chip${filter === status ? ' is-on' : ''}`}
            onClick={() => setFilter(status)}
          >
            {status === 'all' ? 'الكل' : statusLabel(status)}
          </button>
        ))}
      </div>
      {rows.length === 0 ? (
        <p className="lv-muted">مفيش مهام بالفلتر ده.</p>
      ) : (
        <table className="lv-table">
          <thead>
            <tr>
              <th>الكود</th>
              <th>العنوان</th>
              <th>النوع</th>
              <th>الحالة</th>
              <th>الأولوية</th>
              <th>الاستحقاق</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((task) => (
              <tr key={task.id}>
                <td dir="ltr">{task.task_code}</td>
                <td>{task.title}</td>
                <td dir="ltr">{task.task_type}</td>
                <td>
                  <Pill value={task.status} />
                </td>
                <td dir="ltr">{task.priority}</td>
                <td>{when(task.due_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Agent monitoring                                                    */
/* ------------------------------------------------------------------ */

export function AgentsView() {
  const roles = useAsync((signal) => api.agents(signal));
  const performance = useAsync((signal) => api.agentsPerformance(signal));

  if (roles.loading && !roles.data) return <Loading what="الوكلاء" />;
  if (roles.error) return <Failure message={roles.error} onRetry={roles.reload} />;
  const rows = roles.data ?? [];

  return (
    <div className="lv-view">
      <div className="lv-view-head">
        <div>
          <h2 className="lv-h2">مراقبة الوكلاء</h2>
          <p className="lv-hint">{num(rows.length)} دور منطقي في السجل. التشغيل والكلفة بيانات ديمو من الملف، مش من monitoring.</p>
        </div>
        <button
          type="button"
          className="lv-btn"
          onClick={() => {
            roles.reload();
            performance.reload();
          }}
        >
          تحديث
        </button>
      </div>

      {performance.data && (
        <div className="lv-kpis">
          <Kpi label="تشغيلات ٢٤ ساعة" value={num(performance.data.runs_last_24h)} />
          <Kpi label="تشغيلات ٧ أيام" value={num(performance.data.runs_last_7_days)} />
          <Kpi
            label="فشل ٧ أيام"
            value={num(performance.data.failures_last_7_days)}
            tone={performance.data.failures_last_7_days > 0 ? 'bad' : undefined}
          />
          <Kpi label="أدوار معتمدة" value={num(performance.data.roles.by_status.approved ?? 0)} />
        </div>
      )}

      <table className="lv-table">
        <thead>
          <tr>
            <th>الكود</th>
            <th>الدور</th>
            <th>المسمى</th>
            <th>الإصدار</th>
            <th>الحالة</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((role) => (
            <tr key={role.id}>
              <td dir="ltr">{role.agent_code}</td>
              <td>{role.agent_name}</td>
              <td>{role.job_title}</td>
              <td dir="ltr">{role.role_version}</td>
              <td>
                <Pill value={role.status} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Exception center                                                    */
/* ------------------------------------------------------------------ */

export function ExceptionsView() {
  const state = useAsync((signal) => api.exceptions(signal));
  const [busyId, setBusyId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  async function escalate(row: ExceptionRow) {
    setBusyId(row.id);
    setActionError(null);
    try {
      await api.escalateException(row.id, 'critical');
      state.reload();
    } catch (error) {
      setActionError(error instanceof ApiError ? error.message : 'التصعيد ما اتنفذش.');
    } finally {
      setBusyId(null);
    }
  }

  async function resolve(row: ExceptionRow) {
    setBusyId(row.id);
    setActionError(null);
    try {
      await api.resolveException(row.id, 'تم الحل من مركز الاستثناءات', 'resolved');
      state.reload();
    } catch (error) {
      setActionError(error instanceof ApiError ? error.message : 'الحل ما اتسجّلش.');
    } finally {
      setBusyId(null);
    }
  }

  if (state.loading && !state.data) return <Loading what="الاستثناءات" />;
  if (state.error) return <Failure message={state.error} onRetry={state.reload} />;
  const rows = state.data ?? [];

  return (
    <div className="lv-view">
      <div className="lv-view-head">
        <div>
          <h2 className="lv-h2">مركز الاستثناءات</h2>
          <p className="lv-hint">{num(rows.length)} استثناء ديمو من الملف (مش من ops.exceptions)، الأحدث الأول.</p>
        </div>
        <button type="button" className="lv-btn" onClick={state.reload} disabled={state.loading}>
          تحديث
        </button>
      </div>
      {actionError && (
        <p className="lv-error" role="alert">
          {actionError}
        </p>
      )}
      {rows.length === 0 ? (
        <p className="lv-muted">مفيش استثناءات مسجّلة دلوقتي.</p>
      ) : (
        <table className="lv-table">
          <thead>
            <tr>
              <th>الكود</th>
              <th>الوصف</th>
              <th>الخطورة</th>
              <th>الحالة</th>
              <th>الأثر المالي</th>
              <th>إجراء</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <td dir="ltr">{row.exception_code ?? '—'}</td>
                <td>{row.description ?? '—'}</td>
                <td>
                  <Pill value={row.severity} />
                </td>
                <td>
                  <Pill value={row.status} />
                </td>
                <td>{row.financial_impact ? money(row.financial_impact, row.currency) : '—'}</td>
                <td className="lv-row-actions">
                  <button
                    type="button"
                    className="lv-btn lv-btn-small"
                    disabled={busyId === row.id || row.status === 'resolved'}
                    onClick={() => escalate(row)}
                  >
                    تصعيد
                  </button>
                  <button
                    type="button"
                    className="lv-btn lv-btn-small lv-btn-ok"
                    disabled={busyId === row.id || row.status === 'resolved'}
                    onClick={() => resolve(row)}
                  >
                    حل
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Security controls                                                   */
/* ------------------------------------------------------------------ */

const CONTROL_LABEL: Record<string, string> = {
  GLOBAL_EXTERNAL_ACTIONS_DISABLED: 'إيقاف كل الإجراءات الخارجية',
  FINANCIAL_POSTING_DISABLED: 'إيقاف الترحيل المالي',
  CLIENT_OPERATIONS_PAUSED: 'إيقاف عمليات العملاء',
  AGENT_RUNTIME_PAUSED: 'إيقاف تشغيل الوكلاء',
  INTEGRATIONS_DISABLED: 'إيقاف التكاملات',
};

export function SecurityView() {
  const state = useAsync((signal) => api.controls(signal));
  const [busy, setBusy] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  async function toggle(code: string, engaged: boolean) {
    setBusy(code);
    setActionError(null);
    try {
      if (engaged) await api.releaseControl(code);
      else await api.engageControl(code);
      state.reload();
    } catch (error) {
      setActionError(error instanceof ApiError ? error.message : 'المفتاح ما اتغيّرش.');
    } finally {
      setBusy(null);
    }
  }

  if (state.loading && !state.data) return <Loading what="مفاتيح الطوارئ" />;
  if (state.error) return <Failure message={state.error} onRetry={state.reload} />;
  const controls = state.data ?? [];

  return (
    <div className="lv-view">
      <div className="lv-view-head">
        <div>
          <h2 className="lv-h2">مفاتيح الطوارئ</h2>
          <p className="lv-hint">
            خمسة مفاتيح من TIS-001 Part 14.6. التشغيل والإفراج بيتسجلوا في audit، ومفتاح البيئة (ENV) مش بيتفك من هنا.
          </p>
        </div>
        <button type="button" className="lv-btn" onClick={state.reload} disabled={state.loading}>
          تحديث
        </button>
      </div>
      {actionError && (
        <p className="lv-error" role="alert">
          {actionError}
        </p>
      )}
      <ul className="lv-controls">
        {controls.map((control) => (
          <li key={control.code} className={`lv-control${control.engaged ? ' is-engaged' : ''}`}>
            <div>
              <b>{CONTROL_LABEL[control.code] ?? control.code}</b>
              <span className="lv-control-code" dir="ltr">
                {control.code}
              </span>
              <span className="lv-muted">
                المصدر: {control.source}
                {control.engaged_at ? ` · ${when(control.engaged_at)}` : ''}
              </span>
            </div>
            <div className="lv-control-side">
              <Pill value={control.engaged ? 'escalated' : 'active'} />
              <button
                type="button"
                className={`lv-btn lv-btn-small ${control.engaged ? 'lv-btn-ok' : 'lv-btn-no'}`}
                disabled={busy === control.code || control.source === 'environment'}
                onClick={() => toggle(control.code, control.engaged)}
              >
                {control.engaged ? 'إفراج' : 'تشغيل'}
              </button>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Budgets (Founder decision 2026-12-09)                               */
/* ------------------------------------------------------------------ */

const BUDGET_LABEL: Record<string, string> = {
  company: 'سقف الشركة',
  'FO-02': 'كاناري FO-02',
  'category.manager_coordinator': 'مديرين ومنسّقين',
  'category.standard_specialist': 'متخصص عادي',
  'category.document_research': 'مستندات وبحث',
};

const BUDGET_STATE: Record<string, string> = {
  ok: 'داخل الحد',
  warn: 'تحذير 70%',
  throttle: 'تقييد 85%',
  hard_stop: 'وقف 100%',
};

export function BudgetsView() {
  const state = useAsync((signal) => api.budgets(signal));

  if (state.loading && !state.data) return <Loading what="الميزانيات" />;
  if (state.error) return <Failure message={state.error} onRetry={state.reload} />;
  const rows = state.data ?? [];

  return (
    <div className="lv-view">
      <div className="lv-view-head">
        <div>
          <h2 className="lv-h2">الميزانيات</h2>
          <p className="lv-hint">
            الحدود والإنفاق بيانات ديمو من الملف، مش من monitoring.budgets ولا monitoring.cost_records. 70% تحذير، 85%
            تقييد، 100% وقف. رفع أي سقف محتاج موافقة مؤسس تانية.
          </p>
        </div>
        <button type="button" className="lv-btn" onClick={state.reload} disabled={state.loading}>
          تحديث
        </button>
      </div>
      <table className="lv-table">
        <thead>
          <tr>
            <th>البند</th>
            <th>لكل تشغيل</th>
            <th>يومي</th>
            <th>شهري</th>
            <th>إنفاق اليوم</th>
            <th>الحالة</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row: BudgetRow) => (
            <tr key={row.code}>
              <td>
                <b>{BUDGET_LABEL[row.code] ?? row.code}</b>
                <span className="lv-muted" dir="ltr">
                  {' '}
                  {row.code}
                </span>
              </td>
              <td>{row.per_run_limit ? money(row.per_run_limit, row.currency) : '—'}</td>
              <td>{row.daily_limit ? money(row.daily_limit, row.currency) : '—'}</td>
              <td>{row.monthly_limit ? money(row.monthly_limit, row.currency) : '—'}</td>
              <td>{money(row.spend[`${row.code}.daily`] ?? '0', row.currency)}</td>
              <td>
                <span
                  className={`lv-pill lv-pill-${
                    row.state === 'ok' ? 'ok' : row.state === 'warn' ? 'warn' : row.state === 'throttle' ? 'warn' : 'bad'
                  }`}
                >
                  {BUDGET_STATE[row.state] ?? row.state}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="lv-muted lv-stamp">
        الأرقام دي من قرار المؤسس 9 ديسمبر 2026: الشركة 3 دولار يومي و75 شهري، وكاناري FO-02 ربع دولار للتشغيل ونصف يومي
        وعشرة شهري.
      </p>
    </div>
  );
}

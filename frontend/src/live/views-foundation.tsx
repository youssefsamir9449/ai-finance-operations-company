/**
 * The five founder screens TIS-001 Part 8.3 specifies but the dashboard did not
 * have: F-02 organization chart, F-03 agent workforce, F-04 client management,
 * F-06 workflow monitor, F-10 system health.
 *
 * Every state shown here comes from the API. Where the API does not say
 * something, the screen says it does not know rather than filling the gap.
 */
import { useState } from 'react';
import type {
  AgentInstanceRow,
  AgentRow,
  ClientRow,
  DepartmentRow,
  PositionRow,
  ReportingRelationshipRow,
  SystemHealth,
  WorkflowRow,
  WorkflowRunRow,
} from '../api/types';
import { ApiError, api } from '../api/client';
import { Failure, Loading, Panel, Pill, useAsync, when } from './ui';

export function OrganizationView() {
  const departments = useAsync((signal) => api.departments(signal), []);
  const positions = useAsync((signal) => api.positions(signal), []);
  const relations = useAsync((signal) => api.reportingRelationships(signal), []);
  const agents = useAsync((signal) => api.agents(signal), []);
  if (departments.loading || positions.loading || relations.loading || agents.loading) {
    return <Loading what="الهيكل التنظيمي" />;
  }
  if (departments.error) return <Failure message={departments.error} onRetry={departments.reload} />;

  const deptRows: DepartmentRow[] = departments.data ?? [];
  const positionRows: PositionRow[] = positions.data ?? [];
  const relationRows: ReportingRelationshipRow[] = relations.data ?? [];
  const agentRows: AgentRow[] = agents.data ?? [];
  const byDepartment = new Map<string, PositionRow[]>();
  for (const position of positionRows) {
    const list = byDepartment.get(position.department_id) ?? [];
    list.push(position);
    byDepartment.set(position.department_id, list);
  }

  return (
    <>
      <Panel
        title="الهيكل التنظيمي"
        hint="الأقسام والوظائف وخطوط التبعية زي ما هي مسجلة، من غير ترتيب من عندنا."
      >
        <table className="lv-table">
          <thead>
            <tr>
              <th>القسم</th>
              <th>الكود</th>
              <th>الحالة</th>
              <th>مدير القسم</th>
              <th>وظائف</th>
              <th>وكلاء</th>
              <th>القسم الأعلى</th>
            </tr>
          </thead>
          <tbody>
            {deptRows.map((department) => {
              const deptAgents = agentRows.filter((a) => a.department_id === department.id);
              return (
                <tr key={department.id} data-department={department.department_code}>
                  <td>{department.department_name}</td>
                  <td>{department.department_code}</td>
                  <td>
                    <Pill value={department.status} />
                  </td>
                  <td>
                    {department.head_agent_role_id
                      ? agentRows.find((a) => a.id === department.head_agent_role_id)?.agent_code ??
                        'الدور مش في السجل'
                      : 'مفيش مدير مسجل'}
                  </td>
                  <td>{(byDepartment.get(department.id) ?? []).length}</td>
                  <td>{deptAgents.length}</td>
                  <td>
                    {deptRows.find((d) => d.id === department.parent_department_id)?.department_name ??
                      '—'}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </Panel>
      <Panel
        title="خطوط التبعية"
        hint="كل صف علاقة مسجلة. اللي مالوش مدير مسجل بيقول كده، ومش بنفترض مدير."
      >
        <table className="lv-table">
          <thead>
            <tr>
              <th>التابع</th>
              <th>المدير</th>
              <th>نوع العلاقة</th>
            </tr>
          </thead>
          <tbody>
            {relationRows.slice(0, 40).map((relation) => (
              <tr key={relation.id}>
                <td>
                  {agentRows.find((a) => a.id === relation.subordinate_role_id)?.agent_code ??
                    relation.subordinate_role_id.slice(0, 8)}
                </td>
                <td>
                  {relation.manager_role_id
                    ? agentRows.find((a) => a.id === relation.manager_role_id)?.agent_code ??
                      relation.manager_role_id.slice(0, 8)
                    : relation.manager_label ?? '—'}
                </td>
                <td>{relation.relationship_type}</td>
              </tr>
            ))}
            {relationRows.length === 0 && (
              <tr>
                <td colSpan={3}>مفيش علاقات مسجلة.</td>
              </tr>
            )}
          </tbody>
        </table>
        <p className="lv-hint">معروض أول 40 علاقة من {relationRows.length}.</p>
      </Panel>
    </>
  );
}

export function WorkforceView() {
  const agents = useAsync((signal) => api.agents(signal), []);
  const instances = useAsync((signal) => api.agentInstances(signal), []);
  const clients = useAsync((signal) => api.clients(signal), []);
  const [busy, setBusy] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [specAgent, setSpecAgent] = useState<string | null>(null);
  const [versionsAgent, setVersionsAgent] = useState<string | null>(null);
  const versions = useAsync(
    (signal) => (versionsAgent ? api.agentVersions(versionsAgent, signal) : Promise.resolve([])),
    [versionsAgent],
    300000,
  );

  if (agents.loading || instances.loading || clients.loading) return <Loading what="سجل الوكلاء" />;
  if (agents.error) return <Failure message={agents.error} onRetry={agents.reload} />;
  const agentRows: AgentRow[] = agents.data ?? [];
  const instanceRows: AgentInstanceRow[] = instances.data ?? [];
  const clientRows: ClientRow[] = clients.data ?? [];
  const clientCode = (id: string | null) =>
    id ? clientRows.find((c) => c.id === id)?.client_code ?? 'عميل مش في السجل' : '—';
  const active = agentRows.filter((a) => a.status === 'active').length;
  const spec = agentRows.find((a) => a.id === specAgent) ?? null;
  const versionOwner = agentRows.find((a) => a.id === versionsAgent) ?? null;

  // The registry allows only active <-> suspended here (the router's own
  // ALLOWED_TRANSITIONS), so those are the only two controls offered.
  async function changeStatus(agentId: string, action: 'suspend' | 'activate') {
    setBusy(`${agentId}:${action}`);
    setActionError(null);
    try {
      if (action === 'suspend') await api.suspendAgent(agentId);
      else await api.activateAgent(agentId);
      agents.reload();
    } catch (error) {
      setActionError(
        error instanceof ApiError
          ? error.message
          : 'حالة الدور ما اتغيّرتش، والحالة المعروضة هي الحقيقية.',
      );
    } finally {
      setBusy(null);
    }
  }

  return (
    <>
      <div className="lv-kpis">
        <div className="lv-kpi">
          <span className="lv-kpi-label">أدوار مسجلة</span>
          <strong>{agentRows.length}</strong>
        </div>
        <div className="lv-kpi">
          <span className="lv-kpi-label">فعّالة</span>
          <strong>{active}</strong>
        </div>
        <div className="lv-kpi">
          <span className="lv-kpi-label">نسخ تشغيل</span>
          <strong>{instanceRows.length}</strong>
        </div>
      </div>
      {actionError && (
        <p className="lv-error" role="alert">
          {actionError}
        </p>
      )}
      <Panel
        title="سجل الوكلاء"
        hint="الدور وحالته وعدد نسخه. الحالة من السجل، مش من آخر تشغيل. الإيقاف والتفعيل بيتنفذوا في السجل وبيتسجلوا في audit؛ التفعيل هنا تغيير حالة، مش طلب موافقة، وربط الموافقة على الإصدار لسه من Milestone 6."
      >
        <table className="lv-table">
          <thead>
            <tr>
              <th>الكود</th>
              <th>الاسم</th>
              <th>المسمى</th>
              <th>الحالة</th>
              <th>نسخ</th>
              <th>إجراء</th>
            </tr>
          </thead>
          <tbody>
            {agentRows.slice(0, 60).map((agent) => (
              <tr
                key={agent.id}
                data-agent={agent.agent_code}
                data-agent-status={agent.status}
                data-agent-id={agent.id}
              >
                <td>{agent.agent_code}</td>
                <td>{agent.agent_name}</td>
                <td>{agent.job_title}</td>
                <td>
                  <Pill value={agent.status} />
                </td>
                <td>{instanceRows.filter((i) => i.agent_role_id === agent.id).length}</td>
                <td className="lv-row-actions">
                  <button
                    type="button"
                    className="lv-btn lv-btn-small"
                    data-action="spec"
                    onClick={() => setSpecAgent(specAgent === agent.id ? null : agent.id)}
                  >
                    المواصفات
                  </button>
                  <button
                    type="button"
                    className="lv-btn lv-btn-small"
                    data-action="versions"
                    onClick={() => setVersionsAgent(versionsAgent === agent.id ? null : agent.id)}
                  >
                    الإصدارات
                  </button>
                  {agent.status === 'active' && (
                    <button
                      type="button"
                      className="lv-btn lv-btn-small lv-btn-no"
                      data-action="suspend"
                      disabled={busy === `${agent.id}:suspend`}
                      onClick={() => changeStatus(agent.id, 'suspend')}
                    >
                      إيقاف
                    </button>
                  )}
                  {agent.status === 'suspended' && (
                    <button
                      type="button"
                      className="lv-btn lv-btn-small lv-btn-ok"
                      data-action="activate"
                      disabled={busy === `${agent.id}:activate`}
                      onClick={() => changeStatus(agent.id, 'activate')}
                    >
                      تفعيل
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="lv-hint">معروض أول 60 دور من {agentRows.length}.</p>
      </Panel>
      {spec && (
        <Panel
          title={`مواصفات الدور — ${spec.agent_code}`}
          hint="اللي السجل بيحتفظ بيه عن الدور. أي خانة فاضية معناها إن السجل مش حافظها، مش إنها غير مطلوبة."
        >
          <table className="lv-table">
            <tbody>
              {(
                [
                  ['المسمى', spec.job_title],
                  ['المدير', spec.manager_agent_code ?? spec.reports_to_label ?? '—'],
                  ['إصدار الدور', spec.role_version],
                  ['المهمة', spec.mission ?? '—'],
                  ['المسؤوليات', (spec.responsibilities ?? []).join('، ') || '—'],
                  ['المدخلات', (spec.inputs ?? []).join('، ') || '—'],
                  ['المخرجات', (spec.outputs ?? []).join('، ') || '—'],
                  ['الأدوات', (spec.tools ?? []).join('، ') || '—'],
                  ['الصلاحيات', spec.authority ?? '—'],
                  ['الممنوعات', spec.prohibitions ?? '—'],
                  ['القيود', spec.restrictions ?? '—'],
                  ['التصعيد', spec.escalation ?? '—'],
                ] as [string, string][]
              ).map(([label, value]) => (
                <tr key={label}>
                  <th>{label}</th>
                  <td>{value}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      )}
      {versionOwner && (
        <Panel
          title={`إصدارات — ${versionOwner.agent_code}`}
          hint="الإصدار وحالته وتاريخ اعتماده، ونص الـ prompt زي ما هو محفوظ. النسخة المسودة لا تُشغّل."
        >
          {versions.loading && <p className="lv-hint">بيتم التحميل…</p>}
          {versions.error && <p className="lv-error">{versions.error}</p>}
          {!versions.loading && !versions.error && (versions.data ?? []).length === 0 && (
            <p className="lv-hint">مفيش إصدارات مسجلة للدور ده.</p>
          )}
          {(versions.data ?? []).map((version) => (
            <div key={version.id} className="lv-version" data-version={version.version_number}>
              <div>
                <b>v{version.version_number}</b> <Pill value={version.status} />{' '}
                <span className="lv-muted">
                  {version.approved_at ? when(version.approved_at) : 'مش معتمد'}
                </span>
              </div>
              <details>
                <summary>نص الـ prompt</summary>
                <pre dir="ltr" className="lv-prompt">
                  {version.system_prompt ?? 'الإصدار ده مش حافظ prompt.'}
                </pre>
              </details>
            </div>
          ))}
        </Panel>
      )}
      <Panel title="نسخ التشغيل" hint="نسخة التشغيل بتربط الدور بإصدار معتمد وبعميل.">
        <table className="lv-table">
          <thead>
            <tr>
              <th>الاسم</th>
              <th>الحالة</th>
              <th>عميل</th>
            </tr>
          </thead>
          <tbody>
            {instanceRows.map((instance) => (
              <tr key={instance.id}>
                <td>{instance.name}</td>
                <td>
                  <Pill value={instance.status} />
                </td>
                <td>{clientCode(instance.tenant_id)}</td>
              </tr>
            ))}
            {instanceRows.length === 0 && (
              <tr>
                <td colSpan={3}>مفيش نسخ تشغيل مسجلة.</td>
              </tr>
            )}
          </tbody>
        </table>
      </Panel>
    </>
  );
}

export function ClientsAdminView() {
  const clients = useAsync((signal) => api.clients(signal), []);
  if (clients.loading) return <Loading what="العملاء" />;
  if (clients.error) return <Failure message={clients.error} onRetry={clients.reload} />;
  const rows: ClientRow[] = clients.data ?? [];
  return (
    <Panel
      title="العملاء"
      hint="كل عميل بتصنيف بياناته وعملته. التصنيف هو اللي بيحدد إذا كانت بياناته حقيقية أو تجريبية."
    >
      <table className="lv-table">
        <thead>
          <tr>
            <th>الكود</th>
            <th>الاسم القانوني</th>
            <th>الحالة</th>
            <th>البلد</th>
            <th>تصنيف البيانات</th>
            <th>عملة التقارير</th>
            <th>المنطقة الزمنية</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id} data-client={row.client_code}>
              <td>{row.client_code}</td>
              <td>{row.legal_name}</td>
              <td>
                <Pill value={row.status} />
              </td>
              <td>{row.country_code ?? '—'}</td>
              <td>{row.data_classification ?? '—'}</td>
              <td>{row.reporting_currency ?? '—'}</td>
              <td>{row.timezone ?? '—'}</td>
            </tr>
          ))}
          {rows.length === 0 && (
            <tr>
              <td colSpan={7}>مفيش عملاء مسجلين.</td>
            </tr>
          )}
        </tbody>
      </table>
      <p className="lv-hint">
        السوق وحجم العقد الشهري والباقة ونطاق الخدمة وحالة التهيئة والمشاكل المفتوحة مش في السجل،
        فالشاشة مش بتعرضهم.
      </p>
    </Panel>
  );
}

export function WorkflowMonitorView() {
  const workflows = useAsync((signal) => api.workflows(signal), []);
  const runs = useAsync((signal) => api.workflowRuns(undefined, signal), []);
  const [busy, setBusy] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  // The controls offered here are the transitions the API accepts, and nothing
  // else: pause on a run that is moving, resume on a paused or interrupted one,
  // cancel on anything not already finished. The router refuses the rest, so
  // offering them would be a button that only ever errors.
  const TERMINAL = new Set(['completed', 'failed', 'cancelled']);
  const canPause = (status: string) => status === 'running' || status === 'pending';
  const canResume = (status: string) => status === 'paused' || status === 'interrupted';
  const canCancel = (status: string) => !TERMINAL.has(status);

  async function act(runId: string, action: 'pause' | 'resume' | 'cancel') {
    setBusy(`${runId}:${action}`);
    setActionError(null);
    try {
      if (action === 'pause') await api.pauseWorkflowRun(runId);
      else if (action === 'resume') await api.resumeWorkflowRun(runId);
      else await api.cancelWorkflowRun(runId);
      runs.reload();
    } catch (error) {
      setActionError(
        error instanceof ApiError
          ? error.message
          : 'التشغيل ما اتغيّرش، والحالة اللي على الشاشة هي الحالة الحقيقية.',
      );
    } finally {
      setBusy(null);
    }
  }

  if (workflows.loading || runs.loading) return <Loading what="مراقبة سير العمل" />;
  if (workflows.error) return <Failure message={workflows.error} onRetry={workflows.reload} />;
  const workflowRows: WorkflowRow[] = workflows.data ?? [];
  const runRows: WorkflowRunRow[] = runs.data ?? [];
  const running = runRows.filter((r) => r.status === 'running' || r.status === 'pending').length;
  const failed = runRows.filter((r) => r.status === 'failed').length;

  return (
    <>
      <div className="lv-kpis">
        <div className="lv-kpi">
          <span className="lv-kpi-label">سير عمل معرّف</span>
          <strong>{workflowRows.length}</strong>
        </div>
        <div className="lv-kpi">
          <span className="lv-kpi-label">تشغيلات جارية</span>
          <strong>{running}</strong>
        </div>
        <div className="lv-kpi">
          <span className="lv-kpi-label">تشغيلات فاشلة</span>
          <strong>{failed}</strong>
        </div>
      </div>
      {actionError && (
        <p className="lv-error" role="alert">
          {actionError}
        </p>
      )}
      <Panel title="سير العمل" hint="التعريفات وحالتها. الحالة بتبان زي ما هي، والتفعيل بيتم من الـ API.">
        <table className="lv-table">
          <thead>
            <tr>
              <th>الكود</th>
              <th>الاسم</th>
              <th>الحالة</th>
            </tr>
          </thead>
          <tbody>
            {workflowRows.map((row) => (
              <tr key={row.id} data-workflow={row.workflow_code}>
                <td>{row.workflow_code}</td>
                <td>{row.workflow_name}</td>
                <td>
                  <Pill value={row.status} />
                </td>
              </tr>
            ))}
            {workflowRows.length === 0 && (
              <tr>
                <td colSpan={3}>مفيش سير عمل معرّف.</td>
              </tr>
            )}
          </tbody>
        </table>
      </Panel>
      <Panel
        title="التشغيلات"
        hint="أحدث 50 تشغيل. سبب الفشل بيظهر زي ما سجله المحرك، ومفيش سبب مخترع. الإيقاف والاستكمال والإلغاء بيتنفذوا في المحرك؛ الاستكمال بيسجّل حدث في الـ outbox."
      >
        <table className="lv-table">
          <thead>
            <tr>
              <th>الحالة</th>
              <th>البداية</th>
              <th>النهاية</th>
              <th>سبب الفشل</th>
              <th>إجراء</th>
            </tr>
          </thead>
          <tbody>
            {runRows.map((row) => (
              <tr key={row.id} data-run-status={row.status} data-run-id={row.id}>
                <td>
                  <Pill value={row.status} />
                </td>
                <td>{when(row.started_at)}</td>
                <td>{when(row.completed_at)}</td>
                <td>{row.failure_reason ?? '—'}</td>
                <td className="lv-row-actions">
                  {canPause(row.status) && (
                    <button
                      type="button"
                      className="lv-btn lv-btn-small"
                      data-action="pause"
                      disabled={busy === `${row.id}:pause`}
                      onClick={() => act(row.id, 'pause')}
                    >
                      إيقاف مؤقت
                    </button>
                  )}
                  {canResume(row.status) && (
                    <button
                      type="button"
                      className="lv-btn lv-btn-small lv-btn-ok"
                      data-action="resume"
                      disabled={busy === `${row.id}:resume`}
                      onClick={() => act(row.id, 'resume')}
                    >
                      استكمال
                    </button>
                  )}
                  {canCancel(row.status) && (
                    <button
                      type="button"
                      className="lv-btn lv-btn-small lv-btn-no"
                      data-action="cancel"
                      disabled={busy === `${row.id}:cancel`}
                      onClick={() => act(row.id, 'cancel')}
                    >
                      إلغاء
                    </button>
                  )}
                  {!canPause(row.status) && !canResume(row.status) && !canCancel(row.status) && '—'}
                </td>
              </tr>
            ))}
            {runRows.length === 0 && (
              <tr>
                <td colSpan={5}>مفيش تشغيلات لسه.</td>
              </tr>
            )}
          </tbody>
        </table>
      </Panel>
    </>
  );
}

export function SystemHealthView() {
  const health = useAsync<SystemHealth>((signal) => api.systemHealth(signal), []);
  if (health.loading) return <Loading what="حالة النظام" />;
  if (health.error) return <Failure message={health.error} onRetry={health.reload} />;
  const data = health.data;
  return (
    <Panel
      title="حالة النظام"
      hint="اللي النظام بيقدر يقوله عن نفسه دلوقتي: قاعدة البيانات ومفاتيح الإيقاف. مفيش مراقبة خارجية ولا تنبيهات."
    >
      <table className="lv-table">
        <tbody>
          <tr>
            <th>قاعدة البيانات</th>
            <td>
              <Pill value={data?.database} />
            </td>
          </tr>
          <tr>
            <th>مفاتيح إيقاف معرّفة</th>
            <td>{data?.kill_switch_count ?? 0}</td>
          </tr>
          <tr>
            <th>مفعّلة دلوقتي</th>
            <td>{(data?.kill_switches_engaged ?? []).length}</td>
          </tr>
          <tr>
            <th>المفاتيح المفعّلة</th>
            <td>{(data?.kill_switches_engaged ?? []).join('، ') || 'مفيش'}</td>
          </tr>
        </tbody>
      </table>
      <p className="lv-hint">
        مفيش مقاييس أداء ولا تنبيهات ولا اتفاقية خدمة: الشاشة دي بتقول اللي متاح، ومش بتدّعي مراقبة
        مش موجودة.
      </p>
    </Panel>
  );
}

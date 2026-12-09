/**
 * Hand-written demo data for the static File: invented to exercise the screens, never measured, never from the backend.
 *
 * Nothing here is a real figure. The live app's screens are reused unchanged, so
 * they render whatever this file says; every screen that reads it carries the
 * demo banner. Amounts are round numbers chosen to be obviously illustrative.
 */
import type {
  AccountCodeMappingRow,
  AgentInstanceRow,
  AgentPerformance,
  AgentRow,
  AgentVersionRow,
  ApprovalQueue,
  ApprovalRequest,
  BudgetRow,
  ClientRow,
  CompanyOverview,
  ContractRow,
  DepartmentRow,
  DocumentRow,
  DocumentVersionRow,
  ExceptionRow,
  ExtractionRow,
  JournalDraftRow,
  JournalEvidenceRow,
  PositionRow,
  Principal,
  ReconciliationRow,
  ReportingRelationshipRow,
  ReportingRunRow,
  SecurityControl,
  SupportRequestRow,
  TaskRow,
  TransactionDraftRow,
  WorkflowRow,
  WorkflowRunRow,
} from '../api/types';

export const PRINCIPAL: Principal = {
  user_id: 'user-demo-founder',
  email: 'founder@demo.local',
  display_name: 'المؤسس (ديمو)',
  user_type: 'founder',
  tenant_id: 'tenant-demo',
  corporate_scope: true,
  auth_provider: 'demo-stub',
  permissions: ['*'],
};

const C1 = 'client-demo-01';
const C2 = 'client-demo-02';

export const CLIENTS: ClientRow[] = [
  {
    id: C1,
    client_code: 'CL-DEMO-01',
    legal_name: 'شركة النيل للتجارة (ديمو)',
    organization_name: 'مجموعة النيل',
    status: 'active',
    data_classification: 'confidential',
    reporting_currency: 'EGP',
    country_code: 'EG',
    preferred_language: 'ar',
    timezone: 'Africa/Cairo',
    activated_at: '2026-11-02T09:00:00+02:00',
    source_reference: 'demo seed',
  },
  {
    id: C2,
    client_code: 'CL-DEMO-02',
    legal_name: 'Delta Logistics (demo)',
    organization_name: 'Delta Group',
    status: 'active',
    data_classification: 'internal',
    reporting_currency: 'USD',
    country_code: 'AE',
    preferred_language: 'en',
    timezone: 'Asia/Dubai',
    activated_at: '2026-11-20T09:00:00+02:00',
    source_reference: 'demo seed',
  },
];

export const DEPARTMENTS: DepartmentRow[] = [
  { id: 'dep-fo', organization_id: 'org-demo', department_code: 'FO', department_name: 'المكتب التنفيذي', description: null, parent_department_id: null, head_agent_role_id: 'role-fo-01', status: 'active' },
  { id: 'dep-ta', organization_id: 'org-demo', department_code: 'TA', department_name: 'التقنية والأتمتة', description: null, parent_department_id: 'dep-fo', head_agent_role_id: 'role-ta-01', status: 'active' },
  { id: 'dep-rc', organization_id: 'org-demo', department_code: 'RC', department_name: 'المخاطر والامتثال', description: null, parent_department_id: 'dep-fo', head_agent_role_id: 'role-rc-01', status: 'active' },
];

export const POSITIONS: PositionRow[] = [
  { id: 'pos-01', department_id: 'dep-fo', code: 'FO-01', title: 'مدير تنفيذي', is_department_head: true, status: 'active' },
  { id: 'pos-02', department_id: 'dep-ta', code: 'TA-06', title: 'مهندس بيانات', is_department_head: false, status: 'active' },
  { id: 'pos-03', department_id: 'dep-rc', code: 'RC-07', title: 'مسؤول صلاحيات', is_department_head: false, status: 'active' },
];

export const REPORTING: ReportingRelationshipRow[] = [
  { id: 'rel-01', subordinate_role_id: 'role-ta-01', manager_role_id: 'role-fo-01', manager_label: 'المكتب التنفيذي', relationship_type: 'line' },
  { id: 'rel-02', subordinate_role_id: 'role-rc-01', manager_role_id: 'role-fo-01', manager_label: 'المكتب التنفيذي', relationship_type: 'line' },
];

export const AGENTS: AgentRow[] = [
  {
    id: 'agent-demo-01',
    agent_code: 'AG-TA-06',
    agent_name: 'وكيل البيانات (ديمو)',
    job_title: 'مهندس بيانات',
    department_id: 'dep-ta',
    role_version: 'v1',
    status: 'active',
    mission: 'يحوّل مستندات العميل لمعاملات جاهزة للمراجعة.',
    responsibilities: ['استخراج البنود', 'مطابقة أكواد الحسابات'],
    inputs: ['مستندات العميل'],
    outputs: ['معاملات مقترحة'],
    tools: ['مستودع المستندات'],
    authority: 'يقترح ولا يعتمد.',
    prohibitions: 'لا يعدّل قيدًا معتمدًا.',
    restrictions: null,
    escalation: 'أي فرق أكبر من حد التسامح يروح للمراجعة.',
    manager_agent_code: 'AG-FO-01',
    reports_to_label: 'المكتب التنفيذي',
  },
  {
    id: 'agent-demo-02',
    agent_code: 'AG-RC-07',
    agent_name: 'وكيل الصلاحيات (ديمو)',
    job_title: 'مسؤول صلاحيات',
    department_id: 'dep-rc',
    role_version: 'v1',
    status: 'suspended',
    mission: 'يراجع الصلاحيات ويسجل كل تغيير.',
    responsibilities: ['مراجعة الطلبات'],
    inputs: ['طلبات الوصول'],
    outputs: ['قرارات مسجلة'],
    tools: [],
    authority: null,
    prohibitions: null,
    restrictions: null,
    escalation: null,
    manager_agent_code: 'AG-FO-01',
    reports_to_label: 'المكتب التنفيذي',
  },
];

export const AGENT_VERSIONS: AgentVersionRow[] = [
  { id: 'av-01', version_number: 1, status: 'approved', approved_at: '2026-11-01T10:00:00+02:00', system_prompt: 'نسخة ديمو للمواصفة.', configuration: { temperature: 0 }, created_at: '2026-11-01T09:00:00+02:00' },
];

export const AGENT_INSTANCES: AgentInstanceRow[] = [
  { id: 'ai-01', agent_role_id: 'agent-demo-01', agent_version_id: 'av-01', tenant_id: 'tenant-demo', name: 'نسخة النيل', status: 'active' },
];

export const TASKS: TaskRow[] = [
  { id: 'task-demo-01', task_code: 'TSK-DEMO-01', task_type: 'reconciliation', title: 'مطابقة حساب البنك — نوفمبر (ديمو)', status: 'in_progress', priority: 'high', due_at: '2026-12-11T17:00:00+02:00', client_id: C1, created_at: '2026-12-08T09:00:00+02:00' },
  { id: 'task-demo-02', task_code: 'TSK-DEMO-02', task_type: 'reporting', title: 'تقرير شهري — نوفمبر (ديمو)', status: 'blocked', priority: 'medium', due_at: '2026-12-12T17:00:00+02:00', client_id: C2, created_at: '2026-12-08T09:30:00+02:00' },
  { id: 'task-demo-03', task_code: 'TSK-DEMO-03', task_type: 'extraction', title: 'استخراج فواتير موردين (ديمو)', status: 'completed', priority: 'low', due_at: null, client_id: C1, created_at: '2026-12-07T11:00:00+02:00' },
];

export const APPROVALS: ApprovalRequest[] = [
  {
    id: 'apr-demo-01',
    activity: 'payment_release',
    approval_type: 'payment',
    requested_action: 'صرف دفعة لمورد (ديمو)',
    target_type: 'transaction_draft',
    target_id: 'td-demo-01',
    amount: '25000.00',
    currency: 'EGP',
    beneficiary: 'مورد ديمو',
    risk_level: 'medium',
    status: 'pending',
    execution_status: 'not_started',
    created_at: '2026-12-09T10:00:00+02:00',
    resolved_at: null,
    evidence: { note: 'ديمو' },
    payload_hash: 'demo-hash-01',
  },
  {
    id: 'apr-demo-02',
    activity: 'journal_posting',
    approval_type: 'journal',
    requested_action: 'ترحيل قيد تسوية (ديمو)',
    target_type: 'journal_draft',
    target_id: 'jd-demo-01',
    amount: null,
    currency: 'EGP',
    beneficiary: null,
    risk_level: 'low',
    status: 'approved',
    execution_status: 'done',
    created_at: '2026-12-08T12:00:00+02:00',
    resolved_at: '2026-12-08T13:00:00+02:00',
    evidence: null,
    payload_hash: 'demo-hash-02',
  },
];

export const APPROVAL_QUEUES: ApprovalQueue[] = [
  { queue: 'founder', count: 1, requests: [APPROVALS[0]] },
  { queue: 'decided', count: 1, requests: [APPROVALS[1]] },
];

export const EXCEPTIONS: ExceptionRow[] = [
  {
    id: 'exc-demo-01',
    exception_code: 'EXC-DEMO-01',
    category: 'matching',
    severity: 'high',
    description: 'فرق 1,200 جنيه في مطابقة البنك (ديمو).',
    status: 'open',
    client_id: C1,
    task_id: 'task-demo-01',
    financial_impact: '1200.00',
    currency: 'EGP',
    resolution: null,
    resolved_at: null,
  },
];

export const BUDGETS: BudgetRow[] = [
  {
    code: 'bud-demo-01',
    scope: 'tenant',
    scope_key: 'tenant-demo',
    currency: 'USD',
    per_run_limit: '0.50',
    daily_limit: '5.00',
    monthly_limit: '60.00',
    max_retries: 2,
    max_tool_calls: 20,
    warn_threshold_pct: 70,
    throttle_threshold_pct: 85,
    hard_stop_threshold_pct: 100,
    active: true,
    source_reference: 'demo seed',
    spend: { today: '0.40', month: '6.10' },
    state: 'ok',
  },
];

export const CONTROLS: SecurityControl[] = [
  { code: 'kill.payments', engaged: false, source: 'demo', reason: null, engaged_at: null },
  { code: 'kill.extraction', engaged: true, source: 'demo', reason: 'ديمو: مفتاح الموديل غايب', engaged_at: '2026-12-09T09:00:00+02:00' },
];

export const REPORTING_RUNS: ReportingRunRow[] = [
  { id: 'run-demo-01', client_id: C1, report_type: 'monthly', reporting_period: '2026-11', reporting_currency: 'EGP', review_status: 'in_review', publication_status: 'not_released', document_id: 'doc-demo-01', created_at: '2026-12-08T15:00:00+02:00', released_at: null },
  { id: 'run-demo-02', client_id: C2, report_type: 'monthly', reporting_period: '2026-11', reporting_currency: 'USD', review_status: 'validated', publication_status: 'released', document_id: 'doc-demo-02', created_at: '2026-12-07T15:00:00+02:00', released_at: '2026-12-08T10:00:00+02:00' },
];

export const DOCUMENTS: DocumentRow[] = [
  { id: 'doc-demo-01', client_id: C1, document_code: 'DOC-DEMO-01', document_type: 'bank_statement', file_name: 'bank-nov.pdf (ديمو)', mime_type: 'application/pdf', file_size: 48211, storage_key: 'demo/bank-nov.pdf', checksum_sha256: 'demo-checksum-01', classification: 'confidential', processing_status: 'extracted', received_at: '2026-12-08T09:10:00+02:00' },
  { id: 'doc-demo-02', client_id: C2, document_code: 'DOC-DEMO-02', document_type: 'invoice', file_name: 'invoice-2211.pdf (ديمو)', mime_type: 'application/pdf', file_size: 31200, storage_key: 'demo/invoice-2211.pdf', checksum_sha256: 'demo-checksum-02', classification: 'internal', processing_status: 'received', received_at: '2026-12-08T09:20:00+02:00' },
];

export const DOCUMENT_VERSIONS: DocumentVersionRow[] = [
  { id: 'dv-demo-01', document_id: 'doc-demo-01', version_number: 1, storage_key: 'demo/bank-nov.pdf', checksum_sha256: 'demo-checksum-01', created_at: '2026-12-08T09:10:00+02:00' },
];

export const EXTRACTIONS: ExtractionRow[] = [
  { id: 'ex-demo-01', document_id: 'doc-demo-01', extraction_model: 'stub', validation_status: 'pending', created_at: '2026-12-08T09:30:00+02:00' },
];

export const TRANSACTION_DRAFTS: TransactionDraftRow[] = [
  { id: 'td-demo-01', client_id: C1, transaction_type: 'payment', transaction_date: '2026-11-30', reference_number: 'REF-DEMO-01', description: 'دفعة مورد (ديمو)', amount: '25000.00', currency: 'EGP', proposed_account_code: '5100', transaction_status: 'pending_approval', document_id: 'doc-demo-01', journal_draft_id: 'jd-demo-01', created_at: '2026-12-08T10:00:00+02:00' },
];

export const JOURNAL_DRAFTS: JournalDraftRow[] = [
  { id: 'jd-demo-01', client_id: C1, journal_reference: 'JV-DEMO-01', journal_date: '2026-11-30', currency: 'EGP', total_debits: '25000.00', total_credits: '25000.00', journal_status: 'draft', created_at: '2026-12-08T10:05:00+02:00' },
];

export const JOURNAL_EVIDENCE: JournalEvidenceRow[] = [
  { line_id: 'jl-demo-01', line_number: 1, account_code: '5100', document: { id: 'doc-demo-01', file_name: 'bank-nov.pdf (ديمو)', document_type: 'bank_statement', processing_status: 'extracted' } },
];

export const MAPPINGS: AccountCodeMappingRow[] = [
  { id: 'map-demo-01', client_id: C1, currency: 'EGP', source_field: 'counterparty', source_value: 'مورد ديمو', side: 'debit', account_code: '5100', source_reference: 'demo seed', created_at: '2026-12-01T09:00:00+02:00' },
];

export const RECONCILIATIONS: ReconciliationRow[] = [
  { id: 'rec-demo-01', client_id: C1, reconciliation_type: 'bank', account_reference: 'EG-0001', period_start: '2026-11-01', period_end: '2026-11-30', source_balance: '125000.00', book_balance: '123800.00', difference: '1200.00', currency: 'EGP', status: 'open', completed_at: null },
];

export const CONTRACTS: ContractRow[] = [
  { id: 'con-demo-01', client_id: C1, contract_number: 'CT-DEMO-01', contract_status: 'active', signed_date: '2026-10-28', start_date: '2026-11-01', end_date: '2027-10-31' },
];

export const SUPPORT: SupportRequestRow[] = [
  { id: 'sup-demo-01', client_id: C1, subject: 'طلب توضيح على تقرير نوفمبر (ديمو)', body: 'محتاج تفصيل بند المصروفات.', status: 'open', opened_by: 'portal@demo.local', opened_by_client_user: true, client_note: null, internal_note: null, created_at: '2026-12-09T08:00:00+02:00', updated_at: null },
];

export const WORKFLOWS: WorkflowRow[] = [
  { id: 'wf-demo-01', workflow_code: 'WF-01', workflow_name: 'الإقفال الشهري (ديمو)', owner_agent_role_id: 'agent-demo-01', description: 'دورة إقفال تجريبية.', status: 'active' },
];

export const WORKFLOW_RUNS: WorkflowRunRow[] = [
  { id: 'wfr-demo-01', workflow_version_id: 'wf-demo-01', client_id: C1, engagement_id: null, status: 'running', started_at: '2026-12-09T08:30:00+02:00', completed_at: null, correlation_id: 'corr-demo-01', failure_reason: null },
];

const COSTS = {
  currency: 'USD',
  today: '0.40',
  last_7_days: '2.10',
  this_month: '6.10',
  by_currency_this_month: { USD: '6.10' },
  input_tokens_this_month: 182000,
  output_tokens_this_month: 41000,
  runs_today: 4,
  windows: { last_24h: '0.40', last_7_days: '2.10' },
};

export const COMPANY: CompanyOverview = {
  generated_at: '2026-12-09T21:00:00+02:00',
  organization_name: 'وكالة العمليات المالية (ديمو)',
  departments: DEPARTMENTS.length,
  agents: { total: AGENTS.length, by_status: { active: 1, suspended: 1 } },
  agent_instances: AGENT_INSTANCES.length,
  clients: { total: CLIENTS.length, by_status: { active: 2 } },
  tasks: { total: TASKS.length, by_status: { in_progress: 1, blocked: 1, completed: 1 }, open: 2, overdue: 0 },
  approvals: { pending: 1, by_type: { payment: 1 }, oldest_pending_at: '2026-12-09T10:00:00+02:00', decided: 1 },
  exceptions: { total: 1, unresolved: 1, by_severity: { high: 1 }, by_status: { open: 1 } },
  costs: COSTS,
  system_health: { database: 'ok', kill_switches_engaged: ['kill.extraction'], kill_switch_count: 1 },
};

export const AGENT_PERFORMANCE: AgentPerformance = {
  generated_at: '2026-12-09T21:00:00+02:00',
  roles: { total: AGENTS.length, by_status: { active: 1, suspended: 1 } },
  runs_by_status: { succeeded: 12, failed: 1, running: 1 },
  runs_last_24h: 4,
  runs_last_7_days: 14,
  failures_last_7_days: 1,
};

export const EXCEPTION_SUMMARY = COMPANY.exceptions;

export const HEALTH = COMPANY.system_health;

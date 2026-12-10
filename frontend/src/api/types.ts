/**
 * Types for the API v1 payloads these screens read (TIS-001 Part 6).
 *
 * Only the fields the screens render are typed. Everything is optional where
 * the database column is nullable, because a null there means "no document
 * states a value", and the UI must show that as empty rather than invent one.
 */

export interface Principal {
  user_id: string;
  email: string;
  display_name: string | null;
  user_type: string;
  tenant_id: string | null;
  corporate_scope: boolean;
  auth_provider: string;
  permissions: string[];
}

export interface LoginResult {
  access_token: string;
  token_type: string;
  expires_in: number;
  principal: Principal;
}

export interface StatusCount {
  total: number;
  by_status: Record<string, number>;
}

export interface TaskSummary {
  total: number;
  by_status: Record<string, number>;
  open: number;
  overdue: number;
}

export interface ApprovalSummary {
  pending: number;
  by_type: Record<string, number>;
  oldest_pending_at: string | null;
  decided: number;
}

export interface ExceptionSummary {
  total: number;
  unresolved: number;
  by_severity: Record<string, number>;
  by_status: Record<string, number>;
}

export interface CostSummary {
  currency: string | null;
  today: string;
  last_7_days: string;
  this_month: string;
  by_currency_this_month: Record<string, string>;
  input_tokens_this_month: number;
  output_tokens_this_month: number;
  runs_today: number;
  windows: Record<string, string>;
}

export interface SystemHealth {
  database: string;
  kill_switches_engaged: string[];
  kill_switch_count: number;
}

export interface CompanyOverview {
  generated_at: string;
  organization_name: string | null;
  departments: number;
  agents: StatusCount;
  agent_instances: number;
  clients: StatusCount;
  tasks: TaskSummary;
  approvals: ApprovalSummary;
  exceptions: ExceptionSummary;
  costs: CostSummary;
  system_health: SystemHealth;
}

export interface AgentPerformance {
  generated_at: string;
  roles: StatusCount;
  runs_by_status: Record<string, number>;
  runs_last_24h: number;
  runs_last_7_days: number;
  failures_last_7_days: number;
}

export interface ApprovalRequest {
  id: string;
  activity: string;
  approval_type: string;
  requested_action: string;
  target_type: string;
  target_id: string;
  amount: string | null;
  currency: string | null;
  beneficiary: string | null;
  risk_level: string | null;
  status: string;
  execution_status: string;
  created_at: string;
  resolved_at: string | null;
  evidence: Record<string, unknown> | null;
  payload_hash: string;
}

export interface ApprovalQueue {
  queue: string;
  count: number;
  requests: ApprovalRequest[];
}

export interface TaskRow {
  id: string;
  task_code: string;
  task_type: string;
  title: string;
  status: string;
  priority: string;
  due_at: string | null;
  client_id: string | null;
  created_at: string;
}

export interface AgentRow {
  id: string;
  agent_code: string;
  agent_name: string;
  job_title: string;
  department_id: string;
  role_version: string;
  status: string;
  // The job specification F-03 asks for, as the registry holds it. Every one of
  // these is nullable: a field the registry does not hold stays empty.
  mission?: string | null;
  responsibilities?: string[] | null;
  inputs?: string[] | null;
  outputs?: string[] | null;
  tools?: string[] | null;
  authority?: string | null;
  prohibitions?: string | null;
  restrictions?: string | null;
  escalation?: string | null;
  manager_agent_code?: string | null;
  reports_to_label?: string | null;
}

export interface ExceptionRow {
  id: string;
  exception_code: string | null;
  category: string | null;
  severity: string | null;
  description: string | null;
  status: string | null;
  client_id: string | null;
  task_id: string | null;
  financial_impact: string | null;
  currency: string | null;
  resolution: string | null;
  resolved_at: string | null;
}

export interface BudgetRow {
  code: string;
  scope: string;
  scope_key: string | null;
  currency: string;
  per_run_limit: string | null;
  daily_limit: string | null;
  monthly_limit: string | null;
  max_retries: number | null;
  max_tool_calls: number | null;
  warn_threshold_pct: number;
  throttle_threshold_pct: number;
  hard_stop_threshold_pct: number;
  active: boolean;
  source_reference: string | null;
  spend: Record<string, string>;
  state: string;
}

export interface SecurityControl {
  code: string;
  engaged: boolean;
  source: string;
  reason: string | null;
  engaged_at: string | null;
}

/* --- reporting, documents, prepared transactions (TIS-001 6.10, 21 F) --- */

export interface ClientRow {
  id: string;
  client_code: string;
  legal_name: string;
  organization_name: string | null;
  status: string;
  data_classification: string | null;
  reporting_currency: string | null;
  country_code: string | null;
  preferred_language: string | null;
  timezone: string | null;
  activated_at: string | null;
  source_reference: string | null;
}

export interface ReportingRunRow {
  id: string;
  client_id: string | null;
  report_type: string | null;
  reporting_period: string | null;
  reporting_currency: string | null;
  /** API names; the database columns are validation_status / release_status. */
  review_status: string | null;
  publication_status: string | null;
  document_id: string | null;
  created_at: string | null;
  released_at: string | null;
}

export interface DocumentRow {
  id: string;
  client_id: string | null;
  document_code: string | null;
  document_type: string | null;
  file_name: string | null;
  mime_type: string | null;
  file_size: number | null;
  storage_key: string | null;
  checksum_sha256: string | null;
  classification: string | null;
  processing_status: string | null;
  received_at: string | null;
}

export interface DocumentVersionRow {
  id: string;
  document_id: string | null;
  version_number: number | null;
  storage_key: string | null;
  checksum_sha256: string | null;
  created_at: string | null;
}

export interface ExtractionRow {
  id: string;
  document_id: string | null;
  extraction_model: string | null;
  validation_status: string | null;
  created_at: string | null;
}

export interface AccessTicket {
  url: string;
  method: string;
  purpose: string;
  expires_at: string;
}

export interface UploadInitResult {
  document: DocumentRow;
  upload: AccessTicket;
}

export interface TransactionDraftRow {
  id: string;
  client_id: string | null;
  transaction_type: string | null;
  transaction_date: string | null;
  reference_number: string | null;
  description: string | null;
  amount: string | null;
  currency: string | null;
  proposed_account_code: string | null;
  transaction_status: string | null;
  document_id: string | null;
  journal_draft_id: string | null;
  created_at: string | null;
}

export interface JournalDraftRow {
  id: string;
  client_id: string | null;
  journal_reference: string | null;
  journal_date: string | null;
  currency: string | null;
  total_debits: string | null;
  total_credits: string | null;
  journal_status: string | null;
  created_at: string | null;
}

export interface JournalEvidenceRow {
  line_id: string;
  line_number: number | null;
  account_code: string | null;
  document: {
    id: string;
    file_name: string | null;
    document_type: string | null;
    processing_status: string | null;
  } | null;
}

export interface AccountCodeMappingRow {
  id: string;
  client_id: string | null;
  currency: string | null;
  source_field: string;
  source_value: string;
  side: string;
  account_code: string;
  source_reference: string | null;
  created_at: string | null;
}

export interface PromotionResult {
  transaction_draft_id: string;
  journal_draft_id: string;
  journal_reference: string | null;
  mapping: {
    source_field: string;
    source_value: string;
    client_specific: boolean;
    currency_specific: boolean;
    debit_account_code: string;
    credit_account_code: string;
  };
  lines: {
    id: string;
    line_number: number | null;
    account_code: string | null;
    debit_amount: string | null;
    credit_amount: string | null;
  }[];
}

export interface SupportRequestRow {
  id: string;
  client_id: string;
  subject: string;
  body: string;
  status: string;
  opened_by: string | null;
  opened_by_client_user: boolean;
  client_note: string | null;
  /** Null for a portal caller: the API never sends it, it does not hide it here. */
  internal_note: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface ReconciliationRow {
  id: string;
  client_id: string | null;
  reconciliation_type: string | null;
  account_reference: string | null;
  period_start: string | null;
  period_end: string | null;
  source_balance: string | null;
  book_balance: string | null;
  difference: string | null;
  currency: string | null;
  status: string | null;
  completed_at: string | null;
}

export interface ContractRow {
  id: string;
  client_id: string;
  contract_number: string;
  contract_status: string;
  signed_date: string | null;
  start_date: string | null;
  end_date: string | null;
}

export interface DepartmentRow {
  id: string;
  organization_id: string;
  department_code: string;
  department_name: string;
  description: string | null;
  parent_department_id: string | null;
  head_agent_role_id: string | null;
  status: string;
}

export interface PositionRow {
  id: string;
  department_id: string;
  code: string;
  title: string;
  is_department_head: boolean;
  status: string;
}

export interface ReportingRelationshipRow {
  id: string;
  subordinate_role_id: string;
  manager_role_id: string | null;
  manager_label: string | null;
  relationship_type: string;
}

export interface AgentVersionRow {
  id: string;
  version_number: number;
  status: string;
  approved_at: string | null;
  system_prompt: string | null;
  configuration: Record<string, unknown> | null;
  created_at: string;
}

export interface AgentInstanceRow {
  id: string;
  agent_role_id: string;
  agent_version_id: string | null;
  tenant_id: string | null;
  name: string;
  status: string;
  /** The runner uses the instance whose name is derived from role and tenant, and no other. */
  used_by_runtime: boolean;
}

export interface WorkflowRow {
  id: string;
  workflow_code: string;
  workflow_name: string;
  owner_agent_role_id: string | null;
  description: string | null;
  status: string;
}

export interface WorkflowRunRow {
  id: string;
  workflow_version_id: string;
  client_id: string | null;
  engagement_id: string | null;
  status: string;
  started_at: string | null;
  completed_at: string | null;
  correlation_id: string;
  failure_reason: string | null;
}

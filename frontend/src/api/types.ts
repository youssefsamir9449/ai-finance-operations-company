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

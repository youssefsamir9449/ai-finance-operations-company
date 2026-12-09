/**
 * The API client every live screen goes through.
 *
 * It carries the three things the backend contract requires (TIS-001 Part 6.2,
 * Part 7.4): the standard response envelope is unwrapped here, so a screen only
 * ever sees `data` or a thrown `ApiError`; every mutating call gets an
 * `Idempotency-Key` unless the caller supplies one; and the bearer token comes
 * from one place, so no screen can fetch without it.
 */
import type {
  AccessTicket,
  AccountCodeMappingRow,
  AgentPerformance,
  BudgetRow,
  ClientRow,
  DocumentRow,
  DocumentVersionRow,
  ExtractionRow,
  JournalDraftRow,
  JournalEvidenceRow,
  PromotionResult,
  ReportingRunRow,
  TransactionDraftRow,
  UploadInitResult,
  AgentRow,
  ApprovalQueue,
  ApprovalRequest,
  CompanyOverview,
  CostSummary,
  ExceptionRow,
  ExceptionSummary,
  LoginResult,
  Principal,
  AgentInstanceRow,
  AgentVersionRow,
  ContractRow,
  DepartmentRow,
  PositionRow,
  ReconciliationRow,
  ReportingRelationshipRow,
  WorkflowRow,
  WorkflowRunRow,
  SecurityControl,
  SupportRequestRow,
  SystemHealth,
  TaskRow,
} from './types';

export interface Envelope<T> {
  success: boolean;
  data: T;
  meta: { request_id: string; timestamp?: string };
  error: { code: string; message: string; details?: unknown } | null;
}

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly details?: unknown;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

const BASE: string = (import.meta.env.VITE_API_BASE as string | undefined) ?? '/api/v1';
const TOKEN_KEY = 'acos.access_token';

/** Session storage, not local: closing the tab ends the session. */
export function getToken(): string | null {
  try {
    return window.sessionStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string): void {
  try {
    window.sessionStorage.setItem(TOKEN_KEY, token);
  } catch {
    /* private mode: the token stays in memory for this page only */
  }
}

export function clearToken(): void {
  try {
    window.sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    /* nothing to clear */
  }
}

let memoryToken: string | null = null;

function currentToken(): string | null {
  return memoryToken ?? getToken();
}

export function rememberToken(token: string | null): void {
  memoryToken = token;
  if (token) setToken(token);
  else clearToken();
}

function idempotencyKey(): string {
  const cryptoObj = window.crypto as Crypto | undefined;
  if (cryptoObj && typeof cryptoObj.randomUUID === 'function') return cryptoObj.randomUUID();
  return `idem-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

const MUTATING = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE';
  body?: unknown;
  idempotencyKey?: string;
  auth?: boolean;
  signal?: AbortSignal;
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method ?? 'GET';
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (options.body !== undefined) headers['Content-Type'] = 'application/json';
  if (options.auth !== false) {
    const token = currentToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }
  if (MUTATING.has(method)) headers['Idempotency-Key'] = options.idempotencyKey ?? idempotencyKey();

  let response: Response;
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      signal: options.signal,
    });
  } catch (error) {
    throw new ApiError(0, 'NETWORK_ERROR', 'The API could not be reached.', String(error));
  }

  const text = await response.text();
  let payload: unknown = null;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = null;
    }
  }

  const envelope = payload as Envelope<T> | null;
  if (envelope && typeof envelope === 'object' && 'success' in envelope) {
    if (envelope.success) return envelope.data;
    const code = envelope.error?.code ?? 'HTTP_ERROR';
    if (response.status === 401) rememberToken(null);
    throw new ApiError(
      response.status,
      code,
      envelope.error?.message ?? 'The request could not be completed.',
      envelope.error?.details,
    );
  }

  if (!response.ok) {
    if (response.status === 401) rememberToken(null);
    throw new ApiError(response.status, 'HTTP_ERROR', `Request failed (${response.status}).`);
  }
  return payload as T;
}

/* ------------------------------------------------------------------ */
/* Auth                                                                */
/* ------------------------------------------------------------------ */

export async function login(email: string, password: string): Promise<LoginResult> {
  const result = await request<LoginResult>('/auth/login', {
    method: 'POST',
    body: { email, password },
    auth: false,
  });
  rememberToken(result.access_token);
  return result;
}

export async function me(): Promise<Principal> {
  return request<Principal>('/auth/me');
}

export function logout(): void {
  rememberToken(null);
}

/* ------------------------------------------------------------------ */
/* Screens                                                             */
/* ------------------------------------------------------------------ */

/**
 * Send a file to the short-lived ticket the API minted (TIS-001 Part 6.10).
 * The ticket URL is same-origin and already carries its own authorization, so
 * this path deliberately does not go through `request`: no bearer token, no
 * envelope, raw bytes.
 */
export async function uploadToTicket(url: string, file: File): Promise<void> {
  const response = await fetch(url, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/octet-stream' },
    body: file,
  });
  if (response.ok) return;
  let message = `الرفع فشل (${response.status})`;
  try {
    const body = (await response.json()) as Envelope<unknown>;
    message = body?.error?.message ?? message;
  } catch {
    /* keep the status message */
  }
  throw new ApiError(response.status, 'UPLOAD_FAILED', message);
}

export const api = {
  companyOverview: (signal?: AbortSignal) =>
    request<CompanyOverview>('/dashboard/company', { signal }),
  costs: (signal?: AbortSignal) => request<CostSummary>('/dashboard/costs', { signal }),
  agentsPerformance: (signal?: AbortSignal) =>
    request<AgentPerformance>('/dashboard/agents', { signal }),
  systemHealth: (signal?: AbortSignal) => request<SystemHealth>('/dashboard/system-health', { signal }),

  approvalQueues: (signal?: AbortSignal) => request<ApprovalQueue[]>('/approvals/queues', { signal }),
  decideApproval: (id: string, decision: 'approved' | 'rejected', reason?: string) =>
    request<ApprovalRequest>(`/approvals/${id}/${decision === 'approved' ? 'approve' : 'reject'}`, {
      method: 'POST',
      body: reason ? { decision_reason: reason } : {},
    }),

  tasks: (signal?: AbortSignal) => request<TaskRow[]>('/tasks', { signal }),
  agents: (signal?: AbortSignal) => request<AgentRow[]>('/agents', { signal }),

  exceptions: (signal?: AbortSignal) => request<ExceptionRow[]>('/exceptions', { signal }),
  exceptionsSummary: (signal?: AbortSignal) =>
    request<ExceptionSummary>('/dashboard/exceptions', { signal }),
  escalateException: (id: string, severity: string) =>
    request<ExceptionRow>(`/exceptions/${id}/escalate`, { method: 'POST', body: { severity } }),
  resolveException: (id: string, resolution: string, status: string) =>
    request<ExceptionRow>(`/exceptions/${id}/resolve`, {
      method: 'POST',
      body: { resolution, status },
    }),

  budgets: (signal?: AbortSignal) => request<BudgetRow[]>('/budgets', { signal }),

  clients: (signal?: AbortSignal) => request<ClientRow[]>('/clients', { signal }),
  createClient: (body: {
    client_code: string;
    legal_name: string;
    data_classification: string;
    country_code?: string | null;
    reporting_currency?: string | null;
  }) => request<ClientRow>('/clients', { method: 'POST', body }),
  updateClient: (
    clientId: string,
    body: {
      legal_name?: string;
      country_code?: string | null;
      reporting_currency?: string | null;
    },
  ) => request<ClientRow>(`/clients/${clientId}`, { method: 'PATCH', body }),

  reportingRuns: (clientId: string, signal?: AbortSignal) =>
    request<ReportingRunRow[]>(`/clients/${clientId}/reporting-runs`, { signal }),
  submitReport: (runId: string) =>
    request<ReportingRunRow>(`/reporting-runs/${runId}/submit-review`, { method: 'POST', body: {} }),
  validateReport: (runId: string, status: 'validated' | 'rejected') =>
    request<ReportingRunRow>(`/reporting-runs/${runId}/validate`, { method: 'POST', body: { status } }),
  releaseReport: (runId: string, approvalRequestId: string) =>
    request<ReportingRunRow>(`/reporting-runs/${runId}/release`, {
      method: 'POST',
      body: { approval_request_id: approvalRequestId },
    }),
  approvedApprovals: (signal?: AbortSignal) =>
    request<ApprovalRequest[]>('/approvals?status=approved', { signal }),

  documents: (clientId: string, signal?: AbortSignal) =>
    request<DocumentRow[]>(`/clients/${clientId}/documents`, { signal }),
  documentVersions: (documentId: string, signal?: AbortSignal) =>
    request<DocumentVersionRow[]>(`/documents/${documentId}/versions`, { signal }),
  documentExtractions: (documentId: string, signal?: AbortSignal) =>
    request<ExtractionRow[]>(`/documents/${documentId}/extractions`, { signal }),
  initiateUpload: (body: {
    client_id: string;
    file_name: string;
    mime_type: string;
    file_size: number;
  }) => request<UploadInitResult>('/documents/upload', { method: 'POST', body }),
  requestExtraction: (documentId: string) =>
    request<ExtractionRow>(`/documents/${documentId}/extract`, { method: 'POST', body: {} }),
  validateExtraction: (documentId: string, decision: 'validated' | 'rejected') =>
    request<{ document_id: string; processing_status: string | null }>(
      `/documents/${documentId}/validate`,
      { method: 'POST', body: { decision } },
    ),
  downloadUrl: (documentId: string) =>
    request<AccessTicket>(`/documents/${documentId}/download-url`, { method: 'POST', body: {} }),

  transactionDrafts: (clientId: string, signal?: AbortSignal) =>
    request<TransactionDraftRow[]>(`/clients/${clientId}/transaction-drafts`, { signal }),
  promoteTransaction: (draftId: string, approvalRequestId: string) =>
    request<PromotionResult>(`/transaction-drafts/${draftId}/promote`, {
      method: 'POST',
      body: { approval_request_id: approvalRequestId },
    }),
  journalDrafts: (clientId: string, signal?: AbortSignal) =>
    request<JournalDraftRow[]>(`/clients/${clientId}/journal-drafts`, { signal }),
  journalEvidence: (draftId: string, signal?: AbortSignal) =>
    request<JournalEvidenceRow[]>(`/journal-drafts/${draftId}/evidence`, { signal }),
  accountCodeMappings: (signal?: AbortSignal) =>
    request<AccountCodeMappingRow[]>('/account-code-mappings', { signal }),

  reconciliations: (clientId: string, signal?: AbortSignal) =>
    request<ReconciliationRow[]>(`/clients/${clientId}/reconciliations`, { signal }),
  contracts: (clientId: string, signal?: AbortSignal) =>
    request<ContractRow[]>(`/clients/${clientId}/contracts`, { signal }),

  supportRequests: (clientId: string, signal?: AbortSignal) =>
    request<SupportRequestRow[]>(`/clients/${clientId}/support-requests`, { signal }),
  openSupportRequest: (clientId: string, body: { subject: string; body: string }) =>
    request<SupportRequestRow>(`/clients/${clientId}/support-requests`, { method: 'POST', body }),
  updateSupportRequest: (id: string, body: { status?: string; client_note?: string }) =>
    request<SupportRequestRow>(`/support-requests/${id}/update`, { method: 'POST', body }),

  departments: (signal?: AbortSignal) => request<DepartmentRow[]>('/departments', { signal }),
  positions: (signal?: AbortSignal) => request<PositionRow[]>('/positions', { signal }),
  reportingRelationships: (signal?: AbortSignal) =>
    request<ReportingRelationshipRow[]>('/reporting-relationships', { signal }),
  suspendAgent: (agentId: string) =>
    request<AgentRow>(`/agents/${agentId}/suspend`, { method: 'POST', body: {} }),
  activateAgent: (agentId: string) =>
    request<AgentRow>(`/agents/${agentId}/activate`, { method: 'POST', body: {} }),
  agentVersions: (agentId: string, signal?: AbortSignal) =>
    request<AgentVersionRow[]>(`/agents/${agentId}/versions`, { signal }),
  agentInstances: (signal?: AbortSignal) =>
    request<AgentInstanceRow[]>('/agent-instances', { signal }),
  workflows: (signal?: AbortSignal) => request<WorkflowRow[]>('/workflows', { signal }),
  workflowRuns: (status?: string, signal?: AbortSignal) =>
    request<WorkflowRunRow[]>(`/workflow-runs${status ? `?status=${status}` : ''}`, { signal }),
  pauseWorkflowRun: (runId: string) =>
    request<WorkflowRunRow>(`/workflow-runs/${runId}/pause`, { method: 'POST', body: {} }),
  resumeWorkflowRun: (runId: string) =>
    request<WorkflowRunRow>(`/workflow-runs/${runId}/resume`, { method: 'POST', body: {} }),
  cancelWorkflowRun: (runId: string) =>
    request<WorkflowRunRow>(`/workflow-runs/${runId}/cancel`, { method: 'POST', body: {} }),

  controls: (signal?: AbortSignal) => request<SecurityControl[]>('/security/controls', { signal }),
  engageControl: (code: string) =>
    request<SecurityControl>(`/security/controls/${code}/engage`, { method: 'POST', body: {} }),
  releaseControl: (code: string) =>
    request<SecurityControl>(`/security/controls/${code}/release`, { method: 'POST', body: {} }),
};

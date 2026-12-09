/**
 * Stub API client for the static File — the one module to swap.
 *
 * The File cannot reach the backend, so this module answers every call the live
 * screens make from `stub/seed.ts` instead of over HTTP. It exports the same
 * names with the same signatures as `frontend/src/api/client.ts`, so switching
 * back to the real backend is replacing this one file with that one.
 *
 * Nothing here fetches. If a screen asks for a call this file does not answer,
 * it fails loudly instead of returning an empty object that would render as a
 * real-looking zero.
 */
import type {
  AccessTicket,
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
  CostSummary,
  DepartmentRow,
  DocumentRow,
  DocumentVersionRow,
  ExceptionRow,
  ExceptionSummary,
  ExtractionRow,
  JournalDraftRow,
  JournalEvidenceRow,
  LoginResult,
  PositionRow,
  Principal,
  PromotionResult,
  ReconciliationRow,
  ReportingRelationshipRow,
  ReportingRunRow,
  SecurityControl,
  SupportRequestRow,
  SystemHealth,
  TaskRow,
  TransactionDraftRow,
  UploadInitResult,
  WorkflowRow,
  WorkflowRunRow,
} from './types';
import * as seed from '../stub/seed';

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(message: string, status = 0, code = 'stub_error') {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

const DEMO_TOKEN = 'demo-token-no-network';
let token: string | null = DEMO_TOKEN;

export function getToken(): string | null {
  return token;
}

export function setToken(next: string): void {
  token = next;
}

export function clearToken(): void {
  token = DEMO_TOKEN;
}

export function rememberToken(next: string | null): void {
  token = next ?? DEMO_TOKEN;
}

export interface RequestOptions {
  method?: string;
  body?: unknown;
  signal?: AbortSignal;
}

/**
 * No route is served over the network here. The screens reach the data through
 * `api` below; a direct `request` call would be a screen talking to the backend,
 * which this File cannot do.
 */
export async function request<T>(path: string, _options: RequestOptions = {}): Promise<T> {
  throw new ApiError(`the demo stub has no HTTP route for ${path}`, 0, 'no_network');
}

export async function login(email: string, _password: string): Promise<LoginResult> {
  return {
    access_token: DEMO_TOKEN,
    token_type: 'bearer',
    expires_in: 3600,
    principal: { ...seed.PRINCIPAL, email: email || seed.PRINCIPAL.email },
  };
}

export async function me(): Promise<Principal> {
  return seed.PRINCIPAL;
}

export function logout(): void {
  token = DEMO_TOKEN;
}

export async function uploadToTicket(_url: string, _file: File): Promise<void> {
  return;
}

const copy = <T>(rows: T[]): T[] => rows.map((row) => ({ ...row }));

const DEMO_TICKET: AccessTicket = {
  url: '#demo-no-download',
  method: 'GET',
  purpose: 'demo',
  expires_at: '2026-12-10T00:00:00+02:00',
};

export const api = {
  companyOverview: async (_signal?: AbortSignal): Promise<CompanyOverview> => seed.COMPANY,
  costs: async (_signal?: AbortSignal): Promise<CostSummary> => seed.COMPANY.costs,
  agentsPerformance: async (_signal?: AbortSignal): Promise<AgentPerformance> => seed.AGENT_PERFORMANCE,
  systemHealth: async (_signal?: AbortSignal): Promise<SystemHealth> => seed.HEALTH,

  approvalQueues: async (_signal?: AbortSignal): Promise<ApprovalQueue[]> => {
    const pending = seed.APPROVALS.filter((row) => row.status === 'pending');
    const decided = seed.APPROVALS.filter((row) => row.status !== 'pending');
    const queues: ApprovalQueue[] = [];
    if (pending.length) queues.push({ queue: 'founder', count: pending.length, requests: copy(pending) });
    if (decided.length) queues.push({ queue: 'decided', count: decided.length, requests: copy(decided) });
    return queues;
  },
  decideApproval: async (
    id: string,
    decision: 'approved' | 'rejected',
    _reason?: string,
  ): Promise<ApprovalRequest> => {
    const row = seed.APPROVALS.find((item) => item.id === id);
    if (!row) throw new ApiError(`no demo approval ${id}`, 404, 'not_found');
    row.status = decision;
    row.resolved_at = '2026-12-09T21:10:00+02:00';
    return { ...row };
  },

  tasks: async (_signal?: AbortSignal): Promise<TaskRow[]> => copy(seed.TASKS),
  agents: async (_signal?: AbortSignal): Promise<AgentRow[]> => copy(seed.AGENTS),

  exceptions: async (_signal?: AbortSignal): Promise<ExceptionRow[]> => copy(seed.EXCEPTIONS),
  exceptionsSummary: async (_signal?: AbortSignal): Promise<ExceptionSummary> => seed.EXCEPTION_SUMMARY,
  escalateException: async (id: string, severity: string): Promise<ExceptionRow> => {
    const row = seed.EXCEPTIONS.find((item) => item.id === id);
    if (!row) throw new ApiError(`no demo exception ${id}`, 404, 'not_found');
    row.severity = severity;
    return { ...row };
  },
  resolveException: async (id: string, resolution: string, status: string): Promise<ExceptionRow> => {
    const row = seed.EXCEPTIONS.find((item) => item.id === id);
    if (!row) throw new ApiError(`no demo exception ${id}`, 404, 'not_found');
    row.resolution = resolution;
    row.status = status;
    row.resolved_at = '2026-12-09T21:10:00+02:00';
    return { ...row };
  },

  budgets: async (_signal?: AbortSignal): Promise<BudgetRow[]> => copy(seed.BUDGETS),

  clients: async (_signal?: AbortSignal): Promise<ClientRow[]> => copy(seed.CLIENTS),
  createClient: async (body: {
    client_code: string;
    legal_name: string;
    data_classification: string;
    country_code?: string | null;
    reporting_currency?: string | null;
  }): Promise<ClientRow> => {
    const row: ClientRow = {
      id: `client-demo-${seed.CLIENTS.length + 1}`,
      client_code: body.client_code,
      legal_name: body.legal_name,
      organization_name: null,
      status: 'draft',
      data_classification: body.data_classification,
      reporting_currency: body.reporting_currency ?? null,
      country_code: body.country_code ?? null,
      preferred_language: 'ar',
      timezone: 'Africa/Cairo',
      activated_at: null,
      source_reference: 'demo stub',
    };
    seed.CLIENTS.push(row);
    return { ...row };
  },
  updateClient: async (
    clientId: string,
    body: { legal_name?: string; country_code?: string | null; reporting_currency?: string | null },
  ): Promise<ClientRow> => {
    const row = seed.CLIENTS.find((item) => item.id === clientId);
    if (!row) throw new ApiError(`no demo client ${clientId}`, 404, 'not_found');
    if (body.legal_name !== undefined) row.legal_name = body.legal_name;
    if (body.country_code !== undefined) row.country_code = body.country_code;
    if (body.reporting_currency !== undefined) row.reporting_currency = body.reporting_currency;
    return { ...row };
  },

  reportingRuns: async (clientId: string, _signal?: AbortSignal): Promise<ReportingRunRow[]> =>
    copy(seed.REPORTING_RUNS.filter((row) => row.client_id === clientId)),
  submitReport: async (runId: string): Promise<ReportingRunRow> => {
    const row = seed.REPORTING_RUNS.find((item) => item.id === runId);
    if (!row) throw new ApiError(`no demo reporting run ${runId}`, 404, 'not_found');
    row.review_status = 'in_review';
    return { ...row };
  },
  validateReport: async (runId: string, status: 'validated' | 'rejected'): Promise<ReportingRunRow> => {
    const row = seed.REPORTING_RUNS.find((item) => item.id === runId);
    if (!row) throw new ApiError(`no demo reporting run ${runId}`, 404, 'not_found');
    row.review_status = status;
    return { ...row };
  },
  releaseReport: async (runId: string, _approvalRequestId: string): Promise<ReportingRunRow> => {
    const row = seed.REPORTING_RUNS.find((item) => item.id === runId);
    if (!row) throw new ApiError(`no demo reporting run ${runId}`, 404, 'not_found');
    row.publication_status = 'released';
    row.released_at = '2026-12-09T21:10:00+02:00';
    return { ...row };
  },
  approvedApprovals: async (_signal?: AbortSignal): Promise<ApprovalRequest[]> =>
    copy(seed.APPROVALS.filter((row) => row.status === 'approved')),

  documents: async (clientId: string, _signal?: AbortSignal): Promise<DocumentRow[]> =>
    copy(seed.DOCUMENTS.filter((row) => row.client_id === clientId)),
  documentVersions: async (documentId: string, _signal?: AbortSignal): Promise<DocumentVersionRow[]> =>
    copy(seed.DOCUMENT_VERSIONS.filter((row) => row.document_id === documentId)),
  documentExtractions: async (documentId: string, _signal?: AbortSignal): Promise<ExtractionRow[]> =>
    copy(seed.EXTRACTIONS.filter((row) => row.document_id === documentId)),
  initiateUpload: async (body: {
    client_id: string;
    file_name: string;
    mime_type: string;
    file_size: number;
  }): Promise<UploadInitResult> => {
    const row: DocumentRow = {
      id: `doc-demo-${seed.DOCUMENTS.length + 1}`,
      client_id: body.client_id,
      document_code: `DOC-DEMO-${seed.DOCUMENTS.length + 1}`,
      document_type: null,
      file_name: body.file_name,
      mime_type: body.mime_type,
      file_size: body.file_size,
      storage_key: null,
      checksum_sha256: null,
      classification: null,
      processing_status: 'received',
      received_at: '2026-12-09T21:10:00+02:00',
    };
    seed.DOCUMENTS.push(row);
    return { document: { ...row }, upload: DEMO_TICKET };
  },
  requestExtraction: async (documentId: string): Promise<ExtractionRow> => {
    const row: ExtractionRow = {
      id: `ex-demo-${seed.EXTRACTIONS.length + 1}`,
      document_id: documentId,
      extraction_model: 'stub',
      validation_status: 'pending',
      created_at: '2026-12-09T21:10:00+02:00',
    };
    seed.EXTRACTIONS.push(row);
    return { ...row };
  },
  validateExtraction: async (
    documentId: string,
    decision: 'validated' | 'rejected',
  ): Promise<{ document_id: string; processing_status: string | null }> => ({
    document_id: documentId,
    processing_status: decision === 'validated' ? 'extracted' : 'rejected',
  }),
  downloadUrl: async (_documentId: string): Promise<AccessTicket> => DEMO_TICKET,

  transactionDrafts: async (clientId: string, _signal?: AbortSignal): Promise<TransactionDraftRow[]> =>
    copy(seed.TRANSACTION_DRAFTS.filter((row) => row.client_id === clientId)),
  promoteTransaction: async (draftId: string, _approvalRequestId: string): Promise<PromotionResult> => ({
    transaction_draft_id: draftId,
    journal_draft_id: 'jd-demo-01',
    journal_reference: 'JV-DEMO-01',
    mapping: {
      source_field: 'counterparty',
      source_value: 'مورد ديمو',
      client_specific: true,
      currency_specific: true,
      debit_account_code: '5100',
      credit_account_code: '1100',
    },
    lines: [
      { id: 'jl-demo-01', line_number: 1, account_code: '5100', debit_amount: '25000.00', credit_amount: null },
      { id: 'jl-demo-02', line_number: 2, account_code: '1100', debit_amount: null, credit_amount: '25000.00' },
    ],
  }),
  journalDrafts: async (clientId: string, _signal?: AbortSignal): Promise<JournalDraftRow[]> =>
    copy(seed.JOURNAL_DRAFTS.filter((row) => row.client_id === clientId)),
  journalEvidence: async (draftId: string, _signal?: AbortSignal): Promise<JournalEvidenceRow[]> =>
    draftId ? copy(seed.JOURNAL_EVIDENCE) : [],
  accountCodeMappings: async (_signal?: AbortSignal): Promise<AccountCodeMappingRow[]> => copy(seed.MAPPINGS),

  reconciliations: async (clientId: string, _signal?: AbortSignal): Promise<ReconciliationRow[]> =>
    copy(seed.RECONCILIATIONS.filter((row) => row.client_id === clientId)),
  contracts: async (clientId: string, _signal?: AbortSignal): Promise<ContractRow[]> =>
    copy(seed.CONTRACTS.filter((row) => row.client_id === clientId)),

  supportRequests: async (clientId: string, _signal?: AbortSignal): Promise<SupportRequestRow[]> =>
    copy(seed.SUPPORT.filter((row) => row.client_id === clientId)),
  openSupportRequest: async (
    clientId: string,
    body: { subject: string; body: string },
  ): Promise<SupportRequestRow> => {
    const row: SupportRequestRow = {
      id: `sup-demo-${seed.SUPPORT.length + 1}`,
      client_id: clientId,
      subject: body.subject,
      body: body.body,
      status: 'open',
      opened_by: seed.PRINCIPAL.email,
      opened_by_client_user: false,
      client_note: null,
      internal_note: null,
      created_at: '2026-12-09T21:10:00+02:00',
      updated_at: null,
    };
    seed.SUPPORT.push(row);
    return { ...row };
  },
  updateSupportRequest: async (
    id: string,
    body: { status?: string; client_note?: string },
  ): Promise<SupportRequestRow> => {
    const row = seed.SUPPORT.find((item) => item.id === id);
    if (!row) throw new ApiError(`no demo support request ${id}`, 404, 'not_found');
    if (body.status) row.status = body.status;
    if (body.client_note !== undefined) row.client_note = body.client_note;
    row.updated_at = '2026-12-09T21:10:00+02:00';
    return { ...row };
  },

  departments: async (_signal?: AbortSignal): Promise<DepartmentRow[]> => copy(seed.DEPARTMENTS),
  positions: async (_signal?: AbortSignal): Promise<PositionRow[]> => copy(seed.POSITIONS),
  reportingRelationships: async (_signal?: AbortSignal): Promise<ReportingRelationshipRow[]> =>
    copy(seed.REPORTING),
  suspendAgent: async (agentId: string): Promise<AgentRow> => {
    const row = seed.AGENTS.find((item) => item.id === agentId);
    if (!row) throw new ApiError(`no demo agent ${agentId}`, 404, 'not_found');
    row.status = 'suspended';
    return { ...row };
  },
  activateAgent: async (agentId: string): Promise<AgentRow> => {
    const row = seed.AGENTS.find((item) => item.id === agentId);
    if (!row) throw new ApiError(`no demo agent ${agentId}`, 404, 'not_found');
    row.status = 'active';
    return { ...row };
  },
  agentVersions: async (_agentId: string, _signal?: AbortSignal): Promise<AgentVersionRow[]> =>
    copy(seed.AGENT_VERSIONS),
  agentInstances: async (_signal?: AbortSignal): Promise<AgentInstanceRow[]> => copy(seed.AGENT_INSTANCES),
  workflows: async (_signal?: AbortSignal): Promise<WorkflowRow[]> => copy(seed.WORKFLOWS),
  workflowRuns: async (status?: string, _signal?: AbortSignal): Promise<WorkflowRunRow[]> =>
    copy(status ? seed.WORKFLOW_RUNS.filter((row) => row.status === status) : seed.WORKFLOW_RUNS),
  pauseWorkflowRun: async (runId: string): Promise<WorkflowRunRow> => setRun(runId, 'paused'),
  resumeWorkflowRun: async (runId: string): Promise<WorkflowRunRow> => setRun(runId, 'running'),
  cancelWorkflowRun: async (runId: string): Promise<WorkflowRunRow> => setRun(runId, 'cancelled'),

  controls: async (_signal?: AbortSignal): Promise<SecurityControl[]> => copy(seed.CONTROLS),
  engageControl: async (code: string): Promise<SecurityControl> => setControl(code, true),
  releaseControl: async (code: string): Promise<SecurityControl> => setControl(code, false),
};

function setRun(runId: string, status: string): WorkflowRunRow {
  const row = seed.WORKFLOW_RUNS.find((item) => item.id === runId);
  if (!row) throw new ApiError(`no demo workflow run ${runId}`, 404, 'not_found');
  row.status = status;
  if (status !== 'running') row.completed_at = '2026-12-09T21:10:00+02:00';
  return { ...row };
}

function setControl(code: string, engaged: boolean): SecurityControl {
  const row = seed.CONTROLS.find((item) => item.code === code);
  if (!row) throw new ApiError(`no demo control ${code}`, 404, 'not_found');
  row.engaged = engaged;
  row.engaged_at = engaged ? '2026-12-09T21:10:00+02:00' : null;
  return { ...row };
}

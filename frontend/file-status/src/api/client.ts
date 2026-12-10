/**
 * The File's client: an API-shaped Demo Stub over synthetic data.
 *
 * The published File is a demonstration. The operational client lives at
 * `frontend/src/api/client.ts` and is not copied here any more: it talks to a
 * real backend, and ADR-001 section 6.2 requires this page to run on synthetic
 * local data with no backend or external API behind it.
 *
 * So this module keeps the same shape the screens were written against — the
 * same exports, the same method names and the same promise types from
 * `./types` — and answers every call from `../demo/fixtures` in memory. There is
 * no `fetch`, no `XMLHttpRequest`, no socket and no base URL here; a screen
 * cannot reach a network through this module even by mistake. `backend/
 * scripts/sync_file_sources.py` no longer writes this file, and
 * `backend/tests/test_status_board.py` fails if it goes back to being a copy.
 *
 * What is simulated, and what a visitor sees about it:
 *
 * - Identity: a synthetic principal per persona (`../demo/session`). No login
 *   call, no token, no session storage of anything real.
 * - Reads: synthetic records, clearly invented, in the payload shapes the
 *   operational API uses.
 * - Actions: applied to the in-memory copy and gone on reload. The screens say
 *   so, and the page carries a permanent banner that says the same.
 *
 * `ApiError` is kept because the screens catch it and show its message; nothing
 * here throws it for a network reason, because there is no network.
 */
import type {
  AccessTicket,
  AccountCodeMappingRow,
  AgentPerformance,
  AgentRow,
  AgentVersionRow,
  AgentInstanceRow,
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
import { createDemoData, type DemoData } from '../demo/fixtures';
import {
  demoPrincipal,
  demoSessionActive,
  endDemoSession,
  startDemoSession,
} from '../demo/session';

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

/** The demonstration's whole mutable state. Reloading the page replaces it. */
let data: DemoData = createDemoData();

/** Start over from the fixtures, for a persona switch or a manual reset. */
export function resetDemoData(): void {
  data = createDemoData();
}

const DEMO_TOKEN = 'demo-session';
let memoryToken: string | null = DEMO_TOKEN;

/**
 * The screens only ask whether a session exists. Nothing is read from or written
 * to browser storage: there is no real token to keep, and the Files renderer's
 * sandboxed frame refuses storage anyway.
 */
export function getToken(): string | null {
  // The demonstration is signed in unless the visitor pressed خروج; choosing a
  // persona starts it again, so a switch never lands on the login screen.
  return demoSessionActive() ? DEMO_TOKEN : memoryToken;
}

export function setToken(token: string): void {
  memoryToken = token;
}

export function clearToken(): void {
  memoryToken = null;
}

export function rememberToken(token: string | null): void {
  memoryToken = token;
}

/* ------------------------------------------------------------------ */
/* Auth: a synthetic principal, never a credential                     */
/* ------------------------------------------------------------------ */

/**
 * Signing in is a formality here: the demonstration starts signed in, and any
 * submitted value returns the persona the visitor is looking at. No credential is
 * stored, checked or transmitted, because there is nothing to authenticate
 * against.
 */
export async function login(_email: string, _password: string): Promise<LoginResult> {
  startDemoSession();
  memoryToken = DEMO_TOKEN;
  return {
    access_token: DEMO_TOKEN,
    token_type: 'demo',
    expires_in: 0,
    principal: demoPrincipal(),
  };
}

export async function me(): Promise<Principal> {
  if (!demoSessionActive()) {
    throw new ApiError(401, 'DEMO_SIGNED_OUT', 'الجلسة التجريبية اتقفلت. اختار الشخصية تاني من فوق.');
  }
  return demoPrincipal();
}

export function logout(): void {
  memoryToken = null;
  endDemoSession();
}

/**
 * The upload the real client performs against a short-lived ticket. Here the file
 * is recorded against the synthetic client and nothing is transmitted: the bytes
 * never leave the page.
 */
export async function uploadToTicket(url: string, file: File): Promise<void> {
  const clientId = demoClientIdFromTicket(url);
  const list = data.documents[clientId] ?? (data.documents[clientId] = []);
  const pending = list.find((row) => row.processing_status === 'awaiting_upload');
  const uploaded: DocumentRow = pending
    ? { ...pending, file_name: file.name, file_size: file.size, processing_status: 'pending_scan', received_at: new Date().toISOString() }
    : {
        id: `demo-doc-${list.length + 1}-${clientId}`,
        client_id: clientId,
        document_code: `DOC-DEMO-${list.length + 1}`,
        document_type: 'uploaded',
        file_name: file.name,
        mime_type: file.type || 'application/octet-stream',
        file_size: file.size,
        storage_key: `demo/${clientId}/${file.name}`,
        checksum_sha256: 'demo-checksum-local',
        classification: 'synthetic',
        processing_status: 'pending_scan',
        received_at: new Date().toISOString(),
      };
  if (pending) {
    data.documents[clientId] = list.map((row) => (row.id === pending.id ? uploaded : row));
  } else {
    list.unshift(uploaded);
  }
  data.documentVersions[uploaded.id] = [
    {
      id: `demo-ver-${uploaded.id}-1`,
      document_id: uploaded.id,
      version_number: 1,
      storage_key: uploaded.storage_key,
      checksum_sha256: uploaded.checksum_sha256,
      created_at: new Date().toISOString(),
    },
  ];
  data.extractions[uploaded.id] = data.extractions[uploaded.id] ?? [];
}

function demoClientIdFromTicket(url: string): string {
  // `demo://upload/<client>/<name>`: the client travels in the ticket so the
  // simulated upload lands on the right synthetic account.
  const parts = url.split('/');
  return parts[3] ?? data.clients[0].id;
}

/* ------------------------------------------------------------------ */
/* Derived summaries                                                   */
/* ------------------------------------------------------------------ */

function countBy<T>(rows: T[], key: (row: T) => string | null | undefined): Record<string, number> {
  const out: Record<string, number> = {};
  for (const row of rows) {
    const value = key(row) ?? 'unknown';
    out[value] = (out[value] ?? 0) + 1;
  }
  return out;
}

function approvalSummary(): CompanyOverview['approvals'] {
  const pending = data.approvals.filter((row) => row.status === 'pending');
  const oldest = pending
    .map((row) => row.created_at)
    .sort()[0] ?? null;
  return {
    pending: pending.length,
    by_type: countBy(pending, (row) => row.approval_type),
    oldest_pending_at: oldest,
    decided: data.approvals.filter((row) => row.status !== 'pending').length,
  };
}

function exceptionSummary(): ExceptionSummary {
  return {
    total: data.exceptions.length,
    unresolved: data.exceptions.filter((row) => row.status !== 'resolved').length,
    by_severity: countBy(data.exceptions, (row) => row.severity),
    by_status: countBy(data.exceptions, (row) => row.status),
  };
}

function taskSummary(): CompanyOverview['tasks'] {
  const open = data.tasks.filter((row) => row.status !== 'completed');
  const overdue = open.filter((row) => row.due_at !== null && row.due_at < new Date().toISOString());
  return {
    total: data.tasks.length,
    by_status: countBy(data.tasks, (row) => row.status),
    open: open.length,
    overdue: overdue.length,
  };
}

function health(): SystemHealth {
  const engaged = data.controls.filter((row) => row.engaged).map((row) => row.code);
  return { database: 'demo (بيانات في الذاكرة)', kill_switches_engaged: engaged, kill_switch_count: engaged.length };
}

/* ------------------------------------------------------------------ */
/* Helpers over the synthetic state                                    */
/* ------------------------------------------------------------------ */

function requireApproval(id: string): ApprovalRequest {
  const found = data.approvals.find((row) => row.id === id);
  if (!found) throw new ApiError(404, 'NOT_FOUND', 'طلب الموافقة التجريبي مش موجود.');
  return found;
}

/**
 * Client-scoped reads answer only for the persona's own client.
 *
 * This is not a security control: every fixture is already in the page, and
 * nothing here can leak anything that is not synthetic. It exists so the
 * demonstration's own access-boundary panel tells the truth — a portal identity
 * asking for another client's records must get the 404 the real API would give
 * it, not a cheerful empty list that reads like an open door.
 */
function assertClientScope(clientId: string): void {
  const principal = demoPrincipal();
  if (principal.corporate_scope) return;
  if (clientId !== principal.tenant_id) {
    throw new ApiError(404, 'NOT_FOUND', 'العميل مش موجود في نطاق حسابك.');
  }
}

function requireClient(id: string): ClientRow {
  const found = data.clients.find((row) => row.id === id);
  if (!found) throw new ApiError(404, 'NOT_FOUND', 'العميل التجريبي مش موجود.');
  return found;
}

function requireRun(runId: string): ReportingRunRow {
  for (const rows of Object.values(data.reportingRuns)) {
    const found = rows.find((row) => row.id === runId);
    if (found) return found;
  }
  throw new ApiError(404, 'NOT_FOUND', 'التقرير التجريبي مش موجود.');
}

function replaceRun(updated: ReportingRunRow): ReportingRunRow {
  const key = updated.client_id ?? '';
  const rows = data.reportingRuns[key] ?? [];
  data.reportingRuns[key] = rows.map((row) => (row.id === updated.id ? updated : row));
  return updated;
}

function requireDocument(documentId: string): DocumentRow {
  for (const rows of Object.values(data.documents)) {
    const found = rows.find((row) => row.id === documentId);
    if (found) return found;
  }
  throw new ApiError(404, 'NOT_FOUND', 'المستند التجريبي مش موجود.');
}

function patchDocument(documentId: string, patch: Partial<DocumentRow>): DocumentRow {
  for (const [clientId, rows] of Object.entries(data.documents)) {
    const index = rows.findIndex((row) => row.id === documentId);
    if (index >= 0) {
      const updated = { ...rows[index], ...patch };
      data.documents[clientId] = rows.map((row) => (row.id === documentId ? updated : row));
      return updated;
    }
  }
  throw new ApiError(404, 'NOT_FOUND', 'المستند التجريبي مش موجود.');
}

function requireWorkflowRun(runId: string): WorkflowRunRow {
  const found = data.workflowRuns.find((row) => row.id === runId);
  if (!found) throw new ApiError(404, 'NOT_FOUND', 'تشغيل سير العمل التجريبي مش موجود.');
  return found;
}

function patchWorkflowRun(runId: string, patch: Partial<WorkflowRunRow>): WorkflowRunRow {
  const current = requireWorkflowRun(runId);
  const updated = { ...current, ...patch };
  data.workflowRuns = data.workflowRuns.map((row) => (row.id === runId ? updated : row));
  return updated;
}

function requireSupport(id: string): SupportRequestRow {
  for (const rows of Object.values(data.support)) {
    const found = rows.find((row) => row.id === id);
    if (found) return found;
  }
  throw new ApiError(404, 'NOT_FOUND', 'التذكرة التجريبية مش موجودة.');
}

function requireControl(code: string): SecurityControl {
  const found = data.controls.find((row) => row.code === code);
  if (!found) throw new ApiError(404, 'NOT_FOUND', 'المفتاح التجريبي مش موجود.');
  return found;
}

function patchControl(code: string, patch: Partial<SecurityControl>): SecurityControl {
  const updated = { ...requireControl(code), ...patch };
  data.controls = data.controls.map((row) => (row.code === code ? updated : row));
  return updated;
}

function requireAgent(agentId: string): AgentRow {
  const found = data.agents.find((row) => row.id === agentId);
  if (!found) throw new ApiError(404, 'NOT_FOUND', 'الوكيل التجريبي مش موجود.');
  return found;
}

function patchAgent(agentId: string, patch: Partial<AgentRow>): AgentRow {
  const updated = { ...requireAgent(agentId), ...patch };
  data.agents = data.agents.map((row) => (row.id === agentId ? updated : row));
  return updated;
}

/* ------------------------------------------------------------------ */
/* Screens                                                             */
/* ------------------------------------------------------------------ */

export const api = {
  companyOverview: async (_signal?: AbortSignal): Promise<CompanyOverview> => ({
    generated_at: new Date().toISOString(),
    organization_name: data.clients[0]?.organization_name ?? null,
    departments: data.departments.length,
    agents: {
      total: data.agents.length,
      by_status: countBy(data.agents, (row) => row.status),
    },
    agent_instances: data.agentInstances.length,
    clients: {
      total: data.clients.length,
      by_status: countBy(data.clients, (row) => row.status),
    },
    tasks: taskSummary(),
    approvals: approvalSummary(),
    exceptions: exceptionSummary(),
    costs: data.costs,
    system_health: health(),
  }),
  costs: async (_signal?: AbortSignal): Promise<CostSummary> => data.costs,
  agentsPerformance: async (_signal?: AbortSignal): Promise<AgentPerformance> => data.performance,
  systemHealth: async (_signal?: AbortSignal): Promise<SystemHealth> => health(),

  approvalQueues: async (_signal?: AbortSignal): Promise<ApprovalQueue[]> => {
    const pending = data.approvals.filter((row) => row.status === 'pending');
    const queues = new Map<string, ApprovalRequest[]>();
    for (const row of pending) {
      queues.set(row.approval_type, [...(queues.get(row.approval_type) ?? []), row]);
    }
    return [...queues.entries()].map(([queue, requests]) => ({ queue, count: requests.length, requests }));
  },
  decideApproval: async (
    id: string,
    decision: 'approved' | 'rejected',
    reason?: string,
  ): Promise<ApprovalRequest> => {
    const current = requireApproval(id);
    const updated: ApprovalRequest = {
      ...current,
      status: decision,
      execution_status: decision === 'approved' ? 'executed' : 'not_executed',
      resolved_at: new Date().toISOString(),
      evidence: { ...(current.evidence ?? {}), decision_reason: reason ?? null, simulated: true },
    };
    data.approvals = data.approvals.map((row) => (row.id === id ? updated : row));
    return updated;
  },

  tasks: async (_signal?: AbortSignal): Promise<TaskRow[]> => data.tasks,
  agents: async (_signal?: AbortSignal): Promise<AgentRow[]> => data.agents,

  exceptions: async (_signal?: AbortSignal): Promise<ExceptionRow[]> => data.exceptions,
  exceptionsSummary: async (_signal?: AbortSignal): Promise<ExceptionSummary> => exceptionSummary(),
  escalateException: async (id: string, severity: string): Promise<ExceptionRow> => {
    const current = data.exceptions.find((row) => row.id === id);
    if (!current) throw new ApiError(404, 'NOT_FOUND', 'الاستثناء التجريبي مش موجود.');
    const updated: ExceptionRow = { ...current, severity, status: 'investigating' };
    data.exceptions = data.exceptions.map((row) => (row.id === id ? updated : row));
    return updated;
  },
  resolveException: async (id: string, resolution: string, status: string): Promise<ExceptionRow> => {
    const current = data.exceptions.find((row) => row.id === id);
    if (!current) throw new ApiError(404, 'NOT_FOUND', 'الاستثناء التجريبي مش موجود.');
    const updated: ExceptionRow = {
      ...current,
      resolution,
      status,
      resolved_at: status === 'resolved' ? new Date().toISOString() : current.resolved_at,
    };
    data.exceptions = data.exceptions.map((row) => (row.id === id ? updated : row));
    return updated;
  },

  budgets: async (_signal?: AbortSignal): Promise<BudgetRow[]> => data.budgets,

  clients: async (_signal?: AbortSignal): Promise<ClientRow[]> => data.clients,
  createClient: async (body: {
    client_code: string;
    legal_name: string;
    data_classification: string;
    country_code?: string | null;
    reporting_currency?: string | null;
  }): Promise<ClientRow> => {
    const created: ClientRow = {
      id: `demo-client-${data.clients.length + 1}`,
      client_code: body.client_code,
      legal_name: body.legal_name,
      organization_name: data.clients[0]?.organization_name ?? null,
      status: 'onboarding',
      data_classification: body.data_classification,
      reporting_currency: body.reporting_currency ?? 'EGP',
      country_code: body.country_code ?? null,
      preferred_language: 'ar',
      timezone: 'Africa/Cairo',
      activated_at: null,
      source_reference: 'demo-simulated',
    };
    data.clients = [...data.clients, created];
    data.documents[created.id] = [];
    data.reportingRuns[created.id] = [];
    data.support[created.id] = [];
    data.contracts[created.id] = [];
    data.reconciliations[created.id] = [];
    data.transactionDrafts[created.id] = [];
    data.journalDrafts[created.id] = [];
    return created;
  },
  updateClient: async (
    clientId: string,
    body: { legal_name?: string; country_code?: string | null; reporting_currency?: string | null },
  ): Promise<ClientRow> => {
    const current = requireClient(clientId);
    const updated: ClientRow = {
      ...current,
      legal_name: body.legal_name ?? current.legal_name,
      country_code: body.country_code ?? current.country_code,
      reporting_currency: body.reporting_currency ?? current.reporting_currency,
    };
    data.clients = data.clients.map((row) => (row.id === clientId ? updated : row));
    return updated;
  },

  reportingRuns: async (clientId: string, _signal?: AbortSignal): Promise<ReportingRunRow[]> => {
    assertClientScope(clientId);
    return data.reportingRuns[clientId] ?? [];
  },
  submitReport: async (runId: string): Promise<ReportingRunRow> => {
    const current = requireRun(runId);
    return replaceRun({ ...current, review_status: 'pending_review' });
  },
  validateReport: async (runId: string, status: 'validated' | 'rejected'): Promise<ReportingRunRow> => {
    const current = requireRun(runId);
    return replaceRun({ ...current, review_status: status });
  },
  releaseReport: async (runId: string, _approvalRequestId: string): Promise<ReportingRunRow> => {
    const current = requireRun(runId);
    return replaceRun({
      ...current,
      publication_status: 'released',
      released_at: new Date().toISOString(),
    });
  },
  approvedApprovals: async (_signal?: AbortSignal): Promise<ApprovalRequest[]> =>
    data.approvals.filter((row) => row.status === 'approved'),

  documents: async (clientId: string, _signal?: AbortSignal): Promise<DocumentRow[]> => {
    assertClientScope(clientId);
    return data.documents[clientId] ?? [];
  },
  documentVersions: async (documentId: string, _signal?: AbortSignal): Promise<DocumentVersionRow[]> =>
    data.documentVersions[documentId] ?? [],
  documentExtractions: async (documentId: string, _signal?: AbortSignal): Promise<ExtractionRow[]> =>
    data.extractions[documentId] ?? [],
  initiateUpload: async (body: {
    client_id: string;
    file_name: string;
    mime_type: string;
    file_size: number;
  }): Promise<UploadInitResult> => {
    requireClient(body.client_id);
    const list = data.documents[body.client_id] ?? (data.documents[body.client_id] = []);
    const document: DocumentRow = {
      id: `demo-doc-new-${list.length + 1}-${body.client_id}`,
      client_id: body.client_id,
      document_code: `DOC-DEMO-${list.length + 1}`,
      document_type: 'uploaded',
      file_name: body.file_name,
      mime_type: body.mime_type,
      file_size: body.file_size,
      storage_key: `demo/${body.client_id}/${body.file_name}`,
      checksum_sha256: 'demo-checksum-local',
      classification: 'synthetic',
      processing_status: 'awaiting_upload',
      received_at: null,
    };
    data.documents[body.client_id] = [document, ...list];
    return {
      document,
      upload: {
        url: `demo://upload/${body.client_id}/${encodeURIComponent(body.file_name)}`,
        method: 'PUT',
        purpose: 'document_upload',
        expires_at: new Date(Date.now() + 15 * 60_000).toISOString(),
      },
    };
  },
  requestExtraction: async (documentId: string): Promise<ExtractionRow> => {
    patchDocument(documentId, { processing_status: 'extraction_requested' });
    const created: ExtractionRow = {
      id: `demo-ext-new-${documentId}`,
      document_id: documentId,
      extraction_model: 'demo-extractor',
      validation_status: 'pending',
      created_at: new Date().toISOString(),
    };
    data.extractions[documentId] = [created, ...(data.extractions[documentId] ?? [])];
    return created;
  },
  validateExtraction: async (
    documentId: string,
    decision: 'validated' | 'rejected',
  ): Promise<{ document_id: string; processing_status: string | null }> => {
    const updated = patchDocument(documentId, {
      processing_status: decision === 'validated' ? 'validated' : 'extraction_rejected',
    });
    data.extractions[documentId] = (data.extractions[documentId] ?? []).map((row, index) =>
      index === 0 ? { ...row, validation_status: decision } : row,
    );
    return { document_id: updated.id, processing_status: updated.processing_status };
  },
  downloadUrl: async (documentId: string): Promise<AccessTicket> => {
    const document = requireDocument(documentId);
    return {
      url: `demo://download/${document.id}/${encodeURIComponent(document.file_name ?? 'document')}`,
      method: 'GET',
      purpose: 'document_download',
      expires_at: new Date(Date.now() + 5 * 60_000).toISOString(),
    };
  },

  transactionDrafts: async (clientId: string, _signal?: AbortSignal): Promise<TransactionDraftRow[]> => {
    assertClientScope(clientId);
    return data.transactionDrafts[clientId] ?? [];
  },
  promoteTransaction: async (draftId: string, _approvalRequestId: string): Promise<PromotionResult> => {
    let found: TransactionDraftRow | null = null;
    for (const [clientId, rows] of Object.entries(data.transactionDrafts)) {
      const current = rows.find((row) => row.id === draftId);
      if (!current) continue;
      const promoted: TransactionDraftRow = { ...current, transaction_status: 'promoted' };
      data.transactionDrafts[clientId] = rows.map((row) => (row.id === draftId ? promoted : row));
      found = promoted;
      break;
    }
    if (found === null) throw new ApiError(404, 'NOT_FOUND', 'المعاملة التجريبية مش موجودة.');
    const journalId = found.journal_draft_id ?? `demo-jdraft-sim-${found.id}`;
    return {
      transaction_draft_id: found.id,
      journal_draft_id: journalId,
      journal_reference: `JV-DEMO-${found.id.slice(-3)}`,
      mapping: {
        source_field: 'transaction_type',
        source_value: found.transaction_type ?? 'unknown',
        client_specific: true,
        currency_specific: true,
        debit_account_code: found.proposed_account_code ?? '5100',
        credit_account_code: '2100',
      },
      lines: [
        {
          id: `${journalId}-l1`,
          line_number: 1,
          account_code: found.proposed_account_code ?? '5100',
          debit_amount: found.amount,
          credit_amount: null,
        },
        {
          id: `${journalId}-l2`,
          line_number: 2,
          account_code: '2100',
          debit_amount: null,
          credit_amount: found.amount,
        },
      ],
    };
  },
  journalDrafts: async (clientId: string, _signal?: AbortSignal): Promise<JournalDraftRow[]> => {
    assertClientScope(clientId);
    return data.journalDrafts[clientId] ?? [];
  },
  journalEvidence: async (draftId: string, _signal?: AbortSignal): Promise<JournalEvidenceRow[]> =>
    data.journalEvidence[draftId] ?? [],
  accountCodeMappings: async (_signal?: AbortSignal): Promise<AccountCodeMappingRow[]> => data.mappings,

  reconciliations: async (clientId: string, _signal?: AbortSignal): Promise<ReconciliationRow[]> => {
    assertClientScope(clientId);
    return data.reconciliations[clientId] ?? [];
  },
  contracts: async (clientId: string, _signal?: AbortSignal): Promise<ContractRow[]> => {
    assertClientScope(clientId);
    return data.contracts[clientId] ?? [];
  },

  supportRequests: async (clientId: string, _signal?: AbortSignal): Promise<SupportRequestRow[]> => {
    assertClientScope(clientId);
    return data.support[clientId] ?? [];
  },
  openSupportRequest: async (
    clientId: string,
    body: { subject: string; body: string },
  ): Promise<SupportRequestRow> => {
    requireClient(clientId);
    const created: SupportRequestRow = {
      id: `demo-ticket-new-${Date.now()}`,
      client_id: clientId,
      subject: body.subject,
      body: body.body,
      status: 'open',
      opened_by: demoPrincipal().email,
      opened_by_client_user: !demoPrincipal().corporate_scope,
      client_note: null,
      internal_note: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    };
    data.support[clientId] = [created, ...(data.support[clientId] ?? [])];
    return created;
  },
  updateSupportRequest: async (
    id: string,
    body: { status?: string; client_note?: string },
  ): Promise<SupportRequestRow> => {
    const current = requireSupport(id);
    const updated: SupportRequestRow = {
      ...current,
      status: body.status ?? current.status,
      client_note: body.client_note ?? current.client_note,
      updated_at: new Date().toISOString(),
    };
    const rows = data.support[current.client_id] ?? [];
    data.support[current.client_id] = rows.map((row) => (row.id === id ? updated : row));
    return updated;
  },

  departments: async (_signal?: AbortSignal): Promise<DepartmentRow[]> => data.departments,
  positions: async (_signal?: AbortSignal): Promise<PositionRow[]> => data.positions,
  reportingRelationships: async (_signal?: AbortSignal): Promise<ReportingRelationshipRow[]> =>
    data.relationships,
  suspendAgent: async (agentId: string): Promise<AgentRow> => patchAgent(agentId, { status: 'suspended' }),
  activateAgent: async (agentId: string): Promise<AgentRow> => patchAgent(agentId, { status: 'active' }),
  agentVersions: async (agentId: string, _signal?: AbortSignal): Promise<AgentVersionRow[]> =>
    data.agentVersions[agentId] ?? [],
  agentInstances: async (_signal?: AbortSignal): Promise<AgentInstanceRow[]> => data.agentInstances,
  workflows: async (_signal?: AbortSignal): Promise<WorkflowRow[]> => data.workflows,
  workflowRuns: async (status?: string, _signal?: AbortSignal): Promise<WorkflowRunRow[]> =>
    status ? data.workflowRuns.filter((row) => row.status === status) : data.workflowRuns,
  pauseWorkflowRun: async (runId: string): Promise<WorkflowRunRow> =>
    patchWorkflowRun(runId, { status: 'paused' }),
  resumeWorkflowRun: async (runId: string): Promise<WorkflowRunRow> =>
    patchWorkflowRun(runId, { status: 'running' }),
  cancelWorkflowRun: async (runId: string): Promise<WorkflowRunRow> =>
    patchWorkflowRun(runId, { status: 'cancelled', completed_at: new Date().toISOString() }),

  controls: async (_signal?: AbortSignal): Promise<SecurityControl[]> => data.controls,
  engageControl: async (code: string): Promise<SecurityControl> =>
    patchControl(code, {
      engaged: true,
      source: 'demo-simulated',
      reason: 'اتفعّل من العرض التجريبي.',
      engaged_at: new Date().toISOString(),
    }),
  releaseControl: async (code: string): Promise<SecurityControl> =>
    patchControl(code, { engaged: false, source: 'demo-simulated', reason: null, engaged_at: null }),
};

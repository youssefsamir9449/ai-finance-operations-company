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
  AgentPerformance,
  BudgetRow,
  AgentRow,
  ApprovalQueue,
  ApprovalRequest,
  CompanyOverview,
  CostSummary,
  ExceptionRow,
  ExceptionSummary,
  LoginResult,
  Principal,
  SecurityControl,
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

  controls: (signal?: AbortSignal) => request<SecurityControl[]>('/security/controls', { signal }),
  engageControl: (code: string) =>
    request<SecurityControl>(`/security/controls/${code}/engage`, { method: 'POST', body: {} }),
  releaseControl: (code: string) =>
    request<SecurityControl>(`/security/controls/${code}/release`, { method: 'POST', body: {} }),
};

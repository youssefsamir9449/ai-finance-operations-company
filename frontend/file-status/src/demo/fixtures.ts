/**
 * The demonstration's synthetic data.
 *
 * Every record here is invented for the published demonstration. None of it is
 * copied from the operational database, from any preview environment, or from a
 * real client: the names, codes, amounts, dates and relationships are made up to
 * be internally consistent, and the client personas are `.invalid` addresses.
 *
 * The shapes are the operational API's own payload types (`../api/types`, a copy
 * of `frontend/src/api/types.ts`), so a screen that reads a field here reads the
 * same field the real client would give it. The figures on the engineering-status
 * board are a different thing entirely: those come from
 * `../status.generated.json` and describe this repository's tests, not this data.
 *
 * The organization and the workforce are the exception to "invented here": the
 * seven divisions, the 83 roles and the six agents are the approved blueprint
 * the File already carries, derived in `./organization` from `../blueprint` and
 * not restated in this file. Their job specifications, missions and any field the
 * blueprint does not record are null here rather than filled in.
 *
 * State lives in memory and is replaced on reload. Nothing is persisted, sent or
 * fetched.
 */
import type {
  AccountCodeMappingRow,
  AgentInstanceRow,
  AgentPerformance,
  AgentRow,
  AgentVersionRow,
  ApprovalRequest,
  BudgetRow,
  ClientRow,
  ContractRow,
  CostSummary,
  DepartmentRow,
  DocumentRow,
  DocumentVersionRow,
  ExceptionRow,
  ExtractionRow,
  JournalDraftRow,
  JournalEvidenceRow,
  PositionRow,
  ReconciliationRow,
  ReportingRelationshipRow,
  ReportingRunRow,
  SecurityControl,
  SupportRequestRow,
  SystemHealth,
  TaskRow,
  TransactionDraftRow,
  WorkflowRow,
  WorkflowRunRow,
} from '../api/types';
import {
  demoAgentInstances,
  demoAgentVersions,
  demoAgents,
  demoDepartments,
  demoPositions,
  demoReportingRelationships,
} from './organization';
import { DEMO_PORTAL_CLIENT_ID } from './session';

const HOUR = 3_600_000;
const DAY = 24 * HOUR;

const ago = (ms: number): string => new Date(Date.now() - ms).toISOString();
const ahead = (ms: number): string => new Date(Date.now() + ms).toISOString();
const hoursAgo = (n: number): string => ago(n * HOUR);
const daysAgo = (n: number): string => ago(n * DAY);
const inDays = (n: number): string => ahead(n * DAY);

export const DEMO_CLIENTS = {
  waha: DEMO_PORTAL_CLIENT_ID,
  delta: 'demo-client-delta',
  sanabel: 'demo-client-sanabel',
};

export const DEMO_ORG_NAME = 'مكتب النيل للمحاسبة والمراجعة (بيانات اصطناعية)';

export interface DemoData {
  clients: ClientRow[];
  departments: DepartmentRow[];
  positions: PositionRow[];
  relationships: ReportingRelationshipRow[];
  agents: AgentRow[];
  agentVersions: Record<string, AgentVersionRow[]>;
  agentInstances: AgentInstanceRow[];
  tasks: TaskRow[];
  approvals: ApprovalRequest[];
  exceptions: ExceptionRow[];
  budgets: BudgetRow[];
  controls: SecurityControl[];
  reportingRuns: Record<string, ReportingRunRow[]>;
  documents: Record<string, DocumentRow[]>;
  documentVersions: Record<string, DocumentVersionRow[]>;
  extractions: Record<string, ExtractionRow[]>;
  transactionDrafts: Record<string, TransactionDraftRow[]>;
  journalDrafts: Record<string, JournalDraftRow[]>;
  journalEvidence: Record<string, JournalEvidenceRow[]>;
  mappings: AccountCodeMappingRow[];
  reconciliations: Record<string, ReconciliationRow[]>;
  contracts: Record<string, ContractRow[]>;
  support: Record<string, SupportRequestRow[]>;
  workflows: WorkflowRow[];
  workflowRuns: WorkflowRunRow[];
  costs: CostSummary;
  performance: AgentPerformance;
  health: SystemHealth;
}

/** A fresh copy of the demonstration, in the state a reload starts from. */
export function createDemoData(): DemoData {
  const clients: ClientRow[] = [
    {
      id: DEMO_CLIENTS.waha,
      client_code: 'WAHA-001',
      legal_name: 'شركة الواحة للتجارة (اصطناعية)',
      organization_name: DEMO_ORG_NAME,
      status: 'active',
      data_classification: 'synthetic',
      reporting_currency: 'EGP',
      country_code: 'EG',
      preferred_language: 'ar',
      timezone: 'Africa/Cairo',
      activated_at: daysAgo(210),
      source_reference: 'demo-fixture',
    },
    {
      id: DEMO_CLIENTS.delta,
      client_code: 'DELT-002',
      legal_name: 'مصنع الدلتا للبلاستيك (اصطناعي)',
      organization_name: DEMO_ORG_NAME,
      status: 'active',
      data_classification: 'synthetic',
      reporting_currency: 'EGP',
      country_code: 'EG',
      preferred_language: 'ar',
      timezone: 'Africa/Cairo',
      activated_at: daysAgo(160),
      source_reference: 'demo-fixture',
    },
    {
      id: DEMO_CLIENTS.sanabel,
      client_code: 'SANA-003',
      legal_name: 'مؤسسة سنابل للتوزيع (اصطناعية)',
      organization_name: DEMO_ORG_NAME,
      status: 'onboarding',
      data_classification: 'synthetic',
      reporting_currency: 'EGP',
      country_code: 'EG',
      preferred_language: 'ar',
      timezone: 'Africa/Cairo',
      activated_at: null,
      source_reference: 'demo-fixture',
    },
  ];

  const departments = demoDepartments();
  const positions = demoPositions();
  const relationships = demoReportingRelationships();
  const agents = demoAgents();
  const agentVersions = demoAgentVersions();
  const agentInstances = demoAgentInstances({ waha: DEMO_CLIENTS.waha, delta: DEMO_CLIENTS.delta });

  const tasks: TaskRow[] = [
    {
      id: 'demo-task-1',
      task_code: 'TSK-1001',
      task_type: 'report',
      title: 'تجهيز تقرير نوفمبر لعميل الواحة',
      status: 'in_progress',
      priority: 'high',
      due_at: inDays(2),
      client_id: DEMO_CLIENTS.waha,
      created_at: daysAgo(2),
    },
    {
      id: 'demo-task-2',
      task_code: 'TSK-1002',
      task_type: 'reconciliation',
      title: 'مطابقة الحساب البنكي الرئيسي — الدلتا',
      status: 'open',
      priority: 'normal',
      due_at: inDays(4),
      client_id: DEMO_CLIENTS.delta,
      created_at: daysAgo(1),
    },
    {
      id: 'demo-task-3',
      task_code: 'TSK-1003',
      task_type: 'documents',
      title: 'استخراج فواتير أكتوبر — الواحة',
      status: 'blocked',
      priority: 'high',
      due_at: daysAgo(1),
      client_id: DEMO_CLIENTS.waha,
      created_at: daysAgo(6),
    },
    {
      id: 'demo-task-4',
      task_code: 'TSK-1004',
      task_type: 'onboarding',
      title: 'استكمال بيانات عميل سنابل',
      status: 'open',
      priority: 'normal',
      due_at: inDays(9),
      client_id: DEMO_CLIENTS.sanabel,
      created_at: daysAgo(3),
    },
    {
      id: 'demo-task-5',
      task_code: 'TSK-1005',
      task_type: 'journal',
      title: 'تجميع قيود التسويات — الدلتا',
      status: 'completed',
      priority: 'normal',
      due_at: daysAgo(4),
      client_id: DEMO_CLIENTS.delta,
      created_at: daysAgo(10),
    },
    {
      id: 'demo-task-6',
      task_code: 'TSK-1006',
      task_type: 'review',
      title: 'مراجعة مسودة تقرير أكتوبر — الواحة',
      status: 'completed',
      priority: 'high',
      due_at: daysAgo(12),
      client_id: DEMO_CLIENTS.waha,
      created_at: daysAgo(20),
    },
  ];

  const approvals: ApprovalRequest[] = [
    {
      id: 'demo-appr-1',
      activity: 'ترحيل قيد تسوية',
      approval_type: 'journal_promotion',
      requested_action: 'ترحيل مسودة القيد JV-2041 إلى الدفاتر',
      target_type: 'journal_draft',
      target_id: 'demo-jdraft-1',
      amount: '48250.00',
      currency: 'EGP',
      beneficiary: 'شركة الواحة للتجارة (اصطناعية)',
      risk_level: 'medium',
      status: 'pending',
      execution_status: 'not_executed',
      created_at: hoursAgo(6),
      resolved_at: null,
      evidence: { source_documents: 2, note: 'بيانات تجريبية' },
      payload_hash: 'demo-hash-0001',
    },
    {
      id: 'demo-appr-2',
      activity: 'إصدار تقرير شهري',
      approval_type: 'report_release',
      requested_action: 'إصدار تقرير نوفمبر للعميل',
      target_type: 'reporting_run',
      target_id: 'demo-run-waha-2',
      amount: null,
      currency: null,
      beneficiary: 'شركة الواحة للتجارة (اصطناعية)',
      risk_level: 'low',
      status: 'pending',
      execution_status: 'not_executed',
      created_at: hoursAgo(20),
      resolved_at: null,
      evidence: { reviewed_by: 'مراجع تجريبي' },
      payload_hash: 'demo-hash-0002',
    },
    {
      id: 'demo-appr-3',
      activity: 'دفعة لمورّد',
      approval_type: 'payment',
      requested_action: 'صرف دفعة تجريبية لمورّد',
      target_type: 'payment',
      target_id: 'demo-payment-1',
      amount: '12000.00',
      currency: 'EGP',
      beneficiary: 'مورّد تجريبي',
      risk_level: 'high',
      status: 'pending',
      execution_status: 'not_executed',
      created_at: daysAgo(1),
      resolved_at: null,
      evidence: { invoice: 'DEMO-INV-77' },
      payload_hash: 'demo-hash-0003',
    },
    {
      id: 'demo-appr-4',
      activity: 'تسجيل عميل جديد',
      approval_type: 'client_onboarding',
      requested_action: 'تفعيل عميل سنابل',
      target_type: 'client',
      target_id: DEMO_CLIENTS.sanabel,
      amount: null,
      currency: null,
      beneficiary: 'مؤسسة سنابل للتوزيع (اصطناعية)',
      risk_level: 'low',
      status: 'approved',
      execution_status: 'executed',
      created_at: daysAgo(3),
      resolved_at: daysAgo(2),
      evidence: { checklist: 'demo' },
      payload_hash: 'demo-hash-0004',
    },
    {
      id: 'demo-appr-5',
      activity: 'ترحيل قيد تسوية',
      approval_type: 'journal_promotion',
      requested_action: 'ترحيل مسودة القيد JV-2039',
      target_type: 'journal_draft',
      target_id: 'demo-jdraft-2',
      amount: '7950.00',
      currency: 'EGP',
      beneficiary: 'مصنع الدلتا للبلاستيك (اصطناعي)',
      risk_level: 'low',
      status: 'approved',
      execution_status: 'executed',
      created_at: daysAgo(5),
      resolved_at: daysAgo(4),
      evidence: { source_documents: 1 },
      payload_hash: 'demo-hash-0005',
    },
    {
      id: 'demo-appr-6',
      activity: 'دفعة لمورّد',
      approval_type: 'payment',
      requested_action: 'صرف دفعة تجريبية مرفوضة',
      target_type: 'payment',
      target_id: 'demo-payment-2',
      amount: '30000.00',
      currency: 'EGP',
      beneficiary: 'مورّد تجريبي آخر',
      risk_level: 'high',
      status: 'rejected',
      execution_status: 'not_executed',
      created_at: daysAgo(8),
      resolved_at: daysAgo(7),
      evidence: { invoice: 'DEMO-INV-90' },
      payload_hash: 'demo-hash-0006',
    },
  ];

  const exceptions: ExceptionRow[] = [
    {
      id: 'demo-exc-1',
      exception_code: 'EXC-2001',
      category: 'document',
      severity: 'high',
      description: 'فاتورة تجريبية بلا رقم مرجعي، والاستخراج وقف لحد ما الرقم يتحدد.',
      status: 'open',
      client_id: DEMO_CLIENTS.waha,
      task_id: 'demo-task-3',
      financial_impact: '48250.00',
      currency: 'EGP',
      resolution: null,
      resolved_at: null,
    },
    {
      id: 'demo-exc-2',
      exception_code: 'EXC-2002',
      category: 'reconciliation',
      severity: 'medium',
      description: 'فرق مطابقة تجريبي غير مفسر على الحساب البنكي الثاني.',
      status: 'investigating',
      client_id: DEMO_CLIENTS.delta,
      task_id: 'demo-task-2',
      financial_impact: '1250.00',
      currency: 'EGP',
      resolution: null,
      resolved_at: null,
    },
    {
      id: 'demo-exc-3',
      exception_code: 'EXC-2003',
      category: 'agent',
      severity: 'low',
      description: 'وكيل المستندات أوقف نفسه بعد محاولتي استخراج فاشلتين (بيانات تجريبية).',
      status: 'open',
      client_id: null,
      task_id: null,
      financial_impact: null,
      currency: null,
      resolution: null,
      resolved_at: null,
    },
    {
      id: 'demo-exc-4',
      exception_code: 'EXC-2004',
      category: 'reporting',
      severity: 'medium',
      description: 'أرقام تقرير أكتوبر لم تطابق المطابقة النهائية قبل الإصدار.',
      status: 'resolved',
      client_id: DEMO_CLIENTS.waha,
      task_id: 'demo-task-6',
      financial_impact: '0.00',
      currency: 'EGP',
      resolution: 'اتصلحت الأرقام من المطابقة المعتمدة.',
      resolved_at: daysAgo(11),
    },
    {
      id: 'demo-exc-5',
      exception_code: 'EXC-2005',
      category: 'budget',
      severity: 'high',
      description: 'تشغيل تجريبي تجاوز حد الميزانية اليومية، فوقف التنفيذ.',
      status: 'open',
      client_id: DEMO_CLIENTS.delta,
      task_id: null,
      financial_impact: null,
      currency: null,
      resolution: null,
      resolved_at: null,
    },
  ];

  const budgets: BudgetRow[] = [
    {
      code: 'BUD-OPS-01',
      scope: 'department',
      scope_key: 'fo',
      currency: 'EGP',
      per_run_limit: '250.00',
      daily_limit: '1500.00',
      monthly_limit: '20000.00',
      max_retries: 2,
      max_tool_calls: 40,
      warn_threshold_pct: 70,
      throttle_threshold_pct: 85,
      hard_stop_threshold_pct: 100,
      active: true,
      source_reference: 'demo-fixture',
      spend: { today: '320.00', this_month: '8650.00' },
      state: 'normal',
    },
    {
      code: 'BUD-REP-01',
      scope: 'department',
      scope_key: 'cx',
      currency: 'EGP',
      per_run_limit: '400.00',
      daily_limit: '2000.00',
      monthly_limit: '25000.00',
      max_retries: 1,
      max_tool_calls: 30,
      warn_threshold_pct: 70,
      throttle_threshold_pct: 85,
      hard_stop_threshold_pct: 100,
      active: true,
      source_reference: 'demo-fixture',
      spend: { today: '1180.00', this_month: '19400.00' },
      state: 'warning',
    },
    {
      code: 'BUD-DOC-01',
      scope: 'department',
      scope_key: 'ta',
      currency: 'EGP',
      per_run_limit: '150.00',
      daily_limit: '900.00',
      monthly_limit: '12000.00',
      max_retries: 2,
      max_tool_calls: 25,
      warn_threshold_pct: 70,
      throttle_threshold_pct: 85,
      hard_stop_threshold_pct: 100,
      active: true,
      source_reference: 'demo-fixture',
      spend: { today: '940.00', this_month: '11950.00' },
      state: 'hard_stop',
    },
    {
      code: 'BUD-CLIENT-WAHA',
      scope: 'client',
      scope_key: DEMO_CLIENTS.waha,
      currency: 'EGP',
      per_run_limit: '300.00',
      daily_limit: '1200.00',
      monthly_limit: '15000.00',
      max_retries: 1,
      max_tool_calls: 20,
      warn_threshold_pct: 70,
      throttle_threshold_pct: 85,
      hard_stop_threshold_pct: 100,
      active: true,
      source_reference: 'demo-fixture',
      spend: { today: '260.00', this_month: '4100.00' },
      state: 'normal',
    },
  ];

  const controls: SecurityControl[] = [
    {
      code: 'KILL_ALL_AGENTS',
      engaged: false,
      source: 'demo-fixture',
      reason: null,
      engaged_at: null,
    },
    {
      code: 'KILL_DOCUMENT_EXTRACTION',
      engaged: true,
      source: 'demo-fixture',
      reason: 'مفتاح تجريبي مفعّل لإظهار حالة الإيقاف.',
      engaged_at: hoursAgo(9),
    },
    {
      code: 'KILL_OUTBOUND_EMAIL',
      engaged: true,
      source: 'demo-fixture',
      reason: 'الإرسال الخارجي مش مفعّل في النسخة التجريبية أصلًا.',
      engaged_at: daysAgo(30),
    },
    {
      code: 'KILL_LEDGER_WRITES',
      engaged: false,
      source: 'demo-fixture',
      reason: null,
      engaged_at: null,
    },
    {
      code: 'KILL_REPORT_RELEASE',
      engaged: false,
      source: 'demo-fixture',
      reason: null,
      engaged_at: null,
    },
  ];

  const reportingRuns: Record<string, ReportingRunRow[]> = {
    [DEMO_CLIENTS.waha]: [
      {
        id: 'demo-run-waha-2',
        client_id: DEMO_CLIENTS.waha,
        report_type: 'monthly_pack',
        reporting_period: '2026-11',
        reporting_currency: 'EGP',
        review_status: 'pending_review',
        publication_status: 'draft',
        document_id: 'demo-doc-waha-1',
        created_at: daysAgo(1),
        released_at: null,
      },
      {
        id: 'demo-run-waha-1',
        client_id: DEMO_CLIENTS.waha,
        report_type: 'monthly_pack',
        reporting_period: '2026-10',
        reporting_currency: 'EGP',
        review_status: 'validated',
        publication_status: 'released',
        document_id: 'demo-doc-waha-2',
        created_at: daysAgo(32),
        released_at: daysAgo(30),
      },
    ],
    [DEMO_CLIENTS.delta]: [
      {
        id: 'demo-run-delta-1',
        client_id: DEMO_CLIENTS.delta,
        report_type: 'monthly_pack',
        reporting_period: '2026-10',
        reporting_currency: 'EGP',
        review_status: 'validated',
        publication_status: 'released',
        document_id: 'demo-doc-delta-1',
        created_at: daysAgo(31),
        released_at: daysAgo(29),
      },
      {
        id: 'demo-run-delta-2',
        client_id: DEMO_CLIENTS.delta,
        report_type: 'monthly_pack',
        reporting_period: '2026-11',
        reporting_currency: 'EGP',
        review_status: 'draft',
        publication_status: 'draft',
        document_id: null,
        created_at: daysAgo(2),
        released_at: null,
      },
    ],
    [DEMO_CLIENTS.sanabel]: [],
  };

  const documents: Record<string, DocumentRow[]> = {
    [DEMO_CLIENTS.waha]: [
      {
        id: 'demo-doc-waha-1',
        client_id: DEMO_CLIENTS.waha,
        document_code: 'DOC-W-1001',
        document_type: 'invoice',
        file_name: 'invoice-nov-demo.pdf',
        mime_type: 'application/pdf',
        file_size: 184_320,
        storage_key: 'demo/waha/invoice-nov-demo.pdf',
        checksum_sha256: 'demo-checksum-1001',
        classification: 'synthetic',
        processing_status: 'validated',
        received_at: daysAgo(4),
      },
      {
        id: 'demo-doc-waha-2',
        client_id: DEMO_CLIENTS.waha,
        document_code: 'DOC-W-1002',
        document_type: 'bank_statement',
        file_name: 'statement-oct-demo.pdf',
        mime_type: 'application/pdf',
        file_size: 240_128,
        storage_key: 'demo/waha/statement-oct-demo.pdf',
        checksum_sha256: 'demo-checksum-1002',
        classification: 'synthetic',
        processing_status: 'clean',
        received_at: daysAgo(12),
      },
      {
        id: 'demo-doc-waha-3',
        client_id: DEMO_CLIENTS.waha,
        document_code: 'DOC-W-1003',
        document_type: 'receipt',
        file_name: 'receipt-demo.jpg',
        mime_type: 'image/jpeg',
        file_size: 92_112,
        storage_key: 'demo/waha/receipt-demo.jpg',
        checksum_sha256: 'demo-checksum-1003',
        classification: 'synthetic',
        processing_status: 'pending_scan',
        received_at: hoursAgo(5),
      },
    ],
    [DEMO_CLIENTS.delta]: [
      {
        id: 'demo-doc-delta-1',
        client_id: DEMO_CLIENTS.delta,
        document_code: 'DOC-D-2001',
        document_type: 'bank_statement',
        file_name: 'statement-oct-delta-demo.pdf',
        mime_type: 'application/pdf',
        file_size: 301_056,
        storage_key: 'demo/delta/statement-oct-delta-demo.pdf',
        checksum_sha256: 'demo-checksum-2001',
        classification: 'synthetic',
        processing_status: 'extraction_requested',
        received_at: daysAgo(3),
      },
    ],
    [DEMO_CLIENTS.sanabel]: [],
  };

  const documentVersions: Record<string, DocumentVersionRow[]> = {
    'demo-doc-waha-1': [
      {
        id: 'demo-ver-doc-1-2',
        document_id: 'demo-doc-waha-1',
        version_number: 2,
        storage_key: 'demo/waha/invoice-nov-demo-v2.pdf',
        checksum_sha256: 'demo-checksum-1001b',
        created_at: daysAgo(4),
      },
      {
        id: 'demo-ver-doc-1-1',
        document_id: 'demo-doc-waha-1',
        version_number: 1,
        storage_key: 'demo/waha/invoice-nov-demo-v1.pdf',
        checksum_sha256: 'demo-checksum-1001a',
        created_at: daysAgo(5),
      },
    ],
    'demo-doc-waha-2': [
      {
        id: 'demo-ver-doc-2-1',
        document_id: 'demo-doc-waha-2',
        version_number: 1,
        storage_key: 'demo/waha/statement-oct-demo.pdf',
        checksum_sha256: 'demo-checksum-1002a',
        created_at: daysAgo(12),
      },
    ],
    'demo-doc-waha-3': [],
    'demo-doc-delta-1': [
      {
        id: 'demo-ver-doc-3-1',
        document_id: 'demo-doc-delta-1',
        version_number: 1,
        storage_key: 'demo/delta/statement-oct-delta-demo.pdf',
        checksum_sha256: 'demo-checksum-2001a',
        created_at: daysAgo(3),
      },
    ],
  };

  const extractions: Record<string, ExtractionRow[]> = {
    'demo-doc-waha-1': [
      {
        id: 'demo-ext-1',
        document_id: 'demo-doc-waha-1',
        extraction_model: 'demo-extractor',
        validation_status: 'validated',
        created_at: daysAgo(4),
      },
    ],
    'demo-doc-waha-2': [
      {
        id: 'demo-ext-2',
        document_id: 'demo-doc-waha-2',
        extraction_model: 'demo-extractor',
        validation_status: 'pending',
        created_at: daysAgo(11),
      },
    ],
    'demo-doc-waha-3': [],
    'demo-doc-delta-1': [
      {
        id: 'demo-ext-3',
        document_id: 'demo-doc-delta-1',
        extraction_model: 'demo-extractor',
        validation_status: 'pending',
        created_at: daysAgo(2),
      },
    ],
  };

  const transactionDrafts: Record<string, TransactionDraftRow[]> = {
    [DEMO_CLIENTS.waha]: [
      {
        id: 'demo-tx-1',
        client_id: DEMO_CLIENTS.waha,
        transaction_type: 'purchase_invoice',
        transaction_date: daysAgo(6).slice(0, 10),
        reference_number: 'DEMO-INV-4411',
        description: 'فاتورة مشتريات تجريبية — مورد تجريبي',
        amount: '48250.00',
        currency: 'EGP',
        proposed_account_code: '5100',
        transaction_status: 'prepared',
        document_id: 'demo-doc-waha-1',
        journal_draft_id: 'demo-jdraft-1',
        created_at: daysAgo(5),
      },
      {
        id: 'demo-tx-2',
        client_id: DEMO_CLIENTS.waha,
        transaction_type: 'bank_charge',
        transaction_date: daysAgo(15).slice(0, 10),
        reference_number: 'DEMO-BNK-2201',
        description: 'مصاريف بنكية تجريبية',
        amount: '310.00',
        currency: 'EGP',
        proposed_account_code: '6200',
        transaction_status: 'promoted',
        document_id: 'demo-doc-waha-2',
        journal_draft_id: 'demo-jdraft-3',
        created_at: daysAgo(14),
      },
    ],
    [DEMO_CLIENTS.delta]: [
      {
        id: 'demo-tx-3',
        client_id: DEMO_CLIENTS.delta,
        transaction_type: 'purchase_invoice',
        transaction_date: daysAgo(9).slice(0, 10),
        reference_number: 'DEMO-INV-5502',
        description: 'فاتورة مشتريات تجريبية — مصنع الدلتا',
        amount: '7950.00',
        currency: 'EGP',
        proposed_account_code: '5100',
        transaction_status: 'promoted',
        document_id: 'demo-doc-delta-1',
        journal_draft_id: 'demo-jdraft-2',
        created_at: daysAgo(8),
      },
    ],
    [DEMO_CLIENTS.sanabel]: [],
  };

  const journalDrafts: Record<string, JournalDraftRow[]> = {
    [DEMO_CLIENTS.waha]: [
      {
        id: 'demo-jdraft-1',
        client_id: DEMO_CLIENTS.waha,
        journal_reference: 'JV-2041',
        journal_date: daysAgo(5).slice(0, 10),
        currency: 'EGP',
        total_debits: '48250.00',
        total_credits: '48250.00',
        journal_status: 'draft',
        created_at: daysAgo(5),
      },
      {
        id: 'demo-jdraft-3',
        client_id: DEMO_CLIENTS.waha,
        journal_reference: 'JV-2038',
        journal_date: daysAgo(14).slice(0, 10),
        currency: 'EGP',
        total_debits: '310.00',
        total_credits: '310.00',
        journal_status: 'promoted',
        created_at: daysAgo(14),
      },
    ],
    [DEMO_CLIENTS.delta]: [
      {
        id: 'demo-jdraft-2',
        client_id: DEMO_CLIENTS.delta,
        journal_reference: 'JV-2039',
        journal_date: daysAgo(8).slice(0, 10),
        currency: 'EGP',
        total_debits: '7950.00',
        total_credits: '7950.00',
        journal_status: 'promoted',
        created_at: daysAgo(8),
      },
    ],
    [DEMO_CLIENTS.sanabel]: [],
  };

  const journalEvidence: Record<string, JournalEvidenceRow[]> = {
    'demo-jdraft-1': [
      {
        line_id: 'demo-line-1',
        line_number: 1,
        account_code: '5100',
        document: {
          id: 'demo-doc-waha-1',
          file_name: 'invoice-nov-demo.pdf',
          document_type: 'invoice',
          processing_status: 'validated',
        },
      },
      {
        line_id: 'demo-line-2',
        line_number: 2,
        account_code: '2100',
        document: {
          id: 'demo-doc-waha-1',
          file_name: 'invoice-nov-demo.pdf',
          document_type: 'invoice',
          processing_status: 'validated',
        },
      },
    ],
    'demo-jdraft-2': [
      {
        line_id: 'demo-line-3',
        line_number: 1,
        account_code: '5100',
        document: {
          id: 'demo-doc-delta-1',
          file_name: 'statement-oct-delta-demo.pdf',
          document_type: 'bank_statement',
          processing_status: 'extraction_requested',
        },
      },
    ],
    'demo-jdraft-3': [
      {
        line_id: 'demo-line-4',
        line_number: 1,
        account_code: '6200',
        document: {
          id: 'demo-doc-waha-2',
          file_name: 'statement-oct-demo.pdf',
          document_type: 'bank_statement',
          processing_status: 'clean',
        },
      },
    ],
  };

  const mappings: AccountCodeMappingRow[] = [
    {
      id: 'demo-map-1',
      client_id: DEMO_CLIENTS.waha,
      currency: 'EGP',
      source_field: 'transaction_type',
      source_value: 'purchase_invoice',
      side: 'debit',
      account_code: '5100',
      source_reference: 'demo-fixture',
      created_at: daysAgo(180),
    },
    {
      id: 'demo-map-2',
      client_id: DEMO_CLIENTS.waha,
      currency: 'EGP',
      source_field: 'transaction_type',
      source_value: 'purchase_invoice',
      side: 'credit',
      account_code: '2100',
      source_reference: 'demo-fixture',
      created_at: daysAgo(180),
    },
    {
      id: 'demo-map-3',
      client_id: DEMO_CLIENTS.delta,
      currency: 'EGP',
      source_field: 'transaction_type',
      source_value: 'purchase_invoice',
      side: 'debit',
      account_code: '5100',
      source_reference: 'demo-fixture',
      created_at: daysAgo(150),
    },
  ];

  const reconciliations: Record<string, ReconciliationRow[]> = {
    [DEMO_CLIENTS.waha]: [
      {
        id: 'demo-rec-1',
        client_id: DEMO_CLIENTS.waha,
        reconciliation_type: 'bank',
        account_reference: 'DEMO-BANK-01',
        period_start: daysAgo(45).slice(0, 10),
        period_end: daysAgo(15).slice(0, 10),
        source_balance: '184300.00',
        book_balance: '184300.00',
        difference: '0.00',
        currency: 'EGP',
        status: 'completed',
        completed_at: daysAgo(14),
      },
    ],
    [DEMO_CLIENTS.delta]: [
      {
        id: 'demo-rec-2',
        client_id: DEMO_CLIENTS.delta,
        reconciliation_type: 'bank',
        account_reference: 'DEMO-BANK-02',
        period_start: daysAgo(45).slice(0, 10),
        period_end: daysAgo(15).slice(0, 10),
        source_balance: '96500.00',
        book_balance: '95250.00',
        difference: '1250.00',
        currency: 'EGP',
        status: 'difference_open',
        completed_at: null,
      },
    ],
    [DEMO_CLIENTS.sanabel]: [],
  };

  const contracts: Record<string, ContractRow[]> = {
    [DEMO_CLIENTS.waha]: [
      {
        id: 'demo-contract-1',
        client_id: DEMO_CLIENTS.waha,
        contract_number: 'CTR-WAHA-2026',
        contract_status: 'active',
        signed_date: daysAgo(210).slice(0, 10),
        start_date: daysAgo(205).slice(0, 10),
        end_date: inDays(160).slice(0, 10),
      },
    ],
    [DEMO_CLIENTS.delta]: [
      {
        id: 'demo-contract-2',
        client_id: DEMO_CLIENTS.delta,
        contract_number: 'CTR-DELTA-2026',
        contract_status: 'active',
        signed_date: daysAgo(160).slice(0, 10),
        start_date: daysAgo(155).slice(0, 10),
        end_date: inDays(210).slice(0, 10),
      },
    ],
    [DEMO_CLIENTS.sanabel]: [],
  };

  const support: Record<string, SupportRequestRow[]> = {
    [DEMO_CLIENTS.waha]: [
      {
        id: 'demo-ticket-1',
        client_id: DEMO_CLIENTS.waha,
        subject: 'استفسار عن فاتورة نوفمبر (تجريبي)',
        body: 'محتاجين توضيح لبند في فاتورة نوفمبر التجريبية.',
        status: 'open',
        opened_by: 'portal@demo.invalid',
        opened_by_client_user: true,
        client_note: null,
        internal_note: null,
        created_at: hoursAgo(30),
        updated_at: hoursAgo(30),
      },
      {
        id: 'demo-ticket-2',
        client_id: DEMO_CLIENTS.waha,
        subject: 'رفع كشف حساب أكتوبر (تجريبي)',
        body: 'الكشف اترفع ومستني الفحص.',
        status: 'in_progress',
        opened_by: 'portal@demo.invalid',
        opened_by_client_user: true,
        client_note: 'شكرًا، مستنيين.',
        internal_note: null,
        created_at: daysAgo(6),
        updated_at: daysAgo(5),
      },
      {
        id: 'demo-ticket-3',
        client_id: DEMO_CLIENTS.waha,
        subject: 'تأكيد استلام تقرير أكتوبر (تجريبي)',
        body: 'التقرير اتصدر، عايزين تأكيد.',
        status: 'resolved',
        opened_by: 'portal@demo.invalid',
        opened_by_client_user: true,
        client_note: null,
        internal_note: null,
        created_at: daysAgo(28),
        updated_at: daysAgo(27),
      },
    ],
    [DEMO_CLIENTS.delta]: [
      {
        id: 'demo-ticket-4',
        client_id: DEMO_CLIENTS.delta,
        subject: 'فرق مطابقة (تجريبي)',
        body: 'في فرق في المطابقة البنكية.',
        status: 'open',
        opened_by: 'portal@demo.invalid',
        opened_by_client_user: true,
        client_note: null,
        internal_note: 'بيانات تجريبية',
        created_at: daysAgo(2),
        updated_at: daysAgo(2),
      },
    ],
    [DEMO_CLIENTS.sanabel]: [],
  };

  const workflows: WorkflowRow[] = [
    {
      id: 'demo-wf-1',
      workflow_code: 'WF-MONTHLY-CLOSE',
      workflow_name: 'الإقفال الشهري',
      owner_agent_role_id: 'AG-04',
      description: 'تجميع القيود ثم المطابقة ثم مسودة التقرير.',
      status: 'active',
    },
    {
      id: 'demo-wf-2',
      workflow_code: 'WF-DOC-INTAKE',
      workflow_name: 'استلام المستندات',
      owner_agent_role_id: 'AG-03',
      description: 'فحص المستند واستخراج حقوله.',
      status: 'active',
    },
    {
      id: 'demo-wf-3',
      workflow_code: 'WF-REPORT-RELEASE',
      workflow_name: 'إصدار التقرير',
      owner_agent_role_id: 'AG-04',
      description: 'مراجعة ثم إصدار بعد موافقة.',
      status: 'active',
    },
    {
      id: 'demo-wf-4',
      workflow_code: 'WF-ONBOARD-CLIENT',
      workflow_name: 'تسجيل عميل جديد',
      owner_agent_role_id: null,
      description: 'خطوات التسجيل — بلا وكيل مسؤول بعد.',
      status: 'draft',
    },
  ];

  const workflowRuns: WorkflowRunRow[] = [
    {
      id: 'demo-runwf-1',
      workflow_version_id: 'demo-wfv-1',
      client_id: DEMO_CLIENTS.waha,
      engagement_id: 'demo-eng-1',
      status: 'running',
      started_at: hoursAgo(3),
      completed_at: null,
      correlation_id: 'demo-corr-1',
      failure_reason: null,
    },
    {
      id: 'demo-runwf-2',
      workflow_version_id: 'demo-wfv-1',
      client_id: DEMO_CLIENTS.delta,
      engagement_id: 'demo-eng-2',
      status: 'paused',
      started_at: hoursAgo(20),
      completed_at: null,
      correlation_id: 'demo-corr-2',
      failure_reason: null,
    },
    {
      id: 'demo-runwf-3',
      workflow_version_id: 'demo-wfv-2',
      client_id: DEMO_CLIENTS.waha,
      engagement_id: null,
      status: 'failed',
      started_at: daysAgo(2),
      completed_at: daysAgo(2),
      correlation_id: 'demo-corr-3',
      failure_reason: 'الاستخراج اترفض: رقم مرجعي ناقص (بيانات تجريبية).',
    },
    {
      id: 'demo-runwf-4',
      workflow_version_id: 'demo-wfv-3',
      client_id: DEMO_CLIENTS.waha,
      engagement_id: 'demo-eng-1',
      status: 'completed',
      started_at: daysAgo(30),
      completed_at: daysAgo(30),
      correlation_id: 'demo-corr-4',
      failure_reason: null,
    },
    {
      id: 'demo-runwf-5',
      workflow_version_id: 'demo-wfv-3',
      client_id: DEMO_CLIENTS.delta,
      engagement_id: 'demo-eng-2',
      status: 'completed',
      started_at: daysAgo(29),
      completed_at: daysAgo(29),
      correlation_id: 'demo-corr-5',
      failure_reason: null,
    },
  ];

  const costs: CostSummary = {
    currency: 'EGP',
    today: '320.00',
    last_7_days: '2140.00',
    this_month: '8650.00',
    by_currency_this_month: { EGP: '8650.00' },
    input_tokens_this_month: 184_000,
    output_tokens_this_month: 46_000,
    runs_today: 7,
    windows: { today: '320.00', last_7_days: '2140.00', this_month: '8650.00' },
  };

  const performance: AgentPerformance = {
    generated_at: new Date().toISOString(),
    roles: { total: 6, by_status: { active: 5, suspended: 1 } },
    runs_by_status: { completed: 4, running: 1, paused: 1, failed: 1 },
    runs_last_24h: 7,
    runs_last_7_days: 31,
    failures_last_7_days: 2,
  };

  const health: SystemHealth = {
    database: 'demo (بيانات في الذاكرة)',
    kill_switches_engaged: ['KILL_DOCUMENT_EXTRACTION', 'KILL_OUTBOUND_EMAIL'],
    kill_switch_count: 2,
  };

  return {
    clients,
    departments,
    positions,
    relationships,
    agents,
    agentVersions,
    agentInstances,
    tasks,
    approvals,
    exceptions,
    budgets,
    controls,
    reportingRuns,
    documents,
    documentVersions,
    extractions,
    transactionDrafts,
    journalDrafts,
    journalEvidence,
    mappings,
    reconciliations,
    contracts,
    support,
    workflows,
    workflowRuns,
    costs,
    performance,
    health,
  };
}

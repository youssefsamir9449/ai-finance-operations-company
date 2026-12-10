<!-- نص وثيقة SERVICE DELIVERY BLUEPRINT (SDB-001) كما وصل من صاحب المشروع بتاريخ 9 ديسمبر 2026 (نص فقط، بدون تعديل، بما في ذلك الملاحظة العربية في آخره). -->

> **DOCUMENT STATUS NOTICE — added 2026-12-11 (post-redesign documentation remediation). This notice is not part of the original document.**
>
> **Status: archived source document.** SDB-001 is preserved verbatim. It remains the delivery reference for workflow procedures, required inputs, SLAs, exception management, handoffs and quality gates.
>
> **Reconciliation with the accepted architecture** (full contract in `docs/architecture/master-architecture-blueprint.md` section 5):
> - **ERPNext is the accounting system of record.** Every workflow's posting stage (for example WF-01 Stage F) means posting in the customer's ERPNext Site through the approved path, and verification means retrieving the posted document name, posting date and confirmation **from the Site**. A manually recorded posting reference is a human attestation, never proof of an actual posting. The platform's journal drafts are preparation and evidence records, never a ledger.
> - **Agent scope terminology:** Client Finance Agents (FO division) perform the delivery stages for one specific customer; Risk & Quality Agents (RC division) perform the independent reviews and gates; Company Agents (CX, CS and the other company divisions) handle the client-relationship, coordination and internal stages.
> - **Customer lifecycle:** the accepted model adds ERPNext Site provisioning at onboarding, suspension, and offboarding with site handover or archival — all target state, none implemented yet (checklist workstreams 6, 7 and 21).
> - Section 9.3's "the client's designated reporting platform" reads, under the accepted architecture, as the customer's ERPNext Site plus the contracted delivery channels.
>
> The text below this notice is the original document, unchanged.
>
> ---



ننتقل الآن من تصميم المنتج التجاري إلى تصميم طريقة إنتاج الخدمة وتسليمها للعميل.

الوثيقة دي هتكون حلقة الوصل بين الـ Master Company Blueprint والموظفين الافتراضيين. بمعنى إننا مش هنكتب للـ AI Accountant مجرد تعليمات عامة عن المحاسبة، بل هنحدد له بالضبط: يستقبل إيه، يعمل إيه، يستعين بمين، يراجع إزاي، ويسلّم إيه، ومتى يصعّد المشكلة.

هعتمد نفس هيكل الإدارات والـ Agent IDs في الوثيقة السابقة، مع اعتبار أن كل العمليات تُنفذ بواسطة AI Agents، وأنك الشخص البشري الوحيد داخل الوكالة.
AI Finance Operations Agency
Service Delivery Blueprint | Version 1.0
Operating Design
Multi-Agent Workflows
End-to-End Finance Operations

نطاق الوثيقة: Bookkeeping، AP، AR، Bank Reconciliation، GL، Month-End Closing، Financial Reporting، FP&A، Treasury.

الهدف: تحديد العمليات القياسية التي ستقدمها الشركة للعملاء، لتصبح أساسًا لإنشاء الوكلاء الافتراضيين، والـ SOPs، والـ System Prompts، ونظام إدارة المهام.
# AI FINANCE OPERATIONS AGENCY
# SERVICE DELIVERY BLUEPRINT

**Document ID:** SDB-001  
**Version:** 1.0  
**Status:** Operating Design  
**Parent Document:** Master Company Blueprint v1.0  
**Business Model:** AI-Native Finance Operations Outsourcing  
**Human Workforce:** Founder Only  
**Internal Workforce:** AI Agents Only  
**Primary Markets:** Egypt and International Markets

---

# PART 1. SERVICE DELIVERY FRAMEWORK

## 1.1 Purpose

This document defines how AI Finance Operations Agency receives, processes, validates, controls, and delivers financial services to its customers.

It establishes standardized operational workflows for the company's core services.

Every workflow must specify:

1. Workflow Owner.
2. Trigger.
3. Required Inputs.
4. Processing Agents.
5. Processing Steps.
6. Validation Rules.
7. Approval Requirements.
8. Expected Outputs.
9. Service Level Agreement.
10. Exception Handling.
11. Audit Evidence.
12. Performance KPIs.

No service should be launched without a documented and tested workflow.

## 1.2 Service Delivery Organization

All financial operations are managed by:

**FO-01: Chief Finance Operations Agent**

This Agent is responsible for coordinating the Finance Operations Division.

It does not independently perform or approve every accounting task.

It delegates operations to specialized Managers and Specialist Agents.

### Operational Reporting Structure

FO-01 Chief Finance Operations Agent

- FO-02 Finance Workflow Manager
- FO-03 Accounting Policy & Procedures Agent
- Transaction Processing
  - FO-04 Document Intelligence Agent
  - FO-05 Transaction Classification Agent
  - FO-06 Transaction Exception Agent
- Accounts Payable
  - FO-07 AP Manager Agent
  - FO-08 Supplier Invoice Processing Agent
  - FO-09 Purchase Order Matching Agent
  - FO-10 Vendor Reconciliation Agent
  - FO-11 AP Aging & Payment Proposal Agent
- Accounts Receivable
  - FO-12 AR Manager Agent
  - FO-13 Customer Invoice Agent
  - FO-14 Cash Application Agent
  - FO-15 Customer Reconciliation Agent
  - FO-16 Collection Follow-up Agent
  - FO-17 Revenue Accounting Agent
- General Ledger
  - FO-18 GL Manager Agent
  - FO-19 Journal Entry Agent
  - FO-20 Bank Reconciliation Agent
  - FO-21 Accruals & Prepayments Agent
  - FO-22 Fixed Assets Agent
  - FO-23 Intercompany Reconciliation Agent
  - FO-24 Closing Agent
  - FO-25 Trial Balance Agent
- Treasury
  - FO-26 Treasury Manager Agent
  - FO-27 Cash Position Agent
  - FO-28 Cash Flow Forecast Agent
  - FO-29 Liquidity Analysis Agent
- FP&A
  - FO-30 FP&A Manager Agent
  - FO-31 Budgeting Agent
  - FO-32 Forecasting Agent
  - FO-33 Variance Analysis Agent
  - FO-34 Profitability Analysis Agent
  - FO-35 Management Reporting Agent

Independent review is performed by the appropriate Risk & Quality Agents.

## 1.3 Universal Workflow Architecture

All workflows must follow this general structure:

**Trigger → Intake → Validation → Processing → Review → Approval → Delivery → Archiving**

Each stage must be recorded in AI-COS.

### Required Workflow States

- Created
- Awaiting Input
- Input Validation
- Ready for Processing
- In Progress
- Under Review
- Awaiting Approval
- Blocked
- Rejected
- Completed
- Delivered
- Archived

## 1.4 Standard Task Record

Every operation must have a unique task record.

Required fields:

- Task ID.
- Client ID.
- Engagement ID.
- Workflow ID.
- Reporting Period.
- Responsible Agent.
- Supervising Manager.
- Task Priority.
- Creation Date.
- Due Date.
- Source Document IDs.
- Required Inputs.
- Processing Status.
- Validation Status.
- Approval Status.
- Final Output.
- Exception Reference.
- Audit Trail.

---

# PART 2. CLIENT DATA INTAKE & PREPARATION

This is the shared entry point for all financial services.

## 2.1 Workflow: Client Data Intake

**Workflow ID:** WF-00  
**Owner:** FO-02 Finance Workflow Manager  
**Supporting Agents:** CX-02, CX-03, FO-03, FO-04, FO-06, TA-06.

### Trigger

A new client engagement begins, or an existing client submits a new reporting period's financial documents.

### Required Client Information

**Corporate Information**

- Legal entity name.
- Business activity.
- Country of incorporation.
- Country of operation.
- Reporting currency.
- Functional currency where applicable.
- Fiscal year.
- Reporting frequency.
- Applicable accounting framework.
- Tax registration information where relevant.

**Accounting Information**

- Chart of Accounts.
- Opening Trial Balance.
- Prior-period financial statements.
- Accounting policies.
- Existing journals.
- Fixed asset register.
- AP and AR aging.
- Inventory records, where relevant.

**Banking Information**

- Bank account identifiers.
- Bank statements.
- Opening bank balances.
- Reconciliation history.
- Authorized read-only access arrangements.

**Operational Information**

- Supplier master data.
- Customer master data.
- Sales records.
- Purchase records.
- Expense documentation.
- Payroll-related data where contracted.
- Cost centers and project information.

### Processing Steps

1. CX-02 collects the required onboarding documentation.
2. FO-04 extracts and organizes the information.
3. FO-03 identifies the client's accounting framework and policies.
4. FO-05 maps accounts to the client Chart of Accounts.
5. FO-06 identifies missing or contradictory information.
6. FO-02 prepares the operational setup checklist.
7. TA-06 configures the relevant system integration.
8. RC-08 evaluates applicable data protection requirements.
9. RC-02 validates the accounting setup where required.
10. FO-01 confirms operational readiness.

### Required Outputs

- Client Accounting Profile.
- Client Chart of Accounts Mapping.
- Opening Balance Register.
- Client Accounting Policy Register.
- Client Document Register.
- Client-Specific SOP.
- Integration Configuration Record.
- Client Onboarding Completion Report.

### Exceptions

- Missing opening balances.
- Unreconciled opening balances.
- Missing accounting policies.
- Unsupported historical accounting treatment.
- Incomplete supplier or customer master data.
- Unavailable accounting system access.

No unsupported opening balance may be invented or silently accepted.

### Completion Criteria

Client information must be complete enough to execute the contracted services safely and consistently.

---

# PART 3. WORKFLOW 01: BOOKKEEPING & TRANSACTION PROCESSING

**Workflow ID:** WF-01  
**Service:** FIN-01  
**Owner:** FO-02 Finance Workflow Manager  
**Execution Agents:** FO-04, FO-05, FO-06, FO-19  
**Review Agents:** RC-02, RC-05

## 3.1 Objective

Convert source financial documents into properly classified and documented accounting transactions.

## 3.2 Trigger

- Invoice received.
- Expense document received.
- Sales transaction received.
- Receipt received.
- Supplier transaction received.
- Bank-related accounting information received.
- Approved recurring journal scheduled.

## 3.3 Required Inputs

- Source invoice or document.
- Transaction date.
- Transaction amount.
- Currency.
- Supplier or customer details.
- Description.
- Tax details, where applicable.
- Supporting documents.
- Relevant accounting policies.
- Client Chart of Accounts.

## 3.4 Processing Sequence

### Stage A: Document Reception

**Responsible Agent: FO-04**

1. Receive the financial document.
2. Assign a unique Document ID.
3. Identify the document type.
4. Extract all relevant information.
5. Identify the supplier or customer.
6. Extract invoice number and date.
7. Extract net amount, taxes, and gross amount.
8. Extract payment terms where available.
9. Identify currency.
10. Store the source document securely.

### Stage B: Document Validation

**Responsible Agent: FO-06**

1. Check mandatory fields.
2. Validate arithmetic consistency.
3. Identify missing information.
4. Search for possible duplicate documents.
5. Check document date and reporting period.
6. Identify conflicting information.
7. Check whether required supporting evidence exists.

Documents failing validation must be flagged.

### Stage C: Accounting Classification

**Responsible Agent: FO-05**

1. Identify transaction nature.
2. Map the transaction to the Chart of Accounts.
3. Determine the proposed debit account.
4. Determine the proposed credit account.
5. Identify applicable cost center.
6. Identify project or branch where relevant.
7. Apply approved accounting policies.
8. Identify possible tax treatment for review.
9. Prepare the transaction record.

### Stage D: Journal Preparation

**Responsible Agent: FO-19**

1. Generate the proposed journal.
2. Verify debit-credit equality.
3. Attach source document references.
4. Include transaction explanations.
5. Include accounting period.
6. Include currency and exchange-rate references where applicable.
7. Generate the journal draft.

### Stage E: Quality Validation

**Responsible Agents: RC-02 and RC-06**

1. Verify source evidence.
2. Check the account mapping.
3. Recalculate material amounts.
4. Check the journal balance.
5. Check possible duplication.
6. Verify the reporting period.
7. Check policy consistency.
8. Approve or return the record for correction.

### Stage F: Posting

Posting may occur only through a client-authorized process.

The system must distinguish:

- Prepared.
- Reviewed.
- Approved.
- Posted.
- Rejected.

An Agent must never claim a transaction is posted unless the accounting system confirms that the posting succeeded.

## 3.5 Outputs

- Transaction Register.
- Journal Entry Register.
- Source Document Index.
- Exception Register.
- Account Classification Report.

## 3.6 SLA

- Initial document validation: 1 business day.
- Standard transaction preparation: 1 business day after complete intake.
- Complex or unsupported items: transferred to exception management.

## 3.7 KPIs

- Document Extraction Accuracy.
- Classification Accuracy.
- First-Pass Success Rate.
- Duplicate Detection Rate.
- Average Processing Time.
- Exception Rate.
- Rework Rate.

## 3.8 Exception Handling

Exceptions include:

- Missing invoices.
- Duplicate invoices.
- Incorrect amounts.
- Unknown suppliers.
- Unsupported account classifications.
- Inconsistent currency.
- Incorrect transaction dates.
- Missing approval evidence.

Every exception must have a reason code, source reference, and assigned owner.

---

# PART 4. WORKFLOW 02: ACCOUNTS PAYABLE

**Workflow ID:** WF-02  
**Service:** FIN-02  
**Owner:** FO-07 AP Manager Agent  
**Execution Agents:** FO-08, FO-09, FO-10, FO-11  
**Supporting Agents:** FO-04, FO-05, FO-19  
**Review Agents:** RC-02, RC-03

## 4.1 Objective

Manage the supplier invoice-to-pay accounting process, from receiving supplier documents through reconciliations and payment preparation.

## 4.2 Trigger

- Supplier invoice received.
- Supplier statement received.
- Purchase order received.
- Goods or services receiving record received.
- Monthly AP aging scheduled.
- Payment schedule preparation requested.

## 4.3 Required Inputs

- Supplier invoices.
- Supplier master data.
- Purchase orders, where applicable.
- Goods receipt notes, where applicable.
- Supplier statements.
- Credit notes.
- Payment terms.
- Opening supplier balances.
- Approved purchase and payment policies.

## 4.4 Processing Sequence

### Stage A: Invoice Registration

**Responsible Agent: FO-08**

1. Receive supplier invoice.
2. Assign Document ID.
3. Identify supplier.
4. Extract invoice number.
5. Extract invoice date.
6. Extract due date where applicable.
7. Extract currency.
8. Extract line-item details.
9. Extract tax information.
10. Register the invoice in the AP processing queue.

### Stage B: Duplicate & Vendor Validation

**Responsible Agent: FO-06**

1. Check duplicate invoice numbers.
2. Compare supplier identity.
3. Compare invoice dates.
4. Compare invoice amounts.
5. Check potential repeated documents.
6. Identify unusual supplier information.
7. Flag potential duplicate liabilities.

### Stage C: Purchase Matching

**Responsible Agent: FO-09**

Where applicable:

1. Match the invoice with the purchase order.
2. Match invoiced quantities.
3. Match unit prices.
4. Match receiving records.
5. Identify price variances.
6. Identify quantity variances.
7. Prepare a matching report.

If purchase-order controls are not used by the client, the workflow must follow the client's approved alternative evidence requirements.

### Stage D: Accounting Preparation

**Responsible Agents: FO-05 and FO-19**

1. Classify the invoice.
2. Identify the expense, asset, or other appropriate account.
3. Identify the supplier liability.
4. Identify cost center and project.
5. Prepare tax-related accounting fields based on approved client policies.
6. Generate the proposed journal.
7. Attach supporting documents.

### Stage E: Vendor Reconciliation

**Responsible Agent: FO-10**

1. Import the supplier statement.
2. Compare statement transactions with AP records.
3. Match invoices.
4. Match payments.
5. Match credit notes.
6. Identify missing invoices.
7. Identify missing payments or credits.
8. Investigate balance differences.
9. Prepare the supplier reconciliation.

### Stage F: AP Aging

**Responsible Agent: FO-11**

1. Consolidate outstanding invoices.
2. Calculate overdue balances.
3. Group balances by aging category.
4. Identify upcoming due dates.
5. Identify disputed invoices.
6. Prepare payment prioritization according to approved client rules.
7. Prepare payment proposals.

### Stage G: Independent Review

**Responsible Agents: RC-02 and RC-03**

Validate:

- Invoice duplication.
- Supporting documentation.
- Supplier balance consistency.
- Reconciliation differences.
- Payment proposal calculations.
- Accounting classification.

## 4.5 Outputs

- Supplier Invoice Register.
- AP Aging Report.
- Vendor Reconciliation Statements.
- Unmatched Invoice Report.
- Duplicate Invoice Report.
- Proposed Payment Schedule.
- AP Journal Register.

## 4.6 SLA

- Invoice registration: 1 business day.
- Standard invoice processing: 1 business day after receipt of complete documents.
- Vendor reconciliation: 3 business days after receipt of complete supplier statements.
- Monthly AP aging: by the fifth business day after month-end.

## 4.7 Restrictions

AI Agents may prepare payment proposals.

They must not:

- Execute bank transfers.
- Independently change supplier bank accounts.
- Approve their own payment proposals.
- Override client payment authorization requirements.

Supplier bank detail changes require independent verification through the client's approved channel and human authorization.

## 4.8 KPIs

- Invoice Processing Time.
- Invoice Extraction Accuracy.
- Duplicate Invoice Detection.
- AP Reconciliation Completion.
- Unresolved Vendor Differences.
- Overdue Invoice Identification.
- Payment Schedule Accuracy.

---

# PART 5. WORKFLOW 03: ACCOUNTS RECEIVABLE & REVENUE

**Workflow ID:** WF-03  
**Service:** FIN-03  
**Owner:** FO-12 AR Manager Agent  
**Execution Agents:** FO-13, FO-14, FO-15, FO-16, FO-17  
**Supporting Agents:** FO-04, FO-05, FO-19  
**Review Agents:** RC-02, RC-03

## 5.1 Objective

Manage customer receivables, sales invoices, receipts, reconciliations, and collection monitoring.

## 5.2 Trigger

- Approved sales information received.
- Sales invoice data received.
- Customer receipt received.
- Bank receipt detected.
- Customer statement received.
- Monthly AR review scheduled.

## 5.3 Required Inputs

- Sales orders or approved sales records.
- Customer master data.
- Invoices.
- Credit notes.
- Receipt information.
- Bank statements.
- Customer statements.
- Revenue recognition policies.
- Opening AR balances.

## 5.4 Processing Sequence

### Stage A: Customer Invoice Preparation

**Responsible Agent: FO-13**

1. Receive approved sales information.
2. Validate customer details.
3. Retrieve approved pricing information.
4. Verify invoice date and reporting period.
5. Extract line-item descriptions.
6. Calculate proposed invoice totals.
7. Validate tax fields according to client instructions.
8. Prepare invoice drafts or accounting records.

External issuance of invoices must follow the client's authorized approval and invoicing process.

### Stage B: Revenue Accounting

**Responsible Agent: FO-17**

1. Identify the nature of the transaction.
2. Review relevant contractual and delivery evidence.
3. Apply documented revenue-recognition policies.
4. Identify deferred or unearned revenue where relevant.
5. Identify credit notes and adjustments.
6. Prepare revenue accounting records.
7. Document unresolved recognition questions.

### Stage C: Cash Application

**Responsible Agent: FO-14**

1. Receive bank or receipt information.
2. Identify the payer.
3. Match receipts with invoices.
4. Allocate partial payments where supported.
5. Identify overpayments.
6. Identify unidentified receipts.
7. Prepare unapplied cash schedules.

### Stage D: Customer Reconciliation

**Responsible Agent: FO-15**

1. Obtain the customer account statement.
2. Match invoices.
3. Match receipts.
4. Match credit notes.
5. Identify missing transactions.
6. Identify disputes.
7. Investigate balance differences.
8. Prepare reconciliation schedules.

### Stage E: Collection Monitoring

**Responsible Agent: FO-16**

1. Retrieve outstanding invoices.
2. Calculate aging categories.
3. Identify overdue balances.
4. Prepare collection priorities.
5. Prepare reminders.
6. Execute authorized follow-up communications.
7. Record customer responses.
8. Escalate disputed balances.

### Stage F: Quality Review

**Responsible Agents: RC-02 and RC-03**

Validate:

- Invoice totals.
- Revenue classification.
- Receipt allocation.
- Customer balances.
- Reconciliation differences.
- Aging calculations.

## 5.5 Outputs

- Sales Invoice Register.
- AR Aging Report.
- Customer Statements.
- Receipt Allocation Report.
- Unapplied Cash Report.
- Revenue Reconciliation.
- Collection Follow-up Report.

## 5.6 SLA

- Invoice draft preparation: 1 business day after complete approved sales information.
- Receipt allocation: 1 business day after receipt information becomes available.
- Customer reconciliation: 3 business days after receipt of complete statements.
- Monthly AR aging: fifth business day after month-end.

## 5.7 Restrictions

Agents must not:

- Create invoices without an authorized commercial source.
- Modify customer banking data without verification.
- Write off customer balances without approval.
- Issue credit notes without approval.
- Promise debt settlements without authorization.

## 5.8 KPIs

- Invoice Preparation Accuracy.
- Cash Application Rate.
- Unapplied Cash Balance.
- Customer Reconciliation Completion.
- AR Aging Accuracy.
- Overdue Receivables.
- Collection Response Rate.

---

# PART 6. WORKFLOW 04: BANK RECONCILIATION

**Workflow ID:** WF-04  
**Service:** FIN-04  
**Owner:** FO-20 Bank Reconciliation Agent  
**Supervising Manager:** FO-18 GL Manager  
**Review Agents:** RC-03, RC-05

## 6.1 Objective

Reconcile bank statements with accounting records and identify unmatched, duplicated, missing, or unusual transactions.

## 6.2 Trigger

- Bank statement received.
- Authorized bank feed updated.
- Scheduled monthly reconciliation.
- Ad hoc reconciliation requested.

## 6.3 Required Inputs

- Bank statements.
- General ledger bank account records.
- Opening and closing balances.
- Previous reconciliation.
- Outstanding checks or transfers where relevant.
- Bank charges information.
- Supporting payment and receipt documents.

## 6.4 Processing Sequence

### Stage A: Statement Intake

1. Receive the statement.
2. Verify account identifier.
3. Confirm reporting period.
4. Confirm statement currency.
5. Validate opening balance.
6. Validate closing balance.
7. Extract transaction lines.

### Stage B: Data Normalization

1. Standardize dates.
2. Normalize descriptions.
3. Normalize debit and credit values.
4. Identify transaction references.
5. Identify bank charges.
6. Identify currency differences.

### Stage C: Transaction Matching

Match transactions using multiple factors:

- Amount.
- Date.
- Reference.
- Counterparty.
- Description.
- Transaction type.

Matching hierarchy:

1. Exact reference and amount.
2. Exact amount and date.
3. Strong multi-field match.
4. Candidate match requiring review.
5. Unmatched.

Agents must not force a match when supporting evidence is insufficient.

### Stage D: Difference Analysis

Classify differences as:

- Outstanding payments.
- Deposits in transit.
- Bank charges not recorded.
- Unrecorded receipts.
- Duplicate entries.
- Bank errors.
- Timing differences.
- Unknown transactions.

### Stage E: Reconciliation Preparation

1. Calculate book balance.
2. Calculate bank balance.
3. Identify outstanding reconciling items.
4. Prepare reconciliation schedule.
5. Calculate adjusted balances where applicable.
6. Verify the reconciled result.
7. Prepare proposed adjustment journals where required.

### Stage F: Independent Review

RC-03 independently checks:

- Opening balances.
- Closing balances.
- Matched transactions.
- Unmatched items.
- Reconciling item calculations.
- Proposed adjustments.

## 6.5 Outputs

- Bank Reconciliation Statement.
- Matched Transactions Report.
- Unmatched Transactions Report.
- Outstanding Items Schedule.
- Proposed Adjustment Journal Register.
- Reconciliation Review Report.

## 6.6 SLA

- Standard monthly reconciliation: within 5 business days after complete statement and GL data are available.
- Daily or weekly bank-feed matching: according to the client's subscribed service.
- Unidentified material transactions: immediately escalated according to the risk policy.

## 6.7 Completion Criteria

The reconciliation must clearly explain the difference between bank and book balances.

A zero unexplained difference is the target, not an assumption.

Unresolved differences must remain visible and be disclosed.

## 6.8 KPIs

- Reconciliation Completion Rate.
- Percentage of Matched Transactions.
- Unmatched Value.
- Average Unmatched Item Age.
- Unexplained Difference Value.
- Reconciliation Rework Rate.

---

# PART 7. WORKFLOW 05: GENERAL LEDGER & PERIOD-END ADJUSTMENTS

**Workflow ID:** WF-05  
**Service:** FIN-05  
**Owner:** FO-18 GL Manager Agent  
**Execution Agents:** FO-19, FO-21, FO-22, FO-23, FO-25  
**Review Agents:** RC-02, RC-04

## 7.1 Objective

Maintain the accuracy and completeness of the General Ledger and prepare appropriate period-end accounting adjustments.

## 7.2 Required Inputs

- Transaction registers.
- AP and AR schedules.
- Bank reconciliations.
- Fixed asset register.
- Payroll journal where contracted.
- Intercompany balances.
- Accrual schedules.
- Prepayment schedules.
- Client accounting policies.
- Prior-period Trial Balance.

## 7.3 Processing Sequence

### Stage A: General Ledger Review

1. Retrieve the GL transactions.
2. Review opening balances.
3. Compare current and prior periods.
4. Identify unusual account movements.
5. Identify abnormal balances.
6. Identify inactive or unexplained accounts.
7. Prepare account review schedules.

### Stage B: Accruals & Prepayments

**Responsible Agent: FO-21**

1. Identify expenses relating to the period.
2. Compare recorded invoices with services received.
3. Identify unrecorded liabilities.
4. Calculate proposed accruals.
5. Review existing accrued expenses.
6. Identify prepaid balances.
7. Calculate monthly expense allocation.
8. Prepare adjustment journals.
9. Attach supporting calculations.

### Stage C: Fixed Assets

**Responsible Agent: FO-22**

1. Review additions.
2. Review disposals.
3. Verify capitalization information.
4. Calculate depreciation using approved policies.
5. Update asset balances.
6. Reconcile the register with the GL.
7. Prepare fixed asset schedules.
8. Identify missing asset information.

### Stage D: Intercompany

**Responsible Agent: FO-23**

1. Obtain intercompany balances.
2. Match reciprocal balances.
3. Identify timing differences.
4. Identify currency differences.
5. Identify missing entries.
6. Prepare reconciliation schedules.
7. Escalate unresolved differences.

### Stage E: Trial Balance Analysis

**Responsible Agent: FO-25**

1. Generate the Trial Balance.
2. Verify debit and credit totals.
3. Compare with the previous period.
4. Identify unusual movements.
5. Identify abnormal balances.
6. Check reconciliation status.
7. Prepare unresolved account schedules.

### Stage F: Quality Review

RC-02 and RC-04 review:

- Journal support.
- Accounting period.
- Account mapping.
- Calculations.
- Fixed asset movements.
- Accrual and prepayment schedules.
- Intercompany differences.
- Trial Balance consistency.

## 7.4 Outputs

- General Ledger Review.
- Accrual Schedules.
- Prepayment Schedules.
- Fixed Asset Register.
- Depreciation Schedule.
- Intercompany Reconciliation.
- Adjusting Journal Register.
- Trial Balance.
- Unreconciled Account Report.

## 7.5 SLA

Standard period-end schedules should be completed within 5 business days after the required source information becomes available, subject to the monthly close calendar.

## 7.6 Restrictions

Agents must not select accounting policies based on unsupported assumptions.

Material estimates, impairments, provisions, capitalization judgments, and unusual accounting treatments must be supported by client-approved policies or escalated for human review.

## 7.7 KPIs

- General Ledger Reconciliation Rate.
- Unsupported Journal Count.
- Unusual Balance Exceptions.
- Accrual Accuracy.
- Fixed Asset Register Reconciliation.
- Intercompany Difference Value.
- Trial Balance Completion Time.

---

# PART 8. WORKFLOW 06: MONTH-END & YEAR-END CLOSING

**Workflow ID:** WF-06  
**Service:** FIN-06  
**Owner:** FO-24 Month-End Closing Agent  
**Supervising Manager:** FO-18 GL Manager  
**Coordinator:** FO-02  
**Review Agents:** RC-02, RC-04, RC-05

## 8.1 Objective

Coordinate all accounting activities required to complete monthly or annual closing.

## 8.2 Trigger

- End of reporting period.
- Scheduled month-end close.
- Scheduled year-end close.
- Client-requested special closing.

## 8.3 Required Inputs

- Complete transaction registers.
- AP and AR schedules.
- Bank statements.
- General Ledger.
- Fixed asset records.
- Payroll information where contracted.
- Inventory records where applicable.
- Intercompany balances.
- Accounting adjustments.
- Closing policies.

## 8.4 Closing Checklist

### Phase A: Transaction Completion

- Confirm all received invoices are processed.
- Confirm sales records are processed.
- Confirm receipts are allocated.
- Confirm supplier transactions are recorded.
- Confirm customer transactions are recorded.
- Confirm payroll journal is received where applicable.

### Phase B: Reconciliations

- Complete bank reconciliation.
- Complete customer reconciliation.
- Complete vendor reconciliation.
- Complete intercompany reconciliation.
- Reconcile fixed assets.
- Reconcile relevant balance sheet accounts.

### Phase C: Adjustments

- Review accruals.
- Review prepayments.
- Review depreciation.
- Review approved provisions.
- Review deferred revenue where applicable.
- Review foreign currency balances where relevant.
- Review approved reclassifications.

### Phase D: Trial Balance

- Generate pre-adjustment Trial Balance.
- Record approved adjustments.
- Generate adjusted Trial Balance.
- Verify debit and credit equality.
- Review unusual balances.
- Review period-on-period movements.

### Phase E: Independent Quality Assurance

RC-02 and RC-04 review:

- Completeness of supporting schedules.
- Material journal entries.
- Account reconciliations.
- Outstanding differences.
- Financial statement consistency.
- Reporting period accuracy.

### Phase F: Closing Approval

1. FO-18 reviews operational completion.
2. FO-24 confirms checklist status.
3. RC-01 evaluates outstanding control exceptions.
4. The system prepares the closing package.
5. Material unresolved items are escalated.
6. The client's designated approver authorizes final adjustments or release where required by contract and policy.

An Agent must not mark the accounting period as officially closed in a client system unless the corresponding authorization has been obtained and the system confirms successful closure.

## 8.5 Outputs

- Month-End Closing Checklist.
- Adjusted Trial Balance.
- Closing Journal Register.
- Balance Sheet Reconciliation Pack.
- Outstanding Exceptions Report.
- Monthly Closing Report.
- Year-End Supporting Schedules where contracted.

## 8.6 SLA

Target delivery schedule:

| Closing Activity | Target |
|---|---|
| Initial document completeness | Business Day 3 |
| Transaction completion | Business Day 5 |
| Reconciliations | Business Day 7 |
| Adjustments | Business Day 8 |
| Trial Balance Review | Business Day 8 |
| Independent QA | Business Day 9 |
| Closing Package | Business Day 10 |

These targets assume that the client supplies complete data and approvals on time.

## 8.7 Completion Criteria

A closing may be classified as:

- Complete.
- Complete with Disclosed Exceptions.
- Pending Client Input.
- Pending Approval.
- Blocked by Material Issues.

An incomplete close must never be represented as fully completed.

## 8.8 KPIs

- Close Cycle Time.
- On-Time Closing Rate.
- Outstanding Reconciliation Count.
- Late Journal Count.
- Rework After Closing.
- Material Unresolved Differences.

---

# PART 9. WORKFLOW 07: FINANCIAL STATEMENTS & MANAGEMENT REPORTING

**Workflow ID:** WF-07  
**Service:** FIN-07 and FIN-08  
**Owner:** FO-35 Management Reporting Agent  
**Supervising Manager:** FO-30 FP&A Manager  
**Supporting Agents:** FO-25, FO-29, FO-33, FO-34  
**Review Agents:** RC-04

## 9.1 Objective

Convert validated accounting records into financial statements, management reports, and useful financial information.

## 9.2 Required Inputs

- Adjusted Trial Balance.
- General Ledger.
- Bank reconciliations.
- AP aging.
- AR aging.
- Accrual schedules.
- Fixed asset schedules.
- Closing adjustments.
- Prior-period financial data.
- Reporting templates.
- Client accounting framework.

## 9.3 Processing Sequence

### Stage A: Data Consolidation

1. Obtain the final approved reporting dataset.
2. Confirm reporting period.
3. Confirm functional and presentation currencies.
4. Map accounts to reporting lines.
5. Verify account classification.
6. Identify missing balances.
7. Confirm report basis.

### Stage B: Financial Statement Preparation

Prepare:

- Statement of Financial Position.
- Statement of Profit or Loss.
- Cash Flow Statement.
- Supporting Schedules.

The statements must follow the client's applicable accounting framework and agreed reporting basis.

The Cash Flow Statement must use an appropriate direct or indirect method based on the agreed reporting requirements.

### Stage C: Management Analysis

1. Calculate revenue movements.
2. Analyze expense trends.
3. Calculate relevant profit margins.
4. Analyze working capital.
5. Analyze liquidity.
6. Analyze customer and supplier exposure.
7. Identify major financial movements.
8. Prepare management commentary.

### Stage D: Reporting Validation

RC-04 checks:

- Debit and credit balance consistency.
- Statement arithmetic.
- Trial Balance mapping.
- Supporting schedules.
- Cross-statement consistency.
- Period and currency accuracy.
- Reporting assumptions.

### Stage E: Report Packaging

Prepare the agreed deliverables in PDF, Excel, or the client's designated reporting platform.

### Stage F: Release

The report is classified according to its approval status:

- Draft.
- Reviewed.
- Approved for Client Delivery.
- Delivered.

A reviewed management report must not be described as an audited financial statement.

## 9.4 Outputs

- Income Statement.
- Balance Sheet.
- Cash Flow Statement.
- Management Report.
- Financial KPI Dashboard.
- Monthly Financial Commentary.
- Supporting Schedules.
- Reporting Exceptions Statement.

## 9.5 SLA

- Standard Monthly Management Report: by Business Day 12.
- Complex reporting pack: according to the agreed monthly reporting calendar.

## 9.6 KPIs

- Reporting Accuracy.
- Reporting Delivery Timeliness.
- Statement Consistency.
- Unexplained Variance Count.
- Report Rework Rate.
- Client Reporting Satisfaction.

---

# PART 10. WORKFLOW 08: FINANCIAL PLANNING & ANALYSIS

**Workflow ID:** WF-08  
**Service:** FIN-10  
**Owner:** FO-30 FP&A Manager Agent  
**Execution Agents:** FO-31, FO-32, FO-33, FO-34, FO-35  
**Review Agents:** RC-04

## 10.1 Objective

Transform historical financial information into budgets, forecasts, profitability analyses, and decision-support reports.

## 10.2 Required Inputs

- Historical financial statements.
- Historical transaction data.
- Sales forecasts.
- Operating expense assumptions.
- Payroll assumptions where relevant.
- Capital expenditure plans.
- Management targets.
- Business operating assumptions.
- Approved budgeting policies.

## 10.3 Processing Sequence

### Stage A: Historical Data Preparation

1. Collect historical financial data.
2. Verify data completeness.
3. Identify unusual one-off transactions.
4. Identify exceptional periods.
5. Prepare normalized historical figures where supported.
6. Document data limitations.

### Stage B: Budget Preparation

**Responsible Agent: FO-31**

1. Prepare budget structures.
2. Identify revenue drivers.
3. Identify expense drivers.
4. Consolidate departmental budgets.
5. Identify capital expenditure requirements.
6. Prepare draft budgets.
7. Document assumptions.
8. Present alternatives.

### Stage C: Financial Forecasting

**Responsible Agent: FO-32**

1. Analyze recent financial trends.
2. Prepare forward-looking assumptions.
3. Forecast revenue.
4. Forecast operating expenses.
5. Forecast working capital.
6. Forecast cash movements.
7. Prepare base, upside, and downside scenarios.
8. Identify assumptions with significant uncertainty.

### Stage D: Variance Analysis

**Responsible Agent: FO-33**

1. Obtain actual financial performance.
2. Compare actual versus budget.
3. Compare actual versus forecast.
4. Identify favorable and unfavorable variances.
5. Analyze underlying drivers.
6. Rank material variances.
7. Prepare explanations.

### Stage E: Profitability Analysis

**Responsible Agent: FO-34**

1. Identify business segments.
2. Identify products and services.
3. Map direct costs.
4. Apply approved allocation methodologies.
5. Calculate gross margins.
6. Calculate contribution margins.
7. Analyze customer profitability.
8. Identify underperforming activities.

### Stage F: Management Recommendations

**Responsible Agent: FO-35**

1. Consolidate results.
2. Summarize key findings.
3. Identify risk areas.
4. Compare alternative scenarios.
5. Quantify financial impact.
6. Prepare management recommendations.
7. Document uncertainty and assumptions.

## 10.4 Outputs

- Annual Budget.
- Rolling Forecast.
- Budget vs Actual Report.
- Variance Analysis.
- Profitability Analysis.
- Cash Flow Forecast.
- Scenario Analysis.
- Management Insights Report.

## 10.5 SLA

- Standard monthly variance report: by Business Day 12.
- Initial annual budget: 10–15 business days after receiving approved assumptions and complete historical information.
- Forecast updates: according to the contracted monthly or quarterly frequency.

## 10.6 Controls

Agents must distinguish between:

- Historical actuals.
- Budget assumptions.
- Forecast estimates.
- Management targets.
- Recommendations.

Forecasts must never be presented as actual financial results or guaranteed outcomes.

## 10.7 KPIs

- Forecast Accuracy.
- Budget Preparation Timeliness.
- Variance Explanation Coverage.
- Profitability Data Completeness.
- Reporting Rework Rate.

---

# PART 11. WORKFLOW 09: TREASURY & CASH MANAGEMENT

**Workflow ID:** WF-09  
**Service:** FIN-09  
**Owner:** FO-26 Treasury Manager Agent  
**Execution Agents:** FO-27, FO-28, FO-29  
**Supporting Agents:** FO-20, FO-35  
**Review Agents:** RC-04, RC-05

## 11.1 Objective

Monitor cash balances, short-term liquidity, and anticipated cash inflows and outflows.

## 11.2 Required Inputs

- Bank statements.
- Cash balances.
- AR aging.
- AP aging.
- Expected customer receipts.
- Approved payment schedules.
- Payroll forecasts where contracted.
- Budget information.
- Historical cash flow data.

## 11.3 Processing Sequence

### Stage A: Cash Position

FO-27:

1. Collect authorized bank balances.
2. Consolidate cash balances.
3. Identify restricted cash where known.
4. Separate currencies.
5. Identify unusual balance movements.
6. Prepare daily or weekly cash position.

### Stage B: Cash Forecast

FO-28:

1. Collect expected collections.
2. Collect upcoming payment obligations.
3. Identify regular operating expenses.
4. Estimate future receipts using approved assumptions.
5. Estimate expected disbursements.
6. Prepare the forecast.
7. Compare forecast against actual movements.

### Stage C: Liquidity Analysis

FO-29:

1. Analyze available cash.
2. Analyze short-term obligations.
3. Calculate selected liquidity metrics.
4. Identify potential cash deficits.
5. Identify forecast uncertainty.
6. Prepare liquidity risk alerts.

### Stage D: Quality Review

RC-04 verifies data sources and calculations.

RC-05 reviews significant unusual movements and control concerns.

## 11.4 Outputs

- Daily Cash Position Report.
- Weekly Cash Forecast.
- Monthly Treasury Report.
- Liquidity Analysis.
- Cash Shortfall Alerts.

## 11.5 SLA

- Standard cash position report: next business day after receipt of complete banking information.
- Weekly cash forecast: agreed weekly reporting day.
- Critical cash shortfall alert: immediately after verified detection.

## 11.6 Restrictions

Agents may analyze liquidity and prepare recommendations.

They must not:

- Transfer funds.
- Execute treasury transactions.
- Change bank mandates.
- Open or close accounts.
- Make financing commitments.

Such activities remain subject to authorized human decisions.

---

# PART 12. CROSS-DEPARTMENT HANDOFFS

All workflows must exchange information through AI-COS rather than relying exclusively on conversational messages.

## 12.1 Standard Handoff Rules

A handoff requires:

- Task ID.
- Sending Agent.
- Receiving Agent.
- Client ID.
- Required Inputs.
- Current Status.
- Expected Output.
- Deadline.
- Priority.
- Related Documents.
- Validation Requirements.

## 12.2 Typical Handoffs

| From | To | Reason |
|---|---|---|
| CX-02 | FO-04 | Client documents received |
| FO-04 | FO-05 | Extracted transaction data |
| FO-05 | FO-19 | Transaction classification completed |
| FO-06 | FO-02 | Exception identified |
| FO-08 | FO-09 | Invoice requires PO matching |
| FO-10 | RC-03 | Vendor reconciliation review |
| FO-14 | FO-15 | Receipt allocation requires account reconciliation |
| FO-20 | RC-03 | Bank reconciliation completed |
| FO-21 | RC-02 | Adjustment review required |
| FO-25 | FO-24 | Trial Balance ready for closing |
| FO-24 | RC-04 | Closing pack ready for QA |
| FO-35 | CX-03 | Approved report ready for customer communication |
| RC-01 | Founder | Critical risk escalation |

## 12.3 Handoff Acceptance

The receiving Agent must verify that the required inputs are present.

Incomplete handoffs must be returned with a specific reason.

No task should be silently discarded or considered completed merely because another Agent received it.

---

# PART 13. EXCEPTION MANAGEMENT

## 13.1 Purpose

Exception management ensures that incomplete, contradictory, unsupported, or high-risk accounting operations remain visible and assigned until resolution.

## 13.2 Exception Categories

### Category A: Missing Information

- Missing invoice.
- Missing bank statement.
- Missing transaction description.
- Missing supplier data.

### Category B: Data Conflict

- Conflicting transaction dates.
- Incorrect invoice amount.
- Different supplier balances.
- Currency mismatch.

### Category C: Accounting Uncertainty

- Unclear accounting treatment.
- Unsupported expense classification.
- Unclear capitalization.
- Unresolved revenue recognition.

### Category D: Reconciliation Difference

- Unmatched bank transaction.
- Unidentified receipt.
- Supplier statement difference.
- Intercompany difference.

### Category E: Operational Failure

- API failure.
- File import failure.
- Duplicate workflow execution.
- Model response failure.
- Accounting system unavailable.

### Category F: Security & Fraud Risk

- Suspicious supplier bank change.
- Unusual transaction pattern.
- Possible unauthorized access.
- Potential confidential data disclosure.

## 13.3 Exception Severity

**P1 Critical**

Security incidents, possible unauthorized financial actions, significant fraud indicators, or major data exposure.

Action: Suspend affected workflows and escalate immediately.

**P2 High**

Material accounting uncertainty, material unexplained balance differences, or critical service disruption.

Action: Block affected deliverable and escalate to FO-01 and RC-01.

**P3 Normal**

Routine missing information, incomplete documentation, and non-critical processing differences.

Action: Assign to the responsible specialist Agent and request required information.

**P4 Low**

Minor formatting issues, documentation improvements, or non-material workflow refinements.

Action: Add to the improvement queue.

## 13.4 Exception Record

Every exception must include:

- Exception ID.
- Client ID.
- Related Task ID.
- Exception Category.
- Severity.
- Description.
- Source Evidence.
- Financial Impact, if known.
- Responsible Agent.
- Escalation Status.
- Proposed Resolution.
- Resolution Approval.
- Final Status.

No exception can be closed without recording its resolution or documented acceptance of the remaining issue by the authorized party.

---

# PART 14. QUALITY ASSURANCE & DELIVERY GATES

## 14.1 Independent Review

Finance Operations prepares the work.

Risk & Quality independently validates it.

The preparer must not be the sole reviewer of their own material output.

## 14.2 Mandatory Review Gates

### Gate 1: Input Validation

Confirm that required documents and data are complete.

### Gate 2: Accounting Validation

Confirm that proposed accounting results follow documented policies and are supported by evidence.

### Gate 3: Calculation Validation

Verify material arithmetic and relevant account balances.

### Gate 4: Reconciliation Validation

Confirm that balances are reconciled or outstanding differences are disclosed.

### Gate 5: Reporting Validation

Verify the reporting period, currency, internal consistency, and supporting schedules.

### Gate 6: Release Validation

Confirm that the output is approved for the intended recipient and that no unresolved critical restriction prevents release.

## 14.3 Risk-Based Review Rules

The following require enhanced review:

- Manual journal adjustments.
- Material estimates.
- Unusual transactions.
- Supplier or bank detail changes.
- Unmatched material bank transactions.
- Unusual revenue recognition.
- Large customer or supplier write-offs.
- Intercompany differences.
- Changes to prior-period records.
- Any item flagged for suspicious activity.

Independent verification must use source evidence and, where appropriate, recalculated results rather than trusting the original Agent's explanation.

## 14.4 Delivery Status

Every deliverable must be marked as one of:

- Draft.
- Internally Reviewed.
- Approved for Delivery.
- Delivered.
- Delivered with Disclosed Exceptions.
- On Hold.

---

# PART 15. SERVICE LEVEL AGREEMENT FRAMEWORK

## 15.1 Business Day Definition

A business day is defined by the contracted service calendar, country, local time zone, and agreed working hours.

## 15.2 SLA Clock

The SLA clock starts when:

1. Required documentation is received.
2. Access permissions are available.
3. Relevant accounting policies are established.
4. The reporting period is confirmed.
5. The task is within the contracted scope.

The SLA clock may be paused when essential client inputs or approvals are outstanding, subject to the contract.

## 15.3 Standard Delivery Targets

| Workflow | Standard Target |
|---|---|
| Client Document Validation | 1 business day |
| Bookkeeping Processing | 1 business day per complete submission |
| AP Invoice Processing | 1 business day |
| AR Receipt Matching | 1 business day |
| Vendor Reconciliation | 3 business days |
| Customer Reconciliation | 3 business days |
| Bank Reconciliation | 5 business days |
| GL Adjustments | 5 business days |
| Month-End Closing | 10 business days |
| Financial Reporting | 12 business days |
| Monthly Variance Analysis | 12 business days |
| Budget Preparation | 10–15 business days |
| Cash Position Reporting | 1 business day after data availability |

These are standard targets, subject to client volume, complexity, data availability, and agreed contractual specifications.

## 15.4 SLA Measurement

Each SLA must record:

- Start Timestamp.
- Due Timestamp.
- Completion Timestamp.
- Client Wait Time.
- System Wait Time.
- Actual Processing Time.
- SLA Result.
- Reason for Breach.

The system must distinguish internal delays from delays caused by missing customer input or third-party system outages.

---

# PART 16. TRANSACTION COUNTING & PACKAGE SCOPE

This section standardizes how work volume is measured for pricing and capacity management.

## 16.1 Financial Processing Unit

A Financial Processing Unit represents one distinct accounting event requiring processing.

Examples:

- One supplier invoice.
- One sales invoice.
- One expense transaction.
- One customer receipt.
- One supplier payment record.
- One standalone journal entry.

A source invoice and its resulting journal posting must not be counted as two separate transactions when they represent the same accounting event.

## 16.2 Bank Activity Unit

A Bank Activity Unit represents one individual statement line requiring matching or investigation.

Routine bank statement lines may be included within agreed package limits.

Complex, unidentified, or manually investigated items may be charged separately according to the contract.

## 16.3 Pricing Volume

Initial subscription limits:

| Package | Monthly Financial Units |
|---|---:|
| Essential | 100 |
| Growth | 300 |
| Finance Partner | 800 |

These limits are initial commercial assumptions and must be validated through pilot workload measurement.

## 16.4 Complexity Factors

The following may justify additional fees:

- Multiple legal entities.
- Multiple currencies.
- Multiple branches.
- Large numbers of bank accounts.
- Inventory complexity.
- High exception rates.
- Poor-quality historical records.
- Manual system integration.
- Complex revenue recognition.
- Extensive reporting requirements.

The actual commercial scope must be documented in the client engagement agreement.

---

# PART 17. CLIENT COMMUNICATION & DELIVERY

## 17.1 Delivery Channels

Approved channels may include:

- Client Portal.
- Secure Document Repository.
- Authorized Email.
- Accounting System Integration.
- Approved Business Communication Platform.

Sensitive financial reports should not be sent through unauthorized channels.

## 17.2 Standard Monthly Delivery Package

Each applicable client should receive:

1. Monthly Financial Statements.
2. Adjusted Trial Balance.
3. AP Aging.
4. AR Aging.
5. Bank Reconciliation Schedules.
6. General Ledger Review.
7. Closing Checklist.
8. Outstanding Exceptions.
9. Management Commentary.
10. KPI Summary.

The precise package depends on the contracted service scope.

## 17.3 Client Communication Rules

Client-facing Agents may:

- Request missing documents.
- Confirm receipt of information.
- Send approved reports.
- Explain standard service procedures.
- Provide routine progress updates.
- Schedule service reviews.

They must escalate:

- Accounting policy disputes.
- Material accounting adjustments.
- Requests to change contractual scope.
- Requests involving payments.
- Legal or regulatory interpretations.
- Complaints involving significant financial consequences.

---

# PART 18. SERVICE DELIVERY PERFORMANCE MANAGEMENT

## 18.1 Department-Level KPIs

| Function | KPI |
|---|---|
| Transaction Processing | First-Pass Processing Accuracy |
| AP | Invoice Processing Time |
| AP | Vendor Reconciliation Completion |
| AR | Cash Application Rate |
| AR | Customer Reconciliation Completion |
| Bank Reconciliation | Unmatched Transaction Value |
| GL | Unreconciled Account Count |
| Closing | Closing Cycle Time |
| Reporting | Reporting Timeliness |
| Treasury | Cash Forecast Accuracy |
| FP&A | Forecast Accuracy |
| Quality | Rework Rate |
| Overall Operations | SLA Compliance |

## 18.2 Service Delivery Scorecard

Every client must have its own monthly operational scorecard.

Required metrics:

- Total Financial Processing Units.
- Total Bank Activity Units.
- Number of Completed Tasks.
- Number of Exceptions.
- Number of Unresolved Exceptions.
- Processing Accuracy.
- Review Rejections.
- Rework Volume.
- Delivery Timeliness.
- AI Processing Cost.
- Estimated Intervention Cost.
- Total Cost to Serve.

## 18.3 Continuous Improvement

The Finance Workflow Manager and Technology & AI Division must analyze recurring errors and recommend:

- Improved extraction rules.
- Improved accounting mappings.
- Better exception classification.
- Workflow simplification.
- Agent specialization.
- Removal of redundant Agents.
- Revised transaction limits.
- Revised pricing.

No production policy or accounting rule may be changed silently.

---

# PART 19. MVP IMPLEMENTATION PRIORITIES

Not all services should be fully automated at launch.

## Phase 1: Core Accounting MVP

Activate:

- WF-00 Client Data Intake.
- WF-01 Bookkeeping.
- WF-02 Accounts Payable.
- WF-03 Accounts Receivable.
- WF-04 Bank Reconciliation.
- Basic GL processing.

## Phase 2: Closing & Reporting

Activate:

- WF-05 General Ledger & Adjustments.
- WF-06 Month-End Closing.
- WF-07 Financial Statements & Management Reporting.

## Phase 3: Advanced Financial Operations

Activate:

- WF-08 FP&A.
- WF-09 Treasury & Cash Management.

## Phase 4: Additional Specialized Services

Develop additional workflows for:

- Payroll Processing.
- Tax Preparation Support.
- Cost Accounting.
- Inventory Accounting.
- Intercompany Consolidation.
- Multi-Entity Reporting.
- Advanced Budgeting.
- Project and Contract Accounting.

These workflows require separate specifications before production activation.

---

# PART 20. WORKFLOW TESTING & ACCEPTANCE

Every workflow must pass a defined acceptance process before being enabled for real client data.

## 20.1 Required Test Categories

### Normal Case Testing

Verify that the workflow processes standard documents correctly.

### Missing Data Testing

Verify that incomplete documents are identified and blocked.

### Conflicting Data Testing

Verify that inconsistent amounts, dates, or references are detected.

### Duplicate Testing

Verify that repeated documents and transactions are identified.

### Accounting Rule Testing

Verify that documented client policies are applied correctly.

### Exception Testing

Verify that unresolved items are routed correctly.

### Approval Testing

Verify that sensitive actions are blocked until appropriate authorization.

### Security Testing

Verify client isolation and resistance to unauthorized instructions embedded in uploaded documents.

### Recovery Testing

Verify that interrupted workflows resume safely without duplicate processing.

## 20.2 Acceptance Criteria

A workflow may be approved for pilot operation only when:

- Expected outputs are generated.
- Required supporting evidence is preserved.
- Material calculation tests pass.
- Exceptions are handled correctly.
- Approval controls work.
- Client information remains isolated.
- Failed executions do not silently become successful.
- The workflow produces traceable results.
- Cost and execution time are measurable.

No workflow is considered production-ready based solely on a successful demonstration.

---

# PART 21. SERVICE DELIVERY GOVERNANCE

## 21.1 Founder Responsibilities

The Founder is responsible for:

- Corporate direction.
- Commercial commitments.
- Critical financial decisions.
- High-risk exception decisions.
- Approval of major policies.
- Final oversight of company operations.

## 21.2 Department Head Responsibilities

Department Heads must:

- Manage their functional work.
- Allocate resources.
- Monitor KPIs.
- Resolve routine operating issues.
- Enforce departmental policies.
- Escalate material problems.

## 21.3 Quality Responsibilities

RC-01 must maintain independent oversight and be able to block a deliverable when a material quality or security risk exists.

## 21.4 Client Responsibilities

The client remains responsible for:

- Providing complete and accurate source documents.
- Providing authorized access to relevant systems.
- Approving accounting policy decisions where required.
- Reviewing and approving restricted financial adjustments.
- Authorizing bank payments.
- Approving statutory filings and legally reserved activities through appropriately authorized persons.
- Informing the agency about material business changes.

---

# PART 22. DEFINITION OF A COMPLETED SERVICE

A service is considered completed only when:

1. Required source data has been received.
2. Processing has been performed.
3. Supporting evidence has been retained.
4. Relevant accounting or calculation checks have passed.
5. Required independent review has been performed.
6. All material exceptions have been resolved or disclosed.
7. Required approvals have been obtained.
8. Deliverables have been prepared.
9. Authorized delivery has been completed.
10. Task status and audit evidence have been recorded.

Completion must be verifiable from AI-COS.

---

# FINAL SERVICE DELIVERY DIRECTIVE

AI Finance Operations Agency must deliver financial operations through standardized, traceable, and controlled workflows.

AI Agents are responsible for execution, coordination, analysis, and internal verification within their assigned authority.

The company must not invent missing accounting information, conceal unresolved differences, execute unauthorized transactions, or represent unreviewed outputs as approved financial results.

Every client engagement must have a documented operating profile, a defined service scope, measurable delivery requirements, and an auditable service history.

**The objective is not simply to automate accounting tasks. The objective is to build a reliable AI-operated financial service delivery organization.**

**One Company. One Operating Standard. Multiple Specialized Workflows. Verifiable Financial Outputs.** 
3 قرارات تصميمية مهمة قبل الانتقال للتنفيذ
في الوثيقة السابقة ثبتنا الخدمات والباقات، وفي الوثيقة الحالية ثبتنا طريقة إنتاجها. هناك ثلاث نقاط أريد الحفاظ عليها عند بناء النظام:

1. لا نخلط بين Accounting Processing وAccounting Approval.
الوكيل يستطيع إعداد القيد، والتحقق من توازنه، ومراجعة المستندات، لكن الترحيل والاعتماد يخضعان لصلاحيات العميل وسياسة التفويض.

2. كل عميل له Accounting Configuration مستقلة.
نفس الـ GL Agent يمكنه العمل لعدة عملاء، لكن لا يجوز استخدام دليل حسابات أو سياسة أو بيانات عميل في سياق عميل آخر. 
نبدأ بالـ Workflows الأساسية، ونختبرها على بيانات افتراضية واقعية، ثم نفعلها على بيانات عملاء بعد استكمال المتطلبات القانونية والأمنية.

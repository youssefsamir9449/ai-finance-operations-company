# Master Architecture Blueprint
## AI Finance Operations Agency

| Field | Value |
| --- | --- |
| Document | Master Architecture Blueprint — AI Finance Operations Agency |
| Path | `docs/architecture/master-architecture-blueprint.md` |
| Version | 1.0 |
| Status | Authoritative. This is the master document for the accepted architecture and the accepted design decisions of the redesigned system. |
| Owner | Founder (Youssef Samir) |
| Date | 2026-12-11 |
| Code baseline the status statements were verified against | `fc61ad75ac98824427688626786fe0e98567589c` (`main`, merge of the checklist coverage reconciliation, 2026-12-10) |
| Change class | Documentation only. This document changes no application source, model, migration, API contract, workflow, CI or deployment file. |
| Supersedes | Nothing, and no other document is superseded by it. It consolidates decisions that were recorded separately, and it names where each decision was first recorded. |
| Authority sources | The founder's decisions recorded in `docs/master-implementation-checklist.md` (Foundational Architectural Decisions FAD-01 to FAD-08, Decision Register FD-01 to FD-30), `docs/coverage/source-plan-ar.md` (the founder's plan, Phase One), and the founder's post-redesign remediation instruction of 2026-12-11. |

---

## 1. Purpose and authority

### 1.1 What this document is

The company has completed a major architectural and business redesign. Its decisions now exist in several places: the foundational decisions inside the master implementation checklist, the founder's plan, the gap analysis, and the founder's instructions. This document consolidates the **accepted architecture** into one master reference so that a reader never has to reconstruct it from fragments, and so that the rest of the documentation can be reconciled against a single authority.

It is deliberately compact. It does not restate the business plan, the 81 job specifications, the workflow procedures, the database specification or the task list; those live in the supporting specifications (section 8) and are the authority for their own subject.

### 1.2 Documentation tiers and conflict resolution

| Tier | Documents | What they are authoritative for |
| --- | --- | --- |
| 1 | **Master Architecture Blueprint** (this document) | Accepted architecture and accepted design decisions |
| 2 | **Master Implementation Checklist** (`docs/master-implementation-checklist.md`) | Implementation progress, completion status, the decision register, gates |
| 3 | Supporting specifications (`docs/master-blueprint.md` organization model, `docs/service-delivery-blueprint.md` workflows, `docs/agent-workforce-specification.md` roles, `docs/dbi-001.md` database, `docs/api-contracts.md`, `docs/data-dictionary.md`, `docs/deployment-config.md`, `docs/operations/runbook.md`, ADRs that are active) | Detailed requirements within their subject, as reconciled with this document |
| 4 | Historical material (founder source blueprints preserved verbatim, `docs/architecture/architecture-gap-analysis.md`, `docs/architecture/ADR-001-*` history sections, milestone records, `docs/tis-001-coverage.md`, audit artifacts under `docs/coverage/`, `docs/pack-v1-diff.md`) | Evidence of what was true at the time they were written; never edited to match the present |

Rules for reading a conflict:

1. **Architecture conflicts** resolve upward to this document. If a supporting specification disagrees with an accepted decision here, the decision wins and the specification is corrected or annotated.
2. **Implementation-status conflicts** resolve to the Master Implementation Checklist. Nothing is "done" because its architecture is documented; a task is complete only under the checklist's own definition of done, and documenting this blueprint verifies nothing — every task in the checklist stays unchecked until the checklist's own evidence rules are satisfied.
3. **Historical documents are never wrong about their own date.** A baseline-scoped statement ("at commit X, nothing named ERPNext") stays as written even when the tree has moved on; current state is carried by dated reconciliation sections, never by rewriting history.
4. The four founder source blueprints (`docs/mvp-business-blueprint.md`, `docs/master-blueprint.md`, `docs/agent-workforce-specification.md`, `docs/service-delivery-blueprint.md`) are archived source evidence. Their original text is preserved verbatim; reconciliation notices at the top of each mark what the accepted architecture has since decided.

---

## 2. The business, in one page

The company is an **AI-powered Finance Operations Agency**. It delivers managed accounting and finance operations to multiple independent customers, sold as packages with defined deliverables, SLAs and quality control. The founder is the sole human authority; the workforce is a hierarchy of AI agents organized into departments.

Two truths define the product:

1. **The platform is the company's operational control plane.** It runs the agency itself — pipeline, contracts, packages, tasks, workflows, agent operations, approvals, evidence, monitoring — and it runs the delivery of finance operations to customers. It is not a replacement accounting ledger, for the company or for any customer.
2. **ERPNext is the accounting system of record for each customer.** Every customer's books live in that customer's own ERPNext Site, operated by the company, not in the platform.

### 2.1 MVP scope, accepted architecture, future expansion, deferred capabilities

| Category | Content |
| --- | --- |
| MVP scope (the founder's plan, Phase One) | Finalize the target architecture; separate the agent populations; fix agent instance isolation and runtime; secret management; the ERPNext integration adapter; the ERPNext provisioning system; client accounting onboarding. Implemented as checklist workstreams 1 to 7; sequenced before all Phase Two finance work. |
| Accepted architecture | Everything in sections 3 to 6 of this document. Accepted design is not the same as implemented code; section 7 separates the two. |
| Future expansion (explicitly not MVP) | Additional accounting integrations — QuickBooks Online, Xero, Zoho Books — as potential future providers for clients who already use them; additional jurisdictions and specialized services (payroll processing, cost accounting, tax support packages); bank feeds; customer-hosted Sites as a supported connection mode. None of these is an MVP accounting backend, and none may be described as operational. |
| Deferred or out of scope | Payment execution is permanently out of scope for agents; statutory audit, certification and tax filing are reserved to licensed external professionals; a second accounting product grown out of the existing draft-ledger code path is forbidden (FAD-08). |

---

## 3. Accounting architecture (accepted decisions)

### 3.1 ERPNext is the accounting system of record

| Element | Accepted decision |
| --- | --- |
| System of record | ERPNext holds each customer's books: transactions, ledgers, invoices, periods, tax, balances. |
| Isolation unit | One ERPNext Site, one database, one set of credentials, files, backups, configuration and connection/health records **per customer**. |
| Legal entities | One Site may hold several legal companies belonging to the same customer. Legal-entity isolation is inside the Site; Sites are never shared between customers. |
| Hosting | ERPNext is self-hosted and operated by this company. No dependency on the ERPNext developer's infrastructure, on Frappe Cloud, or on any vendor-hosted instance. Treating a vendor-hosted or customer-hosted instance as production is forbidden. |
| Physical topology | Not fixed at this tier: a shared host with containers, a host per customer, separate stacks — chosen per customer tier (checklist decision FD-09). |
| Ownership of operations | Installation, upgrades, maintenance, backup, restore and recovery are the company's responsibility, proven by runbooks and drills, not by contract text. |
| Forbidden | Sharing one Site between two customers; presenting any external ERPNext server operated by the customer as the production system of record; building a parallel general ledger inside the platform. |

These decisions are recorded as FAD-01 and FAD-03 in the Master Implementation Checklist and as the founder's plan Phase One workstreams 5 and 6. Decision FD-01 in the checklist Decision Register is `Decided`.

### 3.2 What the central platform owns

The central platform — one application, one shared PostgreSQL database, one dashboard — owns the company's operational plane:

- Customers, organizations, legal-entity mappings, engagements, contracts, packages.
- Agent identities, roles, versions, instances, sessions, permissions.
- Tasks, workflows, approval requests and decisions, exceptions.
- Documents, extraction results, evidence records.
- Preparation records for accounting work (section 3.3).
- Audit events, integration references, usage and cost records, monitoring.

The founder dashboard is the company's operational control plane, not an accounting ledger. The client portal exposes each customer's operations and deliverables; it is not a ledger either.

### 3.3 Platform records are preparation and evidence records, not accounting records

`finance.journal_drafts`, `finance.journal_draft_lines`, `finance.transaction_staging`, evidence records, approval records, workflow execution records and integration metadata are **preparation, staging, review and evidence records**. They hold what was received, extracted, mapped, balanced, reviewed, approved and recorded — awaiting the moment work becomes an accounting fact in the customer's ERPNext Site.

They are:

- **not** a general ledger;
- **not** a posting engine;
- **not** a balance authority, and they must never be presented as one — not in product copy, not in status reporting, not in documentation.

No general ledger, posting engine, trial-balance computation or balance engine is built inside the platform (FAD-03). No document may describe the platform as owning or maintaining authoritative accounting balances for any customer. Figures shown for a customer's balances, trial balances or statements must be retrieved from that customer's Site and carry a retrieval source and timestamp; a platform-computed trial balance must not be presented as the client's (checklist task 12.14.5).

### 3.4 Posting and verification semantics

The end-to-end chain (FAD-04): document reception → extraction → validation → classification → accounting preparation → independent review → required approval → **ERPNext posting** → **posting confirmation** → downstream analysis.

Rules that every document must state consistently:

1. **Posting happens in ERPNext.** The platform prepares and records; the customer's Site posts.
2. **A draft is not a posting.** Promotion of a staged transaction creates a journal draft and nothing more; `transaction_status` deliberately has no `posted` value because posting is a state of the journal entry in the accounting system, not of the prepared transaction.
3. **A manually supplied posting identifier is an attestation, not a verification.** Today the platform records a human-supplied `external_posting_id` against a journal draft through an approval-gated endpoint. That record means "a person stated that this was posted", and its confirmation hash proves only that the local record did not change. It is never to be described as the platform having posted to a ledger, or as proof that an actual ERPNext posting exists.
4. **Real verification is defined and not yet built.** The accepted bar (checklist Gate C) requires the Site's posted document name, its posting date, and a confirmation **retrieved from the Site**, not asserted by the platform. Until the ERPNext adapter exists, no document may claim posting verification against any accounting system.
5. **Agents never post.** The restricted tools (`post_journal`, `execute_payment` and their class) are refused by the tool gateway; agents must never claim a posting the accounting system has not confirmed (FAD-05).

### 3.5 Other accounting integrations

| Provider | Accepted status |
| --- | --- |
| ERPNext | The target system of record. No adapter, no provisioning, no credential, no transport exists yet (workstreams 5 and 6). |
| Odoo | An existing but **unconnected** adapter: implemented against the adapter protocol, tested against a stub transport, never registered, no transport implementation, never contacted an instance, and it never calls `action_post`. It is not the chosen system and its presence is not a decision in its favour. Whether it is retained as a secondary provider for Odoo-using clients or retired is an engineering call under open decision FD-08; FAD-08 forbids growing it into a second accounting product. |
| QuickBooks Online, Xero, Zoho Books | No adapter code exists at all. Potential **future integrations only**. They must never be presented as equivalent MVP accounting backends, as connected systems, or as customer-selectable options for the MVP. |

### 3.6 Two tenancy planes, both true, in different places

| Plane | Model | Status |
| --- | --- | --- |
| Platform control plane (today, implemented) | One shared PostgreSQL database; `core.clients.id` is the tenant; row-level security is enabled and forced on every tenant table; the runtime role owns nothing and cannot bypass RLS; the application sets the tenant scope per request from the persisted user. | Implemented and tested at the baseline. |
| Accounting system of record (accepted target) | One ERPNext Site and one database per customer, with legal companies inside the Site. | Not implemented. No provisioning code, no site model, no credential store, no adapter. |

These describe different planes, and neither invalidates the other. Consequences for documentation: "one database per customer" must never be used to describe the current platform application; the shared platform database is not a deviation from the per-customer-Site target. Any document that conflates the two planes is wrong in one direction or the other.

---

## 4. The agent workforce (accepted separation)

### 4.1 Three scopes

| Scope | Operates on | Never automatically reaches |
| --- | --- | --- |
| **Company Agents** | The agency itself: internal administration, sales and commercial, staffing and workforce management, corporate services (internal accounting, billing, procurement, legal), technology and platform operations, client-relationship management (onboarding coordination, account management, support, SLA monitoring), company workflows. | A client's accounting data, documents, or ERPNext Site. |
| **Client Finance Agents** | Accounting and finance work for **one specific customer**, within that customer's data and legal-entity permissions: bookkeeping, AP, AR, reconciliations, GL preparation, closing support, reporting preparation, FP&A support, treasury support. | Any other customer; the company's own commercial records; any scope beyond the granted legal entities. |
| **Risk & Quality Agents** | Independent review, monitoring, challenge and assessment of both company and client operations: quality review, reconciliation audit, reporting review, controls testing, anomaly detection, compliance research, privacy. | Unrestricted client access merely because of the role's seniority or review purpose; source documents beyond the evidence a review requires (open decision FD-16). |

A role **name** grants nothing. Access comes from permission profiles and enforced boundaries, not from titles (FAD-02). The same logical role may exist as several operational instances — one per client — each with its own context, permissions, sessions and execution record.

### 4.2 Division mapping of the 81 roles

The founder's organizational structure (Master Company Blueprint, Part 2) is preserved and remains valid. The three scopes overlay it as follows:

| Division (code) | Roles | Scope | Rationale |
| --- | --- | --- | --- |
| Executive Office (EX) | EX-01 to EX-04 | Company | Runs the agency; strategy, performance, decision analysis. |
| Commercial & Growth (CG) | CG-01 to CG-10 | Company | Sales, marketing, pipeline, revenue operations. |
| Client Experience (CX) | CX-01 to CX-08 | Company | Manages the company's relationship with its customers (onboarding coordination, account management, support, SLA, retention). These are company operations; they are not the finance delivery workforce, and they reach client operational metadata, not client books. |
| Corporate Services (CS) | CS-01 to CS-06 | Company | The company's own internal accounting, billing, procurement, legal, internal FP&A. |
| Technology & AI (TA) | TA-01 to TA-10 | Company | The company's platform, workforce operations, infrastructure, security. |
| Finance Operations (FO) | FO-01 to FO-35 | Client Finance | Accounting and finance delivery for a specific customer. FO-01 (chief of the division) and FO-03 (accounting policy) carry division-level responsibilities across clients and are therefore subject to the strongest cross-scope prohibitions; their operational instances follow the same client-binding rules. |
| Risk & Compliance (RC) | RC-01 to RC-08 | Risk & Quality | Independent review and monitoring; no inherited client access; review evidence only. |

### 4.3 The ten control dimensions

Every agent specification, instance, permission and review must address all ten, consistently across all documentation:

1. Scope (Company / Client Finance / Risk & Quality).
2. Customer binding (which customer, if any, an instance belongs to).
3. Legal-entity authorization (which entities inside the customer it may touch).
4. Permitted tools and operations.
5. Data-access boundaries.
6. Memory and session isolation.
7. Approval requirements.
8. Prohibited cross-scope actions.
9. Auditability of every material action.
10. Independent review (Risk & Quality oversight without inherited access).

### 4.4 Enforced today versus designed but unimplemented

Verified at the baseline commit (code, migrations and tests read; the checklist remains the sole authority on task completion):

**Enforced in code today:**

- Row-level security, forced, on every tenant table; unprivileged runtime role without `BYPASSRLS`; cross-tenant reads answered as not-found.
- Per-request tenant scope derived from the persisted user, never from request input.
- Tool gateway as the single path from a model to protected systems: per-role permission profiles, per-permission client scope (a permission bound to another tenant is refused as a tenant violation), JSON-schema input validation, approval enforcement for controlled writes, idempotency, kill-switch checks, audit.
- Restricted tools (`post_journal`, `issue_invoice`, `execute_payment`, and their class) refused outright.
- Promotion of a staged transaction requires an approved, unexpired, target-matched approval and stops at a journal draft; posting confirmation likewise requires an approved request.
- Approval decisions cannot be made by the requester; approvals are bound to a payload hash.
- Agent instances bound per `(role, client, instance name)` with a unique index; runs resolve the instance inside the task's tenant.
- Sessions bound to client and role; a run cannot resume another client's or another role's session; optional per-session encryption (off until a key provider is chosen); 30-day content retention purge.
- Client-data policy: while `ALLOW_REAL_CLIENT_DATA` is off, only synthetic-classified clients may hold business records.
- Kill switches, including `FINANCIAL_POSTING_DISABLED`, enforced at the gateway, engine, runner and task creation.

**Designed but not implemented:**

- The three-scope taxonomy exists as the accepted model and as seeded roles with departments and reporting lines; **no scope field, scope policy or scope check exists in the data model or code** (checklist workstream 2). Today the effective boundary is the tenant binding of instances, permissions and sessions described above, which enforces client isolation but does not yet distinguish the three populations as a mechanism.
- ERPNext adapter, provisioning, per-customer Sites, per-Site credentials, posting verification, secret store, report rendering and delivery, staging and production environments (checklist workstreams 4 to 7 and 21).
- No agent memory store beyond sessions; no credential per instance; no Risk & Quality review execution engine (workstream 18).

---

## 5. Service delivery model (accepted workflow contract)

Every financial workflow in `docs/service-delivery-blueprint.md` (WF-00 to WF-09) follows one contract. Each workflow document, and every description of a workflow elsewhere, must make these stages explicit:

1. **Source of input data** — the client's documents, statements and references, with completeness gates.
2. **Responsible agent scope** — Client Finance for the delivery stages; Risk & Quality for independent review; Company for client-relationship and internal stages.
3. **Preparation and validation stages** — extraction, classification, mapping, balancing inside the platform's preparation records.
4. **Human approval requirements** — the approval matrix activity, the authority, and what is blocked without it.
5. **ERPNext interaction** — which actions are performed against the customer's Site, by which path (adapter), and what is forbidden to happen in the platform instead.
6. **Verification of actual ERPNext results** — the posted document name, posting date and confirmation retrieved from the Site (Gate C bar).
7. **Evidence and audit records** — the platform-side evidence bundle that reconstructs every step.
8. **Exception handling** — reason codes, owners, escalation; an exception, never a guess, where information is missing.
9. **Customer reporting and delivery** — what the client receives, on what schedule, through which channel, and what delivery is not built yet.

The blueprint's own posting rule stands: an agent must never claim a transaction is posted unless the accounting system confirms the posting succeeded — and under the accepted architecture that system is the customer's ERPNext Site.

### 5.1 Customer lifecycle

| Stage | Accepted model |
| --- | --- |
| Onboarding | Contract, package, client profile, readiness checks, chart of accounts and mapping rules as onboarding artefacts (never code constants). |
| ERPNext Site provisioning | One Site and database created per customer by the provisioning system (workstream 6), configured with the customer's legal entities, connected through the adapter, and health-recorded. |
| Ongoing operations | The workflow contract above, month after month. |
| Suspension | Operations paused with kill-switch controls and site freeze; no partial processing of a suspended customer. |
| Offboarding | Site handover or archival, data export, evidence retention per contract and law, revocation of all credentials and agent bindings. |

Provisioning, suspension and offboarding are accepted design; none is implemented (workstreams 6, 7 and 21).

---

## 6. Deployment and operations (target versus implemented)

### 6.1 Intended architecture (target state — not provisioned)

- **Central platform**: one backend application, one shared platform PostgreSQL database, one founder dashboard and one client portal, run by the company.
- **Per-customer ERPNext**: an independently provisioned, company-operated ERPNext Site and database per customer, on infrastructure the company controls, per-tier topology per FD-09.
- **Customer isolation**: RLS inside the platform; Site-per-customer for the books; no shared credentials; no shared Sites.
- **Secrets and credentials**: a secret store interface with references by name; production provider undecided (FD-02); no per-customer credential may live in environment files or in the database.
- **Backups and recovery**: platform backups plus per-Site backups and restore drills with a stated data-loss window (Gate E bar).
- **ERPNext provisioning**: an automated provisioning path with configuration, upgrade and monitoring responsibilities owned by the company.
- **Monitoring**: platform health, Site health, integration health, cost per client, alerting with owners.

### 6.2 Implemented today (verified at the baseline)

- A local development stack: `docker-compose.yml` with PostgreSQL 16 and the API; no ERPNext service, no Redis, no worker service, no proxy.
- Environment-variable configuration only; a startup refusal of local auth and weak secrets outside development; a data-protection gate for real client data.
- CI is manual-dispatch only; there is no deploy job, no staging and no production environment; `docs/deployment-config.md` records that everything beyond the local stack is configured on paper and never provisioned.

No document may claim production-grade provisioning, isolation, encryption, backups, hosting or monitoring capabilities. A planned deployment architecture is not proof of deployment.

---

## 7. Implementation status

The Master Implementation Checklist is the single execution-status authority. Nothing below changes any status there; every task there remains unchecked until its evidence exists.

Verified facts at `fc61ad75` (commands re-run for this document; the full re-derivation is the checklist's dated baseline section):

- 39 Alembic migrations, head `0038_agent_instance_tenant`; 67 mapped tables; 175 route registrations.
- Accounting adapter registry empty by design; the Odoo adapter unregistered and transport-less; `verify` answers 503 for every provider; no ERPNext, QuickBooks, Xero or Zoho code anywhere.
- The only transition of a journal draft to `posted` writes a human-supplied posting reference with no external call.
- Workflow engine real but with zero registered business executors (fail-closed); one in-process worker; Redis and Celery documented but absent.
- No environment beyond local; repository visibility is public; the published status File's figures come from a generated, hash-checked artifact (last recorded suite result: 565 passed, 1 skipped — recorded, not run for this document).

---

## 8. Documentation governance

### 8.1 Status classification

Every affected document carries exactly one classification: **RETAIN** (still accurate and relevant), **UPDATE** (useful, corrected by the remediation), **SUPERSEDE** (replaced by a newer authority, with a notice and a link to the replacement), **ARCHIVE** (historical material kept for traceability, no longer authoritative). The register:

| Document | Classification | Note |
| --- | --- | --- |
| `docs/architecture/master-architecture-blueprint.md` | RETAIN (new) | This document; tier 1. |
| `docs/master-implementation-checklist.md` | UPDATE | Execution-status authority (tier 2). Baseline sections re-derived at `fc61ad75` with a dated section; no task or gate status changed. |
| `docs/master-blueprint.md` | ARCHIVE | Founder source document, preserved verbatim, with a reconciliation notice. Organization model remains the reference structure (tier 3 by content). |
| `docs/mvp-business-blueprint.md` | ARCHIVE | Founder source document, preserved verbatim. Its accounting-backend assumption (QuickBooks / Xero / Zoho / Odoo / Excel, customer-chosen) is superseded by the ERPNext decision; notice added. |
| `docs/service-delivery-blueprint.md` | ARCHIVE | Founder source document, preserved verbatim. Workflow contract reconciled to ERPNext by notice and by section 5 of this document. |
| `docs/agent-workforce-specification.md` | ARCHIVE | Founder source document, preserved verbatim. The 81 roles mapped to the three scopes in section 4.2 of this document. |
| `docs/architecture/architecture-gap-analysis.md` | UPDATE | Historical audit of `100001f`, findings kept intact; a dated post-redesign reconciliation section was appended. |
| `docs/architecture/ADR-001-frontend-application-boundaries.md` | RETAIN | Active decision record with its own status labels; frontend scope only. |
| `docs/dbi-001.md` | UPDATE | Platform database spec; PART 12 scoping and posting-language caveats reconciled; no table or column changed. |
| `docs/dbi-001-additions.md` | UPDATE | Mapping-rule columns superseded by migration 0031; annotated. |
| `docs/dbi-001-gap-diff.md` | UPDATE | Generated artifact predating migrations 0031+; annotated with its regeneration command. |
| `docs/data-dictionary.md` | UPDATE | Generated artifact; maintained note added on scope and regeneration; no generated content hand-edited. |
| `docs/deployment-config.md` | UPDATE | Intended ERPNext hosting architecture added as target state; implemented facts unchanged. |
| `docs/operations/runbook.md` | UPDATE | Stale proposal-0001 rehearsal notes corrected (migration 0031 applied); portal and lifecycle responsibilities updated. |
| `docs/api-contracts.md` | UPDATE | Posting-confirmation attestation caveat added. |
| `docs/realtime.md` | RETAIN | Accurate. |
| `docs/milestone-6.md` | ARCHIVE | Historical milestone record; banner added, content unchanged. |
| `docs/milestone-7-frontend.md` | RETAIN | Accurate record; one terminology clarification added. |
| `docs/milestone-8-reporting-documents.md` | UPDATE | Mapping-rule shape superseded by migration 0031; annotated. Posting attestation caveat already present, extended. |
| `docs/milestone-9-client-portal.md` | UPDATE | ERPNext-target note added to the adapter status. |
| `docs/tis-001-coverage.md` | UPDATE | Historical audit banner with post-redesign reconciliation added. |
| `docs/fo-02-canary.md` | RETAIN | Accurate historical canary record. |
| `docs/pack-v1-diff.md` | RETAIN | Historical execution record. |
| `docs/proposals/0001-account-code-mapping-key.md` | SUPERSEDE | Applied as migration `0031_mapping_rules_v2`; superseded notice added. |
| `docs/coverage/source-plan-ar.md` | RETAIN (frozen) | The founder's plan; byte-identity is test-enforced; never edited. |
| `docs/coverage/checklist-coverage-reconciliation.md`, `checklist-traceability.csv`, `mapping.json`, `baseline-6cc1850-items.txt` | RETAIN (generated) | Machine-generated coverage artifacts; regenerated only by their script. |
| `README.md` | UPDATE | Repository metadata corrected (visibility), navigation hierarchy rebuilt. |
| `documentation/README.md` + subdirectory indexes | UPDATE | Documentation index and navigation pointers. |
| `backend/README.md` | UPDATE | Stale Phase-1 statements and broken paths corrected. |
| `integrations/README.md`, `integrations/accounting/README.md` | UPDATE | ERPNext decision and adapter status recorded. |
| `workers/README.md` | UPDATE | Actual worker state recorded. |
| `infrastructure/README.md` | RETAIN | Accurate; target-state pointer added by the deployment documentation. |
| `frontend/file-status/README.md`, `backend/app/shared/seed/data/SOURCES.md` | RETAIN | Accurate, test-enforced records. |

### 8.2 Rules for historical documents

1. No historical audit, finding, decision record or milestone record is rewritten to match the present.
2. Corrections to historical documents are appended as dated sections or notices that name what changed elsewhere, following each document's own convention (the gap analysis's "after implementation" pattern; ADR-001's claim labels).
3. Superseded documents carry a notice naming their replacement; archived documents keep their original context and say why they are kept.

---

## 9. Open decisions

The complete register is the checklist's Decision Register (FD-01 to FD-30). The decisions most relevant to the architecture in this document:

| ID | Question | Status |
| --- | --- | --- |
| FD-01 | Accounting system of record | `Decided`: ERPNext, self-hosted per customer (FAD-01, FAD-03). |
| FD-02 | Production secret store for per-tenant credentials | `Open`. |
| FD-03 | Where a customer's Site lives | `Decided` in principle (self-hosted, company-operated); per-tier topology is FD-09. |
| FD-04 | Legal-entity to external-company mapping | `Open`. |
| FD-05 | When real client data may be accepted | `Open`. |
| FD-06 | Chart of accounts and mapping rules per client | `Open` per client; the mechanism exists. |
| FD-08 | Whether the Odoo adapter is retained | `Open`; FAD-08 forbids extending it into a second product. |
| FD-09 | Isolation tier per customer (shared host vs host per customer) | `Open`. |
| FD-14 | ERPNext and Frappe major version | `Open`. |
| FD-22 | Who approves routine postings during the pilot | `Open`. |
| FD-30 | Deployment platform for staging and production | `Open`. |

Also open as engineering questions (recorded with the database and integrations audit of the baseline): where per-client credentials live before a secret store exists; whether the platform ever writes to ERPNext itself or human-attested posting remains the mechanism for the first customers; whether PostgreSQL 19 is a hard requirement for the first client; how the model-versus-database drift inventory is closed; which extraction and classification provider is intended; what the production queue is; how the composite foreign-key repairs are made.

---

## 10. Where the accepted decisions are recorded

| Decision | First recorded | Reconciled here |
| --- | --- | --- |
| ERPNext self-hosted, one Site per customer | Founder's plan Phase One (§5, §6); checklist FAD-01, FD-01 | Sections 3.1, 3.6 |
| ERPNext is the accounting system of record; platform is a control plane, not a ledger | Founder's plan (§3.2); checklist FAD-03 | Sections 3.2, 3.3 |
| No parallel ledger; drafts are preparation records | Founder's plan (§3.2); checklist FAD-03 | Sections 3.3, 3.4 |
| Posting attestation vs verification | Checklist Gate C, FAD-05 | Section 3.4 |
| Three agent populations and their boundaries | Founder's plan Phase One (§2); checklist §2.4, FAD-02 | Section 4 |
| Posting is a state of the journal entry, not of the prepared transaction | Migration `0025`; `docs/api-contracts.md` | Section 3.4 |
| Workflow contract and lifecycle | Founder's plan; `docs/service-delivery-blueprint.md` | Section 5 |
| Target deployment model | Checklist workstreams 4, 6, 21; `docs/deployment-config.md` | Section 6 |

This document was produced by the post-redesign documentation remediation of 2026-12-11. It changes documentation only. It is the tier-1 architecture authority; the Master Implementation Checklist remains the tier-2 status authority; nothing in either marks any workstream task complete.

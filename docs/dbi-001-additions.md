# DBI-001 documented additions

DBI-001 is the schema of record. Some columns exist in the code and not in the document.
Each is listed here with why it exists, per the decision of 9 December: keep working
safety rather than chase exact equality by removing it.

Total: 141 columns across 28 tables.

*(Annotation added 2026-12-11, post-redesign documentation remediation.)*

*This list is a historical record of the code-only columns as of its writing. One block is superseded: the `finance.account_code_mappings` rows below (client_id, currency, source_field, source_value, side, account_code, source_reference, created_by, created_at) describe the migration-0024 shape. Migration `0031_mapping_rules_v2` reshaped the table onto the approved composite key — `entity_id`, `transaction_type`, `proposed_account_code`, with `debit_account_code` / `credit_account_code`, a draft/approved/retired lifecycle, `created_by` NOT NULL, and a partial unique index over `draft` and `approved` only. The current shape is documented in `docs/data-dictionary.md` (`finance.account_code_mappings`); the rows below are kept unchanged as history. The document's scope is the platform's operational database — preparation and evidence records, never a ledger (see the scope notice in `docs/dbi-001.md`).*

*This file is regenerated in its additions-list part by `python3 backend/scripts/dbi_gap_diff.py`; the judgement-call and migration-note sections are maintained by hand.*

| Table | Column | Why it exists |
|---|---|---|
| audit.audit_events | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| audit.audit_events | summary | carries state or provenance the document does not name; kept because it is in use |
| core.agent_instances | created_at | carries state or provenance the document does not name; kept because it is in use |
| core.agent_instances | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.agent_instances | runtime_profile | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | role_version | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | reports_to_label | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | manager_role_id | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | coordinates_with | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | direct_reports | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | responsibilities | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | inputs | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | outputs | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | tools | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | authority | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | prohibitions | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | restrictions | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | escalation | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | kpis | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | priority | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | functional_independence | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | independent_oversight | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | source_document | provenance: the document a seeded role came from |
| core.agent_roles | source_section | provenance: the section a seeded role came from |
| core.agent_roles | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.agent_roles | position_id | carries state or provenance the document does not name; kept because it is in use |
| core.agent_versions | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.client_accounting_configurations | accounting_system | carries state or provenance the document does not name; kept because it is in use |
| core.client_accounting_configurations | external_entity_reference | carries state or provenance the document does not name; kept because it is in use |
| core.client_accounting_configurations | base_currency | carries state or provenance the document does not name; kept because it is in use |
| core.client_accounting_configurations | fiscal_year_start_month | carries state or provenance the document does not name; kept because it is in use |
| core.client_accounting_configurations | status | carries state or provenance the document does not name; kept because it is in use |
| core.client_accounting_configurations | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| core.client_accounting_configurations | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.client_entities | is_primary | carries state or provenance the document does not name; kept because it is in use |
| core.client_entities | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| core.client_entities | created_at | carries state or provenance the document does not name; kept because it is in use |
| core.client_entities | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.client_entities | fiscal_year_end | carries state or provenance the document does not name; kept because it is in use |
| core.clients | organization_id | carries state or provenance the document does not name; kept because it is in use |
| core.clients | organization_name | carries state or provenance the document does not name; kept because it is in use |
| core.clients | activated_at | carries state or provenance the document does not name; kept because it is in use |
| core.clients | source_reference | provenance: the document and section a seeded row came from |
| core.contracts | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| core.contracts | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.departments | description | free text carried by the seeded registry |
| core.departments | parent_department_id | carries state or provenance the document does not name; kept because it is in use |
| core.departments | head_agent_role_id | carries state or provenance the document does not name; kept because it is in use |
| core.departments | source_reference | provenance: the document and section a seeded row came from |
| core.departments | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.engagements | service_package_id | carries state or provenance the document does not name; kept because it is in use |
| core.engagements | name | carries state or provenance the document does not name; kept because it is in use |
| core.engagements | sla_definition | carries state or provenance the document does not name; kept because it is in use |
| core.engagements | service_limits | carries state or provenance the document does not name; kept because it is in use |
| core.engagements | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| core.engagements | created_at | carries state or provenance the document does not name; kept because it is in use |
| core.engagements | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.organizations | source_reference | provenance: the document and section a seeded row came from |
| core.service_packages | description | free text carried by the seeded registry |
| core.service_packages | created_at | carries state or provenance the document does not name; kept because it is in use |
| core.service_packages | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.service_scopes | scope_description | carries state or provenance the document does not name; kept because it is in use |
| core.service_scopes | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| core.service_scopes | created_at | carries state or provenance the document does not name; kept because it is in use |
| core.service_scopes | updated_at | change tracking; the API returns it and the audit trail uses it |
| identity.client_memberships | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| identity.client_memberships | updated_at | change tracking; the API returns it and the audit trail uses it |
| identity.users | password_hash | carries state or provenance the document does not name; kept because it is in use |
| identity.users | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| identity.users | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.approval_decisions | decided_by_label | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_decisions | evidence_reference | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_decisions | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.approval_decisions | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.approval_requests | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.approval_requests | activity | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | policy_id | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | target_type | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | target_id | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | amount | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | currency | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | beneficiary | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | evidence | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | requested_by_user_id | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | requesting_agent_role_id | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | execution_status | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | executed_at | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | created_at | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.outbox_events | last_error | carries state or provenance the document does not name; kept because it is in use |
| ops.outbox_events | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.task_dependencies | created_at | carries state or provenance the document does not name; kept because it is in use |
| ops.task_dependencies | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.task_events | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.task_events | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.tasks | workflow_run_id | links a task to the workflow run that produced it |
| ops.tasks | record_version | optimistic locking (TIS-001 Part 12.5); the engine refuses a stale write |
| ops.tasks | attempt_count | retry state; the retry policy counts attempts per step and per task |
| ops.tasks | failure_category | retry state; the failure category decides whether and how a step retries |
| ops.tasks | failure_reason | retry state; the last failure is shown in the task history |
| ops.tasks | next_attempt_at | retry state; the scheduled moment of the next attempt |
| ops.tasks | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.tasks | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.workflow_definitions | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.workflow_runs | input_data | workflow run input; the run needs it to resume after an interruption |
| ops.workflow_runs | locked_by | execution lease; one worker at a time may advance a run |
| ops.workflow_runs | lease_expires_at | execution lease; an expired lease marks the run interrupted |
| ops.workflow_runs | record_version | optimistic locking (TIS-001 Part 12.5); the engine refuses a stale write |
| ops.workflow_runs | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.workflow_runs | created_at | carries state or provenance the document does not name; kept because it is in use |
| ops.workflow_runs | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.workflow_steps | attempt_count | retry state; the retry policy counts attempts per step and per task |
| ops.workflow_steps | next_attempt_at | retry state; the scheduled moment of the next attempt |
| ops.workflow_steps | failure_category | retry state; the failure category decides whether and how a step retries |
| ops.workflow_steps | failure_reason | retry state; the last failure is shown in the task history |
| ops.workflow_steps | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.workflow_steps | created_at | carries state or provenance the document does not name; kept because it is in use |
| ops.workflow_steps | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.workflow_versions | approved_by_user_id | records who approved a workflow version |
| ops.workflow_versions | created_at | carries state or provenance the document does not name; kept because it is in use |
| ops.workflow_versions | updated_at | change tracking; the API returns it and the audit trail uses it |
| security.approval_policies | activity | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | preparing_agent | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | reviewing_agent | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | approval_authority | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | authority_level | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | source_reference | provenance: the document and section a seeded row came from |
| security.approval_policies | created_at | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | updated_at | change tracking; the API returns it and the audit trail uses it |
| security.permission_catalog | created_at | carries state or provenance the document does not name; kept because it is in use |
| security.permission_catalog | updated_at | change tracking; the API returns it and the audit trail uses it |
| finance.account_code_mappings | client_id | tenant the rule belongs to; NULL means every client |
| finance.account_code_mappings | currency | currency the rule applies to; NULL means every currency |
| finance.account_code_mappings | source_field | which field of the prepared transaction the rule is keyed on |
| finance.account_code_mappings | source_value | the value that field must hold |
| finance.account_code_mappings | side | which side of the entry the mapped account lands on (debit or credit) |
| finance.account_code_mappings | account_code | the account code the rule maps to; supplied as data, never by code |
| finance.account_code_mappings | source_reference | provenance: the document that states the rule, when there is one |
| finance.account_code_mappings | created_by | who recorded the rule |
| finance.account_code_mappings | created_at | when the rule was recorded |
| finance.transaction_staging | journal_draft_id | the entry a prepared transaction became, so a second promotion is refused |

## Judgement calls

- `core.contracts.contract_document_id` is `VARCHAR(300)` in the code where DBI-001 says UUID.
  There is no `docs.documents` table yet to point a foreign key at, and the column already
  carries external document references. It converts to UUID with a foreign key when
  `docs.documents` lands.
- `identity.users.is_founder` is gone: it is now a derived property of `user_type`
  (`user_type = 'founder'`), which is what DBI-001 names.

## Enum values

- Status columns are VARCHAR, as DBI-001 states, and each one carries a CHECK constraint naming
  its allowed values (migration 0018), so the database rejects a status the document does not
  list. `identity.users.user_type` is the exception: DBI-001 names the column but not its allowed
  values, so no CHECK is placed on it and the values it takes are an open question.

## Still pending

- **PostgreSQL 19.** DBI-001 Part 2.1 targets 19, and the implementation is tested on 16
  *(annotation 2026-12-11: this line previously read "tested and deployed on 16" — inaccurate, since nothing has been deployed; the suite and the local development stack run 16)*. `docker-compose.yml` is pinned to 16 for that reason, and CI runs `postgres:16`. The sandbox has
  PostgreSQL 14 and 16 and cannot install 19, so the suite runs on 16 with a plpgsql `uuidv7()` shim
  (`backend/app/core/uuidv7.py`); on 19 the shim is skipped and the native function is used. Nothing
  has been verified on 19, and the Docker image has not been run because Docker is unavailable in
  this environment. Closing this item needs a 19 server, the full suite and the migration chain run
  there, and the result recorded here.

## Migration 0026: core.support_requests

TIS-001 Part 8.4 lists support tickets as a portal function and Part 15.2 gives
the route `/client/support`, but no column list. DBI-001 does not carry the table.
The columns are: `id`, `client_id`, `subject`, `body`, `status` (open /
in_progress / resolved / closed, CHECK), `opened_by`, `opened_by_client_user`,
`client_note`, `internal_note`, `created_at`, `updated_at`. The split between the
two notes exists because Part 8.4 forbids showing a client internal discussion.
Row-level security is forced on the table and the runtime role holds the four
DML grants, same as every other tenant table.

## Migration 0027: monitoring.cost_records attribution

DBI-001 lists the cost table with nullable attribution columns. TIS-001 Part 16.2
requires cost to be attributable, so `client_id`, `agent_instance_id`,
`model_name`, `cost_category`, `provider`, `amount` and `currency` become NOT
NULL, and a CHECK keeps the amount from going negative. A run that used no tokens
records a zero amount, which is a fact about the run rather than a missing value.
The migration refuses to run if any existing row would be left unattributed,
because inventing an owner is worse than stopping.

## Migration 0028: core.agent_sessions and core.agent_session_turns

TIS-001 Part 11.5 allows agent conversation sessions "where multi-turn context is
necessary" and states what they are not the primary storage for: tasks, workflow
status, client accounting policies, approval decisions, financial transactions,
audit evidence. It gives no columns and DBI-001 does not carry the tables.

The columns are the minimum a multi-turn record needs. `agent_sessions`: `id`,
`client_id` (NULL means an internal session), `agent_role_id`, `agent_version_id`,
`agent_instance_id`, `task_id` and `workflow_run_id` (references only, for
tracing per Part 11.6), `status` (open / closed, CHECK, with `closed_at` tied to
it by a CHECK), `turn_count`, `opened_by`, `opened_at`, `closed_at`,
`created_at`, `updated_at`. `agent_session_turns`: `id`, `session_id`,
`sequence` (unique per session), `speaker` (agent / user / system / tool, CHECK),
`content`, `created_at`, `updated_at`.

The exclusion list is enforced by absence: there is no task status, approval
outcome, amount, currency, transaction or policy column, so a session cannot
become the place a decision lives. `tests/test_agent_sessions.py` asserts that
those names are not in the tables. Row-level security is forced on both tables;
the turn policy resolves the owner through its session rather than duplicating
the client id, and the runtime role holds the four DML grants on both.

Two things this record does not have, because no document sets them: a retention
period (Part 11.6 asks for "appropriate retention policies" without stating one)
and redaction rules for stored turn content. Both are open questions for the
founder, and until they are answered nothing deletes or redacts a turn.

## Migration 0029: a run belongs to a session, and a session states its cap

Two code-only columns, both because Part 11.5 lets a session hold multi-turn
context while naming no structure for it:

- `ops.agent_runs.session_id`, nullable, foreign key to `core.agent_sessions`.
  A run belongs to a conversation only when one is named; most runs belong to
  none.
- `core.agent_sessions.context_turn_limit`, integer NOT NULL default 20, CHECK
  `>= 0`. It is how many of the session's most recent turns a run reads back.

The cap is a column rather than a constant so the bound is visible on the record:
a reader can see what the runtime was allowed to read instead of trusting a
number in code, and the run's `input_summary` records how many turns were used,
how many the session held and what the limit was. A turn outside the window is
not deleted; it is simply not carried into that run, and a truncated read says so
in the prompt ("last 3 of 7 turns") rather than looking like the whole
conversation.

Retention and redaction are still unset (see the 0028 entry). Resumption reads
turns; it deletes and rewrites nothing.

## Migration 0030: the consumer's ledger

`ops.consumed_events`: `event_id` (primary key, the outbox event id), `event_type`,
`aggregate_type`, `aggregate_id` (indexed, for tracing), `handler`, `outcome`
(CHECK `processed` / `ignored`), `consumed_at`. The app role holds SELECT and
INSERT; there is no UPDATE or DELETE grant, so a claim cannot be rewritten.

The primary key is what makes delivery idempotent: the second delivery of an
event cannot insert its claim, so it does nothing. No payload is stored. This is
a ledger of work done, not a second copy of the event, which keeps it from
becoming a place business data accumulates outside the tables that own it.

`outcome` records what the consumer did with an event it claimed: `processed`
means the run it named was advanced, `ignored` means the event concerned no
workflow run. Both are claims; an event that fails to process is not claimed at
all, so a redelivery is still processed once.

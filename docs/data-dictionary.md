# Data dictionary

Generated from the SQLAlchemy models in `backend/app/modules/*/models.py`, which are the
same metadata Alembic migrates. Regenerate with
`python3 scripts/generate_data_dictionary.py` from `backend/`.

Where the API and the database use different names, the difference is recorded in the
Notes column and in `docs/api-contracts.md`. The reporting pair is the only such case today:
the columns keep the build pack's names and the API speaks `review_status` and
`publication_status`, translated in exactly one place (`ReportingRunOut`). Neither
name means the report reached the client: sending it is not built.

Tables: 59.

*(Maintained note, added 2026-12-11 — the generator does not know this, and the note must be restored by hand after any regeneration.)*

- **Scope:** this dictionary maps the platform's own operational records — preparation, staging, evidence, approval, workflow and audit records. It is not an accounting dictionary: each customer's books live in that customer's ERPNext Site and database, and no table here is a ledger or a balance authority (`docs/architecture/master-architecture-blueprint.md`, section 3). A `journal_status` of `posted` with an `external_posting_id` is a recorded human attestation to a posting performed in the accounting system, never a platform-side posting.
- **Coverage:** the file is generated from `backend/app/modules/*/models.py` only, so it maps the modelled tables, not the whole migrated database (tables created by migrations without a module model — several `ops`, `monitoring`, `integrations` and `knowledge` tables — are absent; the drift is inventoried by `backend/scripts/schema_drift.py` and summarized in the database and integrations audit of the baseline). Sections headed `None.` are tables whose model declares no schema; they live in the database's default `public` schema.

## core.organizations

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| name | STRING(200) | no |  |  |
| legal_name | STRING(300) | yes |  |  |
| base_currency | STRING(3) | yes |  |  |
| timezone | STRING(64) | yes |  |  |
| status | ENUM(48) | no |  |  |
| source_reference | STRING(200) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.service_catalog

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| service_code | STRING(50) | no |  |  |
| service_name | STRING(150) | no |  |  |
| service_category | STRING(100) | no |  |  |
| description | TEXT | yes |  |  |
| status | STRING(20) | no |  |  |
| id | UUID | no | PK |  |

## core.service_packages

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| package_code | STRING(60) | yes |  |  |
| package_name | STRING(200) | yes |  |  |
| description | TEXT | yes |  |  |
| market | STRING(30) | yes |  |  |
| currency | STRING(3) | yes |  |  |
| included_transactions | INTEGER | yes |  |  |
| included_bank_accounts | INTEGER | yes |  |  |
| package_configuration | JSONB | yes |  |  |
| starting_price | NUMERIC(18) | yes |  |  |
| status | STRING(32) | no |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## docs.document_extractions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes |  |  |
| document_id | UUID | yes |  |  |
| agent_run_id | UUID | yes |  |  |
| extraction_model | STRING(100) | yes |  |  |
| extracted_fields | JSONB | yes |  |  |
| confidence_summary | JSONB | yes |  |  |
| validation_status | STRING(30) | yes |  |  |
| created_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |

## docs.document_versions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes |  |  |
| document_id | UUID | yes |  |  |
| version_number | INTEGER | yes |  |  |
| storage_key | TEXT | yes |  |  |
| checksum_sha256 | STRING(64) | yes |  |  |
| created_at | DATETIME | yes |  |  |
| created_by | UUID | yes |  |  |
| id | UUID | no | PK |  |

## finance.account_code_mappings

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | no |  |  |
| entity_id | UUID | no |  |  |
| transaction_type | STRING(50) | no |  |  |
| proposed_account_code | STRING(50) | no |  |  |
| currency_code | CHAR(3) | yes |  |  |
| debit_account_code | STRING(50) | no |  |  |
| credit_account_code | STRING(50) | no |  |  |
| status | STRING(20) | no |  |  |
| source_reference | STRING(200) | yes |  |  |
| created_by | UUID | no |  |  |
| created_at | DATETIME | no |  |  |
| approved_by | UUID | yes |  |  |
| approved_at | DATETIME | yes |  |  |
| retired_by | UUID | yes |  |  |
| retired_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |

## finance.client_accounts

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | no |  |  |
| entity_id | UUID | yes |  |  |
| account_code | STRING(50) | no |  |  |
| account_name | STRING(200) | yes |  |  |
| source_reference | STRING(200) | yes |  |  |
| created_by | UUID | no |  |  |
| created_at | DATETIME | no |  |  |
| id | UUID | no | PK |  |

## finance.closing_periods

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes |  |  |
| entity_id | UUID | yes |  |  |
| accounting_period | DATE | yes |  |  |
| closing_type | STRING(20) | yes |  |  |
| checklist_status | STRING(30) | yes |  |  |
| unresolved_exceptions | INTEGER | yes |  |  |
| qa_status | STRING(30) | yes |  |  |
| approval_status | STRING(30) | yes |  |  |
| completed_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |

## finance.journal_draft_lines

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes |  |  |
| journal_draft_id | UUID | yes |  |  |
| line_number | INTEGER | yes |  |  |
| account_code | STRING(100) | yes |  |  |
| description | TEXT | yes |  |  |
| debit_amount | NUMERIC(20) | yes |  |  |
| credit_amount | NUMERIC(20) | yes |  |  |
| currency | CHAR(3) | yes |  |  |
| cost_center | STRING(100) | yes |  |  |
| project_code | STRING(100) | yes |  |  |
| source_reference | UUID | yes |  |  |
| id | UUID | no | PK |  |

## finance.journal_drafts

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes |  |  |
| entity_id | UUID | yes |  |  |
| engagement_id | UUID | yes |  |  |
| task_id | UUID | yes |  |  |
| journal_reference | STRING(100) | yes |  |  |
| journal_date | DATE | yes |  |  |
| accounting_period | DATE | yes |  |  |
| description | TEXT | yes |  |  |
| currency | CHAR(3) | yes |  |  |
| total_debits | NUMERIC(20) | yes |  |  |
| total_credits | NUMERIC(20) | yes |  |  |
| journal_status | STRING(30) | yes |  |  |
| approval_request_id | UUID | yes |  |  |
| external_posting_id | STRING(200) | yes |  |  |
| created_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |

## finance.reconciliation_items

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes |  |  |
| reconciliation_run_id | UUID | yes |  |  |
| source_transaction_reference | STRING(200) | yes |  |  |
| ledger_transaction_reference | STRING(200) | yes |  |  |
| amount | NUMERIC(20) | yes |  |  |
| match_status | STRING(30) | yes |  |  |
| match_reason | TEXT | yes |  |  |
| evidence_reference | UUID | yes |  |  |
| id | UUID | no | PK |  |

## finance.reconciliation_runs

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes |  |  |
| entity_id | UUID | yes |  |  |
| task_id | UUID | yes |  |  |
| reconciliation_type | STRING(50) | yes |  |  |
| account_reference | STRING(150) | yes |  |  |
| period_start | DATE | yes |  |  |
| period_end | DATE | yes |  |  |
| source_balance | NUMERIC(20) | yes |  |  |
| book_balance | NUMERIC(20) | yes |  |  |
| difference | NUMERIC(20) | yes |  |  |
| currency | CHAR(3) | yes |  |  |
| status | STRING(30) | yes |  |  |
| completed_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |

## finance.reporting_runs

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes |  |  |
| entity_id | UUID | yes |  |  |
| reporting_period | DATE | yes |  |  |
| report_type | STRING(100) | yes |  |  |
| reporting_currency | CHAR(3) | yes |  |  |
| source_closing_period_id | UUID | yes |  |  |
| calculation_data | JSONB | yes |  |  |
| validation_status | STRING(30) | yes |  | review state; exposed by the API as `review_status` (Founder decision, 2026-12-09) |
| release_status | STRING(30) | yes |  | publication state; exposed by the API as `publication_status` (Founder decision, 2026-12-09) |
| document_id | UUID | yes |  |  |
| created_at | DATETIME | yes |  |  |
| released_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |

## finance.transaction_staging

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes |  |  |
| entity_id | UUID | yes |  |  |
| engagement_id | UUID | yes |  |  |
| task_id | UUID | yes |  |  |
| document_id | UUID | yes |  |  |
| extraction_id | UUID | yes |  |  |
| transaction_type | STRING(50) | yes |  |  |
| transaction_date | DATE | yes |  |  |
| accounting_period | DATE | yes |  |  |
| reference_number | STRING(150) | yes |  |  |
| description | TEXT | yes |  |  |
| amount | NUMERIC(20) | yes |  |  |
| currency | CHAR(3) | yes |  |  |
| proposed_account_code | STRING(100) | yes |  |  |
| proposed_account_source | STRING(100) | yes |  |  |
| proposed_account_confidence | NUMERIC(5) | yes |  |  |
| proposed_account_evidence | JSONB | yes |  |  |
| external_account_code | STRING(100) | yes |  |  |
| external_account_code_source | STRING(200) | yes |  |  |
| requires_distribution | BOOLEAN | no |  |  |
| transaction_status | STRING(30) | no |  | the founder's state machine (migration 0025): staged, mapping_required, ready_for_promotion, promoted, rejected, cancelled; no reference document states these values, and 'posted' is not one of them |
| external_system_id | STRING(200) | yes |  |  |
| journal_draft_id | UUID | yes |  | the entry a prepared transaction became; a second promotion is refused |
| created_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |

## ops.exceptions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| scope_type | STRING(20) | yes |  |  |
| client_id | UUID | yes |  |  |
| task_id | UUID | yes |  |  |
| exception_code | STRING(100) | yes |  |  |
| category | STRING(50) | yes |  |  |
| severity | STRING(10) | yes |  |  |
| description | TEXT | yes |  |  |
| financial_impact | NUMERIC(20) | yes |  |  |
| currency | CHAR(3) | yes |  |  |
| assigned_agent_role_id | UUID | yes |  |  |
| status | STRING(30) | yes |  |  |
| resolution | TEXT | yes |  |  |
| resolved_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |

## None.roles

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| code | STRING(64) | no |  |  |
| name | STRING(200) | no |  |  |
| description | STRING(500) | yes |  |  |
| is_system | BOOLEAN | no |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## security.approval_policies

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| activity | STRING(200) | no |  |  |
| preparing_agent | STRING(200) | no |  |  |
| reviewing_agent | STRING(200) | no |  |  |
| approval_authority | STRING(200) | no |  |  |
| approval_type | ENUM(48) | yes |  |  |
| authority_level | ENUM(48) | yes |  |  |
| source_reference | STRING(200) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## security.permission_catalog

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| permission_code | STRING(150) | no |  |  |
| resource | STRING(64) | no |  |  |
| action | STRING(50) | no |  |  |
| description | STRING(500) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.clients

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| organization_id | UUID | no | FK |  |
| client_code | STRING(32) | no |  |  |
| legal_name | STRING(300) | no |  |  |
| organization_name | STRING(200) | yes |  |  |
| status | ENUM(48) | no |  |  |
| country_code | STRING(2) | yes |  |  |
| preferred_language | STRING(32) | yes |  |  |
| reporting_currency | STRING(3) | yes |  |  |
| timezone | STRING(64) | yes |  |  |
| activated_at | DATE | yes |  |  |
| source_reference | STRING(200) | yes |  |  |
| data_classification | STRING(32) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.departments

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| organization_id | UUID | no | FK |  |
| department_code | STRING(16) | no |  |  |
| department_name | STRING(200) | no |  |  |
| description | TEXT | yes |  |  |
| parent_department_id | UUID | yes | FK |  |
| head_agent_code | STRING(16) | yes | FK |  |
| head_agent_role_id | UUID | yes | FK |  |
| status | ENUM(48) | no |  |  |
| source_reference | STRING(200) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.package_prices

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| package_id | UUID | no | FK |  |
| country_code | STRING(2) | yes |  |  |
| currency | STRING(3) | no |  |  |
| minimum_monthly_fee | NUMERIC(18) | no |  |  |
| maximum_monthly_fee | NUMERIC(18) | no |  |  |
| effective_from | DATE | no |  |  |
| effective_until | DATE | yes |  |  |
| status | STRING(20) | no |  |  |
| id | UUID | no | PK |  |

## core.package_services

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| package_id | UUID | no | FK |  |
| service_id | UUID | no | FK |  |
| included | BOOLEAN | no |  |  |
| configuration | JSONB | no |  |  |
| id | UUID | no | PK |  |

## None.role_permissions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| role_id | UUID | no | PK |  |
| permission_id | UUID | no | PK |  |

## audit.audit_events

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| tenant_id | UUID | yes | FK |  |
| scope_type | STRING(20) | yes |  |  |
| client_id | UUID | yes |  |  |
| actor_type | STRING(30) | no |  |  |
| actor_id | UUID | yes |  |  |
| event_type | STRING(120) | no |  |  |
| entity_type | STRING(120) | no |  |  |
| entity_id | STRING(120) | yes |  |  |
| summary | TEXT | yes |  |  |
| event_payload | JSONB | yes |  |  |
| correlation_id | UUID | yes |  |  |
| occurred_at | DATETIME | no |  |  |
| id | UUID | no | PK |  |

## None.client_contacts

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | no | FK |  |
| full_name | STRING(200) | no |  |  |
| email | STRING(320) | yes |  |  |
| phone | STRING(40) | yes |  |  |
| role_title | STRING(200) | yes |  |  |
| is_authorized_signatory | BOOLEAN | no |  |  |
| is_primary | BOOLEAN | no |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | no | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## None.client_readiness_checks

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | no | FK |  |
| check_type | ENUM(48) | no |  |  |
| status | ENUM(48) | no |  |  |
| evidence_reference | STRING(300) | yes |  |  |
| notes | TEXT | yes |  |  |
| completed_at | DATE | yes |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | no | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.client_accounting_configurations

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | no | FK |  |
| accounting_system | STRING(120) | yes |  |  |
| external_entity_reference | STRING(200) | yes |  |  |
| base_currency | STRING(3) | yes |  |  |
| fiscal_year_start_month | INTEGER | yes |  |  |
| status | STRING(32) | no |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | no | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.client_entities

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | no | FK |  |
| legal_name | STRING(300) | no |  |  |
| registration_number | STRING(120) | yes |  |  |
| country_code | STRING(2) | yes |  |  |
| functional_currency | STRING(3) | yes |  |  |
| accounting_framework | STRING(64) | yes |  |  |
| fiscal_year_end | DATE | yes |  |  |
| status | STRING(32) | no |  |  |
| is_primary | BOOLEAN | no |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | no | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.contracts

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | no | FK |  |
| contract_number | STRING(120) | yes |  |  |
| contract_status | STRING(32) | yes |  |  |
| signed_date | DATE | yes |  |  |
| start_date | DATE | yes |  |  |
| end_date | DATE | yes |  |  |
| contract_document_id | STRING(300) | yes |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | no | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## docs.documents

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes | FK |  |
| entity_id | UUID | yes |  |  |
| document_code | STRING(100) | yes |  |  |
| document_type | STRING(100) | yes |  |  |
| file_name | STRING(255) | yes |  |  |
| mime_type | STRING(100) | yes |  |  |
| file_size | BIGINTEGER | yes |  |  |
| storage_key | TEXT | yes |  |  |
| checksum_sha256 | STRING(64) | yes |  |  |
| classification | STRING(50) | yes |  |  |
| processing_status | STRING(30) | yes |  |  |
| received_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |

## identity.users

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| email | STRING(320) | no |  |  |
| display_name | STRING(200) | no |  |  |
| password_hash | STRING(255) | yes |  |  |
| external_subject | STRING(255) | no |  |  |
| user_type | STRING(30) | no |  |  |
| identity_provider | STRING(100) | no |  |  |
| status | ENUM(48) | no |  |  |
| tenant_id | UUID | yes | FK |  |
| last_login_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## None.positions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| department_id | UUID | no | FK |  |
| code | STRING(16) | no |  |  |
| title | STRING(200) | no |  |  |
| is_department_head | BOOLEAN | no |  |  |
| status | ENUM(48) | no |  |  |
| source_reference | STRING(200) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## None.access_logs

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| user_id | UUID | yes | FK |  |
| tenant_id | UUID | yes | FK |  |
| method | STRING(10) | no |  |  |
| path | STRING(500) | no |  |  |
| status_code | INTEGER | no |  |  |
| outcome | STRING(32) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.agent_roles

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| agent_code | STRING(16) | no |  |  |
| agent_name | STRING(200) | no |  |  |
| department_id | UUID | no | FK |  |
| position_id | UUID | yes | FK |  |
| job_title | STRING(200) | no |  |  |
| role_version | STRING(32) | no |  |  |
| role_status | ENUM(48) | yes |  |  |
| manager_agent_code | STRING(32) | yes |  |  |
| reports_to_label | STRING(200) | yes |  |  |
| manager_role_id | UUID | yes | FK |  |
| coordinates_with | STRING(200) | yes |  |  |
| direct_reports | TEXT | yes |  |  |
| mission | TEXT | yes |  |  |
| responsibilities | JSONB | yes |  |  |
| inputs | JSONB | yes |  |  |
| outputs | JSONB | yes |  |  |
| tools | JSONB | yes |  |  |
| authority | TEXT | yes |  |  |
| prohibitions | TEXT | yes |  |  |
| restrictions | TEXT | yes |  |  |
| escalation | TEXT | yes |  |  |
| kpis | JSONB | yes |  |  |
| priority | STRING(64) | yes |  |  |
| functional_independence | TEXT | yes |  |  |
| independent_oversight | TEXT | yes |  |  |
| source_document | STRING(200) | yes |  |  |
| source_section | STRING(200) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.engagements

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | no | FK |  |
| engagement_code | STRING(32) | yes |  |  |
| contract_id | UUID | yes | FK |  |
| service_package_id | UUID | yes | FK |  |
| name | STRING(200) | no |  |  |
| status | STRING(32) | no |  |  |
| start_date | DATE | yes |  |  |
| end_date | DATE | yes |  |  |
| sla_definition | JSONB | yes |  |  |
| service_limits | JSONB | yes |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | no | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## identity.client_memberships

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | no | FK |  |
| user_id | UUID | no | FK |  |
| status | ENUM(48) | no |  |  |
| client_role | STRING(64) | yes |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | no | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## security.system_controls

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| control_code | STRING(60) | no | PK |  |
| engaged | BOOLEAN | no |  |  |
| reason | TEXT | yes |  |  |
| engaged_by | UUID | yes | FK |  |
| engaged_at | DATETIME | yes |  |  |
| released_by | UUID | yes | FK |  |
| released_at | DATETIME | yes |  |  |
| updated_at | DATETIME | no |  |  |

## None.user_roles

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| user_id | UUID | no | PK |  |
| role_id | UUID | no | PK |  |

## None.user_sessions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| tenant_id | UUID | yes | FK |  |
| user_id | UUID | no | FK |  |
| token_id | STRING(64) | no |  |  |
| issued_at | DATETIME | no |  |  |
| expires_at | DATETIME | no |  |  |
| revoked_at | DATETIME | yes |  |  |
| revoked_reason | STRING(200) | yes |  |  |
| ip_address | STRING(64) | yes |  |  |
| user_agent | STRING(400) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## None.agent_permissions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| agent_role_id | UUID | no | FK |  |
| permission_code | STRING(120) | no |  |  |
| client_scope | UUID | yes | FK |  |
| engagement_scope | UUID | yes |  |  |
| data_classification | STRING(64) | yes |  |  |
| requires_approval | BOOLEAN | no |  |  |
| approval_type | ENUM(48) | yes |  |  |
| granted_by_user_id | UUID | yes | FK |  |
| approval_request_id | UUID | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## None.agent_prompts

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| agent_role_id | UUID | no | FK |  |
| version_label | STRING(32) | no |  |  |
| body | TEXT | no |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## None.agent_tool_profiles

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| agent_role_id | UUID | no | FK |  |
| name | STRING(200) | no |  |  |
| tools | JSONB | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.agent_versions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| agent_role_id | UUID | no | FK |  |
| version_number | INTEGER | no |  |  |
| system_prompt | TEXT | yes |  |  |
| input_schema | JSONB | yes |  |  |
| output_schema | JSONB | yes |  |  |
| configuration | JSONB | yes |  |  |
| status | STRING(30) | yes |  |  |
| approved_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.service_scopes

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | no | FK |  |
| engagement_id | UUID | yes | FK |  |
| service_code | STRING(64) | yes |  |  |
| transaction_limit | INTEGER | yes |  |  |
| bank_account_limit | INTEGER | yes |  |  |
| delivery_frequency | STRING(64) | yes |  |  |
| sla_configuration | JSONB | yes |  |  |
| scope_description | TEXT | yes |  |  |
| status | STRING(32) | no |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | no | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## ops.approval_requests

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| tenant_id | UUID | yes | FK |  |
| activity | STRING(200) | no |  |  |
| policy_id | UUID | yes | FK |  |
| approval_type | ENUM(48) | no |  |  |
| requested_action | STRING(200) | no |  |  |
| target_type | STRING(120) | no |  |  |
| target_id | STRING(120) | no |  |  |
| amount | NUMERIC(20) | yes |  |  |
| currency | STRING(3) | yes |  |  |
| beneficiary | STRING(300) | yes |  |  |
| risk_level | STRING(64) | yes |  |  |
| evidence | JSONB | yes |  |  |
| status | ENUM(48) | no |  |  |
| approver_type | STRING(200) | yes |  |  |
| requested_by_user_id | UUID | yes | FK |  |
| requesting_agent_role_id | UUID | yes | FK |  |
| payload_hash | STRING(64) | no |  |  |
| expires_at | DATETIME | yes |  |  |
| resolved_at | DATETIME | yes |  |  |
| execution_status | ENUM(48) | no |  |  |
| executed_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## ops.workflow_definitions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| workflow_code | STRING(32) | no |  |  |
| workflow_name | STRING(200) | no |  |  |
| owner_agent_role_id | UUID | yes | FK |  |
| description | TEXT | yes |  |  |
| status | ENUM(48) | no |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## None.reporting_relationships

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| subordinate_role_id | UUID | no | FK |  |
| manager_role_id | UUID | yes | FK |  |
| manager_label | STRING(200) | yes |  |  |
| relationship_type | ENUM(48) | no |  |  |
| valid_from | DATETIME | yes |  |  |
| valid_until | DATETIME | yes |  |  |
| source_reference | STRING(200) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.agent_instances

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| agent_role_id | UUID | no | FK |  |
| agent_version_id | UUID | yes | FK |  |
| client_id | UUID | yes | FK |  |
| instance_name | STRING(200) | no |  |  |
| runtime_profile | JSONB | yes |  |  |
| status | ENUM(48) | no |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## ops.approval_decisions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| tenant_id | UUID | yes | FK |  |
| approval_request_id | UUID | no | FK |  |
| decision | ENUM(48) | no |  |  |
| approver_user_id | UUID | yes | FK |  |
| decided_by_label | STRING(200) | yes |  |  |
| decision_reason | TEXT | yes |  |  |
| evidence_reference | STRING(300) | yes |  |  |
| authenticated_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## ops.workflow_versions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| workflow_definition_id | UUID | no | FK |  |
| version_number | INTEGER | no |  |  |
| definition | JSONB | no |  |  |
| input_schema | JSONB | yes |  |  |
| output_schema | JSONB | yes |  |  |
| approval_status | STRING(30) | no |  |  |
| approved_at | DATETIME | yes |  |  |
| approved_by_user_id | UUID | yes | FK |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.agent_sessions

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes | FK |  |
| agent_role_id | UUID | no | FK |  |
| agent_version_id | UUID | yes | FK |  |
| agent_instance_id | UUID | yes | FK |  |
| task_id | UUID | yes |  |  |
| workflow_run_id | UUID | yes |  |  |
| status | STRING(20) | no |  |  |
| context_turn_limit | INTEGER | no |  |  |
| turn_count | INTEGER | no |  |  |
| opened_by | UUID | yes |  |  |
| opened_at | DATETIME | no |  |  |
| closed_at | DATETIME | yes |  |  |
| content_purged_at | DATETIME | yes |  |  |
| metadata_expires_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## ops.workflow_runs

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| workflow_version_id | UUID | no | FK |  |
| client_id | UUID | yes | FK |  |
| engagement_id | UUID | yes |  |  |
| status | ENUM(48) | no |  |  |
| started_at | DATETIME | yes |  |  |
| completed_at | DATETIME | yes |  |  |
| correlation_id | UUID | no |  |  |
| input_data | JSONB | yes |  |  |
| locked_by | STRING(120) | yes |  |  |
| lease_expires_at | DATETIME | yes |  |  |
| record_version | INTEGER | no |  |  |
| failure_reason | TEXT | yes |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | yes | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## core.agent_session_metadata

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| session_id | UUID | no | PK |  |
| client_id | UUID | yes |  |  |
| agent_role_id | UUID | yes |  |  |
| agent_version_id | UUID | yes |  |  |
| agent_instance_id | UUID | yes |  |  |
| model | STRING(100) | yes |  |  |
| task_id | UUID | yes |  |  |
| workflow_run_id | UUID | yes |  |  |
| started_at | DATETIME | yes |  |  |
| ended_at | DATETIME | yes |  |  |
| execution_status | STRING(30) | yes |  |  |
| prompt_tokens | INTEGER | yes |  |  |
| completion_tokens | INTEGER | yes |  |  |
| total_tokens | INTEGER | yes |  |  |
| cost_amount | NUMERIC(14) | yes |  |  |
| cost_currency | CHAR(3) | yes |  |  |
| tool_calls | JSONB | no |  |  |
| content_purged_at | DATETIME | yes |  |  |
| expires_at | DATETIME | no |  |  |
| created_at | DATETIME | no |  |  |

## core.agent_session_turns

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| session_id | UUID | no | FK |  |
| sequence | INTEGER | no |  |  |
| speaker | STRING(20) | no |  |  |
| content | TEXT | yes |  |  |
| content_ref | TEXT | yes |  |  |
| tool_name | STRING(100) | yes |  |  |
| outcome_summary | STRING(200) | yes |  |  |
| error_code | STRING(50) | yes |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## ops.tasks

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| client_id | UUID | yes | FK |  |
| engagement_id | UUID | yes |  |  |
| workflow_run_id | UUID | yes | FK |  |
| task_code | STRING(64) | no |  |  |
| task_type | STRING(64) | no |  |  |
| title | STRING(300) | no |  |  |
| description | TEXT | yes |  |  |
| assigned_agent_instance_id | UUID | yes | FK |  |
| supervising_agent_role_id | UUID | yes | FK |  |
| priority | ENUM(48) | no |  |  |
| status | ENUM(48) | no |  |  |
| due_at | DATETIME | yes |  |  |
| completed_at | DATETIME | yes |  |  |
| scope_type | STRING(20) | yes |  |  |
| started_at | DATETIME | yes |  |  |
| idempotency_key | STRING(200) | yes |  |  |
| record_version | INTEGER | no |  |  |
| attempt_count | INTEGER | no |  |  |
| failure_category | STRING(48) | yes |  |  |
| failure_reason | TEXT | yes |  |  |
| next_attempt_at | DATETIME | yes |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | yes | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## ops.task_dependencies

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| task_id | UUID | no | FK |  |
| depends_on_task_id | UUID | no | FK |  |
| dependency_type | ENUM(48) | no |  |  |
| status | STRING(32) | no |  |  |
| id | UUID | no | PK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## ops.task_events

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| task_id | UUID | no | FK |  |
| event_type | STRING(64) | no |  |  |
| previous_status | STRING(32) | yes |  |  |
| new_status | STRING(32) | yes |  |  |
| actor_type | STRING(32) | no |  |  |
| actor_id | STRING(64) | yes |  |  |
| event_data | JSONB | yes |  |  |
| client_id | UUID | yes |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | yes | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## ops.task_handoffs

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| task_id | UUID | no | FK |  |
| from_agent_role_id | UUID | yes | FK |  |
| to_agent_role_id | UUID | yes | FK |  |
| reason | TEXT | yes |  |  |
| status | STRING(32) | no |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | yes | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |

## ops.workflow_steps

| Column | Type | Null | Key | Notes |
|---|---|---|---|---|
| workflow_run_id | UUID | no | FK |  |
| step_code | STRING(64) | no |  |  |
| client_id | UUID | yes |  |  |
| assigned_agent_instance_id | UUID | yes |  |  |
| assigned_agent_role_id | UUID | yes | FK |  |
| task_id | UUID | yes | FK |  |
| sequence_number | INTEGER | no |  |  |
| status | ENUM(48) | no |  |  |
| result | JSONB | yes |  |  |
| started_at | DATETIME | yes |  |  |
| completed_at | DATETIME | yes |  |  |
| attempt_count | INTEGER | no |  |  |
| next_attempt_at | DATETIME | yes |  |  |
| failure_category | STRING(48) | yes |  |  |
| failure_reason | TEXT | yes |  |  |
| id | UUID | no | PK |  |
| tenant_id | UUID | yes | FK |  |
| created_at | DATETIME | no |  |  |
| updated_at | DATETIME | no |  |  |


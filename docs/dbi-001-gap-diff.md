# DBI-001 gap diff (column level)

Source: DBI-001 Database Implementation Blueprint v1.0.
Current side: `main` after the schema move, the missing tables and columns, the two field-list
tables, ops.agent_runs and the Part 16 CHECK constraints.

- conforming: 22
- present, columns differ: 29
- missing table: 0

Extra columns the document does not name are deliberate and listed with their reason in
`dbi-001-additions.md`, together with the rename candidates.

## Missing tables

| Table | Columns in DBI-001 |
|---|---|
| none | - |

## Present, columns differ

| Table | Missing in code | Extra in code |
|---|---|---|
| core.organizations | - | source_reference |
| core.departments | - | description, head_agent_role_id, parent_department_id, source_reference, updated_at |
| identity.users | - | full_name, is_founder, password_hash, tenant_id, updated_at |
| identity.client_memberships | - | tenant_id, updated_at |
| core.clients | - | activated_at, organization_id, organization_name, source_reference |
| core.client_entities | - | created_at, fiscal_year_end, is_primary, reporting_framework, tenant_id, updated_at |
| core.contracts | - | document_reference, effective_from, effective_to, reference, signed_on, status, tenant_id, updated_at |
| core.service_packages | - | code, created_at, description, name, updated_at |
| core.engagements | - | created_at, name, package_id, service_limits, sla_definition, tenant_id, updated_at |
| core.service_scopes | - | created_at, scope_description, tenant_id, updated_at |
| core.client_accounting_configurations | - | accounting_system, base_currency, external_entity_reference, fiscal_year_start_month, status, tenant_id, updated_at |
| core.agent_roles | - | authority, coordinates_with, direct_reports, escalation, functional_independence, independent_oversight, inputs, kpis, manager_role_id, outputs, position_id, priority, prohibitions, reports_to_code, reports_to_label, responsibilities, restrictions, role_version, source_document, source_section, status, tools, updated_at |
| core.agent_versions | - | approval_status, updated_at |
| core.agent_instances | - | created_at, runtime_profile, updated_at |
| security.permission_catalog | - | action_category, code, created_at, updated_at |
| security.approval_policies | - | activity, approval_authority, authority_level, created_at, preparing_agent, reviewing_agent, source_reference, updated_at |
| ops.tasks | - | attempt_count, failure_category, failure_reason, next_attempt_at, record_version, tenant_id, updated_at, workflow_run_id |
| ops.task_events | - | tenant_id, updated_at |
| ops.task_dependencies | - | created_at, updated_at |
| ops.workflow_definitions | - | updated_at |
| ops.workflow_versions | - | approved_by_user_id, created_at, updated_at |
| ops.workflow_runs | - | created_at, input_data, lease_expires_at, locked_by, record_version, tenant_id, updated_at |
| ops.workflow_steps | - | attempt_count, created_at, failure_category, failure_reason, next_attempt_at, tenant_id, updated_at |
| ops.outbox_events | - | last_error, updated_at |
| docs.documents | checksum_sha256 | - |
| docs.document_versions | checksum_sha256 | - |
| ops.approval_requests | - | activity, amount, beneficiary, created_at, currency, decided_at, evidence, executed_at, execution_status, policy_id, proposed_action, requested_by_user_id, requesting_agent_role_id, required_decider, risk_classification, target_id, target_type, tenant_id, updated_at |
| ops.approval_decisions | - | decided_at, decided_by_label, decided_by_user_id, evidence_reference, rationale, tenant_id, updated_at |
| audit.audit_events | - | actor_agent_role_id, actor_user_id, created_at, payload, summary, tenant_id, updated_at |

## Conforming

- core.agent_evaluations
- security.agent_tool_grants
- ops.idempotency_records
- docs.document_extractions
- knowledge.knowledge_documents
- knowledge.knowledge_versions
- finance.transaction_staging
- finance.journal_drafts
- finance.journal_draft_lines
- finance.reconciliation_runs
- finance.reconciliation_items
- finance.closing_periods
- finance.reporting_runs
- ops.exceptions
- ops.exception_events
- integrations.integration_connections
- integrations.external_object_mappings
- audit.tool_execution_logs
- monitoring.usage_records
- monitoring.cost_records
- monitoring.system_health_events
- ops.agent_runs

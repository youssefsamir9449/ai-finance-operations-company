# DBI-001 gap diff (column level)

Source: DBI-001 Database Implementation Blueprint v1.0 (`docs/dbi-001.md`; column
extraction in `docs/dbi-001-spec.json`). Current side: a database built by
`alembic upgrade head` on `main`, read from the live catalogue.
Regenerate with `python3 backend/scripts/dbi_gap_diff.py`.

*(Snapshot annotation, added 2026-12-11: the committed artifact below was generated at an earlier head — it predates migration `0031_mapping_rules_v2` (the mapping reshape and `finance.client_accounts`) and the later revisions through `0038_agent_instance_tenant`, so its conforming/differing figures and several "columns differ" rows are a historical snapshot, not a description of the current tree. Regenerating requires a throwaway PostgreSQL via `pgserver` and the backend dependencies, which the documentation-only remediation did not install; the current figures come from that command, not from this file. The modelled-tables view that regenerates without a database is `docs/data-dictionary.md`.)*

- conforming: 24
- present, columns differ: 27
- missing table: 0

Extra columns the document does not name are deliberate and listed with their reason in
`dbi-001-additions.md`.

## Missing tables

| Table | Columns in DBI-001 |
|---|---|
| none | - |

## Present, columns differ

| Table | Missing in code | Extra in code |
|---|---|---|
| audit.audit_events | - | tenant_id, summary |
| core.agent_instances | - | created_at, updated_at, runtime_profile |
| core.agent_roles | - | role_version, reports_to_label, manager_role_id, coordinates_with, direct_reports, responsibilities, inputs, outputs, tools, authority, prohibitions, restrictions, escalation, kpis, priority, functional_independence, independent_oversight, source_document, source_section, updated_at, position_id |
| core.agent_versions | - | updated_at |
| core.client_accounting_configurations | - | accounting_system, external_entity_reference, base_currency, fiscal_year_start_month, status, tenant_id, updated_at |
| core.client_entities | - | is_primary, tenant_id, created_at, updated_at, fiscal_year_end |
| core.clients | - | organization_id, organization_name, activated_at, source_reference |
| core.contracts | - | tenant_id, updated_at |
| core.departments | - | description, parent_department_id, head_agent_role_id, source_reference, updated_at |
| core.engagements | - | service_package_id, name, sla_definition, service_limits, tenant_id, created_at, updated_at |
| core.organizations | - | source_reference |
| core.service_packages | - | description, created_at, updated_at |
| core.service_scopes | - | scope_description, tenant_id, created_at, updated_at |
| identity.client_memberships | - | tenant_id, updated_at |
| identity.users | - | password_hash, tenant_id, updated_at |
| ops.approval_decisions | - | decided_by_label, evidence_reference, updated_at, tenant_id |
| ops.approval_requests | - | tenant_id, activity, policy_id, target_type, target_id, amount, currency, beneficiary, evidence, requested_by_user_id, requesting_agent_role_id, execution_status, executed_at, created_at, updated_at |
| ops.outbox_events | - | last_error, updated_at |
| ops.task_dependencies | - | created_at, updated_at |
| ops.task_events | - | tenant_id, updated_at |
| ops.tasks | - | workflow_run_id, record_version, attempt_count, failure_category, failure_reason, next_attempt_at, tenant_id, updated_at |
| ops.workflow_definitions | - | updated_at |
| ops.workflow_runs | - | input_data, locked_by, lease_expires_at, record_version, tenant_id, created_at, updated_at |
| ops.workflow_steps | - | attempt_count, next_attempt_at, failure_category, failure_reason, tenant_id, created_at, updated_at |
| ops.workflow_versions | - | approved_by_user_id, created_at, updated_at |
| security.approval_policies | - | activity, preparing_agent, reviewing_agent, approval_authority, authority_level, source_reference, created_at, updated_at |
| security.permission_catalog | - | created_at, updated_at |

## Conforming

`audit.tool_execution_logs`, `core.agent_evaluations`, `docs.document_extractions`, `docs.document_versions`, `docs.documents`, `finance.closing_periods`, `finance.journal_draft_lines`, `finance.journal_drafts`, `finance.reconciliation_items`, `finance.reconciliation_runs`, `finance.reporting_runs`, `finance.transaction_staging`, `integrations.external_object_mappings`, `integrations.integration_connections`, `knowledge.knowledge_documents`, `knowledge.knowledge_versions`, `monitoring.cost_records`, `monitoring.system_health_events`, `monitoring.usage_records`, `ops.agent_runs`, `ops.exception_events`, `ops.exceptions`, `ops.idempotency_records`, `security.agent_tool_grants`

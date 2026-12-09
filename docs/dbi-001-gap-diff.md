# DBI-001 gap diff (column level)

Source: DBI-001 Database Implementation Blueprint v1.0 (the document of record).
Current side: the ORM models that back the migrations on `main`.
The document defines 50 tables across `core`, `identity`, `security`, `ops`, `docs`,
`knowledge`, `finance`, `integrations`, `audit`, `monitoring` and `app`; the code today
keeps everything in `public`.

- conforming: 0
- present but different: 24
- missing: 26

## Missing tables

| Table | Columns in DBI-001 |
|---|---|
| identity.client_memberships | 6 |
| core.agent_evaluations | 11 |
| security.permission_catalog | 6 |
| security.agent_tool_grants | 8 |
| ops.outbox_events | 10 |
| ops.idempotency_records | 9 |
| docs.documents | 13 |
| docs.document_versions | 8 |
| docs.document_extractions | 9 |
| knowledge.knowledge_documents | 10 |
| knowledge.knowledge_versions | 10 |
| finance.transaction_staging | 17 |
| finance.journal_drafts | 16 |
| finance.journal_draft_lines | 12 |
| finance.reconciliation_runs | 14 |
| finance.reconciliation_items | 9 |
| finance.closing_periods | 10 |
| finance.reporting_runs | 13 |
| ops.exceptions | 14 |
| ops.exception_events | 0 |
| integrations.integration_connections | 10 |
| integrations.external_object_mappings | 8 |
| audit.tool_execution_logs | 11 |
| monitoring.usage_records | 11 |
| monitoring.cost_records | 10 |
| monitoring.system_health_events | 0 |

## Present but different

`missing` = DBI-001 columns the code does not have; `extra` = code columns DBI-001 does not name.

| Table | Missing in code | Extra in code |
|---|---|---|
| core.organizations | organization_code | source_reference |
| core.departments | - | description, head_agent_role_id, parent_department_id, positions, source_reference, updated_at |
| identity.users | identity_provider, display_name, user_type | full_name, is_founder, password_hash, roles, tenant_id, updated_at |
| core.clients | trading_name, industry | activated_at, organization_id, organization_name, source_reference |
| core.client_entities | accounting_framework, fiscal_year_end_month, fiscal_year_end_day | created_at, fiscal_year_end, is_primary, reporting_framework, tenant_id, updated_at |
| core.contracts | contract_number, contract_status, signed_date, start_date, end_date, currency, monthly_fee, billing_frequency, contract_document_id | document_reference, effective_from, effective_to, reference, signed_on, status, tenant_id, updated_at |
| core.service_packages | package_code, package_name, market, currency, starting_price, included_transactions, included_bank_accounts, package_configuration | code, created_at, description, name, updated_at |
| core.engagements | entity_id, reporting_frequency | created_at, name, package_id, service_limits, sla_definition, tenant_id, updated_at |
| core.service_scopes | scope_configuration, effective_from, effective_until | created_at, scope_description, tenant_id, updated_at |
| core.client_accounting_configurations | entity_id, configuration_version, accounting_framework, functional_currency, reporting_currency, chart_of_accounts_reference, fiscal_year_start, accounting_policies, approved_status, approved_by, approved_at | accounting_system, base_currency, external_entity_reference, fiscal_year_start_month, status, tenant_id, updated_at |
| core.agent_roles | manager_agent_code, reports_to_founder, role_status | authority, coordinates_with, direct_reports, escalation, functional_independence, independent_oversight, inputs, kpis, manager_role_id, outputs, position_id, priority, prohibitions, reports_to_code, reports_to_label, responsibilities, restrictions, role_version, source_document, source_section, status, tools, updated_at, versions |
| core.agent_versions | model_profile, tool_profile, permission_profile, status | agent_role, approval_status, updated_at |
| core.agent_instances | runtime_configuration, activated_at, suspended_at | created_at, runtime_profile, updated_at |
| security.approval_policies | policy_code, action_code, risk_level, requires_human, approver_type, policy_conditions, status, version_number | activity, approval_authority, authority_level, created_at, preparing_agent, reviewing_agent, source_reference, updated_at |
| ops.tasks | scope_type, started_at | attempt_count, failure_category, failure_reason, next_attempt_at, record_version, tenant_id, updated_at, workflow_run_id |
| ops.task_events | client_id | tenant_id, updated_at |
| ops.task_dependencies | client_id | created_at, updated_at |
| ops.workflow_definitions | - | updated_at |
| ops.workflow_versions | approval_status | approved_by_user_id, created_at, updated_at |
| ops.workflow_runs | - | created_at, input_data, lease_expires_at, locked_by, record_version, tenant_id, updated_at |
| ops.workflow_steps | client_id, assigned_agent_instance_id | attempt_count, created_at, failure_category, failure_reason, next_attempt_at, tenant_id, updated_at |
| ops.approval_requests | scope_type, client_id, task_id, action_payload, risk_level, approver_type, requested_at, resolved_at | activity, amount, beneficiary, created_at, currency, decided_at, evidence, executed_at, execution_status, policy_id, proposed_action, requested_by_user_id, requesting_agent_role_id, required_decider, risk_classification, target_id, target_type, tenant_id, updated_at |
| ops.approval_decisions | approver_user_id, decision_reason, authenticated_at | decided_at, decided_by_label, decided_by_user_id, evidence_reference, rationale, tenant_id, updated_at |
| audit.audit_events | scope_type, client_id, actor_type, actor_id, event_payload, correlation_id, occurred_at | actor_agent_role_id, actor_user_id, created_at, payload, summary, tenant_id, updated_at |

## Present and conforming


## Code tables the document does not name

`access_logs`, `agent_permissions`, `agent_prompts`, `agent_tool_profiles`, `client_contacts`,
`client_readiness_checks`, `client_users`, `permissions`, `positions`, `reporting_relationships`,
`role_permissions`, `roles`, `task_handoffs`, `user_roles`, `user_sessions`.

Some are superseded by document tables (`permissions` -> `security.permission_catalog`,
`roles` -> `identity.users.user_type`, `client_users` -> `identity.client_memberships`);
others the document simply does not mention and stay until it does.

# DBI-001 documented additions

DBI-001 is the schema of record. A few columns exist in the code and not in the document.
Each one is listed here with why it exists, per the decision of 9 December: keep working
safety rather than chase exact equality by removing it.

Total: 162 columns across 26 tables.

| Table | Column | Why it exists |
|---|---|---|
| audit.audit_events | actor_agent_role_id | carries state or provenance the document does not name; kept because it is in use |
| audit.audit_events | actor_user_id | carries state or provenance the document does not name; kept because it is in use |
| audit.audit_events | created_at | carries state or provenance the document does not name; kept because it is in use |
| audit.audit_events | payload | carries state or provenance the document does not name; kept because it is in use |
| audit.audit_events | summary | carries state or provenance the document does not name; kept because it is in use |
| audit.audit_events | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| audit.audit_events | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.agent_instances | created_at | carries state or provenance the document does not name; kept because it is in use |
| core.agent_instances | runtime_profile | carries state or provenance the document does not name; kept because it is in use |
| core.agent_instances | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.agent_roles | authority | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | coordinates_with | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | direct_reports | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | escalation | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | functional_independence | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | independent_oversight | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | inputs | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | kpis | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | manager_role_id | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | outputs | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | position_id | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | priority | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | prohibitions | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | reports_to_code | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | reports_to_label | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | responsibilities | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | restrictions | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | role_version | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | source_document | provenance: the document a seeded role came from |
| core.agent_roles | source_section | provenance: the section a seeded role came from |
| core.agent_roles | status | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | tools | carries state or provenance the document does not name; kept because it is in use |
| core.agent_roles | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.agent_roles | versions | carries state or provenance the document does not name; kept because it is in use |
| core.agent_versions | agent_role | carries state or provenance the document does not name; kept because it is in use |
| core.agent_versions | approval_status | carries state or provenance the document does not name; kept because it is in use |
| core.agent_versions | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.client_accounting_configurations | accounting_system | carries state or provenance the document does not name; kept because it is in use |
| core.client_accounting_configurations | base_currency | carries state or provenance the document does not name; kept because it is in use |
| core.client_accounting_configurations | external_entity_reference | carries state or provenance the document does not name; kept because it is in use |
| core.client_accounting_configurations | fiscal_year_start_month | carries state or provenance the document does not name; kept because it is in use |
| core.client_accounting_configurations | status | carries state or provenance the document does not name; kept because it is in use |
| core.client_accounting_configurations | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| core.client_accounting_configurations | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.client_entities | created_at | carries state or provenance the document does not name; kept because it is in use |
| core.client_entities | fiscal_year_end | carries state or provenance the document does not name; kept because it is in use |
| core.client_entities | is_primary | carries state or provenance the document does not name; kept because it is in use |
| core.client_entities | reporting_framework | carries state or provenance the document does not name; kept because it is in use |
| core.client_entities | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| core.client_entities | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.clients | activated_at | carries state or provenance the document does not name; kept because it is in use |
| core.clients | organization_id | carries state or provenance the document does not name; kept because it is in use |
| core.clients | organization_name | carries state or provenance the document does not name; kept because it is in use |
| core.clients | source_reference | provenance: the document and section a seeded row came from |
| core.contracts | document_reference | carries state or provenance the document does not name; kept because it is in use |
| core.contracts | effective_from | carries state or provenance the document does not name; kept because it is in use |
| core.contracts | effective_to | carries state or provenance the document does not name; kept because it is in use |
| core.contracts | reference | carries state or provenance the document does not name; kept because it is in use |
| core.contracts | signed_on | carries state or provenance the document does not name; kept because it is in use |
| core.contracts | status | carries state or provenance the document does not name; kept because it is in use |
| core.contracts | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| core.contracts | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.departments | description | free text carried by the seeded registry |
| core.departments | head_agent_role_id | carries state or provenance the document does not name; kept because it is in use |
| core.departments | parent_department_id | carries state or provenance the document does not name; kept because it is in use |
| core.departments | positions | carries state or provenance the document does not name; kept because it is in use |
| core.departments | source_reference | provenance: the document and section a seeded row came from |
| core.departments | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.engagements | created_at | carries state or provenance the document does not name; kept because it is in use |
| core.engagements | name | carries state or provenance the document does not name; kept because it is in use |
| core.engagements | package_id | carries state or provenance the document does not name; kept because it is in use |
| core.engagements | service_limits | carries state or provenance the document does not name; kept because it is in use |
| core.engagements | sla_definition | carries state or provenance the document does not name; kept because it is in use |
| core.engagements | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| core.engagements | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.organizations | source_reference | provenance: the document and section a seeded row came from |
| core.service_packages | code | carries state or provenance the document does not name; kept because it is in use |
| core.service_packages | created_at | carries state or provenance the document does not name; kept because it is in use |
| core.service_packages | description | free text carried by the seeded registry |
| core.service_packages | name | carries state or provenance the document does not name; kept because it is in use |
| core.service_packages | updated_at | change tracking; the API returns it and the audit trail uses it |
| core.service_scopes | created_at | carries state or provenance the document does not name; kept because it is in use |
| core.service_scopes | scope_description | carries state or provenance the document does not name; kept because it is in use |
| core.service_scopes | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| core.service_scopes | updated_at | change tracking; the API returns it and the audit trail uses it |
| identity.client_memberships | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| identity.client_memberships | updated_at | change tracking; the API returns it and the audit trail uses it |
| identity.users | full_name | carries state or provenance the document does not name; kept because it is in use |
| identity.users | is_founder | carries state or provenance the document does not name; kept because it is in use |
| identity.users | password_hash | carries state or provenance the document does not name; kept because it is in use |
| identity.users | roles | carries state or provenance the document does not name; kept because it is in use |
| identity.users | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| identity.users | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.approval_decisions | decided_at | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_decisions | decided_by_label | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_decisions | decided_by_user_id | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_decisions | evidence_reference | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_decisions | rationale | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_decisions | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.approval_decisions | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.approval_requests | activity | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | amount | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | beneficiary | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | created_at | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | currency | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | decided_at | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | evidence | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | executed_at | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | execution_status | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | policy_id | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | proposed_action | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | requested_by_user_id | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | requesting_agent_role_id | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | required_decider | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | risk_classification | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | target_id | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | target_type | carries state or provenance the document does not name; kept because it is in use |
| ops.approval_requests | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.approval_requests | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.task_dependencies | created_at | carries state or provenance the document does not name; kept because it is in use |
| ops.task_dependencies | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.task_events | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.task_events | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.tasks | attempt_count | retry state; the retry policy counts attempts per step and per task |
| ops.tasks | failure_category | retry state; the failure category decides whether and how a step retries |
| ops.tasks | failure_reason | retry state; the last failure is shown in the task history |
| ops.tasks | next_attempt_at | retry state; the scheduled moment of the next attempt |
| ops.tasks | record_version | optimistic locking (TIS-001 Part 12.5); the engine refuses a stale write |
| ops.tasks | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.tasks | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.tasks | workflow_run_id | links a task to the workflow run that produced it |
| ops.workflow_definitions | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.workflow_runs | created_at | carries state or provenance the document does not name; kept because it is in use |
| ops.workflow_runs | input_data | workflow run input; the run needs it to resume after an interruption |
| ops.workflow_runs | lease_expires_at | execution lease; an expired lease marks the run interrupted |
| ops.workflow_runs | locked_by | execution lease; one worker at a time may advance a run |
| ops.workflow_runs | record_version | optimistic locking (TIS-001 Part 12.5); the engine refuses a stale write |
| ops.workflow_runs | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.workflow_runs | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.workflow_steps | attempt_count | retry state; the retry policy counts attempts per step and per task |
| ops.workflow_steps | created_at | carries state or provenance the document does not name; kept because it is in use |
| ops.workflow_steps | failure_category | retry state; the failure category decides whether and how a step retries |
| ops.workflow_steps | failure_reason | retry state; the last failure is shown in the task history |
| ops.workflow_steps | next_attempt_at | retry state; the scheduled moment of the next attempt |
| ops.workflow_steps | tenant_id | tenant isolation; RLS policies on every tenant table read it, and the whole multi-tenant design rests on it |
| ops.workflow_steps | updated_at | change tracking; the API returns it and the audit trail uses it |
| ops.workflow_versions | approved_by_user_id | records who approved a workflow version |
| ops.workflow_versions | created_at | carries state or provenance the document does not name; kept because it is in use |
| ops.workflow_versions | updated_at | change tracking; the API returns it and the audit trail uses it |
| security.approval_policies | activity | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | approval_authority | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | authority_level | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | created_at | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | preparing_agent | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | reviewing_agent | carries state or provenance the document does not name; kept because it is in use |
| security.approval_policies | source_reference | provenance: the document and section a seeded row came from |
| security.approval_policies | updated_at | change tracking; the API returns it and the audit trail uses it |
| security.permission_catalog | action_category | carries state or provenance the document does not name; kept because it is in use |
| security.permission_catalog | code | carries state or provenance the document does not name; kept because it is in use |
| security.permission_catalog | created_at | carries state or provenance the document does not name; kept because it is in use |
| security.permission_catalog | roles | carries state or provenance the document does not name; kept because it is in use |
| security.permission_catalog | updated_at | change tracking; the API returns it and the audit trail uses it |

## Rename candidates, not additions

Some columns counted above are the document's column under a different name rather than an
addition. They are listed here so the count above is not read as 162 new fields. Each pair is
confirmed against the document when its table is next touched:

| Table | Code column | DBI-001 column |
|---|---|---|
| identity.users | full_name | display_name |
| identity.users | is_founder | user_type |
| audit.audit_events | payload | event_payload |
| audit.audit_events | created_at | occurred_at |
| audit.audit_events | actor_user_id / actor_agent_role_id | actor_type + actor_id |
| ops.approval_requests | proposed_action | requested_action |
| ops.approval_requests | risk_classification | risk_level |
| ops.approval_requests | required_decider | approver_type |
| ops.approval_requests | decided_at | resolved_at |
| ops.approval_decisions | decided_by_user_id | approver_user_id |
| ops.approval_decisions | rationale | decision_reason |
| core.contracts | effective_from / effective_to | start_date / end_date |
| core.contracts | signed_on | signed_date |
| core.contracts | status | contract_status |
| core.service_packages | code / name | package_code / package_name |
| core.engagements | package_id | service_package_id |
| core.client_entities | reporting_framework | accounting_framework |
| core.agent_roles | reports_to_code | manager_agent_code |

## Still pending

- **Enum to VARCHAR.** The code uses PostgreSQL enum types for statuses (for example `department_status`, `task_status`).
  DBI-001 states VARCHAR with the values in the text. Each table converts when it is next touched; none has been converted yet.
- **PostgreSQL 19.** `docker-compose.yml` is pinned to `postgres:19` and DBI-001 Part 2.1 targets 19.
  The sandbox has PostgreSQL 14 and 16 and cannot install 19, so the whole suite runs on 16 with a plpgsql
  `uuidv7()` shim (`backend/app/core/uuidv7.py`) that produces the same 48-bit-millisecond, version-7, RFC 4122
  layout. On 19 the shim is skipped and the native function is used. Nothing here has been verified on 19, and the
  Docker image has not been run because Docker is unavailable in this environment.
- **ops.exception_events and monitoring.system_health_events** are defined in the document but their column lists
  did not arrive in a readable form, so they are not created yet.

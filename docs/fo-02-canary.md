# FO-02 canary: the only role that goes live

Founder decision 2026-12-09: FO-02 (Finance Workflow Manager) is the single role
activated in the pilot. It runs on synthetic data only, with task-management
tools and nothing else.

## What the canary is

| Setting | Value | Where it lives |
| --- | --- | --- |
| Role | FO-02 Finance Workflow Manager | seeded `core.agent_roles` |
| Version | v1.0, approved only behind an approval request | `core.agent_versions` |
| Instance | one runtime instance | `core.agent_instances` |
| Tools | `get_task_status`, `update_task_status`, `create_exception` | `core.agent_permissions` |
| No financial write | `post_journal`, `save_journal_draft`, `execute_payment` not granted | gateway refuses with `tool_not_permitted` |
| No client access | `get_client_profile`, `read_document` not granted | same |
| No external action | no external tool granted | same |
| Delegation depth | 0 | version `configuration.delegation_depth` |
| Retries | 2 | `monitoring.budgets` row `FO-02` and the version configuration |
| Tool calls per task | 10 | same |
| Budget | 0.25 USD per run, 0.50 daily, 10 monthly | `monitoring.budgets` row `FO-02` |
| Data | synthetic only | `ALLOW_REAL_CLIENT_DATA` guard |

## How it is proven

`tests/test_fo02_canary.py` drives the whole path through the API against a real
PostgreSQL, with the scripted model client standing in for the model:

1. The seeded v1.0 draft is written up with its prompt, output schema and
   configuration.
2. Approval is requested for the version, a second founder approves it, and only
   then does `POST /agents/{id}/versions/{id}/approve` move it to `approved`.
   Without an approved request the call is refused.
3. The role walks its lifecycle (development, testing, pilot) and is activated.
4. One runtime instance is created for the version.
5. Granting the tool profile is itself a restricted action: it needs its own
   approved request, and without one the call is refused with
   `APPROVAL_REQUIRED`.
6. A task on synthetic data runs end to end: two model calls, one tool call,
   cost under 0.25 USD, cost attributed to the agent instance, the client and the
   model.
7. The gateway refuses every tool the canary was never granted.

## What the canary does not prove

- No real model call is part of this test; it uses the scripted client. The live
  model path is `tests/test_agent_runtime_live.py`, which needs an OpenAI key
  that is not in the vault.
- There is no Staging environment to create the instance in: the test runs
  against the local stack, and the version configuration records
  `"environment": "staging"` as intent, not as a deployed fact.
- Retries are capped by configuration and budget, but no retry loop is exercised
  in this test; the task retry endpoint keeps its own attempt counter.

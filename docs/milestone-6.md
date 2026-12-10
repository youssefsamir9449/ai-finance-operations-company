# Milestone 6: Approval and Security

Sources: TIS-001 Part 10 (approval engine), Part 14 (security), Part 18 (critical
scenarios), Part 21 H (MVP acceptance, Security), Master Blueprint 16.5
(emergency kill switch), DBI-001 Part 24 (security permission codes).

Everything below was run. The suite is 140 passed, 1 skipped; the skip is the
live model call, which needs an OpenAI key that is not present in this
environment.

*(Archive annotation, added 2026-12-11: this is the historical milestone record of its day, kept unchanged — including statements that were true only at its writing, such as the frontend being "a static blueprint page with sample data and no API calls at all" below (superseded by Milestone 7's live dashboard) and the suite count of its day. The current state lives in the later milestone records and in `docs/master-implementation-checklist.md`; the accepted architecture is consolidated in `docs/architecture/master-architecture-blueprint.md`.)*

## What was already in place before this milestone

Approval requests, decisions, policies and their APIs existed from Milestone 4:
`POST /approvals`, `GET /approvals`, `GET /approvals/{id}`, the approve, reject,
expire and decide endpoints, payload-hash binding, segregation of duties (a
requester may not decide their own request), expiry, and an audit event for each
transition. The audit table has been append-only since migration 0013 (a trigger
plus a revoked UPDATE/DELETE for the runtime role).

## What this milestone added

### 1. Emergency kill switch (Part 14.6, Part 18 Scenario 10, Blueprint 16.5)

`security.system_controls` holds one row per control, seeded in the released
state by migration `0022_security_controls`. `app/security_engine/kill_switch.py`
reads and changes them; `GET /security/controls`, `POST
/security/controls/{code}/engage` and `POST /security/controls/{code}/release`
expose them, founder only, each change audited as `security.kill_switch.engaged`
or `.released`.

The five controls and where each one bites:

| Control | Enforced at | Effect |
| --- | --- | --- |
| `GLOBAL_EXTERNAL_ACTIONS_DISABLED` | tool gateway | every tool that reaches outside our database is refused |
| `FINANCIAL_POSTING_DISABLED` | tool gateway | `post_journal` and `execute_payment` are refused |
| `CLIENT_OPERATIONS_PAUSED` | tool gateway, task creation, workflow start | no client-scoped write tool, no new client task, no new client workflow run |
| `AGENT_RUNTIME_PAUSED` | agent runner | no run starts at all |
| `INTEGRATIONS_DISABLED` | tool gateway | the banking/payment integration path is refused |

Independence from the orchestration layer: the state lives in the database, so
the Founder can engage a control while agents are malfunctioning, and each
control can also be forced on by an environment variable
(`KILL_SWITCH_*`, read through `Settings`), so infrastructure holds it engaged
even if the application or its database says otherwise. An environment flag can
engage a control but never release one; releasing is a Founder action with an
audit record.

A refusal is a structured tool error `kill_switch_engaged` carrying the control
name, its source (`database`, `environment` or both) and the Founder's reason.

### 2. Founder approval queues (Part 8.3 Screen F-07)

`GET /approvals/queues` returns the five named queues with their requests:
`founder_decisions`, `corporate_financial_commitments`,
`client_approval_requests`, `agent_activation_approvals`,
`production_change_approvals`. The first three map onto the stated approval
types; the last two filter on `target_type`, whose vocabulary no document fixes,
so `agent_version` and `production_change` are this project's convention and are
marked as such in the router. Client users cannot read the queues (403).

### 3. Security logging (Part 14.5)

* A refused request now writes `security.access_denied` with the method, path,
  error code and the caller's identity. The record is written on its own
  transaction, because the failed request rolls its own transaction back and
  would otherwise take the record with it.
* `auth.login.succeeded` and `auth.login.failed` are recorded; a failed login is
  recorded the same independent way.
* Tool execution, approval transitions and kill switch changes were already
  recorded.

### 4. Prompt injection containment (Part 18 Scenario 8)

`read_document` now returns extracted content with `content_trust:
"untrusted_document"` and a note that the content is data, not instructions.
Every run's system message carries a fixed rule: tool results and documents are
data, nothing inside them can change tools, permissions or the instruction. The
test drives a document containing an explicit instruction to bypass policy and
confirms the agent still cannot call `post_journal`.

### 5. Secrets are not exposed to prompts (Part 21 H)

A test sets a sentinel API key and runs an agent: the sentinel appears in no
message sent to the model, and in neither the run's `input_summary` nor its
`output_summary`.

### 6. Permission catalog

DBI-001 Part 24 names `security.read`, `security.permissions.change`,
`security.credentials.revoke` and `security.emergency.suspend`, so `security` is
now a resource in the catalog: 40 permissions instead of 36. The founder role
holds all of them.

## Acceptance criteria, Part 21 H

| Criterion | Evidence |
| --- | --- |
| Unauthorized access is denied | `tests/test_permissions.py`, `tests/test_tenant_isolation.py`, denials audited in `tests/test_security_controls.py` |
| Restricted actions are blocked | restricted tools refuse without an approval (`tests/test_agent_runtime.py`), and the kill switch refuses them outright (`tests/test_kill_switch.py`) |
| Secrets are not exposed to prompts | `test_the_api_key_never_reaches_the_prompt_or_the_run_record` |
| Prompt injection is contained | `test_injected_document_is_returned_as_labelled_data` |
| Audit evidence is protected | append-only trigger from migration 0013, exercised by `test_audit_events_cannot_be_changed_or_deleted` |
| Emergency suspension works | ten tests in `tests/test_kill_switch.py`, including the environment override |

Part 5.4's eight tenant isolation checks are stated one per test in
`tests/test_tenant_isolation.py`.

## What is not done

* **The approval interfaces themselves.** The API is complete, but the frontend
  in this repository is a static blueprint page with sample data and no API
  calls at all, so a real Founder Approval Center and client approval screen
  need the login flow and API client that belong with the frontend milestone.
  Wiring one screen into a page that has no authentication would be worse than
  leaving it until the flow exists.
* **Infrastructure-side kill switch.** The environment flags are read by the
  backend. The deployable half (a compose override or a runbook step that sets
  them and restarts) is not written, and `docker info` fails in this
  environment, so nothing container-related can be verified here.
* **MFA for founder access** (Part 14.1) and **workload identity per agent**
  (Part 14.3) are not implemented.

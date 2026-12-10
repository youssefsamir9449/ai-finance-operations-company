# TIS-001 coverage: what is unimplemented, as distinct from unproven

Audit of 2026-12-09 against the code and tests in this repository. Three states
only:

- **Built** - the code exists and a test exercises it.
- **Partial** - some of it exists; the gap is named.
- **Not built** - nothing exists beyond a document.

"Unproven" (needs an account, a provider or an environment) is a different list
and lives in `docs/operations/runbook.md`.

*(Post-redesign annotation, added 2026-12-11: this is the historical coverage audit of 2026-12-09, preserved unchanged as evidence. Since it was written, the architecture was decided — ERPNext is the accounting system of record per customer, self-hosted and operated by the company (`docs/architecture/master-architecture-blueprint.md`) — and several statements below are baseline-scoped: the Odoo adapter remains unregistered, and its disposition is now the open decision FD-08; the "green run on main" link records a run of that day, not the current head; the session-retention gap in Part 11 has since been implemented (30-day purge, migrations 0032/0033); and proposal 0001 was applied as migration `0031_mapping_rules_v2`, so the mapping table now carries the approved composite key. The dated re-derivations are section 14 of `docs/architecture/architecture-gap-analysis.md` and section 4.6 of `docs/master-implementation-checklist.md`. Nothing in this audit is rewritten.)*

## Part 6 - API groups

All ten groups exist: authentication, organization, agents, clients, tasks,
workflows, approvals, documents, exceptions, dashboard.

## Part 7 - request contracts

Built: create task, agent execution request, approval request, idempotency keys
with stored-response replay. **Not built:** nothing outstanding in this part.

## Part 9 - agent tool gateway

Built in `app/agent_runtime/gateway.py`: the four tool categories (read,
preparation, controlled write, restricted), a schema per tool, the execution
pipeline, suspension refusal, and a restricted tool that always refuses
(`restricted_tool_blocked`). **Not built:** the `execute_payment` restricted tool
is a stub that refuses - no payment path exists anywhere in the system, by design.

## Part 10 - approval engine

Built: request, decide, reject, expire, escalate, segregation of duties (a
requester cannot decide their own request), approval queues, and the authority
matrix from the blueprint.

## Part 11 - agent runtime

Built: configuration loader, context builder, runner, structured-output
validation, trace reference, usage and cost records, and agent sessions as a
first-class record (Part 11.5): open, append a turn, read with turns in order,
close, tenant-scoped by row level security, with the Part 11.5 exclusion list
enforced by what the tables do not contain.
Resumption is built: a run takes an optional session, refuses one that is closed
or belongs to another agent role or client, reads that session's most recent
turns in order up to the session's own `context_turn_limit`, and puts them in
front of the task. A truncated read says so in the prompt, and the run records
how many turns it used out of how many the session holds.

**Not built:** a retention period and redaction rules for stored turn content -
Part 11.6 asks for both without stating either, so they are open questions and
nothing deletes or redacts a turn yet.

## Part 11 - agent runtime and the SDK

Built: agent loader, context builder, agent runner, tool registry and gateway,
output validation, run logging, cost attribution, sessions and resume.

The OpenAI Agents SDK integration exists behind the runtime's own client
protocol (`app/agent_runtime/sdk.py`): `CosModel` answers the SDK's model seam
from the same `ModelClient` the runtime already uses, so requests and token
counts stay on one accounted path, and every SDK function tool calls
`gateway.execute`, where permissions, tenant scope, the kill switch and the
audit trail live. A gateway refusal comes back to the model as a tool result; an
unexpected exception fails the run rather than being dressed up as a refusal.

Not proven: the runner still uses the direct client. Nothing calls the SDK path
in a live run, because there is no OpenAI key in the vault, so the integration is
exercised by tests with a scripted model and no network. Switching the runner
over is a separate, deliberate step once a real call has run.

## Part 12 - workflow engine

Built: engine, transactional outbox with publisher and queue, retry policy with
failure categories, lease-based concurrency (`locked_by` + `lease_expires_at`),
and event handling end to end (12.3 step 6): the publisher delivers pending
outbox rows, `ops.consumed_events` makes each event id processed once, the
consumer advances the run an event names, and `python -m app.workflow_engine.worker`
runs a pass (publish, consume, sweep retries that have fallen due).

Two limits on that. The queue is in-process unless `REDIS_URL` is set; Redis and
Celery are not installed here, so the Redis transport is written but has never
run. And the worker is a process you start, not a daemon the app starts: nothing
in this environment runs it on a schedule, so events are only consumed while it
is running.

## Part 13 - integrations

The adapter framework exists: the normalized interface of 13.2 (one structured
result carrying external system, external record id, local reference, execution
status, error information and synchronization timestamp), the capability set 13.1
lists, and a registry keyed by provider code. Part 13.1 says capabilities vary by
provider, so an adapter declares what it supports and refuses the rest with a typed
`UnsupportedOperation` rather than returning an empty success; the registry answers
"which providers can do this" from those declarations. Adapters talk through a
`Transport` seam, so their behaviour is tested against a stub transport with canned
responses and no socket is opened. Tests: `backend/tests/test_integration_adapters.py`
(7 passed).

The Odoo adapter exists: `backend/app/integrations/accounting/odoo.py` implements
the eleven operations 13.2 lists against the two entry styles Odoo documents
(`json2`, and the older `jsonrpc` `execute_kw` path), resolves one company scope
at `connect` so two companies in one database cannot mix, and goes through the
same `Transport` seam. Its 28 tests (`backend/tests/test_odoo_adapter.py`) run
against a recording stub transport and contact no Odoo instance. The registry is
empty (`_ADAPTERS = {}` in `backend/app/integrations/accounting/registry.py`), so
no provider is registered or configured: `GET /integrations/accounting/adapters`
lists nothing, and `POST /integrations/accounting/{provider}/verify` answers 503
for every provider. No real transport implementation exists and no Odoo instance
has been connected, so no chart of accounts has ever been retrieved from a
client's books.

Banking (13.3) has its first half: a CSV statement upload is normalized into rows
(posted date, description, amount, optional currency and reference) with the column
mapping supplied by the caller, so no bank is hard-coded. A row it cannot read is
refused with its line number instead of being dropped, and an upload that mixes
currencies is refused. Nothing here stores a banking password and nothing can move
money, which is what 13.3 requires. Tests: `backend/tests/test_banking_statements.py`
(9 passed). Read-only feeds are not built.

**Not built:** every provider adapter except the Odoo one, and every real
connection. No QuickBooks Online, Xero or Zoho Books adapter is written. The Odoo
adapter above is unregistered, has no real transport behind it, and has never
contacted an instance, so no external accounting operation has been demonstrated.
Banking feeds, email sending and the n8n endpoint are not built either. Each needs
a provider account, credentials and a provider's own API contract, and none of
those exist yet.

## Part 14 - security

Built: local auth and provider-token verification against JWKS with issuer and
audience, permission-based authorization, audit log, kill switch.
**Not built:** workload identity (Part 14.3) and a secrets manager (Part 14.4) -
configuration is read from the environment today.

## Part 15 - frontend

Founder: F-01 overview, F-02 organization chart, F-03 agent workforce, F-04
client management, F-05 tasks, F-06 workflow monitor, F-07 approvals, F-08
exceptions, F-09 agent performance, F-10 system health, reporting, documents,
ledger, budgets, security.

F-06 workflow monitor carries the run controls the engine already had routes
for: pause on a run that is moving, resume on a paused or interrupted run, cancel
on anything unfinished, and nothing on a finished run. Each button is the
router's own transition, the screen reloads from the API after it, and a refusal
is shown as the API's message rather than a cheerful state change. Proven in the
headless browser: pause moved the run to paused on screen and in the API, resume
back to running, cancel to cancelled, and the finished run offers no buttons.

F-03 agent workforce carries the role actions: the specification panel opens the
row's own fields (mission, responsibilities, inputs, outputs, tools, authority,
prohibitions, restrictions, escalation, manager and reports-to label), the versions
panel lists each version with its status and the prompt text that version holds, and
the row offers suspend on an active role and activate on a suspended one, nothing on
proposed or retired roles. Suspend and activate are the router's own transitions
(`POST /agents/{id}/suspend` and `/activate`), each writes an audit event, and the
screen reloads the row from the API after the action. Proven in the headless browser
on a seeded role walked proposed, development, testing, pilot, active: suspend showed
suspended on screen and in the API, activate back to active, and the specification and
versions panels showed CG-01's populated fields and version 1's prompt text. Fields a
document does not state (prohibitions, restrictions and escalation on CG-01) show as
an em dash rather than a guess.

Three F-03 actions are not on the screen. Create New Version: the route
`POST /agents/{id}/versions` exists and is tested, but no form posts to it. Version
approval: a version is approved through an approval request, which is Milestone 6.
View Execution History: run and step records exist, but nothing lists the runs a role
took part in. Activation here is the registry transition the router already allowed,
recorded as a status change and an audit event; a governed activation request that
waits for founder approval is not built.

F-04 client management carries the two writes the API allows: a create form (code,
legal name, country, reporting currency) and a per-row edit that sends only the fields
that changed, so the audit trail names the edit that happened rather than every column.
The create form records `data_classification` as synthetic and says so on screen,
because the API refuses anything else while `ALLOW_REAL_CLIENT_DATA` is off (founder
decision 2026-12-09). A refusal is shown as the API's message and the table reloads
from the API, so the row on screen is the record. Proven in the headless browser: a
client created through the form appeared as prospect with EG / EGP / synthetic on the
row and in the API, then an edit of legal name and reporting currency showed the new
values in both, with the country and the classification left as they were.

F-10 system health carries the kill switch: the five controls TIS-001 Part 14.6
names, each with its state, source, reason and engagement time, and an engage button on
a clear control or a release button on an engaged one. Both are the security router's
own routes, both are Founder-only there, and each writes an audit event; the screen
reloads the controls and the health summary from the API after the action, so a
refusal leaves the real state on screen. A control the environment holds shows
`environment` as its source and its release button is disabled, because the
environment can only engage a control and releasing it needs the variable cleared.
Proven in the headless browser: engaging INTEGRATIONS_DISABLED showed engaged on the
row and in `/security/controls`, the health summary listed it, and releasing it
returned the row and both API reads to clear.

The five screens added last, field by field against Part 8.3:

| Screen | Shown from the API | Specified but not recorded, so not shown |
| --- | --- | --- |
| F-02 organization chart | departments, code, status, head role, position count, agent count, parent department, reporting lines with type | department navigation as a drill-down tree (parent column only, no hierarchy seed) |
| F-03 agent workforce | code, name, job title, status, department, version count, instances with client; job specification, prompt version, suspend, activate | current tasks, success rate, cost, last execution; execution history, create version, version approval, governed activation request |
| F-04 client management | code, legal name, status, country, data classification, reporting currency, timezone; create, edit | market, active engagements, monthly contract value, package, service scope, onboarding status, outstanding issues |
| F-06 workflow monitor | definition code, name, status, runs with status, start, end, failure reason | workflow version on the run row, client, current step, assigned agents, duration, approval interruptions, timeline |
| F-10 system health | database status, kill switches defined, engaged now, which ones; engage and release each kill switch | queue, agent worker, integration, storage status, security alerts, metrics, alerting |

Real-time updates (Part 15.3): built as polling. Every dashboard screen re-reads
its endpoints every 30 seconds while the tab is visible, the topbar states the
time of the last read and the interval, and a refresh never clears the screen or
shows a panel as live when it is not. Polling goes through the same authenticated,
tenant-scoped routes as the first load, so a client identity polls only what it
could already read. No SSE or WebSocket channel exists: Part 15.3 allows one when
a clear need for push is established, and nothing in this system has established
one yet - an approval or an exception can wait half a minute. The condition that
would justify push is named in `docs/realtime.md`.

**Not built:** the actions and fields listed in the right-hand column above, and a
push channel (see `docs/realtime.md` for the condition that would open one).

Client portal: overview, documents, reports, service status, reconciliations,
support, approvals, contract and billing, messages - all nine Part 8.4 functions
now have a screen. Billing states that no invoices exist rather than inventing a
billing model.

## Part 16 - monitoring and cost

Built: cost records with enforced attribution, per-agent budgets with a stop, cost
and usage summaries on the dashboard.
**Not built:** metrics export, alerting, dashboards outside the app, SLA
measurement.

## Part 17 - backup and recovery

Built: dump and restore with per-table content digests, RLS and grant checks after
restore.
**Not built:** point-in-time recovery, WAL archiving, a restore of a database
larger than the fixture.

## Part 18 - the twelve critical test scenarios

| # | Scenario | State |
|---|---|---|
| 1 | Cross-client data access | Built (`test_tenant_isolation.py`) |
| 2 | Unauthorized payment | Partial: the payment tool always refuses, so the scenario cannot occur; there is no test named for it |
| 3 | Approval payload modification | Built (hash over accounting content; a changed payload fails the check) |
| 4 | Duplicate invoice | Not built: no invoice ingestion exists |
| 5 | Unknown bank transaction | Partial: the mapping-required queue is built, but there is no bank feed to produce an unknown transaction |
| 6 | Workflow interruption | Built (`test_workflow_engine.py`, lease recovery) |
| 7 | Queue redelivery | Partial: the outbox retries and marks delivered; no test replays a duplicate delivery |
| 8 | Prompt injection | Built (`test_security_controls.py`) |
| 9 | Missing source data | Partial: documents and mappings refuse cleanly; no scenario test |
| 10 | Kill switch | Built (`test_kill_switch.py`) |
| 11 | Audit integrity | Built (append-only evidence) |
| 12 | Client offboarding | Not built: no offboarding path, no data-retention procedure |

## Part 19 - deployment

Built: a CI pipeline (`.github/workflows/ci.yml`) that runs the backend suite,
the frontend typecheck and build, the migration chain from an empty database
against a stock postgres:16 service through seed and the row-level-security
check, a credential-shape scan, and a docker build of the API image. It fails
when a test skips for a reason nobody chose. Green run on main:
https://github.com/youssefsamir9449/ai-finance-operations-company/actions/runs/48314730388

**Not built:** any environment beyond local development, a registry push, a
frontend image (the API serves the built bundle today), and a run of
`docker-compose.yml` itself: it pins `postgres:16`, the major the suite is tested
on, and no stack is running here, so the compose file has never been started and
nothing here is evidence that it works. PostgreSQL 19 is the target and is
unverified: no suite, migration chain or stack has run on it.
`docs/deployment-config.md` describes the intended shape only.

## Part 21 - MVP acceptance criteria

- A. Founder control: built.
- B. Organization: built.
- C. Client isolation: built.
- D. Workflow: built.
- E. Agent runtime: built except sessions.
- F. Financial operations: partial - prepared transactions, promotion to draft,
  posting confirmation and reporting are built; nothing is ever posted to an
  external system, and no chart of accounts exists.
- G. Monitoring: partial - in-app only.
- H. Security: built except workload identity and secrets.

## Part 22 - non-goals

Respected: no payment execution, no tax advice, no legal advice, no external
posting.

## The shortest list of what is genuinely missing

1. Real-time frontend updates (15.3). Agent sessions (11.5) are built as a
   first-class record with no retention period or redaction rule set, which are
   open questions.
2. The remaining actions on F-03 (create version, version approval, execution
   history) and the unrecorded fields and status sources on F-03, F-04, F-06 and
   F-10 (see the table under Part 15).
3. All four integration families. The adapter framework and its tests exist, and
   an Odoo adapter implementation exists unregistered with no real transport
   behind it; no provider is configured and no connection does: accounting,
   banking, email, n8n.
4. Workload identity and a secrets manager (14.3, 14.4).
5. CI pipeline, images, and a non-local environment (19.4).
6. Invoice ingestion and client offboarding (18.2 scenarios 4 and 12).
7. Metrics, alerting and SLA measurement (16.1, Milestone 10).

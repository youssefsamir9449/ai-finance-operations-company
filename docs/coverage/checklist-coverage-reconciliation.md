# Checklist coverage reconciliation

The original plan, item by item, against `docs/master-implementation-checklist.md`.

* Source: `docs/coverage/source-plan-ar.md`, the founder's original list as supplied (1726 items, sha256 `86f5ffc06aa3f019a1b718fa7497be549daae35c56f2574fcbd4c35d1f77c1f6`).
* Target: `docs/master-implementation-checklist.md` at the commit that carries this document.
* Machine-readable table for all of it: `docs/coverage/checklist-traceability.csv` (one row per original item).

Every original item carries exactly one verdict. A verdict is a statement about the current file, checked against the file, not against the plan's own numbering.

## Verdicts

| Verdict | Items | Meaning |
| --- | --- | --- |
| Preserved | 440 | The item's content is carried by the checklist item named, and no other original item points at it. |
| Merged | 1187 | The item shares one checklist item with other original items; the target item's text is where each detail survives, and the group is listed below. |
| Missing, now re-added | 97 | The content was absent from the checklist. It is back in the file as the numbered item named, added by this change. |
| Deferred | 2 | Deliberately not carried, with the reason recorded below. |
| **Total** | **1726** | |

## The arithmetic

Both figures in the report were right when they were read. The dashboard showed 1,698; the file holds more today because later commits added tasks, and the document's own progress table was never recounted. That table is now derived from the body by `backend/scripts/check_checklist.py`, which fails when the two disagree.

| Figure | Value | Where it comes from |
| --- | --- | --- |
| Original plan | 1,726 | Every bullet in `source-plan-ar.md` |
| Published snapshot | 1,698 | The progress table before this change, matching what the board showed |
| Drift since the snapshot | +7 | Two later commits added seven tasks to workstream 21 while the table still said 90 |
| File before this change | 1,705 | Counted from the body |
| Re-added by this change | +48 | The items in the table below |
| **File after this change** | **1753** | Counted from the body |

The 1,726 original items resolve as:

| Disposition | Original items | Checklist items carrying them |
| --- | --- | --- |
| Carried, one item each | 440 | 440 |
| Carried, consolidated | 1187 | 367 |
| Re-added (was absent) | 97 | 48 |
| Deferred | 2 | 0 |
| **Total** | **1726** | **857** |

Two of the consolidated items are named by an original item that also names a second item; that is why the item counts do not sum exactly.

And the current file's total resolves as:

| Component | Items |
| --- | --- |
| Numbered items traceable to the original plan | 761 |
| Numbered items added by this change | 48 |
| Numbered items with no counterpart in the original plan (the expansion) | 739 |
| Unnumbered acceptance and testing checkboxes | 205 |
| **Total** | **1753** |

Consolidation is the one large negative: 1187 original items sit on 367 checklist items. That is deliberate in the checklist's design, and the group table below is the evidence for where each detail went.

## Per workstream

| # | Workstream | Original items | Preserved | Merged | Was missing | Deferred | Numbered items now |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Finalize Target Architecture | 88 | 46 | 32 | 8 | 2 | 117 |
| 2 | Separate Company Agents from Client Finance Ag | 50 | 19 | 29 | 2 | 0 | 74 |
| 3 | Fix Agent Instance Isolation and Runtime | 39 | 17 | 16 | 6 | 0 | 56 |
| 4 | Build Secret Management | 33 | 16 | 16 | 1 | 0 | 53 |
| 5 | Build the ERPNext Integration Adapter | 87 | 25 | 61 | 1 | 0 | 106 |
| 6 | Build the ERPNext Provisioning System | 90 | 18 | 57 | 15 | 0 | 88 |
| 7 | Build Client Accounting Onboarding | 90 | 35 | 52 | 3 | 0 | 99 |
| 8 | Build the Document Intelligence System | 91 | 37 | 49 | 5 | 0 | 105 |
| 9 | Implement the First Complete General Ledger Wo | 98 | 22 | 76 | 0 | 0 | 98 |
| 10 | Build Accounts Payable | 76 | 23 | 53 | 0 | 0 | 66 |
| 11 | Build Accounts Receivable | 69 | 17 | 52 | 0 | 0 | 59 |
| 12 | Build Bank Reconciliation and GL Operations | 90 | 19 | 71 | 0 | 0 | 67 |
| 13 | Build Month-End and Year-End Closing | 83 | 12 | 71 | 0 | 0 | 54 |
| 14 | Build Financial and Management Reporting | 82 | 20 | 62 | 0 | 0 | 68 |
| 15 | Build Treasury and Cash Management | 57 | 7 | 50 | 0 | 0 | 41 |
| 16 | Build Financial Planning and Analysis | 71 | 15 | 56 | 0 | 0 | 59 |
| 17 | Build Specialized Financial Services | 63 | 25 | 38 | 0 | 0 | 56 |
| 18 | Activate Risk, Quality and Compliance | 104 | 12 | 75 | 17 | 0 | 66 |
| 19 | Build Audit and Monitoring System | 136 | 14 | 93 | 29 | 0 | 73 |
| 20 | Separate Company Admin and Client Portal | 89 | 18 | 68 | 3 | 0 | 60 |
| 21 | Production Readiness and Scaling | 140 | 23 | 110 | 7 | 0 | 83 |

## Items that were absent and are now back

Each row is a checklist item added by this change, and the original items it closes.

| Added item | Text | Closes |
| --- | --- | --- |
| 1.1.8 | Inventory every existing integration and record which parts of it are actually implemented, not only the accounting adapter. | 1.1#7 |
| 1.2.8 | Review `docs/mvp-business-blueprint.md` and record which of its commercial assumptions this architecture depends on. | 1.2#4 |
| 1.2.9 | Review `docs/tis-001-coverage.md` and record which unimplemented items it lists that this architecture must account for. | 1.2#5 |
| 1.4.7 | Define the responsibility of the agent runtime, the workflow engine, the approval engine and the integration layer, and how each is separated from the modules that call it. | 1.3#5, 1.3#6, 1.3#7, 1.3#8 |
| 1.13.7 | Record how MariaDB, Redis, the background workers and the scheduler are operated per Site: who restarts them, what monitors them, and what happens when one stops. | 1.8#6, 6.1#5, 6.1#6, 6.1#7, 6.1#8 |
| 1.14.7 | Record which additional Frappe apps are installed on a Site beyond ERPNext, why each one is needed, and how it is version-pinned. | 1.9#4, 6.2#4 |
| 2.3.7 | Record which role owns client request intake and which role distributes accounting tasks, so neither is left to an implicit convention. | 2.3#3, 2.3#4 |
| 3.1.6 | Record the current behaviour of the agent model, the agent loader, the context builder, task execution, session management and the tool gateway, with file and line, as the as-is baseline for this workstream. | 3.1#2, 3.1#3, 3.1#4, 3.1#5, 3.1#6, 3.1#7 |
| 4.10.6 | Add a test that one client's credential reference cannot resolve to another client's secret, even when both references are well formed. | 4.6#5 |
| 5.12.4 | Retrieve the Site's bank accounts and their ledger links, so a statement can be mapped to an account without a hand-maintained list. | 5.4#9 |
| 6.3.6 | Record the default language, timezone and locale settings applied to a new Site, and where they come from. | 6.2#6 |
| 6.10.6 | Monitor and record failed login attempts on each Site and alert on a burst. | 6.7#7 |
| 6.19.1 | Expose the provisioning service as API operations: create an environment, read its state, retry a failed step, stop an environment, and verify readiness, each with its own permission. | 6.3#1, 6.3#2, 6.3#3, 6.3#4, 6.3#5, 6.3#6 |
| 6.19.2 | Bind every provisioning step to a task and a workflow run so its progress is visible where the rest of the work is tracked. | 6.3#7 |
| 6.19.3 | Record every provisioning step and its outcome in the audit trail, including the steps that failed and were retried. | 6.3#8 |
| 7.2.6 | Capture the client's business activity and the operating jurisdictions, not only the incorporation jurisdiction, and record how they affect the accounting framework and the tax scope. | 7.2#2 |
| 7.18.5 | Record the journal templates and recurring journal rules the client uses, and who approves a change to either. | 7.7#3, 7.7#4 |
| 8.3.6 | Allow a document to be linked to the supporting documents that belong with it, so a bundle is reviewed and posted as one unit. | 8.2#7 |
| 8.6.5 | Record every document view, download and modification as an access event with its actor, so a sensitive document's readers can be listed. | 8.3#9 |
| 8.15.6 | Extract the due date and the payment terms where the document states them, and record them on the structured output. | 8.6#5, 8.6#12 |
| 8.18.5 | Validate that the document's date falls inside the accounting period it is processed in, and route a mismatch to review. | 8.8#4, 9.3#7 |
| 18.4.4 | Audit the supplier, customer and intercompany reconciliations explicitly, not only the bank reconciliation. | 18.3#2, 18.3#3, 18.3#4 |
| 18.4.5 | Require evidence for every match and treat an unconfirmed automated match as unreconciled. | 18.3#6, 18.3#7 |
| 18.4.6 | Record each unresolved difference with its owner and require a decision before the reconciliation is accepted. | 18.3#5 |
| 18.5.4 | Review the material balances, the disclosures and the supporting schedules, not only the statement totals against the trial balance. | 18.4#3, 18.4#4 |
| 18.7.6 | Add the missing anomaly rules: abnormal journal entries, unjustified changes to accounts or master data, unusual customer dealings, and possible transaction splitting. | 18.6#3, 18.6#5, 18.6#6, 18.6#7 |
| 18.10.6 | Protect payroll data and bank account data specifically: who may read them, how they are masked, and what an export may contain. | 18.8#6, 18.8#7 |
| 18.10.7 | Record access to every sensitive document class as an audit event and make it reviewable. | 18.8#8 |
| 18.10.8 | Forbid entering client data into any tool or model that has not been approved for that data class. | 18.8#9 |
| 18.11.5 | Measure exception recurrence and its causes, and report the classes that keep repeating. | 18.9#10 |
| 19.2.5 | Detect a workflow that has stopped advancing, without waiting for a task to fail, and raise it. | 19.2#8 |
| 19.2.6 | Define the safe restart policy for a stuck task, and prove it cannot re-execute a financial operation that already succeeded. | 19.2#11 |
| 19.4.4 | Measure first-pass accuracy and rework rate per agent and per client, not only the success rate. | 19.3#3, 19.3#4 |
| 19.4.5 | Measure task adherence and output quality, and record how each is scored. | 19.3#7, 19.3#8 |
| 19.4.6 | Compare an agent's performance across its versions, and name the agents that need improvement with the evidence. | 19.3#10, 19.3#11 |
| 19.6.5 | Report cost by department and the fully loaded cost of each service line. | 19.4#7, 19.4#10 |
| 19.6.6 | Report cost per transaction, per client and per workflow, so a package price can be tested against it. | 19.4#11, 21.8#9 |
| 19.7.5 | Measure the SLA in business hours and business days, and separate the time spent waiting on the client from the time spent working. | 19.5#4, 19.5#5 |
| 19.7.6 | Alert before a deadline is missed, and issue an SLA report per client. | 19.5#6, 19.5#9 |
| 19.8.5 | Aggregate each Site's component health: MariaDB, Redis, the background workers, the scheduler, disk space and resource consumption. | 19.6#3, 19.6#4, 19.6#5, 19.6#6, 19.6#7, 19.6#8 |
| 19.11.5 | Expose each audit event class for reading: user actions, agent actions, document changes, journal reviews, approvals, postings and accounting-policy changes. | 19.8#2, 19.8#4, 19.8#5, 19.8#6, 19.8#7, 19.8#8 |
| 19.11.6 | Prove the audit log cannot be altered or deleted through any read or write surface, including the read API. | 19.8#11 |
| 19.15.4 | Set a recovery point and a recovery time objective per customer tier, with the founder's agreement, and measure a drill against them. | 19.11#7 |
| 20.2.10 | Show SLA compliance per client in the founder dashboard. | 20.7#11 |
| 20.6.4 | Show the client's SLA position in the portal: what is on time, what is late, and what is waiting on the client. | 20.3#10 |
| 20.6.5 | Show the client's legal entity data in the portal, including the entities on the engagement and their identifiers. | 20.3#11 |
| 21.7.4 | Exercise each contracted service line in the end-to-end cycle: AP, AR, bank reconciliation and FP&A, not only the bookkeeping path. | 21.4#9, 21.4#10, 21.4#11, 21.4#15 |
| 21.17.5 | Compute the per-client cost of OCR, document storage and backup, not only the model usage. | 21.8#5, 21.8#6, 21.8#7 |

## Deferred, with the reason

| Original item | Text | Reason |
| --- | --- | --- |
| 1.8#7 | تحديد إمكانية دعم استضافة العميل الذاتية مستقبلًا عند الحاجة. | Deferred: supporting customer self-hosting is not a requirement for the first customers and would change the isolation model; recorded as deferred with FAD-01 as the reason. |
| 1.12#7 | إعداد Implementation Roadmap. | Deferred: the document states it is not a roadmap summary; sequencing lives in the dependency map (6.1 to 6.3). Recorded as a deferral, not a gap. |

## Consolidated items

One checklist item carrying more than one original item. The item's text is the record of where each detail survives.

| Checklist item | Original items | Text |
| --- | --- | --- |
| 1.1.1 | 1.1#1, 1.1#2 | Record the current `main` HEAD, the open pull requests and the last merged commit in the architecture baseline |
| 1.2.5 | 1.2#7, 20.1#1 | Confirm ADR-001 as the approved frontend boundary decision and record the decisions it leaves open as inputs t |
| 1.2.6 | 1.2#6, 1.12#1 | Record the founder decisions taken since the gap analysis (self-hosted ERPNext per customer, the two agent sco |
| 1.7.2 | 1.4#2, 1.11#4 | Define the client to Site cardinality (one client, one Site) and the client to legal entity cardinality (one c |
| 1.9.1 | 1.5#1, 1.5#2, 1.11#5 | Write the ownership table: object, system of record, who may write it, who may read it. |
| 1.11.1 | 1.6#1, 1.6#2, 1.6#3, 1.6#5, 1.6#7, 1.12#3 | Draw the flow for one document from upload to posted journal to report line, naming every store it touches. |
| 1.11.6 | 1.6#5, 1.6#7 | Confirm that no flow writes to ERPNext outside the adapter and the approval engine. |
| 1.12.1 | 1.7#1, 1.7#2, 1.7#7 | Define the platform's own environments (development, test, staging, production) and their data. |
| 1.13.1 | 1.8#1, 1.8#2, 1.8#3 | Compare Bench on a dedicated host, containerised ERPNext per customer, and a separate stack per customer, on i |
| 1.14.1 | 1.9#1, 1.9#2 | Record the chosen ERPNext major version and its Frappe Framework and Python dependency requirements, from upst |
| 1.15.1 | 1.7#6, 1.10#1 | Define the trust boundaries: browser, platform API, agent runtime, tool gateway, adapter, customer Site, stora |
| 1.18.1 | 1.11#7, 1.12#2, 1.12#5, 1.12#6 | Assemble the approved target architecture document from the outputs above, with one diagram per layer. |
| 2.1.3 | 2.1#3, 2.1#4, 2.1#5, 2.1#6, 2.1#7 | Classify each role as Company Scope, Client Scope or Independent Risk & Quality. |
| 2.2.1 | 2.4#5, 2.5#7 | Define the tool set a Company Agent may call and prove none of it reaches client documents or ERPNext. |
| 2.2.2 | 2.2#1, 2.3#6 | Define the data a Company Agent may read: company records, pipeline, contracts, workforce, costs, aggregates t |
| 2.2.3 | 2.3#1, 2.6#2 | Define what a Company Agent may write and which writes require an approval. |
| 2.3.3 | 2.5#3, 2.5#4, 2.5#5, 2.5#6 | Define which client-scoped tools are read, preparation, controlled write and restricted, and map each to the e |
| 2.4.1 | 2.3#5, 2.6#4 | Define the RC-01 to RC-08 review responsibilities and the exact evidence each one needs. |
| 2.7.4 | 2.6#5, 2.6#6 | Record what an agent may decide alone, what needs a reviewer, and what needs a client approval. |
| 2.8.1 | 2.4#1, 2.7#5 | Define the context object an agent receives, and separate company fields from client fields. |
| 2.9.1 | 2.4#3, 2.4#4 | Define session ownership: one session belongs to one instance, one client, one engagement. |
| 2.10.1 | 2.5#1, 2.5#2, 2.7#4 | Express the scope model in the permission model: which permission codes are company-only, client-only, both. |
| 2.10.3 | 2.5#8, 2.5#9, 2.7#3, 3.2#6 | Define the rule that an instance's tool set is the intersection of its role's profile and its scope, never the |
| 3.3.1 | 3.2#3, 3.2#4 | Define the binding rule: instance = (role, scope, client, engagement where engagement-scoped). |
| 3.3.4 | 3.3#3, 3.3#6 | Define the refusal when a company-scoped role is asked to run against a client task. |
| 3.4.4 | 3.6#1, 3.6#2 | Add a test that two clients running the same role receive two different instances. |
| 3.7.1 | 3.4#1, 3.4#2, 3.4#3, 3.4#4, 3.4#5 | Assert at run start that task client, instance client, session client and tool context client are the same val |
| 3.8.5 | 3.5#3, 3.5#4 | Record the retention interaction: a purged session must not leave retrievable content. |
| 3.10.2 | 3.6#6, 3.6#7 | Write the test that a tool call from client A's run cannot read client B's document. |
| 4.1.1 | 1.10#4, 4.1#1, 4.1#2 | Define the interface: `put`, `get`, `rotate`, `revoke`, `describe` (metadata only), with no method that return |
| 4.1.3 | 4.1#4, 4.2#3 | Define the rule that application code receives a reference, never a value, and resolves it at the point of use |
| 4.2.1 | 4.2#1, 4.2#2 | Implement a development provider that reads from a local file outside the repository, and make the path explic |
| 4.4.1 | 4.4#1, 4.4#2 | Define the credential a Site needs: API key and secret, or a token, with its role and permissions. |
| 4.4.3 | 4.4#3, 4.4#4, 4.5#5 | Store only a reference on the client's Site record, never the value. |
| 4.6.1 | 4.3#2, 4.5#6 | Define who may create, read metadata of, rotate and revoke a secret, and by which permission. |
| 4.9.1 | 4.5#1, 4.5#3 | Define the redaction rules for logs, traces, error messages, model prompts and API responses. |
| 4.11.1 | 4.6#7, 21.2#7 | Extend `assert_runtime_safe` to refuse production without a production secret provider. |
| 5.1.1 | 5.1#1, 5.1#2, 5.1#3 | Record the operations in `backend/app/integrations/accounting/base.py` and the capability mechanism, and list  |
| 5.1.2 | 5.1#4, 5.1#5 | Record which Odoo adapter behaviours are provider-specific and which are generalisable. |
| 5.2.1 | 5.2#1, 5.2#2 | Read the upstream documentation for the chosen version's REST API, authentication and rate limits, and record  |
| 5.2.2 | 5.2#3, 5.2#4, 5.2#5, 5.2#6, 5.2#7, 5.2#8, 5.2#9 | Record the exact endpoints for the doctypes the adapter needs, with their required fields. |
| 5.3.3 | 5.2#10, 5.6#3 | Implement the least-privilege API user's permission set and record it. |
| 5.5.1 | 5.3#2, 5.3#3 | Implement a real HTTP transport behind the existing seam, with timeouts, retries and a circuit breaker. |
| 5.6.3 | 5.8#1, 5.8#2, 5.8#4, 5.10#10, 6.6#5 | Record which provider a client's Site uses and refuse a mismatch at connect time. |
| 5.7.1 | 5.3#5, 5.3#6, 6.4#10 | Implement `verify` against a real Site: authenticate, read the company, read the version, return a structured  |
| 5.8.1 | 5.3#7, 5.4#1 | Retrieve the company record, its currency, its country and its fiscal year. |
| 5.10.1 | 5.4#7, 5.4#8 | Retrieve suppliers and customers with their identifiers and tax references. |
| 5.12.1 | 5.4#5, 5.4#6 | Retrieve cost centres and projects with their identifiers. |
| 5.18.1 | 5.6#1, 5.6#2, 5.6#5 | Implement submit (post) as a separate, approval-gated operation, never as a flag on create. |
| 5.18.2 | 5.4#11, 5.4#12 | Implement status retrieval for every object the adapter creates. |
| 5.19.1 | 5.5#6, 5.5#7, 5.6#7 | Define the mapping table: platform object, external doctype, external name, created at, last seen status. |
| 5.20.3 | 5.7#8, 5.10#9 | Prove that a repeated request does not create a second document on the Site. |
| 5.21.1 | 5.7#1, 5.7#2, 5.7#3, 5.7#4, 5.7#5, 5.7#6 | Classify every error the adapter can receive: validation, permission, period closed, duplicate, transport, ser |
| 5.21.3 | 5.7#9, 5.9#4 | Surface a failure to the workflow with enough detail for the agent to act, and never as a success. |
| 5.22.1 | 5.9#1, 5.9#5, 19.6#12 | Implement a health check per Site: reachability, authentication, version, last successful call. |
| 5.22.2 | 5.9#2, 5.9#3, 5.9#6, 5.9#7 | Record the health state and expose it to the console and the portal service status. |
| 5.23.2 | 5.10#2, 5.10#3, 5.10#4, 5.10#5, 5.10#6, 5.10#7 | Write an integration test suite that runs against that Site and creates, reads, submits and cancels real docum |
| 6.3.1 | 6.1#3, 6.2#1 | Write an installation template (script or IaC) that installs the chosen ERPNext and Frappe version reproducibl |
| 6.3.2 | 6.2#2, 6.2#3, 6.2#8 | Pin every version in the template, including the database and Python. |
| 6.5.1 | 6.4#1, 6.4#2, 6.4#4 | Implement site creation: name, database, admin user, initial company, currency, country. |
| 6.5.3 | 6.6#2, 6.6#4 | Record the Site's identifiers (site name, host, database name) on the platform record. |
| 6.5.4 | 6.4#8, 6.10#6 | Test a failed creation and prove it leaves no half-registered Site. |
| 6.7.1 | 6.4#6, 6.4#7 | Install the ERPNext application on the new Site. |
| 6.7.2 | 6.2#7, 6.4#5 | Set the company, chart of accounts template, currency, fiscal year and tax template from the client's onboardi |
| 6.8.1 | 6.5#1, 6.5#3, 6.5#4, 6.5#5, 6.5#6 | Create a dedicated API user per Site with the least-privilege role from 4.4.4. |
| 6.8.2 | 6.5#2, 6.5#7 | Generate the credential and store it through the secret store, never in the repository or a log. |
| 6.8.4 | 6.5#8, 6.7#8, 6.10#5 | Test that the API user cannot administer the Site and cannot read another Site. |
| 6.9.1 | 6.6#1, 6.6#3, 6.6#9 | Create the Site record on the platform with its client and legal entities. |
| 6.9.3 | 6.6#6, 6.6#7 | Map each legal entity to an ERPNext company and record the mapping. |
| 6.10.2 | 6.7#3, 6.7#4 | Restrict inbound access to the platform's egress addresses and the founder's admin path. |
| 6.11.1 | 6.1#9, 21.1#10 | Collect per-Site CPU, memory, disk, database size and request latency. |
| 6.12.1 | 6.8#1, 6.8#2, 19.11#3, 19.11#4 | Schedule a database and files backup per Site, at a stated frequency and time. |
| 6.12.2 | 6.8#3, 19.11#5 | Encrypt backups and store them off the Site host. |
| 6.12.4 | 6.7#6, 6.10#4, 21.3#4 | Prove that a backup of one Site contains no other Site's data. |
| 6.12.5 | 6.8#4, 19.11#6 | Record the retention period per backup class. |
| 6.13.1 | 6.8#6, 6.8#8, 6.8#9, 6.9#9, 19.11#9 | Document and script a full restore of one Site onto a clean host. |
| 6.14.1 | 6.9#7, 21.3#10 | Run one real upgrade on a non-customer Site and record every step. |
| 6.15.2 | 6.9#1, 6.9#2, 6.9#3, 6.9#4 | Record the provisioning state machine (requested, installing, configured, verified, active, failed). |
| 6.16.1 | 6.4#9, 6.9#5 | Define activation: the Site is verified, the client is onboarded, the API user works, the health check is gree |
| 6.16.2 | 1.4#6, 6.9#6, 6.9#8 | Define suspension: what stops (posting, agent runs, portal access), what continues (backups, reads for the fou |
| 6.18.1 | 6.10#1, 6.10#2 | Write an end-to-end test: request, provision, configure, verify, post one journal, suspend, restore, offboard. |
| 7.1.1 | 7.1#1, 7.1#2, 7.1#3 | Define the onboarding stages and the state each one leaves the client in. |
| 7.2.1 | 7.2#1, 7.2#3, 7.2#5 | Capture the legal name, registration number, tax identifier, address, and incorporation jurisdiction per legal |
| 7.2.4 | 7.2#6, 7.2#7 | Capture the group structure where one client has several entities and record the consolidation expectation. |
| 7.5.1 | 7.2#10, 7.6#3 | Capture the fiscal year start and end and configure the Site accordingly. |
| 7.6.2 | 7.6#4, 7.9#2 | Import it into the Site and verify the hierarchy. |
| 7.7.1 | 7.3#2, 7.3#7, 7.3#8, 7.4#3 | Capture the opening trial balance as at the cut-over date, per entity. |
| 7.8.1 | 7.3#3, 7.4#7, 7.4#8, 7.4#9 | Capture the prior-period statements the client will need for comparatives. |
| 7.11.1 | 7.4#5, 7.4#6 | Capture the supplier and customer lists with tax identifiers and payment terms. |
| 7.11.2 | 7.6#7, 7.6#8 | Import them into the Site and record the mapping. |
| 7.12.3 | 7.4#2, 7.4#4 | Record the statement source per account (file, feed, none). |
| 7.15.1 | 7.3#10, 7.3#11 | Capture the client's cost centres, branches and projects. |
| 7.15.2 | 7.6#5, 7.6#6 | Configure the dimensions on the Site. |
| 7.16.4 | 7.1#6, 7.5#7 | Record the extraction confidence and the validation decision as evidence. |
| 7.18.1 | 7.7#2, 7.7#6 | Capture the client-specific rules: tax codes, withholding, revenue cut-off, intercompany. |
| 7.19.1 | 7.8#1, 7.8#2, 7.8#3, 7.8#4, 7.8#5, 18.10#2, 18.10#3, 18.10#5 | Capture who approves what for this client: postings, payments, reports, master data changes. |
| 7.19.3 | 7.2#8, 7.8#6 | Record the client's named approvers and their authority limits. |
| 7.22.1 | 7.9#6, 7.9#7, 7.9#8 | Run one complete test cycle on the client's Site with synthetic transactions: extract, prepare, review, approv |
| 7.22.4 | 7.10#1, 7.10#2, 7.10#3 | Record the readiness checklist and who signed each line. |
| 7.23.3 | 7.10#5, 7.10#6, 7.10#7 | Activate the Site and the engagement. |
| 8.2.2 | 8.1#9, 8.4#1, 8.4#2, 8.4#3 | Enforce a maximum size and an allowed MIME set per type. |
| 8.2.3 | 8.2#1, 8.2#8 | Support multi-file upload with per-file status. |
| 8.2.4 | 8.2#3, 8.9#7 | Record the uploader, the time, the channel and the client on every document. |
| 8.3.3 | 8.2#4, 8.2#5, 8.2#6, 8.3#5, 8.7#3, 9.3#6 | Capture optional metadata: supplier, amount, date, period, entity. |
| 8.10.1 | 8.5#2, 8.5#3, 8.5#4 | Handle native PDFs, scanned PDFs and photographs. |
| 8.14.1 | 8.1#2, 8.1#3, 8.1#4, 8.1#5, 8.1#6, 8.1#7, 8.1#8 | Define the classes (invoice, receipt, statement, contract, payroll file, tax document, other). |
| 8.14.2 | 8.7#1, 8.7#6 | Classify every document and record the confidence. |
| 8.14.3 | 8.7#4, 8.7#5, 8.9#8 | Route each class to its workflow. |
| 8.15.1 | 8.6#1, 8.6#3, 8.6#4, 8.6#6, 8.6#7, 8.6#9, 8.6#10 | Extract the header fields: supplier, customer, invoice number, date, currency, totals, tax. |
| 8.20.1 | 8.6#2, 8.7#2, 9.3#5 | Match the extracted name and tax identifier against the Site's master data. |
| 8.21.2 | 8.8#5, 8.8#9 | Route every low-confidence, unmatched or contradictory document to a queue. |
| 8.23.2 | 8.9#2, 8.9#4, 8.9#5, 8.9#6 | Include the document id, version, checksum, extraction id, fields, evidence and confidence. |
| 8.24.1 | 8.10#1, 8.10#2, 8.10#3, 8.10#4, 8.10#5 | Assemble a test corpus of at least 30 real documents across the supported types and both languages. |
| 9.1.1 | 9.2#1, 9.2#2, 9.2#5 | Transcribe WF-01 from `docs/service-delivery-blueprint.md` Part 3 into an executable workflow definition with  |
| 9.1.3 | 9.2#4, 9.2#7 | Record the trigger, the inputs and the SLA per step. |
| 9.1.4 | 9.2#8, 9.2#9 | Record the exception paths and who resolves each. |
| 9.2.1 | 9.1#1, 9.1#2 | Define the transaction types in scope for the first cycle (for example supplier invoice, expense receipt, cust |
| 9.4.1 | 9.3#1, 9.3#2 | Configure FO-04 to consume the structured extraction output from workstream 8. |
| 9.7.1 | 9.1#4, 9.4#1, 9.4#2 | Give FO-03 the client's approved policy set from onboarding (7.9). |
| 9.8.1 | 9.4#4, 9.4#5, 9.5#1, 9.5#3, 9.5#4, 9.5#5, 9.5#8, 9.5#9, 9.5#10 | Define the journal the agent produces: lines, accounts, dimensions, currency, date, description. |
| 9.9.1 | 9.1#3, 9.3#8, 9.4#3 | Use the client's approved mapping (7.17) for every account code. |
| 9.10.3 | 9.1#5, 9.4#7 | Handle a foreign-currency document with the Site's rate policy. |
| 9.11.1 | 9.3#9, 9.5#6, 9.5#7 | Apply the dimension the document or the client rule requires. |
| 9.12.1 | 9.4#8, 9.5#2 | Create the draft through the existing draft path, with the balance check. |
| 9.15.1 | 9.6#1, 9.6#2, 9.6#3, 9.6#4, 9.6#5, 9.6#6, 9.6#7, 9.6#8, 9.6#9, 9.6#10 | Define RC-02's review checklist for a journal: evidence, accounts, tax, dimensions, balance. |
| 9.15.4 | 9.6#12, 9.10#11 | Prove a failed review returns the work to preparation with a reason. |
| 9.16.1 | 9.7#1, 9.7#2 | Route the reviewed journal to the approver the client's matrix names (7.19). |
| 9.16.2 | 9.7#3, 9.7#4, 18.10#7 | Bind the approval to the exact payload with a hash. |
| 9.17.1 | 9.8#1, 9.8#2 | Create the corresponding draft journal entry on the client's Site through the adapter. |
| 9.18.1 | 9.1#7, 9.8#5 | Implement `post_journal` for real, gated by an approved request and the posting kill switch. |
| 9.19.1 | 9.8#7, 9.8#9 | Retrieve the posted document from the Site and store its name, date and status as evidence. |
| 9.19.2 | 9.8#8, 9.9#8 | Refuse to mark a transaction posted without that retrieval. |
| 9.19.3 | 9.9#3, 9.9#5, 9.10#13 | Handle the lost-response case through status retrieval, not a blind retry. |
| 9.21.2 | 9.8#4, 9.10#12, 19.2#12 | Prove a replayed step produces no duplicate draft and no duplicate posting. |
| 9.22.1 | 9.9#1, 9.9#2, 9.9#4 | Define the recovery action for each failure point in the chain. |
| 9.24.2 | 9.10#2, 9.10#3, 9.10#4, 9.10#5, 9.10#6, 9.10#7, 9.10#8, 9.10#9, 9.10#10 | Record every artefact: document, extraction, draft, review, approval, Site document, confirmation, audit trail |
| 10.1.2 | 10.1#2, 10.1#3 | Define the trigger, the inputs and the SLA. |
| 10.2.1 | 10.2#1, 10.2#4, 10.2#5, 10.2#6 | Define the AP invoice record: supplier, reference, dates, currency, lines, tax, totals, status. |
| 10.3.1 | 10.3#1, 10.3#2, 10.3#3 | Match by tax identifier first, then by exact name, then by fuzzy name with review. |
| 10.3.3 | 10.3#4, 10.3#5, 10.3#6 | Route an unmatched supplier to a human decision with a proposal, never an automatic creation. |
| 10.5.1 | 10.4#1, 10.4#2, 10.4#3, 10.4#4, 10.4#5, 10.4#6 | Detect duplicates by supplier plus reference, by checksum and by amount plus date. |
| 10.5.2 | 10.4#7, 10.4#8 | Refuse a duplicate posting and record the decision. |
| 10.6.2 | 10.5#3, 10.5#5, 10.5#6 | Match invoice lines to order lines. |
| 10.9.1 | 10.6#1, 10.6#2, 10.6#3, 10.6#4, 10.6#5, 10.6#7 | Prepare the journal for the invoice using the client's accounts, tax and dimensions. |
| 10.10.1 | 10.7#1, 10.7#2, 10.7#3, 10.7#4, 10.7#5 | Compare the client's supplier statement against the Site's ledger. |
| 10.10.2 | 10.7#6, 10.7#7 | Record the differences and their causes. |
| 10.11.1 | 10.8#1, 10.8#2, 10.8#3 | Compute aging buckets from the Site's data, not from platform records. |
| 10.12.1 | 10.8#4, 10.8#6 | Produce the list of amounts due in the next period, by supplier and date. |
| 10.13.1 | 10.9#1, 10.9#5, 10.9#6 | Propose a payment run from approved, due items. |
| 10.13.2 | 10.9#2, 10.9#3, 10.9#4, 10.9#7 | Record the proposal, its approver and its constraints (cash position, terms). |
| 10.16.1 | 10.1#6, 10.2#8, 10.6#6 | Create the purchase invoice draft on the Site through the adapter. |
| 10.17.1 | 10.10#1, 10.10#2 | Build a test set of AP scenarios: simple, with tax, with discount, duplicate, unmatched, disputed. |
| 11.1.2 | 11.1#2, 11.1#3, 11.1#4 | Define trigger, inputs, SLA and owners. |
| 11.2.2 | 11.2#1, 11.2#5 | Prepare the invoice from the client's contract, sales data or instruction. |
| 11.2.3 | 11.2#3, 11.2#6, 11.2#7, 11.2#8, 11.3#3 | Validate the customer, currency, tax and payment terms. |
| 11.3.1 | 11.3#1, 11.3#4, 11.3#5 | Match by tax identifier, then name, with review on ambiguity. |
| 11.4.1 | 11.2#4, 11.4#6 | Capture the contract terms that drive billing: amount, frequency, milestones, escalation. |
| 11.5.1 | 11.4#1, 11.4#2, 11.4#3, 11.4#8 | Apply the client's revenue recognition policy per invoice line. |
| 11.6.1 | 11.4#4, 11.4#5 | Compute the deferred balance per invoice. |
| 11.7.1 | 11.5#1, 11.5#2, 11.5#3 | Match receipts to invoices by reference, amount and date. |
| 11.10.1 | 11.5#4, 11.5#5 | Detect a receipt below the invoice amount. |
| 11.11.1 | 11.6#1, 11.6#3, 11.6#4, 11.6#5 | Compare the customer's statement against the Site's ledger. |
| 11.11.2 | 11.6#6, 11.6#7 | Record the differences and their causes. |
| 11.11.3 | 11.6#2, 11.6#8 | Produce the reconciliation for review. |
| 11.12.1 | 11.7#1, 11.7#2, 11.7#3 | Compute aging from the Site's data with a recorded retrieval time. |
| 11.12.2 | 11.7#4, 11.7#5, 11.7#6 | Produce the aging report for the client. |
| 11.13.1 | 11.1#5, 11.7#7, 11.8#1, 11.8#2 | Define the follow-up sequence and its triggers. |
| 11.13.3 | 11.8#5, 11.8#6, 11.8#7 | Record the follow-up and its outcome. |
| 11.17.1 | 11.9#1, 11.9#2, 11.9#3, 11.9#4, 11.9#5 | Build the AR scenario set: recurring, milestone, credit note, short payment, unapplied cash. |
| 12.3.1 | 12.1#3, 12.1#4, 12.1#5, 12.1#6, 12.1#7, 12.1#8, 12.2#1, 12.2#2, 12.2#3, 12.2#4, 12.2#5 | Normalise dates, amounts, signs, currencies and descriptions. |
| 12.3.2 | 12.2#6, 12.4#2 | De-duplicate lines within a statement and across statements. |
| 12.4.1 | 7.7#7, 12.3#1, 12.3#2, 12.3#3, 12.3#4, 12.3#5, 12.3#6 | Match bank lines to ledger entries by amount, date window, reference and counterparty. |
| 12.5.2 | 12.3#8, 12.3#9 | Route low-confidence matches to review. |
| 12.6.2 | 12.4#4, 12.4#5, 12.4#7 | Require a decision for each: create an entry, match later, or escalate. |
| 12.7.2 | 12.4#1, 12.4#3, 12.4#6 | Explain the difference by category (timing, error, missing entry, bank charge). |
| 12.8.1 | 12.5#1, 12.5#2 | Prepare the reconciliation for a period and account. |
| 12.10.1 | 12.6#1, 12.6#2, 12.6#3 | Capture accruals from the client's policy and the period's activity. |
| 12.11.1 | 12.6#5, 12.6#6 | Capture prepayments and their amortisation schedule. |
| 12.12.1 | 12.7#1, 12.7#4, 12.7#5 | Capture the asset register (7.13) and the depreciation policy. |
| 12.12.2 | 12.7#6, 12.7#7, 12.7#8 | Compute the period's depreciation. |
| 12.12.4 | 12.7#2, 12.7#3 | Handle an addition, a disposal and a revaluation. |
| 12.12.5 | 12.7#10, 12.7#11 | Reconcile the net book value to the ledger. |
| 12.13.1 | 12.8#1, 12.8#2 | Identify intercompany balances across the client's entities. |
| 12.13.2 | 12.8#3, 12.8#4, 12.8#5, 12.8#6, 12.8#7, 12.8#8 | Reconcile them and record the difference. |
| 12.14.1 | 5.4#10, 12.9#1 | Retrieve the trial balance from the Site for a period. |
| 12.14.3 | 12.9#2, 12.9#3, 12.9#4, 12.9#5, 12.9#6, 12.9#7, 12.9#8, 12.9#9 | Analyse it for unusual balances and zero-activity accounts. |
| 12.15.1 | 12.5#4, 12.6#9 | Prepare an adjusting journal from an identified issue. |
| 12.17.1 | 12.10#1, 12.10#2, 12.10#3, 12.10#4, 12.10#5, 12.10#6, 12.10#7, 12.10#8 | Build the reconciliation scenario set: exact match, timing difference, missing entry, bank charge, foreign cur |
| 13.1.1 | 7.7#8, 13.1#1 | Transcribe WF-06 from the service delivery blueprint into a workflow definition for both month-end and year-en |
| 13.1.2 | 13.1#3, 13.1#5, 13.1#6 | Define the steps, owners, inputs and outputs per close type. |
| 13.2.1 | 13.1#4, 13.2#1, 13.2#2, 13.2#3, 13.2#5, 13.2#6 | Define the close calendar per client from the engagement terms. |
| 13.2.3 | 13.2#4, 13.2#7 | Notify the client of the inputs needed and their deadlines. |
| 13.3.1 | 13.3#1, 13.3#2, 13.3#6, 13.3#7 | Define the checklist items per close, with the evidence each requires. |
| 13.3.2 | 13.3#3, 13.3#4, 13.3#8 | Make each item owner-assigned and time-stamped. |
| 13.3.3 | 13.1#7, 13.1#8, 13.4#9, 13.8#8, 13.9#1 | Refuse to close with an open checklist item unless an approved exception exists. |
| 13.4.1 | 13.4#1, 13.4#2, 13.4#3, 13.4#4, 13.4#5, 13.4#6, 13.4#7, 13.4#8, 13.5#9 | Define the completeness checks: documents received against expected volume, unposted items, unapplied cash. |
| 13.5.2 | 13.5#2, 13.5#3, 13.5#4 | Require AP and AR subledgers reconciled to the control accounts. |
| 13.5.3 | 13.5#10, 13.8#2 | Record each reconciliation's review. |
| 13.6.1 | 13.5#5, 13.5#6, 13.5#7, 13.7#3, 13.7#4, 13.7#5 | Require the period's accruals, prepayment amortisation and depreciation to be posted. |
| 13.8.2 | 13.6#2, 13.6#3, 13.6#4, 13.6#5, 13.6#6, 13.6#7 | Review unusual balances, new accounts and zero-activity accounts. |
| 13.8.3 | 13.6#8, 13.8#3 | Record the review's findings. |
| 13.9.1 | 13.7#1, 13.7#2, 13.7#7, 13.7#8 | Prepare the adjustments the review identifies. |
| 13.9.2 | 13.7#9, 13.8#4 | Route them through review and approval. |
| 13.10.2 | 13.8#5, 13.9#2 | Require a resolution or an approved deferral per exception. |
| 13.11.1 | 13.3#5, 13.8#1, 13.8#6 | Define RC-01 and RC-02's close review. |
| 13.12.1 | 13.9#3, 13.9#4 | Route the close for the approvals the client's matrix requires. |
| 13.15.1 | 13.10#1, 13.10#2, 13.10#3, 13.10#4 | Produce the close pack: trial balance, reconciliations, adjustments, statements. |
| 13.16.1 | 13.10#5, 13.10#6 | Archive the close's evidence bundle immutably. |
| 14.1.1 | 14.1#1, 14.1#2, 14.1#3, 14.1#5 | Map each package to the reports it promises, with frequency and deadline. |
| 14.1.3 | 14.1#6, 14.1#7 | Record the client's specific requirements at onboarding. |
| 14.2.3 | 14.2#7, 14.2#8 | Forbid a computed figure with no source. |
| 14.3.1 | 14.2#1, 14.2#3, 14.3#6 | Define the mapping from the chart of accounts to balance sheet lines. |
| 14.7.1 | 14.1#4, 14.2#5, 14.3#8 | Support prior-period and prior-year comparatives from Site data or the captured history. |
| 14.8.1 | 14.4#3, 14.4#4, 14.4#5, 14.4#6, 14.4#7, 14.4#8, 14.4#9 | Define the ratio set and their formulas. |
| 14.10.1 | 14.5#1, 14.5#4, 16.7#8 | Define the management pack: P&L by dimension, cash, AR/AP, commentary. |
| 14.11.1 | 14.4#1, 14.4#2, 14.4#10, 14.5#5, 14.5#8 | Define what commentary the agent writes and what it must never assert without data. |
| 14.11.2 | 14.5#7, 14.5#9 | Require every claim in the commentary to cite the figure it refers to. |
| 14.12.1 | 14.3#5, 14.6#7 | Define the schedules a report needs (fixed assets, debt, tax, related parties). |
| 14.13.1 | 14.6#2, 14.6#5 | Reconcile every statement to the trial balance it came from. |
| 14.14.1 | 14.1#8, 14.6#1, 14.6#6 | Define RC-04's review checklist for statements. |
| 14.14.3 | 14.6#8, 14.9#8 | Record the decision with its evidence. |
| 14.15.1 | 14.7#1, 14.7#2, 14.7#4, 14.7#5, 14.7#7, 14.7#8 | Render the statements to PDF with the client's branding and the correct language. |
| 14.15.2 | 14.7#6, 14.7#9 | Record the renderer, the template version and the output hash. |
| 14.17.1 | 14.6#9, 14.8#10 | Version every report and keep prior versions retrievable. |
| 14.18.1 | 14.6#10, 14.8#1, 14.8#2, 14.8#4 | Route the report for review and approval. |
| 14.18.3 | 14.8#3, 14.8#5, 14.8#6 | Record publication with its time and actor. |
| 14.20.1 | 14.9#1, 14.9#2, 14.9#3, 14.9#4, 14.9#5 | Build a reporting scenario set: single entity, multi-entity, foreign currency, prior-period adjustment. |
| 15.1.1 | 15.1#3, 15.1#4, 15.1#5, 15.1#6 | Define the sources: bank statements, Site ledger, client-provided forecasts. |
| 15.1.3 | 15.1#1, 15.1#2 | Record the accounts covered and the ones excluded. |
| 15.2.1 | 15.2#1, 15.2#2, 15.2#3, 15.2#4, 15.2#5, 15.2#6, 15.7#4 | Compute the position per account and per currency from the latest statement and the ledger. |
| 15.2.3 | 15.2#7, 15.2#8 | Present the position with its staleness. |
| 15.2.4 | 15.7#1, 15.7#3 | Test a position where the statement is older than the ledger. |
| 15.3.3 | 15.7#2, 16.8#5 | Test a rate change between statement and report. |
| 15.4.1 | 15.3#8, 15.3#9 | Define the forecast horizon per package. |
| 15.4.2 | 15.3#5, 15.3#6, 16.3#8 | Build the forecast from receivables, payables and known commitments. |
| 15.4.4 | 15.3#10, 15.7#5 | Test the forecast against the following month's actuals. |
| 15.5.1 | 15.3#1, 15.3#3 | Derive expected receipts from AR aging and payment terms. |
| 15.6.1 | 15.3#2, 15.3#4, 15.4#2, 15.6#4 | Derive upcoming payments from AP aging and approved proposals. |
| 15.7.1 | 15.4#1, 15.4#5 | Compute the liquidity position over the horizon. |
| 15.7.2 | 15.4#4, 15.4#7 | Identify the minimum cash point and its date. |
| 15.8.2 | 15.4#3, 15.4#6, 15.4#8, 15.6#5 | Detect and escalate a projected shortfall. |
| 15.9.1 | 15.5#1, 15.5#2, 15.5#3, 15.5#4, 15.5#5, 15.5#6, 15.5#7 | Support scenarios: delayed receipts, early payments, currency movement. |
| 15.9.2 | 15.5#9, 15.7#6 | Record each scenario's assumptions and output. |
| 15.10.1 | 15.6#1, 15.6#2, 15.6#3 | Produce the treasury report for the client's package. |
| 16.1.1 | 16.1#1, 16.1#2, 16.1#3, 16.1#4, 16.1#5, 16.1#6, 16.1#7 | Define the budget dimensions: entity, period, account, cost centre, project. |
| 16.3.1 | 16.2#2, 16.3#1 | Use the closed periods from the Site as the baseline. |
| 16.4.1 | 16.2#3, 16.3#4 | Capture the assumptions: growth, pricing, headcount, inflation, currency. |
| 16.6.1 | 16.2#5, 16.2#6 | Build fixed and variable expense budgets. |
| 16.7.1 | 16.2#7, 16.2#8, 16.2#9 | Build budgets per cost centre and per project. |
| 16.8.1 | 16.2#10, 16.2#11 | Route the budget for review and approval. |
| 16.9.1 | 16.3#2, 16.3#3, 16.3#5, 16.3#6, 16.3#7 | Build the forecast from actuals plus assumptions, not from the budget alone. |
| 16.11.1 | 16.4#1, 16.4#5, 16.8#3 | Compute the variance by account, dimension and period. |
| 16.13.1 | 14.5#6, 16.4#3, 16.4#4 | Decompose the variance by price, volume and mix where the data allows. |
| 16.13.3 | 16.4#6, 16.4#8 | Require the analysis to state what it cannot explain. |
| 16.14.1 | 16.5#1, 16.5#7, 16.5#8 | Compute revenue and direct cost per customer. |
| 16.15.1 | 16.5#2, 16.5#3 | Compute revenue and cost per product or service line. |
| 16.16.1 | 16.5#4, 16.5#5 | Compute profitability per branch and per project. |
| 16.17.2 | 16.6#2, 16.6#3, 16.6#4, 16.6#5, 16.6#6 | Compute each scenario's effect on the statements. |
| 16.17.3 | 16.6#7, 16.6#8, 16.8#6 | Present the scenarios with their assumptions. |
| 16.18.1 | 16.5#10, 16.7#1, 16.7#2, 16.7#3, 16.7#4 | Define the insight set the agent produces (trends, outliers, risks). |
| 16.19.1 | 16.4#7, 16.7#6 | Record every input, assumption, version and calculation for each output. |
| 17.1.1 | 17.1#1, 17.1#2, 17.1#3, 17.1#4, 17.1#6, 17.1#7, 17.5#5 | Record which specialised services each engagement includes. |
| 17.3.1 | 17.2#2, 17.2#3 | Capture attendance and leave inputs per period. |
| 17.4.1 | 17.2#4, 17.2#5, 17.2#6 | Define the earnings and deduction components per client. |
| 17.4.2 | 17.2#7, 17.2#8 | Compute gross, deductions, employer contributions and net. |
| 17.5.1 | 17.2#9, 17.6#2 | Compare the period's payroll against the previous period. |
| 17.6.2 | 17.2#11, 17.5#1 | Prepare the payroll journal with its accounts and cost centres. |
| 17.7.1 | 17.2#12, 17.2#13 | Route payroll through independent review and the client's approval. |
| 17.9.1 | 16.5#9, 17.3#3, 17.3#4 | Classify costs as direct or indirect per client policy. |
| 17.11.1 | 17.3#7, 17.3#8, 17.6#4 | Compute unit cost where the client produces goods or services. |
| 17.13.2 | 17.4#2, 17.5#3 | Configure the tax codes on the Site. |
| 17.14.2 | 17.4#4, 17.4#5 | Collect the transaction data per period from the Site. |
| 17.15.1 | 17.4#6, 17.4#10 | Reconcile accounting profit to taxable profit with the adjustments. |
| 17.15.2 | 17.4#8, 17.4#9 | Compute the tax per the applicable rules, recording every rate and reference. |
| 17.16.1 | 17.4#12, 17.6#6 | Track the deadlines and escalate before they pass. |
| 17.16.2 | 17.1#5, 17.4#7, 17.4#13 | Require professional review of every tax computation. |
| 18.2.1 | 18.1#1, 18.1#2, 18.1#3 | Define each role's scope, inputs, outputs and authority from the workforce specification. |
| 18.3.2 | 18.2#2, 18.2#3, 18.2#4, 18.2#5, 18.2#6, 18.2#7, 18.2#8, 18.2#9, 18.2#10 | Review a sample against policy, evidence and mapping. |
| 18.3.4 | 18.11#1, 18.11#2 | Test a deliberately defective entry and prove the review catches it. |
| 18.4.1 | 18.3#1, 18.11#4 | Audit a sample of reconciliations for completeness and correctness. |
| 18.5.1 | 18.4#1, 18.4#2, 18.11#5 | Review statements against the trial balance and the disclosed policies. |
| 18.5.2 | 18.4#5, 18.4#6, 18.4#7 | Check comparatives, rounding and presentation. |
| 18.5.3 | 18.4#8, 18.4#9 | Record the review and its conclusion. |
| 18.6.1 | 18.5#1, 18.5#2 | Define the control set: segregation of duties, approval completeness, posting authority, master data change. |
| 18.6.2 | 18.5#3, 18.5#4, 18.5#5, 18.5#6, 18.5#7, 18.5#8 | Test each control on a schedule and record the result. |
| 18.6.3 | 18.5#9, 18.5#10 | Record a failed control as a finding with an owner and a date. |
| 18.7.1 | 18.6#1, 18.6#2, 18.6#4 | Define the anomaly rules: duplicate payment, unusual supplier, changed bank details, round amounts, after-hour |
| 18.7.3 | 18.6#10, 18.6#11 | Route a hit to a human investigation, never an automatic accusation. |
| 18.7.5 | 18.11#3, 18.11#6 | Test each rule with a seeded case. |
| 18.8.1 | 18.7#1, 18.7#2, 18.7#3, 18.7#6 | Define the regulatory questions the company must track per jurisdiction. |
| 18.8.3 | 18.7#4, 18.7#5 | Record each finding with its source, its date and its applicability. |
| 18.10.1 | 18.8#1, 18.8#2 | Define the personal data the platform holds and where. |
| 18.10.2 | 18.8#3, 18.8#4 | Define the lawful basis and the retention per data class. |
| 18.11.1 | 18.6#8, 18.9#1, 18.9#2, 18.9#4 | Define severity levels and their response times. |
| 18.11.2 | 18.9#3, 18.9#5, 18.9#6 | Route each severity to its owner and its escalation path. |
| 18.11.3 | 18.9#7, 18.9#8, 18.9#9, 18.11#9 | Record the escalation and its resolution. |
| 18.11.4 | 18.11#8, 19.10#6 | Test an unacknowledged critical exception and prove it escalates. |
| 18.12.1 | 18.1#7, 18.7#9, 18.10#1, 18.10#4 | Define which outputs require a qualified human's approval (tax, statutory accounts, payroll). |
| 18.14.1 | 18.10#6, 18.11#7, 18.11#10 | Write a test that a producer cannot review its own work, for each review type. |
| 19.1.1 | 19.1#1, 19.1#2, 19.1#3, 19.1#4, 19.1#5, 19.1#7, 19.1#8, 19.4#3, 19.5#2 | Record per run: instance, role, version, client, engagement, model, tokens, tool calls, outcome. |
| 19.1.2 | 19.1#10, 19.1#11, 19.4#4, 19.7#3, 19.7#4, 19.7#5 | Record per tool call: name, category, approval reference, result. |
| 19.2.1 | 19.1#6, 19.1#12, 19.2#2, 19.2#9 | Record every task and workflow transition with its actor and time. |
| 19.2.3 | 19.1#9, 19.2#10 | Record the failure point of a failed run explicitly. |
| 19.4.1 | 19.3#1, 19.3#2, 19.3#5, 19.3#6, 19.3#9, 19.5#3 | Define the metrics: runs, success rate, average duration, tool calls per run, review rejection rate. |
| 19.5.1 | 19.4#1, 19.4#2 | Record tokens per run, per model, per client. |
| 19.6.1 | 19.4#5, 19.4#6, 19.4#8, 19.4#9, 21.8#8 | Extend cost attribution to workflow and client level, not only instance. |
| 19.7.3 | 19.2#7, 19.5#7, 19.10#5 | Escalate a breach. |
| 19.8.1 | 19.6#1, 19.6#2, 19.6#10 | Aggregate Site health: reachability, latency, version, last error. |
| 19.8.2 | 19.6#11, 19.10#3 | Alert on a degraded or unreachable Site. |
| 19.9.2 | 19.7#2, 19.7#6, 19.7#7, 19.7#8, 19.7#9, 19.7#10 | Record failures, retries and their outcomes. |
| 19.11.1 | 19.8#1, 19.8#3, 19.8#9, 21.2#10 | Add a tenant-scoped, permission-gated audit read endpoint with pagination and filters (closes F-07). |
| 19.12.1 | 19.2#1, 19.2#3, 19.2#4, 19.2#5, 19.2#6, 19.9#1, 19.9#2, 19.9#3, 19.9#4, 19.9#5, 19.9#6, 19.9#7, 19.9#8, 19.9#9, 19.9#10, 19.9#12 | Build the founder dashboard: clients, Sites, workflows, exceptions, costs, SLA, incidents. |
| 19.13.1 | 19.9#11, 19.10#1, 19.10#2, 19.10#7, 19.10#8, 19.10#9 | Define the alert catalogue with severity and owner. |
| 19.14.1 | 19.6#9, 19.11#1, 19.11#2 | Monitor platform and Site backups for success and age. |
| 19.16.1 | 19.12#1, 19.12#2, 19.12#3, 19.12#4, 19.12#5, 19.12#6, 19.12#7, 19.12#8, 19.12#9, 19.12#10 | Write a runbook per recurring operation: provisioning, upgrade, restore, incident, offboarding. |
| 20.1.1 | 20.1#2, 20.2#1, 20.8#1 | Move or copy the founder application to its own build entry with its own output. |
| 20.1.4 | 20.8#7, 20.8#8, 20.8#9 | Record the build artefact and how it is verified. |
| 20.2.1 | 20.1#3, 20.2#2, 20.2#3, 20.7#1 | Client management screens with lifecycle state. |
| 20.2.3 | 20.2#5, 20.2#6, 20.7#3, 20.7#12 | Agent registry and workforce views with scope and instance binding. |
| 20.2.4 | 20.2#7, 20.2#8, 20.7#4 | Task and workflow views with traces. |
| 20.2.5 | 20.2#9, 20.7#5 | Approval centre with the five queues. |
| 20.2.7 | 20.2#10, 20.7#7, 20.7#8 | Cost monitoring per client, agent and workflow. |
| 20.2.9 | 20.2#11, 20.2#12, 20.7#2, 20.7#10 | Central monitoring view. |
| 20.4.1 | 20.4#1, 20.4#5 | Define the portal's identity provider and its separation from the admin's. |
| 20.4.2 | 20.5#4, 20.9#5 | Bind every portal identity to exactly one client. |
| 20.4.4 | 20.4#9, 20.9#2 | Test a portal identity attempting an admin route. |
| 20.6.1 | 8.2#9, 20.3#5, 20.6#1 | Show what arrived, what is processing, what needs the client. |
| 20.6.2 | 20.6#3, 20.6#4 | Show open exceptions the client must resolve. |
| 20.8.1 | 20.3#6, 20.6#5 | Show journals only where the client's permission allows. |
| 20.8.2 | 20.3#7, 20.6#8, 20.6#9 | Show released reports with their issuance and review states distinct. |
| 20.9.2 | 20.3#8, 20.6#6, 20.9#8 | Client approvals with the payload they approve visible. |
| 20.10.1 | 20.4#2, 20.4#3, 20.4#8 | Independent authentication and sessions per application. |
| 20.10.2 | 20.5#1, 20.5#2 | Application-specific permissions, with no shared session token across applications. |
| 20.10.3 | 20.1#4, 20.5#3 | Tenant context enforced server-side on every request, regardless of which application called. |
| 20.10.4 | 20.4#4, 20.8#4, 20.8#5 | API security: CORS restricted per application origin. |
| 20.11.1 | 20.4#6, 20.4#7, 20.5#8, 20.9#1, 20.9#3, 20.9#4 | Test that an admin token cannot be used on a portal-only endpoint and vice versa. |
| 20.11.3 | 20.1#5, 20.5#7, 20.9#6, 20.9#10 | Test that a portal user cannot read another client's document, report or ticket. |
| 20.11.5 | 20.2#13, 20.3#12 | Record the results. |
| 21.1.1 | 21.1#1, 21.1#2, 21.1#5, 21.1#6, 21.1#7, 21.1#8 | Define development, test, staging and production, each with its own data. |
| 21.4.1 | 20.5#6, 21.2#6 | Re-run the RLS catalogue walk and record the count of covered tables. |
| 21.5.1 | 21.3#1, 21.3#7 | Verify each production Site's version, TLS, backup and health configuration. |
| 21.5.2 | 21.3#5, 21.3#6 | Verify the API user's least privilege on each Site. |
| 21.6.2 | 21.3#8, 21.3#9 | Run a per-Site restore drill with verification. |
| 21.7.1 | 21.4#2, 21.4#3, 21.4#4, 21.4#5, 21.4#6, 21.4#7, 21.4#8, 21.4#12, 21.4#13, 21.4#14, 21.4#16 | Run a full cycle per client: document, journal, approval, posting, close, report, delivery. |
| 21.8.1 | 21.3#2, 21.5#1, 21.5#2 | Provision two real Sites for two synthetic clients. |
| 21.8.2 | 21.5#3, 21.5#5 | Run the same workflows for both in parallel. |
| 21.8.3 | 21.5#6, 21.5#7, 21.5#8, 21.5#9 | Prove no data, credential, cost or report crosses. |
| 21.9.1 | 21.7#3, 21.7#4 | Run many agent runs across clients simultaneously. |
| 21.10.1 | 18.8#10, 21.2#3, 21.5#10 | Attempt access with a forged client id in every body and query. |
| 21.11.1 | 21.6#1, 21.6#2 | Take one Site offline and prove other clients continue. |
| 21.12.1 | 21.6#4, 21.6#5, 21.6#6, 21.6#8 | Kill a worker mid-run and prove recovery. |
| 21.14.1 | 21.1#9, 21.7#11 | Define the load target per customer tier. |
| 21.14.2 | 21.7#1, 21.7#2, 21.7#5 | Run a load test on documents, agent runs and report generation. |
| 21.14.3 | 21.7#6, 21.7#7, 21.7#8, 21.7#9, 21.7#10 | Record the latency and the saturation point. |
| 21.15.1 | 21.2#8, 21.2#9 | Run an authenticated vulnerability scan of both applications and the API. |
| 21.17.1 | 21.8#1, 21.8#4, 21.12#5 | Compute AI operating cost per client per month from usage records. |
| 21.17.2 | 21.8#2, 21.8#3 | Compute hosting cost per client per month. |
| 21.17.3 | 21.8#10, 21.8#11 | Compute package profitability and record the margin. |
| 21.18.2 | 21.4#1, 21.9#2, 21.9#3, 21.9#4 | Onboard the pilot client through workstream 7. |
| 21.18.3 | 21.9#5, 21.9#6, 21.9#7, 21.9#8, 21.9#9 | Run one full month of operations. |
| 21.18.4 | 21.9#10, 21.9#11, 21.9#12 | Record every human intervention and every failure. |
| 21.19.2 | 21.10#1, 21.10#2, 21.10#3, 21.10#4, 21.10#5, 21.10#6, 21.10#7, 21.10#8, 21.10#9 | Run the acceptance scenarios with the client. |
| 21.19.3 | 21.10#10, 21.10#11 | Record the client's sign-off or the gap list. |
| 21.20.1 | 21.11#1, 21.11#2, 21.11#3, 21.11#4, 21.11#5, 21.11#6, 21.11#7, 21.11#8, 21.11#9 | Assemble the Gate E evidence pack. |
| 21.20.2 | 21.11#10, 21.12#12 | Have the founder review and sign it. |
| 21.21.3 | 21.12#2, 21.12#4, 21.12#7, 21.12#8, 21.12#9, 21.12#10 | Add clients one at a time, with the isolation and recovery evidence re-run each time. |
| 21.21.4 | 21.7#12, 21.12#11 | Record the capacity threshold at which infrastructure must scale. |

## What this does not claim

A verdict says the content is carried by the item named; it does not say the item is done. Every task in the file is unchecked and the gate table is unchanged. Where a consolidated item's text does not enumerate every original detail, the group table shows it and the item stands as written rather than being padded with a restatement.

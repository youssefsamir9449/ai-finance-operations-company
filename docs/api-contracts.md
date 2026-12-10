# API contracts: the reporting pair and the finance verbs

TIS-001 Part 6 defines the API surface; this note records the exact shape of the
contracts added in Milestone 8, and the one place where the API and the database
deliberately use different names.

## Review state and publication state

A report has two independent states, never one enum. The Founder's decision of
9 December 2026 kept the build pack's column names and set the API's names, with
the translation in a single layer.

| API field | Database column | Values |
|---|---|---|
| `review_status` | `finance.reporting_runs.validation_status` | `draft`, `pending_review`, `validated`, `rejected` |
| `publication_status` | `finance.reporting_runs.release_status` | `draft`, `released` |

Rules that hold this in place:

* **One translation layer.** `ReportingRunOut` in
  `backend/app/modules/reporting/router.py` is the only place the two columns
  are read into the two API fields. No other module exposes either name pair.
* **The contract carries the API names.** `GET /openapi.json` publishes
  `review_status` and `publication_status` on `ReportingRunOut`; the column names
  appear nowhere in the schema of a reporting endpoint.
* **A test enforces it.** `tests/test_reporting.py` walks the real bodies of
  every reporting endpoint and the published OpenAPI schema and fails if either
  column name appears. See
  `test_no_reporting_response_exposes_the_database_column_names` and
  `test_the_published_contract_uses_the_api_names_only`.
* **One deliberate exception.** `docs.document_extractions.validation_status` is
  a different column of a different table - the review of one extraction, not
  the review of a report. The document endpoints keep the pack's name for it,
  and the guard test excludes the `Extraction*` schemas by name.

The same mapping is recorded per column in `docs/data-dictionary.md`.

### The reporting endpoints

| Method | Endpoint | Body | Returns |
|---|---|---|---|
| GET | `/clients/{id}/reporting-runs` | - | `ReportingRunOut[]` |
| POST | `/clients/{id}/reporting-runs` | `report_type`, `reporting_period`, `reporting_currency`, ... | `ReportingRunOut` (201, both states `draft`) |
| GET | `/reporting-runs/{id}` | - | `ReportingRunOut` |
| POST | `/reporting-runs/{id}/submit-review` | - | `ReportingRunOut` (`review_status` -> `pending_review`) |
| POST | `/reporting-runs/{id}/validate` | `status`: `validated` or `rejected`, `reason` | `ReportingRunOut` |
| POST | `/reporting-runs/{id}/release` | `approval_request_id` | `ReportingRunOut` (`publication_status` -> `released`) |

`validated` means the report passed technical and quality review. It is not
final approval: release still needs an approved approval request that names the
report, and the refusal message says exactly that.

## Posting confirmations

| Method | Endpoint | Returns |
|---|---|---|
| GET | `/journal-drafts/{id}/posting-confirmation` | `journal_draft_id`, `posted`, `external_posting_id`, `journal_status`, `confirmation_hash`, `verified_at` |
| POST | `/journal-drafts/{id}/posting-confirmation` | the same shape, after recording `external_posting_id` against an approved request |

`confirmation_hash` is the sha256 of the draft's accounting content, so a caller
who keeps it can re-check it later. It excludes the external posting reference,
so a confirmation taken before the posting still verifies after it.

*What the confirmation is and is not (annotation added 2026-12-11): the POST
records a caller-supplied `external_posting_id` against an approved request. No
call leaves the process, no accounting system is contacted, and nothing verifies
the reference against one. `posted: true` therefore means "a person stated this
was posted", and `confirmation_hash` proves only that the local draft did not
change — never that an external posting exists. Under the accepted architecture
the bar is higher (Gate C in `docs/master-implementation-checklist.md`): the
customer's ERPNext Site's posted document name, its posting date, and a
confirmation retrieved from that Site. Until the ERPNext adapter exists, no
posting confirmation from this API is evidence of an actual posting, and no
document may describe it as one.*

## Documents (TIS-001 Part 6.10)

| Method | Endpoint | Notes |
|---|---|---|
| POST | `/documents/upload` | records metadata, returns a 15-minute `PUT` ticket |
| GET | `/documents` | optional `client_id` filter; tenant scoped |
| GET | `/documents/{id}` | metadata |
| PUT | `/documents/{id}/content?token=...` | the ticket is the authority; no bearer token |
| POST | `/documents/{id}/download-url` | mints a 15-minute `GET` ticket |
| GET | `/documents/{id}/content?token=...` | streams the bytes behind the ticket |
| POST | `/documents/{id}/extract` | queues an extraction (no model call) |
| POST | `/documents/{id}/validate` | `decision`: `validated` or `rejected` |
| GET | `/documents/{id}/versions` | versions, newest last |

## Prepared transactions and promotion

| Method | Endpoint | Notes |
|---|---|---|
| GET | `/clients/{id}/transaction-drafts` | prepared transactions |
| POST | `/clients/{id}/transaction-drafts` | `transaction_status` is `staged`; the six values are the founder's (migration `0025`) |
| GET | `/transaction-drafts/{id}` | one prepared transaction |
| POST | `/transaction-drafts/{id}/evidence` | attach the source document |
| POST | `/transaction-drafts/{id}/promote` | `approval_request_id`; needs an approved request naming the transaction |
| GET | `/account-code-mappings` | the rules in force; empty until supplied |
| POST | `/account-code-mappings` | record one rule |
| GET | `/journal-drafts/{id}/evidence` | every line with its document, or null |
| POST | `/journal-drafts/{id}/lines/{line_id}/evidence` | point one line at its document |

## Reporting runs: the two names

The columns keep the build pack's names (`review_status`, `release_status`). The
API exposes `review_status` and `publication_status`, and the translation happens
in exactly one place, `ReportingRunOut` in `app/modules/reporting/router.py`. A
test fails if either raw column name appears in a reporting response, and another
fails if the published contract mentions the wrong pair.

`publication_status = released` means the report was **issued inside the system**.
It does not mean the client received it: sending is a separate step that is not
built, and there is no field that claims delivery.

## Prepared transactions: transaction_status

`staged` (default, NOT NULL) -> `mapping_required` | `ready_for_promotion` ->
`promoted`, or `rejected` / `cancelled`. There is no `posted`: posting is a state
of the journal entry, not of the prepared transaction. The database enforces both
the NOT NULL and the value list (migration `0025`).

Promotion creates a journal **draft** and nothing else. Posting needs its own
approved request, and a requester may not decide their own approval. The draft's
own `posted` state, when it appears, is the recorded attestation described under
Posting confirmations — the platform itself posts nothing, and under the
accepted architecture the posting happens in the customer's ERPNext Site.

## Documents: the scan gate

A file is `pending_scan` from the moment its bytes land. `POST
/documents/{id}/scan` moves it to `clean` or `quarantined`; with no scanner
provisioned the call returns 503 and the file stays `pending_scan`. Extraction is
refused for anything that is not `clean`, and a quarantined file is kept, not
deleted.

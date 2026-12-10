# Reporting states, posting confirmations, and the document verbs

Milestone 8. Two claims from TIS-001 Part 21 F and the Part 6.10 document API
group are now code with tests behind them, not prose.

Provenance: TIS-001 Part 21 F ("Reports have review and delivery states",
"Posting confirmations are verifiable"), Part 6.10 (document endpoints), Part 7.3
(an approval is bound to the exact action). DBI-001 Part 12 owns the tables;
nothing here adds a table or a column.

## 1. Reporting: review and delivery (`app/modules/reporting/router.py`)

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/clients/{client_id}/reporting-runs` | List one client's reports |
| POST | `/clients/{client_id}/reporting-runs` | Open a report in review |
| GET | `/reporting-runs/{id}` | Retrieve one report |
| POST | `/reporting-runs/{id}/submit-review` | Send a report for review |
| POST | `/reporting-runs/{id}/validate` | Record the review decision |
| POST | `/reporting-runs/{id}/release` | Release it to the client |

Every path goes through `ensure_tenant_access`, so a client user sees only their
own tenant's reports and gets 404 for anything else.

### The states (Founder decision, 2026-12-09)

Two separate fields, never one enum. The column names come from the build pack
and are kept so the schema does not diverge from it; the semantics are the
founder's:

| API field | Column in the database | Values |
|---|---|---|
| `review_status` | `finance.reporting_runs.validation_status` | `draft`, `pending_review`, `validated`, `rejected` |
| `publication_status` | `release_status` | `draft`, `released` |

They are the same two fields the pack defines; only the names differ, and the
Founder's decision of 9 December 2026 is to keep the pack's column names with no
rename migration. The API exposes `review_status` and `publication_status` and
never the column names: the translation lives in one model (`ReportingRunOut`),
it is written out in `docs/api-contracts.md` and per column in
`docs/data-dictionary.md`, and two tests fail if a raw column name reaches a
response body or the published schema. `docs.document_extractions.validation_status`
is a different column of a different table and keeps its pack name.

`publication_status = released` means the report was issued inside the system, not
that the client received it: delivery, sending the report out, is a separate step
that is not built, and no field claims it.

Lifecycle, as he stated it:

1. a new report is a draft (review `draft`, publication `draft`);
2. sending it for review puts it in `pending_review` (`POST
   /reporting-runs/{id}/submit-review`; the pack does not name this verb, so the
   path is this project's choice);
3. passing review gives `validated`; failing gives `rejected`;
4. a rejected report stays unreleasable until it is corrected and re-reviewed -
   `submit-review` accepts a rejected report and moves it back to
   `pending_review`;
5. release happens only after validation **and** the recorded approvals of
   whoever holds that authority.

### Validated is not released

`validated` means the report passed technical and quality review. It is not
final approval, and it does not mean the client has the report. Release stays
conditional on the recorded approvals, and the refusals say so in those terms:

* not validated: "the report is not validated (draft); validated means the
  report passed technical and quality review; it is not final approval, and
  release needs the recorded approvals of whoever holds that authority";
* validated but no approved approval request: the same sentence appears in the
  `APPROVAL_REQUIRED` message, with the request's actual status.

Other enforced refusals: validating a report that was never sent for review
(409 `RULE_VIOLATION`), sending a report for review twice (409 `CONFLICT`),
validating an already validated report (409 `CONFLICT`), releasing twice (409
`CONFLICT`), and sending a released report back for review (409 `CONFLICT`).

### Posting confirmations

`GET /journal-drafts/{id}/posting-confirmation` returns the draft's posting
state and a `confirmation_hash`: the sha256 of the draft's accounting content
(identity, reference, date, currency, totals, and every line in line order).

What makes it verifiable: the hash is computed from stored rows, so a caller who
keeps it can re-request the confirmation later and compare. The same draft gives
the same hash every time, and any change to a line or a total changes it. The
hash deliberately excludes `external_posting_id`, so a confirmation kept before
the posting still verifies after it.

`POST /journal-drafts/{id}/posting-confirmation` records the external reference.
Posting is restricted: it needs an approved, unexpired approval request that
targets this exact draft. A second, different posting reference on the same
draft is refused (409 `CONFLICT`).

*(Annotation added 2026-12-11: what this records is a human-supplied reference, not a verified event — no call leaves the process and no accounting system is contacted, so `posted` here means "a person stated this was posted" and the hash proves only that the local draft did not change. Under the accepted architecture the bar is Gate C in `docs/master-implementation-checklist.md`: the customer's ERPNext Site's posted document name, its posting date, and a confirmation retrieved from that Site. The same caveat is recorded in `docs/api-contracts.md` and in the scope notice of `docs/dbi-001.md`.)*

## 2. Document verbs (TIS-001 Part 6.10)

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/documents/upload` | Initiate a secure upload |
| GET | `/documents` | List authorized documents |
| GET | `/documents/{id}` | Retrieve document metadata |
| PUT | `/documents/{id}/content` | Receive the bytes (ticket only) |
| POST | `/documents/{id}/download-url` | Mint a short-lived download link |
| GET | `/documents/{id}/content` | Stream the content (ticket only) |
| POST | `/documents/{id}/extract` | Request extraction |
| POST | `/documents/{id}/validate` | Record the decision on an extraction |
| GET | `/documents/{id}/versions` | Retrieve versions |

### Upload and download tickets

Part 6.10 requires short-lived authorized access URLs or secure backend
streaming. Both are implemented (`app/modules/documents/uploads.py`):

* a ticket is `{expiry}.{tenant}.{hmac_sha256}` over
  `purpose:document:tenant:expiry`, so it names one document, one tenant and one
  purpose (`upload` or `download`);
* `POST /documents/upload` records the metadata as `awaiting_upload` and returns
  a 15-minute `PUT` ticket; the bytes arrive through it, and the document moves
  to `uploaded` with the sha256 of what actually landed;
* the ticket carries the tenant, and the content endpoints set the session's row
  level security scope from it before reading anything, so the database still
  decides whether the row is visible;
* a ticket that expired, was tampered with, or belongs to another document or
  purpose is refused (401); a download ticket cannot be used to upload.

`DOCUMENT_STORAGE_PATH` (default `var/documents`, git-ignored) holds the bytes.
That is the only piece that changes when the object store exists.

### Extraction and validation

`POST /documents/{id}/extract` queues extraction: it refuses a document with no
stored content (409), refuses a second request while one is pending (409), and
records a `pending` extraction row, moving the document to
`extraction_requested`.

**It does not extract anything.** Extraction is a model call, and no model key is
provisioned, so the endpoint records the queued request that the runtime will
pick up. Nothing here calls a model or spends anything.

`POST /documents/{id}/validate` records `validated` or `rejected` on a pending
extraction (409 when there is none, 404 when the named extraction belongs to
another document, 409 when it has already been decided).

## 3. Prepared transactions and the evidence link

TIS-001 Part 21 F: "Transaction drafts can be created" and "Journal drafts are
linked to evidence". `finance.transaction_staging` already existed with no API;
these are its verbs.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/clients/{client_id}/transaction-drafts` | List one client's prepared transactions |
| POST | `/clients/{client_id}/transaction-drafts` | Prepare a transaction |
| GET | `/transaction-drafts/{id}` | Retrieve one |
| POST | `/transaction-drafts/{id}/evidence` | Attach the document it came from |
| GET | `/journal-drafts/{id}/evidence` | Each journal line with its document |
| POST | `/journal-drafts/{id}/lines/{line_id}/evidence` | Point one line at its document |

Rules enforced: a draft never posts anything; it is created `staged`, the
column being NOT NULL with that default (migration `0025`), and its status
moves only through the founder's six values - `staged`, `mapping_required`,
`ready_for_promotion`, `promoted`, `rejected`, `cancelled` - with `posted`
refused by the database, because posting is a state of the journal entry, not
of the prepared transaction; the amount must be positive; and any document a
draft or a journal line points at must belong to the same client (404
otherwise, so another tenant's document is not disclosed). A journal line's
`source_reference` is checked on creation as well as through the link endpoint,
and the link endpoint refuses a line that belongs to a different draft.

## 4. Staging-to-journal promotion (controlled action)

A prepared transaction becomes one balanced journal draft, deterministically and
with no model call.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/account-code-mappings` | The mapping rules in force |
| POST | `/account-code-mappings` | Record one rule (data, not code) |
| POST | `/transaction-drafts/{id}/promote` | Promote one prepared transaction |

### The mapping is data, and it ships empty

`finance.account_code_mappings` (migration 0024) holds one row per side of the
entry:

* `client_id` - the tenant the rule belongs to; NULL means every client;
* `currency` - NULL means every currency;
* `source_field` + `source_value` - which field of the prepared transaction the
  rule is keyed on, and the value it must hold. The only fields accepted are
  `proposed_account_code` and `transaction_type`, both from DBI-001 Part 12;
* `side` - `debit` or `credit`;
* `account_code` - the account the rule maps to;
* `source_reference` - provenance, when a document states the rule.

Nothing is seeded. No reference document states a chart of accounts for any
client, so the table is created empty and the promotion refuses until someone
supplies rules.

*(Annotation added 2026-12-11: the column list above is the migration-0024 shape,
superseded by `0031_mapping_rules_v2` — proposal 0001, applied: the approved key
is `entity_id` + `transaction_type` + `proposed_account_code`, the debit and
credit accounts are separate columns, rules carry a draft / approved / retired
lifecycle with `created_by` NOT NULL and creation separated from approval, and
uniqueness is a partial index over `draft` and `approved` only. The mechanism
still ships empty and promotion still refuses until rules exist. The current
shape is in `docs/data-dictionary.md`; the superseded proposal text is
`docs/proposals/0001-account-code-mapping-key.md`.)*

### Resolution, and what it refuses

Most specific first: this client and this currency, this client only, this
currency only, then the rule that applies to everyone. The debit and the credit
rule for one key always come from the same level, so a pair is never assembled
from two different rules.

Refusals, each with a test:

* no rule for the key: 409 `RULE_VIOLATION`, with `missing_sides` naming which
  side is absent and `mappings_configured` counting what exists;
* two keys of the same transaction resolving to different account pairs: 409
  `RULE_VIOLATION`, ambiguous, refused rather than guessed;
* a prepared transaction with no positive amount or no currency: 409
  `RULE_VIOLATION`;
* no approved approval request naming this prepared transaction (pending,
  rejected or expired): 409 `APPROVAL_REQUIRED`; naming another target: 409
  `RULE_VIOLATION`; not existing: 404;
* a second promotion of the same prepared transaction: 409 `CONFLICT`, with the
  journal draft id it already produced (`transaction_staging.journal_draft_id`,
  added in migration 0024).

The entry it builds carries the evidence forward: both lines take the prepared
transaction's `document_id` as their `source_reference`, so the journal draft is
linked to evidence the moment it exists.

### What the founder has to supply

The exact rule set, stated so it can be answered without reading code:

1. **Key field.** Should a rule be keyed on `transaction_type`, on
   `proposed_account_code`, or on both (and if both, which one wins when a
   transaction carries both and they disagree - today that is refused as
   ambiguous)?
2. **Debit and credit per key.** For each key value, which account code is
   debited and which is credited? Nothing here knows a chart of accounts.
3. **Scope.** Are rules per client, per currency, or shared? The table supports
   all three, with the specificity order above; which one he wants to use is his
   call.
4. **Missing mapping.** Today the promotion refuses and names the missing side.
   Does he want that, or a fallback account, or a queue for a human to map it?
5. **What happens after promotion.** The journal draft is created as
   `journal_status = draft`, and whether it then needs a separate posting
   approval is open. The other half of this question is settled: the prepared
   transaction does record a status, `staged` on creation and then one of the
   founder's six values (migration `0025`). Recording that status is not a
   posting approval, so nothing here posts anything.

## 5. What is proven

* `python3 -m pytest -q` in `backend/`: **234 passed, 1 skipped**.
  `tests/test_reporting.py` (19), `tests/test_documents_api.py` (16),
  `tests/test_transaction_drafts.py` (11) and `tests/test_promotion.py` (12)
  cover every refusal path above against a real PostgreSQL with row level
  security on. The promotion tests supply their own mapping rules through a
  test-only fixture with obviously fake account codes; no real chart of accounts
  is asserted anywhere.
* A live run over HTTP on a scratch database (`/tmp/verify/reporting_docs.py`):
  report opened in `pending_review`/`draft`; release refused before validation
  (409 `RULE_VIOLATION`); approved request; `validated`; released with a real
  `released_at`; re-validation refused (409 `CONFLICT`); posting confirmation
  computed, posting refused without approval, then recorded with the hash
  unchanged before and after; a 2,015-byte PDF uploaded through its ticket, its
  sha256 stored, downloaded back byte-identical through a short-lived link,
  version 1 listed, extraction requested, then validated; a transaction draft
  created with no status, evidence attached to it, a journal draft created with
  its first line already pointing at the document, and the evidence view
  returning that document name for line 1 and null for line 2; a report walked
  draft -> pending_review -> validated -> released; a test-only debit and credit
  rule recorded through the API, a prepared transaction promoted into a two-line
  balanced entry, a second promotion refused 409 `CONFLICT`, and a promotion
  with no rule refused 409 `RULE_VIOLATION` naming both missing sides.

## 6. Not proven, and why

* **Real object storage.** Content goes to a filesystem path. Backblaze B2 is not
  provisioned and nothing was spent.
* **Actual extraction.** No model call is made and no key exists, so no fields
  are extracted from any document. The queue and the review step are real; the
  extraction is not.
* **The mapping itself.** The mechanism is proven with fixture rules. No real
  chart of accounts exists for any client, so no real transaction can be
  promoted yet: the table is empty and the promotion refuses, which is the
  intended behaviour until the founder supplies rules.
* **Report delivery.** `release` records the publication state
  (`publication_status`) and the release time.
  It does not render a report, produce a PDF, or send anything to the client;
  those need a rendering step and a delivery channel that are not built.
* **Upload scanning.** No malware scan or format validation beyond size and
  checksum.
* **Signed links against a CDN or object store.** The tickets are minted and
  verified by this backend. A real presigned URL from a storage provider is
  unproven until that provider exists.

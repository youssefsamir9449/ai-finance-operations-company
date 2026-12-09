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
| POST | `/reporting-runs/{id}/validate` | Record the review decision |
| POST | `/reporting-runs/{id}/release` | Release it to the client |

Every path goes through `ensure_tenant_access`, so a client user sees only their
own tenant's reports and gets 404 for anything else.

### The states, and why these words

No reference document states the vocabulary of the two state columns, so the
values are this project's convention and are recorded here rather than invented
per endpoint:

* review (`finance.reporting_runs.validation_status`): `pending_review` on
  creation, then `validated` or `rejected`;
* delivery (`release_status`): `draft` on creation, then `released`.

Open question for the founder: if a reference document does name these states,
these strings should be replaced with its wording.

### The ordering rules that are enforced

1. A report cannot be released before it is `validated` (409 `RULE_VIOLATION`).
2. A release needs an approval request that is `approved` (409
   `APPROVAL_REQUIRED` when it is pending or rejected, 404 when it does not
   exist), has not expired, and names *this* report as its target (409
   `RULE_VIOLATION` otherwise). An approval for another report does not release
   this one.
3. A released report cannot go back to review (409 `CONFLICT`).
4. `validate` accepts only `validated` or `rejected` (422 otherwise).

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

Rules enforced: a draft never posts anything, its `transaction_status` stays
NULL because no reference document states that column's vocabulary (open
question), the amount must be positive, and any document a draft or a journal
line points at must belong to the same client (404 otherwise, so another
tenant's document is not disclosed). A journal line's `source_reference` is
checked on creation as well as through the link endpoint, and the link endpoint
refuses a line that belongs to a different draft.

## 4. What is proven

* `python3 -m pytest -q` in `backend/`: **219 passed, 1 skipped**.
  `tests/test_reporting.py` (16), `tests/test_documents_api.py` (16) and
  `tests/test_transaction_drafts.py` (11) cover every refusal path above against
  a real PostgreSQL with row level security on.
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
  returning that document name for line 1 and null for line 2.

## 5. Not proven, and why

* **Real object storage.** Content goes to a filesystem path. Backblaze B2 is not
  provisioned and nothing was spent.
* **Actual extraction.** No model call is made and no key exists, so no fields
  are extracted from any document. The queue and the review step are real; the
  extraction is not.
* **Report delivery.** `release` records the delivery state and the release time.
  It does not render a report, produce a PDF, or send anything to the client;
  those need a rendering step and a delivery channel that are not built.
* **Upload scanning.** No malware scan or format validation beyond size and
  checksum.
* **Signed links against a CDN or object store.** The tickets are minted and
  verified by this backend. A real presigned URL from a storage provider is
  unproven until that provider exists.

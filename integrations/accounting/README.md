# Accounting adapters (TIS-001 Part 13)

**Status: one adapter is written, and nothing is connected.** No API key exists in
this repository or in the deployment, no Odoo instance has been contacted, and the
adapter's tests run against a stub transport. `GET /api/v1/integrations/accounting/adapters`
reports what is registered; a deployment that has not been configured returns an
empty list.

*(Decision annotation, added 2026-12-11: under the accepted architecture the accounting system of record is each customer's independently hosted, company-operated ERPNext Site — decided as FD-01 and FAD-01/FAD-03 in `docs/master-implementation-checklist.md`; the consolidated statement is `docs/architecture/master-architecture-blueprint.md`, section 3. This directory's Odoo adapter is therefore an existing but unconnected provider — not the chosen system, and either a secondary provider for Odoo-using clients or code to retire (open decision FD-08; FAD-08 forbids growing it into a second accounting product). QuickBooks Online, Xero and Zoho Books remain potential future integrations only, never equivalent MVP backends. Nothing in the status above changes: no adapter is registered, no credential exists, no instance has been contacted, and no ERPNext adapter exists yet — that is checklist workstream 5.)*

## What exists

| Provider | Adapter | Verified against |
| --- | --- | --- |
| Odoo | `backend/app/integrations/accounting/odoo.py` | a stub transport only, never a live instance |
| QuickBooks Online | none | — |
| Xero | none | — |
| Zoho Books | none | — |

The Odoo adapter implements the normalized interface in
`backend/app/integrations/accounting/base.py`: `connect`, `verify_connection`,
`get_company_profile`, `get_chart_of_accounts`, `get_suppliers`, `get_customers`,
`get_transactions`, `get_bank_transactions`, `create_draft_journal`,
`get_transaction_status`.

## What it deliberately does not do

- **`refresh_credentials`.** Odoo API keys are created with an expiry and revoked;
  they are never refreshed. Odoo's documentation states a key cannot be created for
  longer than three months, so a long-lived connection is re-keyed, not refreshed.
  The operation is absent from the adapter's capabilities and refused by name.
- **Webhooks.** Odoo documents no webhook and no change feed. Synchronization is
  polling with an overlap window; there is no push surface to deduplicate.
- **Bank feeds.** There is no third-party bank-feed API. Statement data is read from
  the models the account module owns (`account.bank.statement.line`), with
  `is_reconciled` as the reconciliation state.
- **Posting.** `create_draft_journal` creates an entry, writes the idempotency
  reference into Odoo's `ref` field, reads the record back and reports a failure if
  the state is not `draft`. It never calls `action_post`.

## Configuration (per connection, at runtime, never in the repo)

`base_url`, `database`, `api_key`, `api_style` (`json2` for the documented
`/json/2/<model>/<method>` endpoint, `jsonrpc` for the `execute_kw` path that earlier
versions document, which also needs `login`), optional `company_id` to pin one
company in a multi-company database.

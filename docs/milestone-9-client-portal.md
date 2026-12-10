# Milestone 9: client portal and integrations

TIS-001 Part 20, Milestone 9 asks for a secure client portal, document upload,
financial report delivery, support, an approval interface, an accounting system
adapter and email integration. Its acceptance line: a client can securely submit
documents, monitor progress, review deliverables and make authorized decisions.

## Built and proven

| Requirement | State | Proof |
|---|---|---|
| Portal identity bound to one client | built | `identity.client_memberships`; a portal caller is scoped to its own tenant everywhere, and a cross-tenant read is a 404, not a 403 |
| Document submission | built | upload ticket, versions, content, checksums; a portal user with `document:prepare` can submit, and the scan gate holds the file at `pending_scan` |
| Deliverable review | built | a portal user with `reporting:read` sees a released report, with issuance and review as two separate states |
| Authorized decisions | built | a client approval decided by the client is what authorizes a release; a requester cannot decide their own |
| Support tickets | built | `core.support_requests`, open/list/read/update, forward-only status, corporate-only internal note |
| Accounting adapter interface and one Odoo adapter | built, nothing registered or connected | `app.integrations.accounting`: the normalized operations and result shape from Part 13.2, a per-provider capability set, a registry that is empty, and `odoo.py`, an Odoo adapter tested against a stub transport |
| Email integration | not built | no provider credential exists; nothing sends mail from the product |

## Not built, and named as such

- **Financial report delivery.** The system issues a report; it does not send it.
  `publication_status = released` means issued inside the system. Delivery
  tracking (queued / sent / failed, with time, channel and reference) is the next
  step and is deliberately absent rather than faked.
- **Email integration** (Part 13.4). Requires a provider account, a sending
  identity and credentials, none of which exist. Outbound mail from the product
  is therefore impossible today, which is also why delivery cannot be recorded.
- **A real accounting connection.** No QuickBooks, Xero, Zoho or Odoo connection
  has been made, no chart of accounts has been retrieved, and `POST
  /integrations/accounting/{provider}/verify` answers 503 for every provider while
  the registry is empty. The Odoo adapter implementation does exist
  (`backend/app/integrations/accounting/odoo.py`, tested against a stub
  transport), but it is not registered, has no real transport behind it, and
  reaches no instance. The seam exists so a provider can be registered; no
  provider is registered.

  *(Decision annotation, added 2026-12-11: under the accepted architecture the accounting system of record is each customer's independently hosted, company-operated ERPNext Site — decided as FD-01 in `docs/master-implementation-checklist.md`, consolidated in `docs/architecture/master-architecture-blueprint.md` section 3. The adapter seam above is what checklist workstream 5 will build against; the Odoo adapter's disposition is the open decision FD-08. Nothing on this page changes: no provider is registered and no connection exists.)*
- **Portal frontend, partly.** Built: `frontend/src/live/portal.tsx`, chosen by
  `root.tsx` for any identity without corporate scope, so a portal user lands on
  the portal and never on the founder dashboard. Nine tabs are wired: overview,
  documents (with upload), reports, service status, reconciliations, support,
  approvals, contract, messages.

  | Tab | Screen | What stands behind it |
  |---|---|---|
  | Overview | `PortalOverview` | counts of documents, issued reports and open tickets, plus `BoundaryCheck`, which asks the server what this account may see, and a panel that says report delivery is not activated |
  | Documents | `PortalDocuments` | upload ticket, versions, checksums; a file still unscanned says it is waiting for the scan |
  | Reports | `PortalReports` | released reports, with issuance and review as separate states |
  | Service status | `PortalServiceStatus` | what arrived, what was issued, what is waiting, read from the system's own records |
  | Reconciliations | `PortalReconciliations` | reconciliation rows with their balances and difference |
  | Support | `PortalSupport` | open and read your own tickets; an internal note never reaches a portal caller |
  | Approvals | `PortalApprovals` | the client decisions that authorize a release |
  | Contract | `PortalContract` | the contract as recorded, and an invoice panel that says the system holds no invoices |
  | Messages | `PortalMessages` | the team's notes on your tickets; no email and no multi-party thread |

  A wired tab is the weakest of four separate claims, and this page keeps them
  apart: the tab is built in the frontend, the workflow behind it runs end to end,
  the backend capability exists at all, and what is left is future work. Nine tabs
  establish the first for all nine, and the second only where the table above says
  built and proven; where the third is missing, the screen says so instead of
  hiding the gap.

  Still unbuilt, and unchanged by the tabs: email and multi-party communications,
  invoice and billing detail beyond the contract record, report delivery, and the
  rest of the Part 8.4 portal functions.

## What the acceptance line would need

"Securely submit documents, monitor progress, review deliverables, make
authorized decisions" is now true in a browser for a portal identity, for the nine
tabs above. Proven from the browser, not only the API: a portal user bound
to one client gets 404 for another client's ticket list and ticket, and an
internal note that exists on the same ticket never appears in the portal.

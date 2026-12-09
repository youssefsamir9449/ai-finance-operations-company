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
| Accounting adapter interface | built, nothing connected | `app.integrations.accounting`: the normalized operations and result shape from Part 13.2, a per-provider capability set, and a registry that is empty |
| Email integration | not built | no provider credential exists; nothing sends mail from the product |

## Not built, and named as such

- **Financial report delivery.** The system issues a report; it does not send it.
  `publication_status = released` means issued inside the system. Delivery
  tracking (queued / sent / failed, with time, channel and reference) is the next
  step and is deliberately absent rather than faked.
- **Email integration** (Part 13.4). Requires a provider account, a sending
  identity and credentials, none of which exist. Outbound mail from the product
  is therefore impossible today, which is also why delivery cannot be recorded.
- **A real accounting adapter.** No QuickBooks, Xero, Zoho or Odoo connection has
  been made, no chart of accounts has been retrieved, and `POST
  /integrations/accounting/{provider}/verify` answers 503 for every provider.
  The seam exists so an adapter can be dropped in; an adapter does not exist.
- **Portal frontend.** The portal routes are specified in Part 15.2 and the API
  behind them exists, but the client-facing screens are not built. The founder
  dashboard is the only frontend today.

## What the acceptance line would need

"Securely submit documents, monitor progress, review deliverables, make
authorized decisions" is true at the API level for a portal identity, and not yet
true for a person using a browser, because there are no portal screens. That is
the honest gap between this milestone and its acceptance criterion.

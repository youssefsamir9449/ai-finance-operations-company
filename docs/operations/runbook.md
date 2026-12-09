# Operations runbook (skeleton)

Every step carries a status:

- **PROVEN** - executed here, in this repository, against a real database or a real server, and checked.
- **UNPROVEN** - written down but never executed in a real environment.
- **NEEDS ACCOUNT** - cannot be executed without a provider account, credential or decision that does not exist yet.

Nothing in this document is marked PROVEN because it is plausible. If a step was
run once by hand and not by a test, it is UNPROVEN.

## 1. Environments

| Environment | State | Status |
|---|---|---|
| Development | local API + frontend + PostgreSQL, bootstrap accounts from `app/shared/seed` | PROVEN |
| Staging | described in `docs/deployment-config.md`; never deployed | UNPROVEN |
| Production | described; never deployed | UNPROVEN |

## 2. Database backup and restore

The recovery procedure that is actually proven, as a test:

1. `pg_dump -h <socket> -U <owner> -d <db> --no-owner -f dump.sql` - **PROVEN**
2. `CREATE DATABASE <target> OWNER acos_owner` - **PROVEN**
3. `psql -v ON_ERROR_STOP=1 -f dump.sql` into the fresh database - **PROVEN**
4. Compare, table by table, both the row count and a digest of every row
   (`md5(string_agg(t::text, '|' ORDER BY t::text))`). Equal counts are not a
   restore; equal digests are - **PROVEN** (`tests/test_dump_restore.py`)
5. Check that forced row-level security survived: the runtime role, with no tenant
   scope set, must see zero rows on a tenant table - **PROVEN** (same file)
6. Check that the runtime grants survived - **PROVEN** (same file)

**Finding worth remembering:** a dump taken with `--no-privileges` restores the
data and drops the grants, leaving a database the runtime role cannot read at all.
The first version of the recovery test did exactly that and only the privilege
check caught it. The documented recovery path keeps privileges.

Not covered: point-in-time recovery, WAL archiving, restoring into a different
major version, and restoring a database larger than the test fixture. All
**UNPROVEN**, and each needs a real backup target that does not exist.

## 3. Cost monitoring

- Every cost record must name its client, agent, model, category, provider,
  amount and currency; the recorder refuses a partial one and the table rejects
  it too - **PROVEN** (`tests/test_cost_attribution.py`, migration 0027)
- A cost record must state whether it belongs to a workflow run or to an
  interactive run, so an empty workflow field is a statement and not an oversight
  - **PROVEN**
- Daily and monthly spend per agent role, and the budget stop - **PROVEN**
  (`tests/test_budgets.py`)
- Real provider invoices reconciled against recorded cost - **NEEDS ACCOUNT**.
  No model call has ever been made, so no invoice exists to reconcile.

## 4. Kill switch

- The emergency stop is enforced and tested - **PROVEN** (`tests/test_kill_switch.py`)
- Practising it against a running staging deployment - **UNPROVEN**

## 5. Monitoring and SLA

- Application health endpoint and the deployment guards - **PROVEN**
- Uptime monitoring, alert routing, on-call rota, SLA definition, error budget -
  **UNPROVEN**. None of these exist, and an SLA cannot be offered before there is
  something to measure.

## 6. Client onboarding

1. Create the client and its legal entity - **PROVEN** (API)
2. Create the portal identity and bind it to the client - **PROVEN** (API)
3. Record the engagement and its scope - **PROVEN** (API)
4. Collect the chart of accounts and the opening balances - **NEEDS ACCOUNT**,
   and in practice a human: no reference document states a chart of accounts, and
   the mapping table cannot even hold one until proposal 0001 is approved
5. Submit the first documents - **PROVEN** at the API level; no portal screens
   exist yet, so a client cannot do it in a browser - **UNPROVEN** end to end

## 7. Deployment and rollback

- Migration chain applies from empty and is exercised by the whole suite -
  **PROVEN** (PostgreSQL 14/16 in this sandbox)
- Applying it to PostgreSQL 19, the pinned version, and rolling it back there -
  **UNPROVEN**: that image is not available here
- Rolling back a bad release in staging - **UNPROVEN**
- The composite-key migration (proposal 0001) cannot be rehearsed here at all: it
  needs PostgreSQL 15 or newer for `NULLS NOT DISTINCT`

## 8. Security operations

- Row-level security forced on every tenant table, with the runtime role unable to
  bypass it - **PROVEN** (`tests/test_tenant_isolation.py`)
- Provider-signed tokens verified against JWKS in staging and production -
  **UNPROVEN**: no provider tenant exists, so no real token has ever been checked
- Malware scanning of uploaded files - **NEEDS ACCOUNT**: the gate is proven
  closed, never open
- Secrets management - **UNPROVEN**: no secret store is provisioned

## 9. Known operational gaps

- No delivery channel to a client: the system issues a report and does not send it.
- No portal frontend.
- No scanner, no model provider, no accounting provider, no email provider.
- No staging or production environment has ever been stood up.

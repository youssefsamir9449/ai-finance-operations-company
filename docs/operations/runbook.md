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
- A limit is measured inside the tenant that spent it, and the company ceiling
  covers every tenant together - **PROVEN** (`tests/test_tenant_budgets.py`)
- Real provider invoices reconciled against recorded cost - **NEEDS ACCOUNT**.
  No model call has ever been made, so no invoice exists to reconcile.

### The agent instance merge (0038)

Migration 0038 merges duplicate `core.agent_instances` rows and moves every
reference onto the row it keeps. Its first version moved four tables and missed
`ops.tasks`, whose foreign key is `ON DELETE SET NULL`, so a task assigned to a
duplicate came back unassigned after the upgrade. The merge was corrected in
place on 2026-12-10, before it reached any environment that outlives a test run.

A database that already ran the earlier version is stamped at
`0038_agent_instance_tenant`, so Alembic will not run the corrected merge there.
Nothing recovers the assignment automatically: the duplicate row it pointed at is
gone, and the migration never recorded which row that was. Check first, in that
order, whether anything was lost:

```sql
-- 1. was this database stamped at 0038 by the earlier version?
SELECT version_num FROM alembic_version;

-- 2. tasks that are assigned but name no instance, in a tenant whose only
--    instance for the supervising role is the one that was kept
SELECT t.id, t.task_code, t.client_id, t.supervising_agent_role_id
  FROM ops.tasks t
 WHERE t.assigned_agent_instance_id IS NULL
   AND t.status = 'assigned'
   AND t.supervising_agent_role_id IS NOT NULL;
```

Row 2 is a candidate, not a finding: a task can be `assigned` with no instance for
reasons of its own. Repair one only where the operator knows which instance the
task belonged to, and set it by hand, in one transaction, with the change noted
against the task. Guessing from `supervising_agent_role_id` is possible and is not
done here: an attribution restored by inference is worse than one that is known
to be missing. A Development database needs none of this - it is rebuilt from the
seed.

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
   and in practice a human: no reference document states a chart of accounts for
   any client. The mapping table has carried the approved composite key since
   migration `0031_mapping_rules_v2` (proposal 0001, applied) and
   `finance.client_accounts` stores the per-client chart as data - both ship
   empty *(annotation 2026-12-11: the earlier "cannot even hold one until
   proposal 0001 is approved" wording is superseded — the proposal was applied)*
5. Submit the first documents - **PROVEN** at the API level; portal screens
   exist since Milestone 9 (`docs/milestone-9-client-portal.md`), but
   end-to-end submission by a real client in a browser remains - **UNPROVEN**
   *(annotation 2026-12-11: the earlier "no portal screens exist yet" wording is
   superseded)*

## 7. Deployment and rollback

- Migration chain applies from empty and is exercised by the whole suite -
  **PROVEN** (PostgreSQL 14/16 in this sandbox)
- Applying it to PostgreSQL 19, the pinned version, and rolling it back there -
  **UNPROVEN**: that image is not available here
- Rolling back a bad release in staging - **UNPROVEN**
- The composite-key migration (proposal 0001) was applied as
  `0031_mapping_rules_v2`, which reached the same approved key with a **partial**
  unique index over `draft` and `approved` only, so it runs on PostgreSQL 16 and
  is exercised by the suite in this sandbox *(annotation 2026-12-11: the
  earlier note — unapplied, and needing PostgreSQL 15+ for `NULLS NOT
  DISTINCT` — is superseded)*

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
- No client portal as a separate application: the portal exists inside the founder
  bundle (Milestone 9); the independent build and deployment ADR-001 requires is
  not done. *(Annotation 2026-12-11: the earlier "No portal frontend." line is
  superseded.)*
- No scanner, no model provider, no accounting provider, no email provider.
- No staging or production environment has ever been stood up.

## 10. ERPNext Site operations (target state — added 2026-12-11)

*Nothing in this section is implemented or executable today. It records the operational responsibilities the accepted architecture assigns, to be proven step by step as checklist workstreams 5, 6 and 21 land; the consolidated architecture is `docs/architecture/master-architecture-blueprint.md` (section 6).*

| Responsibility | Intended state | Status today |
|---|---|---|
| Site provisioning | One ERPNext Site and database per customer, created by the provisioning system, configured with that customer's legal companies | **NEEDS ACCOUNT** — no ERPNext code, image, host, or the FD-09/FD-14 decisions |
| Site upgrades and maintenance | Company-operated, per a runbook proven by drill | **NEEDS ACCOUNT** |
| Site backups and restore | Per-Site backups and restore drills, with the data-loss window stated to the client (Gate E) | **NEEDS ACCOUNT** |
| Site monitoring and on-call | Per-Site health, alert routing, an owner; whether a 24-hour SLA can be sold depends on FD-19 | **NEEDS ACCOUNT** |
| Suspension and offboarding | Operations paused with kill switches and a Site freeze; offboarding with site handover or archival, data export, evidence retention and credential revocation | **NEEDS ACCOUNT** |
| Posting verification | Posting confirmations **retrieved from the customer's Site** (Gate C bar), never asserted by the platform | **NEEDS ACCOUNT** — today's posting confirmation records a human-supplied reference and contacts nothing |

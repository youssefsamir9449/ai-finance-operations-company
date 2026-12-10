# Proposal 0001: give the account-code mapping table the approved composite key

Status: **proposed, not applied** at the time of writing. Written at the founder's instruction of
2026-12-09. The migration below has not been run, and the API refuses to record a
rule until it is approved and applied.

> **SUPERSEDED — annotation added 2026-12-11 (post-redesign documentation remediation).**
>
> This proposal was applied as migration **`0031_mapping_rules_v2`** (the founder decision's
> "second revision"): the table now carries the approved composite key (`entity_id`,
> `transaction_type`, `proposed_account_code`) with `debit_account_code` /
> `credit_account_code` and a draft / approved / retired lifecycle, `created_by`
> NOT NULL, creation and approval separated by the database, and a **partial**
> unique index over `draft` and `approved` only — so the `NULLS NOT DISTINCT`
> requirement sketched below for PostgreSQL 15+ was not needed, and the applied
> revision runs on PostgreSQL 16. The text below is preserved unchanged as the
> historical record of the proposal. The current shape is documented in
> `docs/data-dictionary.md` (`finance.account_code_mappings`).

## Why

The approved key for an account-code rule is

    client_id + legal_entity_id + transaction_type + proposed_account_code

and each rule names both sides itself (`debit_account_code`,
`credit_account_code`). The table built in migration `0024_account_code_mappings`
is keyed on `(client_id, currency, source_field, source_value, side)` with one
`account_code` per row. That shape cannot express the approved key: it has no
`legal_entity_id`, no `transaction_type`, no `proposed_account_code`, it splits a
rule into two per-side rows, and it infers the direction from `side` instead of
reading it from the rule.

Because of that, promotion currently resolves no rule at all and every prepared
transaction is queued as a `mapping_required` exception. That is deliberate: the
alternative would be guessing account codes or falling back to a broader rule,
both of which the founder ruled out.

## The parent table, checked

`legal_entity_id` points at `core.client_entities`, not at a table called
`legal_entities`: that name does not exist anywhere in the schema. The legal
entity of a client is `core.client_entities`, whose primary key is a UUID `id`
and which carries `client_id` and `functional_currency`. Verified against the
generated data dictionary and the models on 2026-12-09.

Because `client_entities` itself carries `client_id`, the mapping table's own
`client_id` is a deliberate duplication, not an accident: the founder's key names
both, and a rule may be written for a client before every entity of that client
has a chart of accounts. The unique key below therefore does not try to derive
one from the other.

## What it changes

One table is replaced. Nothing else in the schema moves.

```sql
-- 0026_account_code_mapping_key  (NOT APPLIED)
CREATE TABLE finance.account_code_mappings_new (
    id                   uuid PRIMARY KEY,
    client_id            uuid NOT NULL REFERENCES finance.clients (id),
    legal_entity_id      uuid NULL REFERENCES core.client_entities (id),
    transaction_type     varchar(50) NOT NULL,
    proposed_account_code varchar(50) NOT NULL,
    currency             char(3) NULL,          -- optional overlay; a rule with a
                                                -- currency beats one without
    debit_account_code   varchar(50) NOT NULL,
    credit_account_code  varchar(50) NOT NULL,
    source_reference     varchar(150) NULL,     -- the client's chart of accounts
    created_by           uuid NULL,
    created_at           timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT uq_account_code_mapping_key
        UNIQUE NULLS NOT DISTINCT
        (client_id, legal_entity_id, transaction_type, proposed_account_code, currency),
    CONSTRAINT ck_account_code_mapping_sides_differ
        CHECK (debit_account_code <> credit_account_code)
);

-- the current table, in full
DROP TABLE finance.account_code_mappings;
ALTER TABLE finance.account_code_mappings_new RENAME TO account_code_mappings;
GRANT SELECT, INSERT, UPDATE, DELETE ON finance.account_code_mappings TO acos_app;

CREATE INDEX ix_account_code_mappings_key
    ON finance.account_code_mappings (client_id, transaction_type, proposed_account_code);
```

`NULLS NOT DISTINCT` needs PostgreSQL 15 or newer; the build pack pins 19, so it
is available in every target environment but **not** in this sandbox (14/16),
which is why the proposal cannot be rehearsed here without a change of image.

## What happens to the rows already there

The table is empty in every environment: no reference document states a chart of
accounts, so nothing was ever seeded, and `POST /account-code-mappings` has been
refusing new rules since this proposal was written. The backfill is therefore a
verification, not a data migration:

```sql
SELECT count(*) FROM finance.account_code_mappings;   -- expected: 0
```

If the count is not zero, the rows cannot be mapped automatically: the old shape
does not record a transaction type or a proposed account code, so the honest
action is to export them to a file, drop them with the table, and re-enter the
ones a human can restate under the new key. A guess here would put a wrong
account code into a client's books.

## What changes in code once it is approved

- `app/modules/finance/promotion.py:resolve` reads one row by the full key:
  `client_id` + `legal_entity_id` + `transaction_type` + `proposed_account_code`,
  preferring a currency-specific rule over the currency-less one. Two rows at the
  same specificity raise `MappingConflict`, which is refused, not resolved.
- `POST /account-code-mappings` accepts the new shape and enforces the unique key.
- The `AccountCodeMapping` model, `AccountCodeMappingIn`/`Out`, and the promotion
  tests change with it. The resolver's contract stays the same, so the eight
  acceptance tests keep passing.

## What is true today without it

- A prepared transaction with no approved rule becomes `mapping_required`, gets an
  open exception, and never reaches a journal entry. Proven by
  `tests/test_promotion.py::test_promotion_without_an_approved_rule_queues_the_transaction_for_a_human`.
- The promotion mechanism itself (approval gate, one balanced draft, no posting,
  creator cannot approve) is proven with a test-only fixture rule in
  `tests/test_promotion.py`. Those account codes are obviously fake and belong to
  no real chart of accounts.

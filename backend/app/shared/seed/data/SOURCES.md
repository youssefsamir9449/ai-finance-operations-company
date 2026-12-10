# Seed provenance

Every row in the database comes from one of four documents. Nothing was invented.

## Source documents

| File | Bytes | SHA-256 | Used for |
|---|---|---|---|
| ACOS-001 AI Company Operating System Blueprint v1.0 | 50,404 | `2cf152f3cb1a0acf8c1918dff0ba4c9a4d71ec63267f0ec7093d1fc8ed6c8860` | controlling document: modules, tenancy, permissions, API groups, Phase 1 scope |
| Master Company Blueprint v1.0 | 66,790 | `a2bfd4d981418b18d0c8468b5c2de20ffd96e45b81e46841f7891ca0d0b87847` | organization structure, departments, approval matrix, authority levels |
| Agent Workforce Specification v1.0 (AWS-001) | 83,410 | `9d8a0eb08679277636213b24d5076019f4c1053abc6423124856bbba2624ab1d` | the 81 roles and their job specification fields |
| Service Delivery Blueprint v1.0 (SDB-001) | 57,215 | `a4aff72b1e38a89e287f9e6014db4d025887ee782e60d3346bd99aaf28733d5f` | reference only; Phase 1 has no service-delivery entities |

The copies committed under `../docs/` are the same text: the master blueprint is
byte-identical, and the other two differ only by CRLF line endings and a two-line
HTML comment the web app added at the top. On 2026-12-11 the post-redesign
remediation additionally placed a clearly marked status notice above the original
text in the committed copies of the master, agent-workforce and service-delivery
blueprints (and in the MVP business blueprint, which is not one of the four
sources in this table). The original text under each notice is unchanged, and
the SHA-256 values above remain the hashes of the documents as received.

## Generated files

| File | Generated from | How |
|---|---|---|
| `roles.json` | AWS-001 | every `##`/`###` role heading; `**Field:**` lines and `### Section` blocks parsed into fields |
| `departments.json` | Master Blueprint Part 2 and Parts 3-9 | the seven divisions and their chief |
| `approval_matrix.json` | Master Blueprint Part 11.2 | the 11-row table, column for column |

## What the source states, and what it does not

Fields present per role across all 81 roles:

| Field | Present | NULL |
|---|---|---|
| `mission` | 81 | 0 |
| `responsibilities` | 56 | 25 |
| `inputs` | 65 | 16 |
| `outputs` | 81 | 0 |
| `tools` | 8 | 73 |
| `authority` | 64 | 17 |
| `prohibitions` | 8 | 73 |
| `restrictions` | 3 | 78 |
| `escalation` | 8 | 73 |
| `kpis` | 81 | 0 |
| `priority` | 1 | 80 |
| `coordinates_with` | 5 | 76 |
| `direct_reports` | 2 | 79 |
| `functional_independence` | 1 | 80 |
| `independent_oversight` | 1 | 80 |

A NULL means the document does not state the field for that role. For example
`tools` is stated for only 8 of 81 roles, and `prohibitions` for 8. They are
stored as NULL rather than filled with a plausible default.

## Derived values

These are not stated in the documents as such. Each is a stated list crossed
with, or mapped from, another stated list.

1. **Permission catalog (36 codes).** The nine API groups of ACOS-001 Part 11.1
   (`identity`, `organization`, `agent`, `client`, `task`, `workflow`,
   `approval`, `document`, `reporting`) crossed with the four action categories
   of Part 8.2 (`read`, `prepare`, `controlled_write`, `restricted_action`).
2. **Approval type and authority level per matrix row.** The matrix states an
   authority as text. Rows naming a decider were mapped: "Client representative",
   "Client human signatory" and "Client-authorized recipient" to `client`;
   "Founder", "Founder and authorized signatories", "Founder or approved release
   policy" to `founder`. Rows naming a policy ("Defined workflow rules",
   "Authorized client policy", "Client-approved posting policy", "Finance control
   policy") and "Authorized technical governance" were left with no approval type
   and mapped to authority level 2 (controlled execution). "Bank transfer" is
   level 4 (human only), because Master Blueprint Part 11.1 lists bank
   authorization requiring a designated human signatory there.
3. **System roles.** `founder` holds all 36 permissions (Part 20.6 gives the
   founder full control). The five client roles are the names in Part 13.3; the
   blueprint does not assign them permission codes, so each set is derived from
   the client portal functions in Part 13.2:
   * Client Owner — client read, approval read/prepare/controlled_write, document read, reporting read
   * Finance Manager — client read, document read, reporting read
   * Authorized Approver — client read, approval read/controlled_write
   * Document Contributor — client read, document read/prepare
   * Report Viewer — client read, reporting read
4. **Agent status graph.** Part 4.2 lists the statuses and Part 10.4 the
   lifecycle order; the allowed transitions follow that order
   (proposed → development → testing → pilot → active, any → suspended,
   suspended → active, active or suspended → retired). All 81 roles are seeded
   as `proposed` because the documents state no activation status for any role.
5. **Client lifecycle gate.** Part 4.5 says a client cannot become Active until
   contract, onboarding, security and service readiness checks are complete; the
   four `client_readiness_checks` rows are created pending for every new client
   and must be `passed` before the transition is allowed.
6. **Minimum password length (12).** Not stated anywhere; a defensive floor.

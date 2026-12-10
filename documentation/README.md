# Documentation index

Project documentation (TIS-001 Part 3.1). The specification documents themselves stay in `docs/`; this directory holds navigation, topic placeholders and archived material.

## Where to read first

| Tier | Document | Authoritative for |
| --- | --- | --- |
| 1 | [Master Architecture Blueprint](../docs/architecture/master-architecture-blueprint.md) | The accepted architecture: ERPNext as the per-customer accounting system of record (self-hosted, one Site and database per customer), the platform as operational control plane and never a ledger, the three agent scopes (Company / Client Finance / Risk & Quality) |
| 2 | [Master Implementation Checklist](../docs/master-implementation-checklist.md) | Implementation progress and completion status, the decision register (FD-01 to FD-30), the acceptance gates |
| 3 | Supporting specifications (below) | Detail within each subject, as reconciled with tier 1 |
| 4 | Historical audits and ADRs (below) | Evidence of what was true when written; preserved and never edited to match the present |

On a conflict: architecture resolves to tier 1, implementation status to tier 2, and historical documents stay as written. The full per-document status register (RETAIN / UPDATE / SUPERSEDE / ARCHIVE) is section 8 of the Master Architecture Blueprint.

## Supporting specifications (tier 3)

| Subject | Document |
| --- | --- |
| Organization model | [docs/master-blueprint.md](../docs/master-blueprint.md) (archived source; the structure remains the reference) |
| Service delivery workflows | [docs/service-delivery-blueprint.md](../docs/service-delivery-blueprint.md) (archived source; reconciled to ERPNext by notice) |
| Agent workforce, 81 roles | [docs/agent-workforce-specification.md](../docs/agent-workforce-specification.md) (archived source; scope mapping in the blueprint, section 4) |
| Business model and pricing | [docs/mvp-business-blueprint.md](../docs/mvp-business-blueprint.md) (archived source; backend choice superseded by the ERPNext decision) |
| Database specification | [docs/dbi-001.md](../docs/dbi-001.md), [docs/dbi-001-additions.md](../docs/dbi-001-additions.md), [docs/dbi-001-gap-diff.md](../docs/dbi-001-gap-diff.md) |
| Generated data dictionary | [docs/data-dictionary.md](../docs/data-dictionary.md) |
| API field contracts | [docs/api-contracts.md](../docs/api-contracts.md) |
| Deployment configuration | [docs/deployment-config.md](../docs/deployment-config.md) |
| Operations runbook | [docs/operations/runbook.md](../docs/operations/runbook.md) |
| Real-time policy | [docs/realtime.md](../docs/realtime.md) |
| Milestone records | [docs/milestone-6.md](../docs/milestone-6.md), [docs/milestone-7-frontend.md](../docs/milestone-7-frontend.md), [docs/milestone-8-reporting-documents.md](../docs/milestone-8-reporting-documents.md), [docs/milestone-9-client-portal.md](../docs/milestone-9-client-portal.md) |
| FO-02 canary record | [docs/fo-02-canary.md](../docs/fo-02-canary.md) |

## Historical material (tier 4)

| Material | Document |
| --- | --- |
| Architecture gap analysis (audit at `100001f`) | [docs/architecture/architecture-gap-analysis.md](../docs/architecture/architecture-gap-analysis.md) |
| Frontend application boundaries ADR | [docs/architecture/ADR-001-frontend-application-boundaries.md](../docs/architecture/ADR-001-frontend-application-boundaries.md) |
| TIS-001 coverage audit (2026-12-09) | [docs/tis-001-coverage.md](../docs/tis-001-coverage.md) |
| The founder's plan (frozen; byte-identity test-enforced) and generated coverage artifacts | `docs/coverage/` |
| Database build pack execution record | [docs/pack-v1-diff.md](../docs/pack-v1-diff.md) |
| Proposal 0001 (superseded; applied as migration `0031_mapping_rules_v2`) | [docs/proposals/0001-account-code-mapping-key.md](../docs/proposals/0001-account-code-mapping-key.md) |
| Generation-20 office prototype snapshot | [office-prototype-static/README.md](office-prototype-static/README.md) |

## This directory

| Path | Contents |
| --- | --- |
| `architecture/`, `database/`, `agents/`, `workflows/`, `security/`, `api/`, `operations/` | Topic placeholders (TIS-001 Part 3.1); each points to its real specification under `docs/` |
| `office-prototype-static/` | Archived generation-20 snapshot of the published office File; not published from |

*Index restructured 2026-12-11 by the post-redesign documentation remediation.*

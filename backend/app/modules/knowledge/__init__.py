"""Knowledge module: reserved, with no active retrieval path.

The ``knowledge`` schema exists in the database and in the connection's search
path, and migration ``0037_rls_coverage`` gives ``knowledge.knowledge_versions``
a forced tenant policy (``corporate_scope OR client_id = tenant``). Nothing in
the application reads or writes those tables: there is no model, no repository,
no route and no agent tool for them, so this package holds no code.

That makes the behavioural tenant isolation of ``knowledge.knowledge_versions``
**unproven**. ``tests/test_rls_coverage.py`` proves the structural side, that
every client-scoped table has forced row level security and a policy; it does
not prove that a retrieval path honours a tenant, because no such path exists.
Cross-tenant document retrieval through the agent tool gateway is a different
path, and
``tests/test_tenant_isolation.py::test_client_a_agent_cannot_retrieve_client_b_document_through_the_tool``
tests that one for what it is.

When a real knowledge retrieval path is implemented, it must arrive with a
behavioural cross-tenant test: tenant A reads its own permitted records, tenant
B reads its own, and neither can read the other's. Until then, do not describe
knowledge retrieval as implemented or as behaviourally isolated. R3 in
``docs/architecture/architecture-gap-analysis.md`` (section 8.3, evidence in
section 13.8) records this state.
"""

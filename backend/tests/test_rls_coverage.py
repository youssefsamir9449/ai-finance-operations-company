"""Every table that carries a client's id is fenced to that client.

Row level security is the mechanism that keeps one client's rows out of another
client's session. It is applied per table, by hand, in migrations, so a table
added later silently arrives unfenced: nothing counted the tables that should
have a policy against the tables that do. Two were open when this test was
written, both carrying ``client_id`` with RLS never enabled.

This walks the schema instead of a list, so the next table cannot slip past.
"""
from __future__ import annotations

from sqlalchemy import text

from app.core.database import get_admin_engine, apply_scope

QUERY = """
SELECT n.nspname || '.' || c.relname AS table_name,
       c.relrowsecurity AS rls,
       c.relforcerowsecurity AS forced,
       (SELECT count(*) FROM pg_policy p WHERE p.polrelid = c.oid) AS policies
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE c.relkind = 'r'
  AND n.nspname NOT IN ('pg_catalog', 'information_schema')
  AND EXISTS (
    SELECT 1 FROM information_schema.columns col
    WHERE col.table_schema = n.nspname AND col.table_name = c.relname
      AND col.column_name = 'client_id'
  )
ORDER BY 1
"""


def _client_scoped_tables():
    with get_admin_engine().connect() as connection:
        return connection.execute(text(QUERY)).fetchall()


def test_every_client_scoped_table_has_forced_row_level_security():
    unfenced = [row.table_name for row in _client_scoped_tables() if not (row.rls and row.forced)]
    assert unfenced == [], f"client-scoped tables without forced RLS: {unfenced}"


def test_every_client_scoped_table_has_a_policy():
    unguarded = [row.table_name for row in _client_scoped_tables() if row.policies == 0]
    assert unguarded == [], f"client-scoped tables without a policy: {unguarded}"


def test_a_dependency_row_is_invisible_to_another_tenant(admin_session, client, founder_headers, two_clients):
    """The behaviour the policy exists for, on the table that had none."""
    import uuid

    task_ids = []
    for _ in range(2):
        created = client.post(
            "/api/v1/tasks",
            headers=founder_headers,
            json={"client_id": two_clients["a"], "task_type": "classification", "title": "rls probe"},
        )
        assert created.status_code == 201, created.text
        task_ids.append(created.json()["id"])

    apply_scope(admin_session, None, True)
    admin_session.execute(
        text(
            "INSERT INTO ops.task_dependencies "
            "(id, task_id, depends_on_task_id, dependency_type, status) "
            "VALUES (uuidv7(), :task, :depends_on, 'finish_to_start', 'pending')"
        ),
        {"task": task_ids[0], "depends_on": task_ids[1]},
    )
    admin_session.commit()
    apply_scope(admin_session, None, True)

    def visible(scope_client, corporate):
        apply_scope(admin_session, scope_client, corporate)
        return admin_session.execute(
            text("SELECT count(*) FROM ops.task_dependencies WHERE task_id = :task"),
            {"task": task_ids[0]},
        ).scalar()

    assert visible(None, True) == 1
    assert visible(two_clients["b"], False) == 0, "another client could see this dependency"
    assert visible(two_clients["a"], False) == 1

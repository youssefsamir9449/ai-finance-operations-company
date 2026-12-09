"""Database Build Pack v1.0 reconciliation: catalogue tables, pack seed values.

The pack was executed against a scratch PostgreSQL 16 database with the uuidv7()
shim; the record of that run and the table-by-table diff is docs/pack-v1-diff.md.
These tests hold the reconciled schema and the values copied from the pack's own
seed to what the pack states.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import inspect, select, text

from app.agent_runtime.client import ModelResponse
from app.agent_runtime.models import AgentRun
from app.agent_runtime.runner import run_task
from app.modules.agents.models import AgentPermission, AgentRole, AgentVersion
from app.modules.clients.models import (
    PackagePrice,
    PackageService,
    ServiceCatalog,
    ServicePackage,
)
from app.modules.tasks.models import Task, TaskStatus
from app.shared.seed.bootstrap import seed_catalogue


@pytest.fixture(scope="module", autouse=True)
def _restore_seeded_agent_state(seeded_agent_state):
    """This module approves a seeded version; the seeded draft state is restored after it."""
    return seeded_agent_state


class ScriptedClient:
    model_name = "scripted-model"

    def __init__(self, responses: list[ModelResponse]) -> None:
        self._responses = list(responses)

    def complete(self, messages, *, tools=None, response_format=None) -> ModelResponse:
        return self._responses.pop(0)


def test_pack_tables_exist(db):
    inspector = inspect(db.get_bind())
    for table in ("service_catalog", "package_services", "package_prices"):
        assert table in inspector.get_table_names(schema="core"), table


def test_pack_seed_values_are_exact(db):
    packages = {
        row.package_code: row
        for row in db.execute(select(ServicePackage)).scalars().all()
    }
    expected = {
        "EG-ESSENTIAL": ("Essential", "EG", "EGP", 100, 1, "essential"),
        "EG-GROWTH": ("Growth", "EG", "EGP", 300, 3, "growth"),
        "EG-FINANCE-PARTNER": ("Finance Partner", "EG", "EGP", 800, 5, "finance_partner"),
        "INT-ESSENTIAL": ("Essential International", "INTERNATIONAL", "USD", 100, 1, "essential"),
        "INT-GROWTH": ("Growth International", "INTERNATIONAL", "USD", 300, 3, "growth"),
        "INT-FINANCE-PARTNER": (
            "Finance Partner International",
            "INTERNATIONAL",
            "USD",
            800,
            5,
            "finance_partner",
        ),
    }
    assert set(packages) == set(expected)
    for code, (name, market, currency, transactions, accounts, tier) in expected.items():
        row = packages[code]
        assert (row.package_name, row.market, row.currency) == (name, market, currency)
        assert (row.included_transactions, row.included_bank_accounts) == (transactions, accounts)
        assert row.package_configuration["tier"] == tier
        assert row.starting_price is None, "the pack states no price, so no price is written"


def test_twelve_services_are_seeded(db):
    codes = {row.service_code for row in db.execute(select(ServiceCatalog)).scalars().all()}
    assert codes == {f"FIN-{i:02d}" for i in range(1, 13)}


def test_prices_and_package_links_stay_empty(db):
    assert db.execute(select(PackagePrice)).scalars().all() == []
    assert db.execute(select(PackageService)).scalars().all() == []


def test_catalogue_seed_is_idempotent(db):
    report = seed_catalogue(db)
    assert report == {"services_created": 0, "packages_created": 0, "packages_updated": 0}


def test_blueprint_names_survive_as_package_text(db):
    """Founder decision, 9 December 2026: the pack names win, the blueprint names describe."""
    expected = {
        "essential": "Essential Finance Operations",
        "growth": "Business Finance Operations",
        "finance_partner": "Finance Intelligence",
    }
    for row in db.execute(select(ServicePackage)).scalars().all():
        tier = row.package_configuration["tier"]
        assert row.description == expected[tier]
        assert row.package_configuration["blueprint_package_name"] == expected[tier]
        assert row.package_configuration["blueprint_includes"]
        assert row.package_name in {
            "Essential",
            "Growth",
            "Finance Partner",
            "Essential International",
            "Growth International",
            "Finance Partner International",
        }


def test_package_market_check_holds(db):
    # The savepoint keeps the rejected insert from poisoning the shared session.
    with pytest.raises(Exception):
        with db.begin_nested():
            db.execute(
                text(
                    "INSERT INTO core.service_packages "
                    "(package_code, package_name, market, currency) "
                    "VALUES ('BAD-MARKET', 'Bad', 'MARS', 'EGP')"
                )
            )


def test_knowledge_versions_carry_a_client(db):
    columns = {c["name"] for c in inspect(db.get_bind()).get_columns("knowledge_versions", schema="knowledge")}
    assert "client_id" in columns


def test_agent_run_records_the_role(db, two_clients):
    role = db.execute(select(AgentRole).where(AgentRole.agent_code == "FO-03")).scalar_one()
    version = db.execute(
        select(AgentVersion).where(AgentVersion.agent_role_id == role.id)
    ).scalars().first()
    version.status = "approved"
    version.approved_at = datetime.now(timezone.utc)
    version.configuration = {"model_name": "scripted-model", "max_model_calls": 2}
    db.add(AgentPermission(agent_role_id=role.id, permission_code="get_client_profile"))
    task = Task(
        client_id=uuid.UUID(two_clients["a"]),
        task_code=f"T-{uuid.uuid4().hex[:6]}",
        task_type="bank_reconciliation",
        title="Reconcile the April bank statement",
        status=TaskStatus.PENDING,
    )
    db.add(task)
    db.flush()

    result = run_task(
        db,
        task_id=task.id,
        agent_role_id=role.id,
        client=ScriptedClient([ModelResponse(content=json.dumps({"summary": "ok"}), model="scripted-model")]),
    )
    run = db.get(AgentRun, result.run_id)
    assert run.agent_role_id == role.id

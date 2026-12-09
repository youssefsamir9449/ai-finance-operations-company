"""Cost attribution (TIS-001 Part 16.2, Milestone 10).

A cost that cannot name its agent, client, model, category and provider is spend
nobody can trace, so both the recorder and the database refuse one.
"""
from __future__ import annotations

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import text

from app.agent_runtime.cost import record_cost


def _ids():
    return {
        "client_id": uuid.uuid4(),
        "agent_instance_id": uuid.uuid4(),
        "model_name": "fixture-model",
        "cost_category": "model_usage",
        "provider": "fixture-provider",
        "amount": Decimal("0.01000000"),
        "currency": "usd",
    }


def test_a_complete_cost_record_is_accepted(db):
    record = record_cost(db, workflow_run_id=None, interactive=True, **_ids())
    assert record.amount == Decimal("0.01000000")
    assert record.currency == "USD"
    assert record.recorded_at is not None


@pytest.mark.parametrize(
    "missing",
    ["client_id", "agent_instance_id", "model_name", "cost_category", "provider", "amount", "currency"],
)
def test_every_attribution_dimension_is_required(db, missing):
    payload = _ids()
    payload[missing] = None
    with pytest.raises(Exception) as refused:
        record_cost(db, workflow_run_id=None, interactive=True, **payload)
    assert missing in refused.value.details["missing"]
    db.rollback()


def test_a_cost_must_say_which_kind_of_run_it_belongs_to(db):
    with pytest.raises(Exception) as refused:
        record_cost(db, workflow_run_id=None, interactive=False, **_ids())
    assert "workflow run or to an interactive run" in str(refused.value)
    db.rollback()


def test_a_zero_cost_is_allowed_and_a_negative_one_is_not(db):
    """A run that used no tokens costs zero, which is a fact, not an error."""
    free = _ids()
    free["amount"] = Decimal("0")
    record = record_cost(db, workflow_run_id=None, interactive=True, **free)
    assert record.amount == Decimal("0")

    payload = _ids()
    payload["amount"] = Decimal("-0.01")
    with pytest.raises(Exception) as refused:
        record_cost(db, workflow_run_id=None, interactive=True, **payload)
    assert "negative" in str(refused.value)
    db.rollback()


def test_the_database_refuses_an_unattributed_cost_row(db):
    """The recorder is one door; the table has to hold the line by itself."""
    with pytest.raises(Exception):
        db.execute(
            text(
                "INSERT INTO monitoring.cost_records (id, client_id, agent_instance_id, model_name,"
                " cost_category, provider, amount, currency)"
                " VALUES (uuidv7(), NULL, NULL, NULL, 'model_usage', 'x', 1, 'USD')"
            )
        )
        db.flush()
    db.rollback()

    with pytest.raises(Exception):
        db.execute(
            text(
                "INSERT INTO monitoring.cost_records (id, client_id, agent_instance_id, model_name,"
                " cost_category, provider, amount, currency)"
                " VALUES (uuidv7(), uuidv7(), uuidv7(), 'm', 'model_usage', 'x', -1, 'USD')"
            )
        )
        db.flush()
    db.rollback()

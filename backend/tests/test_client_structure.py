"""The client structure chain and the composite keys that hold it together.

DBI-001 nests entity, contract, engagement and service scope under one client.
Each child carries a composite foreign key that includes ``client_id``, so the
database itself refuses a child that points at another client's parent. The API
refuses the same request first, with a stated error.
"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.modules.engagements.models import Engagement


def _client(client, headers, label: str) -> str:
    suffix = uuid.uuid4().hex[:6]
    response = client.post(
        "/api/v1/clients",
        headers=headers,
        json={"client_code": f"ST-{label}-{suffix}", "legal_name": f"Structure {label} {suffix}",
              "data_classification": "synthetic"},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.fixture()
def structure(client, founder_headers):
    """Client A with entity, contract and engagement; client B bare."""
    a = _client(client, founder_headers, "a")
    b = _client(client, founder_headers, "b")

    entity = client.post(
        f"/api/v1/clients/{a}/entities",
        headers=founder_headers,
        json={
            "legal_name": "Structure Entity A",
            "country_code": "EG",
            "functional_currency": "EGP",
            "accounting_framework": "IFRS",
        },
    )
    assert entity.status_code == 201, entity.text

    contract = client.post(
        f"/api/v1/clients/{a}/contracts",
        headers=founder_headers,
        json={
            "contract_number": f"C-{uuid.uuid4().hex[:6]}",
            "contract_status": "signed",
            "signed_date": "2026-01-05",
        },
    )
    assert contract.status_code == 201, contract.text

    engagement = client.post(
        f"/api/v1/clients/{a}/engagements",
        headers=founder_headers,
        json={
            "name": "Structure engagement",
            "engagement_code": f"E-{uuid.uuid4().hex[:6]}",
            "contract_id": contract.json()["id"],
        },
    )
    assert engagement.status_code == 201, engagement.text

    return {
        "a": a,
        "b": b,
        "entity": entity.json()["id"],
        "contract": contract.json()["id"],
        "engagement": engagement.json()["id"],
    }


def test_contract_and_engagement_link_inside_one_client(client, founder_headers, structure):
    engagement = client.get(
        f"/api/v1/clients/{structure['a']}/engagements", headers=founder_headers
    )
    assert engagement.status_code == 200
    assert [row["id"] for row in engagement.json()] == [structure["engagement"]]
    assert engagement.json()[0]["contract_id"] == structure["contract"]
    assert engagement.json()[0]["service_package_id"] is None

    contracts = client.get(f"/api/v1/clients/{structure['a']}/contracts", headers=founder_headers)
    assert [row["id"] for row in contracts.json()] == [structure["contract"]]
    assert contracts.json()[0]["contract_status"] == "signed"

    entities = client.get(f"/api/v1/clients/{structure['a']}/entities", headers=founder_headers)
    assert [row["id"] for row in entities.json()] == [structure["entity"]]


def test_api_refuses_a_contract_from_another_client(client, founder_headers, structure):
    response = client.post(
        f"/api/v1/clients/{structure['b']}/engagements",
        headers=founder_headers,
        json={"name": "Crossed engagement", "contract_id": structure["contract"]},
    )
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "VALIDATION_FAILED"


def test_api_refuses_an_engagement_from_another_client(client, founder_headers, structure):
    scope = client.post(
        f"/api/v1/clients/{structure['a']}/service-scopes",
        headers=founder_headers,
        json={"engagement_id": structure["engagement"], "service_code": "bookkeeping"},
    )
    assert scope.status_code == 201, scope.text

    crossed = client.post(
        f"/api/v1/clients/{structure['b']}/service-scopes",
        headers=founder_headers,
        json={"engagement_id": structure["engagement"]},
    )
    assert crossed.status_code == 422, crossed.text
    assert crossed.json()["error"]["code"] == "VALIDATION_FAILED"


def test_composite_constraints_exist_and_refuse_a_cross_client_child(
    client, founder_headers, structure, db
):
    names = set(
        db.execute(
            text(
                """
                SELECT conname
                  FROM pg_constraint
                 WHERE conname IN (
                    'fk_engagement_contract_same_client',
                    'fk_service_scope_engagement_same_client',
                    'uq_engagement_client_id_id',
                    'uq_contract_client_id_id'
                 )
                """
            )
        ).scalars()
    )
    assert names == {
        "fk_engagement_contract_same_client",
        "fk_service_scope_engagement_same_client",
        "uq_engagement_client_id_id",
        "uq_contract_client_id_id",
    }

    # The API is not the guard here: the database refuses it directly.
    db.add(
        Engagement(
            tenant_id=uuid.UUID(structure["b"]),
            client_id=uuid.UUID(structure["b"]),
            contract_id=uuid.UUID(structure["contract"]),
            engagement_code=f"X-{uuid.uuid4().hex[:6]}",
            status="draft",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()

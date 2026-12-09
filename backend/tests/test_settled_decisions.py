"""The three decisions taken on the founder's behalf on 9 December 2026.

1. The service package catalogue comes from Master Blueprint Part 20.2, and
   nothing the blueprint does not state is invented to fill it.
2. A bank transfer is blocked for every agent until a founder approves it.
3. Every role carries one draft agent_version seeded from the workforce spec.
"""
from __future__ import annotations

import pytest
from sqlalchemy import select

from app.approval_engine import service as approval_service
from app.core.exceptions import ApprovalRequired
from app.core.permissions import ApprovalType
from app.modules.agents.models import AgentRole, AgentVersion
from app.modules.approvals.models import DecisionKind
from app.modules.clients.models import ServicePackage
from app.shared.seed.bootstrap import (
    PACKAGE_REQUIRED_FIELDS,
    seed_agent_versions,
    seed_service_packages,
)


def test_service_package_catalogue_is_not_invented(db):
    report = seed_service_packages(db)
    assert report["created"] == 0, "no package may be written while its commercial fields are unstated"
    assert {row["package_name"] for row in report["skipped"]} == {
        "Essential Finance Operations",
        "Business Finance Operations",
        "Finance Intelligence",
    }
    for row in report["skipped"]:
        assert set(row["missing"]) == set(PACKAGE_REQUIRED_FIELDS)
    # The Database Build Pack v1.0 seeds its own six packages (tests/test_pack_catalogue.py);
    # none of the blueprint's three is among them, because the blueprint states no code.
    names = {row.package_name for row in db.execute(select(ServicePackage)).scalars().all()}
    assert names.isdisjoint({row["package_name"] for row in report["skipped"]})


def test_every_role_has_one_draft_agent_version(db):
    seed_agent_versions(db)
    roles = db.execute(select(AgentRole)).scalars().all()
    versions = db.execute(select(AgentVersion)).scalars().all()

    by_role: dict = {}
    for version in versions:
        by_role.setdefault(version.agent_role_id, []).append(version)
    assert set(by_role) == {role.id for role in roles}
    seeded = {role_id: min(items, key=lambda v: v.version_number) for role_id, items in by_role.items()}
    assert all(version.version_number == 1 for version in seeded.values())
    assert {version.status for version in seeded.values()} == {"draft"}
    assert all(version.approved_at is None for version in seeded.values())

    chief = next(role for role in roles if role.agent_code == "EX-01")
    prompt = seeded[chief.id].system_prompt
    assert chief.mission in prompt
    assert "Responsibilities:" in prompt


def _approved_request(db, approval_type: ApprovalType, amount: str = "100.0000"):
    request = approval_service.create_request(
        db,
        activity="Bank transfer",
        approval_type=approval_type,
        requested_action=approval_service.BANK_TRANSFER_ACTION,
        target_type="bank_account",
        target_id="bank_transfer",
        tenant_id=None,
        amount=amount,
        currency="EGP",
        beneficiary="Supplier A",
    )
    approval_service.decide(
        db,
        request_id=request.id,
        decision=DecisionKind.APPROVED,
        approver_user_id=None,
        decided_by_label="test",
    )
    return request


def test_bank_transfer_is_blocked_without_any_approval(db):
    with pytest.raises(ApprovalRequired):
        approval_service.require_bank_transfer_approval(
            db, request_id=None, amount="100.0000", currency="EGP", beneficiary="Supplier A"
        )


def test_bank_transfer_is_blocked_on_a_client_approval(db):
    request = _approved_request(db, ApprovalType.CLIENT)
    with pytest.raises(ApprovalRequired) as excinfo:
        approval_service.require_bank_transfer_approval(
            db, request_id=request.id, amount="100.0000", currency="EGP", beneficiary="Supplier A"
        )
    assert "founder" in str(excinfo.value).lower()


def test_bank_transfer_opens_on_an_explicit_founder_approval(db):
    request = _approved_request(db, ApprovalType.FOUNDER)
    allowed = approval_service.require_bank_transfer_approval(
        db, request_id=request.id, amount="100.0000", currency="EGP", beneficiary="Supplier A"
    )
    assert allowed.id == request.id


def test_bank_transfer_refuses_a_changed_amount(db):
    request = _approved_request(db, ApprovalType.FOUNDER)
    from app.core.exceptions import Conflict

    with pytest.raises(Conflict):
        approval_service.require_bank_transfer_approval(
            db, request_id=request.id, amount="999.0000", currency="EGP", beneficiary="Supplier A"
        )

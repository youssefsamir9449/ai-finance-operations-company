"""Phase 2: tenant boundaries on the routes that take a tenant id from the caller.

BFB-001 Phase 2, authentication and tenant context. Two routes accept a tenant id
in the payload rather than in the path: an agent instance bound to a client, and a
user record created for a client. Both now check the caller's scope as well as the
caller's permission.

What these tests prove, precisely: a portal user is refused on both routes today,
and the refusal that answers is the permission gate, not the tenant check. The
tenant check is the second layer, and it is tested directly here so that its
behaviour is known for the day a client-facing role is granted one of those
permissions. Reporting the permission gate as if it were the tenant check would be
a claim about the wrong mechanism.
"""
from __future__ import annotations

import uuid

import pytest

from app.core.deps import Principal, ensure_tenant_access
from app.core.exceptions import NotFound


def test_a_portal_user_cannot_create_an_agent_instance(
    client, founder_headers, client_user
):
    role = client.get("/api/v1/agents?q=FO-05", headers=founder_headers).json()[0]

    refused = client.post(
        "/api/v1/agent-instances",
        headers=client_user["headers"],
        json={"agent_role_id": role["id"], "name": "portal instance"},
    )
    assert refused.status_code == 403, refused.text
    assert refused.json()["error"]["code"] == "PERMISSION_DENIED"


def test_a_portal_user_cannot_create_another_user(client, client_user, two_clients):
    suffix = uuid.uuid4().hex[:6]
    refused = client.post(
        "/api/v1/users",
        headers=client_user["headers"],
        json={
            "email": f"second-{suffix}@client.test",
            "display_name": "Second portal user",
            "password": "another-portal-password",
            "tenant_id": two_clients["a"],
        },
    )
    assert refused.status_code == 403, refused.text
    assert refused.json()["error"]["code"] == "PERMISSION_DENIED"


def test_the_tenant_check_refuses_another_tenant_and_allows_the_own():
    """The second layer, tested where it lives rather than through a permission wall."""
    mine, theirs = uuid.uuid4(), uuid.uuid4()
    portal = Principal(
        user_id=uuid.uuid4(),
        email="portal@client.test",
        tenant_id=mine,
        corporate_scope=False,
        permissions=frozenset(),
        is_founder=False,
    )
    # Refused as not-found on purpose: a 403 would disclose that the id exists.
    with pytest.raises(NotFound):
        ensure_tenant_access(portal, theirs)
    with pytest.raises(NotFound):
        ensure_tenant_access(portal, None)
    ensure_tenant_access(portal, mine)

    corporate = Principal(
        user_id=uuid.uuid4(),
        email="founder@test.local",
        tenant_id=None,
        corporate_scope=True,
        permissions=frozenset(),
        is_founder=True,
    )
    ensure_tenant_access(corporate, theirs)
    ensure_tenant_access(corporate, None)

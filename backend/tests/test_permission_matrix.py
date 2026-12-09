"""A user without a permission is refused, route by route.

The permission tests cover the mechanism: a role that lacks a code is refused, a
role that has it passes. What they do not cover is the routes themselves, so a
route could declare a permission the portal role does not hold and still answer,
if its dependency were wired wrong or forgotten in a nested router.

This walks the live application: every GET route with no path parameter whose
declared permission the portal user's role does not hold must answer 403
PERMISSION_DENIED. The list comes from the app and the catalogue, not from a
hand-written table, so a new route joins the check the day it is added.
"""
from __future__ import annotations

import ast
import pathlib

from sqlalchemy import select

from app.api import api_router
from app.core.config import settings
from app.modules.identity.models import Permission, Role, RolePermission

APP = pathlib.Path(__file__).resolve().parent.parent / "app"


def _permission_by_function() -> dict[tuple[str, str], str]:
    """(module, handler name) to the permission it requires.

    Handler names repeat across modules -- three routers have a ``list_sessions``
    -- so the module has to be part of the key.
    """
    mapping: dict[tuple[str, str], str] = {}
    for path in sorted(APP.rglob("router.py")):
        module = ".".join(path.relative_to(APP.parent).with_suffix("").parts)
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for child in ast.walk(node):
                if (
                    isinstance(child, ast.Call)
                    and getattr(child.func, "id", getattr(child.func, "attr", "")) == "require"
                    and child.args
                    and isinstance(child.args[0], ast.Constant)
                    and isinstance(child.args[0].value, str)
                ):
                    mapping[(module, node.name)] = child.args[0].value
                    break
    return mapping


def _routes():
    """Every route the API serves, as (path, methods, handler name, module).

    FastAPI keeps included routers lazy, so the app's own route list does not
    contain them; the include context does.
    """
    for included in api_router.routes:
        context = getattr(included, "include_context", None)
        if context is None:
            continue
        for route in included.original_router.routes:
            endpoint = getattr(route, "endpoint", None)
            if endpoint is None:
                continue
            yield (
                f"{settings.api_prefix}{context.prefix}{route.path}",
                getattr(route, "methods", set()) or set(),
                endpoint.__name__,
                endpoint.__module__,
            )


def _portal_permissions(admin_session) -> set[str]:
    from app.core.database import apply_scope

    apply_scope(admin_session, None, True)
    role = admin_session.execute(select(Role).where(Role.code == "client_owner")).scalar_one()
    return set(
        admin_session.execute(
            select(Permission.permission_code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == role.id)
        ).scalars()
    )


def test_a_permission_the_portal_role_lacks_is_refused_on_every_such_route(
    client, client_user, admin_session
):
    required = _permission_by_function()
    held = _portal_permissions(admin_session)

    checked = 0
    failures = []
    for path, methods, handler, module in _routes():
        if "GET" not in methods or "{" in path:
            continue
        code = required.get((module, handler))
        if code is None or code in held:
            continue
        checked += 1
        response = client.get(path, headers=client_user["headers"])
        if response.status_code != 403:
            failures.append(f"{path} requires {code}, answered {response.status_code}")

    assert checked > 10, f"only {checked} routes were checked; the walk is not seeing the app"
    assert failures == [], failures

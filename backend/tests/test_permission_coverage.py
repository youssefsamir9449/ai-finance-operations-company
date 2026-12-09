"""Every route that serves business data names a permission.

ACOS-001 Part 7.3 puts the permission check in the service layer, on every
endpoint. Most routes do it through ``require("...")``; a few used an inline
``principal.has(...)`` check, which enforces the same thing but is invisible to a
reader and to a test, and one route shipped without either.

This walks the routers and requires each route to declare ``require(...)``, with an
explicit allow-list for the routes that are guarded by something other than a
permission: the authentication endpoints themselves, and the two document-content
routes whose authority is a signed ticket rather than a session.
"""
from __future__ import annotations

import ast
import pathlib

APP = pathlib.Path(__file__).resolve().parent.parent / "app"

# Routes whose guard is deliberately not a permission.
ALLOWED = {
    "modules/identity/router.py:login",
    "modules/identity/router.py:token",
    "modules/identity/router.py:logout",
    "modules/identity/router.py:me",
    "modules/identity/router.py:list_sessions",
    "modules/identity/router.py:revoke_session",
    # The upload/download ticket is the authority; it is signed, it names the
    # tenant, and it expires. A permission would add nothing to it.
    "modules/documents/router.py:upload_content",
    "modules/documents/router.py:download_content",
}

HTTP = ("get", "post", "put", "patch", "delete")


def _routes():
    for path in sorted(APP.rglob("router.py")):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            decorators = [ast.unparse(d) for d in node.decorator_list]
            is_route = any(
                decorator.startswith("router.") and any(f".{verb}(" in decorator for verb in HTTP)
                for decorator in decorators
            )
            if is_route:
                yield f"{path.relative_to(APP)}:{node.name}", node


def test_every_route_declares_a_permission():
    unguarded = [
        name
        for name, node in _routes()
        if name not in ALLOWED and "require(" not in ast.unparse(node)
    ]
    assert unguarded == [], f"routes with no permission requirement: {unguarded}"


def test_the_allow_list_names_routes_that_exist():
    """An allow-list entry that matches nothing is a hole waiting to be named."""
    names = {name for name, _ in _routes()}
    assert ALLOWED <= names, f"allow-list entries that are not routes: {sorted(ALLOWED - names)}"


def test_the_walk_sees_the_routes():
    assert len(list(_routes())) > 100

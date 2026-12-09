"""A tenant id in the request body is a tenant id the caller chose.

Path parameters are covered by the tenant guard everywhere; the body is where it
is easy to forget, because the value looks like ordinary input. A route that
accepts a client_id in its payload and never checks it against the caller is an
invitation to write into another client's data, and row level security only
catches it when the session is not in corporate scope.

This walks the routers: for every route whose body schema carries a client_id or
tenant_id and whose handler reads it, the handler must reach
``ensure_tenant_access``, ``effective_tenant_filter``, or a helper in the same
module that does. It is a static check on purpose: it covers routes no test has
exercised yet, which is where the next one of these would hide.
"""
from __future__ import annotations

import ast
import pathlib

APP = pathlib.Path(__file__).resolve().parent.parent / "app"

TENANT_FIELDS = {"client_id", "tenant_id"}
GUARDS = {"ensure_tenant_access", "effective_tenant_filter"}

# Helpers that enforce the same rule by a stricter route: membership rather than
# the tenant on the principal. Named here so the check recognises them, and so
# that adding another one is a deliberate act rather than a silent hole.
MEMBERSHIP_GUARDS = {"_visible_client_ids"}


def _schemas_with_tenant_field() -> set[str]:
    names: set[str] = set()
    for path in APP.rglob("schemas.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ClassDef):
                fields = {
                    target.target.id
                    for target in node.body
                    if isinstance(target, ast.AnnAssign) and isinstance(target.target, ast.Name)
                }
                if fields & TENANT_FIELDS:
                    names.add(node.name)
    return names


def _calls(node: ast.AST) -> set[str]:
    called = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            name = child.func
            if isinstance(name, ast.Name):
                called.add(name.id)
            elif isinstance(name, ast.Attribute):
                called.add(name.attr)
    return called


def _module_guarded_helpers(tree: ast.Module) -> set[str]:
    """Functions in this module that reach a guard themselves."""
    guarded = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _calls(node) & GUARDS:
            guarded.add(node.name)
    return guarded


def _unguarded_routes() -> list[str]:
    schemas = _schemas_with_tenant_field()
    unguarded = []
    for path in sorted(APP.rglob("router.py")):
        tree = ast.parse(path.read_text())
        helpers = _module_guarded_helpers(tree)
        allowed = GUARDS | helpers | MEMBERSHIP_GUARDS
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            body_args = [
                argument.arg
                for argument in node.args.args
                if argument.annotation
                and any(schema in ast.unparse(argument.annotation) for schema in schemas)
            ]
            if not body_args:
                continue
            source = ast.unparse(node)
            reads_tenant = any(f"{arg}.client_id" in source or f"{arg}.tenant_id" in source for arg in body_args)
            if reads_tenant and not (_calls(node) & allowed):
                unguarded.append(f"{path.relative_to(APP)}:{node.name}")
    return unguarded


def test_every_route_that_reads_a_tenant_id_from_the_body_checks_it():
    unguarded = _unguarded_routes()
    assert unguarded == [], (
        "these routes take a tenant id from the request body without checking it against "
        f"the caller: {unguarded}"
    )


def test_the_walk_actually_finds_routes_to_check():
    """A check that matches nothing is not a check."""
    schemas = _schemas_with_tenant_field()
    assert {"TaskCreate", "DocumentUploadInit", "ClientAccountIn"} <= schemas

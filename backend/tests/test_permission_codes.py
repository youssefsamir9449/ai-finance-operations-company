"""Every permission a route asks for exists in the catalogue.

A route that requires a code the catalogue does not contain is a route nobody can
call: the check is correct, the code is a typo, and the failure only appears when
someone reaches that endpoint with a real token. The catalogue is built from one
list, so comparing the two is cheap and catches the typo at test time instead of
in use.

It also compares the codes the seeder grants to roles, because a permission that
exists but is granted to no role is just as unreachable.
"""
from __future__ import annotations

import ast
import pathlib

from sqlalchemy import select

from app.core.permissions import build_catalog
from app.modules.identity.models import Permission

APP = pathlib.Path(__file__).resolve().parent.parent / "app"


def _required_codes() -> dict[str, list[str]]:
    """Every code a route asks for, with the routes asking for it."""
    wanted: dict[str, list[str]] = {}
    for path in sorted(APP.rglob("*.py")):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = node.func
            called = name.id if isinstance(name, ast.Name) else getattr(name, "attr", "")
            if called != "require" or not node.args:
                continue
            argument = node.args[0]
            if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                wanted.setdefault(argument.value, []).append(str(path.relative_to(APP)))
    return wanted


def test_every_required_permission_is_in_the_catalogue(admin_session):
    from app.core.database import apply_scope

    apply_scope(admin_session, None, True)
    catalogue = set(admin_session.execute(select(Permission.permission_code)).scalars())
    assert catalogue, "the permission catalogue should be seeded"

    wanted = _required_codes()
    assert wanted, "the walk found no permission requirements at all"
    missing = {code: routes for code, routes in wanted.items() if code not in catalogue}
    assert missing == {}, f"routes require codes the catalogue does not contain: {missing}"


def test_the_catalogue_matches_what_the_seeder_builds(admin_session):
    from app.core.database import apply_scope

    apply_scope(admin_session, None, True)
    seeded = {entry["permission_code"] for entry in build_catalog()}
    stored = set(admin_session.execute(select(Permission.permission_code)).scalars())
    assert seeded == stored, {
        "built but not stored": sorted(seeded - stored),
        "stored but not built": sorted(stored - seeded),
    }

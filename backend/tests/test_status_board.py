"""The published board's figures must come from a run, not from memory.

`frontend/file-status/src/status.generated.json` is what the status board shows.
It is written by `backend/scripts/build_status.py` from a junit result, the
alembic revision graph and `frontend/file-status/status-log.json`. It can lie in
four ways, and this module fails on each of them:

* a figure that no longer matches the tree, because a test, a migration or the
  log changed and nobody regenerated (the recorded input hash stops matching),
* a migration head that moved without the file moving,
* a count that disagrees with the rows it summarises,
* a typed count coming back into the board's source.

The fix is always the same command, and every failure message says it.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

import pytest

BACKEND = pathlib.Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND / "scripts"))

import build_status  # noqa: E402

STATUS = ROOT / "frontend" / "file-status" / "src" / "status.generated.json"
LOG = ROOT / "frontend" / "file-status" / "status-log.json"
BOARD = ROOT / "frontend" / "file-status" / "src"
LIVE_APP = ROOT / "frontend" / "src"

@pytest.fixture(scope="module")
def status() -> dict:
    assert STATUS.exists(), f"{STATUS} does not exist; {REGENERATE}"
    return json.loads(STATUS.read_text(encoding="utf-8"))


def test_generated_file_matches_the_current_tree(status: dict) -> None:
    """A change to a test, a migration or the log must move the figures."""
    recorded = status["inputs_hash"]
    current = build_status.inputs_hash(LOG)
    assert recorded == current, (
        "the status figures were generated from a different tree than this one "
        f"(recorded {recorded}, current {current}); {REGENERATE}"
    )


def test_migration_head_is_the_current_head(status: dict) -> None:
    head, revisions = build_status.migration_graph()
    assert status["migrations"]["head"] == head, (
        f"the board shows head {status['migrations']['head']} but the chain is at {head}; "
        f"{REGENERATE}"
    )
    assert status["migrations"]["revisions"] == revisions


def test_suite_counts_add_up(status: dict) -> None:
    suite = status["suite"]
    assert suite["total"] == suite["passed"] + suite["skipped"] + suite["failed"]
    assert suite["total"] > 0, "a suite with no tests is not a result"


def test_every_count_matches_the_rows_it_summarises(status: dict) -> None:
    log = json.loads(LOG.read_text(encoding="utf-8"))
    kpis = {kpi["id"]: kpi for kpi in status["kpis"]}

    assert len(status["defects"]) == len(log["defects"])
    assert len(status["blockers"]) == len(log["blockers"])
    assert kpis["defects"]["value"] == str(len(log["defects"]))
    assert kpis["blockers"]["value"] == str(len(log["blockers"]))
    assert kpis["suite"]["value"] == f"{status['suite']['passed']} / {status['suite']['skipped']}"
    assert status["migrations"]["head"].startswith(kpis["migrations"]["value"]), (
        "the migration figure on the board is not a prefix of the real head"
    )
    assert {row["id"] for row in status["defects"]} == {row["id"] for row in log["defects"]}


def test_no_count_is_typed_into_the_board() -> None:
    """No figure on the page is typed into source.

    The status section that read `status.generated.json` is off the page now, but
    the rule it protected still holds: the blueprint must not carry a hand-typed
    KPI block.
    """
    blueprint = (BOARD / "blueprint.ts").read_text(encoding="utf-8")
    assert "export const KPIS" not in blueprint, (
        "a typed KPI block is back in the board's blueprint.ts; the figures come from "
        "status.generated.json, not from source"
    )


def _file_sources() -> list[pathlib.Path]:
    """Every application source the Files renderer compiles for this page."""
    return [
        path
        for path in sorted(BOARD.rglob("*"))
        if path.is_file() and path.suffix in {".ts", ".tsx"}
    ]


# The transports that would put the demonstration back on a network. Each entry
# is (regex, what it is), and the check runs over every File source, so a new
# transport or a new host fails here rather than only the old ones.
TRANSPORTS = (
    (r"\bfetch\s*\(", "fetch()"),
    (r"new\s+XMLHttpRequest", "XMLHttpRequest"),
    (r"new\s+WebSocket", "WebSocket"),
    (r"new\s+EventSource", "EventSource"),
    (r"\bsendBeacon\s*\(", "sendBeacon()"),
    (r"\baxios\b", "axios"),
    (r"import\.meta\.env", "a build-time environment read"),
)


def _code_only(text: str) -> str:
    """The source with its comments removed.

    The comments here explain the absence of these transports by name, so a scan
    over raw text would fail on its own documentation.
    """
    without_blocks = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    without_lines = re.sub(r"(?m)^\s*//.*$", "", without_blocks)
    return re.sub(r"\s//[^\n]*$", "", without_lines, flags=re.M)


def test_the_file_names_no_external_api_host() -> None:
    """The demonstration runs on synthetic data; it has nowhere to call.

    This is not "the old preview host is gone": any external host in the File's
    application sources fails, so a repoint at a tunnel or a different server
    cannot pass by being a different name.
    """
    hosts: list[str] = []
    for path in _file_sources():
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"https?://[^\s'\"`)>]+", text):
            hosts.append(f"{path.relative_to(ROOT).as_posix()}: {match.group(0)}")
    assert not hosts, f"the File's application sources name an external host: {hosts}"


def test_the_file_has_no_application_network_transport() -> None:
    """No fetch, socket, beacon, HTTP library or storage of a session."""
    offenders: list[str] = []
    for path in _file_sources():
        text = _code_only(path.read_text(encoding="utf-8"))
        for pattern, label in TRANSPORTS:
            if re.search(pattern, text):
                offenders.append(f"{path.relative_to(ROOT).as_posix()} uses {label}")
    assert not offenders, (
        "the demonstration must not reach a network or keep a session: " + "; ".join(offenders)
    )


def test_the_file_client_is_the_demo_stub() -> None:
    """The screens' client is the stub over `demo/fixtures`, not the live client."""
    client = (BOARD / "api" / "client.ts").read_text(encoding="utf-8")
    assert "Demo Stub" in client, "api/client.ts no longer says it is the demonstration's stub"
    assert "../demo/fixtures" in client and "createDemoData" in client, (
        "the File's client no longer answers from the synthetic fixtures"
    )
    for api_path in ("/api/v1", "/auth/login", "/auth/me", "/dashboard/company", "Bearer"):
        assert api_path not in client, (
            f"api/client.ts still carries the operational API path {api_path!r}"
        )
    for screen in ("views.tsx", "views-foundation.tsx", "views-finance.tsx", "portal.tsx", "auth.tsx"):
        text = (BOARD / "live" / screen).read_text(encoding="utf-8")
        assert "from '../api/client'" in text, f"{screen} no longer imports the File's client"


def test_the_demo_stub_is_not_overwritten_by_the_sync() -> None:
    """The stub is hand-maintained for the File; the sync must not own it."""
    import sync_file_sources

    assert "api/client.ts" not in sync_file_sources.COPIES, (
        "api/client.ts is back in the sync's COPIES, so the next sync would overwrite the "
        "Demo Stub with the operational client"
    )
    written = {path.name for path in sync_file_sources.wanted()}
    assert "client.ts" not in written, (
        "the sync still writes a client.ts into the File; the stub is not build output"
    )
    stub = (BOARD / "api" / "client.ts").read_text(encoding="utf-8")
    live = (LIVE_APP / "api" / "client.ts").read_text(encoding="utf-8")
    assert stub != live, "the File's client is byte-identical to the operational one again"
    assert not (BOARD / "api" / "config.ts").exists(), (
        "api/config.ts is back; the File has no base URL to configure"
    )


def test_the_demonstration_uses_no_real_authentication() -> None:
    """A synthetic principal, never a credential or a session token."""
    session = (BOARD / "demo" / "session.ts").read_text(encoding="utf-8")
    assert "demo.invalid" in session, "the demonstration identities are no longer reserved addresses"
    assert "demoPrincipal" in session and "auth_provider: 'demo'" in session
    client = (BOARD / "api" / "client.ts").read_text(encoding="utf-8")
    assert "startDemoSession" in client and "endDemoSession" in client
    for path in (BOARD / "api" / "client.ts", BOARD / "demo" / "session.ts"):
        text = path.read_text(encoding="utf-8")
        assert "Storage" not in text, (
            f"{path.relative_to(ROOT)} keeps a session in browser storage; the demonstration's "
            "identity is module state and nothing else"
        )
    for path in _file_sources():
        text = path.read_text(encoding="utf-8")
        assert "Bearer " not in text, f"{path.relative_to(ROOT)} still builds a bearer header"


def test_the_synthetic_banner_is_persistent() -> None:
    """One banner, outside the scrolling app window, on every demonstration screen."""
    page = (BOARD / "App.tsx").read_text(encoding="utf-8")
    assert "data-demo-banner" in page, "the demonstration's banner marker is gone"
    assert "عرض تجريبي ببيانات اصطناعية فقط" in page
    assert "لا يوجد اتصال بالخادم أو ببيانات العملاء الحقيقية" in page
    assert "الإجراءات محاكاة محلية وتُمسح عند إعادة التحميل" in page
    assert page.index("data-demo-banner") < page.index('className="fs-app"'), (
        "the banner moved inside the scrolling app window, where it can scroll away"
    )


def test_both_demonstration_personas_are_reachable() -> None:
    """Founder and portal, from one local switch, without a login."""
    session = (BOARD / "demo" / "session.ts").read_text(encoding="utf-8")
    assert "DEMO_PERSONAS" in session
    assert "corporate_scope: true" in session and "corporate_scope: false" in session, (
        "the two personas no longer reach the founder shell and the client portal respectively"
    )
    page = (BOARD / "App.tsx").read_text(encoding="utf-8")
    assert "DEMO_PERSONAS.map" in page and "data-persona" in page, (
        "the page no longer offers the persona switch"
    )
    assert "setPersona" in page


def test_the_board_does_not_depend_on_the_demonstration() -> None:
    """The engineering-status board reads generated figures, not fixtures."""
    board = (BOARD / "board.tsx").read_text(encoding="utf-8")
    assert "../api/client" not in board and "./demo/" not in board, (
        "the status board now reads the demonstration's data layer"
    )
    page = (BOARD / "App.tsx").read_text(encoding="utf-8")
    assert "StatusBoard" in page, "the status board is no longer on the page"


def test_the_fixtures_carry_only_invented_identities() -> None:
    """Every address in the demonstration is a reserved, non-routable one."""
    addresses: set[str] = set()
    for path in sorted((BOARD / "demo").glob("*.ts")):
        addresses.update(re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+", path.read_text(encoding="utf-8")))
    assert addresses, "the demonstration has no synthetic identities"
    for address in sorted(addresses):
        assert address.endswith(".invalid"), f"{address} is not a reserved demonstration address"


def test_no_credential_is_stored_in_the_file() -> None:
    """The File carries the login screen, never the account."""
    literal = re.compile(r"""password\s*[:=]\s*['"][^'"]+['"]""")
    for path in BOARD.rglob("*"):
        if not path.is_file() or path.suffix not in {".ts", ".tsx", ".json", ".md", ".css"}:
            continue
        text = path.read_text(encoding="utf-8")
        assert not literal.search(text), f"{path.relative_to(ROOT)} carries a password literal"
        assert "founder@aicos" not in text, f"{path.relative_to(ROOT)} carries the founder account"
        assert not re.search(r"(ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})", text), (
            f"{path.relative_to(ROOT)} carries a token"
        )


def test_file_copies_match_their_source_of_truth() -> None:
    """The File's copies are build output: they must equal what the sync writes."""
    sys.path.insert(0, str(BACKEND / "scripts"))
    import sync_file_sources

    stale = []
    for path, text in sorted(sync_file_sources.wanted().items()):
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != text:
            stale.append(path.relative_to(ROOT).as_posix())
    assert not stale, (
        f"these File copies no longer match frontend/src: {stale}. They are build output, "
        "not source: run `cd backend && python scripts/sync_file_sources.py`."
    )


def test_the_file_root_is_a_copy_of_the_app_root() -> None:
    """The gate that picks founder or portal in the File is the app's own root.

    `frontend/file-status/src/root.tsx` decides which surface the published File
    renders, so a hand-kept twin could send a portal identity to the founder shell
    with nothing failing. It belongs in the sync's `COPIES`, and this checks both
    that it stays there and that the copy on disk is what the sync would write.
    """
    import sync_file_sources

    assert sync_file_sources.COPIES.get("root.tsx") == "root.tsx", (
        "root.tsx is not in the sync's COPIES; the File's founder-or-portal gate can "
        "drift from frontend/src/root.tsx without failing a build"
    )
    expected = sync_file_sources.wanted()[BOARD / "root.tsx"]
    current = (BOARD / "root.tsx").read_text(encoding="utf-8")
    assert current == expected, (
        "frontend/file-status/src/root.tsx no longer matches frontend/src/root.tsx; "
        "run `cd backend && python scripts/sync_file_sources.py`"
    )


def test_the_file_carries_every_live_screen() -> None:
    """A screen missing from the File is a screen the published app does not have."""
    for source in sorted((ROOT / "frontend" / "src" / "live").iterdir()):
        if source.suffix not in {".tsx", ".css"}:
            continue
        assert (BOARD / "live" / source.name).exists(), f"{source.name} is not in the File"


def test_the_page_keeps_the_board_and_the_app_but_not_the_status_block() -> None:
    """He asked for the status block to come off the page, not for the board.

    The header, the note, the nine tabs and the blueprint stay, and the app stays
    one click away behind its tab. What went is the generated status section.
    """
    page = (BOARD / "App.tsx").read_text(encoding="utf-8")
    assert "StatusBoard" in page and "from './root'" in page
    board = (BOARD / "board.tsx").read_text(encoding="utf-8")
    assert "hq-status" not in board
    assert "status.generated.json" not in board


# --- The demonstration's organization is the approved blueprint -----------------
#
# The blueprint in `frontend/src/blueprint.ts` is the approved organizational
# structure; the File carries a synchronized copy of it, and the demonstration's
# divisions, roles and agents are derived from that copy in
# `frontend/file-status/src/demo/organization.ts`. These tests read the blueprint
# data itself rather than looking for the numbers in a fixture file, so they fail
# when the two drift apart in either direction.

BLUEPRINT = LIVE_APP / "blueprint.ts"
FILE_BLUEPRINT = BOARD / "blueprint.ts"
ORGANIZATION = BOARD / "demo" / "organization.ts"
FIXTURES = BOARD / "demo" / "fixtures.ts"


def _blueprint_array(source: str, name: str) -> list[dict]:
    """The literal JSON array behind `export const <name>: T[] = [...]`."""
    start = source.index(f"export const {name}")
    opening = source.index("= [", start) + 2
    depth = 0
    for position in range(opening, len(source)):
        character = source[position]
        if character == "[":
            depth += 1
        elif character == "]":
            depth -= 1
            if depth == 0:
                return json.loads(source[opening : position + 1])
    raise AssertionError(f"{name} in {BLUEPRINT} has no closing bracket")


@pytest.fixture(scope="module")
def blueprint() -> dict[str, list[dict]]:
    assert BLUEPRINT.exists(), f"{BLUEPRINT} does not exist"
    source = BLUEPRINT.read_text(encoding="utf-8")
    return {
        "divisions": _blueprint_array(source, "DIVISIONS"),
        "roles": _blueprint_array(source, "ROLES"),
        "agents": _blueprint_array(source, "AGENTS"),
    }


def test_the_blueprint_is_the_approved_one(blueprint: dict[str, list[dict]]) -> None:
    """7 divisions, 83 roles, 20 of them active in Phase 1, and 6 agents."""
    divisions = blueprint["divisions"]
    roles = blueprint["roles"]
    agents = blueprint["agents"]
    active = [role for role in roles if role["active"]]
    assert len(divisions) == 7, f"the blueprint has {len(divisions)} divisions, not 7"
    assert len(roles) == 83, f"the blueprint has {len(roles)} roles, not 83"
    assert len(active) == 20, f"{len(active)} roles are active, not 20"
    assert len(roles) - len(active) == 63, "the inactive role count is not 63"
    assert len(agents) == 6, f"the blueprint has {len(agents)} agents, not 6"


def test_the_division_totals_reconcile_with_the_roles(
    blueprint: dict[str, list[dict]],
) -> None:
    """Each division's stated role and active counts match the roles filed under it."""
    divisions = blueprint["divisions"]
    roles = blueprint["roles"]
    for division in divisions:
        filed = [role for role in roles if role["div"] == division["id"]]
        assert len(filed) == division["roles"], (
            f"division {division['id']} says {division['roles']} roles and holds {len(filed)}"
        )
        assert sum(1 for role in filed if role["active"]) == division["active"], (
            f"division {division['id']} says {division['active']} active roles and holds "
            f"{sum(1 for role in filed if role['active'])}"
        )
    assert sum(division["roles"] for division in divisions) == len(roles)
    assert sum(division["active"] for division in divisions) == sum(
        1 for role in roles if role["active"]
    )


def test_every_role_belongs_to_a_division(blueprint: dict[str, list[dict]]) -> None:
    division_ids = {division["id"] for division in blueprint["divisions"]}
    orphans = [role["id"] for role in blueprint["roles"] if role["div"] not in division_ids]
    assert not orphans, f"roles filed under no known division: {orphans}"


def test_every_division_chief_is_a_defined_role(blueprint: dict[str, list[dict]]) -> None:
    role_ids = {role["id"] for role in blueprint["roles"]}
    missing = [
        division["chief"]
        for division in blueprint["divisions"]
        if division["chief"] not in role_ids
    ]
    assert not missing, f"division chiefs that are not roles: {missing}"


def test_every_agent_role_assignment_is_a_defined_role(
    blueprint: dict[str, list[dict]],
) -> None:
    """The two sides of an assignment are one mapping, and they must agree exactly.

    The blueprint states each assignment twice: `AGENTS[].roles` lists the roles an
    agent holds, and `ROLES[].agent` names the agent that holds a role. A change to
    one side alone would leave the other describing a different organization, so
    this test reads both and compares them, and then checks that what the agents
    hold is exactly the set of active roles.
    """
    roles = blueprint["roles"]
    agents = blueprint["agents"]
    role_ids = {role["id"] for role in roles}
    agent_ids = {agent["id"] for agent in agents}

    # Every role an agent lists exists, and every role names an agent that exists.
    unknown: list[str] = []
    for agent in agents:
        for role_id in agent["roles"]:
            if role_id not in role_ids:
                unknown.append(f"{agent['id']} -> {role_id}")
    assert not unknown, f"agent-role assignments with no such role: {unknown}"
    backwards = [
        f"{role['id']} -> {role['agent']}"
        for role in roles
        if role["agent"] is not None and role["agent"] not in agent_ids
    ]
    assert not backwards, f"roles assigned to an agent that is not defined: {backwards}"

    # A. For each agent, what it lists and what the roles point back at are the same set.
    for agent in agents:
        declared = agent["roles"]
        assert len(declared) == len(set(declared)), (
            f"{agent['id']} lists a role more than once: {declared}"
        )
        pointed = {role["id"] for role in roles if role["agent"] == agent["id"]}
        assert set(declared) == pointed, (
            f"{agent['id']} lists {sorted(set(declared))} and the roles point at it with "
            f"{sorted(pointed)}; the two sides of the assignment must agree"
        )

    # B. No duplicates: a role belongs to at most one agent.
    owner: dict[str, str] = {}
    doubled: list[str] = []
    for agent in agents:
        for role_id in agent["roles"]:
            if role_id in owner:
                doubled.append(f"{role_id}: {owner[role_id]} and {agent['id']}")
            owner[role_id] = agent["id"]
    assert not doubled, f"roles assigned to more than one agent: {doubled}"

    # C. What the agents hold is exactly the active roles: every active role has an
    # agent, no inactive role has one, and every assigned role is active.
    assigned = set(owner)
    active = {role["id"] for role in roles if role["active"]}
    assert assigned == active, (
        "the roles the agents hold and the active roles must be the same set; "
        f"assigned but not active: {sorted(assigned - active)}; "
        f"active but unassigned: {sorted(active - assigned)}"
    )
    inactive_assigned = [
        f"{role['id']} -> {role['agent']}"
        for role in roles
        if role["agent"] is not None and not role["active"]
    ]
    assert not inactive_assigned, f"inactive roles assigned to an agent: {inactive_assigned}"


def test_the_demonstration_derives_its_organization_from_the_blueprint() -> None:
    """No second blueprint: the organization module imports the File's copy."""
    assert ORGANIZATION.exists(), f"{ORGANIZATION} does not exist"
    source = _code_only(ORGANIZATION.read_text(encoding="utf-8"))
    imports = re.search(r"import\s*\{([^}]*)\}\s*from\s*'\.\./blueprint'", source)
    assert imports is not None, "organization.ts does not import from '../blueprint'"
    imported = {name.strip() for name in imports.group(1).split(",") if name.strip()}
    for name in ("DIVISIONS", "ROLES", "AGENTS"):
        assert name in imported, f"organization.ts does not use the blueprint's {name}"
    for builder, source_array in (
        ("demoDepartments", "DIVISIONS.map"),
        ("demoPositions", "ROLES.map"),
        ("demoReportingRelationships", "ROLES.map"),
        ("demoAgents", "AGENTS.map"),
    ):
        rest = source[source.index(f"export function {builder}") + 1 :]
        following = rest.find("export function")
        body = rest if following < 0 else rest[:following]
        assert source_array in body, (
            f"{builder} does not map the blueprint's {source_array.split('.')[0]}"
        )


def test_the_fixtures_do_not_restate_the_organization() -> None:
    """The fixtures read the organization module instead of defining their own."""
    fixtures = _code_only(FIXTURES.read_text(encoding="utf-8"))
    imports = re.search(r"import\s*\{([^}]*)\}\s*from\s*'\./organization'", fixtures)
    assert imports is not None, "fixtures.ts does not import './organization'"
    imported = {name.strip() for name in imports.group(1).split(",") if name.strip()}
    for name in (
        "demoDepartments",
        "demoPositions",
        "demoReportingRelationships",
        "demoAgents",
    ):
        assert name in imported, f"fixtures.ts does not use {name}"
    invented = re.findall(r"demo-(?:dept|pos|role|rel|agent)-[a-z0-9-]+", fixtures)
    assert not invented, f"the fixtures still define their own organization ids: {invented[:5]}"


def test_the_demo_page_states_the_blueprint_figures() -> None:
    """The page says where the demonstration's organization comes from, in numbers."""
    page = _code_only((BOARD / "App.tsx").read_text(encoding="utf-8"))
    assert "data-demo-org-summary" in page, "the page does not carry the blueprint summary"
    assert "DIVISIONS.length" in page and "ROLES.length" in page and "AGENTS.length" in page, (
        "the summary does not read its figures from the blueprint"
    )

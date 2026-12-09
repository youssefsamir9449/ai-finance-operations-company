"""Which endpoints carry an explicit tenant guard in their own handler?"""
import inspect, json, sys
sys.path.insert(0, ".")
from app.api import api_router as app

GUARDS = ("ensure_tenant_access", "effective_tenant_filter", "apply_scope", "_client(", "_get_client", "_transaction(", "_document(", "_evidence_document", "_visible_client_ids")
def walk(routes, prefix=""):
    out = []
    for route in routes:
        original = getattr(route, "original_router", None)
        if original is not None:
            out.extend(walk(original.routes, prefix))
            continue
        sub = getattr(route, "routes", None)
        if sub:
            out.extend(walk(sub, prefix + getattr(route, "path", "")))
        else:
            out.append((prefix, route))
    return out

rows = []
for prefix, route in walk(app.routes):
    path = prefix + getattr(route, "path", "")
    methods = sorted(getattr(route, "methods", []) or [])
    endpoint = getattr(route, "endpoint", None)
    if endpoint is None or not methods:
        continue
    try:
        src = inspect.getsource(endpoint)
    except OSError:
        src = ""
    guarded = any(g in src for g in GUARDS)
    if not guarded:
        # A handler can delegate the check to a private helper in its own module.
        import re as _re
        module = sys.modules.get(endpoint.__module__)
        for name in set(_re.findall(r"\b(_[a-z][a-z0-9_]*)\(", src)):
            helper = getattr(module, name, None)
            if helper is None:
                continue
            try:
                helper_src = inspect.getsource(helper)
            except (OSError, TypeError):
                continue
            if any(g in helper_src for g in GUARDS):
                guarded = True
                break
    touches_client = ("client" in path.lower()) or ("client_id" in src) or ("tenant_id" in src)
    rows.append({
        "touches_client": touches_client,
        "path": path,
        "methods": ",".join(m for m in methods if m not in ("HEAD", "OPTIONS")),
        "module": endpoint.__module__,
        "guarded": guarded,
    })

total = len(rows)
guarded = sum(1 for r in rows if r["guarded"])
unguarded = [r for r in rows if not r["guarded"]]
print(f"routes: {total}, with an explicit tenant guard in the handler: {guarded}, without: {len(unguarded)}")
print("\nwithout an explicit guard, grouped by module:")
from collections import Counter
for module, count in Counter(r["module"] for r in unguarded).most_common():
    print(f"  {module}: {count}")
client_scoped = [r for r in rows if r["touches_client"]]
print(f"\nclient-scoped routes: {len(client_scoped)}, guarded in the handler: "
      f"{sum(1 for r in client_scoped if r['guarded'])}, "
      f"without an explicit guard: {sum(1 for r in client_scoped if not r['guarded'])}")
print("\nclient-scoped routes with no explicit guard in the handler:")
for r in client_scoped:
    if not r["guarded"]:
        print(f"  {r['methods']:12s} {r['path']}")

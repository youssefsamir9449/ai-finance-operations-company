"""How the runtime names the instance it runs under.

The runner does not pick an instance from the registry: it derives one name from
the role and the tenant, and uses the row with that name (TIS-001 Part 4.3 B).
The name is therefore part of the isolation guarantee, not a label, so it is
derived in one place and read from there by everything that has to agree on it:
the runner that creates and uses the instance, and the API that has to show an
operator which instances the runtime actually uses.
"""
from __future__ import annotations

import uuid


def runtime_instance_name(agent_code: str, client_id: uuid.UUID | None) -> str:
    """The one name the runner uses for this role in this tenant."""
    return f"{agent_code} runtime ({client_id or 'corporate'})"


__all__ = ["runtime_instance_name"]

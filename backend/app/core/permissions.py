"""Action categories, approval types and the permission catalog.

Every value here is taken from the blueprint:

* The four action categories are ACOS-001 Part 8.2 (Read, Prepare,
  Controlled Write, Restricted Action).
* The three approval types are ACOS-001 Part 8.3 (Founder, Client,
  External Professional).
* The nine permission resources are the API groups of ACOS-001 Part 11.1.
* The five authority levels used by the approval engine are the four levels of
  Master Blueprint Part 11.1 plus "none" for actions no agent may perform.

The permission catalog is therefore a cross product of two stated lists, not an
invented business rule. Anything the documents do not state (which role holds
which permission) is seeded from the blueprint text and reported as such.
"""
from __future__ import annotations

import enum


class ActionCategory(str, enum.Enum):
    READ = "read"
    PREPARE = "prepare"
    CONTROLLED_WRITE = "controlled_write"
    RESTRICTED_ACTION = "restricted_action"

    @property
    def requires_approval(self) -> bool:
        return self is ActionCategory.RESTRICTED_ACTION


class ApprovalType(str, enum.Enum):
    FOUNDER = "founder"
    CLIENT = "client"
    EXTERNAL_PROFESSIONAL = "external_professional"


class AuthorityLevel(str, enum.Enum):
    """Master Blueprint Part 11.1 authority levels."""

    AUTONOMOUS = "level_1_autonomous"
    CONTROLLED = "level_2_controlled"
    HUMAN_APPROVAL = "level_3_human_or_client_approval"
    HUMAN_ONLY = "level_4_human_only"


class Resource(str, enum.Enum):
    """API groups, ACOS-001 Part 11.1."""

    IDENTITY = "identity"
    ORGANIZATION = "organization"
    AGENT = "agent"
    CLIENT = "client"
    TASK = "task"
    WORKFLOW = "workflow"
    APPROVAL = "approval"
    DOCUMENT = "document"
    REPORTING = "reporting"
    # DBI-001 Part 24 lists security.read and security.emergency.suspend as
    # permission codes, so security is a resource in the same cross product.
    SECURITY = "security"


RESOURCES: tuple[str, ...] = tuple(resource.value for resource in Resource)
ACTION_CATEGORIES: tuple[str, ...] = tuple(category.value for category in ActionCategory)


def permission_code(resource: str, action: ActionCategory | str) -> str:
    action_value = action.value if isinstance(action, ActionCategory) else action
    return f"{resource}:{action_value}"


def build_catalog() -> list[dict[str, str]]:
    """The 40 permissions: ten resources x four action categories."""
    catalog: list[dict[str, str]] = []
    for resource in RESOURCES:
        for category in ActionCategory:
            catalog.append(
                {
                    "permission_code": permission_code(resource, category),
                    "resource": resource,
                    "action": category.value,
                    "description": f"{category.name.title().replace('_', ' ')} on {resource} resources",
                }
            )
    return catalog

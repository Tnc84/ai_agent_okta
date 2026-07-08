from dataclasses import dataclass
from typing import Literal

ToolKind = Literal["read", "admin"]


@dataclass(frozen=True)
class ToolSpec:
    name: str
    kind: ToolKind
    required_permission: str
    requires_confirmation: bool
    description: str
    required_args: tuple[str, ...] = ()


TOOL_REGISTRY: dict[str, ToolSpec] = {
    "who_am_i": ToolSpec(
        name="who_am_i",
        kind="read",
        required_permission="read:self",
        requires_confirmation=False,
        description="Return the caller profile and group memberships.",
    ),
    "check_access": ToolSpec(
        name="check_access",
        kind="read",
        required_permission="read:self",
        requires_confirmation=False,
        description="Check whether the caller can access an application or resource.",
        required_args=("group",),
    ),
    "onboarding_help": ToolSpec(
        name="onboarding_help",
        kind="read",
        required_permission="read:self",
        requires_confirmation=False,
        description="Answer onboarding questions from tenant knowledge.",
        required_args=("question",),
    ),
    "list_user_access": ToolSpec(
        name="list_user_access",
        kind="admin",
        required_permission="admin:access",
        requires_confirmation=False,
        description="List group/app assignments for a user (admin, read-only).",
        required_args=("user_id",),
    ),
    "assign_group": ToolSpec(
        name="assign_group",
        kind="admin",
        required_permission="admin:access",
        requires_confirmation=True,
        description="Assign an Okta group to a user (write).",
        required_args=("user_id", "group_id"),
    ),
    "revoke_group": ToolSpec(
        name="revoke_group",
        kind="admin",
        required_permission="admin:access",
        requires_confirmation=True,
        description="Revoke an Okta group from a user (write).",
        required_args=("user_id", "group_id"),
    ),
}


def get_tool_spec(name: str) -> ToolSpec | None:
    return TOOL_REGISTRY.get(name)

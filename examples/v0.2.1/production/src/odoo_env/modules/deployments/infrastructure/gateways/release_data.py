"""The release as plain data, in the file of production and in each backup."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from odoo_env.modules.deployments.domain.release import Release
from odoo_env.shared.failure import Failure


def to_data(release: Release) -> dict[str, Any]:
    return {"id": release.id, "odoo_image": release.odoo_image,
            "commits": dict(release.commits), "libraries": list(release.libraries)}


def from_data(data: Mapping[str, Any]) -> Release:
    try:
        return Release(data["id"], data["odoo_image"], dict(data["commits"]),
                       tuple(data["libraries"]))
    except (KeyError, TypeError, ValueError):
        raise Failure("INVALID_RELEASE", release="") from None


def image_name(name: str, release: Release) -> str:
    return f"{name}:{release.id}"

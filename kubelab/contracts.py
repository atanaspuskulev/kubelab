"""Neutral contracts shared by orchestration, handlers and package adapters."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PackageRequirement:
    name: str
    package_name: str
    executable: str
    source: str
    repository_components: tuple[str, ...] = ()


@dataclass
class PackageEvidence:
    installed: bool | None = None
    installed_version: str | None = None
    package_available: bool | None = None
    candidate_version: str | None = None
    operational: bool | None = None
    platform_compatible: bool | None = None
    evidence: list[str] = field(default_factory=list)
    recommended_next_action: str | None = None

"""Side-effect-free dependency installation plans."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from kubelab.contracts import PackageRequirement
from kubelab.host_discovery import DependencyResult, DiscoveryReport


@dataclass(frozen=True)
class PlannedPackage:
    requirement: PackageRequirement
    reason: str
    candidate_version: str | None


@dataclass
class InstallationPlan:
    status: str
    distribution: str | None
    packages: tuple[PlannedPackage, ...] = ()
    unresolved: list[str] = field(default_factory=list)
    diagnostics: list[str] = field(default_factory=list)
    requires_privilege: bool = False
    dry_run: bool = True

    @property
    def package_names(self) -> tuple[str, ...]:
        return tuple(item.requirement.package_name for item in self.packages)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "distribution": self.distribution,
            "packages": [
                {
                    "name": item.requirement.name,
                    "package_name": item.requirement.package_name,
                    "candidate_version": item.candidate_version,
                    "reason": item.reason,
                    "source": item.requirement.source,
                    "repository_components": item.requirement.repository_components,
                }
                for item in self.packages
            ],
            "unresolved": list(self.unresolved),
            "diagnostics": list(self.diagnostics),
            "requires_privilege": self.requires_privilege,
            "dry_run": self.dry_run,
        }


def build_installation_plan(
    report: DiscoveryReport,
    distribution: str | None,
    requirements: Iterable[PackageRequirement],
    *,
    dry_run: bool,
) -> InstallationPlan:
    packages: list[PlannedPackage] = []
    unresolved: list[str] = []
    diagnostics: list[str] = []
    if report.execution_status != "success":
        unresolved.append("discovery execution did not complete successfully")
    if report.errors:
        unresolved.extend(f"discovery: {error}" for error in report.errors)
    if report.host_compatibility == "unsupported":
        unresolved.append("host compatibility is confirmed unsupported")
    if unresolved:
        return InstallationPlan(
            status="indeterminate",
            distribution=distribution,
            unresolved=unresolved,
            diagnostics=["No installation command generated from failed or unsupported discovery."],
            dry_run=dry_run,
        )
    for requirement in requirements:
        evidence = report.dependencies.get(requirement.name)
        if evidence is None:
            unresolved.append(f"{requirement.name}: discovery provided no evidence")
            continue
        _classify_requirement(requirement, evidence, packages, unresolved)
    status = "ready" if not unresolved else "indeterminate"
    if packages:
        diagnostics.append("Installation requires explicit authorization and privilege.")
    if not packages and not unresolved:
        diagnostics.append("All requested dependencies are already satisfied.")
    return InstallationPlan(
        status=status,
        distribution=distribution,
        packages=tuple(packages),
        unresolved=unresolved,
        diagnostics=diagnostics,
        requires_privilege=bool(packages),
        dry_run=dry_run,
    )


def _classify_requirement(
    requirement: PackageRequirement,
    evidence: DependencyResult,
    packages: list[PlannedPackage],
    unresolved: list[str],
) -> None:
    if evidence.installed is True:
        if evidence.operational is False:
            unresolved.append(f"{requirement.name}: installed but operational check failed")
        elif evidence.operational is None:
            unresolved.append(f"{requirement.name}: operational status is indeterminate")
        elif evidence.platform_compatible is False:
            unresolved.append(f"{requirement.name}: platform compatibility is negative")
        return
    if evidence.installed is None:
        unresolved.append(f"{requirement.name}: installed state is indeterminate")
        return
    if evidence.package_available is True and evidence.candidate_version:
        packages.append(
            PlannedPackage(
                requirement,
                "dependency is absent and a local package candidate is available",
                evidence.candidate_version,
            )
        )
        return
    unresolved.append(
        f"{requirement.name}: package candidate is unavailable or indeterminate; no install command generated"
    )

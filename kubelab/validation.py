"""Common post-install validation using the TASK-02 discovery API."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from kubelab.host_discovery import DiscoveryReport
from kubelab.contracts import PackageRequirement


@dataclass(frozen=True)
class ValidationResult:
    success: bool
    verified: tuple[str, ...] = ()
    failures: tuple[str, ...] = ()
    unknowns: tuple[str, ...] = ()


def validate_post_install(
    report: DiscoveryReport, requirements: Sequence[PackageRequirement]
) -> ValidationResult:
    verified: list[str] = []
    failures: list[str] = []
    unknowns: list[str] = []
    if report.execution_status != "success" or report.host_compatibility == "unsupported":
        failures.append("Host checks did not pass after installation. Run python3 -m kubelab.doctor for details.")
    for requirement in requirements:
        name = requirement.name
        evidence = report.dependencies.get(name)
        if evidence is None:
            failures.append(f"{name}: no post-install discovery evidence")
        elif evidence.installed is False or evidence.operational is False or evidence.platform_compatible is False:
            failures.append(f"{name}: post-install dependency check failed")
        elif evidence.installed is None or evidence.operational is None:
            unknowns.append(f"{name}: post-install status could not be verified")
        else:
            verified.append(name)
    success = not failures and not unknowns
    return ValidationResult(success, tuple(verified), tuple(failures), tuple(unknowns))

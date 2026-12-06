"""APT and dpkg adapter for Ubuntu bootstrap discovery and installation."""

from __future__ import annotations

from typing import Callable, Sequence

from kubelab.command import CommandRunner
from kubelab.contracts import PackageEvidence, PackageRequirement


def parse_apt_policy(content: str) -> tuple[bool | None, str | None]:
    for line in content.splitlines():
        field = line.strip()
        if field.startswith("Candidate:"):
            candidate = field.partition(":")[2].strip()
            if candidate in {"", "(none)"}:
                return False, None
            return True, candidate
    return None, None


def parse_dpkg_status(content: str) -> tuple[bool | None, str | None]:
    line = content.strip()
    if not line:
        return None, None
    fields = line.split("\t")
    if fields[0] not in {"install ok installed", "deinstall ok config-files"}:
        return None, None
    installed = fields[0] == "install ok installed"
    version = fields[1] if len(fields) >= 2 and fields[1] else None
    return installed, version


class AptAdapter:
    def __init__(
        self,
        runner: CommandRunner,
        which: Callable[[str], str | None],
    ) -> None:
        self.runner = runner
        self.which = which

    def inspect_local_metadata(self, requirement: PackageRequirement) -> PackageEvidence:
        result = PackageEvidence()
        status = self.runner.run(
            ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", requirement.package_name)
        )
        installed, version = parse_dpkg_status(status.stdout)
        if status.returncode == 0:
            result.installed = installed
            result.installed_version = version
            result.evidence.append("dpkg-query local package status")
        elif status.returncode is None:
            result.evidence.append("dpkg-query was unavailable or indeterminate")
        elif "no packages found matching" in status.stderr.lower():
            if self.which(requirement.executable):
                result.installed = True
                result.evidence.append(
                    "dpkg-query found no package record; executable is present in PATH"
                )
            else:
                result.installed = False
                result.evidence.append("dpkg-query reported no installed package")
        elif self.which(requirement.executable):
            result.installed = True
            result.evidence.append(
                "dpkg-query did not confirm the package; executable is present in PATH"
            )
        else:
            result.evidence.append("dpkg-query failed without establishing installed status")

        policy = self.runner.run(("apt-cache", "policy", requirement.package_name))
        if policy.returncode == 0:
            result.package_available, result.candidate_version = parse_apt_policy(policy.stdout)
            result.evidence.append("apt-cache local metadata; repositories were not refreshed")
        else:
            result.evidence.append("apt-cache policy failed; availability is indeterminate")

        if self.which(requirement.executable):
            operational = self.runner.run((requirement.executable, "--version"))
            if operational.returncode is not None:
                result.operational = operational.returncode == 0
                if result.operational and not result.installed_version:
                    result.installed_version = _first_line(operational.stdout)
            else:
                result.evidence.append("operational check was unavailable or indeterminate")
            result.evidence.append(f"{requirement.executable} --version")
        else:
            result.evidence.append(f"{requirement.executable} is not present in PATH")

        result.platform_compatible = None

        if result.installed is False:
            if result.package_available is True:
                result.recommended_next_action = "Include the package in the authorized installation plan."
            else:
                result.recommended_next_action = "Resolve package metadata before planning installation."
        elif result.operational is False:
            result.recommended_next_action = "Investigate the operational error; do not weaken security controls."
        else:
            result.recommended_next_action = "Validate the dependency again after any authorized installation."
        return result

    @staticmethod
    def build_install_command(package_names: Sequence[str]) -> tuple[str, ...]:
        if not package_names:
            return ()
        return ("apt-get", "install", "--yes", *package_names)


def _first_line(value: str) -> str | None:
    line = value.strip().splitlines()
    return line[0] if line else None

"""Read-only host discovery for the Kubelab bootstrap workflow.

This module intentionally reports evidence and uncertainty separately. It does
not install packages, refresh repositories, change host state, or provision VMs.
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable

from kubelab.command import CommandResult, CommandRunner
from kubelab.distribution import package_manager_available, parse_os_release, select_distribution
from kubelab.handlers import handler_for


EXIT_SUCCESS = 0
EXIT_UNSUPPORTED = 10
EXIT_OPERATIONAL_CHECK = 11


@dataclass
class DependencyResult:
    name: str
    installed: bool | None = None
    installed_version: str | None = None
    package_available: bool | None = None
    candidate_version: str | None = None
    operational: bool | None = None
    platform_compatible: bool | None = None
    evidence: list[str] = field(default_factory=list)
    recommended_next_action: str | None = None


@dataclass
class DiscoveryReport:
    schema_version: str
    execution_status: str
    host_compatibility: str
    dependency_readiness: str
    os: dict[str, Any]
    environment: dict[str, Any]
    virtualization: dict[str, Any]
    resources: dict[str, Any]
    privileges: dict[str, Any]
    secure_boot: dict[str, Any]
    dependencies: dict[str, DependencyResult]
    conflicts: list[dict[str, Any]]
    warnings: list[str]
    blockers: list[str]
    unknowns: list[str]
    recommended_next_actions: list[str]
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["dependencies"] = {
            name: asdict(value) for name, value in self.dependencies.items()
        }
        return result

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n"


def parse_apt_candidate(content: str) -> str | None:
    """Compatibility wrapper retained for TASK-02 callers."""
    from kubelab.package_managers.apt import parse_apt_policy

    _available, candidate = parse_apt_policy(content)
    return candidate


def parse_apt_policy(content: str) -> tuple[bool | None, str | None]:
    """Compatibility wrapper retained for TASK-02 callers."""
    from kubelab.package_managers.apt import parse_apt_policy as parse_policy

    return parse_policy(content)


def parse_dpkg_status(content: str) -> tuple[bool | None, str | None]:
    """Compatibility wrapper retained for TASK-02 callers."""
    from kubelab.package_managers.apt import parse_dpkg_status as parse_status

    return parse_status(content)


def parse_virtualization_flags(content: str) -> list[str]:
    match = re.search(r"(?:^|\s)(vmx|svm)(?:\s|$)", content)
    return [match.group(1)] if match else []


def parse_meminfo(content: str) -> int | None:
    match = re.search(r"^MemTotal:\s+(\d+)\s+kB", content, flags=re.MULTILINE)
    return int(match.group(1)) * 1024 if match else None


def classify_environment(
    virt_output: str | None,
    cgroup: str,
    has_dockerenv: bool,
    has_containerenv: bool,
    wsl_markers: bool,
) -> dict[str, Any]:
    virt = (virt_output or "").strip().lower()
    markers: list[str] = []
    if has_dockerenv:
        markers.append("/.dockerenv")
    if has_containerenv:
        markers.append("/run/.containerenv")
    if "docker" in cgroup.lower() or "container" in cgroup.lower() or "kubepods" in cgroup.lower():
        markers.append("cgroup")
    if wsl_markers:
        return {"runtime": "wsl", "restricted": True, "markers": markers + ["wsl"]}
    if markers or virt not in {"", "none", "unknown"}:
        return {"runtime": virt or "restricted", "restricted": True, "markers": markers}
    return {"runtime": "native_or_unknown", "restricted": False, "markers": []}


class HostDiscovery:
    """Collect one read-only report from the current host environment."""

    def __init__(
        self,
        root: Path = Path("/"),
        runner: CommandRunner | None = None,
        path_exists: Callable[[Path], bool] | None = None,
        read_text: Callable[[Path], str] | None = None,
    ) -> None:
        self.root = root
        self.runner = runner or CommandRunner()
        self._path_exists = path_exists or Path.exists
        self._read_text = read_text or self._read_path

    def _path(self, value: str) -> Path:
        return self.root / value.lstrip("/") if self.root != Path("/") else Path(value)

    def _read_path(self, path: Path) -> str:
        try:
            return path.read_text(errors="replace")
        except OSError:
            return ""

    def _exists(self, value: str) -> bool:
        return self._path_exists(self._path(value))

    def _command(self, *argv: str) -> CommandResult:
        return self.runner.run(argv)

    def discover(self) -> DiscoveryReport:
        errors: list[str] = []
        os_release = parse_os_release(self._read_text(self._path("/etc/os-release")))
        selection = select_distribution(os_release)
        package_manager = self._find_package_manager(selection)
        virt_result = self._command("systemd-detect-virt")
        cgroup = self._read_text(self._path("/proc/1/cgroup"))
        wsl_text = "\n".join(
            [
                self._read_text(self._path("/proc/version")),
                self._read_text(self._path("/proc/sys/kernel/osrelease")),
            ]
        ).lower()
        environment = classify_environment(
            virt_result.stdout if virt_result.returncode == 0 else None,
            cgroup,
            self._exists("/.dockerenv"),
            self._exists("/run/.containerenv"),
            "microsoft" in wsl_text or "wsl" in wsl_text,
        )

        cpuinfo = self._read_text(self._path("/proc/cpuinfo"))
        flags = parse_virtualization_flags(cpuinfo)
        modules = self._read_text(self._path("/proc/modules"))
        loaded_modules = [
            name
            for name in ("kvm", "kvm_intel", "kvm_amd", "vboxdrv", "vmw_vsock", "hv_vmbus")
            if re.search(rf"^{re.escape(name)}\s", modules, flags=re.MULTILINE)
        ]
        kvm_state = self._device_state("/dev/kvm")
        virtualization = {
            "cpu_flags": flags,
            "loaded_modules": loaded_modules,
            "dev_kvm": kvm_state,
            "evidence_only": True,
        }

        dependencies = self._dependencies(selection, package_manager)
        conflicts: list[dict[str, Any]] = []
        if loaded_modules:
            conflicts.append(
                {
                    "classification": "potential",
                    "subject": "loaded virtualization modules",
                    "evidence": loaded_modules,
                    "message": "Loaded modules require validation; they do not prove an active conflict.",
                }
            )
        if environment["restricted"]:
            conflicts.append(
                {
                    "classification": "indeterminate",
                    "subject": "restricted execution environment",
                    "evidence": environment["markers"] or [environment["runtime"]],
                    "message": "Sandbox/container visibility may not represent the physical host.",
                }
            )

        secure_boot = self._secure_boot()
        resources = self._resources()
        privileges = self._privileges()
        warnings: list[str] = []
        unknowns: list[str] = []
        blockers: list[str] = []
        actions: list[str] = []

        virtualbox = dependencies["virtualbox"]
        if virtualbox.installed is False:
            blockers.append("VirtualBox is not installed; bootstrap may need to install it before provisioning.")
            actions.append("From the Kubelab checkout, preview installation with: bash bootstrap/linux.sh --dry-run")
        if virtualbox.package_available is True:
            actions.append("Use the locally available package metadata when planning bootstrap installation.")
        if virtualbox.operational is False:
            errors.append("VirtualBox is installed but VBoxManage did not operate successfully.")
        if virtualbox.platform_compatible is None:
            unknowns.append("VirtualBox platform compatibility requires practical validation on the physical laptop.")
        if kvm_state in {"absent", "inaccessible", "unknown"}:
            unknowns.append("/dev/kvm visibility is evidence only and does not determine VirtualBox compatibility.")
        if environment["restricted"]:
            warnings.append("Results describe a restricted runtime and may not describe the physical laptop.")
        if secure_boot["state"] == "indeterminate":
            unknowns.append("Secure Boot state could not be determined in this environment.")

        execution_status = "failed" if errors else "success"
        host_compatibility = self._host_compatibility(os_release, environment, flags)
        readiness = self._readiness(dependencies)
        if host_compatibility == "unsupported":
            warnings.append("Detected platform is outside the initial Ubuntu AMD64 support target.")
        return DiscoveryReport(
            schema_version="1",
            execution_status=execution_status,
            host_compatibility=host_compatibility,
            dependency_readiness=readiness,
            os={
                "system": platform.system().lower(),
                "distribution": os_release.get("NAME"),
                "distribution_id": os_release.get("ID"),
                "version": os_release.get("VERSION_ID"),
                "codename": os_release.get("VERSION_CODENAME"),
                "architecture": platform.machine(),
                "kernel": platform.release(),
                "package_manager": package_manager,
                "expected_package_manager": selection.expected_package_manager,
                "family": selection.identity.family,
                "handler_status": selection.status,
                "id_like": list(selection.identity.id_like),
            },
            environment=environment,
            virtualization=virtualization,
            resources=resources,
            privileges=privileges,
            secure_boot=secure_boot,
            dependencies=dependencies,
            conflicts=conflicts,
            warnings=warnings,
            blockers=blockers,
            unknowns=unknowns,
            recommended_next_actions=actions,
            errors=errors,
        )

    def _find_package_manager(self, selection) -> str | None:
        available, manager = package_manager_available(selection, shutil.which)
        return manager if available is True else None

    def _dependencies(self, selection, manager: str | None) -> dict[str, DependencyResult]:
        handler = handler_for(selection, self.runner, shutil.which) if manager else None
        if handler is None:
            return {
                name: DependencyResult(
                    name=name,
                    evidence=["no implemented distribution handler or selected package manager"],
                    recommended_next_action="Resolve distribution support and package-manager availability before installation.",
                )
                for name in ("python3", "virtualbox")
            }
        dependencies: dict[str, DependencyResult] = {}
        package_manager = handler.package_manager()
        for requirement in handler.dependency_requirements():
            evidence = package_manager.inspect_local_metadata(requirement)
            dependencies[requirement.name] = DependencyResult(
                name=requirement.name,
                installed=evidence.installed,
                installed_version=evidence.installed_version,
                package_available=evidence.package_available,
                candidate_version=evidence.candidate_version,
                operational=evidence.operational,
                platform_compatible=evidence.platform_compatible,
                evidence=evidence.evidence,
                recommended_next_action=evidence.recommended_next_action,
            )
        return dependencies

    def _device_state(self, value: str) -> str:
        path = self._path(value)
        if not self._path_exists(path):
            return "absent"
        if os.access(path, os.R_OK | os.W_OK):
            return "present"
        return "inaccessible"

    def _secure_boot(self) -> dict[str, Any]:
        efivars = self._path("/sys/firmware/efi/efivars")
        if not self._path_exists(efivars):
            return {"state": "indeterminate", "evidence": ["EFI variable directory unavailable"]}
        matches = list(efivars.glob("SecureBoot-*") if hasattr(efivars, "glob") else [])
        if not matches:
            return {"state": "indeterminate", "evidence": ["SecureBoot EFI variable unavailable"]}
        try:
            value = matches[0].read_bytes()[-1]
        except OSError:
            return {"state": "indeterminate", "evidence": ["SecureBoot EFI variable unreadable"]}
        return {"state": "enabled" if value else "disabled", "evidence": ["SecureBoot EFI variable"]}

    def _resources(self) -> dict[str, Any]:
        memory = parse_meminfo(self._read_text(self._path("/proc/meminfo")))
        try:
            usage = shutil.disk_usage(self._path("/"))
            storage = {"path": "/", "total_bytes": usage.total, "available_bytes": usage.free}
        except OSError:
            storage = {"path": "/", "total_bytes": None, "available_bytes": None}
        return {"cpu_count": os.cpu_count(), "memory_bytes": memory, "storage": storage}

    def _privileges(self) -> dict[str, Any]:
        if hasattr(os, "geteuid"):
            return {"uid": os.geteuid(), "is_root": os.geteuid() == 0}
        return {"uid": None, "is_root": None}

    @staticmethod
    def _host_compatibility(os_release: dict[str, str], environment: dict[str, Any], flags: list[str]) -> str:
        if os_release.get("ID") not in {"ubuntu", None}:
            return "unsupported"
        if platform.machine() not in {"x86_64", "amd64", "AMD64"}:
            return "unsupported"
        if environment["restricted"] or not flags:
            return "indeterminate"
        return "indeterminate"

    @staticmethod
    def _readiness(dependencies: dict[str, DependencyResult]) -> str:
        virtualbox = dependencies["virtualbox"]
        if virtualbox.installed is False or virtualbox.operational is False:
            return "not_ready"
        if virtualbox.installed is None or virtualbox.operational is None:
            return "indeterminate"
        return "ready"


def report_exit_code(report: DiscoveryReport) -> int:
    if report.errors:
        return EXIT_OPERATIONAL_CHECK
    if report.host_compatibility == "unsupported":
        return EXIT_UNSUPPORTED
    return EXIT_SUCCESS


def report_to_json(report: DiscoveryReport) -> str:
    return report.to_json()

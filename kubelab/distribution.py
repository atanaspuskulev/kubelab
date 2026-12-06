"""Distribution identity parsing and distribution-first handler selection."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Mapping


@dataclass(frozen=True)
class DistributionIdentity:
    id: str | None
    id_like: tuple[str, ...]
    name: str | None
    version: str | None
    version_codename: str | None
    variant: str | None
    variant_id: str | None
    family: str | None


@dataclass(frozen=True)
class DistributionSelection:
    identity: DistributionIdentity
    expected_package_manager: str | None
    status: str
    evidence: tuple[str, ...] = ()
    diagnostic: str = ""


def parse_os_release(content: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in content.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key] = value.strip().strip('"').strip("'")
    return values


def identity_from_values(values: Mapping[str, str]) -> DistributionIdentity:
    distribution_id = values.get("ID", "").strip().lower() or None
    id_like = tuple(item for item in values.get("ID_LIKE", "").lower().split() if item)
    family: str | None
    if distribution_id == "ubuntu":
        family = "ubuntu"
    elif distribution_id == "debian":
        family = "debian"
    elif distribution_id in {"fedora"}:
        family = "fedora"
    elif distribution_id in {"rhel", "rocky", "almalinux"}:
        family = "rhel"
    elif distribution_id == "arch":
        family = "arch"
    elif distribution_id in {"opensuse", "opensuse-leap", "opensuse-tumbleweed", "sles"}:
        family = "opensuse"
    elif "fedora" in id_like or "rhel" in id_like:
        family = "rhel-compatible"
    elif "debian" in id_like:
        family = "debian-compatible"
    else:
        family = None
    return DistributionIdentity(
        id=distribution_id,
        id_like=id_like,
        name=values.get("NAME"),
        version=values.get("VERSION_ID"),
        version_codename=values.get("VERSION_CODENAME") or values.get("UBUNTU_CODENAME"),
        variant=values.get("VARIANT"),
        variant_id=values.get("VARIANT_ID"),
        family=family,
    )


def select_distribution(values: Mapping[str, str]) -> DistributionSelection:
    identity = identity_from_values(values)
    if identity.id == "ubuntu":
        return DistributionSelection(
            identity,
            "apt",
            "supported",
            ("ID=ubuntu", "Ubuntu requires APT"),
            "Ubuntu handler is implemented for TASK-03.",
        )
    expected = {
        "debian": "apt",
        "fedora": "dnf_or_yum",
        "rhel": "dnf_or_yum",
        "rocky": "dnf_or_yum",
        "almalinux": "dnf_or_yum",
        "arch": "pacman",
        "opensuse": "zypper",
        "opensuse-leap": "zypper",
        "opensuse-tumbleweed": "zypper",
        "sles": "zypper",
    }.get(identity.id or "")
    if expected:
        return DistributionSelection(
            identity,
            expected,
            "unimplemented",
            (f"ID={identity.id}", f"expected package manager={expected}"),
            f"{identity.name or identity.id} is detected but has no TASK-03 handler; no changes are permitted.",
        )
    if identity.id is None:
        return DistributionSelection(
            identity,
            None,
            "unknown",
            ("/etc/os-release did not provide ID",),
            "Distribution identity is unavailable or malformed.",
        )
    return DistributionSelection(
        identity,
        None,
        "unsupported",
        (f"ID={identity.id}",),
        f"Distribution ID {identity.id!r} is unsupported; no package operation will run.",
    )


def package_manager_available(
    selection: DistributionSelection,
    which: Callable[[str], str | None],
) -> tuple[bool | None, str | None]:
    """Check only the manager selected by distribution evidence."""
    manager = selection.expected_package_manager
    if manager == "apt":
        required = ("apt-get", "apt-cache", "dpkg-query")
    elif manager == "dnf_or_yum":
        required = ("dnf", "yum")
    elif manager == "pacman":
        required = ("pacman",)
    elif manager == "zypper":
        required = ("zypper",)
    else:
        return None, None
    if manager == "dnf_or_yum":
        if which("dnf"):
            return True, "dnf"
        if which("yum"):
            return True, "yum"
        return False, None
    missing = [command for command in required if not which(command)]
    concrete_manager = "apt-get" if manager == "apt" else manager
    return (not missing), (concrete_manager if not missing else None)

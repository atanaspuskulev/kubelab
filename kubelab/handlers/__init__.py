"""Distribution-specific handler registry and minimal handler contract."""

from __future__ import annotations

from typing import Any, Callable, Protocol, Sequence

from kubelab.contracts import PackageRequirement
from kubelab.distribution import DistributionIdentity, DistributionSelection


class DistributionHandler(Protocol):
    def identity(self) -> DistributionIdentity: ...
    def package_manager(self) -> Any: ...
    def dependency_requirements(self) -> Sequence[PackageRequirement]: ...


def handler_for(
    selection: DistributionSelection,
    runner: Any,
    which: Callable[[str], str | None],
) -> DistributionHandler | None:
    """Return only a concrete handler implemented for the selected identity."""
    if selection.status != "supported":
        return None
    if selection.identity.id == "ubuntu":
        from kubelab.handlers.ubuntu import UbuntuHandler
        from kubelab.package_managers.apt import AptAdapter

        if (
            selection.expected_package_manager != "apt"
            or which("apt-get") is None
            or which("apt-cache") is None
            or which("dpkg-query") is None
        ):
            return None
        return UbuntuHandler(selection.identity, AptAdapter(runner, which))
    return None

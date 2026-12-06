"""Ubuntu-specific dependency requirements for TASK-03."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from kubelab.distribution import DistributionIdentity
from kubelab.contracts import PackageRequirement
from kubelab.package_managers.apt import AptAdapter


@dataclass(frozen=True)
class UbuntuHandler:
    _identity: DistributionIdentity
    adapter: AptAdapter

    def identity(self) -> DistributionIdentity:
        return self._identity

    def package_manager(self) -> AptAdapter:
        return self.adapter

    def dependency_requirements(self) -> Sequence[PackageRequirement]:
        return (
            PackageRequirement(
                name="python3",
                package_name="python3",
                executable="python3",
                source="configured Ubuntu APT repositories",
            ),
            PackageRequirement(
                name="virtualbox",
                package_name="virtualbox",
                executable="VBoxManage",
                source="configured Ubuntu APT repositories; multiverse may be required",
                repository_components=("multiverse",),
            ),
        )

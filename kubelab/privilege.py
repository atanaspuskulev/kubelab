"""Explicit privilege and authorization boundary for host mutation."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from typing import Callable, Sequence

from kubelab.command import CommandResult, CommandRunner


@dataclass(frozen=True)
class Authorization:
    authorized: bool = False


@dataclass(frozen=True)
class OperationResult:
    attempted: bool
    success: bool | None
    result: CommandResult | None = None
    message: str = ""


class PrivilegeRunner:
    """Run only an explicitly authorized package command."""

    def __init__(
        self,
        runner: CommandRunner,
        *,
        is_root: Callable[[], bool] | None = None,
        which: Callable[[str], str | None] = shutil.which,
    ) -> None:
        self.runner = runner
        self.is_root = is_root or (lambda: hasattr(os, "geteuid") and os.geteuid() == 0)
        self.which = which

    def run(
        self,
        argv: Sequence[str],
        authorization: Authorization,
        *,
        dry_run: bool,
    ) -> OperationResult:
        command = tuple(str(item) for item in argv)
        if dry_run:
            return OperationResult(False, None, message="dry-run: command was not executed")
        if not authorization.authorized:
            return OperationResult(False, False, message="explicit installation authorization is required")
        if not command:
            return OperationResult(False, True, message="no installation command was required")
        if self.is_root():
            effective = command
        elif self.which("sudo"):
            effective = ("sudo", "--", *command)
        else:
            return OperationResult(False, False, message="root privileges or sudo are required")
        result = self.runner.run(effective)
        if result.timed_out:
            return OperationResult(True, False, result, "Package installation timed out. Check APT before retrying.")
        if result.returncode is None:
            return OperationResult(True, False, result, "Could not run the package manager. Check APT and installation privileges.")
        if result.returncode != 0:
            return OperationResult(
                True, False, result,
                f"Package installation failed (exit code {result.returncode}). Review the package-manager output above and retry.",
            )
        return OperationResult(True, True, result, "Package installation completed.")

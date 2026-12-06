"""Bounded, shell-free command execution shared by discovery and bootstrap."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class CommandResult:
    argv: tuple[str, ...]
    returncode: int | None
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False
    not_found: bool = False


def _text(value: bytes | str | None) -> str:
    if value is None:
        return ""
    return value.decode(errors="replace") if isinstance(value, bytes) else value


class CommandRunner:
    """Execute a bounded argument list without invoking a shell."""

    def __init__(self, timeout: float = 3.0, *, stream_output: bool = False) -> None:
        self.timeout = timeout
        self.stream_output = stream_output

    def run(self, argv: Sequence[str]) -> CommandResult:
        command = tuple(str(item) for item in argv)
        try:
            completed = subprocess.run(
                command,
                check=False,
                capture_output=not self.stream_output,
                text=True,
                timeout=self.timeout,
                shell=False,
            )
        except FileNotFoundError:
            return CommandResult(command, None, not_found=True)
        except subprocess.TimeoutExpired as exc:
            return CommandResult(
                command,
                None,
                stdout=_text(exc.stdout),
                stderr=_text(exc.stderr),
                timed_out=True,
            )
        except OSError as exc:
            return CommandResult(command, None, stderr=str(exc))
        return CommandResult(command, completed.returncode, _text(completed.stdout), _text(completed.stderr))

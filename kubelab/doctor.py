"""Command-line host discovery entry point."""

from __future__ import annotations

import argparse
import json
import sys

from .host_discovery import HostDiscovery, report_exit_code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Read-only Kubelab host discovery")
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    return parser


def _human(report) -> str:
    def value(item) -> str:
        return "unknown" if item is None else str(item)

    lines = [
        f"discovery: {report.execution_status}",
        f"host compatibility: {report.host_compatibility}",
        f"dependency readiness: {report.dependency_readiness}",
        f"platform: {report.os.get('distribution') or 'unknown'} {report.os.get('version') or 'unknown'} {report.os.get('architecture') or 'unknown'}",
        f"environment: {report.environment.get('runtime')} (restricted={report.environment.get('restricted')})",
        f"virtualization evidence: flags={','.join(report.virtualization.get('cpu_flags', [])) or 'none'} dev_kvm={report.virtualization.get('dev_kvm')}",
    ]
    for name, dependency in report.dependencies.items():
        lines.append(
            f"dependency {name}: installed={value(dependency.installed)} "
            f"version={value(dependency.installed_version)} "
            f"available={value(dependency.package_available)} "
            f"candidate={value(dependency.candidate_version)} "
            f"operational={value(dependency.operational)}"
        )
    for warning in report.warnings:
        lines.append(f"warning: {warning}")
    for blocker in report.blockers:
        lines.append(f"readiness: {blocker}")
    for action in report.recommended_next_actions:
        lines.append(f"next: {action}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    report = HostDiscovery().discover()
    if args.json:
        sys.stdout.write(report.to_json())
    else:
        sys.stdout.write(_human(report))
    return report_exit_code(report)


if __name__ == "__main__":
    raise SystemExit(main())

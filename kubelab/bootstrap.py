"""Common native bootstrap orchestration for the implemented Ubuntu handler."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from dataclasses import asdict, dataclass
from typing import Callable

from kubelab.distribution import DistributionSelection, select_distribution
from kubelab.command import CommandRunner
from kubelab.host_discovery import HostDiscovery, DiscoveryReport, report_exit_code
from kubelab.handlers import DistributionHandler, handler_for
from kubelab.install_plan import InstallationPlan, build_installation_plan
from kubelab.privilege import Authorization, OperationResult, PrivilegeRunner
from kubelab.validation import ValidationResult, validate_post_install


@dataclass(frozen=True)
class BootstrapResult:
    report: DiscoveryReport
    selection: DistributionSelection
    plan: InstallationPlan | None
    operation: OperationResult | None = None
    validation: ValidationResult | None = None
    errors: tuple[str, ...] = ()
    handler: DistributionHandler | None = None


class BootstrapOrchestrator:
    def __init__(
        self,
        discovery: HostDiscovery,
        *,
        which: Callable[[str], str | None] = shutil.which,
        privilege_runner: PrivilegeRunner | None = None,
        on_verify: Callable[[], None] | None = None,
    ) -> None:
        self.discovery = discovery
        self.which = which
        self.privilege_runner = privilege_runner or PrivilegeRunner(
            CommandRunner(timeout=900.0), which=which
        )
        self.on_verify = on_verify

    def prepare(self, *, dry_run: bool = True) -> BootstrapResult:
        report = self.discovery.discover()
        selection = select_distribution(
            {
                "ID": report.os.get("distribution_id") or "",
                "ID_LIKE": " ".join(report.os.get("id_like", [])),
                "NAME": report.os.get("distribution") or "",
                "VERSION_ID": report.os.get("version") or "",
                "VERSION_CODENAME": report.os.get("codename") or "",
            }
        )
        if selection.status != "supported":
            return BootstrapResult(report, selection, None, errors=(selection.diagnostic,))
        if report.execution_status != "success" or report.errors or report.host_compatibility == "unsupported":
            return BootstrapResult(report, selection, None, errors=(
                "discovery did not establish a safe host state for installation planning",
            ))
        handler = handler_for(selection, self.discovery.runner, self.which)
        if handler is None:
            return BootstrapResult(report, selection, None, errors=(
                "no validated handler or required package-manager commands are available",
            ))
        plan = build_installation_plan(
            report,
            selection.identity.id,
            handler.dependency_requirements(),
            dry_run=dry_run,
        )
        return BootstrapResult(report, selection, plan, handler=handler)

    def apply(
        self,
        prepared: BootstrapResult,
        *,
        authorization: Authorization,
        dry_run: bool,
    ) -> BootstrapResult:
        if prepared.plan is None:
            return prepared
        if prepared.plan.dry_run and not dry_run:
            return BootstrapResult(prepared.report, prepared.selection, prepared.plan,
                                   errors=("a dry-run plan cannot be applied; prepare a non-dry-run plan",),
                                   handler=prepared.handler)
        if prepared.plan.unresolved:
            return BootstrapResult(
                prepared.report,
                prepared.selection,
                prepared.plan,
                errors=("installation plan contains unresolved evidence; no mutation was attempted",),
                handler=prepared.handler,
            )
        if prepared.handler is None:
            return BootstrapResult(prepared.report, prepared.selection, prepared.plan,
                                   errors=("no distribution handler is selected",), handler=prepared.handler)
        command = prepared.handler.package_manager().build_install_command(prepared.plan.package_names)
        operation = self.privilege_runner.run(command, authorization, dry_run=dry_run)
        if operation.success is False or (operation.attempted and operation.success is not True):
            return BootstrapResult(prepared.report, prepared.selection, prepared.plan, operation, errors=(operation.message,), handler=prepared.handler)
        if not operation.attempted:
            return BootstrapResult(prepared.report, prepared.selection, prepared.plan, operation, errors=prepared.errors, handler=prepared.handler)
        if self.on_verify is not None:
            self.on_verify()
        validated_report = self.discovery.discover()
        validation = validate_post_install(validated_report, prepared.handler.dependency_requirements())
        errors = () if validation.success else validation.failures + validation.unknowns
        return BootstrapResult(validated_report, prepared.selection, prepared.plan, operation, validation, errors, prepared.handler)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Kubelab native host bootstrap", allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="preview the dependency plan (default)")
    mode.add_argument(
        "--install",
        action="store_true",
        help="explicitly authorize privileged installation of missing dependencies",
    )
    parser.add_argument("--json", action="store_true", help="emit machine-readable output")
    return parser


def _result_dict(result: BootstrapResult) -> dict[str, object]:
    return {
        "selection": {
            "status": result.selection.status,
            "expected_package_manager": result.selection.expected_package_manager,
            "diagnostic": result.selection.diagnostic,
            "identity": result.selection.identity.__dict__,
        },
        "report": result.report.to_dict(),
        "plan": result.plan.to_dict() if result.plan else None,
        "operation": asdict(result.operation) if result.operation else None,
        "validation": asdict(result.validation) if result.validation else None,
        "errors": result.errors,
    }


def _show_dependencies(report: DiscoveryReport) -> None:
    os_info = report.os
    name = os_info.get("distribution") or "Unknown operating system"
    version = os_info.get("version")
    platform_label = f"{name} {version}" if version else name
    marker = "[OK]" if os_info.get("distribution_id") == "ubuntu" and report.host_compatibility != "unsupported" else "[CHECK]"
    print(f"{marker} {platform_label} ({os_info.get('architecture') or 'unknown architecture'})")
    for key, label in (("python3", "Python"), ("virtualbox", "VirtualBox")):
        dependency = report.dependencies.get(key)
        if dependency is None or dependency.installed is None:
            print(f"[CHECK] {label} installation could not be determined")
        elif not dependency.installed:
            candidate = f" (APT candidate {dependency.candidate_version})" if dependency.candidate_version else ""
            print(f"[MISSING] {label}{candidate}")
        else:
            version = dependency.installed_version or "(version unavailable)"
            marker = "[OK]" if dependency.operational is True else "[CHECK]"
            if dependency.operational is False:
                version += " (command-line check failed)"
            elif dependency.operational is None:
                version += " (command-line status unknown)"
            print(f"{marker} {label} {version}")
    print(flush=True)


def _show_outcome(result: BootstrapResult, *, install: bool) -> None:
    for warning in result.report.warnings:
        print(f"[WARNING] {warning}", file=sys.stderr)
    unresolved = result.plan.unresolved if result.plan else []
    errors = dict.fromkeys((*result.report.errors, *result.errors, *unresolved))
    for error in errors:
        print(f"[ERROR] {error}", file=sys.stderr)
    if unresolved and any("package candidate" in reason for reason in unresolved):
        print("[WARNING] Check your Ubuntu APT sources and package lists, then rerun the dry run.", file=sys.stderr)
    if result.validation is not None and not result.validation.success:
        print("Package installation completed, but dependency verification failed.")
    virtualbox = result.report.dependencies.get("virtualbox")
    if virtualbox is not None and virtualbox.operational is False:
        print("[WARNING] Run VBoxManage --version to inspect the error and check the Ubuntu VirtualBox package setup.", file=sys.stderr)
    if errors or result.plan is None:
        if install:
            print("Host bootstrap did not complete.")
        else:
            print("An installation plan could not be confirmed. No packages were installed.")
        return
    if not result.plan.package_names:
        print("All required dependencies are installed.\nNo installation necessary.")
    elif result.validation is not None and result.validation.success:
        print("Installation verified.")
    if not install:
        if result.plan.package_names:
            print(f"Installation required: {', '.join(result.plan.package_names)}")
            print("Run bash bootstrap/linux.sh --install to install these dependencies.")
        print("Dry run complete. No packages were installed.")
        return
    print("\nHost bootstrap complete.\nReady for VM provisioning.")
    print("Virtual machine operation has not been verified.")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.json:
        print("Checking host dependencies...\n", flush=True)
    orchestrator = BootstrapOrchestrator(
        HostDiscovery(),
        privilege_runner=PrivilegeRunner(CommandRunner(timeout=900.0, stream_output=not args.json)),
        on_verify=None if args.json else lambda: print("\nChecking installed dependencies...\n", flush=True),
    )
    result = orchestrator.prepare(dry_run=not args.install)
    if not args.json:
        _show_dependencies(result.report)
    if args.install and not result.errors:
        if not args.json and result.plan and result.plan.package_names and not result.plan.unresolved:
            print(f"Installing missing dependencies: {', '.join(result.plan.package_names)}", flush=True)
        result = orchestrator.apply(
            result,
            authorization=Authorization(True),
            dry_run=False,
        )
    if args.json:
        sys.stdout.write(json.dumps(_result_dict(result), indent=2, sort_keys=True) + "\n")
    else:
        if result.validation is not None:
            _show_dependencies(result.report)
        _show_outcome(result, install=args.install)
    if result.errors:
        return 1
    return report_exit_code(result.report)


if __name__ == "__main__":
    raise SystemExit(main())

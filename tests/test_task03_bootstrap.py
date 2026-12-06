from __future__ import annotations

import io
import json
import shutil
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from kubelab.bootstrap import BootstrapOrchestrator, BootstrapResult, main
from kubelab.command import CommandResult, CommandRunner
from kubelab.distribution import parse_os_release, select_distribution
from kubelab.handlers.ubuntu import UbuntuHandler
from kubelab.host_discovery import DependencyResult, DiscoveryReport, HostDiscovery
from kubelab.install_plan import build_installation_plan
from kubelab.package_managers.apt import AptAdapter, PackageRequirement, parse_dpkg_status
from kubelab.privilege import Authorization, PrivilegeRunner
from kubelab.validation import validate_post_install


class RecordingRunner:
    def __init__(self, results: dict[tuple[str, ...], CommandResult] | None = None) -> None:
        self.results = results or {}
        self.calls: list[tuple[str, ...]] = []

    def run(self, argv):
        command = tuple(argv)
        self.calls.append(command)
        return self.results.get(command, CommandResult(command, 1, stderr="not mocked"))


def report_for(*dependencies: DependencyResult, distribution_id: str = "ubuntu") -> DiscoveryReport:
    return DiscoveryReport(
        schema_version="1",
        execution_status="success",
        host_compatibility="indeterminate",
        dependency_readiness="not_ready",
        os={
            "distribution_id": distribution_id,
            "distribution": distribution_id.title(),
            "version": "24.04",
            "architecture": "x86_64",
            "id_like": ["debian"] if distribution_id == "ubuntu" else [],
        },
        environment={},
        virtualization={},
        resources={},
        privileges={},
        secure_boot={},
        dependencies={item.name: item for item in dependencies},
        conflicts=[],
        warnings=[],
        blockers=[],
        unknowns=[],
        recommended_next_actions=[],
    )


class BootstrapCliTests(unittest.TestCase):
    def test_python_cli_only_applies_with_install_and_keeps_json(self):
        result = BootstrapResult(report_for(), select_distribution({"ID": "ubuntu"}), None)
        for mode in ([], ["--dry-run"], ["--install"]):
            with self.subTest(mode=mode), patch("kubelab.bootstrap.BootstrapOrchestrator") as factory:
                orchestrator = factory.return_value
                orchestrator.prepare.return_value = result
                orchestrator.apply.return_value = result
                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main([*mode, "--json"]), 0)
                self.assertEqual(json.loads(output.getvalue())["selection"]["status"], "supported")

                installing = mode == ["--install"]
                orchestrator.prepare.assert_called_once_with(dry_run=not installing)
                if installing:
                    orchestrator.apply.assert_called_once_with(
                        result, authorization=Authorization(True), dry_run=False
                    )
                else:
                    orchestrator.apply.assert_not_called()

    def test_cli_rejects_conflict_and_invalid_install_flags(self):
        bash = shutil.which("bash")
        root = Path(__file__).resolve().parents[1]
        for arguments in (
            ["--dry-run", "--install"],
            ["--install", "--dry-run", "--json"],
            ["--authorize-install"],
            ["--ins"],
        ):
            with self.subTest(entry_point="Python", arguments=arguments):
                with patch("kubelab.bootstrap.BootstrapOrchestrator") as factory:
                    with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exit:
                        main(arguments)
                    self.assertEqual(exit.exception.code, 2)
                    factory.assert_not_called()
            if bash:
                with self.subTest(entry_point="Bash", arguments=arguments):
                    result = subprocess.run(
                        [bash, "bootstrap/linux.sh", *arguments],
                        cwd=root,
                        env={"PATH": "/dev/null"},
                        capture_output=True,
                        text=True,
                        timeout=5,
                    )
                    self.assertEqual(result.returncode, 2, result.stderr)


class DistributionSelectionTests(unittest.TestCase):
    def test_required_distribution_fixtures_are_distribution_first(self):
        fixtures = {
            "ubuntu": ("supported", "apt"),
            "debian": ("unimplemented", "apt"),
            "fedora": ("unimplemented", "dnf_or_yum"),
            "rhel": ("unimplemented", "dnf_or_yum"),
            "rocky": ("unimplemented", "dnf_or_yum"),
            "almalinux": ("unimplemented", "dnf_or_yum"),
            "arch": ("unimplemented", "pacman"),
            "opensuse-tumbleweed": ("unimplemented", "zypper"),
        }
        for distribution_id, expected in fixtures.items():
            values = parse_os_release(
                f"NAME={distribution_id}\nID={distribution_id}\nVERSION_ID=1\n"
            )
            selection = select_distribution(values)
            self.assertEqual((selection.status, selection.expected_package_manager), expected)

    def test_manager_presence_cannot_reclassify_distribution(self):
        selection = select_distribution(parse_os_release("ID=fedora\nNAME=Fedora\n"))
        self.assertEqual(selection.expected_package_manager, "dnf_or_yum")
        self.assertNotEqual(selection.expected_package_manager, "apt")

    def test_unknown_distribution_is_safe(self):
        selection = select_distribution(parse_os_release("ID=alpine\nNAME=Alpine\n"))
        self.assertEqual(selection.status, "unsupported")
        self.assertIsNone(selection.expected_package_manager)

    def test_missing_identity_is_indeterminate(self):
        selection = select_distribution({})
        self.assertEqual(selection.status, "unknown")
        self.assertIsNone(selection.expected_package_manager)


class AptAdapterTests(unittest.TestCase):
    def test_malformed_dpkg_success_output_is_indeterminate(self):
        self.assertEqual(parse_dpkg_status("unexpected status\t1.0\n"), (None, None))

    def test_actual_representative_policy_output(self):
        runner = RecordingRunner(
            {
                ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", "virtualbox"): CommandResult(
                    ("dpkg-query",), 1, stderr="dpkg-query: no packages found matching virtualbox"
                ),
                ("apt-cache", "policy", "virtualbox"): CommandResult(
                    ("apt-cache",), 0, "  Installed: (none)\n  Candidate: 7.2.20-dfsg-2\n"
                ),
                ("VBoxManage", "--version"): CommandResult(("VBoxManage",), None, not_found=True),
            }
        )
        adapter = AptAdapter(runner, lambda command: "/usr/bin/" + command if command in {"apt-cache", "dpkg-query"} else None)
        evidence = adapter.inspect_local_metadata(
            PackageRequirement("virtualbox", "virtualbox", "VBoxManage", "configured repositories")
        )
        self.assertFalse(evidence.installed)
        self.assertTrue(evidence.package_available)
        self.assertEqual(evidence.candidate_version, "7.2.20-dfsg-2")
        self.assertFalse(any(call[:2] == ("apt-get", "update") for call in runner.calls))

    def test_empty_successful_metadata_is_unknown(self):
        runner = RecordingRunner(
            {
                ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", "virtualbox"): CommandResult(
                    ("dpkg-query",), 1, stderr="permission denied"
                ),
                ("apt-cache", "policy", "virtualbox"): CommandResult(("apt-cache",), 0, ""),
            }
        )
        evidence = AptAdapter(runner, lambda _: None).inspect_local_metadata(
            PackageRequirement("virtualbox", "virtualbox", "VBoxManage", "configured repositories")
        )
        self.assertIsNone(evidence.installed)
        self.assertIsNone(evidence.package_available)

    def test_operational_executable_is_not_negative_when_package_record_is_missing(self):
        runner = RecordingRunner(
            {
                ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", "python3"): CommandResult(
                    ("dpkg-query",), 1, stderr="dpkg-query: no packages found matching python3"
                ),
                ("apt-cache", "policy", "python3"): CommandResult(
                    ("apt-cache",), 0, "  Candidate: 3.14.8\n"
                ),
                ("python3", "--version"): CommandResult(("python3",), 0, "Python 3.14.8\n"),
            }
        )
        adapter = AptAdapter(runner, lambda command: "/usr/bin/python3" if command == "python3" else None)
        evidence = adapter.inspect_local_metadata(
            PackageRequirement("python3", "python3", "python3", "configured repositories")
        )
        self.assertTrue(evidence.installed)
        self.assertTrue(evidence.operational)
        self.assertEqual(evidence.installed_version, "Python 3.14.8")

    @unittest.skipUnless(shutil.which("apt-cache"), "apt-cache is unavailable")
    def test_native_apt_output_is_read_only(self):
        completed = subprocess.run(
            ["apt-cache", "policy", "virtualbox"],
            check=False,
            capture_output=True,
            text=True,
            timeout=3,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertFalse(any(line.strip().startswith("apt-get update") for line in completed.stdout.splitlines()))

    def test_install_command_has_no_repository_refresh(self):
        self.assertEqual(
            AptAdapter.build_install_command(("python3", "virtualbox")),
            ("apt-get", "install", "--yes", "python3", "virtualbox"),
        )

    def test_command_runner_never_uses_a_shell(self):
        with patch(
            "kubelab.command.subprocess.run",
            return_value=SimpleNamespace(returncode=0, stdout="", stderr=""),
        ) as run:
            CommandRunner().run(("apt-cache", "policy", "virtualbox"))
        self.assertFalse(run.call_args.kwargs["shell"])


class PlanningAndSafetyTests(unittest.TestCase):
    def setUp(self):
        self.requirements = (
            PackageRequirement("python3", "python3", "python3", "configured repositories"),
            PackageRequirement("virtualbox", "virtualbox", "VBoxManage", "configured repositories"),
        )

    def test_plan_is_idempotent_for_satisfied_dependencies(self):
        report = report_for(
            DependencyResult("python3", installed=True, operational=True),
            DependencyResult("virtualbox", installed=True, operational=True),
        )
        plan = build_installation_plan(report, "ubuntu", self.requirements, dry_run=True)
        self.assertEqual(plan.package_names, ())
        self.assertEqual(plan.status, "ready")
        self.assertFalse(plan.requires_privilege)

    def test_installed_dependency_with_unknown_operational_state_is_not_satisfied(self):
        report = report_for(DependencyResult("virtualbox", installed=True, operational=None))
        plan = build_installation_plan(report, "ubuntu", self.requirements[1:], dry_run=True)
        self.assertEqual(plan.status, "indeterminate")
        self.assertEqual(plan.package_names, ())

    def test_negative_platform_compatibility_fails_closed(self):
        report = report_for(
            DependencyResult("virtualbox", installed=True, operational=True, platform_compatible=False)
        )
        plan = build_installation_plan(report, "ubuntu", self.requirements[1:], dry_run=True)
        self.assertIn("platform compatibility is negative", plan.unresolved[0])

    def test_failed_discovery_cannot_generate_plan(self):
        report = report_for(DependencyResult("virtualbox", installed=False, package_available=True, candidate_version="1"))
        report.execution_status = "failed"
        plan = build_installation_plan(report, "ubuntu", self.requirements[1:], dry_run=True)
        self.assertEqual(plan.package_names, ())
        self.assertTrue(plan.unresolved)

    def test_unknown_candidate_does_not_generate_install_command(self):
        report = report_for(
            DependencyResult("virtualbox", installed=False, package_available=None)
        )
        plan = build_installation_plan(report, "ubuntu", self.requirements[1:], dry_run=True)
        self.assertEqual(plan.package_names, ())
        self.assertIn("indeterminate", plan.unresolved[0])

    def test_partial_or_unknown_plan_fails_closed_before_install(self):
        report = report_for(
            DependencyResult("python3", installed=True, operational=True),
            DependencyResult("virtualbox", installed=False, package_available=None),
        )
        plan = build_installation_plan(report, "ubuntu", self.requirements, dry_run=False)
        self.assertTrue(plan.unresolved)
        runner = RecordingRunner()
        privilege = PrivilegeRunner(runner, is_root=lambda: True)
        result = privilege.run((), Authorization(True), dry_run=False)
        self.assertTrue(result.success)
        self.assertEqual(runner.calls, [])

    def test_orchestrator_does_not_apply_partial_plan(self):
        report = report_for(
            DependencyResult("python3", installed=True, operational=True),
            DependencyResult("virtualbox", installed=False, package_available=None),
        )

        class FakeDiscovery:
            runner = RecordingRunner()

            def discover(self):
                return report

        which = lambda command: "/usr/bin/" + command if command in {"apt-get", "apt-cache", "dpkg-query"} else None
        orchestrator = BootstrapOrchestrator(FakeDiscovery(), which=which)
        prepared = orchestrator.prepare(dry_run=False)
        applied = orchestrator.apply(prepared, authorization=Authorization(True), dry_run=False)
        self.assertIsNone(applied.operation)
        self.assertTrue(applied.errors)
        self.assertEqual(orchestrator.discovery.runner.calls, [])

    def test_dry_run_plan_cannot_be_applied_as_authorized_install(self):
        report = report_for(
            DependencyResult("python3", installed=True, operational=True),
            DependencyResult("virtualbox", installed=False, package_available=True, candidate_version="1"),
        )

        class FakeDiscovery:
            runner = RecordingRunner()

            def discover(self):
                return report

        which = lambda command: "/usr/bin/" + command if command in {"apt-get", "apt-cache", "dpkg-query"} else None
        orchestrator = BootstrapOrchestrator(FakeDiscovery(), which=which)
        prepared = orchestrator.prepare(dry_run=True)
        applied = orchestrator.apply(prepared, authorization=Authorization(True), dry_run=False)
        self.assertIsNone(applied.operation)
        self.assertIn("dry-run plan", applied.errors[0])

    def test_dry_run_never_executes_install_or_sudo(self):
        runner = RecordingRunner()
        privilege = PrivilegeRunner(runner, is_root=lambda: False, which=lambda _: "/usr/bin/sudo")
        result = privilege.run(
            ("apt-get", "install", "--yes", "virtualbox"),
            Authorization(True),
            dry_run=True,
        )
        self.assertFalse(result.attempted)
        self.assertEqual(runner.calls, [])

    def test_unauthorized_install_is_rejected_before_runner(self):
        runner = RecordingRunner()
        privilege = PrivilegeRunner(runner, is_root=lambda: True)
        result = privilege.run(
            ("apt-get", "install", "--yes", "virtualbox"),
            Authorization(False),
            dry_run=False,
        )
        self.assertFalse(result.success)
        self.assertFalse(result.attempted)
        self.assertEqual(runner.calls, [])

    def test_missing_privilege_is_reported_as_installation_failure(self):
        report = report_for(
            DependencyResult("python3", installed=True, operational=True),
            DependencyResult("virtualbox", installed=False, package_available=True, candidate_version="1"),
        )
        runner = RecordingRunner()
        discovery = SimpleNamespace(runner=runner, discover=lambda: report)
        privilege = PrivilegeRunner(runner, is_root=lambda: False, which=lambda _: None)
        orchestrator = BootstrapOrchestrator(discovery, which=lambda name: f"/usr/bin/{name}", privilege_runner=privilege)
        prepared = orchestrator.prepare(dry_run=False)
        result = orchestrator.apply(prepared, authorization=Authorization(True), dry_run=False)
        self.assertFalse(result.operation.attempted)
        self.assertIn("root privileges or sudo are required", result.errors)
        self.assertEqual(runner.calls, [])

    def test_timeout_and_nonzero_are_structured_failures(self):
        timeout_runner = RecordingRunner({("apt-get", "install"): CommandResult(("apt-get", "install"), None, timed_out=True)})
        timeout_result = PrivilegeRunner(timeout_runner, is_root=lambda: True).run(
            ("apt-get", "install"), Authorization(True), dry_run=False
        )
        self.assertFalse(timeout_result.success)
        self.assertTrue(timeout_result.result.timed_out)

        failure_runner = RecordingRunner({("apt-get", "install"): CommandResult(("apt-get", "install"), 100, stderr="failed")})
        failure_result = PrivilegeRunner(failure_runner, is_root=lambda: True).run(
            ("apt-get", "install"), Authorization(True), dry_run=False
        )
        self.assertFalse(failure_result.success)
        self.assertEqual(failure_result.result.returncode, 100)

    def test_unsupported_distribution_stops_before_mutation(self):
        report = report_for(DependencyResult("virtualbox", installed=False), distribution_id="alpine")
        class FakeDiscovery:
            runner = RecordingRunner()
            def discover(self):
                return report

        orchestrator = BootstrapOrchestrator(FakeDiscovery(), which=lambda _: "/usr/bin/apt-get")
        prepared = orchestrator.prepare()
        self.assertIsNone(prepared.plan)
        self.assertEqual(prepared.selection.status, "unsupported")
        self.assertEqual(orchestrator.discovery.runner.calls, [])

    def test_post_install_validation_reuses_report_model(self):
        validated = report_for(DependencyResult("virtualbox", installed=True, operational=True))
        result = validate_post_install(validated, self.requirements[1:])
        self.assertTrue(result.success)
        self.assertEqual(result.verified, ("virtualbox",))


class HostDiscoverySelectionTests(unittest.TestCase):
    def test_task02_discovery_uses_distribution_selected_manager(self):
        runner = RecordingRunner({("systemd-detect-virt",): CommandResult(("systemd-detect-virt",), 0, "none\n")})
        with patch(
            "kubelab.host_discovery.shutil.which",
            side_effect=lambda command: "/bin/" + command
            if command in {"apt-get", "apt-cache", "dpkg-query"}
            else None,
        ):
            report = HostDiscovery(
                runner=runner,
                path_exists=lambda _: False,
                read_text=lambda path: "ID=fedora\nNAME=Fedora\n" if str(path).endswith("os-release") else "",
            ).discover()
        self.assertEqual(report.os["handler_status"], "unimplemented")
        self.assertIsNone(report.os["package_manager"])
        self.assertFalse(any(call[0] == "apt-cache" for call in runner.calls))

    def test_ubuntu_missing_manager_is_reported_without_fallback(self):
        runner = RecordingRunner({("systemd-detect-virt",): CommandResult(("systemd-detect-virt",), 0, "none\n")})
        with patch(
            "kubelab.host_discovery.shutil.which",
            side_effect=lambda command: "/bin/" + command if command == "apt-get" else None,
        ):
            report = HostDiscovery(
                runner=runner,
                path_exists=lambda _: False,
                read_text=lambda path: "ID=ubuntu\nNAME=Ubuntu\n" if str(path).endswith("os-release") else "",
            ).discover()
        self.assertEqual(report.os["handler_status"], "supported")
        self.assertIsNone(report.os["package_manager"])
        self.assertIsNone(report.dependencies["virtualbox"].installed)


if __name__ == "__main__":
    unittest.main()

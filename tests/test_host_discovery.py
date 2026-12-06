from __future__ import annotations

import json
import io
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from kubelab.doctor import main
from kubelab.host_discovery import (
    CommandResult,
    DependencyResult,
    DiscoveryReport,
    HostDiscovery,
    classify_environment,
    parse_apt_candidate,
    parse_apt_policy,
    parse_dpkg_status,
    parse_meminfo,
    parse_os_release,
    parse_virtualization_flags,
    report_exit_code,
)


class FakeRunner:
    def __init__(self, results: dict[tuple[str, ...], CommandResult]) -> None:
        self.results = results

    def run(self, argv):
        return self.results.get(tuple(argv), CommandResult(tuple(argv), 1, stderr="not mocked"))


class HostDiscoveryParsingTests(unittest.TestCase):
    def test_os_release(self):
        self.assertEqual(parse_os_release('ID=ubuntu\nVERSION_ID="24.04"\n'), {"ID": "ubuntu", "VERSION_ID": "24.04"})

    def test_apt_candidate_does_not_refresh(self):
        output = "  Installed: (none)\n  Candidate: 7.2.20-dfsg-2\n"
        self.assertEqual(parse_apt_candidate(output), "7.2.20-dfsg-2")
        self.assertEqual(parse_apt_policy(output), (True, "7.2.20-dfsg-2"))
        self.assertEqual(parse_apt_policy("  Candidate: (none)\n"), (False, None))
        self.assertEqual(parse_apt_policy(""), (None, None))

    @unittest.skipUnless(shutil.which("apt-cache"), "apt-cache is unavailable")
    def test_native_apt_policy_output_is_read_only_and_parseable(self):
        completed = subprocess.run(
            ["apt-cache", "policy", "virtualbox"],
            check=False,
            capture_output=True,
            text=True,
            timeout=3,
        )
        self.assertEqual(completed.returncode, 0)
        available, candidate = parse_apt_policy(completed.stdout)
        self.assertIn(available, {True, False, None})
        if available:
            self.assertIsNotNone(candidate)

    def test_dpkg_status_is_independent(self):
        self.assertEqual(parse_dpkg_status("install ok installed\t1.2.3\n"), (True, "1.2.3"))
        self.assertEqual(parse_dpkg_status("deinstall ok config-files\t1.2.3\n"), (False, "1.2.3"))

    def test_virtualization_flags(self):
        self.assertEqual(parse_virtualization_flags("flags : fpu vmx ssse3\n"), ["vmx"])
        self.assertEqual(parse_virtualization_flags("flags : fpu ssse3\n"), [])

    def test_meminfo(self):
        self.assertEqual(parse_meminfo("MemTotal:       1024 kB\n"), 1024 * 1024)

    def test_environment_evidence_is_not_a_compatibility_conclusion(self):
        result = classify_environment("kvm", "0::/user.slice/container", False, False, False)
        self.assertEqual(result["runtime"], "kvm")
        self.assertTrue(result["restricted"])


class HostDiscoveryModelTests(unittest.TestCase):
    def test_missing_dependency_can_have_available_package_and_unknown_operation(self):
        result = DependencyResult(
            name="virtualbox",
            installed=False,
            installed_version=None,
            package_available=True,
            candidate_version="7.2.20-dfsg-2",
            operational=None,
            platform_compatible=None,
        )
        self.assertFalse(result.installed)
        self.assertTrue(result.package_available)
        self.assertIsNone(result.operational)
        self.assertIsNone(result.platform_compatible)

    def test_no_virtualization_flags_are_not_unsupported(self):
        executables = {"apt-get", "apt-cache", "dpkg-query"}
        package_status = ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", "virtualbox")
        runner = FakeRunner({
            ("systemd-detect-virt",): CommandResult(("systemd-detect-virt",), 0, "none\n"),
            package_status: CommandResult(
                package_status, 1, stderr="dpkg-query: no packages found matching virtualbox"
            ),
        })
        with (
            patch(
                "kubelab.host_discovery.shutil.which",
                side_effect=lambda name: f"/usr/bin/{name}" if name in executables else None,
            ),
            patch("kubelab.host_discovery.platform.machine", return_value="x86_64"),
        ):
            report = HostDiscovery(
                runner=runner,
                path_exists=lambda _: False,
                read_text=lambda path: "ID=ubuntu\n" if str(path).endswith("os-release") else "",
            ).discover()
        self.assertEqual(report.virtualization["cpu_flags"], [])
        self.assertEqual(report.host_compatibility, "indeterminate")
        self.assertEqual(report.execution_status, "success")
        self.assertEqual(report.dependency_readiness, "not_ready")

    def test_dependency_path_preserves_candidate_and_indeterminate_availability(self):
        results = {
            ("systemd-detect-virt",): CommandResult(("systemd-detect-virt",), 0, "none\n"),
            ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", "python3"): CommandResult(
                ("dpkg-query",), 0, "install ok installed\t3.14.8\n"
            ),
            ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", "virtualbox"): CommandResult(
                ("dpkg-query",), 1, stderr="dpkg-query: no packages found matching virtualbox"
            ),
            ("apt-cache", "policy", "python3"): CommandResult(
                ("apt-cache",), 0, "  Installed: 3.14.8\n  Candidate: 3.14.8\n"
            ),
            ("apt-cache", "policy", "virtualbox"): CommandResult(
                ("apt-cache",), 0, "  Installed: (none)\n  Candidate: 7.2.20-dfsg-2\n"
            ),
            ("python3", "--version"): CommandResult(("python3",), 0, "Python 3.14.8\n"),
        }

        def which(command):
            return "/usr/bin/" + command if command in {"apt-get", "dpkg-query", "apt-cache", "python3"} else None

        with patch("kubelab.host_discovery.shutil.which", side_effect=which):
            report = HostDiscovery(
                runner=FakeRunner(results),
                path_exists=lambda _: False,
                read_text=lambda path: "ID=ubuntu\n" if str(path).endswith("os-release") else "",
            ).discover()
        python_result = report.dependencies["python3"]
        virtualbox_result = report.dependencies["virtualbox"]
        self.assertTrue(python_result.package_available)
        self.assertEqual(python_result.candidate_version, "3.14.8")
        self.assertFalse(virtualbox_result.installed)
        self.assertTrue(virtualbox_result.package_available)
        self.assertEqual(virtualbox_result.candidate_version, "7.2.20-dfsg-2")
        self.assertIsNone(virtualbox_result.operational)

    def test_failed_apt_policy_is_indeterminate_not_unavailable(self):
        results = {
            ("systemd-detect-virt",): CommandResult(("systemd-detect-virt",), 0, "none\n"),
            ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", "python3"): CommandResult(
                ("dpkg-query",), 0, "install ok installed\t3.14.8\n"
            ),
            ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", "virtualbox"): CommandResult(
                ("dpkg-query",), 1, stderr="permission denied"
            ),
            ("apt-cache", "policy", "python3"): CommandResult(("apt-cache",), 1, stderr="failed"),
            ("apt-cache", "policy", "virtualbox"): CommandResult(("apt-cache",), 1, stderr="failed"),
            ("python3", "--version"): CommandResult(("python3",), 0, "Python 3.14.8\n"),
        }

        def which(command):
            return "/usr/bin/" + command if command in {"apt-get", "dpkg-query", "apt-cache", "python3"} else None

        with patch("kubelab.host_discovery.shutil.which", side_effect=which):
            report = HostDiscovery(
                runner=FakeRunner(results),
                path_exists=lambda _: False,
                read_text=lambda path: "ID=ubuntu\n" if str(path).endswith("os-release") else "",
            ).discover()
        self.assertIsNone(report.dependencies["python3"].package_available)
        self.assertIsNone(report.dependencies["virtualbox"].package_available)
        self.assertIsNone(report.dependencies["virtualbox"].installed)

    def test_operational_timeout_is_indeterminate_not_false(self):
        results = {
            ("systemd-detect-virt",): CommandResult(("systemd-detect-virt",), 0, "none\n"),
            ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", "python3"): CommandResult(
                ("dpkg-query",), 0, "install ok installed\t3.14.8\n"
            ),
            ("dpkg-query", "-W", "-f=${Status}\t${Version}\n", "virtualbox"): CommandResult(
                ("dpkg-query",), 0, "install ok installed\t7.2\n"
            ),
            ("apt-cache", "policy", "python3"): CommandResult(("apt-cache",), 0, "  Candidate: 3.14.8\n"),
            ("apt-cache", "policy", "virtualbox"): CommandResult(("apt-cache",), 0, "  Candidate: 7.2\n"),
            ("python3", "--version"): CommandResult(("python3",), 0, "Python 3.14.8\n"),
            ("VBoxManage", "--version"): CommandResult(("VBoxManage",), None, timed_out=True),
        }

        def which(command):
            return "/usr/bin/" + command if command in {"apt-get", "dpkg-query", "apt-cache", "python3", "VBoxManage"} else None

        with patch("kubelab.host_discovery.shutil.which", side_effect=which):
            report = HostDiscovery(
                runner=FakeRunner(results),
                path_exists=lambda _: False,
                read_text=lambda path: "ID=ubuntu\n" if str(path).endswith("os-release") else "",
            ).discover()
        self.assertIsNone(report.dependencies["virtualbox"].operational)


class HostDiscoveryCliTests(unittest.TestCase):
    def test_json_output(self):
        report = DiscoveryReport(
            schema_version="1",
            execution_status="success",
            host_compatibility="indeterminate",
            dependency_readiness="not_ready",
            os={},
            environment={},
            virtualization={},
            resources={},
            privileges={},
            secure_boot={},
            dependencies={"virtualbox": DependencyResult(name="virtualbox", installed=False)},
            conflicts=[],
            warnings=[],
            blockers=[],
            unknowns=[],
            recommended_next_actions=[],
        )
        output = io.StringIO()
        with patch("kubelab.doctor.HostDiscovery.discover", return_value=report):
            with patch("sys.stdout", output):
                self.assertEqual(main(["--json"]), report_exit_code(report))
        payload = output.getvalue()
        self.assertEqual(json.loads(payload)["schema_version"], "1")


if __name__ == "__main__":
    unittest.main()

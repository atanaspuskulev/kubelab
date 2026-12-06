"""Exercise the native bootstrap with isolated host data and package commands."""

from __future__ import annotations

import json
import os
import selectors
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash")
PACKAGE_TOOL = """
import os
import sys
import time
from pathlib import Path

tool = Path(sys.argv[0]).name
fixture = Path(os.environ["KUBELAB_TEST_ROOT"])
if tool == "sudo":
    if sys.argv[1:3] != ["--", "apt-get"]:
        raise SystemExit("unexpected fake sudo arguments")
    apt_get = str(fixture / "bin" / "apt-get")
    os.execv(apt_get, [apt_get, *sys.argv[3:]])
elif tool == "id":
    if sys.argv[1:] != ["-u"]:
        raise SystemExit("unexpected fake id arguments")
    print("1000")
elif tool == "timeout":
    if sys.argv[1:4] != ["--signal=TERM", "--kill-after=30s", "900s"]:
        raise SystemExit("unexpected fake timeout arguments")
    executable = str(fixture / "bin" / sys.argv[4])
    os.execv(executable, [executable, *sys.argv[5:]])
elif tool == "systemd-detect-virt":
    print("none")
elif tool == "apt-cache":
    candidates = {"python3": "3.14.9", "virtualbox": "7.2.31"}
    if os.environ.get("KUBELAB_TEST_NO_CANDIDATE"):
        candidates["virtualbox"] = "(none)"
    print("  Candidate:", candidates[sys.argv[-1]])
elif tool == "dpkg-query":
    if sys.argv[-1] == "python3":
        print("install ok installed\\t3.14.9")
    elif (fixture / "bin" / "VBoxManage").exists():
        print("install ok installed\\t7.2.31")
    else:
        sys.exit("dpkg-query: no packages found matching virtualbox")
elif tool == "VBoxManage":
    print("7.2.31")
elif tool == "apt-get":
    if sys.argv[1:] == ["install", "--yes", "python3"]:
        (fixture / "python-apt-invoked").touch()
        print("Fake APT installing Python", flush=True)
        (fixture / "bin" / "python3").symlink_to(sys.executable)
        raise SystemExit(0)
    if sys.argv[1:] != ["install", "--yes", "virtualbox"]:
        raise SystemExit("unexpected fake apt-get arguments")
    (fixture / "apt-invoked").touch()
    print("Fake APT downloading the package", flush=True)
    print("Fake APT diagnostic", file=sys.stderr, flush=True)
    if os.environ.get("KUBELAB_TEST_WAIT"):
        deadline = time.monotonic() + 10
        while not (fixture / "release-apt").exists():
            if time.monotonic() >= deadline:
                raise SystemExit("test timed out waiting for live output")
            time.sleep(0.01)
    if os.environ.get("KUBELAB_TEST_FAIL"):
        raise SystemExit(100)
    if not os.environ.get("KUBELAB_TEST_UNVERIFIED"):
        (fixture / "bin" / "VBoxManage").symlink_to(fixture / "package-tool")
else:
    raise SystemExit(f"unexpected fake tool: {tool}")
"""


@unittest.skipUnless(BASH and Path("/etc/os-release").is_file(), "native Bash entry point requires Linux and Bash")
class NativeBootstrapCliTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.fixture = Path(temporary.name)
        self.bin = self.fixture / "bin"
        self.bin.mkdir()
        (self.fixture / "etc").mkdir()
        (self.fixture / "etc" / "os-release").write_text(
            'ID=ubuntu\nNAME=Ubuntu\nVERSION_ID=26.10\n', encoding="utf-8"
        )
        self.tool = self.fixture / "package-tool"
        self.tool.write_text(f"#!{sys.executable} -S\n{PACKAGE_TOOL}", encoding="utf-8")
        self.tool.chmod(0o700)
        for name in ("apt-get", "apt-cache", "dpkg-query", "sudo", "systemd-detect-virt", "id", "timeout"):
            (self.bin / name).symlink_to(self.tool)
        (self.bin / "python3").symlink_to(sys.executable)

        # Redirect only platform evidence. Both entry points and the real discovery,
        # installation, validation and output paths run in the subprocess.
        bash_env = self.fixture / "bash-env"
        bash_env.write_text(textwrap.dedent("""\
            function . {
                if [[ "$1" == /etc/os-release ]]; then
                    builtin . "$KUBELAB_TEST_ROOT/etc/os-release"
                else
                    builtin . "$@"
                fi
            }
        """), encoding="utf-8")
        (self.fixture / "sitecustomize.py").write_text(textwrap.dedent("""\
            import os
            from pathlib import Path
            from unittest.mock import patch

            from kubelab.host_discovery import HostDiscovery

            original_init = HostDiscovery.__init__

            def use_fixture_root(self, *args, **kwargs):
                original_init(self, Path(os.environ["KUBELAB_TEST_ROOT"]), *args, **kwargs)

            HostDiscovery.__init__ = use_fixture_root
            patch("kubelab.host_discovery.platform.machine", return_value="x86_64").start()
        """), encoding="utf-8")
        self.environment = {
            "PATH": str(self.bin),
            "BASH_ENV": str(bash_env),
            "PYTHONPATH": os.pathsep.join((str(self.fixture), str(ROOT))),
            "PYTHONDONTWRITEBYTECODE": "1",
            "KUBELAB_TEST_ROOT": str(self.fixture),
        }
        self.command = [BASH, "bootstrap/linux.sh"]

    def run_bootstrap(self, *flags, **extra_environment):
        return subprocess.run(
            [*self.command, *flags],
            cwd=ROOT,
            env=self.environment | extra_environment,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_already_installed_prints_discovered_versions_and_no_op_summary(self):
        (self.bin / "VBoxManage").symlink_to(self.tool)
        result = self.run_bootstrap("--install")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        for line in (
            "Checking host dependencies...",
            "[OK] Ubuntu 26.10 (x86_64)",
            "[OK] Python 3.14.9",
            "[OK] VirtualBox 7.2.31",
            "All required dependencies are installed.",
            "No installation necessary.",
            "Host bootstrap complete.",
            "Ready for VM provisioning.",
        ):
            self.assertIn(line, result.stdout.splitlines())
        self.assertNotIn("selection: supported", result.stdout)
        self.assertNotIn("plan: ready", result.stdout)
        self.assertNotIn("packages: none", result.stdout)
        self.assertFalse((self.fixture / "apt-invoked").exists())

    def test_install_streams_both_outputs_before_apt_exits_and_verifies(self):
        with subprocess.Popen(
            [*self.command, "--install"],
            cwd=ROOT,
            env=self.environment | {"KUBELAB_TEST_WAIT": "1"},
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ) as process:
            self.assertIsNotNone(process.stdout)
            self.assertIsNotNone(process.stderr)
            seen = {"stdout": b"", "stderr": b""}
            expected = {
                "stdout": b"Fake APT downloading the package",
                "stderr": b"Fake APT diagnostic",
            }
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(process.stdout, selectors.EVENT_READ, "stdout")
                    selector.register(process.stderr, selectors.EVENT_READ, "stderr")
                    deadline = time.monotonic() + 8
                    while selector.get_map() and time.monotonic() < deadline:
                        for key, _ in selector.select(max(0, deadline - time.monotonic())):
                            chunk = os.read(key.fd, 4096)
                            seen[key.data] += chunk
                            if not chunk or expected[key.data] in seen[key.data]:
                                selector.unregister(key.fileobj)
                for stream, line in expected.items():
                    self.assertIn(line, seen[stream])
                self.assertIsNone(process.poll())
                self.assertIn(b"Installing missing dependencies: virtualbox", seen["stdout"])
            finally:
                (self.fixture / "release-apt").touch()
                try:
                    stdout, stderr = process.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
                    raise
        self.assertEqual(process.returncode, 0, seen["stderr"] + stderr)
        self.assertIn(b"Checking installed dependencies...", stdout)
        self.assertIn(b"[OK] VirtualBox 7.2.31", stdout)
        self.assertIn(b"Installation verified.", stdout)
        self.assertIn(b"Virtual machine operation has not been verified.", stdout)

    def test_package_failure_reports_error_and_does_not_claim_readiness(self):
        result = self.run_bootstrap("--install", KUBELAB_TEST_FAIL="1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Fake APT downloading the package", result.stdout)
        self.assertIn("Fake APT diagnostic", result.stderr)
        self.assertIn("[ERROR] Package installation failed (exit code 100).", result.stderr)
        self.assertNotIn("Ready for VM provisioning.", result.stdout)
        self.assertNotIn("Installation verified.", result.stdout)

    def test_package_success_with_failed_validation_does_not_claim_readiness(self):
        result = self.run_bootstrap("--install", KUBELAB_TEST_UNVERIFIED="1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Checking installed dependencies...", result.stdout)
        self.assertIn("post-install dependency check failed", result.stderr)
        self.assertNotIn("Ready for VM provisioning.", result.stdout)
        self.assertNotIn("Installation verified.", result.stdout)

    def test_missing_package_candidate_gives_actionable_warning(self):
        result = self.run_bootstrap("--install", KUBELAB_TEST_NO_CANDIDATE="1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("[MISSING] VirtualBox", result.stdout)
        self.assertIn("Check your Ubuntu APT sources and package lists", result.stderr)
        self.assertFalse((self.fixture / "apt-invoked").exists())

    def test_json_preserves_plan_execution_and_validation(self):
        result = self.run_bootstrap("--install", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        payload = json.loads(result.stdout)
        self.assertEqual(payload["selection"]["status"], "supported")
        self.assertEqual(payload["plan"]["status"], "ready")
        self.assertTrue(payload["operation"]["attempted"])
        self.assertTrue(payload["operation"]["success"])
        self.assertIn("Fake APT downloading the package", payload["operation"]["result"]["stdout"])
        self.assertTrue(payload["validation"]["success"])
        self.assertIn("virtualbox", payload["validation"]["verified"])

    def test_dry_run_and_default_only_show_plan(self):
        for flags in ((), ("--dry-run",)):
            with self.subTest(flags=flags):
                result = self.run_bootstrap(*flags)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("VirtualBox", result.stdout)
                self.assertNotIn("Installing missing dependencies:", result.stdout)
                self.assertFalse((self.fixture / "apt-invoked").exists())

    def test_native_python_install_preserves_json_stdout(self):
        (self.bin / "python3").unlink()
        (self.bin / "VBoxManage").symlink_to(self.tool)
        preview = self.run_bootstrap("--dry-run")
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn("Python 3.11+ is missing", preview.stdout)
        self.assertFalse((self.fixture / "python-apt-invoked").exists())

        result = self.run_bootstrap("--install", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Fake APT installing Python", result.stderr)
        self.assertIn("Python installation verified.", result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["plan"]["packages"], [])
        self.assertFalse(payload["operation"]["attempted"])
        self.assertTrue((self.fixture / "python-apt-invoked").exists())

from __future__ import annotations

import base64
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from dataclasses import FrozenInstanceError
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
from unittest.mock import patch

from kubelab.config import ConfigError, LabConfig, load_config


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "single-vm.toml"

# The public test vector from RFC 8032, encoded as an OpenSSH public key.
PUBLIC_POINT = bytes.fromhex("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")


def public_key_blob(algorithm: bytes, point: bytes) -> bytes:
    return struct.pack(">I", len(algorithm)) + algorithm + struct.pack(">I", len(point)) + point


def public_key_line(blob: bytes) -> str:
    return "ssh-ed25519 " + base64.b64encode(blob).decode("ascii") + " fixture\n"


VALID_PUBLIC_KEY = public_key_line(public_key_blob(b"ssh-ed25519", PUBLIC_POINT))


class ConfigurationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.file = self.directory / "lab.toml"
        self.key = self.directory / "lab.pub"
        self.key.write_text(VALID_PUBLIC_KEY, encoding="utf-8")
        self.example = EXAMPLE.read_text(encoding="utf-8")

    def read(self, source: str) -> LabConfig:
        self.file.write_text(source, encoding="utf-8")
        return load_config(self.file)

    def replace(self, original: str, replacement: str) -> str:
        self.assertIn(original, self.example)
        return self.example.replace(original, replacement, 1)

    def test_example_loads_with_documented_values_and_frozen_types(self):
        config = self.read(self.example)
        self.assertIsInstance(config, LabConfig)
        self.assertEqual(config.image.path, self.directory / "noble-server-cloudimg-amd64.img")
        self.assertEqual(config.image.architecture, "amd64")
        self.assertRegex(config.image.sha256, r"^[0-9a-f]{64}$")
        self.assertEqual(config.storage.directory, self.directory / "vms")
        self.assertEqual(config.network.subnet, IPv4Network("192.168.56.0/24"))
        self.assertEqual(config.network.host_ip, IPv4Address("192.168.56.1"))
        self.assertEqual(config.ssh.public_key, self.key)
        self.assertIs(config.lifecycle.autostart, False)
        self.assertEqual(config.lifecycle.shutdown_timeout_seconds, 60)
        self.assertIsInstance(config.nodes, tuple)
        self.assertEqual(len(config.nodes), 1)
        node = config.nodes[0]
        self.assertEqual(
            (node.name, node.cpus, node.memory_mib, node.disk_gib, node.ip),
            ("lab-1", 2, 2048, 20, IPv4Address("192.168.56.10")),
        )
        with self.assertRaises(FrozenInstanceError):
            node.name = "renamed"

    def test_validation_from_another_working_directory_uses_configuration_directory(self):
        self.file.write_text(self.example, encoding="utf-8")
        interactive_directory = self.directory / "cwd"
        interactive_directory.mkdir()
        (interactive_directory / "lab.pub").write_text("wrong file", encoding="utf-8")
        original_directory = Path.cwd()
        try:
            os.chdir(interactive_directory)
            config = load_config(Path("..") / self.file.name)
        finally:
            os.chdir(original_directory)
        self.assertEqual(config.ssh.public_key, self.key)
        self.assertEqual(config.storage.directory, self.directory / "vms")

    def test_loading_performs_no_writes_network_requests_or_subprocesses(self):
        self.file.write_text(self.example, encoding="utf-8")
        before = {path.name: path.read_bytes() for path in self.directory.iterdir()}
        with (
            patch("socket.socket", side_effect=AssertionError("opened a socket")),
            patch("subprocess.Popen", side_effect=AssertionError("started a subprocess")),
        ):
            load_config(self.file)
        self.assertEqual({path.name: path.read_bytes() for path in self.directory.iterdir()}, before)

    def test_malformed_toml_and_unreadable_input_are_reported(self):
        with self.assertRaisesRegex(ConfigError, "TOML"):
            self.read("[network")
        with self.assertRaisesRegex(ConfigError, "configuration:.*existing regular TOML file"):
            load_config(self.directory / "missing.toml")
        with self.assertRaisesRegex(ConfigError, "configuration:.*check the path"):
            load_config("invalid\x00.toml")

    def test_invalid_values_identify_affected_fields(self):
        cases = (
            ("[image]", "unexpected = 1\n\n[image]", "unexpected"),
            ("cpus = 2", "cpus = 2\nvcpus = 2", "vcpus"),
            ("cpus = 2", "", "cpus"),
            ("cpus = 2", "cpus = true", "cpus"),
            ("cpus = 2", "cpus = 0", "cpus"),
            ("memory_mib = 2048", "memory_mib = -1", "memory_mib"),
            ("disk_gib = 20", "disk_gib = 20.0", "disk_gib"),
            ('architecture = "amd64"', 'architecture = "arm64"', "architecture"),
            ('path = "noble-server-cloudimg-amd64.img"', 'path = ""', "path"),
            ('directory = "vms"', 'directory = "lab.pub"', "directory"),
            ("autostart = false", 'autostart = "false"', "autostart"),
            ("shutdown_timeout_seconds = 60", "shutdown_timeout_seconds = 0", "shutdown_timeout_seconds"),
            ("shutdown_timeout_seconds = 60", "shutdown_timeout_seconds = true", "shutdown_timeout_seconds"),
        )
        for old, new, field in cases:
            with self.subTest(field=field, new=new), self.assertRaisesRegex(ConfigError, field):
                self.read(self.replace(old, new))
        before_network, after_network = self.example.split("[network]", 1)
        without_network_header = before_network + "[ssh]" + after_network.split("[ssh]", 1)[1]
        with self.assertRaisesRegex(ConfigError, "network"):
            self.read(without_network_header)
        for digest in ("0" * 63, "g" * 64):
            with self.subTest(digest=digest), self.assertRaisesRegex(ConfigError, "sha256"):
                lines = self.example.splitlines()
                source = "\n".join(f'sha256 = "{digest}"' if line.startswith("sha256 =") else line for line in lines)
                self.read(source)

    def test_network_rejects_bad_subnets_and_endpoints(self):
        cases = (
            ('subnet = "192.168.56.0/24"', 'subnet = "192.168.56.0"', "subnet"),
            ('subnet = "192.168.56.0/24"', 'subnet = "192.168.56.1/24"', "subnet"),
            ('subnet = "192.168.56.0/24"', 'subnet = "192.168.56.0/31"', "subnet"),
            ('subnet = "192.168.56.0/24"', 'subnet = "fd00::/64"', "subnet"),
            ('subnet = "192.168.56.0/24"', 'subnet = "0.0.0.0/0"', "subnet.*RFC 1918"),
            ('subnet = "192.168.56.0/24"', 'subnet = "8.8.8.0/24"', "subnet.*RFC 1918"),
            ('subnet = "192.168.56.0/24"', 'subnet = "192.168.0.0/15"', "subnet.*RFC 1918"),
            ('host_ip = "192.168.56.1"', 'host_ip = "192.168.56.0"', "host_ip"),
            ('host_ip = "192.168.56.1"', 'host_ip = "192.168.56.255"', "host_ip"),
            ('ip = "192.168.56.10"', 'ip = "192.168.56.1"', r"\bip\b"),
            ('ip = "192.168.56.10"', 'ip = "192.168.57.10"', r"\bip\b"),
            ('ip = "192.168.56.10"', 'ip = "192.168.56.255"', r"\bip\b"),
            ('ip = "192.168.56.10"', 'ip = "::1"', r"\bip\b"),
        )
        for old, new, field in cases:
            with self.subTest(new=new), self.assertRaisesRegex(ConfigError, field):
                self.read(self.replace(old, new))

    def test_duplicate_node_name_or_address_is_rejected(self):
        for name, address, field in (
            ("LAB-1", "192.168.56.11", "name"),
            ("lab-2", "192.168.56.10", r"\bip\b"),
        ):
            second_node = (
                f'\n[[nodes]]\nname = "{name}"\ncpus = 1\nmemory_mib = 512\n'
                f'disk_gib = 5\nip = "{address}"\n'
            )
            with self.subTest(name=name, address=address), self.assertRaisesRegex(ConfigError, field):
                self.read(self.example + second_node)

    def test_multiple_nodes_preserve_configured_order_and_allocations(self):
        config = self.read(self.example + """
[[nodes]]
name = "lab-2"
cpus = 1
memory_mib = 512
disk_gib = 5
ip = "192.168.56.11"
""")
        self.assertEqual([node.name for node in config.nodes], ["lab-1", "lab-2"])
        second_node = config.nodes[1]
        self.assertEqual(
            (second_node.cpus, second_node.memory_mib, second_node.disk_gib, second_node.ip),
            (1, 512, 5, IPv4Address("192.168.56.11")),
        )

    def test_ssh_input_must_be_one_regular_well_formed_public_key(self):
        wrong_type = public_key_blob(b"ssh-rsa", PUBLIC_POINT)
        wrong_length = public_key_blob(b"ssh-ed25519", PUBLIC_POINT[:-1])
        valid_blob = public_key_blob(b"ssh-ed25519", PUBLIC_POINT)
        cases = (
            "-----BEGIN OPENSSH PRIVATE KEY-----\n",
            "ssh-ed25519 !!!\n",
            public_key_line(wrong_type),
            public_key_line(wrong_length),
            public_key_line(valid_blob + b"\0"),
            VALID_PUBLIC_KEY * 2,
        )
        for key in cases:
            with self.subTest(key=key), self.assertRaisesRegex(ConfigError, "public_key"):
                self.key.write_text(key, encoding="utf-8")
                self.read(self.example)
        self.key.unlink()
        with self.assertRaisesRegex(ConfigError, "public_key"):
            self.read(self.example)
        self.key.mkdir()
        with self.assertRaisesRegex(ConfigError, "public_key"):
            self.read(self.example)

    def test_existing_image_directory_and_empty_node_list_are_rejected(self):
        (self.directory / "noble-server-cloudimg-amd64.img").mkdir()
        with self.assertRaisesRegex(ConfigError, r"image\.path"):
            self.read(self.example)
        (self.directory / "noble-server-cloudimg-amd64.img").rmdir()
        with self.assertRaisesRegex(ConfigError, "nodes"):
            self.read("nodes = []\n" + self.example.split("[[nodes]]", 1)[0])

    def test_cli_handles_valid_and_invalid_configurations(self):
        self.file.write_text(self.example, encoding="utf-8")
        command = [sys.executable, "-B", "-m", "kubelab.config", str(self.file)]
        valid = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=5)
        self.assertEqual(valid.returncode, 0, valid.stderr)
        self.assertEqual(valid.stdout.strip(), "Configuration valid for 1 VM(s).")
        self.assertEqual(valid.stderr, "")
        self.file.write_text(self.replace("cpus = 2", "cpus = 0"), encoding="utf-8")
        invalid = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=5)
        self.assertEqual(invalid.returncode, 1)
        self.assertEqual(invalid.stdout, "")
        self.assertIn("cpus", invalid.stderr)
        self.assertNotIn("Traceback", invalid.stderr)

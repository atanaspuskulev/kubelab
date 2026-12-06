"""Read and validate the TOML input for VM provisioning."""

from __future__ import annotations

import argparse
import base64
import binascii
import ipaddress
import re
import stat
import struct
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


PRIVATE_IPV4_NETWORKS = tuple(
    ipaddress.IPv4Network(cidr) for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)


class ConfigError(ValueError):
    """The configuration could not be read or contains an invalid field."""


@dataclass(frozen=True)
class ImageConfig:
    path: Path
    architecture: str
    sha256: str


@dataclass(frozen=True)
class StorageConfig:
    directory: Path


@dataclass(frozen=True)
class NetworkConfig:
    subnet: ipaddress.IPv4Network
    host_ip: ipaddress.IPv4Address


@dataclass(frozen=True)
class SSHConfig:
    public_key: Path


@dataclass(frozen=True)
class LifecycleConfig:
    autostart: bool
    shutdown_timeout_seconds: int


@dataclass(frozen=True)
class NodeConfig:
    name: str
    cpus: int
    memory_mib: int
    disk_gib: int
    ip: ipaddress.IPv4Address


@dataclass(frozen=True)
class LabConfig:
    image: ImageConfig
    storage: StorageConfig
    network: NetworkConfig
    ssh: SSHConfig
    lifecycle: LifecycleConfig
    nodes: tuple[NodeConfig, ...]


def _fields(data: Any, label: str, **expected: type) -> None:
    if not isinstance(data, dict):
        raise ConfigError(f"{label or 'configuration'}: expected a TOML table")
    prefix = f"{label}." if label else ""
    for name in sorted(data.keys() - expected.keys()):
        raise ConfigError(f"{prefix}{name!r}: unknown field; remove it or correct its name")
    for name, kind in expected.items():
        field = f"{prefix}{name}"
        if name not in data:
            raise ConfigError(f"{field}: required field is missing")
        if type(data[name]) is not kind:
            kinds = {str: "a string", int: "an integer", bool: "true or false",
                     dict: "a TOML table", list: "an array of tables"}
            raise ConfigError(f"{field}: expected {kinds[kind]}")


def _positive(value: int, field: str) -> int:
    if value < 1:
        raise ConfigError(f"{field}: enter an integer greater than zero")
    return value


def _local_path(value: str, base: Path, field: str, *, directory: bool = False,
                required: bool = False) -> Path:
    if (not value.strip() or value.startswith("~") or "://" in value
            or any(ord(char) < 32 for char in value)):
        raise ConfigError(f"{field}: enter an absolute or configuration-relative local path")
    try:
        path = (base / value).resolve()
    except (OSError, RuntimeError, ValueError):
        raise ConfigError(f"{field}: could not resolve the path; check it and its permissions") from None
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        if required:
            raise ConfigError(f"{field}: file does not exist; place it at the configured path") from None
        return path
    except OSError:
        raise ConfigError(f"{field}: could not inspect the path; check it and its permissions") from None
    if directory and not stat.S_ISDIR(mode):
        raise ConfigError(f"{field}: use a directory path")
    if not directory and not stat.S_ISREG(mode):
        raise ConfigError(f"{field}: use a regular file")
    return path


def _public_key(path: Path) -> None:
    try:
        with path.open("rb") as stream:
            content = stream.read(16385)
    except OSError:
        raise ConfigError("ssh.public_key: could not read the public key file; check its permissions") from None
    lines = content.splitlines()
    fields = lines[0].split(maxsplit=2) if len(lines) == 1 else []
    if len(content) <= 16384 and len(fields) >= 2 and fields[0] == b"ssh-ed25519":
        try:
            blob = base64.b64decode(fields[1], validate=True)
        except binascii.Error:
            blob = b""
        header = struct.pack(">I11sI", 11, b"ssh-ed25519", 32)
        if len(blob) == len(header) + 32 and blob.startswith(header):
            return
    raise ConfigError("ssh.public_key: use a file containing one OpenSSH ssh-ed25519 public key (.pub)")


def _subnet(value: str) -> ipaddress.IPv4Network:
    try:
        if not re.fullmatch(r".+/[0-9]{1,2}", value):
            raise ValueError
        subnet = ipaddress.IPv4Network(value, strict=True)
    except ValueError:
        raise ConfigError("network.subnet: enter an IPv4 network in CIDR notation with host bits cleared") from None
    if not any(subnet.subnet_of(private) for private in PRIVATE_IPV4_NETWORKS):
        raise ConfigError("network.subnet: choose a subnet within an RFC 1918 private IPv4 range")
    if subnet.prefixlen > 30:
        raise ConfigError("network.subnet: choose a subnet with usable addresses for the host and nodes")
    return subnet


def _address(value: str, field: str, subnet: ipaddress.IPv4Network) -> ipaddress.IPv4Address:
    try:
        address = ipaddress.IPv4Address(value)
    except ValueError:
        raise ConfigError(f"{field}: enter an IPv4 address") from None
    if address not in subnet:
        raise ConfigError(f"{field}: choose an address within network.subnet ({subnet})")
    if address in {subnet.network_address, subnet.broadcast_address}:
        raise ConfigError(f"{field}: choose a usable unicast address; this address is reserved")
    return address


def _nodes(entries: list[Any], network: NetworkConfig) -> tuple[NodeConfig, ...]:
    if not entries:
        raise ConfigError("nodes: add at least one [[nodes]] table")
    names: dict[str, str] = {}
    addresses = {network.host_ip: "network.host_ip"}
    nodes = []
    for index, entry in enumerate(entries):
        field = f"nodes[{index}]"
        _fields(entry, field, name=str, cpus=int, memory_mib=int, disk_gib=int, ip=str)
        name = entry["name"]
        if not re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", name):
            raise ConfigError(f"{field}.name: use 1–63 ASCII letters, digits or hyphens, beginning and ending with a letter or digit")
        identity = name.lower()
        if identity in names:
            raise ConfigError(f"{field}.name: duplicate VM name; choose a name different from {names[identity]}")
        names[identity] = f"{field}.name"
        address = _address(entry["ip"], f"{field}.ip", network.subnet)
        if address in addresses:
            raise ConfigError(f"{field}.ip: duplicate IP address; choose an address different from {addresses[address]}")
        addresses[address] = f"{field}.ip"
        nodes.append(NodeConfig(
            name,
            _positive(entry["cpus"], f"{field}.cpus"),
            _positive(entry["memory_mib"], f"{field}.memory_mib"),
            _positive(entry["disk_gib"], f"{field}.disk_gib"),
            address,
        ))
    return tuple(nodes)


def load_config(path: str | Path) -> LabConfig:
    """Load TOML and validate local inputs before provisioning can begin."""
    try:
        source = Path(path).resolve()
        if not source.is_file():
            raise ConfigError("configuration: choose an existing regular TOML file")
        with source.open("rb") as stream:
            data = tomllib.load(stream)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ConfigError(f"configuration: invalid TOML; correct the file syntax ({error})") from None
    except ConfigError:
        raise
    except (OSError, RuntimeError, ValueError):
        raise ConfigError("configuration: could not read the TOML file; check the path and permissions") from None

    _fields(data, "", image=dict, storage=dict, network=dict, ssh=dict, lifecycle=dict, nodes=list)
    image = data["image"]
    storage = data["storage"]
    network = data["network"]
    ssh = data["ssh"]
    lifecycle = data["lifecycle"]
    _fields(image, "image", path=str, architecture=str, sha256=str)
    _fields(storage, "storage", directory=str)
    _fields(network, "network", subnet=str, host_ip=str)
    _fields(ssh, "ssh", public_key=str)
    _fields(lifecycle, "lifecycle", autostart=bool, shutdown_timeout_seconds=int)

    if image["architecture"] != "amd64":
        raise ConfigError("image.architecture: use amd64 for the current Ubuntu 24.04 LTS target")
    if not re.fullmatch(r"[0-9A-Fa-f]{64}", image["sha256"]):
        raise ConfigError("image.sha256: enter the expected SHA-256 digest as 64 hexadecimal digits")
    base = source.parent
    subnet = _subnet(network["subnet"])
    network_config = NetworkConfig(subnet, _address(network["host_ip"], "network.host_ip", subnet))
    nodes = _nodes(data["nodes"], network_config)
    image_path = _local_path(image["path"], base, "image.path")
    storage_directory = _local_path(storage["directory"], base, "storage.directory", directory=True)
    key_path = _local_path(ssh["public_key"], base, "ssh.public_key", required=True)
    _public_key(key_path)
    return LabConfig(
        ImageConfig(image_path, image["architecture"], image["sha256"].lower()),
        StorageConfig(storage_directory),
        network_config,
        SSHConfig(key_path),
        LifecycleConfig(
            lifecycle["autostart"],
            _positive(lifecycle["shutdown_timeout_seconds"], "lifecycle.shutdown_timeout_seconds"),
        ),
        nodes,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate a Kubelab TOML configuration")
    parser.add_argument("path", type=Path, help="path to the TOML configuration")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.path)
    except ConfigError as error:
        print(f"Invalid configuration: {error}", file=sys.stderr)
        return 1
    print(f"Configuration valid for {len(config.nodes)} VM(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

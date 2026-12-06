# VM configuration

Use Python 3.11 or newer to prepare and validate your configuration from the Kubelab checkout. Copy the [single-VM example](../examples/single-vm.toml) to a directory for your lab.

```bash
mkdir -p lab-config
cp examples/single-vm.toml lab-config/kubelab.toml
```

Set `ssh.public_key` to an existing OpenSSH Ed25519 public key file, or place a copy of your `.pub` file next to the TOML as `lab.pub`. Set `image.path` and replace the example checksum with the expected SHA-256 digest for your Ubuntu Server 24.04 LTS AMD64 image. Review the VM sizes and private network addresses before using the configuration.

```bash
python3 -m kubelab.config lab-config/kubelab.toml
```

A valid file prints `Configuration valid for 1 VM(s).` and exits with status 0. For an invalid file, the command prints the field and the correction on stderr and exits with status 1.

## Fields

All the fields shown below are required. Relative paths resolve from the configuration file's directory. Use literal absolute or relative paths without shell expansion.

| Field | Value |
|---|---|
| `image.path`, `image.architecture`, `image.sha256` | Local image path, `amd64`, and the expected 64-digit hexadecimal SHA-256 digest. |
| `storage.directory` | Directory intended for VM files. |
| `network.subnet`, `network.host_ip` | Host-only IPv4 network in CIDR notation within an RFC 1918 private range, and the host's address in it. The design uses NAT separately for outbound traffic. |
| `ssh.public_key` | Readable file containing one OpenSSH `ssh-ed25519` public key. |
| `lifecycle.autostart`, `lifecycle.shutdown_timeout_seconds` | Whether to request host startup integration in a later provisioning step, and the positive timeout for graceful shutdown in seconds. |
| `nodes` | One or more `[[nodes]]` tables. Each requires `name`, `cpus`, `memory_mib`, `disk_gib`, and `ip`. Names are case-insensitively unique and use up to 63 ASCII letters, digits or hyphens, beginning and ending with a letter or digit. Resource values are positive integers. Host and VM addresses must be distinct usable addresses in the subnet. |

Validation reads the TOML and public key. The image and VM storage directory may be absent at this stage. Future provisioning must check host capacity, network overlap and VirtualBox restrictions, verify the actual image architecture and digest, and check resource ownership. Provisioning code should call `kubelab.config.load_config(path)` before any mutation and stop if it raises `ConfigError`.

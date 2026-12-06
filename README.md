# Kubelab

Kubelab checks host compatibility and installs the Python and VirtualBox dependencies on Ubuntu AMD64 (x86-64).

## Quick start

From the root of your Kubelab checkout, preview the dependency plan:

```bash
bash bootstrap/linux.sh --dry-run
```

If the plan looks right and you authorize package installation on this host, run:

```bash
bash bootstrap/linux.sh --install
```

Verify the dependencies after installation:

```bash
python3 -m kubelab.doctor
```

Check for `dependency readiness: ready` and `operational=True` for VirtualBox. This confirms the VirtualBox command-line check. VM creation is outside the current workflow.

See the [bootstrap guide](docs/bootstrap.md) for prerequisites, repository configuration and troubleshooting. See [host discovery](docs/host-discovery.md) for help interpreting the results.

Use the [VM configuration guide](docs/configuration.md) to prepare and validate a TOML file for future provisioning.

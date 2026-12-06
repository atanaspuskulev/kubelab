# Kubelab

Kubelab checks host compatibility, bootstraps host dependencies, and validates VM configuration. Bootstrap uses a shared workflow with native entry points for supported platforms.

## Quick start

Preview dependencies with `--dry-run`. Review the plan before using `--install` to authorize installation. Add `--json` for structured output when Python is available.

### Ubuntu AMD64 (x86-64)

Ubuntu AMD64 is the current bootstrap target. The roadmap includes selected Linux distributions, Windows, and macOS. See the [bootstrap guide](docs/bootstrap.md) for the platform list, prerequisites, and troubleshooting.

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

Check for `dependency readiness: ready` and `operational=True` for VirtualBox. This confirms the VirtualBox command-line check. VM operation requires separate verification. See [host discovery](docs/host-discovery.md) for help interpreting the results.

Use the [VM configuration guide](docs/configuration.md) to prepare and validate a TOML file for future provisioning.

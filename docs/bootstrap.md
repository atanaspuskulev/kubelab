# Bootstrap host dependencies

Kubelab bootstrap checks the host for Python and VirtualBox, previews missing dependencies, and installs them when explicitly authorized. The workflow is shared, with a native entry point and package management specific to each supported platform.

## Command options

Use the native entry point for your platform from the root of your Kubelab checkout.

| Option | Behavior |
|---|---|
| `--dry-run` | Show detected dependency versions and any packages that would be installed. This mode makes no package changes. |
| `--install` | Explicitly authorize installation of missing dependencies. Bootstrap rejects combining this option with `--dry-run`. |
| `--json` | Return structured results once Python is available, including package candidates and sources when a plan is available. Use it with either mode. |
| `--help` | Show the entry point's options. |

Without `--install`, bootstrap never installs packages. With a suitable Python available, invoking it without a mode previews the plan. Review any errors or unresolved dependencies before authorizing an installation.

In human-readable mode, the main installation step streams package-manager output and reports the result of post-installation dependency checks. In JSON mode, the final result includes captured output from the main package command. If the required dependencies already pass their checks, bootstrap reports `No installation necessary.` and skips package installation.

Verification checks the available command-line tools. VirtualBox kernel-driver operation and actual VM execution require separate confirmation. Physical validation of live installation output is still pending.

## Platform support

| Platform | Status |
|---|---|
| Ubuntu AMD64 (x86-64) | Current bootstrap target. Use the Bash entry point below. |
| Debian, Fedora, RHEL, Rocky Linux, AlmaLinux, Arch Linux, and openSUSE | Planned for evaluation. Bootstrap installation is unavailable. |
| Windows and macOS | Native entry points are planned. Bootstrap installation is unavailable. |
| Other Ubuntu architectures and Linux distributions | Unsupported by the current bootstrap. |

## Ubuntu AMD64

### Prerequisites

- A Kubelab checkout, Bash, and the `apt-get`, `apt-cache`, and `dpkg-query` commands.
- Python 3.11 or newer. If no suitable Python is available, the native script can install Ubuntu's `python3` package after authorization. The package provided by your Ubuntu release must meet the minimum version, and this initial installation requires the `timeout` command.
- Trusted Ubuntu APT sources with current local package metadata and access to those sources when downloads are needed. The `virtualbox` package may require Ubuntu's `multiverse` component.
- Root privileges or an account authorized to use `sudo` for package installation. Run the script as your usual user. It invokes `sudo` for the package command when needed.

### Preview, install, and verify

Preview the plan first:

```bash
bash bootstrap/linux.sh --dry-run
```

If Python 3.11 or newer is missing, the dry run reports the initial Python step only. With Python available, use JSON for package candidates and sources:

```bash
bash bootstrap/linux.sh --dry-run --json
```

After reviewing the plan, authorize installation:

```bash
bash bootstrap/linux.sh --install
```

Bootstrap uses the configured Ubuntu sources. It leaves repository settings and metadata refreshes to you.

Check the dependency versions and readiness:

```bash
python3 --version
VBoxManage --version
python3 -m kubelab.doctor
```

Expect Python 3.11 or newer, a VirtualBox version, and `dependency readiness: ready` with `operational=True` for VirtualBox. If your Python 3.11 or newer executable is named `python`, use it in place of `python3`. See [host discovery](host-discovery.md) for help interpreting the results.

### Troubleshooting

- **Missing APT candidate or unresolved plan.** Check the configured candidates below. If a candidate is missing, check your Ubuntu software sources, including whether `multiverse` is enabled for VirtualBox. If metadata is stale, use Ubuntu's normal software update tools to refresh the package lists, then rerun the dry run.

  ```bash
  apt-cache policy python3 virtualbox
  ```

- **Installation refused, failed, or timed out.** Check privileges and the APT error before retrying. If another package operation holds the APT lock, wait for it to finish. Rerun the dry run to see which dependencies are still missing.
- **VirtualBox is installed but the check fails.** Run `VBoxManage --version` directly to see the error. If it points to a kernel module or Secure Boot, check the Ubuntu package setup and module signing or enrollment for your running kernel. Keep host security controls enabled.

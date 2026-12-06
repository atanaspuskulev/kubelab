# Install host dependencies

The native bootstrap targets Ubuntu on AMD64 (x86-64) with APT. Other Ubuntu architectures, Debian and other Linux distributions, Windows, and macOS have no supported bootstrap workflow.

## Prerequisites

- A Kubelab checkout on the Ubuntu host, with Bash, `apt-get`, `apt-cache` and `dpkg-query`.
- Python 3.11 or newer. If no suitable Python is available, the native script can install Ubuntu's `python3` package after authorization. The package provided by your Ubuntu release must meet the minimum version. The script also needs the `timeout` command for this initial Python installation.
- Trusted Ubuntu APT sources with current local package metadata and access to those sources when downloads are needed. The `virtualbox` package may require the Ubuntu `multiverse` component.
- Root privileges or an account authorized to use `sudo` for package installation. Run the script as your usual user. It invokes `sudo` for the package command when needed.

## Preview and install

Run these commands from the root of your Kubelab checkout. Start with a dry run:

```bash
bash bootstrap/linux.sh --dry-run
```

The dry run lists the detected dependency versions and any packages it would install. If it says `No installation necessary.`, the required dependencies passed their checks. Resolve any errors or unresolved items before authorizing installation. If Python 3.11+ is missing, the dry run reports the initial Python step only.

With Python available, add `--json` to see the package candidates and sources used in the plan:

```bash
bash bootstrap/linux.sh --dry-run --json
```

To explicitly authorize installation:

```bash
bash bootstrap/linux.sh --install
```

Only `--install` authorizes package installation. Use `--dry-run` and `--install` separately. You can add `--json` to either command for structured output once Python is available.

Bootstrap uses the configured Ubuntu sources and leaves repository settings and metadata refreshes to you. The human-readable output shows APT output as installation runs and then reports whether the dependencies passed verification. JSON mode includes the captured output from the main package command in the final result. Subsequent runs skip package installation when the required dependencies are already satisfied.

## Verify the dependencies

```bash
python3 --version
VBoxManage --version
python3 -m kubelab.doctor
```

Expect Python 3.11 or newer, a VirtualBox version, and `dependency readiness: ready` with `operational=True` for VirtualBox. If your Python 3.11+ executable is named `python`, use that command in place of `python3`. These checks verify the available tools. VirtualBox kernel-driver and VM operation require separate confirmation.

## Troubleshooting

- **Missing APT candidate or unresolved plan.** Check the configured candidates with the command below. If a needed candidate is missing, check your Ubuntu software sources, including whether `multiverse` is enabled for VirtualBox. If metadata is stale, use Ubuntu's normal software update tools to refresh the package lists, then rerun the dry run.

  ```bash
  apt-cache policy python3 virtualbox
  ```

- **Installation refused, failed or timed out.** Check privileges and any APT error before retrying. If another package operation holds the APT lock, wait for it to finish. Rerun the dry run to see which dependencies are still missing.
- **VirtualBox is installed but the check fails.** Run `VBoxManage --version` directly to see the error. If it points to a kernel module or Secure Boot, check the Ubuntu package setup and module signing or enrollment for your running kernel. Keep host security controls enabled.

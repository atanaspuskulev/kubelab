# Check your host

Kubelab's doctor command inspects the host and its dependencies without changing system settings or installing packages. Run it from the root of your Kubelab checkout with Python 3.11 or newer:

```bash
python3 -m kubelab.doctor
```

For detailed evidence, including Secure Boot and kernel-module information, use JSON output:

```bash
python3 -m kubelab.doctor --json
```

- **Discovery** reports whether the inspection completed. Exit code `0` means discovery completed. Exit code `10` indicates an unsupported platform, `11` an operational inspection error, and `2` invalid arguments.
- **Host compatibility** reports what can be determined about the Ubuntu AMD64 host. A container or other restricted environment may hide hardware details. Run the check directly on the host for host-level information.
- **Dependency readiness** reports whether VirtualBox is installed and its command-line check succeeds. Read this field even when discovery exits successfully. A package candidate only means the package is listed in local APT metadata. A working `VBoxManage --version` alone cannot confirm that a VM can run.

If VirtualBox is missing, use the [native bootstrap guide](bootstrap.md) to preview the dependency plan and authorize installation.

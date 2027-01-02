# Platform and virtualization checks

[Documentation](index.md) · [Platform model](01-architecture.md#4-platform-model) · Next [confirmation](02-provisioning.md#confirmation)

## Identify the managed host

After [configuration validation](03-configuration.md), [site.yml](../ansible/playbooks/site.yml) calls `ansible.builtin.setup` with `become: false`. It excludes the default all and minimum sets and requests system, distribution, package manager, service manager and user facts. The role later uses the architecture fact for [QEMU package selection](06-packages.md). The user directory determines the [state path](05-state.md).

[validate_platform.yml](../ansible/playbooks/tasks/validate_platform.yml) checks the facts in dependency order. The system must be a key in `supported_platforms`, the distribution must be a key under that system, and `distribution_version` must pass Ansible's `version` test against the configured minimum using `>=`. Each assertion identifies the unsupported value. The checked-in policy accepts Linux with Ubuntu 24.04 or later. Adding a key does not supply platform tasks or distribution variables.

## Check the virtualization device

After the platform-specific storage configuration check, [validate_virtualization.yml](../ansible/playbooks/tasks/validate_virtualization.yml) selects a task file using the trimmed, lowercased system name. The [Linux check](../ansible/playbooks/tasks/virtualization/linux.yml) runs `stat` on `/dev/kvm` by default. Both existence and character-device type are required before path resolution and confirmation.

If this fails, inspect the host's hardware virtualization settings, kernel support and module initialization. The play does not change them. Passing this check establishes the device type only. It does not open KVM, test permissions for a guest process or boot a VM.

## Test boundary

The [Linux fixtures](../ansible/tests/virtualization/linux/cases.yml) override `kvm_device_path` through the [case runner](../ansible/tests/virtualization/linux/tasks/run_case.yml). They accept `/dev/null` and reject a missing path, a regular file and a directory. Keep the default for actual provisioning.

The [platform configuration cases](../ansible/tests/config/platform_and_os_cases.yml) check declared data. The [configuration runner](../ansible/tests/config/tasks/run_case.yml) does not call the runtime platform comparator or gather facts. See [testing](09-testing.md) for what a local pass establishes.

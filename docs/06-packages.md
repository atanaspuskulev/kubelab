# Virtualization package management

[Documentation](index.md) · [State checkpoints](05-state.md#write-checkpoints) · Next [network discovery](07-network-validation.md)

## Select requirements

The [Linux role](../ansible/roles/virtualization/tasks/linux.yml) loads the variable file named by `ansible_facts.distribution`. [Ubuntu.yml](../ansible/roles/virtualization/vars/Ubuntu.yml) maps `x86_64` to `qemu-system-x86` and `aarch64` to `qemu-system-arm`. These entries select package names only. They do not establish end-to-end support on both architectures. A missing distribution file or unmapped architecture stops the role before installation.

The distribution file also supplies QEMU utilities, the libvirt system daemon and clients, virtinst, Python libvirt and XML bindings, and cloud image tools. Keeping this list with the role separates host dependencies from the desired lab topology.

## Compare twice

[compare_packages.yml](../ansible/roles/virtualization/tasks/compare_packages.yml) computes a sorted difference of package names. Its two calls answer different questions.

| Stage               | Source                    | Exclude              | Result                            |
| ------------------- | ------------------------- | -------------------- | --------------------------------- |
| Before installation | Required names            | Installed names      | `missing_virtualization_packages` |
| After an attempt    | Refreshed installed names | Pre-install snapshot | `newly_installed_packages`        |

The role collects installed names with `package_facts` using automatic manager selection. If no packages are missing, it skips the installation block and its state write. Otherwise it combines newly installed names with recorded names, sorts the union and [persists it](05-state.md#write-checkpoints).

Only the missing names go to the elevated `package` task with `state: present`. The second comparison runs in `always`, so even a failed installation can leave a record of partial progress. The original failure still stops normal execution. If refresh or persistence fails, the record can be incomplete.

For example, if libvirt was already present and installing another requirement pulls in a dependency, the dependency enters the difference and the pre-existing libvirt package does not. This comparison observes **all** newly appearing names. Concurrent unrelated installations can therefore be misattributed. It neither tracks version changes nor reconstructs lost ownership from installed packages.

## Tests

[Provisioning cases](../ansible/tests/provisioning/cases.yml) supply missing, partially present and complete package sets, including existing and newly added dependencies. The [runner](../ansible/tests/provisioning/tasks/run_case.yml) checks the exact sorted difference for both uses. It does not run the package manager or test the failure path through persistence. See [testing](09-testing.md).

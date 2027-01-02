# Provisioning and target selection

[Documentation](index.md) · [Execution safety](01-architecture.md#6-host-provisioning-and-execution-safety)

## Target selection

Run Ansible from `ansible/` so [ansible.cfg](../ansible/ansible.cfg) selects the repository inventory, roles and network filters. SSH host key checking is enabled. The first play in [site.yml](../ansible/playbooks/site.yml) runs locally without gathering facts. It requires a defined string `target_host` that belongs to the [hypervisors group](../ansible/inventories/hosts.yml). Supply an inventory alias. Group patterns and arbitrary IP addresses fail this check.

The [inventory](../ansible/inventories/hosts.yml) uses `lab_server` as the chosen alias for the remote hypervisor. It can differ from the machine's hostname. Pass `target_host=lab_server` even when its IP address changes. The other alias, `workstation`, provisions the controller itself. Keep localhost in scope so the first play runs.

## Remote SSH setup

Before provisioning `lab_server`, set the SSH address and login user in the shell that runs Ansible **on the controller**. The inventory reads both values from that environment and has no defaults for them. For Bash, add the following exports to `~/.bashrc`, replacing the placeholders with the remote machine's address and account.

```bash
export KUBELAB_IP='<remote-ip-address>'
export KUBELAB_USER='<remote-ssh-user>'
```

### Privilege escalation

Both inventory entries default to `sudo`. In this Ubuntu lab, Ansible's privilege escalation failed with the Rust implementation of sudo. The lab uses `sudo.ws` as a workaround. To reproduce that setup, add the applicable exports to the same controller file after verifying that the executable exists on the corresponding machine.

```bash
# Remote provisioning on lab_server
export KUBELAB_SUDO=/usr/bin/sudo.ws

# Local provisioning on workstation only
export KUBELAB_LOCAL_SUDO=/usr/bin/sudo.ws
```

For a remote-only run, `KUBELAB_LOCAL_SUDO` is unnecessary. The local target assertion does not escalate privileges. Open a new Bash session or run `source ~/.bashrc` before starting Ansible. Verify the remote address and account before [confirming provisioning](#confirmation) because the prompt displays only the inventory alias.

## Execution order

The second play targets the mandatory alias and sets `any_errors_fatal: true`. Automatic fact gathering is off. The order of explicit pre-tasks determines which checks can run before connecting to the host for facts.

```mermaid
flowchart TD
    A[Local target assertion] --> B[Load and validate JSON]
    B --> C[Gather unprivileged host facts]
    C --> D[Check OS, distribution, version and storage settings]
    D --> E[Check KVM and resolve user paths]
    E --> F{Confirmed?}
    F -->|No| G[Stop]
    F -->|Yes| H[Initialize and read state]
    H --> I[Discover packages and install any missing requirements]
    I --> J[Discover and validate network, then define or reconcile]
    J --> K[Read-only storage discovery]
```

[Configuration](03-configuration.md) checks precede [host validation](04-host.md). Resolving paths creates nothing. After confirmation, [state initialization](05-state.md) is the first planned persistent change. The [role entry point](../ansible/roles/virtualization/tasks/main.yml) selects tasks by lowercased system name. [Linux orchestration](../ansible/roles/virtualization/tasks/linux.yml) handles [packages](06-packages.md) before [network discovery](07-network-validation.md). A later conflict can therefore leave package and state changes in place.

## Confirmation

This example starts actual provisioning on the SSH target if approved. Use only for an authorized lab run.

```bash
ansible-playbook playbooks/site.yml -e target_host=lab_server
```

[confirm_operation.yml](../ansible/playbooks/tasks/confirm_operation.yml) prompts with the inventory hostname and defaults to refusal. Only `y` or `yes` after trimming and lowercasing passes. A defined `confirm` skips the prompt and must be boolean true. For authorized unattended execution the extra variable syntax is `-e '{"confirm":true}'`. A string such as `-e confirm=true` or boolean false fails without prompting again.

## Verification

The [fixture suites](09-testing.md) exercise individual tasks. They do not execute the two plays together, verify SSH routing or exercise the interactive and explicit confirmation branches. The package suite named `provisioning` tests package comparisons only.

## Operator verification

[Verify the remote host](operations/network-inspection.md#establish-the-target) before collecting lab evidence.

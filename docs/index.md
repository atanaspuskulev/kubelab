# Kubelab documentation

Start with the [architecture](01-architecture.md) for design decisions or [project status](STATUS.md) for current limits. The sequence below follows [site.yml](../ansible/playbooks/site.yml) and the [Linux role tasks](../ansible/roles/virtualization/tasks/linux.yml).

## Provisioning flow

| Order | Responsibility                         | Question answered                                                      |
| ----- | -------------------------------------- | ---------------------------------------------------------------------- |
| 1     | [Inventory and target selection]       | Which machine will Ansible contact?                                    |
| 2     | [Configuration]                        | Is the declaration internally consistent?                              |
| 3     | [Platform and virtualization]          | Does the host meet the configured OS baseline and expose a KVM device? |
| 4     | [Confirmation and orchestration]       | When can the play start changing the host?                             |
| 5     | [Ownership state]                      | Which records survive across runs?                                     |
| 6     | [Virtualization packages]              | Which packages are missing and which appeared during installation?     |
| 7     | [Network discovery and validation]     | Is the proposed network safe to create or manage?                      |
| 8     | [Network reconciliation and lifecycle] | Which reservations and lifecycle settings can change?                  |
| 9     | [Work in progress]                     | Where does the implemented workflow stop?                              |

## Operations

1. [Inspect the network](operations/network-inspection.md) on the managed host using read-only commands.
2. [Test drift and recovery](operations/network-drift-recovery.md) in an authorized disposable lab. Includes destructive steps and repeat-run verification.

## Verification

Use the [testing guide](09-testing.md) to select local suites, interpret rescued failures and distinguish fixture coverage from lab evidence. For an overview of the two plays, see the [execution diagram](02-provisioning.md#execution-order).

[Inventory and target selection]: 02-provisioning.md#target-selection
[Configuration]: 03-configuration.md
[Platform and virtualization]: 04-host.md
[Confirmation and orchestration]: 02-provisioning.md#confirmation
[Ownership state]: 05-state.md
[Virtualization packages]: 06-packages.md
[Network discovery and validation]: 07-network-validation.md
[Network reconciliation and lifecycle]: 08-network-provisioning.md
[Work in progress]: STATUS.md

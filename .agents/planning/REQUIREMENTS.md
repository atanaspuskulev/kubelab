# Infrastructure requirements and acceptance

All gates below are pending. Record commands, versions, environment, actual results and failures; distinguish unit, nested and physical evidence.

| ID | Requirement / acceptance evidence |
|---|---|
| R01 | Read-only doctor identifies OS/distribution/version, architecture, native/virtualized/container/WSL environment, CPU virtualization, CPU/memory/storage, kernel/modules, Secure Boot where applicable, privileges, provider availability and relevant conflicts; actionable unsupported-host errors. |
| R02 | Approved modular native bootstrap identifies the distribution before selecting a handler; discovers installed, available, operational and unsupported dependencies; installs only missing dependencies from trusted sources, supports dry-run, and repeat execution succeeds without unnecessary changes. Distribution-specific package names/repositories must be isolated from common orchestration. Unsupported distributions fail safely. It must not disable Secure Boot, unload KVM modules or weaken host security controls. |
| R03 | TOML validated before mutation; configurable nodes, resources, image, storage, network, SSH public key and lifecycle. Invalid values and conflicts rejected. |
| R04 | One disposable Ubuntu VM boots headless from verified architecture-compatible image; cloud-init completes, SSH key access works, no Kubernetes-specific software/configuration installed. |
| R05 | Private addresses predictable; host SSH, inter-node traffic, DNS and outbound internet verified; workstation access to dedicated guests documented. |
| R06 | Three-node profile provisions persistent disks and correct resource allocations; generated inventory works with Ansible ping. |
| R07 | Repeated create preserves existing owned VM identities and data; conflicting or partially created resources handled explicitly, no silent recreation. |
| R08 | Status/start/stop handle expected states and failures; stop requests graceful guest shutdown and reports timeout without silent forced poweroff. |
| R09 | Dedicated host reboot starts all VMs without interactive login or management workstation; verify SSH and data persistence. Host shutdown evidence demonstrates graceful guest shutdown. |
| R10 | Destroy requires explicit authorization and ownership checks; unrelated VM/network/storage and host OS remain intact; recreate works. |
| R11 | Document setup, configuration, troubleshooting, recovery, cleanup, supported/tested platform matrix and measured resource usage. |
| R12 | Unit and approved read-only/integration tests on the current development laptop plus physical acceptance of a reviewed Git revision on the dedicated Ubuntu host; record untested cases. |

## Safety gates
No changes to dedicated host until explicit approval. Legacy resources retired separately after backup and replacement validation; no automatic removal of existing hypervisor or storage. Never assume a resource is owned based solely on name. No destructive tests on personal data or management access. No host reboot without approval.
The bootstrap must not automatically disable Secure Boot, unload KVM modules, weaken firewalls or otherwise reduce host security to enable VirtualBox.
Keep backups outside disposable VM storage. Use isolated resources for approved failure and recovery tests. Protect personal data, host OS storage and management access.

## Handover
All Ubuntu foundation requirements must pass before manual Kubernetes installation. Extended OS/architecture compatibility can continue later. Kubernetes readiness and workload recovery after reboot are separate future acceptance tests.

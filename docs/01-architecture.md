# Kubelab architecture

**Document status:** Living architectural baseline  
**Last reviewed:** 2027-01-02  
**Implementation scope:** Host validation, ownership state, Linux virtualization and network provisioning; storage configuration validation and read-only pool discovery are implemented. Storage provisioning remains unfinished.

## 1. Purpose

Kubelab is an infrastructure automation project for creating, operating and eventually removing reproducible Kubernetes environments. The initial target is a real Linux homelab using KVM, QEMU and libvirt, with Ansible provisioning the infrastructure. The longer-term goal is to support realistic application deployment, infrastructure monitoring, GitOps, recovery exercises and a separate cloud environment.

The project is also an engineering and learning portfolio. Its value is not simply that it creates three virtual machines: it demonstrates how infrastructure can be discovered, validated, provisioned, reconciled, tested and removed without taking ownership of unrelated resources.

The initial environment consists of a control plane and two workers, but the infrastructure is driven by configuration rather than hard-coded machine counts.

### Goals

- Reproducible, configuration-driven infrastructure on a prepared host.
- Safe, repeatable provisioning and explicit resource ownership.
- Detection of configuration drift, with automatic reconciliation where the operation is understood and safe.
- Separation between infrastructure provisioning, cluster bootstrap and application delivery.
- Small, understandable components with independently testable behavior.
- Extensibility to additional host platforms, CPU architectures and optional infrastructure capabilities without rewriting stable components.

### Non-goals

Kubelab is not a general-purpose cloud management platform, a replacement for libvirt, or a disk partitioning utility. It must not automatically take over the host, modify BIOS settings, manage kernel modules, repartition disks, or replace existing infrastructure merely because it conflicts with the desired configuration.

Production-grade high availability, arbitrary hypervisor compatibility and complete automated teardown are not claims about the current implementation.

## 2. Architectural principles

| Principle                 | Consequence                                                                                                                                                             |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Declarative configuration | Describe the desired infrastructure independently of the commands that realize it.                                                                                      |
| Discover before modifying | Inspect actual infrastructure, including inactive definitions, and validate conflicts before resource mutations.                                                        |
| Idempotency               | A second successful run against a conforming environment should not make unnecessary changes.                                                                           |
| Explicit ownership        | Matching names, paths, addresses or historical identifiers alone do not authorize managing or deleting a resource.                                                      |
| Fail closed               | Ambiguous ownership, unsupported changes and unsafe conflicts stop the relevant operation rather than being ignored.                                                    |
| Separation of concerns    | Configuration validation, discovery, normalization, safety checks, reconciliation, execution and state persistence have distinct responsibilities.                      |
| KISS and pragmatic DRY    | Prefer small, readable code. Share genuinely repeated operations, but do not introduce abstractions for hypothetical future requirements.                               |
| Testable behavior         | Separate pure data transformations and decisions from privileged system commands. Exercise success, failure and recovery paths.                                         |
| Progressive extensibility | Add platform-specific or optional functionality when the requirement becomes concrete. Disabled or absent configuration is not permission to delete existing resources. |

These principles apply to future functionality as well as the current network implementation. A refactoring should have an identifiable benefit and a proportionate assessment of regression risk. General-purpose code that is harder to explain than the problem it solves is not a goal.

## 3. System boundaries and component architecture

The initial control path is Ansible → operating system and libvirt → virtual infrastructure. Kubernetes is a consumer of that infrastructure, not the component that creates the host's virtual networks and disks.

```mermaid
flowchart TD
    Config["Desired configuration<br/>config/kubelab.json"]
    Controller["Ansible controller"]
    Host["Managed Linux host"]
    State["Ownership state<br/>current.json"]
    Libvirt["libvirt system connection"]
    Network["NAT network<br/>bridge and DHCP"]
    Storage["Storage pool discovery<br/>provisioning and volumes pending"]
    VMs["Virtual machines<br/>planned"]
    K8s["Kubernetes cluster<br/>planned"]
    Git["Git and CI<br/>planned"]
    Deploy["Helm and GitOps<br/>planned"]

    Config --> Controller
    Controller -->|"local execution or SSH"| Host
    Host <--> State
    Host --> Libvirt
    Libvirt --> Network
    Libvirt --> Storage
    Libvirt --> VMs
    Network --> VMs
    Storage --> VMs
    VMs --> K8s
    Git --> Deploy
    Deploy --> K8s
```

The controller may execute against its own machine or a remote host selected through inventory. With SSH, state and resources belong to the remote host. With local execution, the controller itself is the managed host. An explicit target is important: an automation test must not accidentally provision infrastructure on the daily-use workstation.

### Technology boundaries

| Area                    | Responsibility                                                                                                                            |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| Ansible                 | Host checks, packages, infrastructure discovery, provisioning, configuration and lifecycle orchestration.                                 |
| Python                  | Pure transformations, normalization and nontrivial reconciliation logic used by Ansible filters.                                          |
| Jinja2                  | Short expressions and rendering of resource definitions; not the preferred language for complex procedural algorithms.                    |
| libvirt / virsh         | Definition and lifecycle of virtual networks, pools, volumes and domains through the selected hypervisor connection.                      |
| QEMU / KVM              | VM execution on supported Linux hosts.                                                                                                    |
| Host operating system   | Physical storage, mounts, encryption of host filesystems, kernel and hardware configuration. These remain administrator responsibilities. |
| Kubernetes              | Cluster orchestration after VMs and access have been provisioned.                                                                         |
| Terraform (planned)     | Infrastructure as code for a separate AWS/cloud environment, rather than duplicating the current local libvirt provisioning in Terraform. |
| CI and GitOps (planned) | Application build, testing, publishing and declarative deployment into clusters.                                                          |

## 4. Platform model

The initial implemented backend is Linux, with Ubuntu 24.04 or later as the declared supported distribution baseline. The project is designed to be extensible, not to claim that additional platforms already work.

- Shared validation, state concepts and orchestration should remain portable where practical.
- OS-dependent commands, packages, storage definitions and filesystem conventions belong to the relevant platform-specific implementation.
- On Linux, KVM availability is validated using the actual host, including the character device at `/dev/kvm`. The user must prepare hardware virtualization and required kernel facilities; Kubelab does not enable them on the user's behalf.
- CPU architecture is discovered from the host. It must not be assumed that every host is x86-64; ARM support is an extension target and requires its own validation. A VM image must match the applicable architecture and hypervisor capabilities.
- Wider Linux distribution support, macOS and Windows support require explicit backend choices and testing. KVM is not a portable hypervisor API across those operating systems. WSL may serve as an Ansible control environment; that does not make Windows a supported virtualization target.

The project should not introduce fake platform mappings or speculative backends to satisfy this abstraction.

## 5. Configuration, discovery and ownership state

These three kinds of data must not be conflated.

| Data                       | Authority and purpose                                                                                       |
| -------------------------- | ----------------------------------------------------------------------------------------------------------- |
| `config/kubelab.json`      | Desired infrastructure: what the user wants Kubelab to manage.                                              |
| Host and libvirt discovery | Actual infrastructure: what exists now, its configuration, identity and lifecycle.                          |
| `current.json`             | Persistent ownership and management records: what Kubelab has created, installed or legitimately recovered. |

```mermaid
flowchart LR
    Desired["Desired configuration"]
    Actual["Discovered actual configuration"]
    State["Persistent ownership records"]
    Check["Validate ownership,<br/>structure and conflicts"]
    Plan["Calculate required actions"]
    Apply["Execute approved changes"]
    Verify["Rediscover and verify"]
    Persist["Record verified ownership"]
    Desired --> Check
    Actual --> Check
    State --> Check
    Check --> Plan --> Apply --> Verify --> Persist
    Persist --> State
    Plan -->|"No changes needed"| Verify
```

This diagram describes the conceptual reconciliation cycle rather than the precise order of every Ansible task. A resource ownership record can be persisted as soon as creation and identity are verified, before later independent lifecycle operations, to preserve recoverability if those operations fail.

### Configuration

The top-level virtualization configuration describes the network, platform-specific storage and virtual machines. VM defaults and per-machine overrides reduce repetition. Distribution-specific package lists belong to the implementation rather than the user's infrastructure declaration.

Validation should happen before using configuration to construct commands, XML or resource names. Required fields, data types, supported values, relationships, and platform-specific constraints are checked separately from actual host availability.

### Ownership registry

On the implemented Linux hosts the state file resides at:

```text
~/.config/kubelab/state/current.json
```

The path is relative to the intended managing user's home on the managed host, not necessarily the elevated user's home. State is user-scoped, persisted with restrictive permissions (file mode `0600`) and written by a shared persistence task. It is not a committed repository file.

An illustrative state structure is:

```json
{
  "resources": {
    "packages": ["example-package"],
    "networks": {
      "kubelab": {
        "uuid": "example-uuid"
      }
    }
  }
}
```

The registry is deliberately minimal. It is neither a second desired configuration, a snapshot of every resource property, nor a historical rollback database. Do not copy volatile capacity, lease, lifecycle or status information into it simply because it is available during discovery.

- Record package ownership from the difference between installed package facts before and after the managed installation operation. Packages already present on a host must not become Kubelab-owned merely because they satisfy a requirement.
- Preserve other resource entries when updating one part of the state.
- A state record can be stale. Always verify the actual resource and its ownership before acting on it.
- A missing state entry is not universal permission to adopt infrastructure. Recovery rules depend on what independent ownership evidence is available for that resource type.
- Use the desired configuration to restore missing resources when safe; use discovered identity to refresh the state after creation or legitimate recovery.

**Important distinction:** A libvirt-generated UUID identifies a particular definition, not necessarily the enduring logical resource described by the desired configuration. The state UUID can be refreshed when a legitimately managed network is recreated or otherwise independently verified. An undocumented or unmanaged network must not become owned simply because its name or UUID matches a state entry.

For future teardown, ownership is necessary but may not be sufficient: dependencies, current attachments, destructive scope and explicit user authorization must also be considered. In particular, loss of a package ownership record cannot be repaired by claiming all installed dependencies. Keep such packages unless ownership and safe removal can be established.

## 6. Host provisioning and execution safety

Provisioning is intended to be a single orchestrated workflow rather than a collection of manually ordered commands. Existing phases validate the configuration and platform, establish state and package requirements, and manage the network. Storage and VM phases extend this workflow as they are completed.

Ansible uses native modules where suitable and explicit `command` argument vectors for operations such as `virsh`, avoiding a shell unless shell behavior is genuinely required. Read-only system queries use `changed_when: false`; command failures are not suppressed to obtain a successful-looking run. Privilege escalation applies where it is necessary.

The operator selects the target explicitly. The [provisioning confirmation](02-provisioning.md#confirmation) applies to the site playbook. Manual destructive commands run outside that gate and automated teardown is unfinished. Noninteractive read-only validation and normal fixture tests should not need confirmation. Destructive operations must have explicit authorization for the intended target and scope; package removal needs separate care because a host may already use those packages for unrelated workloads.

Privileged Ansible execution does not imply that the QEMU process can access every filesystem path. Hypervisor service permissions, runtime users and host security policy remain separate concerns.

## 7. Virtual network subsystem — implemented

The first managed Linux network is a persistent libvirt NAT network, defined from the desired configuration. The following values illustrate the initial lab:

| Property                   | Example                               |
| -------------------------- | ------------------------------------- |
| Network name               | `kubelab`                             |
| Bridge                     | `virbr-kubelab`                       |
| Gateway                    | `172.22.0.1/24`                       |
| Dynamic DHCP range         | `172.22.0.100–172.22.0.200`           |
| Reserved machine addresses | `172.22.0.10–172.22.0.12`             |
| Lifecycle                  | Persistent, active, autostart enabled |

These values are configuration, not fixed implementation constants. VM names, MAC addresses and reservation IPs come from the desired VM declarations. DHCP reservations are managed as part of the network.

### Discovery and normalization

Discover all relevant network definitions, including inactive ones, and distinguish active, persistent and autostart lifecycle properties. Read both current and persistent XML where appropriate: an administrator can edit a persistent definition while a different live definition remains active.

Collect the host's interface addresses and IPv4 routing information across all routing tables. Normalize XML and JSON data into predictable lists and mappings before comparing them. This avoids dependence on formatted human-readable command output or differences between a single XML element and a list of elements.

Complex extraction logic lives in the role's Python network filter plugin. It replaces procedural inline Jinja2, preserving the intentional behavior of the original implementation, including missing-field handling, normalization and the distinction between preserving duplicates for validation and removing duplicate conflict candidates.

### Ownership and identity

The network XML includes a Kubelab-specific namespaced ownership marker:

```xml
<metadata>
  <klab:ownership xmlns:klab="urn:kubelab:ownership">
    <klab:managed-by>kubelab</klab:managed-by>
  </klab:ownership>
</metadata>
```

The marker is case-sensitive and represents an administrative ownership convention, not a cryptographic proof. The actual network name, marker, current/persistent identity and configuration are checked as appropriate. Do not manage a same-named network lacking the recognized marker, even when a historical UUID matches.

For a legitimate managed network, a missing or outdated state record can be recovered. The current and persistent definitions must still refer to the same actual network identity.

### Conflict and structural validation

Validate the desired bridge, subnet and network structure before a network is defined or manipulated.

- Reject incompatible ownership, bridge-name collisions and ambiguous host bridge associations.
- For an active managed network, verify the expected physical bridge interface association before exempting it from conflict checks.
- Validate IPv4 subnet overlap against other libvirt network definitions, host interface addresses and host routes. Consider both directions of subnet containment, not just string equality.
- Do not automatically ignore all addresses or routes on an owned bridge. Exempt the expected gateway address and prefix only when the bridge is verified; exempt only the expected kernel-generated routes when the gateway itself is verified. Route protocol, source, table, scope, type, destination and forwarding properties contribute to that distinction.
- Exclude default routes from overlap detection, but do not disregard a conflicting route just because its interface is inactive.
- Require the expected network mode, bridge, gateway and subnet. Structural drift and DHCP range drift are rejected rather than automatically changing a potentially running network.

These checks are a conservative policy for the supported network configuration, not a comprehensive proof of compatibility with every possible Linux network namespace or policy routing setup.

### Definition, lifecycle and recovery

Render the resource XML using the role's network template in a temporary file. Define the persistent network through libvirt, clean up the temporary file, record verified ownership and ensure activation and autostart according to the provisioning workflow. The resource name has logical meaning; a new UUID from recreation is normal.

Lifecycle drift can be repaired on an owned, structurally valid network without redefining it unnecessarily. A missing network can be defined again when conflict validation succeeds.

### DHCP reservation reconciliation

Unlike structural changes, supported DHCP host reservation drift is intentionally reconciled. This distinction prevents a single missing reservation from requiring destruction and recreation of the network.

```mermaid
flowchart TD
    D["Desired DHCP reservations"]
    C["Current and persistent reservations"]
    P["Normalize and validate both sets"]
    M["Plan by normalized MAC identity"]
    Q{Changes in either plan?}
    S["Check running guest attachments<br/>and leases if active"]
    A["Delete, modify, add in saved configuration<br/>then repeat for live changes if active"]
    V["Rediscover and strictly validate"]

    D --> P
    C --> P
    P --> M --> Q
    Q -->|Yes| S --> A --> V
    Q -->|No| N["Skip updates"]
    N --> R["Verify definition in provisioning"]
    V --> R
```

For an existing definition, the [planner](08-network-provisioning.md#reservation-planning) identifies a reservation primarily by its MAC address and compares the attached IP and name. It rejects ambiguous and duplicate identities, invalid definitions and conflicting IP or hostname transitions that cannot be safely executed in the supported operation order.

Calculate changes separately for persistent and live definitions. Apply the planned changes through `virsh net-update` in the required scopes instead of restarting the whole network. Initial validation allows the specific reservation drift that this reconciliation is designed to repair; ownership, structural and range checks remain enforced. Rediscovery after mutation applies strict validation.

Reservation updates must be treated conservatively when guests or leases are involved. A changed libvirt reservation does not by itself prove that an existing guest immediately acquired the new address. Guest-level verification and operational safety with running VMs remain important integration work.

### Verified behavior in the lab

The network implementation has been exercised against a real libvirt host, alongside synthetic fixture tests:

- Creating a missing network, activating it and enabling autostart.
- Repeating provisioning without unnecessary changes.
- Recreating a manually removed managed network with a fresh UUID.
- Recovering a missing network state record from verified ownership.
- Refusing an unmarked existing network with the expected name and refusing incompatible bridge/structural configurations.
- Repairing incorrect, missing and additional reservations in current and persistent definitions.
- Reconciling mixed additions, deletions and modifications.

This is evidence of host-side network provisioning and drift correction. Kubernetes connectivity, end-to-end VM connectivity and all failure conditions with running guests are not yet established by those tests.

## 8. Storage subsystem — in progress

The chosen initial storage backend is a Linux libvirt directory pool, configured per platform. For example, the intended pool can use `/var/lib/libvirt/images/kubelab`, a dedicated project directory rather than the entire existing image store.

Kubelab provisions resources **above** the administrator's prepared storage layer. The backing filesystem might reside on an ordinary partition, an LVM logical volume or an encrypted host disk; the first directory-pool implementation does not require or manage any particular arrangement beneath it.

An existing parent storage pool or unrelated volumes must not be claimed or deleted. A dedicated directory is logical isolation, not a separate filesystem or a guarantee of available disk capacity.

Implemented work at this point:

- Platform-specific storage configuration validation, including the supported pool type and safe path syntax.
- Read-only discovery of existing libvirt storage pools and their active, persistent and autostart properties.
- Separate current and persistent XML normalization, including discovering different paths in the two definitions.
- Fixture tests and real discovery exercises with inactive, transient and active persistent pools.

Still to be completed: resource-specific ownership policy, path and collision safety, capacity policy, actual pool provisioning/reconciliation, volume creation and safe removal. The network ownership marker cannot simply be assumed to work for storage pool XML. The implementation must establish ownership evidence appropriate to each resource type.

No automatic host partitioning, LVM creation, host encryption, disk formatting or mounting is implied.

## 9. Future infrastructure and application layers

The following defines architectural boundaries and requirements, not completed functionality.

### VM provisioning

Provision a configurable number of control-plane and worker VMs, with defaults and per-VM overrides. The first design should use a verified cloud image, VM disks, libvirt domain definitions and cloud-init for initial configuration. VM hardware, guest images and the host's CPU architecture must be compatible.

SSH access is a first-class provisioning requirement. Install the intended public keys, keep private keys outside templates and state, and verify that the automation controller can actually reach the guests. A NAT network on a remote hypervisor requires an explicit access strategy, such as a trusted SSH jump host, rather than assuming guest IPs are directly routable from the workstation.

Optional per-disk encryption is an agreed extension requirement. Host-side encrypted qcow2/LUKS, its integration with libvirt secrets, backing images and key lifecycle must be designed and tested before implementation. Never silently convert or re-encrypt an existing VM disk. Do not store plaintext encryption keys in the repository, desired JSON or ownership registry.

GPU passthrough is a later optional capability, not a requirement for the initial VM workflow. It requires separate hardware discovery and validation of IOMMU isolation, device assignment, drivers and guest support. The presence of a GPU on a host does not establish that safe passthrough is possible. Its implementation must not disrupt the ordinary provisioning path or unrelated host devices.

### Kubernetes and GitOps

Keep cluster bootstrap separate from generic virtualization provisioning. The goal is a real multi-node cluster with understandable networking, runtime behavior, application deployments and recovery procedures. Support for larger or multiple clusters may extend the model later; a stretched cluster across independent sites is not assumed.

An earlier agreed direction used k3s, Helm and FluxCD. Subsequent discussions proposed upstream Kubernetes via kubeadm/containerd and considered alternative CNI and GitOps choices, including Cilium/Hubble and Argo CD. These later stack choices need explicit confirmation before implementation; do not infer a finalized migration from this document. Favor a simple, reproducible baseline and introduce additional capabilities when they serve a demonstrated purpose.

The planned delivery boundary remains:

- GitHub Actions for CI: validate, test, build, scan and publish immutable application artifacts.
- Helm and a selected GitOps controller for declarative application deployment and reconciliation.
- Environment-specific configuration, secrets handling and controlled promotion.
- Prometheus/Grafana and appropriate application telemetry, plus deliberate operational and failure-recovery exercises.

Workloads should exercise infrastructure meaningfully, such as a small Go or Python service with observable behavior. Exact workloads, monitoring SLOs and deployment strategies are deferred to their respective subsystem designs.

### Cloud

Use Terraform for AWS infrastructure as a distinct deployment environment. Existing local Ansible responsibilities should remain useful for host or cluster configuration where appropriate. Cloud networking, identity, security, cost controls and the choice of managed versus self-managed Kubernetes require their own architectural decisions. This is not a claim that the current libvirt configuration can be deployed unchanged to AWS.

## 10. Repository boundaries and implementation conventions

The established repository separates desired configuration, automation and documentation:

```text
kubelab/
├── config/
│   └── kubelab.json
├── ansible/
│   ├── inventories/
│   ├── playbooks/
│   │   └── tasks/
│   ├── roles/
│   │   └── virtualization/
│   │       ├── tasks/
│   │       │   ├── network/
│   │       │   └── storage/
│   │       ├── filter_plugins/
│   │       └── templates/
│   └── tests/
└── docs/
```

This is a conceptual view of the established structure, not an exhaustive filesystem inventory.

Ansible coordinates operations; role-local filters implement deterministic data processing. Use standard-library Python where it adequately solves the problem. Keep short native Jinja expressions inline and use Jinja templates for XML or other generated files. Templates belong in the role's standard template directory, not in test directories.

Public-facing task and function names should explain the purpose of the operation. Document production code where it helps explain non-obvious intent, data contracts, assumptions or safety rules. Python filter functions should have useful docstrings. Test files should remain self-explanatory through descriptive names and fixtures, without added comments.

Avoid duplicated state writes: a shared persistence task is the appropriate place to change the state file format or write behavior. Apply the same approach to other real duplication, without prematurely generalizing resource-specific logic.

## 11. Validation and testing architecture

Testing is part of the design, not an activity reserved for the end of provisioning. Fixture tests should run without modifying host infrastructure.

| Level                         | Purpose                                                                                                                                                        |
| ----------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Python unit tests             | Test deterministic filters and reconciliation calculations independently of Ansible and libvirt, including invalid input, duplicates, ordering and edge cases. |
| Ansible fixture tests         | Exercise actual validation task files with synthetic configuration, resource definitions and discovery facts. Expected rejection is part of the test contract. |
| Targeted validation           | Run individual cases or an isolated domain while developing, preserving full validation-chain integration runs before considering a change complete.           |
| Read-only host integration    | Compare discovery and normalization with actual libvirt and Linux data on a prepared lab host.                                                                 |
| Controlled provisioning tests | Create or modify only explicitly chosen lab resources, inject known drift, verify the resulting actual state and repeat provisioning to check idempotency.     |

See the [testing guide](09-testing.md) for suite commands, case selection and expected failures. [Read-only inspection](operations/network-inspection.md) and [controlled experiments](operations/network-drift-recovery.md) require a real target and are separate from fixture execution.

Future CI should run suitable non-destructive tests in an isolated environment. Real hypervisor operations must be separately authorized and must not expose the homelab to untrusted pull-request code or repository secrets.

## 12. Failure handling and guarantees

Several libvirt operations form a reconciliation sequence rather than a single atomic transaction. A successful modification followed by a failed operation may leave partial progress. The next run must inspect actual infrastructure again; it must not blindly replay a stale plan or assume the entire sequence rolled back.

Persistent ownership records and verification reduce this risk, but they do not yet establish cross-process locking, transactional provisioning, crash recovery under every interruption, or a fully verified dependency-aware teardown. Concurrent administrative changes can invalidate a previously discovered state. These limitations should be considered when extending mutating operations.

Do not turn every possible failure into an automatic destructive repair. Report unsupported drift and preserve unrelated resources, allowing the operator to decide how to proceed.

## 13. Documentation maintenance

This document records architectural intent, agreed boundaries and the relationship between components. It is a living document, not a daily progress log or a second copy of the source code.

Update it when:

- An architectural decision is introduced, changed or superseded.
- A responsibility moves between components or a platform/backend boundary changes.
- A subsystem is completed and its actual behavior changes the overall architecture.
- New evidence reveals an important limitation in an already documented guarantee.

Do not rewrite it for every new task, test case, internal refactoring or bug fix that leaves the architecture unchanged.

The intended documentation structure is:

| Document                   | Responsibility                                                                                                                             |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Root `AGENTS.md`           | Instructions for agents, conventions, documentation rules and how to identify completed work.                                              |
| This architecture document | Design rationale, stable component relationships, safety boundaries and accepted directions.                                               |
| Progress/status record     | A concise current checkpoint identifying completed and in-progress areas and the next step.                                                |
| Decision records           | Important decisions, alternatives, consequences and deliberate changes, when useful.                                                       |
| Subsystem documentation    | Detailed description of completed code, execution flow, diagrams, behavior, test coverage and observed limitations.                        |
| Root README                | The polished project entry point, usage and setup instructions, and links to documentation; write it after the major workflow is complete. |

Document completed, verified subsystems in depth. In-progress subsystems may be represented in the architecture and status record, but should not receive a premature definitive implementation guide.

When Codex produces subsystem documentation, inspect the actual repository and test files, follow the architectural context here and distinguish observed behavior from intended behavior. If the code and this document disagree, identify the discrepancy for review; do not silently invent a rationale or modify implementation to make documentation appear true. Use examples that are safe to publish, not private host data, credentials or runtime state.

## 14. Current baseline

| Subsystem                                                                                     | Status                                                              |
| --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Core configuration and platform validation                                                    | Implemented and tested for the current supported scope.             |
| Host package discovery and ownership registry                                                 | Implemented; further recovery and teardown verification remains.    |
| Linux virtualization validation                                                               | Implemented and tested for the current supported scope.             |
| Network discovery, normalization, validation, provisioning, lifecycle and DHCP reconciliation | Implemented and exercised on the lab host.                          |
| Storage configuration validation and discovery                                                | Implemented and tested; storage subsystem still in progress.        |
| Storage ownership, pool provisioning and volumes                                              | Next infrastructure work; not complete.                             |
| VM creation, SSH access and optional encrypted disks                                          | Planned.                                                            |
| Kubernetes, application CI/GitOps, observability and cloud infrastructure                     | Planned; later decisions must be recorded before implementation.    |
| Complete teardown                                                                             | Planned; ownership concepts and safety rules guide development now. |

The initial baseline was written from the project's recorded design discussions and reported tests. Before committing detailed implementation documentation, validate exact file names, current task order, interfaces and test coverage against the repository. The intended architecture and implementation status should remain explicit rather than treating a planned feature as shipped.

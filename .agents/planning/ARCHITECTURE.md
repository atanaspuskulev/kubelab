# Architecture — active baseline

## Decisions and boundaries
One local provider: VirtualBox (7.2 series; exact package version and compatibility remain practical validation questions). No Vagrant, KVM/libvirt backend or management VM. Existing legacy infrastructure is historical and must not be destroyed by development tasks. Directory-based persistent VM storage on an existing filesystem; no mandatory LVM/ZFS.

Native host bootstrap (Bash Linux, PowerShell Windows and a separate macOS entry point) discovers platform and installs missing approved dependencies, including Python and VirtualBox where supported. Discovery distinguishes installed, available, operational and unsupported dependencies. Bootstrap is idempotent and supports dry-run; it must not disable Secure Boot, unload KVM modules or weaken host security controls. A small Python 3.11+ CLI calls VBoxManage, reads TOML and manages owned resources. Proposed commands: doctor, create, status, start, stop, destroy. Cloud-init initializes architecture-appropriate Ubuntu Server 24.04 LTS guests with SSH public keys. Image import and NoCloud delivery require proof of concept. Generate Ansible inventory; guest configuration later via Ansible. Terraform AWS only.

## Native bootstrap architecture

The bootstrap is modular and distribution-aware. Common orchestration owns sequencing, dry-run behavior, explicit authorization, idempotency, error reporting and common post-install validation. It does not contain distribution-specific package names or repository logic.

The initial native sequence is:

1. Minimal native detection identifies the operating system, distribution, package manager and whether Python is available.
2. The native entry point ensures the required Python version is available.
3. Python performs comprehensive host discovery through the reusable TASK-02 API.
4. A distribution handler is selected from `/etc/os-release` and supporting evidence; package-manager executable presence alone is insufficient.
5. The handler and package-manager adapter produce a dependency installation plan.
6. A privileged installation component applies an explicitly authorized plan, or reports the plan in dry-run mode.
7. Common post-installation validation repeats discovery and verifies the requested dependency properties.

Linux handlers are organized by distribution identity and family, not only by package-manager name:

| Distribution family | Package manager | Status |
|---|---|---|
| Debian and Ubuntu | APT | Ubuntu implementation first; Debian requires separate validation |
| Fedora, RHEL, Rocky Linux and AlmaLinux | DNF or YUM as applicable | Planned; no support claim |
| Arch Linux | Pacman | Planned; no support claim |
| openSUSE | Zypper | Planned; no support claim |

Sharing a package manager does not imply shared package names, repositories or installation requirements. Unsupported or unimplemented distributions fail safely with an actionable diagnostic. No placeholder handlers are created solely to populate the matrix.

Windows and macOS retain separate native bootstrap entry points and platform-specific detection/install mechanics. They must eventually feed the common Python provisioning implementation without being forced into Linux-specific abstractions.

## Environments
Use the development host for the initial disposable single-VM test and a dedicated Ubuntu AMD64 host for full infrastructure acceptance. Verify the host OS, architecture, resources and available storage before provisioning. Candidate profiles are two nodes for networking validation (2 vCPU, 2 GiB RAM, 20 GiB disk each) and three nodes for full acceptance (2 vCPU, 4 GiB RAM, 35 GiB dynamic disk each). These are configurable proposals subject to capacity checks. Initial acceptance does not require reinstalling the host.

## Networking candidate
Per-VM NAT for outbound access plus host-only private network for node communication and host SSH. Candidate subnet 10.20.0.0/24, host .1, nodes .10/.11/.12. Validate VirtualBox host-only restrictions, conflicts with LAN/VPN/legacy networks, routing, DHCP/static addressing and architecture differences before adopting. No broad host firewall changes. Remote workstation access via SSH ProxyJump through dedicated host is a candidate; validate actual reachability. Later Kubernetes explicitly selects private node IPs.

## Lifecycle
Native host startup/shutdown integration, account ownership consistent with VBoxManage registration, no interactive login dependency. Verify startup ordering, graceful guest shutdown with bounded wait, persistent disks and safe retries. Linux systemd, Windows service and macOS launchd are candidates requiring platform-specific validation. Do not claim support from documentation alone.

## Portability
Ubuntu AMD64 is the initial target. Debian, RHEL, Rocky, AlmaLinux, Fedora, openSUSE, Arch, Windows and macOS remain evaluation targets. AMD64/ARM64 guest compatibility and host-specific virtualization restrictions require separate checks. Record nested and physical tests separately. Extended platform testing can proceed separately after Ubuntu acceptance.

## Later Kubernetes (out of scope now)
Manual kubeadm/containerd, official bridge + host-local + portmap CNI, per-node PodCIDRs/static routes, forwarding/NAT, kube-proxy/CoreDNS. Fixed-size educational network, not scalable production CNI. Then Ansible automation, Helm, applications, GitHub Actions, Argo CD, observability and recovery. No Cilium or FluxCD in active design.

## Future delivery and cloud boundaries

GitHub Actions is the planned primary CI system for testing, scanning, building and publishing immutable artifacts. Helm packages workloads and Argo CD handles deployment reconciliation after the infrastructure foundation and manual Kubernetes acceptance.

Terraform is reserved for AWS and emulated AWS APIs. If AWS work is approved later, start with local emulation where appropriate, verify its API coverage and licensing at that time, and isolate credentials, endpoints and state between environments. Budget, access and cleanup for any real AWS deployment require separate approval.

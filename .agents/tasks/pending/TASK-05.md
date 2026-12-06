# TASK-05 — Single VM Proof of Concept

## Objective

Demonstrate that one disposable Ubuntu Server 24.04 LTS AMD64 guest can boot headless in VirtualBox, complete cloud-init, and accept SSH on its configured private address. Follow the [architecture](../../planning/ARCHITECTURE.md) and gather evidence for R04 and the single-guest portions of R03 and R05 in the [requirements](../../planning/REQUIREMENTS.md).

## Scope

- Load the approved TASK-04 configuration before any mutation. Limit the proof of concept to one node and use its configured resources, image, SSH public key, storage and addresses.
- Use an official Ubuntu cloud image. Verify the publisher signature on the official checksum manifest using trusted Ubuntu signing keys, then confirm that the exact named AMD64 image matches both the manifest SHA-256 and the configured digest before import. Record the source, artifact name and verification evidence. Treat missing, ambiguous or mismatched evidence as a blocker.
- Preflight the authorized Ubuntu AMD64 host. Check the installed VirtualBox version, kernel driver and virtualization evidence, usable resources, and disk capacity. Check the proposed host-only network against host routes, LAN and VPN ranges, VirtualBox interfaces and DHCP, and existing VM or storage assignments. Fail with an actionable diagnostic on conflicts or insufficient evidence. Keep Secure Boot, KVM modules, the firewall and other security controls intact.
- Use the architecture's NAT plus host-only design on the authorized host. Before changing resources, establish ownership from recorded VM and network identifiers and storage paths. Fail closed if a resource exists and ownership is unclear. Record resources created by this run and provide safe recovery instructions for partial failure. Cleanup requires explicit approval and confirmed ownership.
- Prove the image import and cloud-init NoCloud delivery path. Apply the configured guest hostname and private address and install only the supplied SSH public key. Keep private keys outside the guest. Bound boot and initialization waits and report actionable failures.

## Acceptance criteria

1. The selected official image passes signature and checksum verification before import. Automated tests cover mismatches and malformed or missing verification evidence.
2. Read-only preflight identifies blocking VirtualBox, capacity, network and ownership conditions before mutation. Tests cover subnet overlap, existing unowned resources, and failure handling. The approved physical test records the actual VirtualBox and host evidence rather than inferring compatibility from a version command.
3. One disposable VM boots headless on an explicitly authorized physical Ubuntu AMD64 host. Record its VM identifier, configured resources, completed cloud-init status, guest-reported Ubuntu release and architecture, and host-to-guest SSH using the configured public key and private IP. Verify guest DNS and outbound access through NAT where authorized, and record any blocked checks.
4. Record the commands, observed output, limitations and safe recovery or cleanup steps. Separate mock or sandbox results from physical VM operation evidence. Existing unrelated VMs, networks and disks remain untouched.

## Boundaries

No multi-VM provisioning, lifecycle services, general destroy workflow, alternate providers, or Kubernetes and guest application setup. Access to the dedicated host and physical provisioning require separate explicit authorization. Leave the assignment pending until the project owner approves it.

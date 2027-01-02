# Project status

[Documentation](index.md) · [Architectural baseline](01-architecture.md#14-current-baseline) · [Test coverage](09-testing.md)

## Implemented scope

The [provisioning play](02-provisioning.md) selects one target and coordinates configuration, platform and device checks, confirmation, state and package management. The Linux role provisions a [persistent NAT network](08-network-provisioning.md) and reconciles supported DHCP and lifecycle drift. The [lab record](01-architecture.md#verified-behavior-in-the-lab) describes the host-side evidence.

## In progress

- **Storage** has [configuration validation](../ansible/playbooks/tasks/storage/linux.yml), read-only [pool discovery](../ansible/roles/virtualization/tasks/storage/discovery.yml) after network verification and [normalization fixtures](../ansible/tests/virtualization/storage/test.yml). Next establish pool ownership evidence, path and collision checks and capacity policy before provisioning pools or volumes. Safe removal remains open.
- **Recovery and teardown** still need verification of partial package installation and persistence failures, dependency checks and explicit removal safeguards. No complete teardown or transactional recovery is provided.
- **Host integration** still needs coverage of running guests, DHCP lease and attachment safeguards, guest connectivity and additional architectures. The local suites do not exercise target confirmation, runtime OS comparison or end-to-end provisioning.

## Storage discovery verification in progress

The [architecture record](01-architecture.md#8-storage-subsystem--in-progress) reports real discovery exercises with inactive, transient and active persistent pools. It also records separate current and saved path normalization. No raw lab transcript accompanies that summary.

For the next authorized read-only comparison, correlate the [discovery play](../ansible/tests/virtualization/storage/discovery.yml) with system libvirt pool listings. Compare all names against active, persistent and autostart membership separately. Check current pool XML against saved XML only for persistent pools. Record whether the normalized name, UUID and target path match each applicable view, including any differing paths. Keep sanitized observations separate from [synthetic cases](../ansible/tests/virtualization/storage/cases.yml). Pool visibility does not establish ownership or provisioning safety.

## Implementation notes for review

- The [state loader](../ansible/playbooks/tasks/load_state.yml) mentions `schema_version` in a failure message. The [initializer](../ansible/playbooks/tasks/state/linux.yml) writes only `resources` and the loader does not require a version.
- [VM name validation](03-configuration.md#network-and-reservation-inputs) allows distinctions that the [existing-network planner](08-network-provisioning.md#reservation-planning) rejects. The initial definition path bypasses that planner.

## Planned

VM creation, guest SSH access, optional disk encryption and GPU passthrough, Kubernetes bootstrap, delivery, observability and cloud infrastructure remain [future work](01-architecture.md#9-future-infrastructure-and-application-layers).

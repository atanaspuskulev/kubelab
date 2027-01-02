# Inspect a Kubelab network

[Documentation](../index.md) · [Validation rules](../07-network-validation.md) · [Controlled experiments](network-drift-recovery.md)

**Read-only inspection.** Run these Bash commands on the managed Linux host as the account Ansible uses. For `lab_server`, open a shell on the remote machine first. Running them on the controller inspects a different host. Use an account authorized to read the system libvirt connection. If access fails, stop and resolve access rather than switching to a session connection.

## Establish the target

Compare the [inventory alias and SSH endpoint](../02-provisioning.md#remote-ssh-setup) with the actual machine and user. Set these shell variables from the controller's [desired configuration](../../config/kubelab.json). The examples use the checked-in values. Keep this shell for the remaining checks.

```bash
hostname
id -un
uri=qemu:///system
net=kubelab
br=virbr-kubelab
state="$HOME/.config/kubelab/state/current.json"
virsh -c "$uri" uri
```

Verify the returned URI and managing account before interpreting missing data. Use `ip`, `bridge`, `virsh` and, for the JSON checks, `jq`. Keep raw addresses, XML, leases and state private. Record observations separately from expectations. The [lab record](../01-architecture.md#verified-behavior-in-the-lab) summarizes previous exercises. The commands below are procedures, not transcripts.

## Find the network and its lifecycle

**Objective.** Determine whether the definition exists, survives shutdown and starts automatically. After [target setup](#establish-the-target), list all definitions before querying a specific name.

```bash
virsh -c "$uri" net-list --all
```

Read the name, state, autostart and persistent columns independently. Active means running now. Persistent means a saved definition exists. Autostart requests automatic startup. An inactive persistent network can have autostart enabled.

**Cross-check.** Compare membership across the three lists. Run `net-info` only for a listed target and record its UUID and bridge.

```bash
virsh -c "$uri" net-list --name
virsh -c "$uri" net-list --all --persistent --name
virsh -c "$uri" net-list --all --autostart --name
virsh -c "$uri" net-info "$net"
```

A provisioned target belongs to all three lists. Kubelab can start an eligible inactive definition or enable autostart. It rejects a transient target. Absence from a successful all-network listing permits consideration of creation only after conflict checks. A failed query proves nothing about absence. See [lifecycle cases](../../ansible/tests/virtualization/network/lifecycle_cases.yml).

## Compare XML and ownership

**Objective.** Check actual identity independently of the registry. For a listed persistent target, inspect both definitions.

```bash
virsh -c "$uri" net-dumpxml "$net"
virsh -c "$uri" net-dumpxml "$net" --inactive
```

For an active network the first dump shows live settings and the second shows saved settings. For an inactive network there is no separate running view. Compare `name` and `uuid` in both dumps, then `forward mode`, `bridge name`, network `mac address` and `ip address` with its prefix or equivalent netmask. Compare semantic fields because formatting and generated attributes can differ.

Both views must contain the marker emitted by the [template](../../ansible/roles/virtualization/templates/network/network.xml.j2) under `metadata`.

```xml
<klab:ownership xmlns:klab="urn:kubelab:ownership">
  <klab:managed-by>kubelab</klab:managed-by>
</klab:ownership>
```

**Cross-check.** Compare the UUID returned directly by libvirt to both dumps. If the [managing user's state file](../05-state.md) exists, read just this entry.

```bash
virsh -c "$uri" net-uuid "$net"
jq -e --arg n "$net" '.resources.networks[$n].uuid' "$state"
```

A missing entry or stale recorded UUID can be recovered after independent validation. A read or JSON error requires investigation. Different current and saved UUIDs or an unmarked match must stop management. Never add a marker to claim an unknown resource. See [ownership fixtures](../../ansible/tests/virtualization/network/ownership_cases.yml) and [validation order](../07-network-validation.md#validation-order).

## Inspect interfaces and bridge membership

**Objective.** Establish which Linux device backs the network. Start with the lifecycle and XML checks above. List interfaces even when the network is absent.

```bash
ip -brief link show
ip -j -d addr show
ip -d link show type bridge
```

Find `ifname` and its link-layer `address`. A bridge must have `linkinfo.info_kind` equal to `bridge`. For an active target compare its MAC with the network XML MAC, ignoring case. The bridge name alone cannot establish association.

**Cross-check.** If the interface exists, inspect it directly and list its ports.

```bash
ip -d link show dev "$br"
bridge link show master "$br"
ip -brief link show master "$br"
```

Port names and `master` identify attached interfaces. A bridge without guest ports can have no carrier. Link state alone cannot establish libvirt activity or absence of dependencies. Kubelab rejects a missing or mismatched active bridge and an occupied bridge name when the target is inactive or absent. Never remove a conflicting interface to force validation. See [bridge cases](../../ansible/tests/virtualization/network/bridge_cases.yml).

## Check IPv4 addresses and routes

**Objective.** Find overlapping networks before creation and verify the gateway after activation. Use the configured prefix and the bridge association established above.

```bash
ip -4 addr show
ip -4 route show table all
ip -j -4 route show table all
```

Read each `inet` address and prefix, including secondary addresses. Compare every connected network and route destination against the desired subnet in both directions. For example, a route for `172.22.0.10/32` lies inside `172.22.0.0/24`. A route for `172.22.0.0/16` contains it. Both merit investigation even on a down link.

**Cross-check on an active target.**

```bash
ip -4 addr show dev "$br"
ip -4 route show table main dev "$br"
ip -4 route show table local dev "$br"
```

Expect the configured gateway and prefix, here `172.22.0.1/24`. Compare the connected subnet, local gateway and broadcast destinations with the [exact route exemptions](../07-network-validation.md#route-exemptions). `dev` identifies the interface, `proto` the route origin, `src` the preferred source and `scope` the route's reach. In JSON inspect `protocol` and `prefsrc`. A forwarding gateway or multipath entry disqualifies an exemption.

Kubelab rejects overlapping nonexempt routes and addresses. A default route alone does not conflict. Filtered views cannot rule out conflicts in other tables or interfaces. See [subnet cases](../../ansible/tests/virtualization/network/subnet_cases.yml) and [filter tests](../../ansible/tests/virtualization/network/test_network_filters.py).

## Compare reservations and leases

**Objective.** Separate configured reservations from issued leases. Use a persistent target and the [VM declarations](../03-configuration.md#network-and-reservation-inputs). With `xmllint` installed, extract DHCP from both views. Otherwise inspect the full dumps above.

```bash
set -o pipefail
virsh -c "$uri" net-dumpxml "$net" | xmllint --xpath '/network/ip/dhcp' -
virsh -c "$uri" net-dumpxml "$net" --inactive | xmllint --xpath '/network/ip/dhcp' -
```

Compare range `start` and `end` and every host's `mac`, `name` and `ip`. Match by lowercased MAC, independent of order. Expect one reservation per declared VM. A changed range is unsupported. Valid reservation differences may be [reconciled](../08-network-provisioning.md#reservation-planning).

**Cross-check.** On an active target inspect leases and list running domains.

```bash
virsh -c "$uri" net-dhcp-leases "$net"
virsh -c "$uri" list --name
```

Lease expiry, MAC, IP and hostname describe issued leases. An empty list cannot verify a reservation or prove a guest is disconnected. Outstanding leases block reservation changes on active networks. Check [guest attachments](network-drift-recovery.md#safety-gate) separately. Neither XML nor leases prove guest connectivity. See [configuration cases](../../ansible/tests/virtualization/network/configuration_cases.yml).

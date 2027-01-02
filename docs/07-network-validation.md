# Network discovery and validation

[Documentation](index.md) · [Desired network](03-configuration.md#network-and-reservation-inputs) · Next [network changes](08-network-provisioning.md)

The [Linux role](../ansible/roles/virtualization/tasks/linux.yml) runs discovery before network mutations and repeats it at verification points. The first pass allows reservation differences so they can be planned. It still checks ownership, host conflicts, persistence, structure and the dynamic range.

## Build independent views

[configuration_prepare.yml](../ansible/roles/virtualization/tasks/network/configuration_prepare.yml) produces two desired lists. `desired_dhcp_ranges` contains one start/end pair. Each entry in `desired_dhcp_hosts` maps VM `name`, `mac_addr` and `ip_addr` to `name`, lowercased `mac` and `ip`.

[discovery.yml](../ansible/roles/virtualization/tasks/network/discovery.yml) runs elevated `virsh` queries against `qemu:///system` and marks discovery commands unchanged. A query or parse error interrupts the sequence. Treating a failed listing as empty could cause a conflicting definition.

| Input                                                                     | Result                                                                                                              |
| ------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `net-list --all --name`                                                   | All names, including inactive networks, for ordinary `net-dumpxml`. Current XML reflects live settings when active. |
| Separate name lists for active, all persistent and all autostart networks | `libvirt_network_states` with independent membership lists.                                                         |
| `net-dumpxml <name> --inactive` for persistent names                      | Saved settings that can differ from a running definition.                                                           |
| `ip -j -d addr show`                                                      | Interface names, link kinds, hardware addresses and address records.                                                |
| `ip -j -4 route show table all`                                           | IPv4 routes across routing tables, including local and policy routes.                                               |

The two XML collections pass through `ansible.utils.from_xml`. [normalize.yml](../ansible/roles/virtualization/tasks/network/normalize.yml) resets its output on each call. Discovery saves the persistent result as `discovered_libvirt_persistent_networks` before rebuilding `discovered_libvirt_networks` from current XML. Linux command output is decoded from JSON.

## Normalized records

Each record carries name, UUID, bridge name and MAC, mode (default `isolated`), metadata, an ownership flag and a list of IP definitions. Missing bridge attributes become null. A single IP mapping becomes a one-element list. Missing IP definitions yield an empty list.

The [network filters](../ansible/roles/virtualization/filter_plugins/network.py) derive IPv4 subnets from the address and prefix, falling back to netmask. An omitted family means IPv4. They flatten single or repeated IPv4 DHCP ranges and hosts, retaining duplicates for validation. Missing host attributes remain null and MACs are lowercased. Missing required range keys or invalid subnet data can stop normalization even for another network. Conflict checks deduplicate candidates separately.

## Validation order

1. **[Ownership](../ansible/roles/virtualization/tasks/network/validate/ownership.yml)** selects the configured name independently in persistent and current records. Each match must have the exact parsed `klab:ownership` metadata with `@xmlns:klab` equal to `urn:kubelab:ownership` and `klab:managed-by` equal to `kubelab`. The [template](../ansible/roles/virtualization/templates/network/network.xml.j2) supplies this administrative marker. A matching [registry UUID](05-state.md#write-checkpoints) cannot substitute for it.
2. **[Bridge](../ansible/roles/virtualization/tasks/network/validate/bridge.yml)** rejects another definition using the requested bridge in either view. With no active target the host interface must be absent. Otherwise one active match and one interface must agree on name and nonempty MAC, ignoring MAC case. The interface kind must be `bridge`. This yields `verified_kubelab_bridge`.
3. **[Subnet](../ansible/roles/virtualization/tasks/network/validate/subnets.yml)** checks both directions of containment against other networks in both views, host IPv4 addresses and route destinations. Equality, a narrower route inside the lab and a wider network containing it all conflict. See [route exemptions](#route-exemptions).
4. **[Lifecycle](../ansible/roles/virtualization/tasks/network/validate/lifecycle.yml)** requires current matches to be persistent. Each saved match must have exactly one current counterpart with the same UUID. An inactive persistent definition is eligible for activation. A transient one fails.
5. **[Configuration](../ansible/roles/virtualization/tasks/network/validate/configuration.yml)** checks both views for matching mode and bridge, exactly one IP definition of family IPv4, the desired gateway and exactly the desired subnet. The range list must match exactly. Strict host validation compares lengths and differences in both directions, so ordering alone is harmless. Only this host comparison is disabled on initial discovery.

## Route exemptions

A verified bridge exempts only the exact gateway IPv4 address with its configured prefix. Other addresses still contribute conflict candidates. The filters skip routes without a destination and default routes (`default` or `0.0.0.0/0`). A down link alone grants no exemption.

For an additional exemption, the gateway must be present on the verified bridge. The route must use that device, kernel protocol and the gateway as preferred source, with no `gateway`, `nexthops` or `nhid` key. Only these combinations qualify.

| Destination       | Type      | Table | Scope |
| ----------------- | --------- | ----- | ----- |
| Desired subnet    | unicast   | main  | link  |
| Gateway address   | local     | local | host  |
| Broadcast address | broadcast | local | link  |

Omitted type and table default to unicast and main. For example, a static route to the desired subnet still conflicts even if its device is the verified bridge. Final [operational verification](08-network-provisioning.md#definition-and-lifecycle) also requires positive gateway verification.

## Tests

The [network runner](../ansible/tests/virtualization/network/test.yml) tests [normalization](../ansible/tests/virtualization/network/cases.yml) and separation of saved and current datasets. Cases cover [ownership](../ansible/tests/virtualization/network/ownership_cases.yml), [bridge association](../ansible/tests/virtualization/network/bridge_cases.yml), [overlap](../ansible/tests/virtualization/network/subnet_cases.yml), [lifecycle identity](../ansible/tests/virtualization/network/lifecycle_cases.yml) and [configuration drift](../ansible/tests/virtualization/network/configuration_cases.yml). [Python tests](../ansible/tests/virtualization/network/test_network_filters.py) vary missing fields, duplicates, gateway evidence and route attributes independently. See [testing](09-testing.md) for execution.

## Operator verification

[Inspect Linux and libvirt network data](operations/network-inspection.md) independently of the role.

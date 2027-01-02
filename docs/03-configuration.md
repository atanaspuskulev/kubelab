# Configuration loading and validation

[Documentation](index.md) · [Provisioning order](02-provisioning.md#execution-order) · Next [host checks](04-host.md)

[site.yml](../ansible/playbooks/site.yml) loads [config/kubelab.json](../config/kubelab.json) with `include_vars` under the variable `kubelab`. The path is relative to `playbook_dir` on the controller. An unreadable or unparsable file stops loading. The same declaration supplies the support policy and desired resources for either inventory alias.

## Validation sequence

[validate_config.yml](../ansible/playbooks/tasks/validate_config.yml) requires mappings at the root, `ansible` and `virtualization`. It validates the following sections before gathering host facts.

1. `ansible.supported_platforms` is a nonempty mapping keyed by system. Each system maps to at least one distribution. [Distribution validation](../ansible/playbooks/tasks/validate_distributions.yml) checks **every** distribution entry for a mapping with a nonblank string `min_version`. Keep versions quoted, as in `"24.04"`. Comparison with a real release happens [later](04-host.md).
2. [Network validation](../ansible/playbooks/tasks/validate_network.yml) checks the network and VM reservations together because they share an address space.
3. `virtualization.storage` must be a nonempty mapping. After platform verification, [validate_storage.yml](../ansible/playbooks/tasks/validate_storage.yml) requires a nonempty mapping for the detected system and dispatches to its validator. See [status](STATUS.md) for the implementation boundary.

## Network and reservation inputs

Paths below are relative to `virtualization`. Address checks use `ansible.utils` filters to derive the network and broadcast addresses and compare IPs numerically.

| Field                | Requirement                                            |
| -------------------- | ------------------------------------------------------ |
| `network.name`       | Nonblank string.                                       |
| `network.bridge`     | 1–15 ASCII letters, digits, underscores or hyphens.    |
| `network.mode`       | Only `nat` is supported.                               |
| `network.prefix`     | Integer from 1 through 30.                             |
| `network.gateway`    | Bare IPv4 string defining the subnet with the prefix.  |
| `network.dhcp.start` | First address in the dynamic pool, inclusive.          |
| `network.dhcp.end`   | Last address in the pool, equal to or above the start. |

Both DHCP endpoints must be bare IPv4 strings in the gateway subnet. The pool must exclude the gateway.

Each entry in the nonempty `virtual_machines` list must be a mapping with these fields.

| VM field   | Requirement                                                                     |
| ---------- | ------------------------------------------------------------------------------- |
| `name`     | Nonblank string.                                                                |
| `ip_addr`  | Bare IPv4 string in the subnet, outside the pool and distinct from the gateway. |
| `mac_addr` | Six colon-separated hexadecimal octets, unicast and nonzero.                    |

Network and broadcast addresses are excluded for gateway, pool endpoints and VMs. VM addresses and MACs must be unique, ignoring MAC case. VM name uniqueness here is case-sensitive. The [existing-network DHCP planner](08-network-provisioning.md#reservation-planning) applies stricter hostname checks. Use distinct XML-safe names because the [initial XML template](../ansible/roles/virtualization/templates/network/network.xml.j2) interpolates names directly.

For example, the checked-in gateway `172.22.0.1/24` puts the first VM at `172.22.0.10` outside the dynamic interval `172.22.0.100–172.22.0.200`. Moving it to `.100` would fail before any host conflict check. The VM role, sizing overrides and `vm_defaults` describe future VM inputs. This validator checks reservation properties only.

## Failure and coverage

A failed assertion stops the play at the offending stage. Check [root cases](../ansible/tests/config/cases.yml), [platform mappings](../ansible/tests/config/platform_and_os_cases.yml), [distribution entries](../ansible/tests/config/linux_distributions_cases.yml) and [network cases](../ansible/tests/config/network_cases.yml) for examples. The [runner](../ansible/tests/config/tasks/run_case.yml) injects fixture mappings directly, bypassing file loading. See [test selection](09-testing.md#selecting-configuration-cases).

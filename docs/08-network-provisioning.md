# Network reconciliation and lifecycle

[Documentation](index.md) · Prerequisite [network validation](07-network-validation.md) · [Testing](09-testing.md)

After the initial checks, the [Linux role](../ansible/roles/virtualization/tasks/linux.yml) chooses a path using the current matches. It never uses the presence of a state entry to decide whether to create a network.

```mermaid
flowchart TD
    A[Validated discovery] --> B{Definition exists?}
    B -->|No| C[Render XML and define]
    B -->|Yes| D[Plan current and persistent reservations]
    D --> E{Changes?}
    E -->|Yes| F[Check attachments and applicable leases]
    F --> G[Update config then live if active]
    G --> H[Strict rediscovery]
    H --> I[Rediscover and verify definition]
    E -->|No| I
    C --> I
    I --> J[Persist verified UUID]
    J --> K[Start and enable autostart as needed]
    K --> L[Rediscover and verify operation]
```

## Reservation planning

[reconcile_dhcp.yml](../ansible/roles/virtualization/tasks/network/reconcile_dhcp.yml) calls `plan_dhcp_host_changes` in [network.py](../ansible/roles/virtualization/filter_plugins/network.py) separately for current and persistent hosts against the [same desired list](07-network-validation.md#build-independent-views). Both plans are computed before issuing updates.

Both inputs must have unique, valid nonzero unicast MACs, unique IPv4 addresses and unique names. The planner rejects empty names, surrounding whitespace and names empty after stripping trailing dots. Name indexes ignore case and trailing dots for collision checks. Records retain the original name for comparison.

| MAC after lowercasing               | Operation | Payload                                    |
| ----------------------------------- | --------- | ------------------------------------------ |
| Only in actual                      | Delete    | Existing record                            |
| Present in both with changed fields | Modify    | Desired record                             |
| Only in desired                     | Add       | Desired record                             |
| Identical record                    | None      | Order and MAC case alone require no update |

A new or modified record may reuse the IP or name of a deleted MAC. It cannot take either from another MAC retained in the desired set, even if that MAC is moving. This rejects swaps and dependent moves before any command runs.

## Safety checks and update order

Empty plans skip the attachment, lease and update tasks. Otherwise the role runs elevated commands on the system libvirt connection.

1. List running domains with `virsh list --name` and inspect each with `domiflist`. With `LC_ALL=C`, strip expected headings, separators and blank lines. Each remaining row must have five fields. A network source matching the desired network or a bridge source matching the desired bridge stops reconciliation.
2. For an active network, inspect `net-dhcp-leases` in the same locale. Any remaining entry after header and separator filtering blocks updates. The check covers the entire network.
3. Execute `net-update` on `ip-dhcp-host` with an escaped host XML argument. Apply persistent `--config` operations first, then current `--live` operations only when active. Each scope runs `delete`, `modify`, then `add-last`. An inactive network will use the saved definition on start.
4. After changes, rediscover with strict range and host comparisons. No restart is requested. A failed operation may leave the saved and live views different. Inspect both before retrying and let discovery recompute the plans.

## Definition and lifecycle

[provision.yml](../ansible/roles/virtualization/tasks/network/provision.yml) runs for both paths. Only a missing network enters the elevated definition block. It creates a temporary file, renders the [network template](../ansible/roles/virtualization/templates/network/network.xml.j2) at mode `0600` with ownership metadata, forwarding, bridge, gateway, range and reservations, then calls `net-define`. Its `always` section removes the file when a path was obtained.

The role repeats [discovery](07-network-validation.md#validation-order) even for an unchanged network. It requires one current and one persistent match and a nonempty string UUID on the persistent record. A changed recorded UUID is reported. The role merges the verified identity into [state](05-state.md#write-checkpoints) before starting the network. This also handles a missing record or a fresh UUID after recreation.

The role calls `net-start` only if inactive and `net-autostart` only if absent from the autostart list. Final discovery must show one match in each view, active, persistent and autostart membership, a verified bridge and the configured gateway. A conforming run still performs reads and the state copy check. No structural redefinition, automatic deletion or rollback follows a failed assertion.

## Evidence and limits

[Planner unit tests](../ansible/tests/virtualization/network/test_network_filters.py) cover mixed changes, reordering, invalid identities, reuse after deletion and rejected swaps. [Validation fixtures](../ansible/tests/virtualization/network/test.yml) exercise normalization and validation with synthetic inputs. They do not execute the update commands or the final operational assertion in `provision.yml`. The [lab record](01-architecture.md#verified-behavior-in-the-lab) reports creation, repeat runs, recovery and DHCP repairs. These fixtures do not test parsing real guest attachments or leases, command interruption or guest connectivity. The next role step is [unfinished storage work](STATUS.md).

## Operator verification

[Inspect the baseline](operations/network-inspection.md) before [testing drift, recreation and idempotency](operations/network-drift-recovery.md).

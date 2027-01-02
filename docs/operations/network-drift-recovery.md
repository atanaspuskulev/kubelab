# Controlled network drift and recovery

[Documentation](../index.md) · [Read-only inspection](network-inspection.md) · [Reconciliation workflow](../08-network-provisioning.md)

These are proposed operator exercises for a disposable Linux lab. The [historical summary](../01-architecture.md#verified-behavior-in-the-lab) identifies previously reported results. Expected outcomes below are acceptance criteria. No command output is implied.

## Safety gate

**Required before each experiment.** Obtain explicit authorization for the selected target, changes and recovery steps. Deletion requires separate approval. Use an isolated, idle host with console access independent of the test bridge. Keep other administrators and automation out of the test window. Never run these sections as a script.

1. Complete [read-only inspection](network-inspection.md#establish-the-target) on the managed host. Keep its Bash variables. Require a known lab-owned, active, persistent, autostart network with both markers, matching UUIDs, verified bridge and gateway, matching DHCP data and a valid state entry. Check the original creation record or operator inventory as well. Stop on any uncertainty.
2. Check running and stopped guests, pending definitions, ports, leases and other consumers. Inspect each listed domain by substituting its actual name. Use `--inactive` for persistent domains. Check current interfaces for running guests too.

**Read-only on the host**

```bash
virsh -c "$uri" list --all
virsh -c "$uri" domiflist '<domain>'
virsh -c "$uri" domiflist '<persistent-domain>' --inactive
virsh -c "$uri" net-dhcp-leases "$net"
bridge link show master "$br"
ip -4 route show table all
```

Stop if a domain's type/source refers to `network` and `$net` or `bridge` and `$br`, if leases or unexplained ports exist, or if management traffic depends on the network. These checks cannot identify every external consumer. The play's [update safeguards](../08-network-provisioning.md#safety-checks-and-update-order) do not protect manual commands.

3. **Write private backup files only.** As the managing user, take a fresh snapshot for each exercise. Check every exit status. Keep the directory private and available until verification finishes.

```bash
umask 077
backup=$(mktemp -d)
```

Continue only if creation succeeded and `$backup` names the new private directory.

```bash
virsh -c "$uri" net-dumpxml "$net" > "$backup/current.xml"
virsh -c "$uri" net-dumpxml "$net" --inactive > "$backup/saved.xml"
virsh -c "$uri" net-uuid "$net" > "$backup/uuid"
cp -p -- "$state" "$backup/state.json"
jq -e --arg n "$net" '.resources.networks[$n].uuid' "$backup/state.json"
```

Inspect the backups and compare the UUID with both XML files. Use an authorized libvirt account for changes. Keep state operations under the managing account.

## Run and verify

**Mutating on the controller.** When a scenario calls for a provisioning run, use this command from `ansible/` after [SSH setup](../02-provisioning.md#remote-ssh-setup). Confirm only the intended alias. This executes the entire play, including package and state tasks. There is no network-only guarantee.

```bash
ansible-playbook playbooks/site.yml -e target_host=lab_server
```

**Read-only on the managed host.** After every run, check the recap and repeat the following independently, including after an expected failure. Use the same host shell and Bash process substitution.

```bash
virsh -c "$uri" net-info "$net"
virsh -c "$uri" net-uuid "$net"
jq -e --arg n "$net" '.resources.networks[$n].uuid' "$state"
diff -u "$backup/current.xml" <(virsh -c "$uri" net-dumpxml "$net")
diff -u "$backup/saved.xml" <(virsh -c "$uri" net-dumpxml "$net" --inactive)
ip -4 addr show dev "$br"
```

Check each dump directly if a comparison fails. A `diff` exit status of 1 reports differences, greater than 1 indicates an error. Review generated fields and reservation order separately from semantic changes. Repeat [bridge and route inspection](network-inspection.md#inspect-interfaces-and-bridge-membership). Stop on unexpected differences. Never blindly replay a backup over newer changes.

## Repair autostart

**Objective and prerequisites.** Isolate lifecycle drift on the verified active lab network. Avoid host or service restarts during this exercise.

**Mutating on the host**, followed by a read-only check.

```bash
virsh -c "$uri" net-autostart "$net" --disable
virsh -c "$uri" net-info "$net"
```

Only autostart should be disabled. [Run and verify](#run-and-verify). Expect Kubelab to enable autostart without replacing the definition. Confirm membership independently with `virsh -c "$uri" net-list --all --autostart --name` and compare the UUID with `cat "$backup/uuid"`. If provisioning cannot complete, the authorized manual reversal is `virsh -c "$uri" net-autostart "$net"` after rechecking identity. [Lifecycle fixtures](../../ansible/tests/virtualization/network/lifecycle_cases.yml) cover identity constraints, not the live command.

## Repair a missing reservation

**Objective and prerequisites.** Test saved-only drift. Use this example only if the exact host below appears once in both XML views and is still desired. Recheck the [safety gate](#safety-gate).

**Mutating on the host**

```bash
reservation='<host mac="52:54:00:00:00:10" name="control-plane-1" ip="172.22.0.10"/>'
virsh -c "$uri" net-update "$net" delete ip-dhcp-host "$reservation" --config
```

**Read-only verification.** [Compare DHCP XML](network-inspection.md#compare-reservations-and-leases) before running Ansible. Only the saved view should lack that MAC. Do not restart the network. [Run and verify](#run-and-verify). Expect a saved `add-last` and no live reservation change. Require one matching MAC, IP and name in each view, unchanged range and UUID. A different host order is acceptable.

If recovery stops, check both views and dependencies again. Only if the saved record alone is still missing and its fields are free, the **mutating reversal** is `virsh -c "$uri" net-update "$net" add-last ip-dhcp-host "$reservation" --config`. Reinspect both views. See [planner tests](../../ansible/tests/virtualization/network/test_network_filters.py).

## Reject a missing DHCP range

**Objective and prerequisites.** Verify that unsupported range drift stops provisioning. Require the exact single range below in both views, with static reservations present. Keep the network running throughout. Have approval to restore the saved range manually.

**Mutating on the host**

```bash
pool='<range start="172.22.0.100" end="172.22.0.200"/>'
virsh -c "$uri" net-update "$net" delete ip-dhcp-range "$pool" --config
```

[Inspect both dumps](network-inspection.md#compare-reservations-and-leases). Proceed only if the saved range alone disappeared. If libvirt refuses the edit, stop and record that the experiment did not reach Kubelab.

[Run and verify](#run-and-verify). Expect failure at `Validate existing Kubelab DHCP ranges` on the saved view. An unrelated failure does not demonstrate rejection. The live range should remain present and Kubelab should leave the saved drift untouched. See the [missing-range fixture](../../ansible/tests/virtualization/network/configuration_cases.yml).

**Mutating restoration on the host.** Reconfirm ownership, unchanged UUID and absence of the saved range before adding it back.

```bash
virsh -c "$uri" net-update "$net" add-last ip-dhcp-range "$pool" --config
```

Repeat both dumps and the provisioning check. Require the original range in both views and a successful run. If restoration fails, keep the network isolated and avoid restarting it with the incomplete definition.

## Recover a missing state entry

**Objective and prerequisites.** Recover one verified network record while preserving packages and all other state. Require `jq`, a regular user-owned state file, the private backup and exclusive access. Skip this test if file ownership, permissions or other writers are uncertain.

**Mutating local state on the managed host.** This removes only the selected entry. Review the proposed difference before replacing the file.

```bash
candidate=$(mktemp "$state.XXXXXX") &&
  jq -e --arg n "$net" 'del(.resources.networks[$n])' "$backup/state.json" > "$candidate"
diff -u <(jq -S . "$backup/state.json") <(jq -S . "$candidate")
```

Continue only after successful JSON processing and a diff showing exactly the intended removal.

```bash
cmp "$state" "$backup/state.json" && mv -- "$candidate" "$state"
```

**Read-only verification.** Confirm the key is absent with `jq --arg n "$net" '.resources.networks | has($n)' "$state"`. Expect false. [Run and verify](#run-and-verify). Expect the existing UUID to return without network recreation.

```bash
diff -u <(jq -S . "$backup/state.json") <(jq -S . "$state")
stat -c '%a %U' "$state"
```

Expect equal JSON, mode `600` and the managing user. If recovery fails, preserve both versions and inspect any intervening package writes before restoring anything. Never discard the entire registry. See [state checkpoints](../05-state.md#write-checkpoints), [loader cases](../../ansible/tests/state/cases.yml) and [ownership cases](../../ansible/tests/virtualization/network/ownership_cases.yml).

## Recreate a deleted network

**Destructive, separate approval required.** Test replacement of a disposable definition with a stale registry UUID. Require the complete [safety gate](#safety-gate), verified recovery access and explicit permission to stop and delete this specific network. A backup cannot preserve active connections. Leave the state entry intact.

**Mutating on the host.** Stop the active network. This interrupts connectivity.

```bash
virsh -c "$uri" net-destroy "$net"
virsh -c "$uri" net-info "$net"
```

Require inactive, persistent and the original UUID. To abandon the exercise here, after checking conflicts use the **mutating** `virsh -c "$uri" net-start "$net"` and verify the baseline.

**Delete the saved definition** only after rechecking the inactive XML, marker, UUID and dependencies. Undefining an active network would leave a transient network.

```bash
virsh -c "$uri" net-undefine "$net"
```

**Read-only verification before recreation**

```bash
virsh -c "$uri" net-list --all
ip -brief link show
ip -4 route show table all
cat "$backup/uuid"
jq -e --arg n "$net" '.resources.networks[$n].uuid' "$state"
```

Confirm the definition and bridge are absent and state still records the old UUID. Stop on any remaining conflict. [Run and verify](#run-and-verify). Expect a new libvirt UUID, matching current and saved identities, a refreshed registry entry, both markers, correct reservations, active persistence and autostart. The bridge MAC may change. Repeat [full inspection](network-inspection.md) against the desired configuration.

If creation fails, inspect whether a new definition already exists before retrying. Do not overwrite it or restore the stale UUID. Resolve the specific conflict or failure first. See [definition and lifecycle](../08-network-provisioning.md#definition-and-lifecycle) and [bridge fixtures](../../ansible/tests/virtualization/network/bridge_cases.yml).

## Verify idempotency

**Objective and prerequisites.** After a successful, independently verified run, take a fresh [baseline](#safety-gate). Keep the inventory, configuration, packages and host unchanged.

**Potentially mutating.** Repeat the [same provisioning command](#run-and-verify) with confirmation. Expect zero changed, failed and unreachable tasks on a converged host. Investigate any changed task by name, including non-network changes.

**Read-only cross-check.** Repeat the [post-run comparisons](#run-and-verify) and check the files directly.

```bash
cmp "$backup/state.json" "$state"
diff -u "$backup/uuid" <(virsh -c "$uri" net-uuid "$net")
virsh -c "$uri" net-list --all
```

Require stable identity, state content, lifecycle, bridge, routes and equivalent DHCP sets. A clean recap alone cannot establish those properties or guest connectivity. [Local fixtures](../09-testing.md) do not perform this repeat-run experiment.

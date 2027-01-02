# Ownership state on the managed host

[Documentation](index.md) · [Ownership model](01-architecture.md#ownership-registry) · Next [package discovery](06-packages.md)

The registry retains evidence across runs. Desired settings come from [configuration](03-configuration.md) and current resource properties come from discovery. Changing the managing account can select a different registry on the same host.

## Open the registry

1. Before [confirmation](02-provisioning.md#confirmation), [resolve_paths.yml](../ansible/playbooks/tasks/resolve_paths.yml) dispatches to [Linux paths](../ansible/playbooks/tasks/paths/linux.yml). Starting from the unprivileged host fact `user_dir`, it sets `kubelab_config_dir`, `kubelab_state_dir` and `kubelab_state_file`. The resulting file is `~/.config/kubelab/state/current.json` on the target.
2. After confirmation, [initialize_state.yml](../ansible/playbooks/tasks/initialize_state.yml) selects [Linux initialization](../ansible/playbooks/tasks/state/linux.yml). It ensures the Kubelab and state directories have mode `0700`. A copy with `force: false` seeds a missing file with `{"resources": {}}`. A separate file task enforces `0600` even for an existing file.
3. [load_state.yml](../ansible/playbooks/tasks/load_state.yml) uses `slurp`, decodes the base64 payload and parses JSON into `kubelab_state`. The root and its required `resources` property must be mappings. Initialization, reading and persistence all run without escalation.

An unreadable file, invalid JSON or a failed assertion stops provisioning before the role. Initialization preserves existing content, including malformed content. Inspect the file as the managing user before retrying. The loader does not validate nested resource schemas or require `schema_version`, despite the latter appearing in its error text.

## Write checkpoints

Both writers recursively merge into the loaded mapping, preserving unrelated entries. [persist_state.yml](../ansible/playbooks/tasks/persist_state.yml) copies the entire pretty-printed JSON document with a trailing newline and mode `0600`. Identical content and permissions require no change.

| Resource path                    | Value                    | Write checkpoint              |
| -------------------------------- | ------------------------ | ----------------------------- |
| `resources.packages`             | Sorted package names     | After an installation attempt |
| `resources.networks.<name>.uuid` | Verified persistent UUID | Before network activation     |

[Package comparison](06-packages.md) cannot establish ownership from presence alone. [Network provisioning](08-network-provisioning.md#definition-and-lifecycle) can restore a missing or stale entry after independent verification. A stored UUID cannot authorize adoption.

A failed write may follow a successful host change. There is no cross-run lock or rollback. Avoid concurrent runs and inspect actual resources before retrying. No writer prunes unrelated or stale records as part of this flow.

## Tests

[State cases](../ansible/tests/state/cases.yml) exercise empty and populated resources, invalid root and resource types, missing resources and malformed JSON. The [runner](../ansible/tests/state/tasks/run_case.yml) loads temporary files and removes them in cleanup. It does not test initialization permissions, recursive merges or write failures. See [testing](09-testing.md).

## Operator verification

[Recover a missing network entry](operations/network-drift-recovery.md#recover-a-missing-state-entry) in a disposable lab.

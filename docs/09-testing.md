# Testing architecture and execution

[Documentation](index.md) · [Architecture and test strategy](01-architecture.md#11-validation-and-testing-architecture)

## Local regression suites

Run from `ansible/` so [ansible.cfg](../ansible/ansible.cfg) exposes the role filters. The Python suite uses standard-library `unittest`. For the playbooks, use an Ansible environment with the `ansible.utils` collection and its IP filter dependency `netaddr`. Linux device fixtures depend on local filesystem paths. The state suite writes temporary files and removes them in cleanup.

```bash
python3 -m unittest discover -s tests/virtualization/network -p 'test_*.py' -v
ansible-playbook tests/config/test.yml
ansible-playbook tests/virtualization/linux/test.yml
ansible-playbook tests/state/test.yml
ansible-playbook tests/provisioning/test.yml
ansible-playbook tests/virtualization/network/test.yml
ansible-playbook tests/virtualization/storage/test.yml
```

These playbooks use localhost fixtures with automatic fact gathering disabled. They require no provisioning confirmation. Run the affected suite during development and the broader set before accepting a change across task boundaries.

| Entry point            | What a pass establishes                                                                                                        |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| [Python network tests] | Individual filters handle valid, malformed and ambiguous inputs, including [DHCP transitions]. Related variants use `subTest`. |
| [Configuration]        | Fixture declarations pass or fail the [configuration tasks] as expected.                                                       |
| [Linux]                | [Device validation] distinguishes character devices from unsuitable paths.                                                     |
| [State]                | The [loader] accepts or rejects fixture file contents.                                                                         |
| [Provisioning]         | The shared [package difference] produces expected lists.                                                                       |
| [Network]              | [Normalization and safety checks] handle synthetic XML-derived mappings and host facts.                                        |
| [Storage]              | Normalization fixtures cover the [partial implementation].                                                                     |

## Selecting configuration cases

The [configuration playbook](../ansible/tests/config/test.yml) accepts `test_domain` values `config`, `distributions`, `platform`, `network` and `storage`. Without a domain it combines all case lists. Optional `test_name` further filters by exact fixture name. An unknown domain, unsupported mode or empty selection fails explicitly.

```bash
ansible-playbook tests/config/test.yml -e test_domain=network
ansible-playbook tests/config/test.yml -e '{"test_name":"Missing network configuration"}'
ansible-playbook tests/config/test.yml -e test_domain=storage -e test_mode=isolated
```

The [case runner](../ansible/tests/config/tasks/run_case.yml) defaults to `integration`. It runs the shared validator and, for cases carrying `target_system`, the target storage validator with a synthetic system fact. In `isolated` mode only those cases skip the shared validator. Other cases still use it. Rerun the default chain after targeted checks. Integration here refers to the validation chain within the fixture harness.

## Reading failures

Check the process exit status and final recap. Expected negative cases can print errors and increment `rescued`. Require zero unexpected failures and unreachable hosts. The `ok` count measures tasks, and temporary state files can increment `changed`.

The configuration, state and Linux runners compare the observed outcome and failing task with the fixture expectation. Network validation runners also inspect assertion evidence. For example, the [ownership runner](../ansible/tests/virtualization/network/tasks/run_ownership_case.yml) looks inside loop results for a failed assertion that evaluated to false. An unrelated templating error should not satisfy that check. When a case fails, inspect the first unexpected task and its inputs before changing expectations.

## Host verification boundary

The local suites do not run [site.yml](../ansible/playbooks/site.yml). Even the separate [storage discovery play](../ansible/tests/virtualization/storage/discovery.yml) contacts a real target and is outside this list. Keep real-host work separately authorized.

See [reported lab results](01-architecture.md#verified-behavior-in-the-lab) and [remaining gaps](STATUS.md). The [inspection guide](operations/network-inspection.md) and [controlled experiments](operations/network-drift-recovery.md) describe procedures. They do not record completed runs.

[Python network tests]: ../ansible/tests/virtualization/network/test_network_filters.py
[DHCP transitions]: 08-network-provisioning.md#reservation-planning
[Configuration]: ../ansible/tests/config/test.yml
[configuration tasks]: 03-configuration.md
[Linux]: ../ansible/tests/virtualization/linux/test.yml
[Device validation]: 04-host.md#test-boundary
[State]: ../ansible/tests/state/test.yml
[loader]: 05-state.md#tests
[Provisioning]: ../ansible/tests/provisioning/test.yml
[package difference]: 06-packages.md#tests
[Network]: ../ansible/tests/virtualization/network/test.yml
[Normalization and safety checks]: 07-network-validation.md#tests
[Storage]: ../ansible/tests/virtualization/storage/test.yml
[partial implementation]: STATUS.md

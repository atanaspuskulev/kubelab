# TASK-04 — Configuration Schema and Validation

## Objective

Define and validate the TOML input needed for reproducible Ubuntu VM provisioning with VirtualBox. Address the configuration portion of R03 in [the infrastructure requirements](../../planning/REQUIREMENTS.md) and follow [the active architecture](../../planning/ARCHITECTURE.md).

## Scope

- Use Python 3.11+ and standard-library `tomllib`. Provide a typed configuration and a read-only loader that future provisioning can call before any mutation.
- Describe the inputs needed for explicit node names and CPU, memory and disk allocations, an architecture-specific Ubuntu Server 24.04 LTS image reference and expected SHA-256 digest, a VM storage directory, private networking, an SSH public key path, and the required lifecycle settings. Use configurable values and document required fields and any defaults.
- Keep the network inputs limited to the architecture's NAT plus private host-only candidate. Validate the configured IPv4 subnet and any explicit host and node addresses for membership, uniqueness and reserved addresses. Leave live host network conflicts and VirtualBox restrictions to provisioning preflight.
- Validate TOML syntax, required and unknown fields, types and positive resource sizes, unique node identities, image metadata, paths, public-key inputs and lifecycle values. Report the field and the corrective action for each failure. Document relative path resolution so loading a configuration is independent of the working directory.
- Supply one portable example for a single VM and concise documentation of the schema. Use example values rather than personal paths, credentials or host-specific settings.

## Acceptance criteria

1. A valid example loads into a typed configuration with the documented values. Relative paths resolve consistently from the configuration file.
2. Tests cover malformed TOML, missing and unknown fields, incorrect types, invalid resource values, duplicate names or addresses, invalid subnets and addresses, invalid image digests, and invalid SSH public-key or lifecycle input. Errors identify the affected field.
3. Loading and validation perform no host mutations, make no network requests, and invoke no provisioning commands. The schema accepts public-key input only.
4. Document how callers use the loader before provisioning and which checks remain for live preflight, including host capacity, network overlap, image artifact verification and resource ownership.

## Out of scope

VM creation and lifecycle execution, image download or import, cloud-init rendering, inventory generation, and host networking or storage changes. No provider abstraction, guest software installation, or access to the dedicated host.

## Handoff

Pending project-owner approval. Once approved, implement this assignment only, run the focused tests and complete regression suite, then submit it for review with the verification results and remaining live checks.

## Verification for review

Implementation and internal verification were complete when the task entered review.

- Criterion 1: the example loaded into frozen typed objects, including IPv4 types. Tests confirmed path resolution from a different working directory and multiple-node configuration. The native Python CLI also validated a copy of the example with a temporary OpenSSH public key.
- Criterion 2: tests covered TOML, schema and types, resource allocations, duplicate names and addresses, invalid network inputs, SHA-256 metadata, paths, lifecycle and the OpenSSH key format. The CLI smoke test returned status 1 and identified `nodes[0].cpus` when the example CPU count was changed to zero.
- Criterion 3: the isolated read-only test blocked command execution and network access and checked that the fixture directory was unchanged. Loading reads local configuration and public-key data only. No VBoxManage invocation, VM provisioning, download or host configuration change was performed.
- Criterion 4: `docs/configuration.md` describes the loader, validation command, field meanings, and checks left to provisioning preflight. The example uses an illustrative checksum that must be replaced with the expected checksum for the selected image.
- Independent testing contributed 11 focused tests. Independent architecture and correctness review identified malformed-path error handling and public subnet acceptance gaps. Both were corrected and covered with regression cases. Agent model and reasoning details were not exposed in the review results.
- On the workspace with Python 3.14.8, all 11 focused tests and all 61 regression tests passed. Bash syntax validation, ShellCheck and `git diff --check` passed.

## Project-owner acceptance

From the checkout root, run the regression suite and exercise the CLI with temporary files. The digest in this smoke test is the illustrative example value. The validator checks its shape and does not read an image.

```bash
python3 -B -m unittest discover -s tests -v
(
    set -eu
    acceptance_dir=$(mktemp -d)
    trap 'rm -rf -- "$acceptance_dir"' EXIT
    cp examples/single-vm.toml "$acceptance_dir/kubelab.toml"
    ssh-keygen -q -t ed25519 -N '' -C '' -f "$acceptance_dir/lab"
    python3 -B -m kubelab.config "$acceptance_dir/kubelab.toml"
    sed 's/cpus = 2/cpus = 0/' "$acceptance_dir/kubelab.toml" > "$acceptance_dir/invalid.toml"
    status=0
    python3 -B -m kubelab.config "$acceptance_dir/invalid.toml" || status=$?
    test "$status" -eq 1
)
```

Expect 61 passing tests, `Configuration valid for 1 VM(s).` for the first CLI invocation, and a field error on stderr for `nodes[0].cpus` with exit status 1 for the second. A different status or a missing field diagnostic warrants review.

### Results — 2026-12-06

The project owner accepted TASK-04 after physical validation. All 61 regression tests passed, the valid single-VM configuration was accepted, and the invalid CPU configuration was rejected with the expected `nodes[0].cpus` diagnostic and exit status 1. The owner reviewed and approved the TOML structure.

Execution on Python 3.11 remains unverified. These checks cover configuration validation. Live host capacity, network overlap, image authenticity, resource ownership, VirtualBox compatibility and actual VM operation remain separate verification work.

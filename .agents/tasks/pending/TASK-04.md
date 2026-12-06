# TASK-04 — Configuration Schema and Validation

## Objective

Define and validate the TOML input needed for reproducible Ubuntu VM provisioning with VirtualBox. Address the configuration portion of R03 in [the infrastructure requirements](../../../docs/REQUIREMENTS.md) and follow [the active architecture](../../../docs/ARCHITECTURE.md).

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

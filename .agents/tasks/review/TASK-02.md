# Task 02 — Host Discovery and Compatibility Checks

## Objective

Implement a reusable, read-only host discovery and diagnostic component that becomes part of the Kubelab bootstrap workflow. Prioritize Ubuntu AMD64 on the current development laptop while keeping platform-specific extensions straightforward. Do not execute provisioning or install dependencies in this task.

## Scope

The implementation must discover and report:

- Operating system and distribution.
- Distribution version and native package manager.
- CPU architecture and processor information.
- Native, virtualized, containerized and WSL environments where applicable.
- Hardware virtualization capabilities and visibility.
- CPU count, memory and available storage.
- Kernel version and relevant virtualization/kernel modules.
- Secure Boot status where applicable.
- Administrative privilege availability.
- Installed dependency state.
- Package-manager availability of missing dependencies.
- Existing VirtualBox installation, version and operational status.
- Potential virtualization conflicts, including visible KVM/libvirt, other hypervisors and restricted environments.

Dependency results must represent independent properties rather than mutually exclusive states:

- installed status;
- installed version;
- package availability from existing local package metadata;
- candidate version;
- operational status;
- platform compatibility;
- diagnostic evidence;
- recommended next action.

Each property may be unknown or indeterminate when evidence is insufficient. An uninstalled dependency must not automatically be classified as non-operational or unsupported. Package availability must not be treated as proof of platform compatibility. Read-only package availability checks must use existing local metadata and must not refresh repositories.

The component must be usable by both the bootstrap and future provisioning commands. Discovery logic must not be duplicated between those components.

## Implementation requirements

- Use Python 3.11+ standard library where practical.
- Use explicit command argument lists, timeouts and captured output.
- Never use `shell=True`.
- Separate read-only discovery from future installation or provisioning side effects.
- Support a clear machine-readable result model internally and concise human-readable diagnostics.
- Provide both concise human-readable CLI output and machine-readable JSON suitable for future bootstrap integration and automated testing.
- Produce actionable messages identifying the failed check and the next safe action.
- Use platform adapters only where needed; do not introduce a provider abstraction.
- Treat Ubuntu AMD64 as the initial supported implementation target.
- Keep future Linux, macOS, Windows and WSL detection extensible without claiming support before validation.
- Do not hardcode a currently available VirtualBox version.
- Do not install packages, alter host configuration, modify modules, networking, firewall or storage, create VMs, or reboot.

Virtualization indicators are evidence, not definitive compatibility conclusions. Loaded KVM modules do not automatically establish an active conflict; missing or inaccessible `/dev/kvm` does not establish VirtualBox incompatibility; visible `vmx`/`svm` flags do not guarantee successful VirtualBox operation; and missing flags in restricted environments do not necessarily establish physical CPU limitations. Classify confirmed conflicts, potential conflicts and indeterminate conditions separately. Do not change modules or security controls.

The future native bootstrap must support hosts where Python is absent. Its intended sequence is: minimal native OS/package-manager/Python detection; ensure the required Python version is available; execute comprehensive Python discovery; determine dependency actions; install missing dependencies through the native bootstrap; repeat discovery. Only the comprehensive Python discovery component is implemented in this task. Do not duplicate comprehensive discovery logic in bootstrap scripts or provisioning components.

## Exit-code requirements

Define and document stable exit codes, including:

- success when discovery executes successfully, regardless of dependency readiness, with readiness represented in the report;
- a distinct unsupported-host result;
- a distinct operational-check failure result;
- invalid invocation or argument failure.

Document the relationship between discovery execution status, host compatibility, dependency readiness, warnings, confirmed blockers and unknown/indeterminate results. Missing VirtualBox is an expected initial condition and must be reported as a dependency state and actionable bootstrap prerequisite, not treated as discovery failure.

## Deliverables

- Reusable host discovery implementation used by the bootstrap workflow.
- CLI entry point or `doctor` command with human-readable output.
- Documented dependency-state model and exit codes.
- Documented relationship between discovery execution, compatibility, readiness, warnings, blockers and indeterminate results.
- Unit tests for parsing, classification, command construction, failure handling and platform-specific result interpretation using Python standard-library `unittest` unless an additional dependency is separately approved.
- Read-only integration tests that run only local inspection commands and do not require VirtualBox to be installed.
- Documentation covering Ubuntu AMD64 behavior, restricted environments, unsupported platforms, compatibility questions and examples of expected output.

## Testing requirements

Tests must cover:

- Ubuntu package metadata showing independent installed status/version, availability/candidate version and unknown operational/compatibility properties.
- Missing `VBoxManage` with an available package candidate, without refreshing package repositories.
- Present but non-operational VirtualBox without classifying it as unsupported.
- Operational VirtualBox result parsing using mocked command output.
- Visible `vmx`/`svm`, absent virtualization flags and inaccessible `/dev/kvm`.
- Native, VM, container, WSL and restricted-environment classification.
- Secure Boot present, absent and indeterminate states.
- KVM/libvirt and other potential conflict indicators.
- Insufficient privileges and command timeouts.
- Stable exit-code behavior.
- Read-only integration execution on the current development laptop.

Run the actual read-only discovery on the current development laptop where the execution environment permits it. Distinguish sandbox restrictions from physical-host limitations. Real VirtualBox functionality is deferred to later development-laptop implementation tasks; full infrastructure acceptance follows on the dedicated Kubelab laptop.

Do not claim physical VirtualBox compatibility from mocked or sandboxed tests. Physical validation remains a later acceptance activity on the dedicated Kubelab laptop.

## Acceptance criteria

1. A single discovery API supplies results to both the bootstrap and future provisioning code.
2. Ubuntu AMD64 discovery reports OS, version, architecture, package manager, kernel, CPU, memory, storage, privilege and environment facts.
3. Dependency output distinguishes installed, available, operational and unsupported states.
4. The current missing VirtualBox state is reported with independent installed, version, package-availability, candidate-version, operational, compatibility, evidence and next-action properties, without installing it or refreshing repositories.
5. Virtualization capability and relevant conflict indicators are reported without changing modules or host configuration.
6. Secure Boot is reported where detectable and indeterminate otherwise.
7. Human-readable diagnostics identify actionable failures and warnings.
8. Discovery execution status, host compatibility, dependency readiness, warnings, blockers and indeterminate results are distinct, documented and covered by tests.
9. Unit tests cover the required parsing and failure cases.
10. Read-only integration tests complete without package installation, VM creation, network/storage changes or reboot.
11. No current VirtualBox version is hardcoded.
12. The implementation is ready to be called by the later idempotent, dry-run-capable bootstrap.
13. Human-readable and JSON output are both concise, actionable and free of credentials or unnecessary personal information.

## Constraints and handoff

This task does not install VirtualBox or any other dependency, refresh package repositories, modify kernel modules/security/networking/firewall/storage configuration, create VMs, reboot, contact the dedicated laptop or execute TASK-03/provisioning work. Record actual environment evidence and leave unresolved VirtualBox host-support, Secure Boot, host-only networking and image/cloud-init questions for practical validation in later tasks.

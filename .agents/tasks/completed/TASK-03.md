# TASK-03 — Distribution-Aware Host Bootstrap and Dependency Installation

## Objective

Design and implement the first native host bootstrap workflow for Kubelab. Ubuntu AMD64 is the initial implementation and validation target, not the architectural boundary. The design must support straightforward addition of other distributions without rewriting common orchestration or duplicating comprehensive Python discovery logic.

TASK-03 depends on the reusable discovery API from TASK-02. Do not execute VM provisioning or TASK-04 work.

## Architecture and responsibilities

Separate these responsibilities:

1. **Bootstrap orchestration** — common sequencing, dry-run mode, explicit authorization, idempotency, structured errors and common post-install validation.
2. **Minimal native detection** — identify operating system, distribution, package manager and whether the required Python version is available before Python can run.
3. **Distribution handler selection** — use `/etc/os-release` and other appropriate evidence; never select a distribution solely because a package-manager executable exists.
4. **Package-manager operations** — isolate command construction, local metadata inspection, installation planning and execution for APT, DNF/YUM, Pacman and Zypper.
5. **Distribution-specific requirements** — define package names, repository/component requirements, version constraints and platform prerequisites per distribution; do not assume shared package managers imply shared requirements.
6. **Dependency installation planning** — produce a side-effect-free plan describing required actions, reasons, sources, authorization requirements and unknowns.
7. **Privileged installation** — apply an explicitly authorized plan using bounded argument-list commands and documented privilege behavior; dry-run must never invoke mutation.
8. **Common post-installation validation** — repeat TASK-02 discovery and verify installed, operational and compatibility properties without duplicating discovery logic.

Apply SOLID principles where appropriate, especially single responsibility, open/closed handler extension and dependency inversion around command execution and privilege boundaries. Avoid a monolithic script containing distribution-specific branches throughout common orchestration.

## Bootstrap sequence

The implementation must support hosts where Python is not installed:

1. Minimal native OS, distribution, package-manager and Python detection.
2. Ensure the required Python version is available.
3. Execute comprehensive Python host discovery from TASK-02.
4. Select the distribution handler and determine required dependency actions.
5. Show the plan and require explicit authorization for privileged installation.
6. Install missing dependencies through the native package-manager adapter.
7. Repeat discovery and report the resulting readiness state.

Only Ubuntu installation execution is in scope for the initial implementation. The workflow must remain capable of reporting other families as detected but unimplemented, without claiming support or creating unnecessary placeholder handlers.

## Distribution coverage

The design must account for these families:

| Family | Package manager | TASK-03 status |
|---|---|---|
| Debian and Ubuntu | APT | Implement Ubuntu first; Debian selection is test-covered but not a support claim until separately implemented and validated |
| Fedora, RHEL, Rocky Linux and AlmaLinux | DNF or YUM as applicable | Detectable and test-covered for selection; not implemented or supported by TASK-03 |
| Arch Linux | Pacman | Detectable and test-covered for selection; not implemented or supported by TASK-03 |
| openSUSE | Zypper | Detectable and test-covered for selection; not implemented or supported by TASK-03 |

Detection must use representative `/etc/os-release` evidence, including distribution ID, ID-like family, version and variant fields where relevant. A detected but unimplemented distribution must produce an actionable unsupported/unimplemented result.

## Minimal handler contract

Use a small protocol or equivalent contract, with concrete implementations only where needed:

```text
DistributionIdentity:
  id, id_like, name, version, version_codename, family

DistributionHandler:
  identity() -> DistributionIdentity
  package_manager() -> PackageManager
  dependency_requirements() -> sequence[Requirement]
  plan(discovery_report) -> InstallationPlan

PackageManager:
  inspect_local_metadata(requirement) -> PackageEvidence
  build_install_command(plan) -> argv
  execute_install(argv, privilege_policy, dry_run) -> OperationResult
```

The actual Python types may differ, but the contract must preserve dependency inversion: common orchestration depends on the contract, while APT and future adapters implement it. The plan and command-building methods must be testable without privileged execution.

## Ubuntu initial implementation

Implement and validate:

- Ubuntu identity detection from `/etc/os-release`.
- APT local metadata inspection without silently refreshing repositories.
- Ubuntu-specific package and repository/component requirements.
- Installation plan generation for Python and VirtualBox dependencies.
- Explicit dry-run output.
- Explicit authorization and privilege checks before mutation.
- Idempotent installation behavior.
- Common post-install validation through TASK-02.

Do not hardcode the currently observed VirtualBox version. Use trusted configured distribution sources and report candidate versions from package metadata.

## Safety constraints

- Do not install packages during design-only or dry-run paths.
- Do not refresh repositories implicitly during read-only discovery or plan generation.
- Do not automatically disable Secure Boot, unload KVM modules, change firewall/network/storage configuration or weaken security controls.
- Do not reboot automatically.
- Do not create VMs in TASK-03.
- Require explicit authorization for privileged installation.
- Use bounded commands, explicit exit-code handling and actionable failures.
- Preserve existing resources and fail closed on ambiguous ownership or unsupported platforms.
- Do not expose credentials or unnecessary personal information in output.

## Testing requirements

Use Python standard-library `unittest` unless an additional dependency is separately approved.

Tests must include:

- Representative `/etc/os-release` fixtures for Ubuntu, Debian, Fedora, RHEL, Rocky Linux, AlmaLinux, Arch Linux and openSUSE.
- Distribution family and handler-selection tests independent of package-manager executable presence.
- Unsupported distribution fixtures.
- Missing package-manager fixtures.
- Ubuntu package/repository requirement and plan tests.
- APT command construction and local metadata behavior.
- Dry-run, explicit authorization, privilege failure, timeout and non-zero exit handling.
- Idempotent already-installed dependency plans.
- Common post-install validation using mocked TASK-02 reports.
- No shell invocation and no implicit repository refresh in read-only paths.
- Actual read-only discovery and installation validation on Ubuntu only during implementation.

Mocked tests must not be presented as physical VirtualBox acceptance. Full infrastructure acceptance remains on the dedicated Kubelab laptop.

## Deliverables

- Revised modular bootstrap directory and Python orchestration implementation.
- Minimal native entry point sufficient to start on a host without Python.
- Ubuntu handler and APT package-manager adapter.
- Distribution identity and handler-selection module with safe unsupported results.
- Dependency installation plan and explicit privilege policy.
- Common post-install validation integration with TASK-02.
- Unit and approved read-only/integration tests.
- Documentation for architecture, supported/unsupported distributions, dry-run, authorization, recovery, troubleshooting and exact validation commands.

## Acceptance criteria

1. Common orchestration contains no distribution-specific package names or repository branches.
2. Distribution selection is based on `/etc/os-release` evidence and does not infer identity from executable presence.
3. Ubuntu AMD64 is implemented and validated with APT; no unvalidated distribution is claimed as supported.
4. Debian, Fedora, RHEL, Rocky Linux, AlmaLinux, Arch Linux and openSUSE fixtures select the correct family or safe unimplemented result without requiring placeholder handlers.
5. Missing package managers and unsupported distributions fail safely with actionable diagnostics.
6. Planning is side-effect-free and produces explicit dependency, source, privilege and next-action information.
7. Dry-run performs no installation or host mutation.
8. Privileged installation requires explicit authorization and has bounded, checked command execution.
9. Repeated bootstrap planning/install validation is idempotent for already-satisfied dependencies.
10. Post-install validation reuses TASK-02 rather than duplicating comprehensive discovery logic.
11. Secure Boot, KVM modules, firewall, networking, storage and reboot behavior are not weakened or changed automatically.
12. Unit and read-only integration tests pass, with actual Ubuntu installation validation recorded separately from sandbox evidence.
13. Exact owner validation commands, expected outputs, limitations and unverified cases are documented.

## Handoff

Do not execute TASK-03 until this assignment is approved. After implementation, report actual commands/results, changed files, decisions, risks and unverified acceptance criteria, then move this task to `review/`. Do not execute TASK-04 or create VMs as part of this task.

## Review evidence

- The project owner reported completed physical dry-run validation on the Ubuntu development laptop. Raw command output was not supplied, and the documentation follow-up did not repeat the physical dry run.
- During the documentation follow-up, `bash -n bootstrap/linux.sh` passed and `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q` passed 39 tests in the workspace.
- Physical installation and post-install verification remain pending. From the checkout root, the authorized installation command is `bash bootstrap/linux.sh --install`. Afterwards, `python3 -m kubelab.doctor` should report `dependency readiness: ready` and `operational=True` for VirtualBox. That checks the CLI. Kernel-driver and VM operation remain unverified by these commands.
- For the `--install` CLI update, Bash syntax validation, ShellCheck, both help commands, and all 28 TASK-03 tests passed. The full suite passed 40 of 41 tests directly. The existing `test_no_virtualization_flags_are_not_unsupported` uses real executable lookup with mocked command responses and failed when it saw this host's `VBoxManage`. All 41 passed when executable lookup was patched to hide `VBoxManage` in the test process.
- Regression correction: make executable lookup, architecture, and VirtualBox package absence explicit in the failing fixture. It now checks empty CPU virtualization flags, successful discovery, indeterminate host compatibility, and dependency readiness separately. An independent reviewer confirmed the fixture diagnosis and ran the suite. All 41 tests passed after the final fixture assertions, alongside Bash syntax validation and ShellCheck.
- Coverage audit: CLI tests exercise Python authorization, plan-only mode and JSON parsing, and both entry points reject conflicting and invalid flags. Bash argument handoff and rendered operational results are not exercised. The command runner captures output until completion, the human output has no complete execution summary, and JSON operation and validation fields lack direct CLI assertions. Physical acceptance remains pending.
- Reporting correction: `bootstrap/linux.sh` correctly handed off to `kubelab.bootstrap`. The no-op operation result already existed, but the human renderer omitted it and printed only internal plan fields. Human mode now shows dependency versions, whether installation is needed, live APT output, and post-install results. JSON keeps structured state and captures main package-command output. Missing installation privileges propagate as failure, and post-install verification checks all requirements.
- Verification: all 50 tests, Bash syntax validation, ShellCheck and `git diff --check` passed. The independent reviewer found no blocking correctness or security issues. Eight native-entry-point tests cover stdout, stderr and exit status, including a simulated APT child blocked until the test observes live output on both channels. The workspace dry run passed on the actual host environment. Native `--install` demonstrations used isolated fixture commands only. Physical acceptance remains pending.

## Physical acceptance — 2026-12-06

The project owner accepted TASK-03 after reporting that the complete regression suite passed on the Ubuntu development laptop. The owner also verified human-readable bootstrap output, JSON output integrity, idempotent execution without unnecessary installation, and rejection of conflicting `--install` and `--dry-run` flags.

Actual VM execution compatibility remains unverified. Physical validation of the corrected live package-installation streaming is deferred to dedicated-host acceptance. The workspace simulation remains the evidence for live streaming in this task.

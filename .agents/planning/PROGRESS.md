# Kubelab development progress

## Infrastructure foundation task status

- TASK-01 — Read-only feasibility and implementation plan: completed and approved; assessment evidence is recorded in the task review.
- TASK-02 — Host Discovery and Compatibility Checks: implementation complete; moved to review pending acceptance.
- TASK-03 — Native Host Bootstrap: accepted by the project owner and moved to completed on 2026-12-06. On the Ubuntu development laptop, the owner verified the complete regression suite, human-readable bootstrap output, JSON output integrity, an idempotent run without unnecessary installation, and rejection of conflicting `--install` and `--dry-run` flags. Actual VM execution compatibility remains unverified. Physical validation of corrected live package-installation streaming is deferred to dedicated-host acceptance.
- TASK-04 — Configuration Schema and Validation: accepted by the project owner and moved to completed on 2026-12-06. Physical acceptance passed all 61 regression tests, accepted the valid single-VM file, and rejected the invalid CPU value with the expected field diagnostic and exit status 1. The owner approved the TOML structure. Execution on Python 3.11 remains unverified. Host capacity, network overlap, image authenticity, resource ownership, VirtualBox compatibility and actual VM operation require separate verification.
- TASK-05 — Single VM Proof of Concept: proposed and pending approval.

Before public release, include `LICENSE.md` with the owner-approved license text. MIT is proposed and awaits final approval.

For the TASK-03 documentation update, `bash -n bootstrap/linux.sh` passed and `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q` passed 39 tests in the workspace. The physical dry run was not repeated for this update. The owner reported the result without supplying raw command output.

The TASK-03 CLI follow-up uses `--install` for explicit authorization and rejects combining it with `--dry-run`. Bash syntax validation, ShellCheck and all 28 TASK-03 tests passed. The full suite passed 40 of 41 tests directly and 41 of 41 with `VBoxManage` hidden from executable lookup in the test process. The existing discovery test failure and its cause are recorded in the task file.

The regression correction isolated executable lookup and architecture in the failing discovery fixture. All 41 tests passed on the workspace host without changing its executable lookup outside the fixture.

The TASK-03 reporting follow-up added human-readable dependency and execution results, live APT output in human mode, and native-entry-point regression tests using simulated package operations. All 50 tests, Bash syntax validation, ShellCheck and `git diff --check` passed. A read-only native dry run also succeeded in the workspace.

## Project decisions

- 2026-12-06 — VirtualBox replaced libvirt as the local provider. Native bootstrap and the Python CLI are the approved implementation path. Legacy resources remain subject to separate retirement approval.

See [architecture](ARCHITECTURE.md) for active decisions and [requirements](REQUIREMENTS.md) for the infrastructure acceptance criteria.

# Kubelab — progress tracker

**Baseline:** 2026-11-27 | **Roadmap:** v1.0 | **Active milestone:** A1 — Services and DNS consolidation

Status vocabulary: Not started / Guided practice / In progress / Independently verified / Deferred. A checked implementation task is not proof of mastery. Baseline is based on reported work, not a fresh repository or cluster audit.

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

## Current evidence and gaps

| Area | Status | Evidence / next verification |
|---|---|---|
| Linux, Bash, Python | Guided practice | systemd timer, LVM/LUKS, server checker; repeat diagnostics independently |
| Networking | Guided practice | namespaces, veth, bridges, NAT, routing, firewall, Docker networking; reinforce command selection and interpretation |
| Docker | Guided practice | Laravel multi-stage images and Compose; revisit internals and troubleshooting |
| GitHub Actions | Guided practice | PHPStan/PHPUnit, image validation and publishing; measure optimization later |
| Ansible/libvirt (retired implementation) | In progress | VM/storage/network roles, safe destruction and idempotency were reported on the previous libvirt implementation; preserve as historical learning evidence and independently explain/reproduce without treating libvirt as the current provider |
| kubeadm/containerd/Cilium | In progress | Three nodes, cross-node Pod connectivity and VXLAN inspection were reported in the retired implementation; verify conceptual understanding independently on the active learning environment |
| Helm | Guided practice | installed; chart/release operations not yet demonstrated |
| Services/DNS | In progress | initial experiments; consolidate before NetworkPolicy |

## Milestone checklist

- [ ] A0 — Foundation independent review (ongoing)
- [ ] A1 — Services/DNS (ACTIVE)
- [ ] A2 — NetworkPolicy
- [ ] A3 — Workloads and Helm
- [ ] A4 — End-to-end CI/CD, Argo CD, TLS and rollback
- [ ] A5 — Observability, SLO alert and first incident case study
- [ ] A6 — Local AWS/Terraform and first real cloud project
- [ ] A7 — Terraform operations and three-tier AWS app
- [ ] Phase A readiness assessment
- [ ] B1 — External secrets and environment security
- [ ] B2 — Backup/DR
- [ ] B3 — GitLab
- [ ] B4 — ECS/Fargate and time-limited EKS
- [ ] B5 — Kubernetes maintenance
- [ ] B6 — Additional workloads/serverless/tooling
- [ ] B7 — Portfolio/documentation publication
- [ ] Phase B review; select Phase C topics only as justified

## Next session — A1

- [ ] Explain components, Service/EndpointSlice/DNS and cross-node path without prompting.
- [ ] Choose one small experiment; identify expected result before running commands.
- [ ] Interpret filtered outputs independently; record what evidence proves.
- [ ] Diagnose one controlled Service or DNS fault and verify recovery.
- [ ] Record knowledge gaps, short command reference and evidence links.
- [ ] Complete A1 gate or schedule targeted repetition; then A2.

## Session log (copy for each session)

### YYYY-MM-DD — milestone / one objective
- Objective and acceptance criteria:
- Work performed and evidence (commit/run/log links):
- What I explained independently:
- Assistance needed / knowledge gaps:
- Fault, diagnosis, recovery and verification:
- Status and next single objective:
- Revisit date:

## Incident register

| ID | Milestone | Symptom | Difficulty | Status | Evidence/postmortem |
|---|---|---|---|---|---|
| — | — | — | — | No formal incident registered in this tracker yet | — |

## Knowledge review register

| Topic | Current confidence | Independent evidence | Next review |
|---|---|---|---|
| Networking commands and output interpretation | Needs reinforcement | Pending | A1 and ongoing |
| Kubernetes architecture and syntax | Needs reinforcement | Pending | A1–A3 |
| Helm | Limited practice | Pending | A3 |

## Decision / change log

| Date | Decision | Rationale | Impact |
|---|---|---|---|
| 2026-11-27 | Establish v1.0 baseline | Consolidate agreed projects and interview scenarios | Freeze scope; prioritize core readiness |
| 2026-11-27 | Local-first AWS, real validation retained | Reduce costs without confusing emulation with cloud behavior | A6/A7/B4 |
| 2026-11-27 | One application lifecycle first | Repetition and operational depth | A3–A5 before B6 |
| 2026-11-27 | kubeadm/Cilium, Argo CD, Ansible local, Terraform AWS | Existing architecture and agreed tool boundaries | All milestones |
| 2026-12-06 | Retire libvirt as the local infrastructure implementation; adopt VirtualBox with native bootstrap and Python lifecycle management | Align the active implementation with the approved Kubelab architecture while preserving prior libvirt work as historical learning evidence | TASK-01 completed; host discovery and compatibility checks are next |

## Parking lot (not active work)

Advanced Cilium internals, HA control plane, full multi-region architecture, Storage Gateway, competing IaC tools, Azure, optional certification. Job-market study of 20–30 relevant remote European vacancies remains pending; use it at a planned review, not as an interruption to A1. New ideas require explicit approval and a recorded trade-off before becoming roadmap scope.

## Weekly review

- What can I now do without guidance?
- Which prior skill did I revisit?
- Which evidence supports completion?
- What is blocking the current objective?
- Did we drift? If so, return to baseline or approve a documented change.
- What is the next single objective?

Cloud budget: not yet agreed; no paid provisioning until estimated costs and cleanup plan are approved. LocalStack licensing and compatibility must be checked at implementation time. Actual dates and measured outcomes remain to be filled in as work is completed.

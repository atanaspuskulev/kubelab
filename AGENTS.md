# Kubelab agent instructions

Read `README.md`, `.agents/planning/ARCHITECTURE.md`, `.agents/planning/REQUIREMENTS.md` and `.agents/planning/PROGRESS.md` before working. The current architecture, requirements and approved assignment govern implementation. Ask about conflicts. Work on one approved task only and stop for review. Do not silently change architecture or scope.

## Engineering

- Prefer the simplest maintainable solution. No provider abstraction, Vagrant, second virtualization backend, management VM, mandatory LVM/ZFS or speculative features.
- Python 3.11+ standard library preferred: pathlib, argparse, tomllib, subprocess, logging. Use argument lists, explicit error handling, exit codes, timeouts and type hints. Avoid shell=True. Separate validation from side effects.
- Native Bash and PowerShell bootstrap where needed. Quote expansions, handle errors explicitly, validate with syntax checks and ShellCheck/PSScriptAnalyzer when available. Do not assume identical OS package names or service managers.
- Ansible guest automation later: idempotent modules, reusable roles, no hardcoded personal values. Terraform only for AWS and emulated AWS APIs.
- No Kubernetes, containerd, kubeadm, kubelet, kubectl, Kubernetes-specific sysctl/modules, CNI, Helm or Argo CD during infrastructure foundation. Owner installs manually after acceptance; automate only after approval.

## Safety

- Main laptop is development; dedicated laptop is acceptance. Do not access dedicated host or external systems without task authorization. Read-only inspection is not permission to install software, create VMs, alter networking or reboot.
- Never modify unrelated VMs, networks, disks or user files. Never repartition disks. Verify ownership before modifying or destroying resources; require explicit confirmation for destructive actions. Fail closed on ambiguous ownership. Do not silently recreate resources.
- Do not disable Secure Boot, SELinux, firewalls or other security controls to make tests pass. Use least privilege, official sources and verified artifact checksums/signatures. No secrets in code, logs, inventory or Git. Never copy private keys into guests.
- Validate configuration and host compatibility before side effects. Document unsupported platforms and actionable failures. No personal paths, usernames, IPs or interfaces hardcoded.

## Tests and delivery

- Unit tests for configuration, validation, command construction and failure handling; integration tests on approved disposable resources; physical acceptance separately. Verify idempotency, ownership safety and recovery. Mocked or nested tests do not establish physical support.
- Prefer small focused changes. Proposed development tools: pytest, Ruff, ShellCheck, PSScriptAnalyzer, Gitleaks and hosted CI OS matrix; justify additions and keep runtime dependencies minimal.
- Document rationale, alternatives, commands, limitations, recovery and evidence. Never claim unexecuted tests passed. Preserve unrelated changes; no commits, tags, pushes or history rewrites without authorization.
- Report changed files, decisions, tests and actual results, unexecuted tests, risks, blockers and manual validation steps. Stop after the assignment; wait for approval.

## Documentation

- Lead user-facing documentation with the public interface and shared behavior. Put platform-specific prerequisites, commands, package management and troubleshooting in clearly labeled platform sections.
- Distinguish currently implemented and verified support from planned and unsupported platforms. Describe what each check establishes and identify anything that still requires verification.
- Reserve `docs/` for end-user documentation. Keep project architecture, requirements and progress in `.agents/planning/`. Keep personal learning plans, career notes and practice records outside the project repository.

## Task management

All project assignments are stored in `.agents/tasks/`.

### Task directories

- `pending/` — assignments awaiting execution.
- `review/` — implemented assignments awaiting review and acceptance.
- `completed/` — reviewed and accepted assignments.

### Task lifecycle

1. Execute only the task explicitly assigned by the project owner.
2. Implement the requirements and execute the applicable tests.
3. Produce the required task completion report.
4. Once implementation is complete, move the task from `pending/` to `review/`.
5. Wait for review and acceptance.
6. If changes are requested, address them and repeat the applicable validation.
7. Once the project owner approves the task, move it to `completed/`.
8. Update `.agents/planning/PROGRESS.md` with verified implementation and acceptance results.
9. Stop and wait for the next assignment.

### Rules

- Use sequential numeric prefixes and descriptive filenames.
- Preserve the original task filename throughout its lifecycle.
- Never automatically execute the next pending task.
- Never modify approved task requirements without authorization.
- Never mark an incomplete or failed assignment as completed.
- Report blocked tasks and leave them in their current directory.
- Preserve completed assignments as historical engineering records.
- Perform task lifecycle file movements automatically when the relevant conditions are satisfied.
- Explicit read-only assignments override automatic file movements until the project owner authorizes them.
- Do not automatically commit or push changes unless authorized.

## Mandatory verification of external integrations

When implementing functionality that consumes external command output, APIs, system information or third-party data:

- Inspect actual external output before implementing parsers.
- Use representative real-world output as test fixtures.
- Do not construct test fixtures solely from implementation assumptions.
- Test whitespace, formatting variations, empty output, malformed output, non-zero exit codes and timeouts.
- Independently verify implementation results against the authoritative external source.
- Validate semantic correctness, not merely successful command execution.
- Map every acceptance criterion to explicit verification evidence.
- Never report an acceptance criterion as satisfied without supporting evidence.
- If environmental restrictions prevent real integration testing, report the criterion as unverified.
- Before submitting work for review, perform a separate correctness review of the implementation and its tests.
- When a defect is discovered, investigate why existing tests failed to detect it and correct the testing deficiency as well as the implementation.

## Execution environment and independent validation

The Codex execution environment may differ from the actual physical development host.

- Identify execution environment restrictions before performing integration tests.
- Do not interpret sandbox restrictions as physical host limitations.
- Do not classify inaccessible system information as a confirmed negative result.
- Distinguish mocked tests, sandbox integration tests and physical host acceptance tests.
- Use actual external command output as regression test fixtures.
- Verify semantic correctness rather than merely successful command execution.
- Map acceptance criteria to explicit validation evidence.
- If physical host validation is unavailable, provide exact commands for the project owner to execute.
- Provide expected results and explain how to interpret discrepancies.
- Never claim unverified acceptance criteria have passed.
- When fixing defects, investigate why previous tests failed to detect them.
- Perform a final correctness review before moving a task into review/.

## Multi-agent engineering workflow

For substantial implementation assignments, use independent specialist agents where supported by the execution environment.

### Architect

- Review requirements and architectural consistency.
- Evaluate SOLID principles and separation of responsibilities.
- Identify unnecessary complexity and portability concerns.

### Implementer

- Implement the approved architecture and requirements.
- Keep changes focused, readable and maintainable.
- Execute applicable implementation tests.

### Independent tester

- Derive test cases from requirements rather than implementation assumptions.
- Inspect actual external command output.
- Identify missing edge cases and incorrect assumptions.
- Verify semantic correctness and acceptance criteria.

### Independent reviewer

- Review implementation correctness, security and maintainability.
- Identify architectural violations and unnecessary abstractions.
- Review test quality and coverage.
- Report findings with file and line references.

### Coordinator

- Coordinate specialist agents.
- Resolve review findings before submitting the task.
- Repeat applicable tests after corrections.
- Report unresolved issues and unverified acceptance criteria.

Independent testing and review should use separate agent contexts where available.

Do not allow multiple agents to modify the same files concurrently.

If specialist agents are unavailable, perform separate implementation, testing and review passes and explicitly report that limitation.

Do not bypass project authorization or operational safety restrictions.

Do not move an assignment to review/ until the applicable internal verification stages are complete.

## Agent delegation and model selection

For substantial engineering assignments, the coordinating agent must delegate specialized responsibilities to independent subagents where supported.

### Preferred model allocation

| Role                | Preferred model | Reasoning effort |
| ------------------- | --------------- | ---------------- |
| Architect           | gpt-6.2-astra   | High             |
| Implementer         | gpt-6.2-sol     | High             |
| Independent tester  | gpt-6.2-sol     | High             |
| Code reviewer       | gpt-6.2-astra   | High             |
| Security reviewer   | gpt-6.2-astra   | High             |
| Repository explorer | gpt-6-luna      | Medium           |
| Documentation       | gpt-6-luna      | Medium           |

### Delegation rules

- Select agents according to task complexity, risk and required expertise.
- Use independent contexts for implementation, testing and review.
- Parallelize independent activities where appropriate.
- Prevent concurrent conflicting modifications.
- Require architectural review before substantial implementation.
- Require independent security review for privileged or destructive operations.
- Resolve identified defects and repeat affected tests before task submission.
- Avoid unnecessary delegation for trivial assignments.

### Model availability and fallback

Use the preferred models and reasoning levels where supported by the execution environment.

If a preferred model is unavailable, select an appropriate available alternative and report the substitution.

Do not claim that a particular model or independent agent was used unless confirmed by the execution environment.

### Execution reporting

Include the following in the task completion report:

- Agents and responsibilities.
- Actual models used, where observable.
- Reasoning effort, where observable.
- Review findings and resolutions.
- Remaining limitations and unverified acceptance criteria.

All existing project authorization, safety, testing and task lifecycle requirements remain applicable.

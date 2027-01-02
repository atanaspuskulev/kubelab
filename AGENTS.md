# Kubelab Agent Instructions

## 1. Project context

Kubelab is a configuration-driven infrastructure automation
project and a practical DevOps engineering portfolio.

Before performing any task, read:

- `docs/01-architecture.md`
- `docs/STATUS.md`, if available
- Relevant subsystem documentation and implementation files

Respect existing architectural decisions. Do not introduce
architectural changes without explicit approval.

## 2. Engineering principles

- Keep implementations simple, small and understandable.
- Follow KISS, DRY and separation of concerns.
- Avoid premature abstractions and speculative functionality.
- Prefer extending existing components over redesigning them.
- Assess regression risks before proposing refactoring.
- Preserve backward compatibility unless explicitly instructed otherwise.
- Do not modify unrelated code.

## 3. Infrastructure safety

- Discover and validate existing infrastructure before modifying it.
- Preserve resources not owned by Kubelab.
- Never assume ownership based solely on a resource name,
  path or historical UUID.
- Keep desired configuration, discovered infrastructure
  and persistent ownership state separate.
- Ensure provisioning operations are idempotent.
- Reject ambiguous ownership and unsupported configuration drift.
- Never silently ignore errors.
- Never execute destructive or privileged infrastructure
  operations without explicit authorization.
- Never expose credentials, private keys or sensitive host data.

## 4. Platform support

Linux is the currently implemented virtualization platform.

Keep platform-specific implementation separate from shared
orchestration and resource management logic.

Do not assume x86-64 architecture.

Do not claim support for operating systems, architectures
or virtualization backends that have not been implemented
and tested.

## 5. Ansible conventions

- Use fully qualified collection names for Ansible modules.
- Prefer native Ansible modules when appropriate.
- Prefer command arguments over shell execution.
- Mark read-only commands with `changed_when: false`.
- Keep tasks focused on a single responsibility.
- Use descriptive task names.
- Avoid complex inline Jinja2 programming.
- Move nontrivial data processing into Python filters.
- Keep resource templates in the appropriate role directories.
- Reuse existing shared tasks instead of duplicating them.
- Document non-obvious production logic and safety checks.

## 6. Python conventions

- Prefer readable, explicit implementations.
- Prefer the standard library where appropriate.
- Use descriptive variable and function names.
- Document functions with docstrings describing their purpose,
  arguments, return values and relevant exceptions.
- Keep data transformation and validation functions independent
  of privileged system operations where practical.
- Avoid unnecessary dependencies and abstractions.

## 7. Testing

Every behavioral change must have appropriate test coverage.

Follow existing testing conventions:

- Python unittest for filter plugins.
- Use subTest for related data-driven test cases.
- Ansible fixture tests for task validation.
- Cover positive, negative and relevant edge cases.
- Verify expected failures and failing assertions.
- Preserve existing regression tests.
- Do not add comments to test files.
- Never weaken or remove tests merely to obtain passing results.

Use targeted tests during development and relevant integration
tests before considering a change complete.

Do not execute provisioning or destructive integration tests
against real infrastructure without explicit approval.

## 8. Documentation

Documentation must accurately reflect the implementation.

### Architecture

`docs/01-architecture.md` contains architectural decisions,
design rationale, component boundaries and project principles.

Update it only when:

- An architectural decision changes.
- A new architectural component is introduced.
- A completed subsystem changes the overall architecture.
- An important architectural limitation is discovered.

Do not update it for routine bug fixes or internal refactoring.

### Subsystem documentation

Only produce detailed documentation for completed,
tested and verified subsystems.

Documentation should explain:

- Purpose and responsibilities.
- Architectural decisions and their rationale.
- Component relationships.
- Configuration and data structures.
- Execution workflows.
- Ownership and safety mechanisms.
- Idempotency and drift reconciliation.
- Failure handling.
- Testing strategy and test coverage.
- Known limitations.

Use Mermaid diagrams where they improve understanding.

Inspect actual implementation files and tests before documenting
behavior. Never invent functionality, guarantees or decisions.

If implementation contradicts architectural documentation,
report the discrepancy instead of silently resolving it.

### Work in progress

Track unfinished functionality in `docs/STATUS.md`.

Do not produce definitive implementation documentation
for unfinished subsystems.

### README

The root README.md is reserved for the final project overview.
Do not create or rewrite it without explicit instruction.

## 9. Task boundaries

For documentation-only assignments, do not modify implementation,
configuration or test files.

For implementation assignments, restrict changes to the requested
scope and report any additional issues separately.

If requirements are ambiguous, request clarification rather
than making significant architectural assumptions.

## 10. Completion

After completing an assignment, report:

- Files created or modified.
- Summary of changes.
- Tests executed and their results.
- Known limitations or unresolved issues.
- Any architectural decisions requiring approval.

### Documentation navigation and cross-references

Documentation must form a coherent, interconnected system,
rather than a collection of independent documents.

- Use relative Markdown links between related documents.
- Link to specific sections when appropriate.
- Maintain one authoritative location for each topic.
- Avoid duplicating explanations across documents.
- Reference prerequisite concepts instead of redefining them.
- Link to relevant implementation and test files.
- Include a "Related documentation" section where useful.
- Preserve existing links when restructuring documentation.
- Verify that all internal links resolve.
- Do not link to documents that have not been created.

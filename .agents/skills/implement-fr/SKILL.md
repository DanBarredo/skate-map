---
name: implement-fr
description: "Implements one functional requirement (FR-n) from docs/spec.md as a small, test-first, reviewable change. Use when asked to build, implement or work on an FR or feature from the spec."
---

# Implement a functional requirement

Work on exactly one FR per run. If the request spans several, do the first and list the rest.

1. **Read the spec.** Find the FR in the §4 table. Read the sections it touches: §5 (non-functional), §7 (data model), §8 (API), §10 (testing). Note its phase.
2. **Check for gaps.** If the FR is ambiguous, conflicts with another section, or belongs to a later phase, stop and propose a spec change instead of guessing.
3. **Plan.** Produce an implementation plan covering: files to change, schema changes (use `/new-migration`), endpoints (use `/add-endpoint`), tests to write first, and risks. Wait for approval before writing code.
4. **Tests first.** Write failing tests for authorisation and spatial behaviour before the implementation. Add other tests alongside the code.
5. **Implement** the minimum that satisfies the FR and the tests. No unrelated refactors.
6. **Verify.** Run `make check`. Report the real output. If it fails, fix the cause; never weaken a test.
7. **Record.** Update the README or docs if behaviour changed. If you made a non-obvious choice or added a dependency, use `/write-adr`.
8. **Summarise** in this form:
   - What changed and which FR it satisfies
   - Tests added and the `make check` result
   - Assumptions and any spec deviations proposed
   - Items needing human review (migrations, auth, IAM, Terraform)

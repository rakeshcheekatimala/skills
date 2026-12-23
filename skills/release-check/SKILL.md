---
name: release-check
description: Plan or run project-specific release verification, focused regression checks, pre-merge checks and CI setup across software, data, infrastructure and documentation projects. Use when asked to assess readiness or automate quality checks. Does not deploy or publish.
---

# Release check

Use the project's own tools, acceptance criteria and release policy. Follow stricter local instructions. For installation, sample prompts and a GIF of the practice run, see the [README](README.md).

## Pick a scope

| Request | Work | Successful result |
| --- | --- | --- |
| Plan | Inspect the project and propose checks without running project code | PLAN |
| Quick | Check the change, affected tests and a meaningful failure case | FOCUSED |
| PR | Cover affected components, consumers, integration boundaries and required merge checks | FOCUSED |
| Release or readiness | Run all applicable checks against the final candidate and require fresh evidence | PASS |
| Setup | Follow [automation](references/automation.md) to wire and test the requested checks | Describe what was installed and actually exercised |

For an ambiguous check, report the scope chosen. Reserve release approval for an explicit full run. Broaden tests for shared code, permissions, dependencies, configuration, migrations or uncertain impact. Respect required gates even on small changes.

## Map before running

1. Read contributor instructions, release scripts, manifests, tool versions, CI and supported targets. Inspect the actual change base, staged, unstaged and relevant untracked files. For a Git checkout, record its ID with [candidate.py](scripts/candidate.py) and recheck it at handoff with `--expect`. For builds that depend on ignored files, submodules or non-Git inputs, use a project snapshot or immutable artifact identifier that covers those inputs. See [script usage](references/automation.md#record-the-candidate).
2. Identify every deliverable and affected consumer. Consult [project checks](references/projects.md) for matching surfaces and [web checks](references/web.md) only for web interfaces. Combine profiles in mixed projects. For an unfamiliar project derive a representative success case and a failure or recovery case from its users, inputs, outputs and supported environments.
3. Before execution, list required checks, expected targets, limits and acceptable evidence. Include manual steps and project-specific requirements. Explain exclusions. Missing tools, inaccessible targets or unknown required criteria are gaps. Never silently mark them inapplicable. If no meaningful acceptance criteria can be established, report BLOCKED.
4. An audit permits inspection and appropriate verification. Change code, tests or CI only when requested. Review executable steps before running them. Use isolated environments for untrusted code and synthetic inputs without production credentials. Avoid irreversible operations, production writes, publishing evidence and deployment. If safe isolation is unavailable, report the affected checks as blocked.

## Verify efficiently

- Inspect aggregate commands for filters, ignored errors and side effects. Run the project's complete gate once plus uncovered checks. Otherwise run cheap static checks, policy checks and targeted tests first. Stop costly dependent work on a blocker. Keep independent, useful checks moving.
- Reuse locked dependencies and build once per distinct target where possible. Run functional and integration tests on the actual deliverable, including negative cases. Test a clean install outside the source tree when applicable. Distinguish host, emulated and target results. Verify compatibility, security, privacy, resource limits, accessibility and recovery where applicable. Use the same inputs for comparable measurements.
- Confirm the expected suites, counts and matrix ran. Use [check.py](scripts/check.py) to validate structured records against the independent plan when native tooling lacks that check. Treat unexpected skips, empty suites, retries that hide failures and stale artifacts as unresolved. Bypass cached test verdicts when fresh results are required. Check mandatory manual steps separately. Collect a compact, sanitized report per run. Produce a GIF only when requested or required for a visual workflow. See [automation](references/automation.md) for optional helpers.
- Reproduce a failure narrowly. If fixes are authorized, correct the cause and rerun the affected tests, then repeat the full gate on the final candidate before sign-off. Keep original failures visible. Never weaken thresholds or replace expected outputs merely to make checks pass. Clean up only resources created for this run.

## Give a decision

A confirmed failure takes priority over gaps. Report **FAIL** with the shortest reproduction and any remaining gaps. Use **BLOCKED** for missing, stale or inconclusive required evidence. Use **FOCUSED** for successful partial checks. Use **PASS** only after verifying all required evidence for the same full release candidate. A plan or setup alone grants no approval.

State scope, candidate, commands, targets, counts including skips or retries, measurements versus limits, evidence locations, exclusions and remaining risks. Separate observations from proposed work. Keep raw logs out of the summary.

A compact report can use this layout.

```text
Decision | scope | candidate | run
Checks and commands | targets | passed / failed / skipped / retried
Measurements versus limits | evidence | exclusions
Remaining gaps | reproduction or next action
```

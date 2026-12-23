# Automate a release check

Use the project's existing CI and task runner. No particular language, package manager, CI provider or model service is required. Only install automation when requested.

## Connect the existing tools

1. Identify the command that verifies each deliverable. Keep the same entry point locally and in CI. Inspect what it actually checks. Preserve mandatory merge and release checks. During editing run only affected checks when permitted.
2. Set the release candidate and unique run ID before testing. Use the immutable artifact or revision plus a fingerprint of relevant local changes. Plan all required targets and manual checks independently of test output. Protect this plan from changes by the tested code.
3. Start a fresh output directory. Prefer ephemeral runners, minimal read permissions, no live credentials, timeouts and bounded parallelism. Cache dependency downloads by runtime, OS and lockfile. Reuse the same build per compatible target. Never cache verdicts. Cancel superseded PR runs when appropriate.
4. Run the project's checks. Preserve failing exit codes even through log capture. Verify the expected targets, assertions and case counts. Produce sanitized structured results and keep traces only when useful. Check measurements against agreed limits. Record unavailable requirements as blocked. Generate any required visual tour after automated tests pass, before final evidence review.
5. Verify report completeness and inspect the underlying evidence. Keep automated and manual approval distinct. Retain approved artifacts briefly. Avoid uploading private data, logs or recordings without authorization.
6. Test the wiring in a disposable fixture with a known pass, a failed assertion and missing or stale evidence. Confirm failures propagate, no success tour appears after failure, and results refer to this run. Report hosted checks separately from local simulations.

## Record the candidate

Use [candidate.py](../scripts/candidate.py) with Python 3.9+ in a Git checkout. Run these commands from the target project. Put reports outside the checkout or in an ignored output directory.

```sh
candidate_id=$(python3 "$SKILL_DIR/scripts/candidate.py" .) || exit "$?"
# Run the project checks and record candidate_id in the plan and report.
python3 "$SKILL_DIR/scripts/candidate.py" . --expect "$candidate_id"
```

The ID covers HEAD, the Git index, tracked file content and non-ignored untracked files. An ID mismatch returns exit 2. Keep the input files still while taking each snapshot. The script does not cover ignored inputs or verify that nothing changed temporarily during the checks. Repositories with submodules or nested checkouts should use a project snapshot or immutable build ID. Use an immutable input when other processes may edit the candidate during verification.

## Optional report checker

Use [check.py](../scripts/check.py) when the existing runner lacks a completeness check. It runs on Python 3.9+ without additional packages. Copy it into the project for standalone CI during authorized setup. See the runnable [practice adapter](../examples/practice.py) and [test instructions](usage.md).

A trusted job writes the plan before executing the candidate.

```json
{"candidate":"build-42","run":"attempt-7","scope":"release","required":{"unit":"suite","consumer-linux":"command","device":"manual"}}
```

A trusted adapter derives the report from actual outcomes. Derive freshness from runner metadata and cache settings. If a runner replays old test results, rerun those checks without its result cache or mark them blocked.

```json
{
  "candidate":"build-42","run":"attempt-7","scope":"release",
  "results":{
    "unit":{"status":"pass","fresh":true,"exit_code":0,"passed":8,"failed":0,"skipped":0,"retried":0},
    "consumer-linux":{"status":"pass","fresh":true,"exit_code":0},
    "device":{"status":"pass","fresh":true}
  }
}
```

- Give each target a unique ID of 1 to 80 lowercase letters, digits, underscores or hyphens, starting with a letter or digit. Every pass requires a readable, nonblank UTF-8 summary named `evidence-<id>.txt` beside the report. Include the command or observation, outcome and a pointer to the full evidence. Use regular files under 2 MB. Keep all inputs in a new, trusted run directory.
- If you know how many tests should pass, use `"unit":{"kind":"suite","minimum_passed":8}` in the plan. A report showing fewer than eight passing tests is blocked. Keep target-level entries for matrices so one target cannot stand in for another.
- Use `suite` for tests, `command` for other automated checks and `manual` for observed requirements. Match the exact fields shown for a pass. An empty suite, skips or retries block this conservative checker. Preserve approved exclusions separately and use native policy enforcement for more complex exceptions.
- Use `{"status":"fail"}` for a confirmed failure and `{"status":"blocked"}` for missing prerequisites or inconclusive results. A nonzero recorded command exit or positive failure count overrides a claimed pass. Never substitute a successful exit for a behavioral assertion.
- Set `SKILL_DIR` to this skill's folder. Run `python3 "$SKILL_DIR/scripts/check.py" plan.json run/report.json`. The default scope is `release`. Both documents must match the independently expected scope, candidate and attempt. For a partial run, set both scopes to `pr` or `quick` and pass `--expected-scope pr` or `--expected-scope quick` respectively. Keep the default in the release job.
- Exit 0 means the records are complete for the chosen scope. Partial success is labeled FOCUSED. Exit 1 indicates a recorded failure. Exit 2 means incomplete or invalid evidence. Stop on any nonzero exit.

When wrapping a native command in a POSIX shell, capture its exit status directly. This example expects `RUN_DIR` to point at a fresh private directory and a project-owned executable named `ci/verify`. Export `RUN_DIR` for the child process.

```sh
: "${RUN_DIR:?set a private run directory}" "${SKILL_DIR:?set the skill folder}"
export RUN_DIR
./ci/verify > "$RUN_DIR/raw.log" 2>&1 || exit "$?"
python3 "$SKILL_DIR/scripts/check.py" plan.json "$RUN_DIR/report.json"
```

The project command or trusted adapter must write the report and evidence. Keep raw logs private. This helper checks structure and identifiers only. It cannot authenticate evidence, infer missing requirements, detect copied files with relabeled IDs or judge test quality. Supply expected identity from trusted CI, isolate report generation from candidate writes and inspect the evidence before signing off. Use native CI approval controls for manual gates.

## Optional visual tour

For a UI, reuse the existing generator if available. Otherwise capture one ordered PNG per selected milestone during a single successful test run. Wait for the asserted outcome and stable fonts, use synthetic data and check for private information. Keep a fixed viewport. A GIF illustrates selected interactions. Assertions and test reports establish coverage.

[Tour encoder](../scripts/tour.py) requires Python 3.9+ and `Pillow>=9.1`. Use a separate environment and a locked compatible version in CI. Set `SKILL_DIR` to this skill's directory and `RUN_DIR` to the new output directory.

```sh
python3 "$SKILL_DIR/scripts/tour.py" "$RUN_DIR/tour.gif" \
  "$RUN_DIR/01-open.png" "$RUN_DIR/02-saved.png" "$RUN_DIR/03-reopened.png"
```

Use 2 to 32 ordered, distinct PNGs. The encoder preserves proportions, caps the canvas at 440 × 300, loops at 1.25 seconds per frame by default (use `--frame-ms` to change it) and defaults to 512 KiB. Use `--max-kib` for a project budget. It refuses overwrites and exits unsuccessfully when frames collapse or the budget cannot be met. Inspect readability, timing and privacy before sharing.

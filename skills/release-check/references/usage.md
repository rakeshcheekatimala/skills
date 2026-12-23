# Release Check

Use the project's existing tools to answer one question. Is there enough evidence to trust this change?

[Open the interactive workflow](../assets/workflow.html) in a browser. Select **Editing**, **Pull request** or **Release**, choose the project type and copy the suggested prompt into your agent. The guide runs locally, uses no network and does not execute your checks.

## 1. Install once

If `release-check` already appears in your agent's skills list, [start the workflow](#2-start-the-workflow). Otherwise choose **one** method below. Run installation commands in a terminal.

### From the ZIP

Extract the archive. Copy the entire `release-check` folder into your agent's skills directory. For Codex on macOS or Linux, if you saved the ZIP in Downloads, you can install it directly with these commands.

```sh
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills_dir"
unzip -n "$HOME/Downloads/release-check.zip" -d "$skills_dir"
test -f "$skills_dir/release-check/SKILL.md" && echo "Release Check installed"
```

The `-n` flag preserves existing files. For a manual installation, check that [SKILL.md](../SKILL.md), `references/`, `scripts/`, `examples/` and `assets/` are together inside a single `release-check/` folder.

### From a local catalog checkout

With Node.js and npm available, run this command from the **catalog root** to install for all your Codex projects.

```sh
npx skills add . --skill release-check --agent codex --global
```

For **one project only**, start in the catalog root, replace the destination path below and run the install from the target project. The source is the catalog. The current directory is where the CLI installs the skill.

```sh
catalog_dir="$(pwd)"
cd "/path/to/your/project" &&
  npx skills add "$catalog_dir" --skill release-check --agent codex --project
```

The skill uses the target project's own build and test tools. The offline examples and optional evidence checker use Python 3.9 or later. Only the optional GIF encoder needs Pillow.

## 2. Start the workflow

1. Open the **project you want to check** in a fresh Codex session.
2. In **agent chat**, type `$release-check`, select it if prompted, then send one of the messages below. These prompts go in chat, not the terminal.
3. For a first run, ask for a plan. Expect the agent to identify the project's tools, proposed checks and gaps without executing project code.

```text
$release-check Plan the checks for this project without running code.
```

To **run verification now**, send this as a separate message. You can also start here directly.

```text
$release-check Run full release verification for this project. Show the commands, results, evidence and anything blocking release. Do not deploy.
```

If the skill is missing, check the installation path and reopen the session. For a project-only installation, open the repository containing `.agents/skills/release-check/SKILL.md`. If the agent only returned a plan, send the full verification prompt above.

### Other ways to trigger a run

| When | Paste into the project chat |
| --- | --- |
| Editing | `$release-check Quick check the changed CLI flags and invalid input.` |
| Reviewing | `$release-check Review this PR for regressions in the API and its consumers.` |

Use your host's invocation syntax if it differs. For a mixed repository, name the affected packages and consumers. Give any target requirements the repository does not describe. A successful quick or PR run returns **FOCUSED**. Only a full run with verified evidence can return **PASS**. A recorded regression gives **FAIL**. An unavailable required device, approval or result gives **BLOCKED**.

### Trigger checks automatically

For **agent-led work**, add the following instruction to the target project's `AGENTS.md` if you want the agent to use the skill during feature work.

```md
Use $release-check for focused checks while editing. Before declaring a feature
ready to ship, run full release verification and report failures or missing evidence.
```

For **unattended checks** on pull requests and merges, send this one-time setup request in the target project's agent chat.

```text
$release-check Configure CI to run the required checks on pull requests and full verification on pushes to the default branch. Reuse existing scripts, test that failures stop the workflow and do not deploy.
```

The setup request asks the agent to edit project automation. Once the workflow is enabled in the repository, CI events trigger the project's commands. Verify the first run in your CI dashboard. Installing the skill or adding agent instructions alone does not schedule CI runs.

## 3. Try it offline

Run these commands **from the skill folder**. From the catalog root, first run `cd skills/release-check`. On Windows use `py -3` in place of `python3` if needed. Run each example separately because the negative examples intentionally return nonzero exit codes.

```sh
python3 examples/practice.py pass
python3 examples/practice.py fail
python3 examples/practice.py blocked
python3 examples/practice.py stale
```

| Case | Expected output | Exit | What happened |
| --- | --- | --- | --- |
| pass | PASS | 0 | The example CLI printed HELLO and the record was complete. |
| fail | FAIL | 1 | The CLI exited successfully but returned lowercase text. The assertion caught it. |
| blocked | BLOCKED | 2 | The evidence file was withheld. |
| stale | BLOCKED | 2 | The reported run ID belongs to an earlier attempt. |

The [example](../examples/practice.py) builds a small temporary CLI, checks its output and discards the fixture. It does not test your product. For a real run use the project prompts above. The optional [checker](../scripts/check.py) verifies recorded results and file presence. A human or trusted runner must still verify the coverage and the evidence itself.

## 4. Test the skill package

```sh
python3 -m unittest discover -s scripts -p "test_*.py" -v
```

Expect all core tests to pass. The visual tour test is skipped when Pillow is absent. To include it, install `Pillow>=9.1` in an isolated Python environment and run the same command with that environment's interpreter.

## 5. Apply it to real work

- For a service, test the built package with valid, unauthorized and malformed requests. Check consumers of changed contracts. Browser and SEO checks apply only to relevant web surfaces.
- For firmware, distinguish host unit tests from cross-compilation and boot checks on the required board. If the board is unavailable, record the gap.
- For an interface, request a tiny GIF of selected verified interactions when useful. Use the full test report for coverage.

See [project checks](projects.md) for other deliverables and [automation](automation.md) for CI setup, structured results and optional GIFs. Installing a skill alone does not create a CI job, run a background watcher or deploy anything.

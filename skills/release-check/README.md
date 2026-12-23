# Release Check

Release Check helps you decide whether a change is ready to ship. It uses the tests and rules your project already has. You get a short report showing what passed, what failed, and what still needs checking.

![Release Check demo. Ask Codex to check a release, agree that shout hello should print HELLO, then see PASS for HELLO and FAIL for lowercase hello even though the command exits successfully.](assets/release-check-demo.gif)

## Start in Codex

From the root of this catalog, install the skill once if it is missing from Codex.

```sh
npx skills add . --skill release-check --agent codex --global
```

Open the project you want to check in a new Codex session. Paste this in **Codex chat**.

```text
$release-check Run a full release check. Show what passed, what failed, and what is missing. Do not deploy.
```

Ask for a plan first if you want to see which checks would run. For a small edit, ask for a quick check of the changed behavior.

## Try the GIF example

From the catalog root, run the following with Python 3.9 or later. The example creates a tiny program in a temporary folder.

```sh
python3 skills/release-check/examples/practice.py pass
python3 skills/release-check/examples/practice.py fail
```

1. The plan expects `shout hello` to print `HELLO`.
2. The first run prints `HELLO`. It records the result and returns **PASS**.
3. The second run prints `hello` and still exits with code 0. The output check catches the difference and returns **FAIL**. Exit code 1 is expected for this example.

Replace `pass` with `blocked` to try a missing evidence file or `stale` to try a report from an earlier run. Both return **BLOCKED** with exit code 2.

## How the work is done

| Step | What happens |
| --- | --- |
| Plan | Codex reads your project rules and identifies which checks and evidence the change needs. |
| Identify the candidate | The Git script records the commit, staged files, tracked file contents and visible new files. The same script can check the ID again at the end. |
| Run | Your project's commands build and test the candidate. Codex also reports anything that needs a manual check. |
| Check the records | The evidence script compares the report with the plan. It catches missing results, stale run IDs and test suites below the expected minimum when the plan sets one. |
| Decide | **PASS** means the full release checks passed. **FOCUSED** means a quick or PR check passed. **FAIL** means a check found a problem. **BLOCKED** means required evidence is missing or inconclusive. |

The scripts give the same decision for the same inputs. Codex still has to choose checks that cover your real users and confirm the evidence came from the right run. A report shows release readiness. Shipping is a separate action.

[Installation options and sample requests](references/usage.md) · [CI setup and script commands](references/automation.md) · [Interactive guide](assets/workflow.html)

### Rebuild the GIF

With Pillow installed, run the command below from the catalog root. Give it a TrueType font on your computer, such as Arial or DejaVu Sans. Choose a new output path each time.

```sh
python3 skills/release-check/examples/draw_demo.py /tmp/release-check-demo.gif \
  --font /path/to/font.ttf
```

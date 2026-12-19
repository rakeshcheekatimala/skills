# Usage tracking

The local helper reads Codex `token_usage_record` entries without making API calls. It saves only turn references and usage metadata, not prompts or tool outputs. It supports the per-response telemetry format verified on 2026-10-28; other hosts or older formats may not provide usable records. Do not estimate tokens from character counts when telemetry is missing.

## Register the lesson

Use the topic folder defined in [the skill's output layout](../SKILL.md#keep-each-topic-in-one-output-folder), normally `<workspace>/lessons/<topic-name>/`, as `<lesson-directory>`. Store tracking state and both reports beside `lesson.json` and `index.html`, not in a separate reports folder. Resolve `<skill-dir>` to this skill's actual location. At the beginning of the lesson:

```bash
python3 <skill-dir>/scripts/usage_report.py start \
  --lesson "The concept being taught" \
  --state <lesson-directory>/usage-tracking.json
```

The helper finds only the current `CODEX_THREAD_ID` under `${CODEX_HOME:-$HOME/.codex}/sessions` and registers the latest turn context. It never picks an arbitrary recent chat. If needed, pass `--session /absolute/path/to/rollout.jsonl` and `--turn-id <id>` explicitly. Registering a turn includes earlier responses from that same turn, so the first prompt is included. A turn containing unrelated work cannot be split accurately with this helper; disclose that boundary.

For a follow-up on the same lesson, register its turn before working:

```bash
python3 <skill-dir>/scripts/usage_report.py add-turn \
  --state <lesson-directory>/usage-tracking.json
```

Only registered turns are counted, so unrelated subsequent chats or turns do not inflate the lesson. Re-registering a turn is harmless. If authorized subagents contribute to a lesson, register their session paths and turn IDs explicitly too; otherwise disclose that their usage is excluded. Do not spawn agents just to measure usage.

## Write and refresh the report

```bash
python3 <skill-dir>/scripts/usage_report.py report \
  --state <lesson-directory>/usage-tracking.json
```

This writes `usage-report.json` and `usage-report.md` next to the tracker. Refresh before delivery, link the Markdown report, and optionally add it to the lesson's local resources. The report is a snapshot through the latest logged response, not a live meter. The currently executing response and final message can be absent. Running the command after the lesson turn ends includes its final response. When refreshing an old lesson solely to read its usage, do not register that administrative turn as lesson work.

The report separates:

- Input, cached input (a subset of input), uncached input, output, and reasoning output (a subset of output). Total tokens are input plus output; cached input and reasoning are not added again.
- Estimated credit equivalent, using the exact recorded model and the dated rate snapshot in `credit-rates.json`. Unknown models or missing telemetry produce an unavailable estimate. Duplicate response records and cumulative counters are not added twice.
- Actual charged credits and money, which these local records do not establish. Included subscription usage is not an API bill or a deduction from a purchased credit balance.

By default the estimate is a **Standard speed scenario**, not an assertion about the chat's actual speed. Use `--speed fast` or `--speed ultrafast` only for the intended scenario; availability varies by model. A single report assumes the chosen speed throughout. For mixed speeds, calculate separate reports for the affected turns instead of claiming an exact aggregate. Before presenting estimates on a later date, check the [official credit rates](https://learn.chatgpt.com/docs/pricing#token-rates) and supply an updated `--rates /path/to/credit-rates.json` if needed. Never substitute a different model's price. The helper flags older rate snapshots but does not refresh prices over the network.

If the learner supplies the effective USD purchase price per credit, add `--usd-per-credit 0.04` (illustrative input, not a universal price). This computes a **USD equivalent**, not an actual charge. Without that input, money stays unavailable. API-key sessions require their own API billing calculation; do not present this credit scenario as their cost.

If the host exposes account usage limits, a before/after snapshot can additionally show account-wide percentage-point changes. These can include other chats and reset windows, so they cannot establish per-lesson tokens, credits, or money. Do not derive lesson cost by multiplying a subscription price by an account usage percentage.

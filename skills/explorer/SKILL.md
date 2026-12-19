---
name: explorer
description: >-
  Explore a topic from a newcomer's 10,000-foot map through its boundaries,
  alternatives, and a simple proof of concept, then choose by cost and paid
  versus open source. Human-invoked only. Use when the user types /explorer
  or explicitly asks to run the explorer skill.
disable-model-invocation: true
---

# Explorer

This skill is human-invoked. Follow it only when the user typed `/explorer`, attached the skill, or named explorer as the skill to run. Do not apply it from ambient research or comparison requests.

Produce one report a newcomer can act on. Start wide, then show the depth. Cover the category boundaries, the real alternatives, a simple way to test the shortlist, and a close on cost: paid versus open source, and why a reader would choose one.

Read [references/example.md](references/example.md) before writing. Match its density: a method, findings a reader can check, and picks by job. Do not reuse its facts on a different topic.

## What the user gives you

- A topic, and the decision they need to make.
- Optional constraints: budget, data sensitivity, latency, license, scale, or an option they must keep.

Ask one short question only when the decision itself is ambiguous. Otherwise infer a practical decision and state it at the top of the report.

## How to explore

### 1. Name the decision

Write one sentence: who is choosing, among what class of options, for what job. Treat the reader as new to the category.

### 2. Draw the map

Open here, before the product names pile up.

- Say what problem the category solves, in plain language.
- Define the few terms a newcomer needs.
- Draw the boundary: what belongs in this comparison, and what only looks related.
- Name the dimensions that can change the pick. Choose them from the job. Typical dimensions are quality, speed, cost, consistency, operational burden, where the data goes, and license. Drop a dimension that cannot change this decision.
- List alternatives across paid products, open source you run yourself, and hybrids. Include the famous option and the ones a new reader would miss. Say what you left out and why.

### 3. Go deep where it can change the pick

Survey the field, then go deep on a shortlist that survives the constraints. For each shortlisted option, show:

- What it is, in one or two sentences a newcomer can use.
- Where it is strong, and the boundary where it stops being a fit.
- The evidence class of every material claim: measured in this exploration, taken from a primary source, or unknown.

Look up current pricing, licenses, and capabilities from primary docs or vendor pages. Date the snapshot. Prices, model names, and plan limits go stale.

Show the comparison, not only the verdict. A reader should see what was held constant, what moved, and when a small gap is noise.

Never invent a benchmark, a price, a license, or a capability. If a number is missing, write unknown and say what would measure it.

### 4. Specify a simple proof of concept

A proof of concept discriminates the shortlist. It is not a production build.

Design the smallest test that could change the pick:

- One shared task for every option.
- A fixture large enough to see a real gap, plus a note on when a gap is noise at that sample size.
- One stress that matches the real job, such as reordered choices, messy input, or a second modality.
- Metrics tied to the decision: quality, latency, cost per a stated volume, consistency on a repeated or reordered run, and any capability the job requires.
- What to record, how long the test should take, and the bar for keeping an option.

Run the proof of concept when the user wants a measured answer and the environment can call the options without unapproved spend or sending private data out. If you ran it, write the findings in the past tense and include the method counts. If you did not run it, give the protocol in the future tense and label the recommendation as unverified by this test.

### 5. Close on cost and paid versus open source

This close is required even when the rest of the report is about quality.

- Put cost in one comparable unit, such as per 1,000 calls or per month at a stated volume. Show the spread across the field.
- Separate the license price from the cost of running it: hardware, operations, maintenance, and the time to reach a trustworthy result.
- Paid: why pay. Usually support, a higher ceiling, less operations work, or a capability open source does not match yet. Name the lock-in and the data path.
- Open source: why run it yourself. Usually cost at volume, control of data, and freedom to change it. Name the operations burden and the capability gap.
- State the volume, constraint, or risk at which the choice flips.

## Report shape

```markdown
# [Topic]: what to use, and when

**Decision:** [who chooses what, for which job]

## The map
[What this category is, the terms that matter, and the boundary of the comparison.]

## The field
[Alternatives, grouped as paid, open source, and hybrid. What was left out.]

## What I compared
[Method and evidence class. Counts if you measured. Sources and the snapshot date if you researched. Unknowns called out.]

## What I found
[One finding per decision dimension. A number or an explicit unknown. Say when a gap is noise.]

## How to test this
[The simple proof of concept: fixture, metrics, pass bar, and whether this report already ran it.]

## Cost
[One comparable unit, the spread, and the cost of operating each path.]

## Paid or open source
[Why choose paid. Why choose open source. The point where the choice flips.]

## The picks
[Short version: which option for which job.]
```

## Quality bar

Ship the report when all of these are true:

- A newcomer can explain the category after the map.
- The boundary of the category, and of each shortlisted option, is explicit.
- Alternatives include more than the famous default, across paid and open source when both exist.
- Every material number is measured, sourced, or marked unknown.
- The option list and the findings refer to the same set.
- The proof of concept is specific enough to run without another design pass.
- Cost uses one unit, and the paid versus open source section says why to choose each.
- The picks name the job they fit.

## Example request

```text
/explorer for ticket routing models. I need a cheap option that stays consistent, and I can run a small proof of concept.
```

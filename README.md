# Skills

**Evidence-gated, deterministic Agent Skills distilled from real production work.**

Most agent instructions are vague prompt dumps. Every skill in this catalog is built around explicit contracts, progressive disclosure (lean `SKILL.md` entrypoints with lazy-loaded `references/`), deterministic verification where code beats LLM judgment, and clear trust boundaries.

Browse the interactive showcase at **[rakeshcheekatimala.space/skills](https://rakeshcheekatimala.space/skills)**, or install any skill directly with the [skills CLI](https://github.com/vercel-labs/skills) for Claude Code, Codex, Cursor, and other compatible agents.

---

## Quick start

List all available skills without installing:

```bash
npx skills add rakeshcheekatimala/skills --list
```

Install a single skill into the current project:

```bash
npx skills add rakeshcheekatimala/skills --skill build-evidence-gated-agent-workflows
```

Install a skill globally across projects:

```bash
npx skills add rakeshcheekatimala/skills --skill visual-tutor --global
```

Target a specific agent with `--agent claude-code`, `--agent codex`, or `--agent cursor`. Without `--agent`, the CLI detects installed agents or prompts you to choose.

---

## Catalog

### AI Systems & Safety

| Skill | What it does | Install |
|---|---|---|
| [`build-evidence-gated-agent-workflows`](skills/build-evidence-gated-agent-workflows/SKILL.md) | Design and implement agent workflows with attributable evidence, deterministic code gates, observable state, and human approval before external side effects. | `npx skills add rakeshcheekatimala/skills --skill build-evidence-gated-agent-workflows` |
| [`audit-agent-skill-packages`](skills/audit-agent-skill-packages/SKILL.md) | Audit third-party `SKILL.md` packages for spec compliance, prompt injection, secret leakage, unsafe scripts, and simulated behavioral risk before trusting them. | `npx skills add rakeshcheekatimala/skills --skill audit-agent-skill-packages` |

### Technical Thinking & Learning

| Skill | What it does | Install |
|---|---|---|
| [`visual-tutor`](skills/visual-tutor/SKILL.md) | Teach any topic from first principles through advanced application with researched explanations, runnable examples, usage tracking, and synchronized animated diagrams. Includes a [15-concept agent-skills lesson](skills/visual-tutor/examples/agent-skills/index.html). | `npx skills add rakeshcheekatimala/skills --skill visual-tutor` |
| [`explorer`](skills/explorer/SKILL.md) | Human-invoked (`/explorer`) technical evaluation: category map, boundaries, shortlisted alternatives, discriminating proof of concept, and paid vs. open source cost flip point. | `npx skills add rakeshcheekatimala/skills --skill explorer` |

### Production Shipping

| Skill | What it does | Install |
|---|---|---|
| [`release-check`](skills/release-check/SKILL.md) | Verify a change, PR or release using each project's own checks. [Quick start and GIF](skills/release-check/README.md) | [Install and start](#install-and-start-release-check) |
| [`deploy-nextjs-opennext-cloudflare`](skills/deploy-nextjs-opennext-cloudflare/SKILL.md) | Configure and verify Next.js App Router apps on Cloudflare Workers via `@opennextjs/cloudflare` with clean build-time vs. runtime secret boundaries and smoke evidence. | `npx skills add rakeshcheekatimala/skills --skill deploy-nextjs-opennext-cloudflare` |

### Writing & Distribution

| Skill | What it does | Install |
|---|---|---|
| [`no-dash-style`](skills/no-dash-style/SKILL.md) | Write or rewrite prose without unnecessary hyphens or em dashes while strictly preserving CLI flags, code, paths, and technical names. | `npx skills add rakeshcheekatimala/skills --skill no-dash-style` |
| [`article-poster-image`](skills/article-poster-image/SKILL.md) | Distill an article or draft into a sharp, accurate social media poster with verbatim typography checks and optional style presets. | `npx skills add rakeshcheekatimala/skills --skill article-poster-image` |

---

## Using installed skills

### Install and start Release Check

Release Check uses your project's existing checks to show whether a change is ready to ship. This example checks that `shout hello` prints `HELLO` and catches a version that prints lowercase even though the command exits successfully.

![Release Check demo showing the Codex prompt, the planned output, a passing run, and a failing run](skills/release-check/assets/release-check-demo.gif)

Install from the catalog root if the skill is missing from Codex.

```sh
npx skills add . --skill release-check --agent codex --global
```

Open your project in a new Codex session. Paste this into **Codex chat**.

```text
$release-check Run full release verification for this project. Show the commands, results, evidence and anything blocking release. Do not deploy.
```

To preview the checks first, send `$release-check Plan the checks for this project without running code.` A plan leaves execution for your next request.

Follow the [Release Check guide](skills/release-check/README.md) to run the example yourself and understand the results.

### Publish a skill to the portfolio

Add the skill and its catalog metadata in the same change. Run `node scripts/build-catalog.mjs` and commit the generated catalog. If the skill has a `README.md`, the website links to it automatically. Set `demoPath` in `catalog.meta.json` when the skill includes a demo.

After each push to `main`, **Validate Skills** checks the public catalog and every skill detail page. It verifies the listing, install command, source, guide and demo links where applicable, and the canonical URL. It allows time for the website cache to refresh and fails if the expected pages still differ. To check the current website yourself, run `python3 scripts/verify-portfolio.py` from this repository.

### Other skills

Invoke a skill explicitly in your agent chat (syntax varies slightly by host, such as `$skill-name` in Codex or `/skill-name` in Cursor and Claude Code):

```text
Use $build-evidence-gated-agent-workflows to design a research and PR-review pipeline with deterministic quality gates.
```

```text
Use $visual-tutor to teach me how the JavaScript event loop works with a runnable example.
```

```text
/explorer for ticket routing models. I need a low-cost option that stays consistent, and I can run a small proof of concept.
```

> `explorer` sets `disable-model-invocation: true`, so it runs only when you invoke it explicitly and never hijacks ambient research questions.

---

## Architecture & quality gates

This repository dogfoods its own engineering standards on every push and pull request (`.github/workflows/validate.yml`):

- **Spec & hygiene validation (`node scripts/validate.mjs`)**: Verifies folder-to-frontmatter naming, `agents/openai.yaml` metadata, `catalog.meta.json` alignment, out-of-root symlinks, hardcoded local paths, and secret patterns.
- **Machine-readable catalog (`catalog.json`)**: Generated from `skills/` and `catalog.meta.json` via `node scripts/build-catalog.mjs` so external consumers (including [rakeshcheekatimala.space/skills](https://rakeshcheekatimala.space/skills)) stay in sync with zero duplication.
- **Automated unit tests**: Runs the core `release-check` tests and `visual-tutor`'s Python test suite (`python3 -m unittest discover -s skills/visual-tutor/scripts -p "test_*.py"`).

### Maintain this catalog

1. Create `skills/<skill-name>/SKILL.md` with YAML frontmatter (`name` matching folder name, concise `description`) and `skills/<skill-name>/agents/openai.yaml`.
2. Add the skill's editorial metadata to `catalog.meta.json`.
3. Regenerate `catalog.json` and run all checks:

```bash
node scripts/build-catalog.mjs
node scripts/validate.mjs
python3 -m unittest discover -s skills/visual-tutor/scripts -p "test_*.py" -v
python3 -m unittest discover -s skills/release-check/scripts -p "test_*.py" -v
npx skills add . --list
```

---

## License

[MIT](LICENSE)

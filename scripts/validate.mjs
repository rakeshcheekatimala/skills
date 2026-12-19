#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { buildCatalog } from "./build-catalog.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");
const SKILLS_DIR = path.join(REPO_ROOT, "skills");
const META_PATH = path.join(REPO_ROOT, "catalog.meta.json");
const CATALOG_PATH = path.join(REPO_ROOT, "catalog.json");

const errors = [];
const warnings = [];

const SECRET_PATTERNS = [
  { id: "private-key", regex: /-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----/ },
  { id: "openai-key", regex: /\bsk-[A-Za-z0-9]{20,}\b/ },
  { id: "github-pat", regex: /\bgh[pousr]_[A-Za-z0-9]{30,}\b/ },
  { id: "aws-key", regex: /\bAKIA[0-9A-Z]{16}\b/ },
];

const LOCAL_PATH_PATTERN = /(?:\/Users\/[A-Za-z0-9._-]+\/|\/home\/[A-Za-z0-9._-]+\/|C:\\Users\\[A-Za-z0-9._-]+\\)/;

function walkAndAudit(dir, skillRoot, slug) {
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  for (const entry of entries) {
    if (entry.name === ".DS_Store" || entry.name === "__pycache__") continue;
    const fullPath = path.join(dir, entry.name);
    const relPath = path.relative(REPO_ROOT, fullPath);

    if (entry.isSymbolicLink()) {
      const target = fs.realpathSync(fullPath);
      if (!target.startsWith(skillRoot + path.sep) && target !== skillRoot) {
        errors.push(`[${slug}] Out-of-root symlink detected: ${relPath} -> ${target}`);
      }
      continue;
    }

    if (entry.isDirectory()) {
      walkAndAudit(fullPath, skillRoot, slug);
      continue;
    }

    const ext = path.extname(entry.name).toLowerCase();
    if ([".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".woff", ".woff2"].includes(ext)) {
      continue;
    }

    const content = fs.readFileSync(fullPath, "utf8");
    const lines = content.split(/\r?\n/);

    lines.forEach((line, idx) => {
      for (const pattern of SECRET_PATTERNS) {
        if (pattern.regex.test(line)) {
          errors.push(`[${slug}] Possible secret (${pattern.id}) at ${relPath}:${idx + 1}`);
        }
      }
      if (LOCAL_PATH_PATTERN.test(line)) {
        errors.push(`[${slug}] Hardcoded local user path at ${relPath}:${idx + 1}`);
      }
    });
  }
}

function main() {
  if (!fs.existsSync(SKILLS_DIR)) {
    errors.push("Missing skills/ directory at repository root.");
  }

  const meta = JSON.parse(fs.readFileSync(META_PATH, "utf8"));
  const categoryIds = new Set((meta.categories || []).map((c) => c.id));

  const skillDirs = fs
    .readdirSync(SKILLS_DIR, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && !entry.name.startsWith("."))
    .map((entry) => entry.name)
    .sort();

  const metaSlugs = new Set(Object.keys(meta.skills || {}));

  for (const slug of skillDirs) {
    const skillRoot = path.join(SKILLS_DIR, slug);
    const skillMdPath = path.join(skillRoot, "SKILL.md");
    const openAiPath = path.join(skillRoot, "agents", "openai.yaml");

    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug) || slug.length > 64) {
      errors.push(`[${slug}] Folder name must be lowercase kebab-case (1-64 chars).`);
    }

    if (!fs.existsSync(skillMdPath)) {
      errors.push(`[${slug}] Missing SKILL.md.`);
      continue;
    }

    if (!fs.existsSync(openAiPath)) {
      warnings.push(`[${slug}] Missing agents/openai.yaml.`);
    }

    if (!metaSlugs.has(slug)) {
      errors.push(`[${slug}] Missing entry in catalog.meta.json.`);
    } else {
      const entry = meta.skills[slug];
      if (!categoryIds.has(entry.category)) {
        errors.push(`[${slug}] Unknown category "${entry.category}" in catalog.meta.json.`);
      }
      if (entry.demoPath && !fs.existsSync(path.join(REPO_ROOT, entry.demoPath))) {
        errors.push(`[${slug}] demoPath does not exist: ${entry.demoPath}`);
      }
    }

    walkAndAudit(skillRoot, skillRoot, slug);
  }

  for (const slug of metaSlugs) {
    if (!skillDirs.includes(slug)) {
      errors.push(`[${slug}] Present in catalog.meta.json but missing under skills/${slug}/.`);
    }
  }

  let catalog;
  try {
    catalog = buildCatalog();
    for (const skill of catalog.skills) {
      if (skill.name !== skill.slug) {
        errors.push(`[${skill.slug}] SKILL.md frontmatter name "${skill.name}" does not match folder name.`);
      }
      if (!skill.description || skill.description.length < 20) {
        errors.push(`[${skill.slug}] SKILL.md description is missing or too short.`);
      }
      if (skill.anatomy.skillMdLines > 500) {
        warnings.push(`[${skill.slug}] SKILL.md has ${skill.anatomy.skillMdLines} lines; consider moving detail to references/.`);
      }
    }
  } catch (err) {
    errors.push(`Catalog build failed: ${err.message}`);
  }

  if (catalog && fs.existsSync(CATALOG_PATH)) {
    const expected = JSON.stringify(catalog, null, 2) + "\n";
    const actual = fs.readFileSync(CATALOG_PATH, "utf8");
    if (actual !== expected) {
      errors.push("catalog.json is out of sync with skills/ and catalog.meta.json. Run: node scripts/build-catalog.mjs");
    }
  } else if (catalog) {
    errors.push("catalog.json does not exist. Run: node scripts/build-catalog.mjs");
  }

  if (warnings.length > 0) {
    console.warn("Warnings:");
    for (const w of warnings) console.warn(`  - ${w}`);
  }

  if (errors.length > 0) {
    console.error("Validation FAILED:");
    for (const e of errors) console.error(`  - ${e}`);
    process.exit(1);
  }

  console.log(`Validation PASSED for ${skillDirs.length} skills (0 errors, ${warnings.length} warnings).`);
}

main();

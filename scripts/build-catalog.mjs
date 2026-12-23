#!/usr/bin/env node

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..");
const SKILLS_DIR = path.join(REPO_ROOT, "skills");
const META_PATH = path.join(REPO_ROOT, "catalog.meta.json");
const OUTPUT_PATH = path.join(REPO_ROOT, "catalog.json");

function parseFrontmatter(markdown) {
  const match = markdown.match(/^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/);
  if (!match) {
    throw new Error("Missing YAML frontmatter delimited by ---");
  }

  const lines = match[1].split(/\r?\n/);
  const data = {};
  let currentKey = null;
  let blockMode = null;
  let blockLines = [];

  function flushBlock() {
    if (currentKey && blockMode) {
      const joined =
        blockMode.startsWith(">")
          ? blockLines.map((line) => line.trim()).join(" ")
          : blockLines.join("\n");
      data[currentKey] = joined.trim();
      currentKey = null;
      blockMode = null;
      blockLines = [];
    }
  }

  for (const line of lines) {
    if (blockMode) {
      if (line.startsWith("  ") || line.startsWith("\t") || line.trim() === "") {
        blockLines.push(line.replace(/^\s{2}/, ""));
        continue;
      }
      flushBlock();
    }

    if (!line.trim() || line.trim().startsWith("#")) continue;

    const kv = line.match(/^([A-Za-z0-9_-]+):\s*(.*)$/);
    if (!kv) {
      throw new Error(`Unable to parse frontmatter line: ${line}`);
    }

    const [, key, rawValue] = kv;
    if (rawValue === ">-" || rawValue === ">" || rawValue === "|-" || rawValue === "|") {
      currentKey = key;
      blockMode = rawValue;
      blockLines = [];
    } else if (rawValue === "true") {
      data[key] = true;
    } else if (rawValue === "false") {
      data[key] = false;
    } else {
      data[key] = rawValue.replace(/^["']|["']$/g, "").trim();
    }
  }

  flushBlock();
  return data;
}

function parseOpenAiYaml(yamlText) {
  const result = {};
  for (const line of yamlText.split(/\r?\n/)) {
    const match = line.match(/^\s{2}([a-z_]+):\s*"(.*)"\s*$/);
    if (match) {
      result[match[1]] = match[2];
    }
  }
  return result;
}

function listFilesRecursive(dir, baseDir = dir) {
  if (!fs.existsSync(dir)) return [];
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  const files = [];
  for (const entry of entries) {
    if (entry.name === ".DS_Store" || entry.name === "__pycache__") continue;
    const fullPath = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      files.push(...listFilesRecursive(fullPath, baseDir));
    } else {
      files.push(path.relative(baseDir, fullPath).split(path.sep).join("/"));
    }
  }
  return files.sort();
}

export function buildCatalog() {
  const meta = JSON.parse(fs.readFileSync(META_PATH, "utf8"));
  const skillDirs = fs
    .readdirSync(SKILLS_DIR, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && !entry.name.startsWith("."))
    .map((entry) => entry.name)
    .sort();

  const skills = skillDirs.map((slug) => {
    const skillDir = path.join(SKILLS_DIR, slug);
    const skillMdPath = path.join(skillDir, "SKILL.md");
    const openAiYamlPath = path.join(skillDir, "agents", "openai.yaml");

    const skillMd = fs.readFileSync(skillMdPath, "utf8");
    const frontmatter = parseFrontmatter(skillMd);
    const openAi = fs.existsSync(openAiYamlPath)
      ? parseOpenAiYaml(fs.readFileSync(openAiYamlPath, "utf8"))
      : {};

    const skillMeta = meta.skills[slug];
    if (!skillMeta) {
      throw new Error(`Missing metadata entry in catalog.meta.json for skill "${slug}"`);
    }

    const references = listFilesRecursive(path.join(skillDir, "references"));
    const scripts = listFilesRecursive(path.join(skillDir, "scripts"));
    const assets = listFilesRecursive(path.join(skillDir, "assets"));
    const examples = listFilesRecursive(path.join(skillDir, "examples"));
    const testScripts = scripts.filter((f) => /(^|\/)test_|\.test\./.test(f));

    const lineCount = skillMd.split(/\r?\n/).length;
    const approxTokens = Math.round(skillMd.length / 4);

    return {
      slug,
      name: frontmatter.name,
      displayName: openAi.display_name || frontmatter.name,
      shortDescription: openAi.short_description || frontmatter.description,
      description: frontmatter.description,
      defaultPrompt: openAi.default_prompt || `Use $${slug}`,
      invocation: frontmatter["disable-model-invocation"] ? "human-only" : "auto-or-explicit",
      category: skillMeta.category,
      order: skillMeta.order,
      featured: Boolean(skillMeta.featured),
      painSolved: skillMeta.painSolved,
      keyPrinciple: skillMeta.keyPrinciple,
      tags: skillMeta.tags || [],
      demoPath: skillMeta.demoPath || null,
      guidePath: fs.existsSync(path.join(skillDir, "README.md")) ? `skills/${slug}/README.md` : null,
      installCommand: `npx skills add ${meta.repository} --skill ${slug}`,
      skillPath: `skills/${slug}/SKILL.md`,
      anatomy: {
        skillMdLines: lineCount,
        approxTokens,
        references,
        scripts: scripts.filter((f) => !testScripts.includes(f)),
        testScripts,
        assets,
        hasExamples: examples.length > 0,
      },
    };
  });

  skills.sort((a, b) => a.order - b.order || a.slug.localeCompare(b.slug));

  return {
    schemaVersion: 1,
    repository: meta.repository,
    website: meta.website,
    author: meta.author,
    thesis: meta.thesis,
    categories: meta.categories,
    skillCount: skills.length,
    skills,
    caseStudies: meta.caseStudies || [],
  };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const checkMode = process.argv.includes("--check");
  const catalog = buildCatalog();
  const rendered = JSON.stringify(catalog, null, 2) + "\n";

  if (checkMode) {
    if (!fs.existsSync(OUTPUT_PATH)) {
      console.error("FAIL: catalog.json does not exist. Run: node scripts/build-catalog.mjs");
      process.exit(1);
    }
    const existing = fs.readFileSync(OUTPUT_PATH, "utf8");
    if (existing !== rendered) {
      console.error("FAIL: catalog.json is out of date. Run: node scripts/build-catalog.mjs");
      process.exit(1);
    }
    console.log(`PASS: catalog.json is up to date (${catalog.skillCount} skills).`);
  } else {
    fs.writeFileSync(OUTPUT_PATH, rendered, "utf8");
    console.log(`Generated catalog.json with ${catalog.skillCount} skills.`);
  }
}

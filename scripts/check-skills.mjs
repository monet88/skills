import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');

function walkFiles(dir, predicate, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      if (entry.name === 'node_modules' || entry.name === '.git' || entry.name === '__pycache__') continue;
      walkFiles(full, predicate, out);
    } else if (predicate(full)) {
      out.push(full);
    }
  }
  return out;
}

function parseFrontmatter(content) {
  const m = content.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!m) return null;
  const meta = {};
  for (const line of m[1].split(/\r?\n/)) {
    const idx = line.indexOf(':');
    if (idx === -1) continue;
    const k = line.slice(0, idx).trim();
    const v = line.slice(idx + 1).trim().replace(/^["']|["']$/g, '');
    if (k && v) meta[k] = v;
  }
  return { meta, body: content.slice(m[0].length) };
}

function findPython() {
  for (const cmd of [process.env.PYTHON, 'python', 'python3'].filter(Boolean)) {
    try {
      execFileSync(cmd, ['--version'], { stdio: 'ignore' });
      return cmd;
    } catch {
      // try next candidate
    }
  }
  return null;
}

function escapeRegex(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

const errors = [];
const skillsDir = path.join(REPO_ROOT, 'skills');
const skillFolders = fs.existsSync(skillsDir)
  ? fs.readdirSync(skillsDir, { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name)
  : [];

let checkedSkills = 0;
let checkedGlossaries = 0;

for (const name of skillFolders) {
  const skillDir = path.join(skillsDir, name);
  const skillMd = path.join(skillDir, 'SKILL.md');
  if (!fs.existsSync(skillMd)) {
    errors.push(`${path.relative(REPO_ROOT, skillDir)}: missing SKILL.md`);
    continue;
  }
  checkedSkills += 1;
  const content = fs.readFileSync(skillMd, 'utf8');
  const parsed = parseFrontmatter(content);
  if (!parsed || !parsed.meta.name || !parsed.meta.description) {
    errors.push(`${path.relative(REPO_ROOT, skillMd)}: invalid or incomplete YAML frontmatter (requires name and description)`);
  }

  const glossaryMd = path.join(skillDir, 'GLOSSARY.md');
  if (fs.existsSync(glossaryMd) && parsed) {
    checkedGlossaries += 1;
    const gText = fs.readFileSync(glossaryMd, 'utf8');
    for (const line of gText.split(/\r?\n/)) {
      const am = line.match(/^_Avoid_:\s*(.+)$/i);
      if (!am) continue;
      for (const rawPhrase of am[1].split(',')) {
        const phrase = rawPhrase.trim();
        if (!phrase) continue;
        const rx = new RegExp(`\\b${escapeRegex(phrase)}\\b`, 'i');
        if (rx.test(parsed.body)) {
          errors.push(`${path.relative(REPO_ROOT, skillMd)}: contains GLOSSARY.md _Avoid_ term "${phrase}"`);
        }
      }
    }
  }
}

const mjsFiles = [
  ...walkFiles(path.join(REPO_ROOT, 'tests'), (p) => p.endsWith('.mjs')),
  ...walkFiles(path.join(REPO_ROOT, 'scripts'), (p) => p.endsWith('.mjs')),
];
for (const file of mjsFiles) {
  try {
    execFileSync(process.execPath, ['--check', file], { stdio: 'pipe' });
  } catch (err) {
    errors.push(`${path.relative(REPO_ROOT, file)}: node --check failed: ${String(err.stderr || err.message).trim()}`);
  }
}

const pyFiles = walkFiles(skillsDir, (p) => p.endsWith('.py'));
const pythonCmd = findPython();
let checkedPy = 0;
if (pythonCmd && pyFiles.length > 0) {
  for (const file of pyFiles) {
    checkedPy += 1;
    try {
      execFileSync(pythonCmd, ['-X', 'utf8', '-B', '-m', 'py_compile', file], { stdio: 'pipe' });
    } catch (err) {
      errors.push(`${path.relative(REPO_ROOT, file)}: py_compile failed: ${String(err.stderr || err.message).trim()}`);
    }
  }
}

// Anti-rot snapshot (#26): two-way agreement between the four skill selectors'
// cited upstream trunks/names and the pinned offline snapshot
// (scripts/selector-snapshot.json). Refresh procedure (re-derive from live
// catalogs as a reviewed change; this check itself never uses the network):
// docs/selector-snapshot-refresh.md
let checkedSnapshot = 0;
const snapshotPath = path.join(REPO_ROOT, 'scripts', 'selector-snapshot.json');
const snapshotRel = 'scripts/selector-snapshot.json';
const refreshDoc = 'docs/selector-snapshot-refresh.md';
if (!fs.existsSync(snapshotPath)) {
  errors.push(`${snapshotRel}: missing selector snapshot (see ${refreshDoc})`);
} else {
  let snapshot = null;
  try {
    snapshot = JSON.parse(fs.readFileSync(snapshotPath, 'utf8'));
  } catch (err) {
    errors.push(`${snapshotRel}: invalid JSON: ${err.message}`);
  }
  if (snapshot) {
    const nameCandidate = /^-?[a-z0-9]+(?:-[a-z0-9]*)*\*?$/;
    const trunkCandidate = /^[A-Za-z0-9][A-Za-z0-9-]*\/[A-Za-z0-9][A-Za-z0-9.-]*$/;
    for (const [sel, entry] of Object.entries(snapshot.selectors || {})) {
      const rel = `skills/${sel}/SKILL.md`;
      const full = path.join(REPO_ROOT, 'skills', sel, 'SKILL.md');
      if (!fs.existsSync(full)) {
        errors.push(`${rel}: listed in ${snapshotRel} but SKILL.md is missing`);
        continue;
      }
      const text = fs.readFileSync(full, 'utf8');
      const spans = [...text.matchAll(/`([^`\n]+)`/g)].map((m) => m[1].trim());
      const citedTrunks = new Set(spans.filter((s) => trunkCandidate.test(s)));
      const citedNames = new Set(spans.filter((s) => nameCandidate.test(s)));
      const requiredNames = new Set([
        ...Object.values(entry.skills || {}).flat(),
        ...(entry.prefixGlobs || []),
        ...(entry.abbreviations || []),
        ...(entry.folderTraps || []),
      ]);
      const accounted = new Set([...requiredNames, ...(entry.ignoredTokens || [])]);
      checkedSnapshot += (entry.trunks || []).length + requiredNames.size;
      for (const trunk of citedTrunks) {
        if (!(entry.trunks || []).includes(trunk)) {
          errors.push(`${rel}: cites trunk "${trunk}" not in ${snapshotRel} (see ${refreshDoc})`);
        }
      }
      for (const name of citedNames) {
        if (!accounted.has(name)) {
          errors.push(`${rel}: cites name "${name}" not in ${snapshotRel} (see ${refreshDoc})`);
        }
      }
      const present = (lit) => new RegExp(`(?<![a-z0-9-])${escapeRegex(lit)}(?![a-z0-9-])`).test(text);
      for (const trunk of entry.trunks || []) {
        if (!citedTrunks.has(trunk)) {
          errors.push(`${rel}: snapshot trunk "${trunk}" is no longer cited (update selector and snapshot together; see ${refreshDoc})`);
        }
      }
      for (const name of requiredNames) {
        if (!present(name)) {
          errors.push(`${rel}: snapshot name "${name}" is no longer cited (update selector and snapshot together; see ${refreshDoc})`);
        }
      }
    }
  }
}

if (errors.length > 0) {
  for (const e of errors) console.error(`ERROR: ${e}`);
  process.exit(1);
}

console.log(`check-skills PASS: ${checkedSkills} skills, ${checkedGlossaries} glossaries, ${mjsFiles.length} mjs, ${checkedPy}/${pyFiles.length} py, ${checkedSnapshot} snapshot entries`);

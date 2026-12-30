import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkSelectorSnapshotAgainstSelectors } from './selector-snapshot-check.mjs';
import { DEFAULT_GLOBAL_DIR, checkGlobalDrift } from './sync-global.mjs';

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
let checkedPySelf = 0;
if (pythonCmd && pyFiles.length > 0) {
  for (const file of pyFiles) {
    checkedPy += 1;
    try {
      execFileSync(pythonCmd, ['-X', 'utf8', '-B', '-m', 'py_compile', file], { stdio: 'pipe' });
    } catch (err) {
      errors.push(`${path.relative(REPO_ROOT, file)}: py_compile failed: ${String(err.stderr || err.message).trim()}`);
      continue;
    }
    const src = fs.readFileSync(file, 'utf8');
    const flag = src.includes('--self-check') ? '--self-check' : (src.includes('--self-test') ? '--self-test' : null);
    if (flag) {
      checkedPySelf += 1;
      try {
        execFileSync(pythonCmd, ['-X', 'utf8', '-B', file, flag], { stdio: 'pipe' });
      } catch (err) {
        errors.push(`${path.relative(REPO_ROOT, file)} ${flag} failed: ${String(err.stderr || err.stdout || err.message).trim()}`);
      }
    }
  }
}

// Anti-rot snapshot (#26, helper extracted #29): two-way agreement between
// the four skill selectors' cited upstream trunks/names and the pinned
// offline snapshot; logic lives in scripts/selector-snapshot-check.mjs.
let checkedSnapshotEntryCount = 0;
let snapshotDate = null;
try {
  const snapshotCheckResult = checkSelectorSnapshotAgainstSelectors(REPO_ROOT);
  errors.push(...snapshotCheckResult.snapshotErrors);
  checkedSnapshotEntryCount = snapshotCheckResult.checkedSnapshotEntryCount;
  snapshotDate = snapshotCheckResult.snapshotDate;
} catch (err) {
  errors.push(`scripts/selector-snapshot.json: snapshot check crashed: ${err instanceof Error ? err.message : String(err)}`);
}

// Global ~/.agents/skills drift check (skips gracefully in CI / when ~/.agents/skills is absent).
let globalDriftSummary = 'global skipped';
if (process.env.SKIP_GLOBAL_DRIFT !== '1') {
  const driftResult = checkGlobalDrift(REPO_ROOT, DEFAULT_GLOBAL_DIR);
  if (!driftResult.skipped) {
    if (driftResult.driftErrors.length > 0) {
      errors.push(...driftResult.driftErrors);
      errors.push('Global skill drift detected: run `npm run sync:global` (repo -> global) or `npm run sync:global -- --from-global` (global -> repo)');
    } else {
      globalDriftSummary = `global synced (${driftResult.checkedSkills} skills)`;
    }
  }
}

if (errors.length > 0) {
  for (const e of errors) console.error(`ERROR: ${e}`);
  process.exit(1);
}

console.log(`check-skills PASS: ${checkedSkills} skills, ${checkedGlossaries} glossaries, ${mjsFiles.length} mjs, ${checkedPy}/${pyFiles.length} py (${checkedPySelf} self-check), ${checkedSnapshotEntryCount} snapshot entries (snapshot ${snapshotDate}), ${globalDriftSummary}`);

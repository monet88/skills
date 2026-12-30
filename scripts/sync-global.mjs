import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
export const REPO_ROOT = path.resolve(__dirname, '..');
export const DEFAULT_GLOBAL_DIR = process.env.AGENTS_SKILLS_DIR || path.join(os.homedir(), '.agents', 'skills');

const SKIP_DIRS = new Set([
  '.git',
  '.github',
  '.mypy_cache',
  '.pytest_cache',
  '.venv',
  '__pycache__',
  'node_modules',
  'runs',
  'test',
  'tests',
]);
const SKIP_FILES = new Set(['.DS_Store', '.gitignore', 'Thumbs.db']);

function walkSkillFiles(rootDir, baseDir = rootDir, out = new Map()) {
  if (!fs.existsSync(rootDir)) return out;
  for (const entry of fs.readdirSync(rootDir, { withFileTypes: true })) {
    const full = path.join(rootDir, entry.name);
    if (entry.isDirectory()) {
      if (SKIP_DIRS.has(entry.name)) continue;
      walkSkillFiles(full, baseDir, out);
    } else if (entry.isFile()) {
      if (SKIP_FILES.has(entry.name) || entry.name.endsWith('.pyc')) continue;
      const rel = path.relative(baseDir, full).replace(/\\/g, '/');
      out.set(rel, full);
    }
  }
  return out;
}

function filesEqual(pathA, pathB) {
  const bufA = fs.readFileSync(pathA);
  const bufB = fs.readFileSync(pathB);
  if (bufA.equals(bufB)) return true;
  if (!bufA.includes(0) && !bufB.includes(0)) {
    return bufA.toString('utf8').replace(/\r\n/g, '\n') === bufB.toString('utf8').replace(/\r\n/g, '\n');
  }
  return false;
}

function listSkillDirs(dir) {
  if (!fs.existsSync(dir)) return [];
  return fs
    .readdirSync(dir, { withFileTypes: true })
    .filter((d) => d.isDirectory())
    .map((d) => d.name)
    .sort();
}

export function checkGlobalDrift(repoRoot = REPO_ROOT, globalDir = DEFAULT_GLOBAL_DIR, opts = {}) {
  if (!globalDir || !fs.existsSync(globalDir)) {
    return { skipped: true, checkedSkills: 0, driftErrors: [], globalDir };
  }
  const repoSkillsDir = path.join(repoRoot, 'skills');
  const filter = opts.skills && opts.skills.length > 0 ? new Set(opts.skills) : null;
  const repoSkills = listSkillDirs(repoSkillsDir).filter((name) => !filter || filter.has(name));

  let checkedSkills = 0;
  const driftErrors = [];

  for (const name of repoSkills) {
    const repoSkillDir = path.join(repoSkillsDir, name);
    const globalSkillDir = path.join(globalDir, name);
    if (!fs.existsSync(globalSkillDir) || !fs.statSync(globalSkillDir).isDirectory()) continue;

    checkedSkills += 1;
    const repoFiles = walkSkillFiles(repoSkillDir);
    const globalFiles = walkSkillFiles(globalSkillDir);
    const allRels = [...new Set([...repoFiles.keys(), ...globalFiles.keys()])].sort();

    for (const rel of allRels) {
      const rPath = repoFiles.get(rel);
      const gPath = globalFiles.get(rel);
      if (rPath && gPath) {
        if (!filesEqual(rPath, gPath)) {
          driftErrors.push(`skills/${name}/${rel}: differs from global (${path.join(globalDir, name, rel)})`);
        }
      } else if (rPath && !gPath) {
        driftErrors.push(`skills/${name}/${rel}: missing in global (${path.join(globalDir, name, rel)})`);
      } else if (!rPath && gPath) {
        driftErrors.push(`skills/${name}/${rel}: present in global (${path.join(globalDir, name, rel)}) but missing in repo`);
      }
    }
  }

  return { skipped: false, checkedSkills, driftErrors, globalDir };
}

export function syncSkills(repoRoot = REPO_ROOT, globalDir = DEFAULT_GLOBAL_DIR, opts = {}) {
  const direction = opts.direction || 'to-global';
  const dryRun = Boolean(opts.dryRun);
  const all = Boolean(opts.all);
  const requested = opts.skills || [];
  const repoSkillsDir = path.join(repoRoot, 'skills');

  let targetSkills;
  if (requested.length > 0) {
    targetSkills = [...requested];
  } else {
    const repoSkills = listSkillDirs(repoSkillsDir);
    if (direction === 'to-global' && all) {
      targetSkills = repoSkills;
    } else {
      targetSkills = repoSkills.filter((name) => {
        const gd = path.join(globalDir, name);
        return fs.existsSync(gd) && fs.statSync(gd).isDirectory();
      });
    }
  }

  const copied = [];
  const extraInDest = [];
  const skillsTouched = new Set();

  for (const name of targetSkills) {
    const srcDir = direction === 'to-global' ? path.join(repoSkillsDir, name) : path.join(globalDir, name);
    const dstDir = direction === 'to-global' ? path.join(globalDir, name) : path.join(repoSkillsDir, name);
    if (!fs.existsSync(srcDir) || !fs.statSync(srcDir).isDirectory()) {
      throw new Error(`Source skill directory not found: ${srcDir}`);
    }
    const srcFiles = walkSkillFiles(srcDir);
    const dstFiles = walkSkillFiles(dstDir);
    for (const [rel, srcFile] of srcFiles.entries()) {
      const dstFile = path.join(dstDir, ...rel.split('/'));
      if (fs.existsSync(dstFile) && filesEqual(srcFile, dstFile)) continue;
      if (!dryRun) {
        fs.mkdirSync(path.dirname(dstFile), { recursive: true });
        fs.copyFileSync(srcFile, dstFile);
      }
      copied.push({ skill: name, rel, src: srcFile, dst: dstFile });
      skillsTouched.add(name);
    }
    for (const rel of dstFiles.keys()) {
      if (!srcFiles.has(rel)) {
        extraInDest.push({ skill: name, rel, dst: dstFiles.get(rel) });
      }
    }
  }

  return { direction, dryRun, copied, extraInDest, skillsTouched: [...skillsTouched].sort(), globalDir };
}

function requireFlagValue(argv, idx, flag) {
  const val = argv[idx + 1];
  if (!val || val.startsWith('-')) {
    throw new Error(`Missing value for ${flag}`);
  }
  return val;
}

function parseArgs(argv) {
  const opts = {
    mode: 'sync',
    direction: 'to-global',
    all: false,
    dryRun: false,
    skills: [],
    globalDir: DEFAULT_GLOBAL_DIR,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--check') opts.mode = 'check';
    else if (arg === '--to-global') opts.direction = 'to-global';
    else if (arg === '--from-global') opts.direction = 'from-global';
    else if (arg === '--all') opts.all = true;
    else if (arg === '--dry-run') opts.dryRun = true;
    else if (arg === '--skill') {
      const skillName = requireFlagValue(argv, i, '--skill');
      i += 1;
      if (skillName === '.' || skillName === '..' || !/^[A-Za-z0-9._-]+$/.test(skillName)) {
        throw new Error(`Invalid skill name: ${skillName}`);
      }
      opts.skills.push(skillName);
    } else if (arg === '--global-dir') {
      opts.globalDir = path.resolve(requireFlagValue(argv, i, '--global-dir'));
      i += 1;
    } else if (arg === '-h' || arg === '--help') {
      console.log(
        'Usage: node scripts/sync-global.mjs [--to-global | --from-global | --check] [--all] [--dry-run] [--skill <name>] [--global-dir <dir>]'
      );
      process.exit(0);
    } else {
      throw new Error(`Unknown argument: ${arg}`);
    }
  }
  return opts;
}

if (process.argv[1] && path.resolve(process.argv[1]) === __filename) {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.mode === 'check') {
    const res = checkGlobalDrift(REPO_ROOT, opts.globalDir, { skills: opts.skills });
    if (res.skipped) {
      console.log(`sync-global CHECK SKIPPED: ${res.globalDir} does not exist`);
      process.exit(0);
    }
    if (res.driftErrors.length > 0) {
      for (const err of res.driftErrors) console.error(`DRIFT: ${err}`);
      console.error('Fix: run `npm run sync:global` (repo -> global) or `npm run sync:global -- --from-global` (global -> repo)');
      process.exit(1);
    }
    console.log(`sync-global CHECK PASS: ${res.checkedSkills} skills in sync with ${res.globalDir}`);
    process.exit(0);
  }

  const res = syncSkills(REPO_ROOT, opts.globalDir, opts);
  const tag = res.dryRun ? 'DRY-RUN' : 'SYNCED';
  if (res.copied.length === 0) {
    console.log(`sync-global ${tag} (${res.direction}): already in sync (${res.globalDir})`);
  } else {
    for (const item of res.copied) {
      console.log(`${tag} [${res.direction}] ${item.skill}/${item.rel}`);
    }
    console.log(`sync-global ${tag}: ${res.copied.length} file(s) across ${res.skillsTouched.length} skill(s)`);
  }
  for (const extra of res.extraInDest) {
    console.warn(`WARN [${res.direction}] extra file only in destination (not deleted): ${extra.skill}/${extra.rel}`);
  }
}

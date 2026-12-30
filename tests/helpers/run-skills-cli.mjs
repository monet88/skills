import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const LOCAL_SKILLS_BIN = path.join(REPO_ROOT, 'node_modules', 'skills', 'bin', 'cli.mjs');

export function runSkillsCli(args, options = {}) {
  const execOpts = { encoding: 'utf8', timeout: 30000, ...options };
  if (fs.existsSync(LOCAL_SKILLS_BIN)) {
    return execFileSync(process.execPath, [LOCAL_SKILLS_BIN, ...args], execOpts);
  }
  return execFileSync('npx', ['skills', ...args], {
    ...execOpts,
    shell: process.platform === 'win32',
  });
}

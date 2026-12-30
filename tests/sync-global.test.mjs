import { test, describe, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkGlobalDrift, syncSkills } from '../scripts/sync-global.mjs';

const SYNC_SCRIPT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', 'scripts', 'sync-global.mjs');

describe('sync-global & drift check', () => {
  let tmpRoot;

  before(() => {
    tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'sync-global-test-'));
  });

  after(() => {
    if (tmpRoot && fs.existsSync(tmpRoot)) {
      fs.rmSync(tmpRoot, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
    }
  });

  test('skips gracefully when global skills directory does not exist', () => {
    const repo = path.join(tmpRoot, 'repo-skip');
    fs.mkdirSync(path.join(repo, 'skills', 'demo'), { recursive: true });
    fs.writeFileSync(path.join(repo, 'skills', 'demo', 'SKILL.md'), 'hello\n');

    const res = checkGlobalDrift(repo, path.join(tmpRoot, 'does-not-exist'));
    assert.equal(res.skipped, true);
    assert.deepEqual(res.driftErrors, []);
  });

  test('detects content and missing-file drift while ignoring CRLF and runtime/dev folders', () => {
    const repo = path.join(tmpRoot, 'repo-drift');
    const glob = path.join(tmpRoot, 'glob-drift');
    fs.mkdirSync(path.join(repo, 'skills', 'alpha', 'runs'), { recursive: true });
    fs.mkdirSync(path.join(repo, 'skills', 'alpha', 'test'), { recursive: true });
    fs.mkdirSync(path.join(glob, 'alpha', 'agents'), { recursive: true });

    // CRLF vs LF should NOT trigger drift
    fs.writeFileSync(path.join(repo, 'skills', 'alpha', 'SKILL.md'), 'line1\r\nline2\r\n');
    fs.writeFileSync(path.join(glob, 'alpha', 'SKILL.md'), 'line1\nline2\n');
    // Ignored dev/runtime folders should NOT trigger drift
    fs.writeFileSync(path.join(repo, 'skills', 'alpha', 'runs', 'log.txt'), 'run\n');
    fs.writeFileSync(path.join(repo, 'skills', 'alpha', 'test', 't.py'), 'pass\n');
    // Missing openai.yaml in repo SHOULD trigger drift
    fs.writeFileSync(path.join(glob, 'alpha', 'agents', 'openai.yaml'), 'interface:\n  display_name: Alpha\n');

    const res1 = checkGlobalDrift(repo, glob);
    assert.equal(res1.skipped, false);
    assert.equal(res1.checkedSkills, 1);
    assert.equal(res1.driftErrors.length, 1);
    assert.match(res1.driftErrors[0], /agents\/openai\.yaml/);

    // Sync from global -> repo resolves missing openai.yaml
    const pulled = syncSkills(repo, glob, { direction: 'from-global' });
    assert.equal(pulled.copied.length, 1);
    assert.deepEqual(checkGlobalDrift(repo, glob).driftErrors, []);

    // Edit repo SKILL.md -> drift detected -> sync to-global resolves it
    fs.writeFileSync(path.join(repo, 'skills', 'alpha', 'SKILL.md'), 'line1\nupdated\n');
    const res2 = checkGlobalDrift(repo, glob);
    assert.equal(res2.driftErrors.length, 1);
    assert.match(res2.driftErrors[0], /SKILL\.md: differs/);

    const pushed = syncSkills(repo, glob, { direction: 'to-global' });
    assert.equal(pushed.copied.length, 1);
    assert.deepEqual(checkGlobalDrift(repo, glob).driftErrors, []);
  });

  test('CLI rejects invalid --skill names and reports drift exit code', () => {
    const badTraversal = spawnSync(process.execPath, [SYNC_SCRIPT, '--skill', '../escape'], { encoding: 'utf8' });
    assert.notEqual(badTraversal.status, 0);
    assert.match(badTraversal.stderr, /Invalid skill name/);

    const missingVal = spawnSync(process.execPath, [SYNC_SCRIPT, '--skill', '--dry-run'], { encoding: 'utf8' });
    assert.notEqual(missingVal.status, 0);
    assert.match(missingVal.stderr, /Missing value for --skill/);

    const fakeGlobal = path.join(tmpRoot, 'cli-global');
    fs.mkdirSync(path.join(fakeGlobal, 'deslop'), { recursive: true });
    fs.writeFileSync(path.join(fakeGlobal, 'deslop', 'SKILL.md'), 'drifted\n');

    const chk = spawnSync(process.execPath, [SYNC_SCRIPT, '--check', '--skill', 'deslop', '--global-dir', fakeGlobal], {
      encoding: 'utf8',
    });
    assert.equal(chk.status, 1);
    assert.match(chk.stderr, /DRIFT: skills\/deslop\/SKILL\.md/);
  });
});

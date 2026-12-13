import { test, describe, before, after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkSelectorSnapshotAgainstSelectors, isPresentAsWholeWord } from '../scripts/selector-snapshot-check.mjs';

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

describe('selector-snapshot-check', () => {
  let tempDir;

  before(() => {
    tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'selector-snapshot-'));
  });

  after(() => {
    if (tempDir && fs.existsSync(tempDir)) {
      fs.rmSync(tempDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
    }
  });

  test('isPresentAsWholeWord rejects dotted and underscored tokens', () => {
    assert.equal(isPresentAsWholeWord('uv', 'use uv.lock and my_uv here'), false);
    assert.equal(isPresentAsWholeWord('uv', 'use uv here'), true);
  });

  test('fails when a *-skill-selector directory is missing from snapshot.selectors', () => {
    const root = path.join(tempDir, 'missing-key');
    fs.mkdirSync(path.join(root, 'skills', 'go-skill-selector'), { recursive: true });
    fs.mkdirSync(path.join(root, 'scripts'), { recursive: true });
    fs.mkdirSync(path.join(root, 'docs'), { recursive: true });
    fs.writeFileSync(path.join(root, 'docs', 'refresh.md'), '# refresh\n');
    fs.writeFileSync(path.join(root, 'skills', 'go-skill-selector', 'SKILL.md'), '---\nname: go-skill-selector\ndescription: x\n---\n');
    fs.writeFileSync(
      path.join(root, 'scripts', 'selector-snapshot.json'),
      JSON.stringify({ snapshotDate: '2026-12-13', refreshDoc: 'docs/refresh.md', selectors: {} })
    );

    const res = checkSelectorSnapshotAgainstSelectors(root);
    assert.ok(res.snapshotErrors.some((e) => e.includes('missing selector entry "go-skill-selector"')));
  });

  test('returns clean error on malformed selector entry instead of throwing', () => {
    const root = path.join(tempDir, 'bad-shape');
    fs.mkdirSync(path.join(root, 'skills', 'go-skill-selector'), { recursive: true });
    fs.mkdirSync(path.join(root, 'scripts'), { recursive: true });
    fs.mkdirSync(path.join(root, 'docs'), { recursive: true });
    fs.writeFileSync(path.join(root, 'docs', 'refresh.md'), '# refresh\n');
    fs.writeFileSync(path.join(root, 'skills', 'go-skill-selector', 'SKILL.md'), '---\nname: go-skill-selector\ndescription: x\n---\n');
    fs.writeFileSync(
      path.join(root, 'scripts', 'selector-snapshot.json'),
      JSON.stringify({
        snapshotDate: '2026-12-13',
        refreshDoc: 'docs/refresh.md',
        selectors: { 'go-skill-selector': 'not-an-object' },
      })
    );

    const res = checkSelectorSnapshotAgainstSelectors(root);
    assert.ok(res.snapshotErrors.some((e) => e.includes('must be an object with a "trunks" array')));
  });

  test('passes on real repository root', () => {
    const res = checkSelectorSnapshotAgainstSelectors(REPO_ROOT);
    assert.deepEqual(res.snapshotErrors, []);
    assert.ok(res.checkedSnapshotEntryCount > 0);
  });
});

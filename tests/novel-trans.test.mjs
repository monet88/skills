import { test, describe, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, execSync, spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, '..');
const SKILL_ROOT = path.join(REPO_ROOT, 'skills', 'novel-trans');
const HELPER = path.join(SKILL_ROOT, 'scripts', 'novel_trans.py');
const PYTHON = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const GLOSSARION_ROOT = process.env.GLOSSARION_ROOT || 'F:\\CodeBase\\Glossarion';
const HAS_GLOSSARION = fs.existsSync(path.join(GLOSSARION_ROOT, 'src', 'Chapter_Extractor.py'));

function parseFrontmatter(content) {
  const match = content.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  if (!match) return null;
  const data = {};
  for (const line of match[1].split(/\r?\n/)) {
    const idx = line.indexOf(':');
    if (idx !== -1) {
      const k = line.slice(0, idx).trim();
      let v = line.slice(idx + 1).trim();
      if ((v.startsWith('"') && v.endsWith('"')) || (v.startsWith("'") && v.endsWith("'"))) {
        v = v.slice(1, -1);
      }
      data[k] = v;
    }
  }
  return { data, body: content.slice(match[0].length).trim() };
}

const WORKER_SCRIPT = [
  'import contextlib, io, json, sys',
  `sys.path.insert(0, ${JSON.stringify(path.join(SKILL_ROOT, 'scripts'))})`,
  'import novel_trans',
  'real_out = sys.stdout',
  'for line in sys.stdin:',
  '    line = line.strip()',
  '    if not line: continue',
  '    argv = json.loads(line)',
  '    buf_out, buf_err = io.StringIO(), io.StringIO()',
  '    code = 0',
  '    try:',
  '        with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):',
  '            code = int(novel_trans.main(argv))',
  '    except SystemExit as e:',
  '        code = int(e.code) if isinstance(e.code, int) else 1',
  '    real_out.write(json.dumps({"code": code, "stdout": buf_out.getvalue(), "stderr": buf_err.getvalue()}) + "\\n")',
  '    real_out.flush()',
].join('\n');

function runHelperCli(args) {
  const stdout = execFileSync(PYTHON, ['-X', 'utf8', HELPER, ...args], {
    encoding: 'utf8',
    timeout: 120000,
    stdio: ['ignore', 'pipe', 'pipe'],
    env: { ...process.env, GLOSSARION_ROOT },
  });
  return { code: 0, json: JSON.parse(stdout) };
}

let workerProc = null;
const workerQueue = [];
let workerBuf = '';

function startWorker() {
  let workerStderr = '';
  workerProc = spawn(PYTHON, ['-X', 'utf8', '-u', '-c', WORKER_SCRIPT], {
    env: { ...process.env, GLOSSARION_ROOT },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  workerProc.stderr.setEncoding('utf8');
  workerProc.stderr.on('data', (chunk) => { workerStderr += chunk; });
  workerProc.stdout.setEncoding('utf8');
  workerProc.stdout.on('data', (chunk) => {
    workerBuf += chunk;
    let idx;
    while ((idx = workerBuf.indexOf('\n')) !== -1) {
      const line = workerBuf.slice(0, idx).trim();
      workerBuf = workerBuf.slice(idx + 1);
      if (line && workerQueue.length) {
        workerQueue.shift().resolve(JSON.parse(line));
      }
    }
  });
  const failPending = (err) => {
    while (workerQueue.length) workerQueue.shift().reject(err);
  };
  workerProc.on('error', failPending);
  workerProc.on('exit', (code) => {
    if (workerQueue.length) failPending(new Error(`worker exited (${code}): ${workerStderr}`));
  });
}

function stopWorker() {
  if (workerProc) {
    workerProc.stdin.end();
    workerProc.kill();
    workerProc = null;
  }
}

async function runHelper(args, { allowFail = false } = {}) {
  const res = await new Promise((resolve, reject) => {
    workerQueue.push({ resolve, reject });
    workerProc.stdin.write(JSON.stringify(args) + '\n');
  });
  if (res.code !== 0 && !allowFail) {
    const stderr = String(res.stderr || '').trim();
    throw new Error(`novel_trans failed (code ${res.code})${stderr ? `\n--- helper stderr ---\n${stderr}` : ''}`);
  }
  const stdout = String(res.stdout || '').trim();
  return { code: res.code, json: stdout ? JSON.parse(stdout) : null, stderr: String(res.stderr || '') };
}

function makeParagraphs(prefix, count) {
  return Array.from({ length: count }, (_, i) => `${prefix} paragraph ${i + 1} with enough narrative detail to test length and structure.`).join('\n\n');
}

describe('novel-trans Skill & Zero-Token Helper', () => {
  let tmpRoot;

  before(() => {
    tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'novel-trans-test-'));
    startWorker();
  });

  after(() => {
    stopWorker();
    if (tmpRoot && fs.existsSync(tmpRoot)) {
      fs.rmSync(tmpRoot, { recursive: true, force: true, maxRetries: 10, retryDelay: 100 });
    }
  });

  test('Packaging: npx skills discovers novel-trans and installs into isolated workspace', () => {
    const listOut = execSync(`npx skills add "${REPO_ROOT}" -l`, {
      encoding: 'utf8',
      timeout: 30000,
    });
    assert.match(listOut, /novel-trans/);

    const agentDir = path.join(tmpRoot, 'agent-install');
    fs.mkdirSync(agentDir, { recursive: true });
    execSync(`npx skills add "${REPO_ROOT}" --skill novel-trans --agent antigravity --copy -y`, {
      cwd: agentDir,
      encoding: 'utf8',
      timeout: 30000,
    });

    const installed = path.join(agentDir, '.agents', 'skills', 'novel-trans');
    const skillMd = path.join(installed, 'SKILL.md');
    const openaiYaml = path.join(installed, 'agents', 'openai.yaml');
    const helperPy = path.join(installed, 'scripts', 'novel_trans.py');
    const glossaryMd = path.join(installed, 'GLOSSARY.md');

    assert.ok(fs.existsSync(skillMd), 'SKILL.md must be installed');
    assert.ok(fs.existsSync(openaiYaml), 'agents/openai.yaml must be installed');
    assert.ok(fs.existsSync(helperPy), 'scripts/novel_trans.py must be installed');
    assert.ok(fs.existsSync(glossaryMd), 'GLOSSARY.md must be installed');

    const parsed = parseFrontmatter(fs.readFileSync(skillMd, 'utf8'));
    assert.ok(parsed, 'SKILL.md must have valid YAML frontmatter');
    assert.equal(parsed.data.name, 'novel-trans');
    assert.ok(parsed.data.description && parsed.data.description.length > 20);

    const yamlText = fs.readFileSync(openaiYaml, 'utf8');
    assert.match(yamlText, /display_name:\s*Novel Trans/);
    assert.match(yamlText, /allow_implicit_invocation:\s*true/);
    assert.match(yamlText, /-\s*chatgpt/);
    assert.match(yamlText, /-\s*codex/);
  });

  test('Slice 1: init normalizes txt directory to EPUB, unpacks chapters, and status matches', { skip: !HAS_GLOSSARION && `Glossarion not found at ${GLOSSARION_ROOT}` }, async () => {
    const srcDir = path.join(tmpRoot, 'sample-novel-txt');
    const wsDir = path.join(tmpRoot, 'sample-novel-ws');
    fs.mkdirSync(srcDir, { recursive: true });

    fs.writeFileSync(path.join(srcDir, 'chapter-1.txt'), `Chapter 1: Awakening\n\n#1. Awakening\n\n${makeParagraphs('Feng-er enters the Azure Cloud Sect', 4)}\n`, 'utf8');
    fs.writeFileSync(path.join(srcDir, 'chapter-2.txt'), `Chapter 2: First Trial\n\n#2. First Trial\n\n${makeParagraphs('Old Man Xu watches the courtyard test', 4)}\n`, 'utf8');
    fs.writeFileSync(path.join(srcDir, 'chapter-3.txt'), `Chapter 3: Hidden Sword\n\n#3. Hidden Sword\n\n${makeParagraphs('Bai Ning draws the Frost Blade before Lin Feng in Blood Moon Valley', 4)}\n`, 'utf8');

    const initRes = runHelperCli(['init', '--source', srcDir, '--workspace', wsDir]);
    assert.equal(initRes.json.ok, true);
    assert.equal(initRes.json.total_chapters, 3);
    assert.deepEqual(initRes.json.pending, [1, 2, 3]);
    assert.deepEqual(initRes.json.completed, []);
    assert.ok(fs.existsSync(initRes.json.epub_path), 'Normalized EPUB must exist');
    assert.ok(fs.existsSync(path.join(wsDir, 'metadata.json')), 'metadata.json must be extracted');
    assert.ok(fs.existsSync(path.join(wsDir, '_agent_staging', 'source_chapters.json')), 'source_chapters.json must exist');

    const statusRes = await runHelper(['status', '--workspace', wsDir]);
    assert.equal(statusRes.json.ok, true);
    assert.equal(statusRes.json.total_chapters, 3);
    assert.deepEqual(statusRes.json.pending, [1, 2, 3]);
    assert.deepEqual(statusRes.json.completed, []);
  });

  test('Slice 2: prep-glossary expands placeholders and merge-glossary dedups, records relations, cleans, and audits', { skip: !HAS_GLOSSARION && `Glossarion not found at ${GLOSSARION_ROOT}` }, async () => {
    const wsDir = path.join(tmpRoot, 'sample-novel-ws');
    const promptPath = path.join(tmpRoot, 'glossary_extract_prompt.md');
    const glossaryPath = path.join(wsDir, 'Glossary', 'sample_glossary.csv');

    fs.writeFileSync(
      promptPath,
      [
        'ROLE',
        'Extract entities for {language}.',
        '',
        'ENABLED ENTRY TYPES',
        '{entries}',
        '',
        'COLUMNS',
        '{fields}',
        '{gender_instruction}',
        '{subject_tracking_instruction}',
        '{relations_instruction}',
        '{description_mandatory}',
        '',
        'Do not output anything except the CSV.',
      ].join('\n'),
      'utf8',
    );

    const prepRes = await runHelper(['prep-glossary', '--workspace', wsDir, '--prompt-file', promptPath, '--group-size', '2']);
    assert.equal(prepRes.json.ok, true);
    assert.equal(prepRes.json.groups.length, 2);
    assert.deepEqual(prepRes.json.groups[0].chapters, [1, 2]);
    assert.deepEqual(prepRes.json.groups[1].chapters, [3]);

    const expandedPrompt = fs.readFileSync(prepRes.json.groups[0].prompt_path, 'utf8');
    assert.match(expandedPrompt, /Vietnamese/);
    assert.doesNotMatch(expandedPrompt, /\{(language|fields|gender_instruction|entries|relations_instruction|subject_tracking_instruction|description_mandatory)\}/);

    const csv1 = path.join(tmpRoot, 'frag1.csv');
    const csv2 = path.join(tmpRoot, 'frag2.csv');
    fs.writeFileSync(
      csv1,
      [
        '```csv',
        'type,raw_name,translated_name,gender,description,subtype,translation_mode,aliases,relations',
        'character,Lin Feng,Lâm Phong,Male,Protagonist of the Azure Cloud Sect,cultivator,translate,Feng-er,',
        'organizations,Azure Cloud Sect,Thanh Vân Tông,,Main righteous sect,sect,translate,,',
        'titles,Elder,Trưởng Lão,,Generic sect elder,,translate,,',
        '```',
      ].join('\n'),
      'utf8',
    );
    fs.writeFileSync(
      csv2,
      [
        'type,raw_name,translated_name,gender,description,subtype,translation_mode,aliases,relations',
        'character,Lin Feng,Lâm Phong,Male,Protagonist of the Azure Cloud Sect,cultivator,translate,Feng-er,',
        'character,Bai Ning,Bạch Ninh,Female,Wielder of the Frost Blade,cultivator,translate,,Lin Feng: master',
        'organizations,Azure Cloud Sect,Bích Vân Tông,,Main righteous sect,sect,translate,,',
      ].join('\n'),
      'utf8',
    );

    const merge1 = await runHelper([
      'merge-glossary',
      '--workspace', wsDir,
      '--glossary', glossaryPath,
      '--inputs', `${csv1}:1,${csv2}:3`,
    ]);
    assert.equal(merge1.json.ok, true);
    assert.equal(merge1.json.audit_passed, false);
    assert.ok(merge1.json.conflicts.length > 0, 'Expected conflict for Azure Cloud Sect');
    assert.ok(fs.existsSync(glossaryPath), 'Merged glossary CSV must exist');
    assert.ok(fs.existsSync(merge1.json.relations_tracker_path), 'Relations tracker JSON must exist');

    const tracker = JSON.parse(fs.readFileSync(merge1.json.relations_tracker_path, 'utf8'));
    const trackerText = JSON.stringify(tracker);
    assert.match(trackerText, /Bai Ning/);
    assert.match(trackerText, /master/);

    const glossaryText1 = fs.readFileSync(glossaryPath, 'utf8');
    assert.doesNotMatch(glossaryText1, /\* Elder =/, 'Bare honorific Elder must be cleaned');

    // Resolve conflict and re-merge cleanly
    fs.writeFileSync(
      csv2,
      [
        'type,raw_name,translated_name,gender,description,subtype,translation_mode,aliases,relations',
        'character,Bai Ning,Bạch Ninh,Female,Wielder of the Frost Blade,cultivator,translate,,Lin Feng: master',
        'items,Frost Blade,Hàn Băng Đao,,Cold-attribute blade,weapon,translate,,',
      ].join('\n'),
      'utf8',
    );
    const merge2 = await runHelper([
      'merge-glossary',
      '--workspace', wsDir,
      '--glossary', glossaryPath,
      '--inputs', `${csv1}:1,${csv2}:3`,
      '--replace',
    ]);
    assert.equal(merge2.json.ok, true);
    assert.equal(merge2.json.audit_passed, true);
    assert.equal(merge2.json.conflicts.length, 0);

    // Verify backend.audit_glossary_file conflicts (broken_or_truncated_entry) are surfaced
    const csvHomonym = path.join(tmpRoot, 'frag_homonym.csv');
    fs.writeFileSync(
      csvHomonym,
      'type,raw_name,translated_name,gender,description,subtype,translation_mode,aliases,relations\ncharacter,Namgung,Nam Cung,Male,Bare compound surname,cultivator,translate,,\n',
      'utf8',
    );
    const mergeHomonym = await runHelper([
      'merge-glossary',
      '--workspace', wsDir,
      '--glossary', glossaryPath,
      '--inputs', `${csv1}:1,${csv2}:3,${csvHomonym}:3`,
      '--replace',
    ]);
    assert.equal(mergeHomonym.json.audit_passed, false);
    assert.ok(mergeHomonym.json.conflicts.some((c) => c.kind === 'broken_or_truncated_entry'));

    // Restore clean glossary and confirm prep-glossary skips already-extracted chapters 1 & 3
    const mergeClean = await runHelper([
      'merge-glossary',
      '--workspace', wsDir,
      '--glossary', glossaryPath,
      '--inputs', `${csv1}:1,${csv2}:3`,
      '--replace',
    ]);
    assert.equal(mergeClean.json.audit_passed, true);
    const prepSkip = await runHelper(['prep-glossary', '--workspace', wsDir, '--prompt-file', promptPath, '--group-size', '2']);
    assert.deepEqual(prepSkip.json.groups.flatMap((g) => g.chapters), [2]);
  });

  test('Slice 3: prep-chapters builds worker blocks with compressed glossary, chapter-gated relations, and oversized split', { skip: !HAS_GLOSSARION && `Glossarion not found at ${GLOSSARION_ROOT}` }, async () => {
    const wsDir = path.join(tmpRoot, 'sample-novel-ws');
    const glossaryPath = path.join(wsDir, 'Glossary', 'sample_glossary.csv');

    const prepRes = await runHelper([
      'prep-chapters',
      '--workspace', wsDir,
      '--glossary', glossaryPath,
      '--block-size', '2',
      '--chunk-size', '10',
    ]);
    assert.equal(prepRes.json.ok, true);
    assert.equal(prepRes.json.blocks.length, 2);
    assert.deepEqual(prepRes.json.blocks[0].chapters.map((c) => c.actual_num), [1, 2]);
    assert.deepEqual(prepRes.json.blocks[1].chapters.map((c) => c.actual_num), [3]);

    const ch1Payload = fs.readFileSync(prepRes.json.blocks[0].chapters[0].payload_path, 'utf8');
    const ch3Payload = fs.readFileSync(prepRes.json.blocks[1].chapters[0].payload_path, 'utf8');

    assert.match(ch1Payload, /Lin Feng/);
    assert.doesNotMatch(ch1Payload, /Frost Blade/, 'Ch.3-only item must be compressed out of Ch.1');
    assert.doesNotMatch(ch1Payload, /master/, 'Ch.3 relation must be withheld from Ch.1');

    assert.match(ch3Payload, /Frost Blade/);
    assert.match(ch3Payload, /master/, 'Ch.3 relation must be visible at Ch.3');

    const splitRes = await runHelper([
      'prep-chapters',
      '--workspace', wsDir,
      '--glossary', glossaryPath,
      '--range', '2',
      '--max-chapter-tokens', '40',
    ]);
    assert.equal(splitRes.json.ok, true);
    const ch2Item = splitRes.json.blocks[0].chapters[0];
    assert.ok(ch2Item.split_parts >= 2, `Expected Ch.2 to split at max 40 tokens, got ${ch2Item.split_parts}`);
    assert.equal(ch2Item.parts.length, ch2Item.split_parts);
  });

  test('Slice 4: commit gate rejects malformed drafts, strips fences, merges split chunks, backs up, and supports resume/playbooks', { skip: !HAS_GLOSSARION && `Glossarion not found at ${GLOSSARION_ROOT}` }, async () => {
    const wsDir = path.join(tmpRoot, 'sample-novel-ws');
    const srcDir = path.join(tmpRoot, 'sample-novel-txt');
    const glossaryPath = path.join(wsDir, 'Glossary', 'sample_glossary.csv');
    const draftPath = path.join(wsDir, '_agent_staging', 'drafts', 'ch_001.html');
    fs.mkdirSync(path.dirname(draftPath), { recursive: true });

    // 1. Rejections: <p> collapse, malformed HTML, ratio violation, CJK residue, broken ending punctuation
    fs.writeFileSync(draftPath, '<section><h1>Chương 1: Thức Tỉnh</h1><p>Tóm tắt ngắn.</section>', 'utf8');
    const badP = await runHelper(['commit', '--workspace', wsDir, '--chapter', '1', '--draft', draftPath], { allowFail: true });
    assert.notEqual(badP.code, 0);
    assert.equal(badP.json.ok, false);
    assert.ok(badP.json.issues.some((i) => i.code === 'paragraph_count_mismatch'));
    assert.ok(badP.json.issues.some((i) => i.code === 'malformed_html'));
    assert.ok(!fs.existsSync(path.join(wsDir, 'response_chapter-001.html')), 'Rejected draft must not create canonical file');

    fs.writeFileSync(
      draftPath,
      [
        '<section><h1>Chương 1: Thức Tỉnh</h1>',
        '<p>Phong nhi bước vào Thanh Vân Tông với tâm trạng hồi hộp nhưng ánh mắt vẫn bình tĩnh lạ thường.</p>',
        '<p>Nơi đây có 林风 đang chờ đợi trước cổng sơn môn rộng lớn phủ đầy sương mù buổi sớm mai.</p>',
        '<p>Các đệ tử ngoại môn đều nhìn về phía thiếu niên áo xám vừa vượt qua bậc đá thứ trăm.</p>',
        '<p>Hành trình tu luyện chính thức bắt đầu từ khoảnh khắc này không còn đường lui</p>',
        '</section>',
      ].join('\n'),
      'utf8',
    );
    const badRes = await runHelper(['commit', '--workspace', wsDir, '--chapter', '1', '--draft', draftPath], { allowFail: true });
    assert.equal(badRes.json.ok, false);
    assert.ok(badRes.json.issues.some((i) => i.code === 'foreign_script_residue'));
    assert.ok(badRes.json.issues.some((i) => i.code === 'broken_ending_punctuation'));

    // Stub rejection on >=2KB source chapter
    const stubSrcDir = path.join(tmpRoot, 'stub-src');
    const stubWsDir = path.join(tmpRoot, 'stub-ws');
    fs.mkdirSync(stubSrcDir, { recursive: true });
    fs.writeFileSync(path.join(stubSrcDir, 'chapter-1.txt'), `Chapter 1: Long\n\n#1. Long\n\n${makeParagraphs('Long narrative sentence for stub threshold check', 28)}\n`, 'utf8');
    await runHelper(['init', '--source', stubSrcDir, '--workspace', stubWsDir]);
    const stubDraft = path.join(stubWsDir, 'stub_draft.html');
    fs.writeFileSync(
      stubDraft,
      `<section><h1>Chương 1: Dài</h1>\n${Array.from({ length: 28 }, (_, i) => `<p>Đoạn ${i + 1} ngắn.</p>`).join('\n')}\n</section>`,
      'utf8',
    );
    const badStub = await runHelper(['commit', '--workspace', stubWsDir, '--chapter', '1', '--draft', stubDraft], { allowFail: true });
    assert.equal(badStub.json.ok, false);
    assert.ok(badStub.json.issues.some((i) => i.code === 'stub_chapter'));

    // 2. Valid commit with markdown code fences stripped + carryover + progress update
    const goodCh1 = [
      '```html',
      '<section epub:type="chapter" xmlns:epub="http://www.idpf.org/2007/ops">',
      '<h1>Chương 1: Thức Tỉnh</h1>',
      '<p>Phong nhi bước vào Thanh Vân Tông khi ánh bình minh vừa ló rạng trên đỉnh núi cao vút.</p>',
      '<p>Phong nhi bước vào Thanh Vân Tông với quyết tâm rèn luyện bản thân suốt nhiều năm trời.</p>',
      '<p>Phong nhi bước vào Thanh Vân Tông trước ánh mắt kinh ngạc của các sư huynh gác cổng.</p>',
      '<p>Phong nhi bước vào Thanh Vân Tông và khẽ mỉm cười đón nhận thử thách đầu tiên của đời mình.</p>',
      '</section>',
      '```',
    ].join('\n');
    fs.writeFileSync(draftPath, goodCh1, 'utf8');
    const okCh1 = await runHelper(['commit', '--workspace', wsDir, '--chapter', '1', '--draft', draftPath, '--model', 'test-agent']);
    assert.equal(okCh1.json.ok, true);
    assert.equal(okCh1.json.chapter, 1);
    assert.match(okCh1.json.carryover, /thử thách đầu tiên/);

    const ch1OutPath = path.join(wsDir, okCh1.json.output_file);
    assert.ok(fs.existsSync(ch1OutPath));
    const ch1Html = fs.readFileSync(ch1OutPath, 'utf8');
    assert.doesNotMatch(ch1Html, /```/);

    const prog = JSON.parse(fs.readFileSync(path.join(wsDir, 'translation_progress.json'), 'utf8'));
    assert.equal(prog.version, '2.1');
    assert.equal(prog.chapters['1'].status, 'completed');
    assert.equal(prog.chapters['1'].model_name, 'test-agent');

    // 3. Resume skips Ch.1 and injects Ch.1 carryover into Ch.2
    const resumePrep = await runHelper(['prep-chapters', '--workspace', wsDir, '--glossary', glossaryPath, '--block-size', '2']);
    assert.deepEqual(
      resumePrep.json.blocks.flatMap((b) => b.chapters.map((c) => c.actual_num)),
      [2, 3],
    );
    const ch2Meta = resumePrep.json.blocks[0].chapters[0];
    assert.equal(ch2Meta.has_carryover, true);
    assert.match(fs.readFileSync(ch2Meta.payload_path, 'utf8'), /thử thách đầu tiên/);

    // 4. Split-chunk merge commit on Ch.2
    const part1 = path.join(wsDir, '_agent_staging', 'drafts', 'ch_002_part_01.html');
    const part2 = path.join(wsDir, '_agent_staging', 'drafts', 'ch_002_part_02.html');
    fs.writeFileSync(
      part1,
      '<html><body><h1>Chương 2: Khảo Nghiệm Đầu Tiên</h1><p>Từ Lão quan sát bài kiểm tra trong sân viện rộng lớn.</p><p>Từ Lão quan sát từng bước di chuyển của các tân đệ tử.</p></body></html>',
      'utf8',
    );
    fs.writeFileSync(
      part2,
      '<html><body><p>Từ Lão quan sát khí tức ổn định tỏa ra từ thiếu niên áo xám.</p><p>Từ Lão quan sát hồi lâu rồi khẽ gật đầu hài lòng.</p></body></html>',
      'utf8',
    );
    const okCh2 = await runHelper(['commit', '--workspace', wsDir, '--chapter', '2', '--draft-parts', `${part1},${part2}`]);
    assert.equal(okCh2.json.ok, true);
    assert.match(fs.readFileSync(path.join(wsDir, okCh2.json.output_file), 'utf8'), /gật đầu hài lòng/);

    // 5. Retranslation overwrite creates backup in _retranslate_backup/
    const okCh1Retry = await runHelper(['commit', '--workspace', wsDir, '--chapter', '1', '--draft', draftPath]);
    assert.equal(okCh1Retry.json.ok, true);
    assert.ok(okCh1Retry.json.backup_path && fs.existsSync(okCh1Retry.json.backup_path));
    assert.match(okCh1Retry.json.backup_path, /_retranslate_backup/);

    // 6. Force-retranslate range targets only Ch.2, ongoing Ch.4 preserves Ch.1-2
    const forcePrep = await runHelper(['prep-chapters', '--workspace', wsDir, '--glossary', glossaryPath, '--range', '2', '--force-retranslate']);
    assert.deepEqual(forcePrep.json.blocks.flatMap((b) => b.chapters.map((c) => c.actual_num)), [2]);

    fs.writeFileSync(path.join(srcDir, 'chapter-4.txt'), `Chapter 4: Quiet Night\n\n#4. Quiet Night\n\n${makeParagraphs('Feng-er meditates beneath the ancient pine tree', 4)}\n`, 'utf8');
    const ongoingInit = await runHelper(['init', '--source', srcDir, '--workspace', wsDir]);
    assert.equal(ongoingInit.json.total_chapters, 4);
    assert.deepEqual(ongoingInit.json.completed, [1, 2]);
    assert.deepEqual(ongoingInit.json.pending, [3, 4]);
  });

  test('Slice 5: commit-headers, 0-token qa, build, and real glossarion CLI interop', { skip: !HAS_GLOSSARION && `Glossarion not found at ${GLOSSARION_ROOT}` }, async () => {
    const wsDir = path.join(tmpRoot, 'sample-novel-ws');
    const glossaryPath = path.join(wsDir, 'Glossary', 'sample_glossary.csv');
    const manifest = JSON.parse(fs.readFileSync(path.join(wsDir, '_agent_staging', 'source_chapters.json'), 'utf8'));

    // Commit remaining chapters 3 and 4
    const ch3Draft = path.join(wsDir, '_agent_staging', 'drafts', 'ch_003.html');
    fs.writeFileSync(
      ch3Draft,
      [
        '<section><h1>Chương 3: Ẩn Kiếm</h1>',
        '<p>Bạch Ninh rút Hàn Băng Đao trước mặt Lâm Phong tại Huyết Nguyệt Cốc.</p>',
        '<p>Bạch Ninh rút Hàn Băng Đao khiến sương giá lan tỏa khắp mặt đất.</p>',
        '<p>Bạch Ninh rút Hàn Băng Đao rồi thu kiếm vào vỏ một cách dứt khoát.</p>',
        '<p>Bạch Ninh nhìn Lâm Phong khẽ gật đầu trước khi rời khỏi sơn cốc.</p>',
        '</section>',
      ].join('\n'),
      'utf8',
    );
    assert.equal((await runHelper(['commit', '--workspace', wsDir, '--chapter', '3', '--draft', ch3Draft])).json.ok, true);

    const ch4Draft = path.join(wsDir, '_agent_staging', 'drafts', 'ch_004.html');
    fs.writeFileSync(
      ch4Draft,
      [
        '<section><h1>Chương 4: Đêm Tĩnh Lặng</h1>',
        '<p>Phong nhi ngồi thiền dưới gốc thông cổ thụ giữa sân viện yên tĩnh.</p>',
        '<p>Phong nhi điều tức linh lực lưu chuyển đều đặn qua từng kinh mạch.</p>',
        '<p>Phong nhi cảm nhận cảnh giới tu vi khẽ rung chuyển trong đêm vắng.</p>',
        '<p>Phong nhi mở mắt khi tiếng chuông sáng sớm vang vọng khắp ngọn núi.</p>',
        '</section>',
      ].join('\n'),
      'utf8',
    );
    assert.equal((await runHelper(['commit', '--workspace', wsDir, '--chapter', '4', '--draft', ch4Draft])).json.ok, true);

    // 1. commit-headers + metadata
    const headersJson = path.join(wsDir, '_agent_staging', 'headers.json');
    fs.writeFileSync(
      headersJson,
      JSON.stringify({
        '1': { original: 'Chapter 1: Awakening', translated: 'Chương 1: Thức Tỉnh', output_file: 'chapter-001' },
        '2': { original: 'Chapter 2: First Trial', translated: 'Chương 2: Khảo Nghiệm Đầu Tiên', output_file: 'chapter-002' },
        '3': { original: 'Chapter 3: Hidden Sword', translated: 'Chương 3: Ẩn Kiếm', output_file: 'chapter-003' },
        '4': { original: 'Chapter 4: Quiet Night', translated: 'Chương 4: Đêm Tĩnh Lặng', output_file: 'chapter-004' },
      }),
      'utf8',
    );
    const hdrRes = await runHelper([
      'commit-headers',
      '--workspace', wsDir,
      '--headers', headersJson,
      '--title', 'Truyện Kiểm Thử',
      '--author', 'Tác Giả',
      '--description', 'Mô tả ngắn.',
    ]);
    assert.equal(hdrRes.json.ok, true);
    assert.ok(fs.existsSync(path.join(wsDir, 'translated_headers.txt')));
    const meta = JSON.parse(fs.readFileSync(path.join(wsDir, 'metadata.json'), 'utf8'));
    assert.equal(meta.title, 'Truyện Kiểm Thử');
    const prog = JSON.parse(fs.readFileSync(path.join(wsDir, 'translation_progress.json'), 'utf8'));
    assert.equal(prog.chapters['-3'].status, 'completed');
    assert.equal(prog.chapters['-3'].special_type, 'headers');

    // 2. 0-token QA: verify defect detection on markdown leak, then clean pass
    const ch4OutPath = path.join(wsDir, 'response_chapter-004.html');
    const cleanCh4Html = fs.readFileSync(ch4OutPath, 'utf8');
    fs.writeFileSync(ch4OutPath, cleanCh4Html.replace('<p>', '<p>**LEAKED MARKDOWN** '), 'utf8');
    const qaBad = await runHelper([
      'qa',
      '--workspace', wsDir,
      '--source', manifest.epub_path,
      '--glossary', glossaryPath,
      '--mode', 'quick',
    ]);
    assert.equal(qaBad.json.ok, false);
    assert.ok(qaBad.json.flagged_chapters.includes(4));
    fs.writeFileSync(ch4OutPath, cleanCh4Html, 'utf8');

    const qaRes = await runHelper([
      'qa',
      '--workspace', wsDir,
      '--source', manifest.epub_path,
      '--glossary', glossaryPath,
      '--mode', 'quick',
    ]);
    assert.equal(qaRes.json.ok, true);
    assert.deepEqual(qaRes.json.flagged_chapters, []);

    const realQaOut = execFileSync(
      'glossarion',
      ['--json', 'qa', 'names', '-s', manifest.epub_path, '-t', wsDir, '-g', glossaryPath, '--fail-on-issues'],
      { encoding: 'utf8', timeout: 60000, stdio: ['ignore', 'pipe', 'pipe'] },
    );
    const realQa = JSON.parse(realQaOut);
    assert.equal(realQa.total_issues ?? 0, 0);

    // 3. 0-token build (EPUB + chapter-<N>.txt) & standalone --txt-only
    const buildRes = await runHelper(['build', '--workspace', wsDir]);
    assert.equal(buildRes.json.ok, true);
    assert.ok(fs.existsSync(buildRes.json.epub_path), 'Compiled EPUB must exist');
    assert.ok(fs.existsSync(path.join(wsDir, 'chapter-1.txt')));
    assert.ok(fs.existsSync(path.join(wsDir, 'chapter-4.txt')));
    assert.match(fs.readFileSync(path.join(wsDir, 'chapter-3.txt'), 'utf8'), /Hàn Băng Đao/);

    const txtOnlyDir = path.join(tmpRoot, 'txt-only-out');
    const txtOnlyRes = await runHelper(['build', '--workspace', wsDir, '--txt-only', '--txt-dir', txtOnlyDir]);
    assert.equal(txtOnlyRes.json.ok, true);
    assert.equal(txtOnlyRes.json.txt_count, 4);
    assert.ok(fs.existsSync(path.join(txtOnlyDir, 'chapter-1.txt')));
  });

  test('Slice 6: default Canon Glossary path and glossary_progress.json align with glossarion novel status', { skip: !HAS_GLOSSARION && `Glossarion not found at ${GLOSSARION_ROOT}` }, async () => {
    const alignTxtDir = path.join(tmpRoot, 'align-txt');
    fs.mkdirSync(alignTxtDir, { recursive: true });
    for (let i = 1; i <= 3; i += 1) {
      fs.writeFileSync(path.join(alignTxtDir, `chapter-${i}.txt`), `Chapter ${i}: Test\n\nLin Feng drew the Frost Blade.\n`, 'utf8');
    }
    const wsDir = path.join(tmpRoot, 'align-txt');
    const initRes = await runHelper(['init', '--source', alignTxtDir, '--workspace', wsDir]);
    assert.equal(initRes.json.ok, true);

    const promptPath = path.join(tmpRoot, 'align_glossary_prompt.md');
    fs.writeFileSync(promptPath, 'ROLE\nExtract {language}.\n{entries}\n{fields}\n{gender_instruction}\nDo not output anything except the CSV.\n', 'utf8');

    const prepRes = await runHelper(['prep-glossary', '--workspace', wsDir, '--prompt-file', promptPath, '--group-size', '2']);
    assert.equal(prepRes.json.ok, true);
    assert.equal(prepRes.json.groups.length, 2);

    const g1 = prepRes.json.groups[0].output_csv_path;
    const g2 = prepRes.json.groups[1].output_csv_path;
    fs.writeFileSync(
      g1,
      'type,raw_name,translated_name,gender,description,subtype,translation_mode,aliases,relations\n' +
      'character,Lin Feng,Lâm Phong,Male,Hero,cultivator,translate,,\n' +
      'character,Kim Seo-hyeon,Kim Seo-hyeon,Male,MC,climber,preserve_en,,\n',
      'utf8',
    );
    fs.writeFileSync(
      g2,
      'type,raw_name,translated_name,gender,description,subtype,translation_mode,aliases,relations\n' +
      'items,Frost Blade,Hàn Băng Đao,,Weapon,weapon,translate,,\n' +
      'character,Seo-hyeon,Seo Hyeon,Male,Short,climber,preserve_en,,\n',
      'utf8',
    );

    const mergeRes = await runHelper(['merge-glossary', '--workspace', wsDir, '--from-staging']);
    assert.equal(mergeRes.json.ok, true);
    const gText = fs.readFileSync(mergeRes.json.glossary_path, 'utf8');
    assert.match(gText, /\* Kim Seo-hyeon = Kim Seo-hyeon/, 'preserve_en hyphenated character must not be dropped');
    assert.match(gText, /\* Seo-hyeon = Seo-hyeon/, 'preserve_en space variant must normalize to hyphenated raw_name');

    const expectedGlossary = path.join(tmpRoot, 'Glossary', 'align-txt', 'align-txt_glossary.csv');
    const expectedTracker = path.join(tmpRoot, 'Glossary', 'align-txt', 'align-txt_relations_tracker.json');
    const expectedProg = path.join(tmpRoot, 'Glossary', 'align-txt', 'align-txt_glossary_progress.json');
    assert.equal(mergeRes.json.glossary_path, expectedGlossary);
    assert.equal(mergeRes.json.relations_tracker_path, expectedTracker);
    assert.equal(mergeRes.json.glossary_progress_path, expectedProg);
    assert.ok(fs.existsSync(expectedGlossary));
    assert.ok(fs.existsSync(expectedTracker));
    assert.ok(fs.existsSync(expectedProg));

    const gp = JSON.parse(fs.readFileSync(expectedProg, 'utf8'));
    assert.deepEqual(gp.completed, [0, 1, 2]);
    assert.equal(gp.chapter_count, 3);

    const prepAgain = await runHelper(['prep-glossary', '--workspace', wsDir, '--prompt-file', promptPath, '--group-size', '2']);
    assert.equal(prepAgain.json.groups.length, 0);

    const statusOut = execFileSync(
      'glossarion',
      ['--json', 'novel', 'status', '-i', initRes.json.epub_path, '-o', tmpRoot],
      { encoding: 'utf8', timeout: 30000, stdio: ['ignore', 'pipe', 'pipe'] },
    );
    const st = JSON.parse(statusOut);
    assert.equal(st.glossary.glossary_csv, expectedGlossary);
    assert.equal(st.glossary.completed_chapters, 3);
    assert.equal(st.glossary.total_chapters, 3);
  });

  test('Slice 8: merge-glossary --prefer-canon preserves existing canon across singular/plural types', { skip: !HAS_GLOSSARION && `Glossarion not found at ${GLOSSARION_ROOT}` }, async () => {
    const wsDir = path.join(tmpRoot, 'canon-ws');
    const glossaryPath = path.join(wsDir, 'Glossary', 'canon_glossary.csv');
    fs.mkdirSync(path.dirname(glossaryPath), { recursive: true });
    fs.writeFileSync(
      glossaryPath,
      [
        'Glossary Columns: raw_name, translated_name, gender, description, subtype, translation_mode, aliases',
        '',
        '=== ORGANIZATIONS ===',
        '* Azure Cloud Sect = Thanh Vân Tông: Main sect',
        '',
        '=== CHARACTERS ===',
        '* Lin Feng = Lâm Phong [Male]: Protagonist',
      ].join('\n') + '\n',
      'utf8',
    );
    const frag = path.join(tmpRoot, 'canon-frag.csv');
    fs.writeFileSync(
      frag,
      [
        'type,raw_name,translated_name,gender,description,subtype,translation_mode,aliases,relations',
        'organization,Azure Cloud Sect,Bích Vân Tông,,Other sect,sect,translate,,',
        'character,Lin Feng,Lâm Phụng,Male,Hero,cultivator,translate,,',
      ].join('\n') + '\n',
      'utf8',
    );
    const mergeRes = await runHelper(['merge-glossary', '--workspace', wsDir, '--glossary', glossaryPath, '--inputs', `${frag}:1`, '--prefer-canon']);
    assert.equal(mergeRes.json.ok, true);
    const gText = fs.readFileSync(glossaryPath, 'utf8');
    assert.match(gText, /\* Azure Cloud Sect = Thanh Vân Tông/);
    assert.doesNotMatch(gText, /Bích Vân Tông/);
    assert.match(gText, /\* Lin Feng = Lâm Phong/);
    assert.doesNotMatch(gText, /Lâm Phụng/);
  });
});

import fs from 'node:fs';
import path from 'node:path';

// Anti-rot snapshot agreement between the four skill selectors' cited
// upstream trunks/names and the pinned offline snapshot
// (scripts/selector-snapshot.json). Imported by scripts/check-skills.mjs,
// which owns the frontmatter/glossary/mjs/py checks; this module owns only
// the snapshot comparison. Refresh procedure (re-derive from live catalogs
// as a reviewed change; this check itself never uses the network):
// the snapshot's own `refreshDoc` field names the doc.

const SNAPSHOT_RELATIVE_PATH = 'scripts/selector-snapshot.json';
const SKILL_NAME_CANDIDATE = /^-?[a-z0-9]+(?:-[a-z0-9]*)*\*?$/;
const TRUNK_CANDIDATE = /^[A-Za-z0-9][A-Za-z0-9-]*\/[A-Za-z0-9][A-Za-z0-9.-]*$/;
const SNAPSHOT_DATE_FORMAT = /^\d{4}-\d{2}-\d{2}$/;

function escapeRegExpText(text) {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// Word-boundary-safe literal presence for prose-pinned names only (finding:
// a short name like `uv` must not match inside `uv.lock`). All other
// backward checks use exact backtick spans, never full-text search.
function isPresentAsWholeWord(literalName, selectorText) {
  const wholeWordPattern = new RegExp(`(?<![a-z0-9-])${escapeRegExpText(literalName)}(?![a-z0-9-])`);
  return wholeWordPattern.test(selectorText);
}

function attributionKey(trunkName, skillName) {
  return `${trunkName}\0${skillName}`;
}

function parseAttributionKey(key) {
  const separatorIndex = key.indexOf('\0');
  return { trunkName: key.slice(0, separatorIndex), skillName: key.slice(separatorIndex + 1) };
}

// One shared per-selector routine: cited-versus-snapshot comparison in both
// directions, at selector level (trunk/name sets) and at per-trunk level
// (attributed pairs). A name cited under a trunk in the selector text must
// be attributed to that same trunk in the snapshot, and vice versa — so
// removing a single attributed entry (e.g. trailofbits `rust-review` while
// beautiful-rust `rust-review` remains) fails even though the flattened
// name set is unchanged.
function checkOneSelectorSnapshotAgreement({
  repoRoot,
  selectorName,
  selectorSnapshotEntry,
  globalIgnoredSkillNames,
  refreshDocPath,
}) {
  const selectorErrors = [];
  const selectorRelativePath = `skills/${selectorName}/SKILL.md`;
  const selectorAbsolutePath = path.join(repoRoot, 'skills', selectorName, 'SKILL.md');
  if (!fs.existsSync(selectorAbsolutePath)) {
    selectorErrors.push(`${selectorRelativePath}: listed in ${SNAPSHOT_RELATIVE_PATH} but SKILL.md is missing`);
    return { selectorErrors, checkedSnapshotEntryCountForSelector: 0 };
  }

  const selectorText = fs.readFileSync(selectorAbsolutePath, 'utf8');
  const citedBacktickSpans = [...selectorText.matchAll(/`([^`\n]+)`/g)].map((match) => match[1].trim());
  const citedTrunkNames = new Set(citedBacktickSpans.filter((span) => TRUNK_CANDIDATE.test(span)));
  const citedSkillNames = new Set(citedBacktickSpans.filter((span) => SKILL_NAME_CANDIDATE.test(span)));

  const trunkEntries = selectorSnapshotEntry.trunks || [];
  const realTrunkEntries = trunkEntries.filter((trunkEntry) => TRUNK_CANDIDATE.test(trunkEntry.trunk));
  const pseudoTrunkEntries = trunkEntries.filter((trunkEntry) => !TRUNK_CANDIDATE.test(trunkEntry.trunk));
  const snapshotTrunkNames = new Set(realTrunkEntries.map((trunkEntry) => trunkEntry.trunk));

  const ignoredSkillNames = new Set([
    ...globalIgnoredSkillNames,
    ...(selectorSnapshotEntry.ignoredTokens || []),
  ]);
  const proseCitationNames = new Set(trunkEntries.flatMap((trunkEntry) => trunkEntry.proseCitations || []));
  const pseudoTrunkSkillNames = new Set(pseudoTrunkEntries.flatMap((trunkEntry) => trunkEntry.skills || []));

  const snapshotAttributions = new Set();
  const accountedSkillNames = new Set(ignoredSkillNames);
  let checkedSnapshotEntryCountForSelector = trunkEntries.length;
  for (const trunkEntry of trunkEntries) {
    const attributedSkillNamesForTrunk = [
      ...(trunkEntry.skills || []),
      ...(trunkEntry.prefixGlobs || []),
      ...(trunkEntry.folderTraps || []),
    ];
    for (const skillName of attributedSkillNamesForTrunk) accountedSkillNames.add(skillName);
    for (const skillName of trunkEntry.proseCitations || []) accountedSkillNames.add(skillName);
    checkedSnapshotEntryCountForSelector +=
      attributedSkillNamesForTrunk.length + (trunkEntry.proseCitations || []).length;
    if (TRUNK_CANDIDATE.test(trunkEntry.trunk)) {
      for (const skillName of attributedSkillNamesForTrunk) {
        snapshotAttributions.add(attributionKey(trunkEntry.trunk, skillName));
      }
    }
  }

  // Derived per-trunk attributions from the selector text: walking backtick
  // spans in order, each skill-name span is attributed to the most recent
  // trunk span seen before it. Incidental cross-references written in plain
  // prose (no backticks) are not citations and derive no attribution.
  // Prose-pinned and pseudo-trunk (non owner/repo, e.g. `impeccable (npm
  // CLI)`) names are excluded here and checked at selector level instead.
  const derivedAttributions = new Set();
  let mostRecentTrunkName = null;
  for (const span of citedBacktickSpans) {
    if (TRUNK_CANDIDATE.test(span)) {
      mostRecentTrunkName = span;
    } else if (
      mostRecentTrunkName &&
      SKILL_NAME_CANDIDATE.test(span) &&
      !ignoredSkillNames.has(span) &&
      !proseCitationNames.has(span) &&
      !pseudoTrunkSkillNames.has(span)
    ) {
      derivedAttributions.add(attributionKey(mostRecentTrunkName, span));
    }
  }

  for (const citedTrunkName of citedTrunkNames) {
    if (!snapshotTrunkNames.has(citedTrunkName)) {
      selectorErrors.push(`${selectorRelativePath}: cites trunk "${citedTrunkName}" not in ${SNAPSHOT_RELATIVE_PATH} (see ${refreshDocPath})`);
    }
  }
  for (const snapshotTrunkName of snapshotTrunkNames) {
    if (!citedTrunkNames.has(snapshotTrunkName)) {
      selectorErrors.push(`${selectorRelativePath}: snapshot trunk "${snapshotTrunkName}" is no longer cited (update selector and snapshot together; see ${refreshDocPath})`);
    }
  }
  for (const citedSkillName of citedSkillNames) {
    if (!accountedSkillNames.has(citedSkillName)) {
      selectorErrors.push(`${selectorRelativePath}: cites name "${citedSkillName}" not in ${SNAPSHOT_RELATIVE_PATH} (see ${refreshDocPath})`);
    }
  }
  for (const snapshotSkillName of accountedSkillNames) {
    if (ignoredSkillNames.has(snapshotSkillName) || proseCitationNames.has(snapshotSkillName)) continue;
    if (!citedSkillNames.has(snapshotSkillName)) {
      selectorErrors.push(`${selectorRelativePath}: snapshot name "${snapshotSkillName}" is no longer cited in backticks (update selector and snapshot together; see ${refreshDocPath})`);
    }
  }
  for (const proseCitationName of proseCitationNames) {
    if (!isPresentAsWholeWord(proseCitationName, selectorText)) {
      selectorErrors.push(`${selectorRelativePath}: snapshot prose-cited name "${proseCitationName}" is no longer present (update selector and snapshot together; see ${refreshDocPath})`);
    }
  }
  for (const derivedAttribution of derivedAttributions) {
    if (!snapshotAttributions.has(derivedAttribution)) {
      const { trunkName, skillName } = parseAttributionKey(derivedAttribution);
      selectorErrors.push(`${selectorRelativePath}: cites name "${skillName}" attributed to trunk "${trunkName}" not in ${SNAPSHOT_RELATIVE_PATH} (see ${refreshDocPath})`);
    }
  }
  for (const snapshotAttribution of snapshotAttributions) {
    if (!derivedAttributions.has(snapshotAttribution)) {
      const { trunkName, skillName } = parseAttributionKey(snapshotAttribution);
      selectorErrors.push(`${selectorRelativePath}: snapshot name "${skillName}" attributed to trunk "${trunkName}" is no longer cited under that trunk (update selector and snapshot together; see ${refreshDocPath})`);
    }
  }

  return { selectorErrors, checkedSnapshotEntryCountForSelector };
}

export function checkSelectorSnapshotAgainstSelectors(repoRoot) {
  const snapshotErrors = [];
  const snapshotAbsolutePath = path.join(repoRoot, 'scripts', 'selector-snapshot.json');
  if (!fs.existsSync(snapshotAbsolutePath)) {
    snapshotErrors.push(`${SNAPSHOT_RELATIVE_PATH}: missing selector snapshot`);
    return { snapshotErrors, checkedSnapshotEntryCount: 0, snapshotDate: null };
  }

  let selectorSnapshot = null;
  try {
    selectorSnapshot = JSON.parse(fs.readFileSync(snapshotAbsolutePath, 'utf8'));
  } catch (err) {
    snapshotErrors.push(`${SNAPSHOT_RELATIVE_PATH}: invalid JSON: ${err.message}`);
    return { snapshotErrors, checkedSnapshotEntryCount: 0, snapshotDate: null };
  }

  // Snapshot metadata is read from the JSON (single source of truth), never
  // duplicated as literals in this code.
  const snapshotDate = selectorSnapshot.snapshotDate;
  if (typeof snapshotDate !== 'string' || !SNAPSHOT_DATE_FORMAT.test(snapshotDate)) {
    snapshotErrors.push(`${SNAPSHOT_RELATIVE_PATH}: snapshotDate must be a YYYY-MM-DD string in the snapshot JSON`);
  }
  const refreshDocPath = selectorSnapshot.refreshDoc;
  if (typeof refreshDocPath !== 'string' || !refreshDocPath) {
    snapshotErrors.push(`${SNAPSHOT_RELATIVE_PATH}: refreshDoc must be a non-empty string in the snapshot JSON`);
  } else if (!fs.existsSync(path.join(repoRoot, refreshDocPath))) {
    snapshotErrors.push(`${SNAPSHOT_RELATIVE_PATH}: refreshDoc "${refreshDocPath}" does not exist in the repo`);
  }
  if (snapshotErrors.length > 0) {
    return { snapshotErrors, checkedSnapshotEntryCount: 0, snapshotDate: typeof snapshotDate === 'string' ? snapshotDate : null };
  }

  const globalIgnoredSkillNames = new Set(selectorSnapshot.ignoredTokens || []);
  let checkedSnapshotEntryCount = 0;
  for (const [selectorName, selectorSnapshotEntry] of Object.entries(selectorSnapshot.selectors || {})) {
    const { selectorErrors, checkedSnapshotEntryCountForSelector } = checkOneSelectorSnapshotAgreement({
      repoRoot,
      selectorName,
      selectorSnapshotEntry,
      globalIgnoredSkillNames,
      refreshDocPath,
    });
    snapshotErrors.push(...selectorErrors);
    checkedSnapshotEntryCount += checkedSnapshotEntryCountForSelector;
  }

  return { snapshotErrors, checkedSnapshotEntryCount, snapshotDate };
}

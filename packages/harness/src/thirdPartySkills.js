import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { AGENTS_SKILLS_DIR } from './agentsLayout.js';
import { DEFAULT_AGENTS } from './agentIds.js';
import { dropManifestExternalSkills, readManifestSkills } from './manifest.js';
import { adapterDirs, removePath } from './pruneRetiredSkills.js';

const __dirname = dirname(fileURLToPath(import.meta.url));
const thirdPartyPath = join(__dirname, '..', 'templates', 'third-party-skills.json');
const LOCK_FILE = 'skills-lock.json';

let cachedCatalog;

/**
 * `{ stacks: { id: { label, always?, whenAnySkill? } }, skills: { id: { source, stack, label, suggest? } } }`.
 * Third-party skills the harness never installs.
 */
function loadThirdPartyCatalog() {
  if (!cachedCatalog) {
    cachedCatalog = JSON.parse(readFileSync(thirdPartyPath, 'utf8'));
  }
  return cachedCatalog;
}

function relevantStacks(installedSkills) {
  const installed = new Set(installedSkills);
  return new Set(
    Object.entries(loadThirdPartyCatalog().stacks)
      .filter(([, stack]) => stack.always || (stack.whenAnySkill ?? []).some((id) => installed.has(id)))
      .map(([id]) => id),
  );
}

/**
 * Suggestions for human review after install — never installed automatically.
 * @param {string[]} installedSkills NextStage skill ids in the install plan
 */
export function thirdPartySuggestions(installedSkills) {
  const stacks = relevantStacks(installedSkills);
  return Object.entries(loadThirdPartyCatalog().skills)
    .filter(([, entry]) => entry.suggest !== false && stacks.has(entry.stack))
    .map(([id, entry]) => ({ id, ...entry }));
}

function readLock(projectRoot) {
  const path = join(projectRoot, LOCK_FILE);
  if (!existsSync(path)) return null;
  try {
    return JSON.parse(readFileSync(path, 'utf8'));
  } catch {
    return null;
  }
}

/**
 * A removed external is harness-owned when the manifest recorded it or the
 * skills lock shows it came from the same third-party source. A project skill
 * that only shares the name is never touched.
 */
function isHarnessOwned(name, source, recordedExternal, lock) {
  if (recordedExternal.has(name)) return true;
  return lock?.skills?.[name]?.source === source;
}

function assessRemovedExternals(projectRoot, options = {}) {
  const { agents = DEFAULT_AGENTS } = options;
  const recordedExternal = new Set(readManifestSkills(projectRoot)?.external ?? []);
  const lock = readLock(projectRoot);
  const canonicalDir = join(projectRoot, AGENTS_SKILLS_DIR);
  const removable = [];

  for (const [name, { source }] of Object.entries(loadThirdPartyCatalog().skills)) {
    if (!isHarnessOwned(name, source, recordedExternal, lock)) continue;
    const paths = [canonicalDir, ...adapterDirs(projectRoot, agents)]
      .map((dir) => join(dir, name))
      .filter((path) => existsSync(path));
    removable.push({ name, source, paths });
  }

  return { removable };
}

function dropLockEntries(projectRoot, names) {
  const lock = readLock(projectRoot);
  if (!lock?.skills) return false;
  let changed = false;
  for (const name of names) {
    if (Object.prototype.hasOwnProperty.call(lock.skills, name)) {
      delete lock.skills[name];
      changed = true;
    }
  }
  if (changed) {
    writeFileSync(join(projectRoot, LOCK_FILE), `${JSON.stringify(lock, null, 2)}\n`, 'utf8');
  }
  return changed;
}

/**
 * Delete third-party skills the harness no longer ships: skill dirs, agent
 * adapters, manifest entries and skills-lock entries.
 */
export function pruneRemovedExternals(projectRoot, options = {}) {
  const { dryRun = false, agents = DEFAULT_AGENTS } = options;
  const { removable } = assessRemovedExternals(projectRoot, { agents });

  if (dryRun || removable.length === 0) {
    return { removable, removed: [], dryRun };
  }

  const removed = [];
  for (const entry of removable) {
    for (const path of entry.paths) {
      if (removePath(path)) removed.push(path);
    }
  }

  const names = removable.map((entry) => entry.name);
  dropManifestExternalSkills(projectRoot, names);
  dropLockEntries(projectRoot, names);

  return { removable, removed, dryRun };
}

export function formatRemovedExternalsSummary(result) {
  if (result.removable.length === 0) return null;
  const label = result.dryRun ? 'Would remove third-party skills' : 'Removed third-party skills';
  return `${label}: ${result.removable.map((entry) => entry.name).join(', ')}`;
}

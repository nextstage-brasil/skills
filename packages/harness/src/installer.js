import { spawnSync } from 'node:child_process';
import { resolveSource } from './source.js';
import { assertSkillsHarnessCompatible } from './skillManifest.js';

/** Pinned skills CLI — never run an unpinned `skills` from npm. Bump deliberately after review. */
export const SKILLS_CLI = 'skills@1.8.1';

/**
 * Outer `npx --package=@nextstage-brasil/harness` sets npm_config_package.
 * Nested `npx skills` then looks for a `skills` bin inside that package and
 * fails with "skills: command not found".
 */
function envForNestedNpx() {
  const env = { ...process.env };
  delete env.npm_config_package;
  delete env.npm_config_packages;
  return env;
}

function runNpx(args, projectRoot) {
  return spawnSync('npx', ['--yes', ...args], {
    cwd: projectRoot,
    stdio: 'inherit',
    env: envForNestedNpx(),
    shell: process.platform === 'win32',
  });
}

/** Skills CLI agents whose project skills dir is the canonical `.agents/skills/`. */
const CANONICAL_DIR_AGENTS = new Set(['cursor', 'antigravity', 'universal']);

/**
 * Agents passed to `npx skills add`. Harness layout assumes skills live in `.agents/skills/`
 * (AGENTS.md generation, subagent bridges, skill references) with `.claude/skills/` as symlinks.
 * The skills CLI only writes there when a universal agent is targeted, so a Claude-only project
 * gets the `universal` agent added. Global installs are left as requested.
 * @param {string[]} agents
 * @param {boolean} global
 */
export function skillsCliAgents(agents, global = false) {
  if (global || agents.length === 0) return [...agents];
  if (agents.some((agent) => CANONICAL_DIR_AGENTS.has(agent))) return [...agents];
  return [...agents, 'universal'];
}

function runSkillsAdd({
  source,
  skills,
  projectRoot = process.cwd(),
  global = false,
  agents = [],
  copy = false,
  extraArgs = [],
}) {
  if (skills.length === 0) {
    throw new Error('No skills selected for installation');
  }

  const args = [SKILLS_CLI, 'add', source, '-y', ...extraArgs];

  for (const skill of skills) {
    args.push('--skill', skill);
  }

  if (global) args.push('-g');
  if (copy) args.push('--copy');
  for (const agent of skillsCliAgents(agents, global)) {
    args.push('--agent', agent);
  }

  const result = runNpx(args, projectRoot);

  if (result.error) {
    throw result.error;
  }

  if (result.status !== 0) {
    throw new Error(`skills add failed with exit code ${result.status}`);
  }
}

export function installSkills(skills, options = {}) {
  const {
    projectRoot = process.cwd(),
    global = false,
    agents = [],
    copy = false,
    source,
  } = options;

  const resolvedSource = resolveSource(source);
  assertSkillsHarnessCompatible(skills, resolvedSource);

  runSkillsAdd({
    source: resolvedSource,
    skills,
    projectRoot,
    global,
    agents,
    copy,
    extraArgs: ['--full-depth'],
  });
}

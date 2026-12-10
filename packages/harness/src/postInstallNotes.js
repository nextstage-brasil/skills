/**
 * Human-readable next-steps block shown after `harness init`.
 * Kept plain-text so it wraps cleanly inside clack's `p.note` box.
 */
export function buildPostInstallNotes({
  preset,
  installedSkills = [],
  projectRoot: _projectRoot,
  scaffoldRan = true,
  noScaffold = false,
  thirdPartySuggestions = [],
}) {
  const lines = [];
  const hasPrepare = installedSkills.includes('ns-harness');
  const hasSdd = installedSkills.includes('ns-spec-driven');

  if (noScaffold) {
    lines.push('Skills installed (--no-scaffold). Scaffold skipped.');
    lines.push('');
  } else if (scaffoldRan) {
    lines.push('Scaffold + AGENTS.md baseline written.');
    lines.push('');
  } else {
    lines.push('Skills installed (scaffold paths already present — nothing new written).');
    lines.push('');
  }

  lines.push('────────────────────────────────');
  lines.push('Next steps (in your AI agent)');
  lines.push('');

  if (hasPrepare) {
    lines.push('  After install or update, run in your AI agent:');
    lines.push('    /ns-harness prepare this repo');
    lines.push('');
    lines.push('  Builds architecture rules, brownfield context, and AGENTS.md.');
    lines.push('  Skip only if greenfield (no application code yet).');
    lines.push('');
    lines.push('  Chain (one session):');
    lines.push('    architecture-rules → sync → brownfield → reverse-spec → AGENTS.md');
    lines.push('');
    lines.push('  Re-run when context goes stale (major refactors / stack changes).');
    lines.push('');
  } else {
    lines.push('  After install or update (when code exists):');
    lines.push('    /ns-harness architecture-rules → harness sync → /ns-harness agents-md');
    lines.push('');
  }

  if (hasSdd) {
    lines.push('  Delivery (spec → tasks → implement):');
    lines.push('    Skill:   /ns-spec-driven');
    lines.push('    Auto-sizes Small / Medium / Large and runs internal phases via references/.');
    lines.push('');
  }

  lines.push('  Optional complements (UI, docs, security hygiene):');
  lines.push('    npx @nextstage-brasil/harness --skill ns-frontend-design --skill ns-docs-writer --skill ns-best-practices --no-scaffold -y');
  lines.push('');
  lines.push('  Project-local skills (author in .agents/skills/):');
  lines.push('    See ns-harness → references/project-skill-authoring.md');
  lines.push('');
  lines.push(...formatThirdPartySuggestions(thirdPartySuggestions));
  lines.push('────────────────────────────────');
  lines.push('Extras');
  lines.push('');
  lines.push('   Guide:    .nextstage-harness/README.md');
  lines.push('   New rule:  npx @nextstage-brasil/harness add-rule <name>');
  lines.push('   Sync:      npx @nextstage-brasil/harness sync');
  lines.push('   Update:    npx @nextstage-brasil/harness update');
  lines.push('   Agents:    npx @nextstage-brasil/harness agents');
  lines.push('');
  if (hasSdd) {
    lines.push('Delivery: /ns-spec-driven (clarify → spec → tasks → implement → close)');
  }

  return lines.join('\n');
}

/**
 * Third-party skills are never installed by the harness. List them so a human
 * can review the source first and install only what they trust.
 */
function formatThirdPartySuggestions(suggestions) {
  if (suggestions.length === 0) return [];
  const lines = [
    '  Optional third-party skills (NOT installed — review source before installing):',
    '    Unpinned upstream content runs with your agent\'s permissions.',
  ];
  for (const skill of suggestions) {
    lines.push(`    - ${skill.id} (${skill.source}) — ${skill.label}`);
  }
  lines.push('    Install after review: npx skills add <source>@<commit-sha> --skill <id>');
  return lines;
}

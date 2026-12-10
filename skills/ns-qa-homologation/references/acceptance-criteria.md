# Q2 Acceptance criteria

Turn intake into testable `AC-n` with criticality + origin. Output `<run_dir>/acceptance.yml` (shape: `../templates/qa-acceptance.schema.json`). Never stop for missing ACs — derive + mark (autonomy rule).

## Sources (priority)

Issue = source of truth. Dev handoff never widens or narrows scope alone.

| # | Source | `source` |
| - | ------ | -------- |
| 1 | Issue description AC section / checklist (`issue-lines.json` lines `L-n`, Q1) | `issue` |
| 2 | Human comments amending scope (intake) — later comment wins; cite it | `issue` |
| 3 | Version requirements when issue maps to a version: `docs/versions/<version_san>/sdd/requirements.md` `#### Acceptance criteria:` | `issue` |
| 4 | AC synthesis of `ns-execution-gitlab-issue` (`--ac-file`: checkbox lines under `#### Acceptance criteria:`) | `issue` |
| 5 | Dev handoff `<run_dir>/dev-handoff.md` (Q1 `handoff.json`: local file or `ns-dev:handoff` comment; `stale` still usable) — reuse its `AC-n` id when text matches an AC from 1–4; verify steps = hints only; criticality suffix = hint, QA may re-rate | as matched AC; handoff-only AC → `derived` (`assumption`: from dev handoff) |
| 6 | Issue intent + MR diff + bug "expected vs actual" when 1–5 silent | `derived` |

Same behavior in two sources → one AC; `origin` cites both.

## Issue line completeness

`issue-lines.json` (Q1, `intake.md`) lists every checklist item + list item under a criteria heading of the description. Run created by 0.8.0+, lines present → `--check-plan` requires:

- every `L-n` in ≥ 1 AC `issue_lines`, or in top-level `excluded_lines` `{line, reason, cited_comment?}` (scope removed by a comment, duplicate, not testable) — never both;
- `issue_lines` only on `source: issue` ACs (derived AC citing the issue = error);
- `source: issue` AC without `issue_lines` → `origin` names its source (comment, requirements, synthesis).

No lines (free-text issue) → no completeness check; ACs from rows 2–6 as usual.

## Rules

- One observable behavior per AC. Split compound ("save and notify" → 2 ACs).
- Ids `AC-1..n` in source order; stable across resumed runs.
- `text`: expected behavior as observable outcome (screen/API/data), not implementation.
- Bug report: AC = expected behavior + "defect no longer reproduces" with original steps.
- `ambiguity: ambiguous` when wording admits >1 test outcome. Pick most literal reading → `assumption`.
- `source: derived` or `ambiguity: ambiguous` → `assumption` REQUIRED (gate checks).
- Derived **critical** AC → verdict cap With reservations (`verdict-rubric.md`); report names the assumption.
- Do not invent product rules absent from all sources. No evidence → no AC; note gap in report §7.

## Criticality

| Level | Use when failure means |
| ----- | ---------------------- |
| `critical` | Core flow blocked, data loss/corruption, money, security, permissions |
| `high` | Main path of the change wrong |
| `medium` | Secondary path, edge case, recoverable error |
| `low` | Copy, cosmetic, non-blocking UX |

Weights (verdict confidence, judge coverage/depth): profile `verdict.criticality_weights`.

## Shape

```yaml
acceptance_version: 1
issue: <group/project>#<iid>
criteria:
  - id: AC-1
    text: "<observable expected behavior>"
    source: issue            # issue | derived
    criticality: critical    # critical | high | medium | low
    ambiguity: clear         # clear | ambiguous
    origin: "<issue section / comment / file>"
    issue_lines: [L-1]       # issue-lines.json ids this AC tests
  - id: AC-2
    text: "<observable expected behavior>"
    source: derived
    criticality: medium
    ambiguity: clear
    assumption: "<what was assumed and why>"
excluded_lines:              # issue lines with no AC
  - { line: L-2, reason: "<why>", cited_comment: "<author, date>" }
```

YAML subset: `profile-schema.md` → YAML subset. Quote any `text` containing `: ` or `#`.

## Gate

Schema valid + unique ids + assumptions present + issue line completeness. Checked with plan: `qa_gate.py --check-plan <run_dir>` (Q4).

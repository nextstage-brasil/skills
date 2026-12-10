# Q6 Execution lanes

Run `plan.yml` scenarios against Q5 env, in plan order (risk order). Output `<run_dir>/qa-ledger.json` (`../templates/qa-ledger.schema.json`), `results/` (JUnit rounds), `runner/` (round manifests), `evidence/` (captures + assertion records). Runs at effective ≥ L1 only. Failures: `failure-triage.md`. Browser tools: `browser-tools.md`. Runner rounds: `runner-rounds.md`.

## Lanes

| Lane | Scenarios (Q4 assigns) | Evidence | Pass needs |
| ---- | ---------------------- | -------- | ---------- |
| `runner` | positive, negative, business_rule, regression with deterministic assertion | JUnit (`results/`), screenshot, `runner_video` | ≥1 `junit` |
| `browser` | usability, visual, responsive, exploratory; all when `runner: none` | screenshot, console, network, assertion | ≥1 screenshot; tool with `navigate` + `screenshot`; 0.9.0+: pass ≥1 assertion `match: true`, fail ≥1 `match: false` |

Runner first: anything assertable becomes executable spec. Browser lane = complement, never substitute for a runner scenario.

## Ledger skeleton (Q6 start)

Write before first run:

| Key | From |
| --- | ---- |
| `run_id`, `issue`, `mr` | `run.json`, `intake.md` (`mr: null` when none) |
| `environment {commit, url, health, resets}` | `env.json` (`resets` = ENV resets so far, run-wide) |
| `criteria[]` | `acceptance.yml` (`id`, `text`, `source`, `criticality`) |
| `scenarios[]` | `plan.yml`, same order: `status: not_run`, `not_run_reason: "pending execution"`, `attempts: 0`, `triage: null`, `data_source` (Q5), `evidence: []`, `history: []`; browser lane + `tool` (`browser-tools.md`) |
| `findings`, `judge_rounds` | `[]` (`adherence` added at Q7b) |
| `residual_state` | `environment.md` → `residual_state` |

Every planned scenario stays in ledger. Never delete one to go green.

## Runner lane

1. **Spec source**, profile `execution.e2e_authoring`:

| Value | Author with |
| ----- | ----------- |
| `auto` | E2E repo own skills (routed by its `AGENTS.md`) when present; else `ns-e2e-tests` |
| `repo-local` | E2E repo own skills; none found → stall |
| `ns-e2e-tests` | `ns-e2e-tests` homologation mode (`runner: playwright` → its `references/playwright-architecture.md`) |

2. **Reuse first:** plan `existing` hit → run that spec. New/adjusted spec only when no hit covers scenario.
3. **Where:** run-owned worktree of E2E repo, from `<remote>/<base_branch>` (`e2e_git`; none → `origin/HEAD`), fetched first: `git -C <e2e_root> worktree add --detach .worktrees/qa-<run_id>-e2e <remote>/<base>` (register `kind: worktree`, `via: agent`, `repo_root: <e2e_root>`, `id` relative to it, in `run.json` before writing; `--check-run`). **In-repo E2E folder** (monorepo: `e2e_root` is a subdirectory of the product repo, no own `.git`): worktree of the whole repo, `git -C . worktree add --detach .worktrees/qa-<run_id>-e2e <remote>/<base>`, `repo_root: .`, `id` = `.worktrees/qa-<run_id>-e2e`; specs live under `<e2e_root>/` inside it. Never write specs in human checkout. No commit/push in Q6 (L3: Q8, `automation-handoff.md`). Q10 removes it on full success only.
4. **Tags** in `it`/`test` title: `@<iid>:S-n` + one `@<iid>:AC-n` per covered AC (`<iid>` = dev issue number; runs before 0.9.0: `@S-n` / `@AC-n`); coexist with `@smoke` / `@regression`. Bare `@S-n` in 0.9.0+ run = route hint, never credit; other issue's number ignored. Exact tokens; mapping: `junit_to_ledger.py` docstring.
5. **Run** one round per invocation: `python3 scripts/qa_runner.py command --run-dir <run_dir> --profile <md> --spec <path>... [--reused <path>]...` → lint, manifest `runner/results-run-<n>.json`, argv (retries 0, base URL = run env, JUnit → `results/run-<n>/`, raw → `raw/results-run-<n>/`). Run argv in printed `cwd` + `env`. Never hand-build runner command (`runner-rounds.md`).
6. **Merge** each round once: `python3 scripts/junit_to_ledger.py --ledger <run_dir>/qa-ledger.json --junit results/run-<n>/ [--change S-<n>=<env_reset|reseed|spec_fix>]...` → one history run per mapped scenario + junit evidence; terminal triage applied (non-terminal → `not_run` "triage in progress"). Closed `fail`/`flaky`/`blocked` scenario (shared spec re-run) → no run, `ignored_terminal`; now passing → `contradicts: true`, `stall: true` → **stall** (`failure-triage.md`), never ignored. `unmapped` / `skipped` → fix tags or spec, new round. Recorded fields + refusals: `runner-rounds.md` → Merge.
7. **Captures:** `qa_evidence.py add` per scenario (see **Evidence**).
8. Failed run → `failure-triage.md` (record `health`, `signals`, `suggested_class` on that run, then `qa_triage.py`).

## Browser lane

1. Tool + capability probe: `browser-tools.md`. No tool → scenario `blocked`, `tool: {name: none, missing: [...]}`, `triage: ENV`, `blocked_reason`; runner lane continues.
2. Per run: navigate → act → assert on a11y snapshot → record assertion → mask PII → screenshot → console + network (when capable).
3. **Assertion record** per check → `qa_evidence.py add --kind assertion` (`browser-tools.md` → Assertion records). Report "Got" = last unmet record.
4. Append history run by hand: `{outcome, change, health, signals, suggested_class}` (no `source`; failed run + `failure`: observed text, one line ≤ 300 chars, no secrets), `attempts` = history length. Then triage. `failure` required on failed runs when `run.json` `skill_version` ≥ 0.7.0.
5. Console JS errors / unexpected 4xx-5xx → candidate finding (`class` per project, `reproduced` ≥1); never silently ignored.

## Evidence

| Step | Command |
| ---- | ------- |
| Capture | Tool writes raw file under `<run_dir>/raw/` (never directly into `evidence/`) |
| Normalize + hash + ledger | `python3 scripts/qa_evidence.py add --run-dir <run_dir> --profile docs/context/qa-profile.md --scenario S-<n> --kind <screenshot\|console\|network\|runner_video\|assertion> --file <raw> --label "<what it shows>" [--pii-masked <selector>]... --ledger <run_dir>/qa-ledger.json` |
| Verify + index | `python3 scripts/qa_evidence.py index --run-dir <run_dir> --ledger <run_dir>/qa-ledger.json` → `evidence/index.md` |

- Name `evidence/S-<n>-<seq>-<slug>.<ext>`; JUnit `results/<round>/<name>.xml` (before 0.9.0 also `results/<name>.xml`). Gate rejects other layouts.
- **PII** (closed by default): before each screenshot hide every profile `evidence.pii_fields` selector in DOM (script channel of tool); pass each masked (or absent) selector as `--pii-masked`. No OCR. Selector not masked, or `pii_fields` `[]` / absent → `pii_scrubbed: false` → withheld at Q9, kept locally (`publication.md`, `cleanup.md`). `none_on_screens` → `pii_scrubbed: true`.
- Kind outside `evidence.capture` → refused (`assertion` always allowed: not a capture). Symlinks, unsafe labels, content not matching extension → refused (exit 2).

## Data

Only Q5-prepared run data (`environment.md` → data cycle). `data_source` per scenario: `real` | `db_fixture` | `response_intercept` (runner stub, last rung). Reseed = DATA retry (`failure-triage.md`).

## Gate

| Check | Pass |
| ----- | ---- |
| Every scenario terminal | `pass` / `fail` / `flaky` / `blocked` (+`blocked_reason`) / `not_run` (+`not_run_reason`, never skeleton `pending execution`: gate rejects); replay of `history` matches (`qa_triage.py`) |
| Evidence | `qa_evidence.py index` exit 0 |
| Ledger | `python3 scripts/qa_gate.py --check-ledger <run_dir>/qa-ledger.json` exit 0 (`blocked: true` allowed → Blocked reasons). Ledger `criteria` = `acceptance.yml` (once Q4 passed: no AC re-rated or dropped); scenarios = `plan.yml` ids, lane, type, covers (`plan_checked`); each runner run re-read from own `source` round (same outcome, one run per round, every file cited); 0.9.0+ round binding (`runner-rounds.md` → Gate) |

Then `run.json`: Q6 `passed`, `phase: Q6`. Exit 2 → fix ledger per `errors` (never edit results to fit); same error twice unchanged → stall.

## Resume

Re-read `run.json`, then ledger. Next scenario = first `not_run` "pending execution", or first whose `qa_triage.py` action is non-terminal. Never re-merge a round (refused).

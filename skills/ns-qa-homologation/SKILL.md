---
name: ns-qa-homologation
description: "(NS) Acceptance homologation (QA) of a delivered GitLab issue: profile, ACs, MR impact, risk-ordered plan, evidence, verdict, homologation score, approved publication. Explicit only: \"homologate <URL>\", \"homologar\", \"acceptance QA\", /ns-qa-homologation. Do NOT: implement or bare ISSUE_URL (ns-execution-gitlab-issue), delivery proof (ns-judge), E2E specs (ns-e2e-tests), code review (ns-reviewer)."
license: Apache-2.0
metadata:
  author: nextstage-brasil
  version: "0.9.0"
depends:
  - ns-harness
  - ns-e2e-tests
  - ns-judge
  - ns-reviewer
---

# QA Homologation

Acceptance homologation of a **delivered** issue against the running system. Phases Q0–Q10, state on disk, project values only in QA profile. Evaluates product, not code: `ns-judge` proves diff vs ACs; this skill homologates behavior. Verdict scale (4 levels + confidence) + homologation score belong here only — `ns-judge` "no second rubric" rule stays inside `ns-judge`. Ledger consistency stays binary (`qa_gate.py` exit 0 or reject).

## Implementation status (v0.9.0)

| Delivered | Phases | Level |
| --------- | ------ | ----- |
| **Yes** (Phase 1) | Q0 boot, Q1 intake, Q2 criteria, Q3 impact, Q4 plan, local report | L0 |
| **Yes** (Phases 2–4) | Q1 status sync, Q5 env + data, Q6 execution + evidence, Q7 verdict, Q7b judge + completion loop, Q10 cleanup | L1 |
| **Yes** (Phase 4) | Q9 preview approval + publication + result status | L2 |
| **Yes** (Phase 5) | Q8 automation: E2E branch + MR before Q9 | L3 |
| **Yes** (Phase 6) | Routing row 0 (keyword), `qa-agent` bridge, dev → QA handoff (`qa-handoff.md`) | — |

**Caps:** `environment.provider: none` runs as **L0**; `# inferred` field → ≤ L1. `qa_gate.py --check-profile` returns `autonomy_effective` + `autonomy_caps`; report §1 states declared vs effective + reasons. Never run a phase marked No.

## Routing

Explicit invocation only — no automatic URL routing. Entry = priority 0 keyword ("homologate" / "homologar" / "acceptance QA") or **`/ns-qa-homologation <ISSUE_URL or IID>`**. Keyword + URL ≠ bare `ISSUE_URL` — keyword wins. Bare `ISSUE_URL` → `ns-execution-gitlab-issue`. Runs in-session; `qa-agent` bridge only when asked by name. Dev flow leaves `qa-handoff.md`, never starts QA. Triggers: `references/entry-triggers.md`.

| Need | Target |
| ---- | ------ |
| Implement / fix issue | `ns-execution-gitlab-issue` / `ns-coder` |
| Diff vs ACs after `Code Review: Approved` | `ns-judge` |
| Write / refactor E2E specs (Q6 runner lane, Q8) | E2E repo own skills; none → `ns-e2e-tests` (`references/execution-lanes.md`) |
| Review generated E2E specs (Q8) | profile `policy.e2e_reviewer` (default `ns-reviewer`) |
| GitLab tool contracts | `mcp-gitlab-usage` (MCP-provisioned; read before first MCP call; runtime only, never `depends`) |

## Session boot

`../ns-harness/references/session-boot.md` — cold start only. Never tool-Read `AGENTS.md`. Docker/E2E/tracker authorization scope: `../ns-harness/references/acceptance-tier.md` (human invocation = "asked in this run"; scope = profile + effective level).

## Autonomy levels

| Level | Execute | Publish comment | Status | E2E commit/MR |
| ----- | ------- | --------------- | ------ | ------------- |
| L0 plan | no | no | no | no |
| L1 execute | yes (verdict + score informative) | no (local report) | Q1 sync only | no |
| L2 publish | yes | yes, after human approval | yes | no |
| L3 autonomous | yes | yes, after human approval | yes | own branch, never merge |

Effective level = min(profile `autonomy_level`, L1 if any `# inferred` field, L0 if `environment.provider: none`, highest implemented level). New profile starts L1; raising = human edit.

## Invariants (every level)

Never: close issue · log time · merge · push base/protected branch · `--force` / `--no-verify` / rewrite pushed commit · change product code · print credentials · remove a resource not registered in this run's `run.json` · publish comment or final status without human approval of the exact preview (`qa_publish_plan.py`) · publish below `judge.min_score` without the human answer `publish_anyway` (comment only) or `publish_with_status` · set result status when issue left `qa_running` or newer run exists (`status-check`) · weaken/skip an assertion or use `force` to go green.

## Run directory

`evidence.dir` from profile (default `docs/qa/{run_id}`, gitignored, never versioned). `run_id` = `<dev iid>-<UTC YYYYMMDDTHHMMZ>`.

| File | Phase | Content |
| ---- | ----- | ------- |
| `run.json` | Q0 | Manifest `templates/qa-run.schema.json`: `run_id`, `skill_version` (this skill's `metadata.version`), issues, level (declared/effective/caps), `profile_sha256`, provider, `phase` (last gate passed), `phases[]`, `mr` (Q1 pin), `created_resources[]` (registered at creation; worktree `repo_root`), `checkpoints[]`, `pauses[]`, `publication` (Q9 approvals + outcome), `superseded` |
| `intake.md`, `issue-description.md`, `issue-lines.json` | Q1 | `references/intake.md` |
| `acceptance.yml` | Q2 | `references/acceptance-criteria.md` |
| `impact.md` | Q3 | `references/impact-mapping.md` |
| `plan.yml` | Q4 | `references/test-design.md` |
| `env.json`, `env/<command>-<n>.json` | Q5 | `references/environment.md`, `references/qa-env-contract.md` |
| `qa-ledger.json`, `results/<round>/*.xml`, `runner/*.json`, `evidence/` (+ `index.md`), `raw/` (+ `raw/spec-fix/`) | Q6 | `references/execution-lanes.md`, `references/runner-rounds.md`, `references/failure-triage.md` |
| `verdict.json` | Q7 | `references/verdict-rubric.md` |
| `qa-judgment.json`; ledger `adherence`, `judge_rounds` | Q7b | `references/homologation-judge.md` |
| `report.md` | after Q4 (L0) / Q7b | `scripts/qa_report.py render` + agent slots: `references/report-rendering.md` (L2+: comment body) |
| `automation/run-<k>/`, `automation/mr.md`; `run.json` `automation` | Q8 | `references/automation-handoff.md` |
| `preview.md`, `publish.json`, `publish-payload.md` (offline) | Q9 | `references/publication.md` |
| Profile `cleanup.log` (shared, append-only) | Q10 | One line per run: `references/cleanup.md` |

**Resume:** same dev issue + earlier `run.json` → read MR head again (`read_merge_request`), then `qa_gate.py --check-resume <run.json> --mr-head <sha|none>`: `resume` → next phase, never redo a passed gate; `superseded` (MR head moved, MR appeared/vanished; run.json marked, resources kept for its own cleanup) or `done` (Q10 passed = end state) → new run at Q0. Open pause → re-ask its question, wait. Inside Q6: `references/execution-lanes.md` → Resume. Context compaction → re-read `run.json` first.

## Phases

| Phase | Output | Exit gate | Status |
| ----- | ------ | --------- | ------ |
| Q0 Boot | `run.json` | python3 present; profile valid (`--check-profile` exit 0); GitLab MCP reachable | Ready |
| Q1 Intake | `intake.md`, `issue-lines.json` | dev issue resolved; MR found or absence declared, pinned in `run.json` `mr`; `qa_issue_lines.py` run on saved description; status guard (≥L1: applied, every side `*_running`; L0: recorded) | Ready |
| Q2 Criteria | `acceptance.yml` | every AC `source: issue\|derived`; derived/ambiguous carry `assumption` | Ready |
| Q3 Impact | `impact.md` | every area linked to ≥1 scenario (checked at Q4) | Ready |
| Q4 Plan | `plan.yml` | `--check-plan` exit 0 (coverage, minimum types, risk order, every issue line → AC or `excluded_lines`) | Ready |
| Q5 Environment | `env.json` | `qa-env health` + profile `health_checks` ok; MR commit = deployed commit or its ancestor (MR files reworked after it → verdict cap) | Ready (≥L1) |
| Q6 Execution | ledger + evidence | every scenario terminal; `qa_evidence.py index` + `--check-ledger` exit 0 | Ready (≥L1) |
| Q7 Verdict | `verdict.json` | `--verdict` exit 0 | Ready (≥L1) |
| Q7b Judge | `qa-judgment.json`, `report.md` | `loop.state` `passed`; `ended_below_min` + `below_min_score` answer `publish_anyway` / `publish_with_status` (L2+ only); `blocked` → Q10 outcome `blocked` | Ready (≥L1) |
| Q8 Automation | E2E branch + MR, or no-op | `record-mr` (≥`stability_runs` green on one spec set, review 10 + lint clean, ≤3 rounds) → `passed`; `plan` no-op → `skipped` | Ready (L3) |
| Q9 Approval + publish | `preview.md`, `publish.json` | approved preview published (`record` → outcome `published`) | Ready (≥L2) |
| Q10 Cleanup | `cleanup.log` line | plan from `qa_cleanup_plan.py`; registered resources only; stop on first failure | Ready (≥L1) |

### Q0 Boot

1. `command -v python3` and version ≥ 3.9. Missing/older → **stop** with reason. Deliberate divergence from `ns-judge` (which skips scripts when Python is absent): homologation output must rest on the deterministic gate, never on narrative.
2. Profile `docs/context/qa-profile.md` absent → `references/profile-discovery.md`, then continue.
3. `python3 scripts/qa_gate.py --check-profile docs/context/qa-profile.md --repo .` — exit 3 → stop, list `errors`; never rediscover an existing profile. Keep `warnings` for report.
4. Read `tracker.status_source` (single source of status names). GitLab MCP unavailable → stop (stall rule).
5. Create run dir + `run.json` (level + `skill_version` from step 3); register run dir as `evidence_dir` (`via: agent`); `--check-run` exit 0.

### Q1–Q4

Follow each reference in order. One artifact per phase; update `run.json.phase` after each gate. L0: MCP **read** tools only. ≥L1: Q1 status sync via `set_issue_status` (`references/intake.md`); only tracker write before Q9.

### Q5 + Q6 (effective ≥ L1)

Q5: `references/environment.md` + `references/qa-env-contract.md`. Q6: `references/execution-lanes.md` (runner lane first, browser lane complement, ledger, evidence), `references/browser-tools.md`, `references/failure-triage.md` (classes, caps, checkpoint, stall). Every created resource → `run.json` at creation, then `--check-run`. ENV exhausted / commit mismatch → stop executing; ledger records it (Blocked).

### L0 report

`qa_report.py render` (`references/report-rendering.md`): §1 verdict not computed + level downgrade + every cap reason; fill `conclusion` slot; `qa_report.py check`. Q5–Q10 never run.

### Q7 + Q7b (effective ≥ L1)

Q7: `references/verdict-rubric.md` — `qa_gate.py --verdict` → `verdict.json`. Q7b: `references/homologation-judge.md` — record adherence per executed scenario × AC, `qa_judge.py` → `qa-judgment.json`; `complement` → round on actionable gaps only (Q4 → Q5 → Q6 → Q7 → Q7b, `--record-round`); `blocked` (verdict Blocked, no actionable gap) → no pause, no publication, Q10 `blocked`; `ended_below_min` (any level) → `below_min_score` pause, nothing published or deleted; L1 answers `continue` / `stop` only. Then `qa_report.py render` → fill slots (`conclusion`, `card-note:S-<n>`) → `qa_report.py check` (`references/report-rendering.md`). L1: report local, no comment, no status beyond Q1.

### Q8 (effective L3)

`references/automation-handoff.md`: `qa_automation.py plan` → candidates (`automate: true`, runner, no existing coverage, ledger `pass`) or recorded no-op (Q8 `skipped`) → author in run-owned E2E worktree → `specs` (every changed file) → `qa_runner.py command --phase Q8` + `record-run` until stable → lint + reviewer (`policy.e2e_reviewer`) + `record-review` → `commit` / `record-commit` / push argv → `record-push` → MCP MR (no approval; never merge) → `record-mr` → Q8 `passed`. Script prints argv; agent runs them; never `--force`, never push base/protected.

### Q9 (effective ≥ L2)

`references/publication.md`: `qa_publish_plan.py preview` → show `preview.md` → `approval` → `payload` → MCP publish (marker check, all uploads first with `upload_url` as returned; any failure → post nothing, `preview --not-uploaded`, ask again) → `status-check` → `set_issue_status` only when it says `set` → `record` (`partial` when a later part failed) → Q9 `passed`. Guards: `references/publication-guards.md`. MCP down → offline payload.

### Q10

`references/cleanup.md`. `success` = every gate of effective level passed (L1: Q0–Q7b with judge loop `passed`; L2: + Q9 published with every capture uploaded; L3: + Q8 MR recorded or justified no-op). Otherwise keep all; report §8 names kept resources + leftover command; removal only on human request.

## Gate script

`scripts/qa_gate.py` (stdlib; shared parser `qa_yaml_lite.py`, schemas in `templates/`). Every script prints one compact JSON line (`ok`, `wrote`, `summary`; failure: first 10 `errors` + `error_count` + `errors_file`); `--verbose` → full JSON.

| Mode | Command | Exit |
| ---- | ------- | ---- |
| Profile | `--check-profile <profile.md> [--repo .]` | 0 valid; 3 invalid |
| Plan (L0) | `--check-plan <run_dir>` | 0 consistent; 2 rejected; 3 missing/unparseable |
| Issue lines (Q1) | `scripts/qa_issue_lines.py --run-dir <dir> --description <file in run dir>` | 0 `issue-lines.json` written; 2 refused (path, symlink); 3 unreadable |
| Verdict (Q7) | `--verdict <qa-ledger.json> --profile <md> [--evidence-dir <dir>]` | 0 `verdict.json` written; 2 ledger rejected; 3 unreadable / invalid profile / no `--profile` |
| Report | `scripts/qa_report.py render\|check --run-dir <dir> --profile <md> [--cleanup-plan <json>]` | 0 rendered / matches; 2 refused (gate, stale, slot rule, edited outside slots); 3 unreadable |
| Judge (Q7b) | `scripts/qa_judge.py --run-dir <dir> --profile <md> [--record-round [--added <item>]...]` | 0 judged; 2 ledger rejected / adherence missing / rounds inconsistent; 3 unreadable |
| Publication (Q9) | `scripts/qa_publish_plan.py preview\|approval\|payload\|status-check\|record --run-dir <dir> --profile <md> ...` | 0 done; 2 refused (level, gate, stale, score, approval, hash); 3 unreadable |
| Ledger | `--check-ledger <qa-ledger.json> [--evidence-dir <dir>]` | 0 consistent (may report `blocked: true`); 2 rejected; 3 unreadable |
| Run manifest | `--check-run <run.json>` | 0 consistent (may report `paused: true`); 2 rejected; 3 unreadable |
| Resume | `--check-resume <run.json> --mr-head <sha\|none>` | 0 `action` resume / superseded (marks run.json) / done; 2 run rejected; 3 bad input |
| qa-env output | `--check-env <output.json> [--run-id <id>]` | 0 contract kept; 2/3 → stall |
| Commit ancestry (Q5) | `scripts/qa_commit_ancestry.py --run-dir <dir> --repo . --mr-commit <sha> --env-commit <sha> [--mr-file <path>]...` (`--mr-file` required when env ahead) | 0 mr commit is env commit or its ancestor (writes `commit-ancestry.json`: `commits_ahead`, `retouched_files`); 2 not an ancestor / unknown commit; 3 invalid input |
| Cleanup plan | `scripts/qa_cleanup_plan.py --run <run.json> --outcome <o> [--profile <md>]` (`--profile` required for `success`: Q7b recomputed) | 0 plan written to `cleanup-plan.json` (`argv` per step; executes nothing); 2 run rejected / outcome unproven; 3 unreadable / invalid profile |
| Runner round | `scripts/qa_runner.py command --run-dir <dir> --profile <md> --spec <path>... [--reused <path>]... [--phase Q6\|Q8]` | 0 manifest written + argv (never executed); 2 refused (lint, worktree base/moved, target URL); 3 unreadable / usage |
| JUnit merge | `scripts/junit_to_ledger.py --ledger <ledger> --junit results/<round>/ [--change S-n=<c>]... [--dry-run]` | 0 merged; 2 refused (unsafe path/XML, nothing mapped, re-merge, partial round, copied report, no manifest / other URL / other E2E commit, spec change ≠ `--change`, triage break); 3 unreadable |
| Triage | `scripts/qa_triage.py --ledger <ledger> --scenario S-<n>` | 0 decision (writes nothing); 2 history breaks protocol; 3 bad input |
| Evidence | `scripts/qa_evidence.py add\|verify\|index ...` (`--kind assertion` = assertion record) | 0 done; 2 refused (name, symlink, content, record shape, PII/capture rule, unreferenced, hash); 3 unreadable |
| Automation (Q8) | `scripts/qa_automation.py plan\|specs\|record-run\|record-review\|commit\|record-commit\|record-push\|record-mr\|status --run-dir <dir> --profile <md>` | 0 done (argv printed, never executed); 2 refused (level, order, branch, spec change, worktree ≠ declared files, round, unstable, review, sha/url, `mr.md` edited, MR marker); 3 unreadable / usage |
| E2E lint (Q8) | `scripts/lint_e2e_antipatterns.py --root <worktree> [--config <json>] [--forbid-spec-intercepts] <spec>...` | 0 clean; 2 findings (file:line); 3 bad input |

Exit **1 never used** (unlike `ns-judge`, where 1 = skip). Exit 2 → fix artifact per `errors`, re-run (`--check-env`: stall instead). Ledger contract: `templates/qa-ledger.schema.json`; `mr: null`, commit mismatch, unhealthy env, ENV exhausted → `blocked_reasons`, not schema failure. `--check-ledger` also replays each scenario `history` (status/triage must match), re-reads each runner run's own JUnit `source` (same outcome; one run per round), 0.9.0+ round binding (`references/runner-rounds.md`), assertion records + cross-check (`references/failure-triage.md`), matches `plan.yml` (ids, lane, type, covers; required after Q4 passed), lane evidence, evidence layout, `adherence` pairs, `judge_rounds` chain.

## Checkpoint + stall

Detail + `run.json` records: `references/failure-triage.md`.

- **Checkpoint** every `execution.budget.checkpoint_min`: near it start no long step; at it finish in-flight cycle, pause + ask; wait indefinitely, delete nothing. "continue" → next window; "stop" → unrun = `not_run`, never `pass`; run incomplete.
- **Stall** (any time): failure outside triage classes, repeat without change, unexpected tool/MCP/env answer, unresolvable ambiguity, step outside profile/invariants → stop + ask: phase, what was tried, what is needed. Foreseen failures follow caps without asking.

## Approval before publish (Q9)

L2+ only, after all phases (incl. Q8 at L3). One `preview.md`: exact comment(s) with marker, attachments (file → scenario → AC, sha256, local folder), target status, target issue + project. Approve → publish exactly the approved file (payload parsed from it, hash-bound). Adjust → new preview, new hash. Do not publish → end incomplete, keep all. Waiting = indefinite; nothing published, changed, deleted meanwhile. Approval of the preview naming the project = MCP project confirmation. Q1 status sync + Q8 MR stay automatic.

## References

| File | When |
| ---- | ---- |
| `references/profile-schema.md`, `references/profile-schema-execution.md`, `references/profile-schema-policy.md` | Profile keys, YAML subset, gate extras, autonomy |
| `references/profile-discovery.md` | Q0, profile absent |
| `references/intake.md` | Q1 (incl. dev `qa-handoff.md`) |
| `references/acceptance-criteria.md` | Q2 |
| `references/impact-mapping.md` | Q3 |
| `references/test-design.md` | Q4 |
| `references/environment.md`, `references/qa-env-contract.md` | Q5; writing a project `qa-env` script |
| `references/execution-lanes.md` | Q6 lanes, ledger skeleton, spec source, evidence |
| `references/runner-rounds.md` | Runner command, round manifest, merge, spec fix diff, Q8 rounds |
| `references/browser-tools.md` | Q6 browser lane tool + capability probe |
| `references/failure-triage.md` | Any failed run; checkpoint; stall |
| `references/verdict-rubric.md` | Q7 verdict + confidence |
| `references/homologation-judge.md` | Q7b adherence, score, completion loop, `below_min_score` pause |
| `references/automation-handoff.md` | Q8 candidates, authoring, stability, review, git, MR |
| `references/publication.md`, `references/publication-guards.md` | Q9 preview, approval, MCP publish, status guard, partial publish, offline |
| `references/cleanup.md` | Q10; leftover removal |
| `references/report-rendering.md` | `report.md` render, slots, check (L2+: comment body) |
| `references/entry-triggers.md` | Trigger phrases |
| `templates/qa-profile.template.md`, `templates/qa-env.template.sh` | Profile / `qa-env` scaffolds |
| `templates/*.schema.json` | Profile / acceptance / plan / ledger / run / qa-env output / verdict / judgment contracts |
| `templates/qa-report-i18n.json` | Report + comment labels per language |

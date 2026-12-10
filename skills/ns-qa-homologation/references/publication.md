# Q9 Approval + publication

Effective L2+ only (L1: report stays local, no preview). GitLab only, via `mcp-gitlab-usage` tools at runtime (MCP-provisioned; read before first call; never catalog `depends`). `scripts/qa_publish_plan.py` posts nothing; agent calls MCP. Nothing published, no status changed, nothing deleted without approval of the exact preview. Q1 status sync stays automatic.

## Preconditions (script refuses, exit 2)

`run.json` valid · effective L2+ · Q7 + Q7b `passed` · L3: Q8 `passed` or `skipped` (automation before publication) · profile sha256 = `run.json` `profile_sha256` (no mid-run policy edit) · ledger passes gate (attachment hashes included) · `verdict.json` + `qa-judgment.json` equal recomputation (stale/edited → re-run) · judge `loop.state` ≠ `complement` · score ≥ `judge.min_score` or latest `below_min_score` answer `publish_anyway` · evidence_dir registered · `report.md`: non-empty; no marker prefix `ns-qa:run=`; run created by 0.7.0+ (`run.json` `skill_version`) → `report.md` = its rendering (`qa_report.py check`: slots aside, slot rules, balanced `<details>`; `report-rendering.md`); headings `## 1.` and `## 8.` present (numbered heading: ATX = ≤ 3 spaces, 1–6 `#`, number (leading zeros ok), `.` or `)`; or setext = numbered line over `===`/`---`; fenced code / HTML comments never headings; missing → refused); everywhere **except the title line** (first H1 before any numbered heading: issue text) **and the §2–§7 spans between the first `## 1.` and the first `## 8.`** (rest of title area, §1, §8, §9+, footer, out-of-order §2–§7 scanned), after normalization (entities decoded, NFKC, invisible chars + emphasis + link targets removed): **no** `x/10`, `x%` / `x percent` / `x por cento`, verdict line (`verdict:` / `veredito:` …) or verdict label in `en` or the profile `language` (`templates/qa-report-i18n.json`; case-insensitive, except labels equal to a scenario status word — `Blocked`, `Bloqueado` — case-sensitive), whatever the value. Words merely containing a label (`Prehomologated`) fine. Script summary block = single source of verdict, confidence, score; guard = safety net behind the renderer. Comment bodies: each part's `<details>` balanced; no secret (below).

## 1. Preview

`python3 scripts/qa_publish_plan.py preview --run-dir <run_dir> --profile docs/context/qa-profile.md` → `<run_dir>/preview.md` + open pause `{reason: preview_approval, phase: Q9}` in `run.json` (refused while any pause open). One file, all of:

| Part | Source |
| ---- | ------ |
| Target issue + project | QA issue (`kind=qa`); `qa_issues.mode: none` → dev issue (`kind=dev`) |
| Visibility | `tracker.comment_visibility` (default `internal`) → payload `internal` (`add_issue_comment` `internal: true`) |
| Status | QA issue only: Homologated → `tracker.status_result.homologated`; Not homologated → `homologation_rejected`; With reservations / Blocked → none (stays `qa_running`). Label name from `tracker.status_source`; key unset/absent → none + reason |
| Attachments | Screenshots with `pii_scrubbed: true`, ledger order: file, scenario, AC, sha256, comment part (batches of `tracker.attachments.max_per_comment`, default 10) + local evidence folder |
| PII masking | `evidence.pii_fields`: selector count, `none_on_screens`, or not declared |
| Withheld | `pii_scrubbed: false` screenshots: never posted, kept locally (Q10 too); part 1 names them |
| Verdict, confidence, score | Header rows + script-rendered summary block opening part 1, in profile `language`, from `verdict.json` + `qa-judgment.json` (verdict label + meaning, confidence %, test completeness score / min, loop, rounds; below-min note). Verdict reasons: report §7 |
| Not uploaded | Header row + part 1 reservation line (files, scenario, AC, local folder) after a failed upload (step 4); else `none` |
| E2E merge request | L3 only: header row + part 1 line `**E2E automation:**` from `run.json` `automation`: `<url> (!<iid>)` or `none — <skip reason>` (`automation-handoff.md`). Below L3: absent |
| Comment(s) | Part 1 = `<!-- ns-qa:run=<run_id>;kind=<dev\|qa> -->` + summary block + `report.md`. GitLab MCP rejects bodies > 10000 characters → text longer than `MAX_COMMENT_CHARS` (9500) continues in parts n ≥ 2. Cut preference: heading outside `<details>` > blank line outside > any line (no near-empty part); cut inside open `<details>` closes them at part end, reopens them (same summary + localized "(continued)") at next part start → every part balanced. Parts also grow with attachment batches. Part n ≥ 2 = `<!-- ns-qa:run=<run_id>;kind=<k>;part=<n> -->` + run id + n/total (+ continued text) |

Secret scan (exit 2; error = part + line + kind, never value): JWT, GitLab tokens (`glpat-`…), `Bearer <token>`, `password=` / `token=` / `api_key=` assignments, private key blocks, values of `auth.credentials_env` variables set in the environment (≥ 8 chars). Fix the source (slot text or artifact), regenerate.

Show `preview.md` verbatim (chat). Approving a preview naming target project = MCP project confirmation.

## 2. Answer

`qa_publish_plan.py approval --run-dir … --profile … --answer <approve|adjust|do_not_publish>` → resolves pause; `run.json` `publication.approvals[]` `{answer, preview_sha256, at}`. `approve` refused if `preview.md` differs from regeneration.

| Answer | Next |
| ------ | ---- |
| `approve` | Step 3 |
| `adjust` | Apply change (report wording, or new round via Q4–Q7b) → `preview` again → new hash → ask again |
| `do_not_publish` | End; nothing posted; run incomplete (Q10 `incomplete`, keep all) |

Waiting = indefinite; nothing published, changed, deleted meanwhile.

## 3. Payload

`qa_publish_plan.py payload …` → JSON parsed back from approved `preview.md`: target, `internal` (visibility), status, `not_uploaded`, comments (`marker`, `body`, `attachments` with run-dir-relative `path` + sha256), `preview_sha256`. Refused unless last answer `approve`, file sha256 = approved hash, file = regeneration. Publish exactly this.

## 4. Publish (uploads first, then comments)

1. `list_issue_comments` on target. Body contains a part's `marker` → skip that part and its files (MCP cannot edit notes; never duplicate).
2. Every remaining batch: `request_issue_attachment_upload` immediately before the batch (tokens expire); upload each file with `upload_url` + token **exactly as returned** (never rewrite scheme/host); collect attachment tokens. Token expired before posting → stall.
3. Any upload failure → post **nothing**; stop uploads; keep all files locally; `preview --not-uploaded <path>...` (failed + not attempted files) → new `preview.md` without them, reservation line + local paths in part 1, new hash → show human, `approval` again (no comment differing from the approved preview). No silent fallback.
4. All uploads ok → `add_issue_comment` per part in order, body exactly as payload + its attachment tokens + `internal` as payload.
5. After all parts: payload `status` non-null → `set_issue_status` on target (never `set_issue_labels`). Failure → stall.

MCP unavailable → `payload --offline` (writes `<run_dir>/publish-payload.md`) → `record --state offline` → tell human; Q9 not passed; keep all. Retry later allowed (offline outcome replaceable).

## 5. Record

`qa_publish_plan.py record … --state published [--not-uploaded <path>]... [--note-id <id>]...` → `<run_dir>/publish.json` + `run.json` `publication.outcome {state, evidence_upload, at[, withheld]}`. `--not-uploaded` must equal the approved preview's `Not uploaded` row exactly (else refused). `evidence_upload` derived, first match: offline → `none`; not-uploaded files → `partial`; withheld screenshots → `withheld` (+ `withheld` paths); no attachment → `not_needed`; else `complete`. Then `run.json` Q9 `passed` (gate: outcome `published`). Re-run after `published` refused (idempotent: Q9 three times = one comment).

Q10 outcome: `published` + `complete`/`not_needed`/`withheld` → `success` (`withheld` files kept: `cleanup.md`); `partial` → `upload_partial` (keep all; human attaches); offline → `gate_failure`.

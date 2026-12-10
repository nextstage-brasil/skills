#!/usr/bin/env python3
"""Run navigator + scaffolds for ns-qa-homologation. Stdlib only. Executes nothing but read-only git.

Subcommands (all: --run-dir RUN_DIR):
  next         [--profile MD] [--repo .]  next step: phase, card (references/phases/<Qn>.md), gate argv with the run's
               paths filled, record argv. Reads run.json only (+ qa-judgment.json loop state)
  phase        --profile MD --set Qn --state passed|running|failed|skipped [--note TEXT] [--repo .]
               passed: re-runs that phase's exit gate first (references/gate-commands.md); skipped: Q8 only.
               Then updates run.json phases[] (+ phase on passed), --check-run rules. Q5 passed + provider auto:
               marks the environment cache validated (healthy up, verified commit, pinned recipe)
  register     --kind KIND --id ID --via qa-env|agent [--repo-root PATH] [--phase Qn]
               appends a created_resources entry (default phase = the one after run.json phase), --check-run rules
  init-ledger  [--url-name app] [--browser-tool ID [--tool-missing CAP]...] [--repo .]
               Q6 start: qa-ledger.json skeleton from run.json + env.json + acceptance.yml + plan.yml (never
               overwrites)
  diff-plan    --base REF --head REF [--repo .] [--max-lines 300]
               Q3: changed files of base...head (local git, read-only), skipped by path, argv prefix to read the rest

Exit codes (1 never returned by design):
  0  done (written / printed)
  2  refused: run.json or ledger rule, gate not holding, phase not at this level / out of order, ledger exists,
     commit not local
  3  invalid input: unreadable artifact, invalid profile, bad usage, git unavailable
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MIN_PYTHON = (3, 9)
if sys.version_info < MIN_PYTHON:
    print(json.dumps({"mode": "run", "ok": False, "errors": ["python >= 3.9 required"]}))
    sys.exit(3)

sys.path.insert(0, str(Path(__file__).resolve().parent))

from qa_artifacts import (  # noqa: E402
    ACCEPTANCE_FILE,
    ENV_FILE,
    LEDGER_FILE,
    PLAN_FILE,
    RUN_FILE,
    TEMPLATES,
    read_json,
    read_yaml,
    require_profile_pin,
)
from qa_common import DEFAULT_PROFILE, InvalidInput, Rejected, utc_timestamp, write_json_atomic  # noqa: E402
from qa_diff_plan import DIFF_PLAN_FILE, MAX_LINES, diff_plan  # noqa: E402
from qa_env_cache import load as load_env_cache  # noqa: E402
from qa_env_cache import matches_pin  # noqa: E402
from qa_env_cache import save as save_env_cache  # noqa: E402
from qa_env_cache import validated  # noqa: E402
from qa_env_shell import Shell  # noqa: E402
from qa_next import RunPaths, decide, next_step  # noqa: E402
from qa_output import Output, add_verbose  # noqa: E402
from qa_phase_gates import SKIPPABLE, GateInput, gate_errors, level_problem, order_problems  # noqa: E402
from qa_profile_rules import load_valid_profile  # noqa: E402
from qa_resume import PHASE_ORDER  # noqa: E402
from qa_run_rules import AUTO_PROVIDER, check_run  # noqa: E402
from qa_scaffold import BrowserTool, ledger_skeleton, with_phase, with_resource  # noqa: E402
from qa_schema_lite import SchemaLiteError, load_schema  # noqa: E402
from qa_yaml_lite import YamlLiteError  # noqa: E402

EXIT_OK = 0
EXIT_REJECTED = 2
EXIT_INVALID = 3
ENV_PHASE = "Q5"


def _checked_run(run: object) -> dict:
    report = check_run(run, load_schema(TEMPLATES / "qa-run.schema.json"))
    if report.errors:
        raise Rejected(*(f"{RUN_FILE} {error}" for error in report.errors))
    return run


def _read_run(run_dir: Path) -> dict:
    return _checked_run(read_json(run_dir / RUN_FILE, RUN_FILE))


def _write_run(run_dir: Path, run: dict) -> str:
    _checked_run(run)
    path = run_dir / RUN_FILE
    write_json_atomic(path, run)
    return str(path)


def _valid_profile(args: argparse.Namespace, run: dict) -> Path:
    profile = Path(args.profile)
    load_valid_profile(profile, Path(args.repo).resolve(), load_schema(TEMPLATES / "qa-profile.schema.json"))
    require_profile_pin(run, profile)
    return profile


def _schema_valid(run_dir: Path, name: str, schema: str) -> dict:
    data = read_yaml(run_dir / name)
    errors = load_schema(TEMPLATES / schema).validate(data)
    if errors:
        raise Rejected(*(f"{name} {error}" for error in errors))
    return data


def cmd_next(args: argparse.Namespace) -> dict:
    run_dir = Path(args.run_dir)
    run = _read_run(run_dir) if (run_dir / RUN_FILE).exists() else None
    return {"step": next_step(run, RunPaths(run_dir, Path(args.profile), Path(args.repo)))}


def cmd_phase(args: argparse.Namespace) -> dict:
    run_dir = Path(args.run_dir)
    run = _read_run(run_dir)
    problem = level_problem(args.set, run["level"]["effective"])
    if problem:
        raise Rejected(problem)
    if args.state == "skipped" and args.set not in SKIPPABLE:
        raise Rejected(f"only {', '.join(SKIPPABLE)} may be skipped (no-op recorded by qa_automation.py plan)")
    updated = with_phase(run, args.set, args.state, utc_timestamp(), args.note)
    if args.state in ("passed", "skipped"):
        errors = order_problems(updated, args.set)
        gate = GateInput(run_dir, updated, _valid_profile(args, run), Path(args.repo))
        errors += gate_errors(args.set, gate)
        if errors:
            raise Rejected(*(f"{args.set} gate: {error}" for error in errors))
    result = {"wrote": _write_run(run_dir, updated), "phase": updated["phase"], "set": args.set, "state": args.state}
    if args.set == ENV_PHASE and args.state == "passed" and run["environment"]["provider"] == AUTO_PROVIDER:
        result["env_cache"] = _validate_env_cache(run_dir, run, Path(args.repo).resolve())
    return result


def _validate_env_cache(run_dir: Path, run: dict, repo: Path) -> str:
    """Q5 passed (healthy, commit verified) with the pinned recipe: the recipe is now proven (no L1 cap next run)."""
    cache = load_env_cache(repo)
    if not matches_pin(cache, run):
        return "not validated: cache is not the recipe pinned at Q0"
    env = read_json(run_dir / ENV_FILE, ENV_FILE)
    save_env_cache(repo, validated(cache, run["run_id"], env["commit"], utc_timestamp()), Shell())
    return "validated"


def cmd_register(args: argparse.Namespace) -> dict:
    run_dir = Path(args.run_dir)
    run = _read_run(run_dir)
    phase = args.phase or decide(run, run_dir).phase
    if phase not in PHASE_ORDER:
        raise Rejected("no phase to attribute the resource to: pass --phase Qn")
    resource = {"kind": args.kind, "id": args.id, "created_at": utc_timestamp(), "created_by_phase": phase,
                "via": args.via, **({"repo_root": args.repo_root} if args.repo_root else {})}
    updated = with_resource(run, resource)
    return {"wrote": _write_run(run_dir, updated), "resource": resource}


def cmd_init_ledger(args: argparse.Namespace) -> dict:
    run_dir = Path(args.run_dir)
    target = run_dir / LEDGER_FILE
    if target.exists():
        raise Rejected(f"{LEDGER_FILE} exists: edit it (never rebuild a ledger that may hold results)")
    run = _read_run(run_dir)
    tool = BrowserTool(args.browser_tool, tuple(args.tool_missing)) if args.browser_tool else None
    if args.tool_missing and tool is None:
        raise InvalidInput("usage: --tool-missing needs --browser-tool")
    ledger = ledger_skeleton(run, read_json(run_dir / ENV_FILE, ENV_FILE),
                             _schema_valid(run_dir, ACCEPTANCE_FILE, "qa-acceptance.schema.json"),
                             _schema_valid(run_dir, PLAN_FILE, "qa-plan.schema.json"), args.url_name, tool)
    errors = load_schema(TEMPLATES / "qa-ledger.schema.json").validate(ledger)
    if errors:
        raise Rejected(*(f"ledger skeleton {error} (fix the source artifact)" for error in errors))
    write_json_atomic(target, ledger)
    return {"wrote": str(target), "scenarios": len(ledger["scenarios"]), "criteria": len(ledger["criteria"])}


def cmd_diff_plan(args: argparse.Namespace) -> dict:
    plan = diff_plan(args.repo, args.base, args.head, args.max_lines)
    target = Path(args.run_dir) / DIFF_PLAN_FILE
    write_json_atomic(target, plan)
    return {"wrote": str(target), **plan}


_COMMANDS = {
    "next": cmd_next,
    "phase": cmd_phase,
    "register": cmd_register,
    "init-ledger": cmd_init_ledger,
    "diff-plan": cmd_diff_plan,
}


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):
        Output("run").emit({"ok": False, "errors": [f"usage: {message}"]})
        sys.exit(EXIT_INVALID)


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = _Parser(description="ns-qa-homologation run navigator + scaffolds", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)

    def sub(name: str) -> argparse.ArgumentParser:
        child = commands.add_parser(name, allow_abbrev=False)
        child.add_argument("--run-dir", required=True, metavar="RUN_DIR")
        child.add_argument("--repo", default=".", help="project root")
        add_verbose(child)
        return child

    nxt = sub("next")
    nxt.add_argument("--profile", default=DEFAULT_PROFILE, metavar="PROFILE_MD")
    phase = sub("phase")
    phase.add_argument("--profile", default=DEFAULT_PROFILE, metavar="PROFILE_MD")
    phase.add_argument("--set", required=True, choices=PHASE_ORDER, metavar="Qn")
    phase.add_argument("--state", required=True, help="passed | running | failed | skipped (run.json schema)")
    phase.add_argument("--note")
    register = sub("register")
    register.add_argument("--kind", required=True, help="created_resources kind (run.json schema)")
    register.add_argument("--id", required=True)
    register.add_argument("--via", required=True, help="qa-env | agent (run.json schema)")
    register.add_argument("--repo-root", help="worktree only: repo it belongs to, relative to the project root")
    register.add_argument("--phase", choices=PHASE_ORDER, metavar="Qn")
    ledger = sub("init-ledger")
    ledger.add_argument("--url-name", default="app", help="env.json urls entry under test (default app)")
    ledger.add_argument("--browser-tool", metavar="ID", help="browser lane tool chosen by the probe, or none")
    ledger.add_argument("--tool-missing", action="append", default=[], metavar="CAP")
    diff = sub("diff-plan")
    diff.add_argument("--base", required=True, metavar="REF")
    diff.add_argument("--head", required=True, metavar="REF")
    diff.add_argument("--max-lines", type=int, default=MAX_LINES)
    return parser.parse_args(argv)


_SUMMARY_KEYS = {
    "next": ("step",),
    "phase": ("phase", "set", "state", "env_cache"),
    "register": ("resource",),
    "init-ledger": ("scenarios", "criteria"),
    "diff-plan": ("argv_prefix", "max_lines", "review", "skipped"),
}


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv if argv is not None else sys.argv[1:])
    run_dir = Path(args.run_dir)
    output = Output("run", verbose=args.verbose, errors_dir=run_dir if run_dir.is_dir() else None)
    try:
        code, payload = EXIT_OK, {"command": args.command, "ok": True, "errors": [], **_COMMANDS[args.command](args)}
    except Rejected as exc:
        code, payload = EXIT_REJECTED, {"command": args.command, "ok": False, "errors": exc.errors}
    except InvalidInput as exc:
        code, payload = EXIT_INVALID, {"command": args.command, "ok": False, "errors": exc.errors}
    except (YamlLiteError, SchemaLiteError) as exc:
        code, payload = EXIT_INVALID, {"command": args.command, "ok": False, "errors": [str(exc)]}
    except OSError as exc:
        code, payload = EXIT_INVALID, {"command": args.command, "ok": False,
                                       "errors": [f"write failed: {exc.strerror or exc}"]}
    if payload["ok"]:
        output.wrote = [payload["wrote"]] if "wrote" in payload else []
        output.summary = {key: payload[key] for key in _SUMMARY_KEYS[args.command] if key in payload}
    output.emit(payload)
    return code


if __name__ == "__main__":
    sys.exit(main())

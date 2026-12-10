#!/usr/bin/env python3
"""Adherence citations (ledger adherence[].cites): what proves that a scenario shows an AC. Stdlib only.

An `adherent: true` decision must cite proof that belongs to its scenario (references/homologation-judge.md):
  junit_case  results/<f>.xml cited by the scenario, with a test case tagged @S-<n> and @AC-<n>
  spec_line   <spec>:<line>, spec = a file this scenario ran (ledger history `spec`); the line must assert
  evidence    a capture of this scenario (not junit: cite junit_case instead)
Belonging is checked by --check-ledger (run dir only); the assertion on a spec line by qa_judge.py, which knows
where the run's E2E worktree is.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable, Iterable

from qa_common import JUNIT_KIND
from qa_junit_rules import JunitCase

# Assertion call on a spec line: expect(...), .should(...), assert..., .toHave...(...), .toBe...(...).
_ASSERTION = re.compile(r"\bexpect\s*\(|\.should\s*\(|\bassert\w*\s*[.(]|\.toHave\w*\s*\(|\.toBe\w*\s*\(")
_SPEC_LINE = re.compile(r"^(?P<path>[^:]+):(?P<line>[1-9][0-9]{0,6})$")

# Test cases a JUnit file maps to each scenario ({scenario id: cases}), or why the file is unreadable.
CasesOf = Callable[[str], "dict[str, list[JunitCase]] | str"]


def _split_spec_line(ref: str) -> tuple[str, int] | None:
    match = _SPEC_LINE.match(ref)
    return (match.group("path"), int(match.group("line"))) if match else None


def _junit_case_problem(scenario: dict, ac: str, ref: str, cases_of: CasesOf) -> str | None:
    cited = {entry["path"] for entry in scenario["evidence"] if entry["kind"] == JUNIT_KIND}
    if ref not in cited:
        return f"junit_case {ref} is not a junit evidence of {scenario['id']}"
    cases = cases_of(ref)
    if isinstance(cases, str):
        return f"junit_case {ref} unreadable: {cases}"
    tagged = [case for case in cases.get(scenario["id"], [])
              if scenario["id"] in case.scenarios and ac in case.criteria]
    return None if tagged else f"junit_case {ref}: no test case tagged @{scenario['id']} @{ac}"


def _spec_line_problem(scenario: dict, ref: str) -> str | None:
    parsed = _split_spec_line(ref)
    if parsed is None:
        return f"spec_line {ref} must be <spec path>:<line number>"
    specs = {attempt["spec"] for attempt in scenario["history"] if "spec" in attempt}
    if parsed[0] not in specs:
        return f"spec_line {ref}: {parsed[0]} is not a spec this scenario ran (ledger history spec)"
    return None


def _evidence_problem(scenario: dict, ref: str) -> str | None:
    captures = {entry["path"] for entry in scenario["evidence"] if entry["kind"] != JUNIT_KIND}
    if ref in captures:
        return None
    return f"evidence {ref} is not a capture of {scenario['id']} (a JUnit file is cited as junit_case)"


def _cite_problem(scenario: dict, ac: str, cite: dict, cases_of: CasesOf) -> str | None:
    """Why one citation does not belong to (scenario, ac); None = it does."""
    kind, ref = cite["kind"], cite["ref"]
    if kind == "junit_case":
        return _junit_case_problem(scenario, ac, ref, cases_of)
    if kind == "spec_line":
        return _spec_line_problem(scenario, ref)
    return _evidence_problem(scenario, ref)


def decision_problems(decision: dict, scenario: dict, cases_of: CasesOf) -> list[str]:
    """Every cited proof belongs to the scenario; an adherent decision cites at least one."""
    problems = [problem for cite in decision.get("cites", [])
                for problem in [_cite_problem(scenario, decision["ac"], cite, cases_of)] if problem]
    if decision["adherent"] and not decision.get("cites"):
        problems.append(f"{decision['scenario']}/{decision['ac']} adherent without cites: cite the proof "
                        "(junit_case, spec_line or evidence of this scenario)")
    return problems


def spec_line_problems(adherence: Iterable[dict], roots: list[Path]) -> list[str]:
    """Each cited spec line exists in the first root holding the spec and calls an assertion."""
    problems = []
    for decision in adherence:
        for cite in decision.get("cites", []):
            parsed = _split_spec_line(cite["ref"]) if cite["kind"] == "spec_line" else None
            if parsed is None:
                continue
            problem = _line_problem(parsed[0], parsed[1], roots)
            if problem:
                problems.append(f"adherence {decision['scenario']}/{decision['ac']} spec_line {cite['ref']}: {problem}")
    return problems


def _line_problem(spec: str, number: int, roots: list[Path]) -> str | None:
    if Path(spec).is_absolute() or ".." in Path(spec).parts:
        return "spec path must be relative to the E2E root (no '..')"
    path = next((root / spec for root in roots if (root / spec).is_file() and not (root / spec).is_symlink()), None)
    if path is None:
        return "spec file not found in the run's E2E worktree"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        return f"spec file unreadable ({exc})"
    if number > len(lines):
        return f"line {number} past the end of the file ({len(lines)} lines)"
    if not _ASSERTION.search(lines[number - 1]):
        return "line has no assertion (expect(, .should(, assert, .toHave…, .toBe…)"
    return None

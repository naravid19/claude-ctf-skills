#!/usr/bin/env python3
"""Drive the ctf-skills plugin the way a user does, and keep the proof.

Usage (any working directory; every path resolves to the repo root):

  python .agents/skills/verify-ctf-skills/verify.py doctor
  python .agents/skills/verify-ctf-skills/verify.py registration
  python .agents/skills/verify-ctf-skills/verify.py antigravity
  python .agents/skills/verify-ctf-skills/verify.py prompt "<user prompt>"
      [--model haiku] [--max-turns 4] [--allowed-tools "Skill Read Glob Grep"]
  python .agents/skills/verify-ctf-skills/verify.py run <label> -- <command> [args...]

Evidence goes to <tempdir>/verify-ctf-skills/<run-id>/ and the path is printed
on every run. Set VERIFY_RUN_ID to put several steps into one run folder.
Stdlib only, Python 3.12+.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PLUGIN = "ctf-skills"
PROBE_PROMPT = "Reply with the single word OK."
OPTIONAL_MODULES = ["pwn", "unicorn", "galois", "requests", "pytest"]


def evidence_dir() -> Path:
    run_id = os.environ.get("VERIFY_RUN_ID") or time.strftime("%Y%m%d-%H%M%S")
    path = Path(tempfile.gettempdir()) / "verify-ctf-skills" / run_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def claude_bin() -> str:
    path = shutil.which("claude")
    if not path:
        sys.exit("FAIL: `claude` is not on PATH")
    return path


def headless(args: list[str], out: Path, timeout: int) -> list[dict]:
    """Run `claude -p` with the repo as an inline plugin; save and parse stream-json."""
    cmd = [
        claude_bin(),
        "-p",
        "--plugin-dir",
        str(REPO),
        "--output-format",
        "stream-json",
        "--verbose",
        *args,
    ]
    proc = subprocess.run(
        cmd,
        cwd=REPO,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    out.write_text(proc.stdout, encoding="utf-8")
    if proc.stderr:
        out.with_suffix(".stderr.txt").write_text(proc.stderr, encoding="utf-8")
    events = []
    for line in proc.stdout.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return events


def result_of(events: list[dict]) -> dict:
    return next((e for e in events if e.get("type") == "result"), {})


def doctor(_: argparse.Namespace) -> int:
    ok = True
    manifest = REPO / ".claude-plugin" / "plugin.json"
    if not manifest.is_file():
        print(f"FAIL repo: no {manifest}")
        return 1
    print(f"ok   repo: {REPO} (plugin {json.loads(manifest.read_text())['version']})")

    if sys.version_info < (3, 12):
        print(f"FAIL python: {sys.version.split()[0]} < 3.12")
        ok = False
    else:
        print(f"ok   python: {sys.version.split()[0]}")

    claude = claude_bin()
    version = subprocess.run(
        [claude, "--version"], capture_output=True, text=True
    ).stdout.strip()
    print(f"ok   claude: {claude} ({version})")

    val = subprocess.run(
        [claude, "plugin", "validate", str(REPO)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    print(
        f"{'ok  ' if val.returncode == 0 else 'FAIL'} plugin validate: "
        f"exit {val.returncode}"
    )
    ok &= val.returncode == 0

    auth = subprocess.run([claude, "auth", "status"], capture_output=True, text=True)
    try:
        logged_in = json.loads(auth.stdout).get("loggedIn", False)
    except json.JSONDecodeError:
        logged_in = False
    # Not fatal: `registration` proves loading without a login; `prompt` needs one.
    print(
        f"{'ok  ' if logged_in else 'WARN'} claude auth: loggedIn={logged_in}"
        + ("" if logged_in else " (prompt will fail; run `claude auth login`)")
    )

    agy = shutil.which("agy")
    print(
        f"{'ok  ' if agy else 'WARN'} agy: "
        f"{agy or 'not on PATH (antigravity gate skipped)'}"
    )

    for mod in OPTIONAL_MODULES:
        found = importlib.util.find_spec(mod) is not None
        print(
            f"{'ok  ' if found else 'info'} module {mod}: "
            f"{'present' if found else 'missing'}"
        )

    dirty = subprocess.run(
        ["git", "status", "--short"], cwd=REPO, capture_output=True, text=True
    ).stdout
    print(f"info git: {len(dirty.splitlines())} changed path(s)")
    return 0 if ok else 1


def registration(_: argparse.Namespace) -> int:
    ev = evidence_dir()
    out = ev / "registration.stream.jsonl"
    events = headless(
        ["--model", "haiku", "--max-turns", "1", PROBE_PROMPT], out, timeout=300
    )
    init = next((e for e in events if e.get("subtype") == "init"), None)
    if init is None:
        print(f"FAIL: no init event in {out}")
        return 1

    want_skills = {
        f"{PLUGIN}:{p.parent.name}" for p in (REPO / "skills").glob("*/SKILL.md")
    }
    want_agents = {f"{PLUGIN}:{p.stem}" for p in (REPO / "agents").glob("*.md")}
    got_skills = {s for s in init.get("skills", []) if s.startswith(f"{PLUGIN}:")}
    got_agents = {a for a in init.get("agents", []) if a.startswith(f"{PLUGIN}:")}
    got_cmds = {c for c in init.get("slash_commands", []) if c.startswith(f"{PLUGIN}:")}
    plugins = [p for p in init.get("plugins", []) if p.get("name") == PLUGIN]

    checks = {
        "one ctf-skills plugin, loaded from this repo": len(plugins) == 1
        and Path(plugins[0].get("path", "")).resolve() == REPO,
        "every skills/*/SKILL.md registered as a skill": got_skills == want_skills,
        "every skill offered as a slash command": got_cmds == want_skills,
        "every agents/*.md registered as a subagent": got_agents == want_agents,
    }
    result = result_of(events)
    summary = {
        "plugin": plugins,
        "skills": {"want": sorted(want_skills), "got": sorted(got_skills)},
        "agents": {"want": sorted(want_agents), "got": sorted(got_agents)},
        "slash_commands": sorted(got_cmds),
        "checks": checks,
        "model_turn": {
            "is_error": result.get("is_error"),
            "result": result.get("result"),
        },
    }
    (ev / "registration.summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    for name, passed in checks.items():
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
    print(
        f"info {len(got_skills)} skills, {len(got_agents)} agents, "
        f"{len(got_cmds)} slash commands"
    )
    turn = (
        "ok"
        if result and not result.get("is_error")
        else f"WARN {result.get('result', 'no result event')}"
    )
    print(f"info model turn: {turn}")
    print(f"evidence: {ev}")
    return 0 if all(checks.values()) else 1


def prompt(args: argparse.Namespace) -> int:
    ev = evidence_dir()
    out = ev / f"prompt-{time.strftime('%H%M%S')}.stream.jsonl"
    extra = ["--model", args.model, "--max-turns", str(args.max_turns)]
    if args.allowed_tools:
        extra += ["--allowedTools", args.allowed_tools]
    events = headless([*extra, args.text], out, timeout=args.timeout)

    lines = [f"$ prompt: {args.text}"]
    for e in events:
        if e.get("type") != "assistant":
            continue
        for block in e.get("message", {}).get("content", []):
            if block.get("type") == "tool_use":
                lines.append(
                    f"tool_use {block['name']}: {json.dumps(block.get('input'))[:300]}"
                )
    result = result_of(events)
    lines.append(
        f"result is_error={result.get('is_error')} turns={result.get('num_turns')}"
    )
    lines.append(str(result.get("result", "no result event")))
    (out.with_suffix(".summary.txt")).write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"evidence: {out}")
    return 0 if result and not result.get("is_error") else 1


def run(args: argparse.Namespace) -> int:
    cmd = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not cmd:
        sys.exit("usage: verify.py run <label> -- <command> [args...]")
    ev = evidence_dir()
    proc = subprocess.run(
        cmd,
        cwd=REPO,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=args.timeout,
    )
    transcript = (
        f"$ {subprocess.list2cmdline(cmd)}\n# cwd {REPO}\n# exit {proc.returncode}\n"
        f"--- stdout\n{proc.stdout}--- stderr\n{proc.stderr}"
    )
    out = ev / f"run-{args.label}.txt"
    out.write_text(transcript, encoding="utf-8")
    print(transcript)
    print(f"evidence: {out}")
    return proc.returncode


TRUNCATED = "only the first 24000 are loaded"
CONTRIBUTOR_FILE = "AGENTS.md"  # repo instructions, never meant to load as a rule


def is_mirrored(path: str) -> bool:
    """True when `path` (ours) is a Mirrored File per the Path Mapping."""
    sys.path.insert(0, str(REPO))
    from scripts.upstream_manifest import load

    manifest = load()
    upstream = path.removeprefix("skills/")
    rule = manifest.classify(upstream)
    return bool(
        rule and rule.category == "mirrored" and rule.target_for(upstream) == path
    )


def antigravity(_: argparse.Namespace) -> int:
    """Gate G6 (ADR 0005): the repo loads as an Antigravity plugin as-is."""
    agy = shutil.which("agy")
    if not agy:
        print("FAIL agy is not on PATH")
        return 1
    ev = evidence_dir()
    proc = subprocess.run(
        [agy, "plugin", "validate", str(REPO), "--json"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    (ev / "antigravity.validate.json").write_text(proc.stdout, encoding="utf-8")
    report = json.loads(proc.stdout)
    want = {
        "skills": len(list((REPO / "skills").glob("*/SKILL.md"))),
        "agents": len(list((REPO / "agents").glob("*.md"))),
    }
    got = report.get("components", {})
    ok = True
    for kind, count in want.items():
        passed = got.get(kind) == count
        ok &= passed
        print(
            f"{'ok  ' if passed else 'FAIL'} {kind}: "
            f"{got.get(kind)} loaded, {count} on disk"
        )
    for f in report.get("findings", []):
        sev, file, msg = f.get("severity"), f.get("file", ""), f.get("message", "")
        if sev == "note":
            continue
        if sev == "warning" and TRUNCATED in msg and is_mirrored(file):
            print(f"known {file}: {msg} (Mirrored File, fix upstream)")
        elif sev == "warning" and file == CONTRIBUTOR_FILE and "never loaded" in msg:
            print(f"known {file}: contributor instructions, not a plugin rule")
        else:
            ok = False
            print(f"FAIL {sev} {file}: {msg}")
    print(f"evidence: {ev / 'antigravity.validate.json'}")
    return 0 if ok else 1


BASELINE = REPO / "evals" / "baseline.json"
# ADR 0006: every baseline comes from BASELINE_RUNS runs per case, and a case
# that looks worse is measured again at CONFIRM_RUNS before the gate fails it.
BASELINE_RUNS = 10
CONFIRM_RUNS = 10
# The chance that one check fails a case whose pass rate did not change.
ALPHA = 0.05


def arm_passes(case: dict) -> dict[str, tuple[int, int]]:
    """(passed, measured) runs of each arm. A run that errored measured nothing."""
    return {
        arm: (sum(bool(r["passed"]) for r in ok), len(ok))
        for arm, runs in case["arms"].items()
        if (ok := [r for r in runs if not r.get("error")])
    }


def regressed(rate: float, base_runs: int, passes: int, runs: int) -> bool:
    """True when `passes` of `runs` is too few to come from the baseline rate.

    Exact binomial test: fail only when a pass count this low has less than
    ALPHA chance at the baseline rate. N of N baseline runs cannot show the
    rate is exactly 1, so the test reads it as 1 - 0.5/N.
    """
    p = min(rate, 1 - 0.5 / base_runs)
    tail = sum(
        math.comb(runs, k) * p**k * (1 - p) ** (runs - k) for k in range(passes + 1)
    )
    return tail < ALPHA


def linked_files() -> list[str]:
    """Files in the plugin with a second name, which make the eval refuse.

    The CLI checks ignored files too, but not .git.
    """
    linked = []
    for d, dirs, files in os.walk(REPO):
        if d == os.fspath(REPO) and ".git" in dirs:
            dirs.remove(".git")
        for f in files:
            path = os.path.join(d, f)
            if os.stat(path).st_nlink > 1:
                linked.append(os.path.relpath(path, REPO))
    return linked


def wait_unlinked(quiet: float = 60, limit: float = 900) -> list[str]:
    """Wait until no plugin file has had a second name for `quiet` seconds.

    A sync client (Google Drive for desktop) links each changed file into its
    upload folder for tens of seconds. Returns the files still linked at `limit`.
    """
    start = calm = time.monotonic()
    while (now := time.monotonic()) - start < limit:
        if linked_files():
            calm = now
        elif now - calm >= quiet:
            return []
        time.sleep(2)
    return linked_files()


def all_runs(case: dict) -> list[dict]:
    return [run for runs in case["arms"].values() for run in runs]


def run_eval(
    claude: str,
    ev: Path,
    label: str,
    case: str | None,
    runs: int,
    args: argparse.Namespace,
) -> dict | None:
    """Run `claude plugin eval` and return its --json result, or None."""
    # The CLI refuses every run that starts while a plugin file has a second
    # name, without naming the file, so wait it out and name it here.
    if linked := wait_unlinked():
        print("FAIL files with a second name: " + ", ".join(linked))
        return None
    out = ev / f"{label}.json"
    cmd = [claude, "plugin", "eval", str(REPO), "--model", "haiku"]
    cmd += ["--runs", str(runs), "--max-cost-usd", str(args.max_cost_usd)]
    cmd += ["--no-publish", "--trust-plugin", "--json", str(out)]
    # Results left in evals/results/ are hard-linked, and the next run refuses
    # every case because of them, so keep them out of the plugin.
    cmd += ["--output-dir", str(ev / f"{label}-results")]
    cmd += ["--report", str(ev / f"{label}.html")]
    cmd += ["--case", case] if case else []
    print("$ " + " ".join(cmd[1:]))
    proc = subprocess.run(cmd, cwd=REPO, text=True, encoding="utf-8", errors="replace")
    if not out.is_file():
        print(f"FAIL no result file (exit {proc.returncode})")
        return None
    return json.loads(out.read_text(encoding="utf-8"))


def routing(args: argparse.Namespace) -> int:
    """Gate B2 (ADRs 0004, 0006): no case passes fewer runs than its baseline allows."""
    claude = shutil.which("claude")
    if not claude:
        print("FAIL claude is not on PATH")
        return 1
    if args.update_baseline and args.runs < BASELINE_RUNS:
        print(f"FAIL --update-baseline needs --runs {BASELINE_RUNS} or more")
        return 1
    baseline = (
        json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.is_file() else {}
    )
    ev = evidence_dir()
    result = run_eval(claude, ev, "routing", args.case, args.runs, args)
    if result is None:
        return 1
    ok = not result.get("partial")
    if not ok:
        print(f"FAIL partial run: {result.get('partialReason')}")
    cost = result.get("costUsd", 0)

    def errors(case: dict) -> set[str]:
        return {r["error"] for r in all_runs(case) if r.get("error")}

    def worse(name: str, arms: dict[str, tuple[int, int]]) -> bool:
        base, (passes, runs) = baseline.get(name, {}), arms.get("with", (0, 0))
        return (
            "runs" in base
            and runs > 0
            and regressed(base["with"], base["runs"], passes, runs)
        )

    # A run that errored (a hard link, a network drop, a timeout) measured
    # nothing, so its case is measured again. The gate fails only when the
    # recheck errors too, as it does after a lost login.
    passes = {c["name"]: arm_passes(c) for c in result["cases"]}
    recheck = sorted(
        {c["name"] for c in result["cases"] if errors(c)}
        | {n for n, arms in passes.items() if worse(n, arms)}
    )
    for i, name in enumerate(recheck):
        print(f"recheck {name} at {CONFIRM_RUNS} runs")
        again = run_eval(claude, ev, f"recheck-{i}", name, CONFIRM_RUNS, args)
        case = next(
            (c for c in (again or {}).get("cases", []) if c["name"] == name), None
        )
        if case is None or errors(case):
            ok = False
            why = "; ".join(sorted(errors(case))) if case else "no result"
            print(f"FAIL {name}: the recheck did not measure it: {why}")
            continue
        cost += again.get("costUsd", 0)
        passes[name] = arm_passes(case)
    for name, arms in sorted(passes.items()):
        drop = worse(name, arms)
        ok &= not drop
        base = baseline.get(name, {})
        (p, n), (pw, nw) = arms.get("with", (0, 0)), arms.get("without", (0, 0))
        was = f"{base['with']:.2f} of {base['runs']}" if "runs" in base else "-"
        print(
            f"{'FAIL' if drop else 'ok  '} {name}: with {p}/{n} "
            f"without {pw}/{nw} baseline {was}"
        )
    print(f"cost: ${cost:.2f}  evidence: {ev}")
    if args.update_baseline:
        if not ok:
            print("baseline NOT updated: the run failed the gate")
            return 1
        rates = {
            name: {arm: round(p / n, 4) for arm, (p, n) in arms.items()}
            | {"runs": arms.get("with", (0, 0))[1]}
            for name, arms in passes.items()
        }
        BASELINE.write_text(
            json.dumps({**baseline, **rates}, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        print(f"baseline updated: {BASELINE}")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser(
        "doctor", help="read-only: is this checkout worth driving?"
    ).set_defaults(fn=doctor)
    sub.add_parser(
        "registration", help="load the plugin headless and check what registered"
    ).set_defaults(fn=registration)
    sub.add_parser(
        "antigravity", help="gate G6: validate the repo as an Antigravity plugin"
    ).set_defaults(fn=antigravity)
    e = sub.add_parser(
        "routing", help="gate B2: run the Routing Eval and compare with the baseline"
    )
    e.add_argument("--case", help="only cases whose name matches this glob")
    e.add_argument("--runs", type=int, default=3)
    e.add_argument("--max-cost-usd", type=float, default=3.0)
    e.add_argument(
        "--update-baseline",
        action="store_true",
        help="write these scores to evals/baseline.json if the gate passes",
    )
    e.set_defaults(fn=routing)
    p = sub.add_parser(
        "prompt", help="send one user prompt to a headless session with the plugin"
    )
    p.add_argument("text")
    p.add_argument("--model", default="haiku")
    p.add_argument("--max-turns", type=int, default=4)
    p.add_argument("--allowed-tools", default="Skill Read Glob Grep")
    p.add_argument("--timeout", type=int, default=600)
    p.set_defaults(fn=prompt)
    r = sub.add_parser(
        "run", help="run a CLI from the repo root and keep its transcript"
    )
    r.add_argument("label")
    r.add_argument("--timeout", type=int, default=600)
    r.add_argument("command", nargs=argparse.REMAINDER)
    r.set_defaults(fn=run)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())

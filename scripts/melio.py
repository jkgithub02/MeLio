#!/usr/bin/env python3
"""MeLio deterministic CLI & lifecycle hook dispatcher (Python 3.10+ stdlib)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from melio_core import findings as findings_mod
from melio_core import state as state_mod
from melio_core.paths import require_melio_dir


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="melio", description="MeLio ML research workflow CLI")
    parser.add_argument("--root", default=None, help="Project root directory (defaults to CWD / parent .melio/)")
    sub = parser.add_subparsers(dest="group", required=True)

    # init
    p_init = sub.add_parser("init", help="Initialize .melio/ workspace")
    p_init.add_argument("--name", default=None, help="Project display name")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing .melio/ files")

    # state
    p_state = sub.add_parser("state", help="Inspect or update .melio/STATE.md")
    state_sub = p_state.add_subparsers(dest="action", required=True)
    state_sub.add_parser("show", help="Print STATE.md")

    p_sset = state_sub.add_parser("set", help="Update state fields and render STATE.md")
    p_sset.add_argument("--stage", default=None)
    p_sset.add_argument("--scope", default=None)
    p_sset.add_argument("--spec", default=None)
    p_sset.add_argument("--plan", default=None)
    p_sset.add_argument("--eval-hash", default=None)
    p_sset.add_argument("--next", dest="next_step", default=None)
    p_sset.add_argument("--add-hypothesis", default=None)
    p_sset.add_argument("--clear-hypotheses", action="store_true")
    p_sset.add_argument("--add-rung", default=None)
    p_sset.add_argument("--clear-rungs", action="store_true")
    p_sset.add_argument("--add-decision", default=None)
    p_sset.add_argument("--clear-decisions", action="store_true")

    p_jadd = state_sub.add_parser("job-add", help="Track a running job in STATE.md")
    p_jadd.add_argument("--id", required=True)
    p_jadd.add_argument("--pid", required=True, type=int)
    p_jadd.add_argument("--gpus", default="-")
    p_jadd.add_argument("--cmd", required=True)
    p_jadd.add_argument("--eta", default="")

    p_jdone = state_sub.add_parser("job-done", help="Remove a finished job from STATE.md")
    p_jdone.add_argument("--id", required=True)

    # finding
    p_finding = sub.add_parser("finding", help="Record, retract, or list dated findings")
    finding_sub = p_finding.add_subparsers(dest="action", required=True)

    p_fadd = finding_sub.add_parser("add", help="Append a hypothesis, finding, or decision")
    p_fadd.add_argument("--kind", required=True)
    p_fadd.add_argument("--status", required=True)
    p_fadd.add_argument("--claim", required=True)
    p_fadd.add_argument("--evidence", default="")
    p_fadd.add_argument("--cmd", default="")
    p_fadd.add_argument("--hypothesis", default="")
    p_fadd.add_argument("--rung", default="")
    p_fadd.add_argument("--eval-hash", default=None)
    p_fadd.add_argument("--date", default=None)

    p_fret = finding_sub.add_parser("retract", help="Retract an earlier finding")
    p_fret.add_argument("target_id")
    p_fret.add_argument("--reason", required=True)
    p_fret.add_argument("--evidence", default="")
    p_fret.add_argument("--date", default=None)

    p_flist = finding_sub.add_parser("list", help="List recorded findings")
    p_flist.add_argument("--status", default=None)
    p_flist.add_argument("--since", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.group == "init":
            root = Path(args.root).resolve() if args.root else Path.cwd().resolve()
            melio_dir = state_mod.init_workspace(root, project_name=args.name, force=args.force)
            print(f"Initialized MeLio workspace at {melio_dir}")
            return 0

        if args.group == "state":
            melio_dir = require_melio_dir(args.root)
            if args.action == "show":
                print((melio_dir / "STATE.md").read_text(encoding="utf-8"), end="")
                return 0
            if args.action == "set":
                state_mod.update_state(
                    melio_dir,
                    stage=args.stage,
                    scope=args.scope,
                    active_spec=args.spec,
                    active_plan=args.plan,
                    locked_eval_hash=args.eval_hash,
                    next_step=args.next_step,
                    add_hypothesis=args.add_hypothesis,
                    clear_hypotheses=args.clear_hypotheses,
                    add_rung=args.add_rung,
                    clear_rungs=args.clear_rungs,
                    add_decision=args.add_decision,
                    clear_decisions=args.clear_decisions,
                )
                print(f"Updated {melio_dir / 'STATE.md'}")
                return 0
            if args.action == "job-add":
                state_mod.add_job(melio_dir, args.id, args.pid, args.gpus, args.cmd, args.eta)
                print(f"Tracked job {args.id}")
                return 0
            if args.action == "job-done":
                state_mod.finish_job(melio_dir, args.id)
                print(f"Closed job {args.id}")
                return 0

        if args.group == "finding":
            melio_dir = require_melio_dir(args.root)
            if args.action == "add":
                entry = findings_mod.add_finding(
                    melio_dir,
                    kind=args.kind,
                    status=args.status,
                    claim=args.claim,
                    evidence=args.evidence,
                    cmd=args.cmd,
                    hypothesis_id=args.hypothesis,
                    rung=args.rung,
                    eval_hash=args.eval_hash,
                    date_override=args.date,
                )
                print(f"Recorded {entry['id']} ({entry['kind']}, {entry['status']})")
                return 0
            if args.action == "retract":
                entry = findings_mod.retract_finding(
                    melio_dir,
                    args.target_id,
                    args.reason,
                    evidence=args.evidence,
                    date_override=args.date,
                )
                print(f"Recorded {entry['id']} retracting {args.target_id}")
                return 0
            if args.action == "list":
                entries = findings_mod.load_findings(melio_dir)
                if args.status:
                    entries = [e for e in entries if e.get("status") == args.status]
                if args.since:
                    entries = [e for e in entries if (e.get("date") or "") >= args.since]
                if not entries:
                    print("No matching findings.")
                    return 0
                for e in entries:
                    print(
                        f"[{e.get('date', '')}] {e.get('id', '')} ({e.get('kind', '')}/{e.get('status', '')}): {e.get('claim', '')}"
                    )
                return 0
    except Exception as exc:
        print(f"melio error: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

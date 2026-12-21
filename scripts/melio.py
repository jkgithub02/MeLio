#!/usr/bin/env python3
"""MeLio deterministic CLI & lifecycle hook dispatcher (Python 3.10+ stdlib)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from melio_core import artifacts as artifacts_mod
from melio_core import findings as findings_mod
from melio_core import hooks as hooks_mod
from melio_core import lessons as lessons_mod
from melio_core import naming as naming_mod
from melio_core import ops as ops_mod
from melio_core import overlap as overlap_mod
from melio_core import registry as registry_mod
from melio_core import state as state_mod
from melio_core.paths import find_melio_dir, project_root_from_melio, require_melio_dir


def _resolve_cli_path(raw: str, root_arg: str | None) -> Path:
    p = Path(raw)
    if p.is_absolute():
        return p
    base = Path(root_arg).resolve() if root_arg else Path.cwd().resolve()
    return base / p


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

    # dataset
    p_dataset = sub.add_parser("dataset", help="Register or audit datasets")
    dataset_sub = p_dataset.add_subparsers(dest="action", required=True)

    p_dreg = dataset_sub.add_parser("register", help="Register a dataset with role and path")
    p_dreg.add_argument("name")
    p_dreg.add_argument("--role", required=True, choices=registry_mod.VALID_ROLES)
    p_dreg.add_argument("--path", required=True)

    p_dov = dataset_sub.add_parser("overlap", help="Audit sample/key overlap between train and eval datasets")
    p_dov.add_argument("train_name")
    p_dov.add_argument("eval_name")
    p_dov.add_argument("--key-file-a", default=None)
    p_dov.add_argument("--key-file-b", default=None)

    # metric
    p_metric = sub.add_parser("metric", help="Register evaluation metrics")
    metric_sub = p_metric.add_subparsers(dest="action", required=True)

    p_mreg = metric_sub.add_parser("register", help="Register a metric definition")
    p_mreg.add_argument("metric_id", metavar="id")
    p_mreg.add_argument("--impl", required=True)
    p_mreg.add_argument("--direction", required=True, choices=registry_mod.VALID_DIRECTIONS)
    p_mreg.add_argument("--floor", type=float, default=None)
    p_mreg.add_argument("--ceiling", type=float, default=None)
    p_mreg.add_argument("--ref-name", default="")
    p_mreg.add_argument("--ref-expected", type=float, default=None)
    p_mreg.add_argument("--ref-reproduced", type=float, default=None)
    p_mreg.add_argument("--sensitivity-notes", default="")

    # eval-hash
    p_eval_hash = sub.add_parser("eval-hash", help="Compute and lock evaluation config hashes")
    eval_hash_sub = p_eval_hash.add_subparsers(dest="action", required=True)

    p_eh_comp = eval_hash_sub.add_parser("compute", help="Compute 12-char eval hash")
    p_eh_comp.add_argument("--metric", required=True)
    p_eh_comp.add_argument("--config", required=True)
    p_eh_comp.add_argument("--lock", action="store_true")

    # run
    p_run = sub.add_parser("run", help="Name and score experiment runs")
    run_sub = p_run.add_subparsers(dest="action", required=True)

    p_rname = run_sub.add_parser("name", help="Generate deterministic run name from config diff")
    p_rname.add_argument("--baseline", required=True)
    p_rname.add_argument("--run", required=True)
    p_rname.add_argument("--prefix", default="Base")

    p_rscore = run_sub.add_parser("score", help="Record a scored run in RESULTS.md")
    p_rscore.add_argument("--run", required=True)
    p_rscore.add_argument("--metric", required=True)
    p_rscore.add_argument("--dataset", required=True)
    p_rscore.add_argument("--score", required=True, type=float)
    p_rscore.add_argument("--evidence", required=True)
    p_rscore.add_argument("--eval-hash", default=None)
    p_rscore.add_argument("--pick", action="store_true")
    p_rscore.add_argument("--baseline", default="")
    p_rscore.add_argument("--config-diff", default="")

    # results
    p_results = sub.add_parser("results", help="Render or inspect .melio/RESULTS.md")
    results_sub = p_results.add_subparsers(dest="action", required=True)

    p_rrender = results_sub.add_parser("render", help="Re-render RESULTS.md and print table")
    p_rrender.add_argument("--metric", default=None)
    p_rrender.add_argument("--eval-hash", default=None)

    # verify-artifact
    p_verify = sub.add_parser("verify-artifact", help="Verify PNG, CSV/TSV, JSON/JSONL, or file artifact")
    p_verify.add_argument("path")
    p_verify.add_argument("--min-rows", type=int, default=1)
    p_verify.add_argument("--grid-rows", type=int, default=0)
    p_verify.add_argument("--grid-cols", type=int, default=0)

    # eta
    p_eta = sub.add_parser("eta", help="Compute measured throughput ETA from log file")
    p_eta.add_argument("log_file")
    p_eta.add_argument("--done-regex", required=True)
    p_eta.add_argument("--total", required=True, type=int)
    p_eta.add_argument("--window", type=int, default=10)

    # storage-map
    p_smap = sub.add_parser("storage-map", help="Inspect symlink targets and disk free space")
    p_smap.add_argument("paths", nargs="+")

    # lesson
    p_lesson = sub.add_parser("lesson", help="Add or list promoted lessons in .melio/LESSONS.md")
    lesson_sub = p_lesson.add_subparsers(dest="action", required=True)

    p_ladd = lesson_sub.add_parser("add", help="Add a deduplicated lesson")
    p_ladd.add_argument("--text", required=True)
    p_ladd.add_argument("--source", default="")

    lesson_sub.add_parser("list", help="List active lessons")

    # hook
    p_hook = sub.add_parser("hook", help="Dispatch an Antigravity or Claude Code lifecycle hook")
    p_hook.add_argument("platform", choices=("antigravity", "claude"))
    p_hook.add_argument("event")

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

        if args.group == "dataset":
            melio_dir = require_melio_dir(args.root)
            if args.action == "register":
                entry = registry_mod.register_dataset(melio_dir, args.name, args.role, args.path)
                print(
                    f"Registered dataset {entry['name']} ({entry['role']}) -> {entry['resolved_path']} [lineage={entry['lineage_hash']}]"
                )
                return 0
            if args.action == "overlap":
                audit = overlap_mod.check_overlap(
                    melio_dir,
                    args.train_name,
                    args.eval_name,
                    key_file_a=args.key_file_a,
                    key_file_b=args.key_file_b,
                )
                print(json.dumps(audit, indent=2))
                return 0

        if args.group == "metric":
            melio_dir = require_melio_dir(args.root)
            if args.action == "register":
                entry = registry_mod.register_metric(
                    melio_dir,
                    args.metric_id,
                    args.impl,
                    args.direction,
                    floor=args.floor,
                    ceiling=args.ceiling,
                    ref_name=args.ref_name,
                    ref_expected=args.ref_expected,
                    ref_reproduced=args.ref_reproduced,
                    sensitivity_notes=args.sensitivity_notes,
                )
                print(f"Registered metric {entry['id']} ({entry['direction']})")
                return 0

        if args.group == "eval-hash":
            melio_dir = require_melio_dir(args.root)
            if args.action == "compute":
                project_root = project_root_from_melio(melio_dir)
                config = registry_mod.parse_json_arg(args.config, project_root)
                eval_hash = registry_mod.compute_eval_hash(melio_dir, args.metric, config, lock=args.lock)
                print(eval_hash)
                return 0

        if args.group == "run":
            if args.action == "name":
                if args.root:
                    project_root = Path(args.root).resolve()
                else:
                    found_melio = find_melio_dir()
                    project_root = project_root_from_melio(found_melio) if found_melio else Path.cwd().resolve()
                baseline_cfg = registry_mod.parse_json_arg(args.baseline, project_root)
                run_cfg = registry_mod.parse_json_arg(args.run, project_root)
                print(naming_mod.generate_run_name(baseline_cfg, run_cfg, prefix=args.prefix))
                return 0
            melio_dir = require_melio_dir(args.root)
            if args.action == "score":
                entry = registry_mod.record_score(
                    melio_dir,
                    run_name=args.run,
                    metric_id=args.metric,
                    dataset=args.dataset,
                    score=args.score,
                    evidence=args.evidence,
                    eval_hash=args.eval_hash,
                    pick=args.pick,
                    baseline=args.baseline,
                    config_diff=args.config_diff,
                )
                print(
                    f"Recorded {entry['short_id']} ({entry['run_name']} = {entry['score']:.4f} on {entry['dataset']}, eval={entry['eval_hash']})"
                )
                return 0

        if args.group == "results":
            melio_dir = require_melio_dir(args.root)
            if args.action == "render":
                reg = registry_mod.load_registry(melio_dir)
                full_md = registry_mod.render_results_md(reg)
                (melio_dir / "RESULTS.md").write_text(full_md, encoding="utf-8")
                if args.metric is not None or args.eval_hash is not None:
                    print(
                        registry_mod.render_results_md(reg, metric_id=args.metric, eval_hash=args.eval_hash),
                        end="",
                    )
                else:
                    print(full_md, end="")
                return 0

        if args.group == "verify-artifact":
            target = _resolve_cli_path(args.path, args.root)
            result = artifacts_mod.verify_artifact(
                target,
                min_rows=args.min_rows,
                grid_rows=args.grid_rows,
                grid_cols=args.grid_cols,
            )
            print(json.dumps(result, indent=2))
            return 0

        if args.group == "eta":
            log_path = _resolve_cli_path(args.log_file, args.root)
            result = ops_mod.compute_eta(
                log_path,
                done_regex=args.done_regex,
                total=args.total,
                window=args.window,
            )
            print(json.dumps(result, indent=2))
            return 0

        if args.group == "storage-map":
            base = Path(args.root).resolve() if args.root else Path.cwd().resolve()
            result = ops_mod.inspect_storage(args.paths, base)
            print(json.dumps(result, indent=2))
            return 0

        if args.group == "lesson":
            melio_dir = require_melio_dir(args.root)
            if args.action == "add":
                entry = lessons_mod.add_lesson(melio_dir, args.text, source=args.source)
                print(f"Recorded lesson [{entry['date']}]: {entry['text']}")
                return 0
            if args.action == "list":
                items = lessons_mod.load_lessons(melio_dir)
                if not items:
                    print("No lessons recorded.")
                    return 0
                for item in items:
                    src = f" (from {item['source']})" if item.get("source") else ""
                    print(f"[{item['date']}] {item['text']}{src}")
                return 0

        if args.group == "hook":
            try:
                raw = sys.stdin.read()
                payload = json.loads(raw) if raw.strip() else {}
                if not isinstance(payload, dict):
                    payload = {}
                out = hooks_mod.dispatch_hook(
                    args.platform,
                    args.event,
                    payload,
                    plugin_root=SCRIPT_DIR.parent,
                )
            except Exception:
                out = hooks_mod.fail_open_response(args.platform, args.event)
            print(json.dumps(out))
            return 0
    except Exception as exc:
        print(f"melio error: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

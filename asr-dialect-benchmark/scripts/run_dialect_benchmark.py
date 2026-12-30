#!/usr/bin/env python3
"""Dialect ASR benchmark CLI: plan (offline), run (calls APIs), report (offline).

Keys come only from the environment (DEEPINFRA_API_KEY, ELEVENLABS_API_KEY, optionally
GROQ_API_KEY). Never print them; prefer spend-capped keys. See
PROTOCOL.md.

  python scripts/run_dialect_benchmark.py plan   --manifest M.jsonl --cache C
  python scripts/run_dialect_benchmark.py run    --manifest M.jsonl --cache C --max-cost-usd 5
  python scripts/run_dialect_benchmark.py report --manifest M.jsonl --cache C --out OUT
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from benchmarking import dialect_benchmark as bench

DEFAULT_MODELS = "di-whisper-turbo,di-whisper-v3,scribe-v2,scribe-v3"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "run", "report"):
        p = sub.add_parser(name)
        p.add_argument("--manifest", required=True, type=Path, help="JSONL manifest of clips")
        p.add_argument("--cache", required=True, type=Path, help="Folder for raw provider responses")
        p.add_argument("--models", default=DEFAULT_MODELS, help=f"Comma list of {', '.join(bench.MODELS)}")
        p.add_argument("--language-mode", default="forced", choices=bench.LANGUAGE_MODES + ("both",))
        if name == "run":
            p.add_argument("--max-cost-usd", required=True, type=float, help="Refuse to start above this estimate")
        if name == "report":
            p.add_argument("--out", required=True, type=Path, help="Folder for report.json and report.md")
            p.add_argument("--baselines", default="di-whisper-turbo,di-whisper-v3", help="Models used as the comparison base")
            p.add_argument("--iterations", type=int, default=bench.BOOTSTRAP_ITERATIONS)
    return parser


def _modes(value: str) -> list[str]:
    return list(bench.LANGUAGE_MODES) if value == "both" else [value]


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    try:
        clips = bench.load_manifest(args.manifest)
        modes = _modes(args.language_mode)
        if args.command == "plan":
            plan = bench.build_plan(clips, models, modes, args.cache)
            print(json.dumps(plan, indent=2, ensure_ascii=False))
            return 0
        if args.command == "run":
            import requests

            summary = bench.run_benchmark(
                clips, models, modes, args.cache, args.max_cost_usd, os.environ, requests.post
            )
            print(json.dumps(summary, indent=2))
            return 0 if summary["failed"] == 0 else 2
        args.out.mkdir(parents=True, exist_ok=True)
        baselines = [b.strip() for b in args.baselines.split(",") if b.strip()]
        for mode in modes:
            report = bench.build_report(clips, models, mode, args.cache, baselines, args.iterations)
            (args.out / f"report-{mode}.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            (args.out / f"report-{mode}.md").write_text(bench.render_markdown(report), encoding="utf-8")
            print(f"wrote {args.out / f'report-{mode}.md'}")
        return 0
    except bench.BenchmarkError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

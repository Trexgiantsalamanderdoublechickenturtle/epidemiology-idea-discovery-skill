#!/usr/bin/env python3
"""Run a one-time PubMed-to-report analysis.

Generic modes
-------------
* exposure-outcome: one exposure + one outcome; optional candidate JSON.
* outcome-only: one outcome + an exposure discovery panel JSON.
* exposure-only: one exposure + an outcome discovery panel JSON.

Demo modes
----------
demo-mediterranean-exposure, demo-mediterranean-masld, and
demo-dietary-pattern-masld include pre-specified candidate exemplars. They are
kept for demonstrating the report format only and reject queries that do not
match their fixed demo topic. Use a generic mode or the Agent workflow for real
questions.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from epi_engine import fetch_pubmed  # noqa: E402
from generic_discovery import run_generic  # noqa: E402
from semantic_report import (  # noqa: E402
    build_report,
    candidates_for_mode,
    evidence_edges,
    normalize_records,
    write_csv,
)

GENERIC_MODES = {"exposure-outcome", "outcome-only", "exposure-only"}
DEMO_MODES = {
    "demo-mediterranean-exposure": "mediterranean-exposure",
    "demo-mediterranean-masld": "mediterranean-masld",
    "demo-dietary-pattern-masld": "dietary-pattern-masld",
}
LEGACY_DEMO_ALIASES = {
    "mediterranean-exposure": "demo-mediterranean-exposure",
    "mediterranean-masld": "demo-mediterranean-masld",
    "dietary-pattern-masld": "demo-dietary-pattern-masld",
}
MASLD_TERMS = ("masld", "nafld", "fatty liver")
DIETARY_PATTERN_TERMS = ("dietary pattern", "dietary patterns", "diet quality", "diet pattern")


def _search_period(value: str) -> int | str:
    return int(value) if value.isdigit() else value


def _rewrite_legacy_modes(argv: list[str]) -> list[str]:
    rewritten = list(argv)
    for index, token in enumerate(rewritten):
        if token == "--mode" and index + 1 < len(rewritten):
            value = rewritten[index + 1]
            if value in LEGACY_DEMO_ALIASES:
                replacement = LEGACY_DEMO_ALIASES[value]
                print(
                    f"warning: --mode {value} is deprecated; use {replacement} (demo mode; pre-specified candidates)",
                    file=sys.stderr,
                )
                rewritten[index + 1] = replacement
        elif token.startswith("--mode="):
            value = token.split("=", 1)[1]
            if value in LEGACY_DEMO_ALIASES:
                replacement = LEGACY_DEMO_ALIASES[value]
                print(
                    f"warning: --mode {value} is deprecated; use {replacement} (demo mode; pre-specified candidates)",
                    file=sys.stderr,
                )
                rewritten[index] = f"--mode={replacement}"
    return rewritten


def _validate_dates(start: str, end: str) -> None:
    if start != "inception":
        try:
            start_date = dt.date.fromisoformat(start)
        except ValueError as exc:
            raise ValueError(f"invalid --start-date {start!r}; use YYYY-MM-DD or 'inception'") from exc
    else:
        start_date = None
    try:
        end_date = dt.date.fromisoformat(end)
    except ValueError as exc:
        raise ValueError(f"invalid --end-date {end!r}; use YYYY-MM-DD") from exc
    if start_date and start_date > end_date:
        raise ValueError("--start-date must not be after --end-date")


def _validate_demo_args(args: argparse.Namespace, internal_mode: str) -> None:
    if not args.query:
        raise ValueError("demo modes require --query")
    query = args.query.lower()
    outcome = (args.outcome or "").lower()
    if internal_mode == "mediterranean-exposure":
        if "mediterranean" not in query:
            raise ValueError("demo-mediterranean-exposure requires a query containing 'Mediterranean'; use a generic mode for other topics")
    elif internal_mode == "mediterranean-masld":
        if "mediterranean" not in query or not any(term in query for term in MASLD_TERMS):
            raise ValueError("demo-mediterranean-masld requires a query containing 'Mediterranean' and MASLD/NAFLD; use a generic mode for other topics")
        if args.outcome and not any(term in outcome for term in MASLD_TERMS):
            raise ValueError("demo-mediterranean-masld requires a MASLD/NAFLD --outcome; use a generic mode for other topics")
    elif internal_mode == "dietary-pattern-masld":
        if not any(term in query for term in DIETARY_PATTERN_TERMS) or not any(term in query for term in MASLD_TERMS):
            raise ValueError("demo-dietary-pattern-masld requires a query containing a dietary-pattern term and MASLD/NAFLD; use a generic mode for other topics")
        if args.outcome and not any(term in outcome for term in MASLD_TERMS):
            raise ValueError("demo-dietary-pattern-masld requires a MASLD/NAFLD --outcome; use a generic mode for other topics")
    if args.exposure_panel or args.outcome_panel or args.candidates:
        raise ValueError("demo modes do not accept discovery panels or --candidates; use a generic mode")


def _run_demo(args: argparse.Namespace, internal_mode: str) -> int:
    records, search_log = fetch_pubmed(
        args.query,
        args.start_date,
        args.end_date,
        args.retmax,
        args.api_key,
        args.email,
    )
    config = {
        "execution_date": dt.date.today().isoformat(),
        "search_period": _search_period(args.search_period),
        "search_window_start": args.start_date,
        "search_window_end": args.end_date,
        "exposure": args.exposure,
        "outcome": args.outcome,
        "research_focus": args.research_focus,
        "demo_mode": True,
        "source_status": {
            "PubMed": "searched",
            "Web of Science": "unavailable",
            "citation tracking": "unavailable",
            "full text": "abstract only",
        },
        "search_log": [search_log],
        "records": records,
    }
    normalized = normalize_records(records, internal_mode)
    edges = evidence_edges(normalized)
    candidates = candidates_for_mode(normalized, internal_mode)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "run_config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "retrieved_records.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "search_log.json").write_text(json.dumps([search_log], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "semantic_records.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in normalized) + "\n", encoding="utf-8")
    write_csv(output_dir / "semantic_records.csv", normalized)
    (output_dir / "evidence_edges.json").write_text(json.dumps(edges, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(output_dir / "evidence_edges.csv", edges)
    (output_dir / "candidate_ideas.json").write_text(json.dumps(candidates, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(output_dir / "candidate_ideas.csv", candidates)
    report = build_report(config, normalized, edges, candidates, internal_mode)
    (output_dir / "qualified_report.md").write_text(report + "\n", encoding="utf-8")
    (output_dir / "report.md").write_text(report + "\n", encoding="utf-8")
    print(json.dumps({"mode": args.mode, "demo_mode": True, "records": len(records), "edges": len(edges), "candidates": len(candidates), "output_dir": str(output_dir)}, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    raw_argv = sys.argv[1:] if argv is None else list(argv)
    argv = _rewrite_legacy_modes(raw_argv)
    parser = argparse.ArgumentParser(
        description="Run one-time PubMed evidence mapping and idea screening",
        epilog="Generic modes require the Agent/user to supply discovery panels or candidate judgements; demo modes contain pre-specified candidate exemplars.",
    )
    parser.add_argument(
        "--mode",
        choices=["exposure-outcome", "outcome-only", "exposure-only"] + list(DEMO_MODES),
        required=True,
    )
    parser.add_argument("--exposure")
    parser.add_argument("--outcome")
    parser.add_argument("--query", help="PubMed query for exposure-outcome/demo modes; optional in exposure-outcome if terms suffice")
    parser.add_argument("--exposure-terms", help="Comma/semicolon-separated exposure synonyms for generated queries")
    parser.add_argument("--outcome-terms", help="Comma/semicolon-separated outcome synonyms for generated queries")
    parser.add_argument("--exposure-panel", type=Path, help="Discovery panel JSON for outcome-only mode")
    parser.add_argument("--outcome-panel", type=Path, help="Discovery panel JSON for exposure-only mode")
    parser.add_argument("--candidates", type=Path, help="Candidate JSON for exposure-outcome mode")
    parser.add_argument("--research-focus")
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    parser.add_argument("--search-period", choices=["5", "10", "20", "inception-to-present"], default="10")
    parser.add_argument("--retmax", type=int, default=100)
    parser.add_argument("--api-key")
    parser.add_argument("--email")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        _validate_dates(args.start_date, args.end_date)
        if args.mode in DEMO_MODES:
            _validate_demo_args(args, DEMO_MODES[args.mode])
            return _run_demo(args, DEMO_MODES[args.mode])
        manifest = run_generic(args)
        summary = {"mode": args.mode, "demo_mode": False, "output_dir": str(args.output_dir)}
        summary.update(manifest.get("counts", {}))
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

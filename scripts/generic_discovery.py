"""Generic PubMed retrieval and panel-based concept screening.

This module deliberately keeps semantic decisions (which exposures or outcomes
to put in a discovery panel, and which candidate ideas deserve development) with
the agent/user. The deterministic helper verifies the retrieved evidence,
builds edges, screens supplied candidates, and writes traceable outputs.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from epi_engine import (  # noqa: E402
    build_evidence_map,
    fetch_pubmed,
    normalize_text,
    prepare_records,
    run_analysis,
    screen_candidates,
)

INCIDENCE_PHRASES = (
    "incident {term}",
    "{term} incidence",
    "new-onset {term}",
    "risk of {term}",
    "{term} risk",
    "development of {term}",
)
GAP_CATEGORIES = {"Association", "Population", "Outcome", "Mechanistic"}
_GENERIC_MODES = {"exposure-outcome", "outcome-only", "exposure-only"}


def _as_terms(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, str):
        return [x.strip() for x in re.split(r"[,;]", value) if x.strip()]
    if isinstance(value, (list, tuple)):
        return [str(x).strip() for x in value if str(x).strip()]
    return [str(value).strip()]


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        key = value.lower()
        if key not in seen:
            seen.add(key)
            result.append(value)
    return result


def term_block(terms: list[str], field: str = "Title/Abstract") -> str:
    cleaned = _unique([x.strip() for x in terms if x.strip()])
    if not cleaned:
        return ""
    parts = [f'"{x.replace(chr(34), chr(92) + chr(34))}"[{field}]' for x in cleaned]
    return "(" + " OR ".join(parts) + ")"


def incidence_block(terms: list[str], field: str = "Title/Abstract") -> str:
    phrases: list[str] = []
    for term in _unique([x.strip() for x in terms if x.strip()]):
        for template in INCIDENCE_PHRASES:
            phrases.append(template.format(term=term))
    if not phrases:
        return ""
    parts = [f'"{phrase.replace(chr(34), chr(92) + chr(34))}"[{field}]' for phrase in _unique(phrases)]
    return "(" + " OR ".join(parts) + ")"


def direct_query(concept_terms: list[str], fixed_terms: list[str]) -> str:
    concept = term_block(concept_terms)
    fixed = term_block(fixed_terms)
    if not concept or not fixed:
        raise ValueError("both concept terms and fixed-concept terms are required to build a query")
    return f"{concept} AND {fixed}"


def with_incidence(direct: str, incidence_terms: list[str]) -> str:
    incidence = incidence_block(incidence_terms)
    if not incidence:
        raise ValueError("incidence terms are required to build an incidence-focused query")
    return f"({direct}) AND {incidence}"


def load_json(path: Path | str) -> Any:
    # Accept a Windows UTF-8 BOM in user-authored panel/candidate JSON.
    with Path(path).open(encoding="utf-8-sig") as handle:
        return json.load(handle)


def _validate_candidate(candidate: dict[str, Any], exposure: str, outcome: str, default_id: str) -> dict[str, Any]:
    result = dict(candidate)
    for key, canonical in (("exposure", exposure), ("outcome", outcome)):
        supplied = result.get(key)
        if supplied and normalize_text(supplied) != normalize_text(canonical):
            raise ValueError(
                f"candidate {result.get('candidate_id', default_id)!r} has {key}={supplied!r}, "
                f"which does not match this run's {key}={canonical!r}; run separate concepts separately"
            )
        result[key] = canonical
    category = str(result.get("gap_category") or "").strip()
    if category not in GAP_CATEGORIES:
        raise ValueError(
            f"candidate {result.get('candidate_id', default_id)!r} must have gap_category in {sorted(GAP_CATEGORIES)}"
        )
    if not result.get("candidate_id"):
        result["candidate_id"] = default_id
    if not result.get("novelty_basis"):
        result["novelty_basis"] = "Human-provided candidate; novelty must be verified"
    return result


def load_panel(path: Path | str, mode: str, fixed_concept: str, cli_fixed_terms: list[str]) -> tuple[list[str], list[dict[str, Any]]]:
    data = load_json(path)
    if not isinstance(data, dict):
        raise ValueError("discovery panel must be a JSON object")
    concepts = data.get("concepts")
    if not isinstance(concepts, list) or not concepts:
        raise ValueError("discovery panel must contain a non-empty 'concepts' list")
    if mode == "outcome-only":
        panel_fixed = data.get("outcome_terms") or data.get("fixed_terms") or []
    elif mode == "exposure-only":
        panel_fixed = data.get("exposure_terms") or data.get("fixed_terms") or []
    else:
        raise ValueError("panel loading is only for outcome-only or exposure-only modes")
    fixed_terms = _as_terms(cli_fixed_terms) or _as_terms(panel_fixed) or [fixed_concept]
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, raw in enumerate(concepts, 1):
        if not isinstance(raw, dict):
            raise ValueError(f"panel concept #{index} must be an object")
        concept = str(raw.get("concept") or "").strip()
        if not concept:
            raise ValueError(f"panel concept #{index} is missing 'concept'")
        key = normalize_text(concept)
        if key in seen:
            raise ValueError(f"duplicate panel concept: {concept!r}")
        seen.add(key)
        entry = dict(raw)
        entry["concept"] = concept
        entry["terms"] = _as_terms(entry.get("terms"))
        if not entry["terms"] and not entry.get("query"):
            raise ValueError(f"panel concept {concept!r} needs 'terms' or a full 'query'")
        if not entry.get("incidence_query"):
            if mode == "exposure-only" and not entry["terms"]:
                raise ValueError(
                    f"panel outcome {concept!r} needs 'terms' or 'incidence_query' to build an incidence query"
                )
        if entry.get("candidate") is not None and not isinstance(entry["candidate"], dict):
            raise ValueError(f"panel concept {concept!r}: 'candidate' must be an object when supplied")
        entries.append(entry)
    return fixed_terms, entries


def load_candidate_list(path: Path | str) -> list[dict[str, Any]]:
    data = load_json(path)
    if isinstance(data, dict):
        data = data.get("candidates")
    if not isinstance(data, list):
        raise ValueError("candidates file must be a JSON list or an object with a 'candidates' list")
    for index, item in enumerate(data, 1):
        if not isinstance(item, dict):
            raise ValueError(f"candidate #{index} must be an object")
    return data


def _edge_map(edges: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    return {
        (normalize_text(edge["exposure_canonical"]), normalize_text(edge["outcome_canonical"])): edge
        for edge in edges
    }


def _edge_pmids(edge: dict[str, Any] | None, prepared_by_id: dict[str, dict[str, Any]]) -> str:
    if not edge:
        return ""
    pmids: list[str] = []
    for record_id in edge.get("record_ids", []):
        record = prepared_by_id.get(str(record_id))
        if record and record.get("pmid"):
            pmids.append(str(record["pmid"]))
    return ", ".join(_unique(pmids)[:10])


def _auto_candidate(index: int, exposure: str, outcome: str, entry: dict[str, Any] | None = None) -> dict[str, Any]:
    entry = entry or {}
    key_pmids = entry.get("key_pmids") or ""
    return {
        "candidate_id": f"AUTO-{index:03d}",
        "title": f"Evaluate the association between {exposure} and {outcome} in a prospective cohort",
        "gap_category": "Association",
        "exposure": exposure,
        "outcome": outcome,
        "research_question": (
            f"PECO: adults without {outcome} at baseline; exposure={exposure}; "
            f"comparator=lower/unexposed; outcome=incident {outcome}; time horizon to be specified."
        ),
        "evidence_status": "No publications were identified for this exact concept pair in the bounded PubMed retrieval.",
        "why_emerged": "The pair produced no evidence edge in the bounded retrieval; this is a lead, not proof of a gap.",
        "novelty_basis": "No publications in bounded retrieval; verify with broader sources and novelty checks before development.",
        "feasibility": entry.get("feasibility") or "requires dataset codebook confirmation",
        "data_requirements": entry.get("data_requirements") or "requires dataset codebook confirmation",
        "limitations": "Auto-generated from absence of retrieved records; not proof that no study exists.",
        "key_pmids": key_pmids,
    }


def build_panel_specs(
    mode: str,
    fixed_concept: str,
    fixed_terms: list[str],
    entries: list[dict[str, Any]],
    retmax: int,
) -> list[dict[str, Any]]:
    if mode not in {"outcome-only", "exposure-only"}:
        raise ValueError("panel specs require outcome-only or exposure-only mode")
    specs: list[dict[str, Any]] = []
    for index, entry in enumerate(entries, 1):
        concept = entry["concept"]
        terms = entry["terms"]
        if mode == "outcome-only":
            query = entry.get("query") or direct_query(terms, fixed_terms)
            incidence_terms = fixed_terms
        else:
            query = entry.get("query") or direct_query(terms, fixed_terms)
            incidence_terms = terms
        incidence_query = entry.get("incidence_query")
        if not incidence_query:
            incidence_query = with_incidence(query, incidence_terms)
        specs.append({
            "label": f"panel-{index:02d}-broad",
            "concept": concept,
            "kind": "broad",
            "query": query,
            "retmax": retmax,
        })
        specs.append({
            "label": f"panel-{index:02d}-incidence",
            "concept": concept,
            "kind": "incidence",
            "query": incidence_query,
            "retmax": retmax,
        })
    return specs


def _annotate(record: dict[str, Any], mode: str, spec: dict[str, Any], exposure: str | None, outcome: str | None) -> dict[str, Any]:
    item = dict(record)
    if mode == "outcome-only":
        item["exposure_canonical"] = spec.get("concept", "")
        item["outcome_canonical"] = outcome or ""
    elif mode == "exposure-only":
        item["exposure_canonical"] = exposure or ""
        item["outcome_canonical"] = spec.get("concept", "")
    else:
        item["exposure_canonical"] = exposure or ""
        item["outcome_canonical"] = outcome or ""
    item["discovery_route"] = f"PubMed E-utilities {spec.get('kind', 'direct')} query"
    item["query_label"] = spec.get("label", "")
    return item


def _panel_rows(
    mode: str,
    entries: list[dict[str, Any]],
    exposure: str | None,
    outcome: str | None,
    prepared: list[dict[str, Any]],
    edges_by_pair: dict[tuple[str, str], dict[str, Any]],
    search_log: list[dict[str, Any]],
    candidates_by_concept: dict[str, tuple[str, str]],
    screen_by_id: dict[str, dict[str, Any]],
    prepared_by_id: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for entry in entries:
        concept = entry["concept"]
        if mode == "outcome-only":
            pair_exposure, pair_outcome = concept, outcome or ""
            role, concept_field = "exposure", "exposure_canonical"
        else:
            pair_exposure, pair_outcome = exposure or "", concept
            role, concept_field = "outcome", "outcome_canonical"
        concept_records = [
            r for r in prepared
            if normalize_text(r.get(concept_field)) == normalize_text(concept)
        ]
        empirical = [
            r for r in concept_records
            if r.get("relevance_class") not in {"review", "non-empirical"}
        ]
        reviews = [r for r in concept_records if r.get("relevance_class") == "review"]
        years = [int(r["year"]) for r in concept_records if str(r.get("year", "")).isdigit()]
        edge = edges_by_pair.get((normalize_text(pair_exposure), normalize_text(pair_outcome)))
        if not concept_records:
            evidence_status = "No publications identified in the bounded retrieval; verify the search before treating this as a gap."
        elif not empirical:
            evidence_status = "No original empirical record identified in the bounded retrieval; review/related records only."
        else:
            evidence_status = "Original empirical records identified; manual screening and differentiation are required."
        cid, origin = candidates_by_concept.get(concept, ("", ""))
        if cid:
            screen = screen_by_id.get(cid, {})
            candidate_status = f"{cid}: {screen.get('screen_status', 'not evaluated')} ({origin})"
            reasons = screen.get("screen_reasons") or []
            if reasons:
                candidate_status += " — " + "; ".join(reasons)
        else:
            candidate_status = "not advanced — evidence edge present; supply candidate metadata to differentiate"
        broad_hits = sum(int(x.get("result_count") or 0) for x in search_log if x.get("concept") == concept and x.get("query_kind") == "broad")
        incidence_hits = sum(int(x.get("result_count") or 0) for x in search_log if x.get("concept") == concept and x.get("query_kind") == "incidence")
        rows.append({
            "concept": concept,
            "role": role,
            "broad_hits": broad_hits,
            "incidence_hits": incidence_hits,
            "retrieved_records": len(concept_records),
            "empirical_records": len(empirical),
            "review_records": len(reviews),
            "latest_year": max(years) if years else "",
            "evidence_status": evidence_status,
            "candidate_id": cid,
            "candidate_status": candidate_status,
            "key_pmids": _edge_pmids(edge, prepared_by_id),
        })
    return rows


def run_generic(args: Any) -> dict[str, Any]:
    """Run a generic PubMed-to-report flow for the three generic modes."""
    mode = str(args.mode)
    if mode not in _GENERIC_MODES:
        raise ValueError(f"not a generic mode: {mode}")

    output_dir = Path(args.output_dir)
    retmax = max(1, min(int(args.retmax), 10000))
    exposure = args.exposure or None
    outcome = args.outcome or None
    start = args.start_date
    end = args.end_date
    search_period = int(args.search_period) if str(args.search_period).isdigit() else args.search_period

    exposure_terms = _as_terms(getattr(args, "exposure_terms", None)) or ([exposure] if exposure else [])
    outcome_terms = _as_terms(getattr(args, "outcome_terms", None)) or ([outcome] if outcome else [])

    panel_entries: list[dict[str, Any]] = []
    specs: list[dict[str, Any]] = []
    panel_file = ""
    if mode == "outcome-only":
        if not outcome:
            raise ValueError("outcome-only mode requires --outcome")
        if exposure:
            raise ValueError("outcome-only mode must not receive --exposure; put candidate exposures in --exposure-panel")
        if args.query or args.candidates:
            raise ValueError("outcome-only mode takes queries from --exposure-panel and does not accept --query/--candidates")
        if not args.exposure_panel:
            raise ValueError("outcome-only mode requires --exposure-panel")
        panel_file = str(args.exposure_panel)
        fixed_terms, panel_entries = load_panel(args.exposure_panel, mode, outcome, outcome_terms)
        outcome_terms = fixed_terms
        specs = build_panel_specs(mode, outcome, fixed_terms, panel_entries, retmax)
    elif mode == "exposure-only":
        if not exposure:
            raise ValueError("exposure-only mode requires --exposure")
        if outcome:
            raise ValueError("exposure-only mode must not receive --outcome; put candidate outcomes in --outcome-panel")
        if args.query or args.candidates:
            raise ValueError("exposure-only mode takes queries from --outcome-panel and does not accept --query/--candidates")
        if not args.outcome_panel:
            raise ValueError("exposure-only mode requires --outcome-panel")
        panel_file = str(args.outcome_panel)
        fixed_terms, panel_entries = load_panel(args.outcome_panel, mode, exposure, exposure_terms)
        exposure_terms = fixed_terms
        specs = build_panel_specs(mode, exposure, fixed_terms, panel_entries, retmax)
    else:
        if not exposure or not outcome:
            raise ValueError("exposure-outcome mode requires both --exposure and --outcome")
        if args.exposure_panel or args.outcome_panel:
            raise ValueError("exposure-outcome mode does not use discovery panels; supply --candidates for idea-level screening")
        query = args.query or direct_query(exposure_terms, outcome_terms)
        specs = [{"label": "direct", "concept": "", "kind": "direct", "query": query, "retmax": retmax}]

    records: list[dict[str, Any]] = []
    search_log: list[dict[str, Any]] = []
    for spec in specs:
        fetched, log = fetch_pubmed(
            spec["query"],
            start,
            end,
            retmax,
            getattr(args, "api_key", None),
            getattr(args, "email", None),
        )
        log = dict(log)
        log.update({
            "label": spec["label"],
            "concept": spec.get("concept", ""),
            "query_kind": spec["kind"],
        })
        search_log.append(log)
        for record in fetched:
            records.append(_annotate(record, mode, spec, exposure, outcome))

    prep_config = {"exposure": exposure, "outcome": outcome}
    prepared, _duplicates = prepare_records(records, prep_config)
    edges = build_evidence_map(prepared)
    edges_by_pair = _edge_map(edges)
    prepared_by_id = {str(r.get("record_id")): r for r in prepared}

    candidates: list[dict[str, Any]] = []
    candidates_by_concept: dict[str, tuple[str, str]] = {}
    if panel_entries:
        for index, entry in enumerate(panel_entries, 1):
            concept = entry["concept"]
            pair_exposure = concept if mode == "outcome-only" else exposure
            pair_outcome = outcome if mode == "outcome-only" else concept
            edge = edges_by_pair.get((normalize_text(pair_exposure), normalize_text(pair_outcome)))
            raw_candidate = entry.get("candidate")
            if isinstance(raw_candidate, dict):
                candidate = _validate_candidate(raw_candidate, pair_exposure or "", pair_outcome or "", f"IDEA-{index:03d}")
                if not candidate.get("key_pmids"):
                    candidate["key_pmids"] = _edge_pmids(edge, prepared_by_id)
                origin = "supplied"
            elif edge is None:
                candidate = _auto_candidate(index, pair_exposure or "", pair_outcome or "", entry)
                origin = "auto"
            else:
                candidate = None
                origin = ""
            if candidate is not None:
                candidates.append(candidate)
                candidates_by_concept[concept] = (candidate["candidate_id"], origin)
    else:
        if args.candidates:
            raw_candidates = load_candidate_list(args.candidates)
            for index, raw_candidate in enumerate(raw_candidates, 1):
                candidate = _validate_candidate(raw_candidate, exposure or "", outcome or "", f"IDEA-{index:04d}")
                edge = edges_by_pair.get((normalize_text(exposure), normalize_text(outcome)))
                if not candidate.get("key_pmids"):
                    candidate["key_pmids"] = _edge_pmids(edge, prepared_by_id)
                candidates.append(candidate)
        else:
            edge = edges_by_pair.get((normalize_text(exposure), normalize_text(outcome)))
            if edge is None:
                candidates.append(_auto_candidate(1, exposure or "", outcome or ""))
    ids = [str(c.get("candidate_id")) for c in candidates]
    if len(ids) != len(set(ids)):
        raise ValueError("candidate_id values must be unique within one run")

    recommended, rejected = screen_candidates(candidates, edges)
    screen_by_id = {str(c.get("candidate_id")): c for c in recommended + rejected}
    panel_rows = _panel_rows(
        mode, panel_entries, exposure, outcome, prepared, edges_by_pair, search_log,
        candidates_by_concept, screen_by_id, prepared_by_id,
    ) if panel_entries else []

    execution_date = date.today().isoformat()
    config: dict[str, Any] = {
        "execution_date": execution_date,
        "search_period": search_period,
        "search_window_start": start,
        "search_window_end": end,
        "mode": mode,
        "exposure": exposure,
        "outcome": outcome,
        "research_focus": getattr(args, "research_focus", None),
        "source_status": {
            "PubMed": "searched (bounded NCBI E-utilities)",
            "Web of Science": "unavailable: no authorized access/interface",
            "citation tracking": "unavailable: no citation source in this environment",
            "full text": "abstract only",
        },
        "search_log": search_log,
        "records": records,
        "candidates": candidates,
    }
    if panel_rows:
        config["discovery_panel"] = panel_rows
    manifest = run_analysis(config, output_dir)
    compact_config = {key: value for key, value in config.items() if key != "records"}
    compact_config["records_file"] = "retrieved_records.json"
    if panel_file:
        compact_config["panel_file"] = panel_file
    (output_dir / "run_config.json").write_text(json.dumps(compact_config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "retrieved_records.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "search_log.json").write_text(json.dumps(search_log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest

#!/usr/bin/env python3
"""Deterministic one-time helpers for the Epidemiological Idea Discovery Skill.

The helper deliberately does not call a database. A run may include records
retrieved by an external connector, a user export, or test fixtures. It
validates inputs, normalizes concepts, deduplicates records, builds a small
evidence map, screens supplied candidates, and writes traceable outputs.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

VERSION = "0.2.0"
GAP_CATEGORIES = {"Association", "Population", "Outcome", "Mechanistic"}
SEARCH_PERIODS = {5, 10, 20, "inception-to-present"}
REVIEW_TYPES = {"review", "systematic review", "meta-analysis", "scoping review"}
NON_EMPIRICAL_TYPES = {"protocol", "editorial", "commentary", "comment", "letter", "conference abstract"}


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_text(value: Any) -> str:
    text = unicodedata.normalize("NFKC", clean_text(value)).lower()
    text = text.replace("&", " and ")
    text = re.sub(r"[^\w\s]+", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def as_list(value: Any) -> list[Any]:
    if value is None or value == "":
        return []
    return value if isinstance(value, list) else [value]


def concept_lookup(dictionary: dict[str, Any] | None) -> dict[str, str]:
    lookup: dict[str, str] = {}
    for canonical, aliases in (dictionary or {}).items():
        canonical_label = clean_text(canonical)
        if not canonical_label:
            continue
        lookup[normalize_text(canonical_label)] = canonical_label
        for alias in as_list(aliases):
            if clean_text(alias):
                lookup[normalize_text(alias)] = canonical_label
    return lookup


def canonical_concept(value: Any, lookup: dict[str, str]) -> str:
    label = clean_text(value)
    if not label:
        return ""
    return lookup.get(normalize_text(label), label)


def validate_topic(config: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    exposures = as_list(config.get("exposure"))
    outcomes = as_list(config.get("outcome"))
    if not exposures and not outcomes:
        errors.append("missing_topic: provide one primary exposure and/or one primary outcome")
    if len(exposures) > 1:
        errors.append("multiple_exposures: choose one primary exposure")
    if len(outcomes) > 1:
        errors.append("multiple_outcomes: choose one primary outcome")
    period = config.get("search_period", 10)
    if period not in SEARCH_PERIODS:
        errors.append("invalid_search_period: use 5, 10, 20, or inception-to-present")
    return errors


def parse_date(value: Any) -> dt.date:
    if not value:
        return dt.date.today()
    return dt.date.fromisoformat(clean_text(value))


def date_window(config: dict[str, Any]) -> tuple[str, str | None]:
    # Explicit windows are used by the generic PubMed runner so the manifest and
    # report never silently fall back to "today minus search_period".
    explicit_start = clean_text(config.get("search_window_start"))
    explicit_end = clean_text(config.get("search_window_end"))
    if explicit_start and explicit_end:
        return explicit_start, explicit_end
    end = parse_date(config.get("execution_date"))
    period = config.get("search_period", 10)
    if period == "inception-to-present":
        return "inception", end.isoformat()
    try:
        start = end.replace(year=end.year - int(period))
    except ValueError:
        start = end.replace(year=end.year - int(period), day=28)
    return start.isoformat(), end.isoformat()


def stable_id(prefix: str, value: str, number: int) -> str:
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()[:8] if value else f"{number:04d}"
    return f"{prefix}-{number:04d}-{digest}"


def publication_key(record: dict[str, Any]) -> str:
    doi = normalize_text(record.get("doi")).replace("https doi org ", "")
    pmid = clean_text(record.get("pmid"))
    title = normalize_text(record.get("title"))
    if doi:
        return f"doi:{doi}"
    if pmid:
        return f"pmid:{pmid}"
    if title:
        return f"title:{title}"
    return ""


def classify_record(record: dict[str, Any]) -> str:
    publication_type = record.get("publication_type", "original study")
    types = {normalize_text(x) for x in as_list(publication_type)}
    if types & NON_EMPIRICAL_TYPES:
        return "non-empirical"
    if types & REVIEW_TYPES:
        return "review"
    return record.get("relevance_class") or "direct"


def prepare_records(records: Iterable[dict[str, Any]], config: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    lookup = concept_lookup(config.get("concept_dictionary"))
    unique: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    seen: dict[str, dict[str, Any]] = {}
    for number, raw in enumerate(records, 1):
        record = dict(raw)
        key = publication_key(record)
        record_id = clean_text(record.get("record_id")) or stable_id("PUB", key, number)
        record["record_id"] = record_id
        record["relevance_class"] = classify_record(record)
        record["full_text_status"] = clean_text(record.get("full_text_status")) or "unavailable"
        record["exposure_canonical"] = canonical_concept(
            record.get("exposure_canonical") or record.get("exposure") or config.get("exposure"), lookup
        )
        record["outcome_canonical"] = canonical_concept(
            record.get("outcome_canonical") or record.get("outcome") or config.get("outcome"), lookup
        )
        record["discovery_route"] = clean_text(record.get("discovery_route")) or "user-provided"
        if key and key in seen:
            first = seen[key]
            group = first.get("duplicate_group_id") or f"DUP-{len(duplicates) + 1:04d}"
            first["duplicate_group_id"] = group
            record["duplicate_group_id"] = group
            duplicates.append(record)
            continue
        if key:
            seen[key] = record
        unique.append(record)
    return unique, duplicates


def build_review_links(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    links: list[dict[str, Any]] = []
    by_pmid = {clean_text(r.get("pmid")): r for r in records if clean_text(r.get("pmid"))}
    by_id = {clean_text(r.get("record_id")): r for r in records}
    for review in records:
        if review.get("relevance_class") != "review":
            continue
        included = review.get("included_pmids") or review.get("included_record_ids") or []
        for target in as_list(included):
            target_text = clean_text(target)
            primary = by_pmid.get(target_text) or by_id.get(target_text)
            links.append(
                {
                    "review_record_id": review.get("record_id"),
                    "included_primary_record_id": primary.get("record_id") if primary else "",
                    "included_identifier": target_text,
                    "primary_confirmed": bool(primary),
                }
            )
    return links


def build_evidence_map(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        exposure = clean_text(record.get("exposure_canonical"))
        outcome = clean_text(record.get("outcome_canonical"))
        if exposure and outcome:
            grouped[(exposure, outcome)].append(record)
    edges: list[dict[str, Any]] = []
    for (exposure, outcome), rows in sorted(grouped.items()):
        empirical = [r for r in rows if r.get("relevance_class") != "review" and r.get("relevance_class") != "non-empirical"]
        datasets = {clean_text(r.get("cohort_or_dataset")) for r in empirical if clean_text(r.get("cohort_or_dataset"))}
        directions = Counter(normalize_text(r.get("direction")) or "unclear" for r in empirical)
        years = [int(r["year"]) for r in rows if clean_text(r.get("year")).isdigit()]
        edges.append(
            {
                "edge_id": f"EDGE-{len(edges) + 1:04d}",
                "exposure_canonical": exposure,
                "outcome_canonical": outcome,
                "publication_count": len(rows),
                "original_empirical_study_count": len(empirical),
                "independent_dataset_count": len(datasets),
                "review_count": sum(r.get("relevance_class") == "review" for r in rows),
                "positive_count": directions.get("positive", 0),
                "inverse_count": directions.get("inverse", 0),
                "null_count": directions.get("null", 0),
                "mixed_count": directions.get("mixed", 0),
                "unclear_count": directions.get("unclear", 0),
                "latest_publication_year": max(years) if years else "",
                "record_ids": [r.get("record_id") for r in rows],
                "confidence": "moderate" if empirical else "low",
            }
        )
    return edges


def _pubmed_text(node: ET.Element | None) -> str:
    if node is None:
        return ""
    return "".join(node.itertext()).strip()


def _pubmed_year(article: ET.Element) -> str:
    for path in (".//ArticleDate/Year", ".//PubDate/Year", ".//PubDate/MedlineDate"):
        value = _pubmed_text(article.find(path))
        match = re.search(r"\b(19|20)\d{2}\b", value)
        if match:
            return match.group(0)
    return ""


_RETRYABLE_HTTP_CODES = {408, 429, 500, 502, 503, 504}
_DEFAULT_TOOL = "epidemiology-idea-discovery-skill"


def _request_bytes(url: str, timeout: float = 30, retries: int = 3, backoff: float = 1.5) -> bytes:
    """Open a URL with conservative retry/backoff for transient network failures."""
    attempts = max(1, int(retries))
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": f"{_DEFAULT_TOOL}/0.2"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code not in _RETRYABLE_HTTP_CODES:
                raise
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
        if attempt + 1 < attempts:
            time.sleep(max(0.0, float(backoff)) * (2 ** attempt))
    if last is not None:
        raise last
    raise RuntimeError("request failed without an exception")


def fetch_pubmed(
    query: str,
    start_date: str | None = None,
    end_date: str | None = None,
    retmax: int = 100,
    api_key: str | None = None,
    email: str | None = None,
    retries: int = 3,
    backoff: float = 1.5,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Fetch a bounded PubMed set through public NCBI E-utilities.

    This is intentionally a small adapter. It records the exact query and
    count, limits one run to ``retmax`` records, and does not persist state.
    Public E-utilities can return transient TLS/connection errors; requests are
    therefore retried with exponential backoff before the run fails.
    """
    if not clean_text(query):
        raise ValueError("PubMed query cannot be empty")
    retmax = max(1, min(int(retmax), 10000))
    params: dict[str, Any] = {
        "db": "pubmed",
        "term": query,
        "retmode": "json",
        "retmax": retmax,
        "tool": _DEFAULT_TOOL,
    }
    if start_date and start_date != "inception":
        params["mindate"] = start_date
        params["datetype"] = "pdat"
    if end_date:
        params["maxdate"] = end_date
        params["datetype"] = "pdat"
    if api_key:
        params["api_key"] = api_key
    if email:
        params["email"] = email
    search_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + urllib.parse.urlencode(params)
    search_payload = json.loads(_request_bytes(search_url, retries=retries, backoff=backoff).decode("utf-8"))
    result = search_payload.get("esearchresult", {})
    ids = result.get("idlist", [])[:retmax]
    total_count = int(result.get("count", 0) or 0)
    records: list[dict[str, Any]] = []
    if ids:
        # EFetch URLs become unreliable when hundreds of IDs are placed in one
        # request. Fetch bounded batches while preserving the one-time run.
        if not api_key:
            time.sleep(0.34)
        for batch_start in range(0, len(ids), 100):
            batch_ids = ids[batch_start : batch_start + 100]
            fetch_params = {"db": "pubmed", "id": ",".join(batch_ids), "retmode": "xml", "tool": _DEFAULT_TOOL}
            if api_key:
                fetch_params["api_key"] = api_key
            if email:
                fetch_params["email"] = email
            fetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?" + urllib.parse.urlencode(fetch_params)
            root = ET.fromstring(_request_bytes(fetch_url, retries=retries, backoff=backoff))
            for article in root.findall(".//PubmedArticle"):
                pmid = _pubmed_text(article.find(".//PMID"))
                title = _pubmed_text(article.find(".//ArticleTitle"))
                abstract_parts = [_pubmed_text(x) for x in article.findall(".//AbstractText")]
                doi = ""
                for identifier in article.findall(".//ArticleId"):
                    if identifier.attrib.get("IdType") == "doi":
                        doi = _pubmed_text(identifier)
                        break
                authors = []
                for author in article.findall(".//Author"):
                    last = _pubmed_text(author.find("LastName"))
                    initials = _pubmed_text(author.find("Initials"))
                    if last:
                        authors.append(f"{last} {initials}".strip())
                publication_types = [_pubmed_text(x) for x in article.findall(".//PublicationType") if _pubmed_text(x)]
                records.append(
                    {
                        "record_id": f"PMID-{pmid}" if pmid else stable_id("PUB", title, len(records) + 1),
                        "pmid": pmid,
                        "doi": doi,
                        "title": title,
                        "authors": authors,
                        "year": _pubmed_year(article),
                        "journal": _pubmed_text(article.find(".//Journal/Title")),
                        "abstract": " ".join(abstract_parts),
                        "publication_type": publication_types or ["original study"],
                        "source_database": "PubMed",
                        "discovery_route": "PubMed E-utilities",
                        "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
                        "full_text_status": "abstract only" if abstract_parts else "metadata only",
                    }
                )
            if not api_key:
                time.sleep(0.34)
    search_log = {
        "database": "PubMed",
        "interface": "NCBI E-utilities",
        "query": query,
        "date_window_start": start_date or "inception",
        "date_window_end": end_date or "present",
        "result_count": total_count,
        "retrieved_count": len(records),
        "retmax": retmax,
        "pagination": f"first {len(ids)} of {total_count} records; bounded retmax={retmax}; no explicit sort",
        "retry_policy": f"{max(1, int(retries))} attempts with exponential backoff",
        "api_key_used": bool(api_key),
        "status": "searched",
    }
    return records, search_log


def screen_candidates(candidates: Iterable[dict[str, Any]], evidence_map: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    edge_by_key = {(
        normalize_text(e["exposure_canonical"]),
        normalize_text(e["outcome_canonical"]),
    ): e for e in evidence_map}
    recommended: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for number, raw in enumerate(candidates, 1):
        candidate = dict(raw)
        candidate.setdefault("candidate_id", f"IDEA-{number:04d}")
        category = clean_text(candidate.get("gap_category"))
        reasons: list[str] = []
        if category not in GAP_CATEGORIES:
            reasons.append("gap_category must be Association, Population, Outcome, or Mechanistic")
        if candidate.get("pass_screen") is False:
            reasons.append(clean_text(candidate.get("screen_reason")) or "candidate failed the supplied screen")
        if normalize_text(candidate.get("novelty_basis")) in {"label only", "variable label only", "renaming"}:
            reasons.append("different variable labeling alone is not novelty")
        edge = edge_by_key.get((normalize_text(candidate.get("exposure")), normalize_text(candidate.get("outcome"))))
        edge_exists = edge is not None
        empirical_count = int(edge.get("original_empirical_study_count", 0) or 0) if edge else 0
        review_count = int(edge.get("review_count", 0) or 0) if edge else 0
        candidate["core_association_already_present"] = edge_exists
        candidate["core_association_empirical_count"] = empirical_count
        candidate["core_association_review_count"] = review_count
        if edge_exists and category in {"Association", "Outcome"} and not any(
            candidate.get(k) for k in ("population_contribution", "dataset_contribution", "replication_value", "mechanistic_rationale")
        ):
            if empirical_count:
                reasons.append("core association is already represented and no independent contribution was supplied")
            else:
                reasons.append(
                    "core association is represented by review or non-empirical records; primary-study verification is still required and no independent contribution was supplied"
                )
        if category == "Population" and not (candidate.get("population_contribution") or candidate.get("population")):
            reasons.append("Population Gap requires a defined population contribution")
        if category == "Mechanistic" and not (candidate.get("mechanistic_rationale") or candidate.get("mediator")):
            reasons.append("Mechanistic Gap requires a plausible pathway or mediator")
        candidate["screen_status"] = "rejected" if reasons else "recommended"
        candidate["screen_reasons"] = reasons
        if reasons:
            rejected.append(candidate)
        else:
            recommended.append(candidate)
    return recommended, rejected


def json_value(value: Any) -> str:
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return clean_text(value)


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    keys: list[str] = []
    for row in rows:
        for key in row:
            if key not in keys:
                keys.append(key)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys or ["record_id"], extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json_value(row.get(key)) for key in writer.fieldnames})


def source_status(config: dict[str, Any]) -> list[dict[str, Any]]:
    supplied = config.get("source_status") or {}
    result = []
    for name in ("PubMed", "Web of Science", "citation tracking", "full text"):
        value = supplied.get(name) or supplied.get(name.lower()) or "unavailable"
        result.append({"source": name, "status": value})
    return result


def _md(value: Any) -> str:
    return clean_text(value).replace("|", "\\|").replace("\n", " ")


def _candidate_detail_lines(idea: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    fields = [
        ("evidence_status", "Evidence status"),
        ("why_emerged", "Why this question emerged"),
        ("population", "Proposed population"),
        ("exposure_definition", "Exposure definition"),
        ("outcome_definition", "Outcome definition"),
        ("data_requirements", "Data requirements"),
        ("design", "Study design"),
        ("analysis_plan", "Statistical analysis plan"),
        ("feasibility", "Feasibility"),
        ("limitations", "Limitations"),
        ("novelty", "Novelty dimensions"),
        ("novelty_basis", "Novelty basis"),
        ("key_pmids", "Key references"),
    ]
    for key, label in fields:
        value = idea.get(key)
        if value:
            if isinstance(value, (list, tuple)):
                value = "; ".join(str(x) for x in value)
            lines.append(f"{label}: {_md(value)}")
    review = idea.get("peer_review")
    if isinstance(review, dict):
        lines.extend(["", "Simulated peer review:"])
        for key, label in (
            ("major_concerns", "Major concerns"),
            ("minor_concerns", "Minor concerns"),
            ("required_improvements", "Required improvements"),
        ):
            values = review.get(key) or []
            if isinstance(values, str):
                values = [values]
            for value in values:
                lines.append(f"- {label}: {_md(value)}")
        if review.get("verdict"):
            lines.append(f"Reviewer verdict: {_md(review['verdict'])}")
    elif idea.get("verdict"):
        lines.append(f"Reviewer verdict: {_md(idea.get('verdict'))}")
    return lines


def build_report(config: dict[str, Any], records: list[dict[str, Any]], duplicates: list[dict[str, Any]], edges: list[dict[str, Any]], recommended: list[dict[str, Any]], rejected: list[dict[str, Any]], review_links: list[dict[str, Any]], search_log: list[dict[str, Any]]) -> str:
    start, end = date_window(config)
    lines = [
        "# Epidemiological Research Idea Discovery Report",
        "",
        f"Execution date: {clean_text(config.get('execution_date')) or dt.date.today().isoformat()}",
        f"Search window: {start} to {end or 'present'}",
        f"Run mode: {clean_text(config.get('mode')) or 'deterministic helper'}",
        "",
        "## Executive summary",
        "",
        f"Unique publications: {len(records)}. Duplicate records removed: {len(duplicates)}. Evidence-map edges: {len(edges)}. Recommended ideas: {len(recommended)}.",
        "",
        "This is a one-time analysis. Findings are limited to the sources, queries, date window, and access level recorded below.",
        "",
        "## User inputs",
        "",
        f"Exposure: {clean_text(config.get('exposure')) or 'not supplied'}",
        f"Outcome: {clean_text(config.get('outcome')) or 'not supplied'}",
        f"Dataset: {clean_text(config.get('dataset')) or 'not supplied'}",
        "",
        "## Search methods and limitations",
        "",
        f"- Exposure and Outcome are limited to one primary concept each.",
        f"- PubMed status: {next(x['status'] for x in source_status(config) if x['source'] == 'PubMed')}.",
        f"- Web of Science status: {next(x['status'] for x in source_status(config) if x['source'] == 'Web of Science')}.",
        f"- Citation tracking status: {next(x['status'] for x in source_status(config) if x['source'] == 'citation tracking')}.",
        f"- Full-text status: {next(x['status'] for x in source_status(config) if x['source'] == 'full text')}.",
        "- A source marked unavailable is not evidence that no study exists.",
        "- PubMed queries are bounded first-N retrievals unless a connector returns complete results; query counts and retrieved counts are not screened study counts.",
        "- This generic helper classifies records by publication type and builds query-level edges; study-level design, population, effect direction, and full-text verification require the Agent workflow or manual review.",
        "",
        "### Recorded queries",
        "",
    ]
    if search_log:
        for item in search_log:
            lines.append(
                f"- {item.get('database', 'source')}: `{item.get('query', '')}`, result count {item.get('result_count', 'unknown')}, retrieved {item.get('retrieved_count', 'unknown')}."
            )
    else:
        lines.append("No query log was supplied.")
    lines.extend(["", "## Evidence map", ""])
    if edges:
        lines.append("| Exposure | Outcome | Publications | Empirical studies | Datasets | Reviews | Latest year |")
        lines.append("|---|---|---:|---:|---:|---:|---:|")
        for edge in edges:
            lines.append(
                f"| {_md(edge['exposure_canonical'])} | {_md(edge['outcome_canonical'])} | {edge['publication_count']} | {edge['original_empirical_study_count']} | {edge['independent_dataset_count']} | {edge['review_count']} | {edge['latest_publication_year']} |"
            )
    else:
        lines.append("No normalized exposure-outcome edge was available in the supplied records.")
    panel = config.get("discovery_panel") or []
    if isinstance(panel, list) and panel:
        lines.extend(
            [
                "",
                "## Discovery panel results",
                "",
                "The panel is the list of exposure or outcome concepts searched for this discovery run. A concept with no retrieved edge is a lead, not proof of a gap.",
                "",
                "| Concept | Role | Broad hits | Incidence hits | Retrieved records | Empirical | Reviews | Latest year | Evidence status | Candidate status |",
                "|---|---|---:|---:|---:|---:|---:|---:|---|---|",
            ]
        )
        for row in panel:
            lines.append(
                f"| {_md(row.get('concept'))} | {_md(row.get('role'))} | {row.get('broad_hits', '')} | {row.get('incidence_hits', '')} | {row.get('retrieved_records', '')} | {row.get('empirical_records', '')} | {row.get('review_records', '')} | {row.get('latest_year', '')} | {_md(row.get('evidence_status'))} | {_md(row.get('candidate_status'))} |"
            )
    lines.extend(["", "## Recommended ideas", ""])
    if recommended:
        for idea in recommended:
            lines.extend(
                [
                    f"### {idea.get('candidate_id')} — {idea.get('title') or 'Untitled candidate'}",
                    "",
                    f"Gap category: {idea.get('gap_category')}",
                    f"Research question: {idea.get('research_question') or 'not supplied'}",
                    f"Screen status: {idea.get('screen_status')}",
                    "",
                ]
            )
            if str(idea.get("candidate_id", "")).startswith("AUTO-"):
                lines.extend([
                    "Automatic lead: generated only because the bounded retrieval returned no evidence edge for this concept pair. It is not a developed or peer-reviewed idea.",
                    "",
                ])
            detail = _candidate_detail_lines(idea)
            if detail:
                lines.extend(detail)
                lines.append("")
    else:
        if config.get("candidates"):
            lines.append("No candidate passed the supplied screening rules.")
        else:
            lines.append(
                "No candidate ideas were supplied or generated automatically in this run. This report is an evidence-map output; use the Agent workflow or supply candidates to add idea-level assessment."
            )
    lines.extend(["", "## Rejected or deprioritized ideas", ""])
    if rejected:
        for idea in rejected:
            reasons = "; ".join(idea.get("screen_reasons", []))
            title = idea.get("title") or ""
            suffix = f" — {_md(title)}" if title else ""
            lines.append(f"- {idea.get('candidate_id')}{suffix}: {reasons}")
    else:
        lines.append("None supplied.")
    lines.extend(["", "## Review links", "", f"Review-to-primary links recorded: {len(review_links)}.", ""])
    return "\n".join(lines) + "\n"


def run_analysis(config: dict[str, Any], output_dir: Path) -> dict[str, Any]:
    errors = validate_topic(config)
    if errors:
        raise ValueError("; ".join(errors))
    output_dir.mkdir(parents=True, exist_ok=True)
    records, duplicates = prepare_records(config.get("records", []), config)
    edges = build_evidence_map(records)
    review_links = build_review_links(records)
    recommended, rejected = screen_candidates(config.get("candidates", []), edges)
    search_log = config.get("search_log", [])
    panel = config.get("discovery_panel") or []
    start, end = date_window(config)
    manifest = {
        "engine_version": VERSION,
        "execution_date": clean_text(config.get("execution_date")) or dt.date.today().isoformat(),
        "search_window_start": start,
        "search_window_end": end,
        "one_time_run": True,
        "counts": {
            "input_records": len(config.get("records", [])),
            "unique_publications": len(records),
            "duplicates_removed": len(duplicates),
            "evidence_edges": len(edges),
            "discovery_panel_concepts": len(panel) if isinstance(panel, list) else 0,
            "recommended_ideas": len(recommended),
            "rejected_ideas": len(rejected),
        },
        "source_status": source_status(config),
    }
    (output_dir / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_jsonl(output_dir / "publications.jsonl", records)
    write_jsonl(output_dir / "duplicate_records.jsonl", duplicates)
    write_jsonl(output_dir / "evidence_map.jsonl", edges)
    write_jsonl(output_dir / "review_links.jsonl", review_links)
    write_jsonl(output_dir / "candidate_ideas.jsonl", recommended + rejected)
    write_jsonl(output_dir / "search_log.jsonl", search_log)
    write_csv(output_dir / "publications.csv", records)
    write_csv(output_dir / "evidence_map.csv", edges)
    write_csv(output_dir / "review_links.csv", review_links)
    write_csv(output_dir / "candidate_ideas.csv", recommended + rejected)
    write_csv(output_dir / "search_log.csv", search_log)
    (output_dir / "candidate_ideas.json").write_text(json.dumps(recommended + rejected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "evidence_map.json").write_text(json.dumps(edges, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "search_log.json").write_text(json.dumps(search_log, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "review_links.json").write_text(json.dumps(review_links, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if isinstance(panel, list) and panel:
        (output_dir / "discovery_panel.json").write_text(json.dumps(panel, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        write_csv(output_dir / "discovery_panel.csv", panel)
    (output_dir / "report.md").write_text(build_report(config, records, duplicates, edges, recommended, rejected, review_links, search_log), encoding="utf-8")
    return manifest


def load_json(path: Path) -> dict[str, Any]:
    # utf-8-sig also accepts files written by Windows tools that add a BOM.
    with path.open(encoding="utf-8-sig") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError("input JSON must contain an object")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="One-time epidemiological evidence-map helper")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="validate topic input")
    validate.add_argument("input", type=Path)
    run = sub.add_parser("run", help="run deterministic analysis and exports")
    run.add_argument("input", type=Path)
    run.add_argument("output_dir", type=Path)
    pubmed = sub.add_parser("pubmed", help="fetch a bounded PubMed set using NCBI E-utilities")
    pubmed.add_argument("query")
    pubmed.add_argument("output", type=Path)
    pubmed.add_argument("--start-date")
    pubmed.add_argument("--end-date")
    pubmed.add_argument("--retmax", type=int, default=100)
    pubmed.add_argument("--api-key")
    pubmed.add_argument("--email")
    args = parser.parse_args(argv)
    try:
        if args.command == "pubmed":
            records, search_log = fetch_pubmed(args.query, args.start_date, args.end_date, args.retmax, args.api_key, args.email)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps({"records": records, "search_log": [search_log]}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(search_log, ensure_ascii=False, indent=2))
            return 0
        config = load_json(args.input)
        errors = validate_topic(config)
        if args.command == "validate":
            print(json.dumps({"valid": not errors, "errors": errors}, ensure_ascii=False, indent=2))
            return 0 if not errors else 2
        manifest = run_analysis(config, args.output_dir)
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Create an evidence-aware report from PubMed records and structured run data.

DEMO ONLY: this legacy module supports three fixed Mediterranean/dietary-pattern
and MASLD topics. Its candidate ideas and reference PMIDs are pre-specified; use
`generic_discovery.py` / generic `run_full_analysis.py` modes for real topics.
The extraction logic is intentionally conservative: it only uses title and
abstract text and labels term-based classification as preliminary.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


PATTERNS = {
    "Mediterranean diet": ["mediterranean diet", "mediterranean dietary pattern"],
    "Healthy or prudent pattern": ["healthy dietary pattern", "healthy diet", "prudent diet", "prudent dietary pattern"],
    "Western or unhealthy pattern": ["western diet", "western dietary pattern", "unhealthy dietary pattern", "unhealthy diet"],
    "Plant-based pattern": ["plant-based diet", "plant based diet", "plant-based dietary pattern", "vegetarian diet", "vegan diet"],
    "DASH or cardiovascular-health pattern": ["dash diet", "dietary approaches to stop hypertension", "cardiovascular health diet"],
    "Diet quality or index": ["diet quality", "diet quality index", "healthy diet score", "diet score", "dietary index", "food-based diet quality"],
    "Pro-inflammatory pattern": ["proinflammatory diet", "pro-inflammatory diet", "dietary inflammatory index", "inflammatory dietary pattern"],
    "Ultra-processed or food-processing pattern": ["ultra-processed food", "ultra processed food", "food processing", "nova classification"],
    "Fasting or time-restricted pattern": ["intermittent fasting", "every-other-day fasting", "time-restricted eating", "time restricted eating", "dietary periodicity"],
    "Macronutrient or weight-loss pattern": ["weight loss diet", "calorie restriction", "macronutrient", "low-carbohydrate diet", "low carbohydrate diet"],
    "Other dietary pattern": ["dietary pattern", "dietary patterns", "diet pattern", "food pattern", "healthy eating"],
}

OUTCOMES = {
    "MASLD or NAFLD spectrum": ["masld", "metabolic dysfunction-associated steatotic liver disease", "metabolic dysfunction-associated fatty liver disease", "mafld", "nafld", "non-alcoholic fatty liver", "nonalcoholic fatty liver"],
    "MASH or NASH spectrum": ["mash", "metabolic dysfunction-associated steatohepatitis", "nash", "non-alcoholic steatohepatitis", "nonalcoholic steatohepatitis", "steatohepatitis"],
    "Fibrosis or cirrhosis": ["fibrosis", "fib-4", "cirrhosis", "liver stiffness", "advanced liver disease"],
    "Liver steatosis or enzymes": ["liver steatosis", "hepatic steatosis", "fatty liver", "liver fat", "alanine aminotransferase", "alt", "ast"],
    "Mortality or cardiovascular outcome": ["mortality", "all-cause mortality", "cardiovascular mortality", "cardiovascular disease", "cardiovascular events"],
    "Metabolic outcomes": ["insulin resistance", "metabolic syndrome", "type 2 diabetes", "glycemic", "lipid", "body mass index", "obesity"],
}

DESIGNS = {
    "prospective cohort": ["prospective", "longitudinal", "follow-up", "follow up", "cohort"],
    "cross-sectional": ["cross-sectional", "cross sectional"],
    "case-control": ["case-control", "case control"],
    "randomized trial": ["randomized", "randomised", "controlled trial", "clinical trial"],
    "systematic review or meta-analysis": ["systematic review", "meta-analysis", "network meta-analysis", "umbrella meta-analysis"],
    "animal or experimental": ["mice", "mouse", "murine", "guinea pig", "animal model", "rodent"],
}

DATASETS = [
    "UK Biobank", "NHANES", "China Health and Nutrition Survey", "CHNS", "Ravansar Non-Communicable Disease cohort", "Ravansar", "MICOL", "NUTRIHEP", "All of Us", "MIMIC", "Nurses' Health Study", "Framingham"
]


def text(record: dict[str, Any]) -> str:
    return f"{record.get('title', '')} {record.get('abstract', '')}".lower()


def matches(value: str, terms: list[str]) -> list[str]:
    found = []
    for term in terms:
        pattern = r"(?<!\w)" + re.escape(term.lower()) + r"(?!\w)"
        if re.search(pattern, value):
            found.append(term)
    return found


def classify_patterns(value: str) -> list[dict[str, str]]:
    hits = []
    for label, terms in PATTERNS.items():
        found = matches(value, terms)
        if found:
            hits.append({"canonical": label, "matched_terms": found, "evidence_location": "title_or_abstract"})
    specific = [item for item in hits if item["canonical"] != "Other dietary pattern"]
    if specific:
        return specific
    return hits


def classify_outcomes(value: str) -> list[dict[str, str]]:
    hits = []
    for label, terms in OUTCOMES.items():
        found = matches(value, terms)
        if found:
            hits.append({"canonical": label, "matched_terms": found, "evidence_location": "title_or_abstract"})
    return hits


def classify_types(record: dict[str, Any]) -> str:
    types = {str(x).lower() for x in (record.get("publication_type") or [])}
    if any(x in types for x in ("systematic review", "meta-analysis", "review", "scoping review")):
        return "review"
    if any(x in types for x in ("editorial", "comment", "commentary", "letter", "protocol")):
        return "non-empirical"
    return "empirical"


def classify_design(value: str, record: dict[str, Any]) -> str:
    types = {str(x).lower() for x in (record.get("publication_type") or [])}
    if any(x in types for x in ("systematic review", "meta-analysis", "review", "scoping review")):
        return "systematic review or meta-analysis"
    for design, terms in DESIGNS.items():
        if design == "systematic review or meta-analysis":
            continue
        if any(term in value for term in terms):
            return design
    return "not reported"


def extract_population(value: str) -> str:
    if any(term in value for term in ("mice", "mouse", "murine", "guinea pig", "animal model", "rodent")):
        return "animal or experimental"
    if any(term in value for term in ("children", "adolescents", "youth")):
        return "children or adolescents"
    if any(term in value for term in ("older adults", "elderly", "aged")):
        return "older adults"
    if any(term in value for term in ("pregnant", "pregnancy")):
        return "pregnant population"
    return "adult or mixed population"


def extract_datasets(value: str) -> list[str]:
    return [name for name in DATASETS if name.lower() in value]


def extract_sample_size(value: str) -> str:
    patterns = [
        r"(?:included|enrolled|comprised|included a total of|sample of)\s+(\d{2,3}(?:,\d{3})*|\d{3,})\s+(?:participants|adults|individuals|patients|subjects)",
        r"\bn\s*[=：:]\s*(\d{2,3}(?:,\d{3})*|\d{3,})\b",
        r"\b(\d{2,3}(?:,\d{3})*|\d{3,})\s+(?:participants|adults|individuals|patients|subjects)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, value, flags=re.IGNORECASE)
        if match:
            return match.group(1)
    return ""


def normalize_records(records: list[dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    normalized = []
    for record in records:
        value = text(record)
        patterns = classify_patterns(value)
        if mode in {"mediterranean-exposure", "mediterranean-masld"}:
            patterns = [item for item in patterns if item["canonical"] == "Mediterranean diet"]
        outcomes = classify_outcomes(value)
        item = dict(record)
        item["evidence_class"] = classify_types(record)
        item["study_design_inferred"] = classify_design(value, record)
        item["population_class_inferred"] = extract_population(value)
        item["dataset_or_cohort_inferred"] = extract_datasets(value)
        item["sample_size_inferred"] = extract_sample_size(value)
        item["pattern_hits"] = patterns
        item["outcome_hits"] = outcomes
        item["extraction_status"] = "abstract-confirmed" if patterns and outcomes else "partial-abstract" if patterns or outcomes else "not reported"
        item["extraction_confidence"] = "moderate" if patterns and outcomes and item["evidence_class"] == "empirical" else "low"
        item["mode"] = mode
        normalized.append(item)
    return normalized


def evidence_edges(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        for pattern in record.get("pattern_hits", []):
            for outcome in record.get("outcome_hits", []):
                grouped[(pattern["canonical"], outcome["canonical"])].append(record)
    edges = []
    for (pattern, outcome), rows in sorted(grouped.items()):
        empirical = [r for r in rows if r["evidence_class"] == "empirical"]
        reviews = [r for r in rows if r["evidence_class"] == "review"]
        datasets = set()
        for row in empirical:
            datasets.update(row.get("dataset_or_cohort_inferred", []))
        designs = Counter(r["study_design_inferred"] for r in rows)
        populations = Counter(r["population_class_inferred"] for r in rows)
        years = [int(r["year"]) for r in rows if str(r.get("year", "")).isdigit()]
        edges.append(
            {
                "edge_id": f"EDGE-{len(edges) + 1:04d}",
                "pattern_canonical": pattern,
                "outcome_canonical": outcome,
                "publication_count": len(rows),
                "empirical_count": len(empirical),
                "review_count": len(reviews),
                "inferred_dataset_mentions": len(datasets),
                "study_designs": dict(designs),
                "population_classes": dict(populations),
                "latest_year": max(years) if years else "",
                "record_ids": [r.get("record_id") for r in rows],
                "confidence": "moderate" if empirical else "low",
            }
        )
    return edges


def refs(records: list[dict[str, Any]], terms: list[str], limit: int = 6) -> list[str]:
    result = []
    for record in records:
        value = text(record)
        if any(term in value for term in terms):
            result.append(f"PMID {record.get('pmid')} — {record.get('title')}")
        if len(result) >= limit:
            break
    return result


def refs_by_pmid(records: list[dict[str, Any]], pmids: list[str]) -> list[str]:
    index = {str(record.get("pmid")): record for record in records}
    result = []
    for pmid in pmids:
        record = index.get(str(pmid))
        if record:
            result.append(f"PMID {record.get('pmid')} — {record.get('title')}")
    return result


def candidates_for_mode(records: list[dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    if mode in {"dietary-pattern-masld", "mediterranean-masld"}:
        if mode == "mediterranean-masld":
            return [
                {
                    "id": "MED-MASLD-IDEA-01",
                    "title": "Prospective evaluation of Mediterranean-diet adherence and MASLD progression to MASH or fibrosis",
                    "gap_category": "Outcome",
                    "evidence_gap": "The retrieved literature contains Mediterranean-diet studies involving liver steatosis and MASLD or NAFLD-spectrum outcomes, while comparable prospective progression endpoints require harmonized verification.",
                    "novelty": "moderate after direct-study verification",
                    "feasibility": "moderate if repeated diet and liver outcomes are available",
                    "priority": "high after redesign",
                    "references": refs_by_pmid(records, ["43174936", "43057746", "43189858"]),
                    "peer_review": {
                        "major_concerns": ["Existing Mediterranean-diet and liver studies mean the question must specify progression, fibrosis, or validated outcome ascertainment.", "Diet adherence scores and MASLD definitions may not be comparable across cohorts."],
                        "required_improvements": ["Pre-specify a validated Mediterranean-diet score and a longitudinal MASH or fibrosis endpoint.", "Confirm event counts, timing, and cohort independence from existing studies."],
                        "verdict": "Recommend only after substantial redesign",
                    },
                },
                {
                    "id": "MED-MASLD-IDEA-02",
                    "title": "External validation of Mediterranean-diet and MASLD associations in a non-Mediterranean population",
                    "gap_category": "Population",
                    "evidence_gap": "The association is represented in the retrieved literature, but transferability of adherence measurement and liver-outcome ascertainment across non-Mediterranean populations remains uncertain.",
                    "novelty": "moderate if the dataset is independent",
                    "feasibility": "requires cohort and codebook confirmation",
                    "priority": "moderate",
                    "references": refs_by_pmid(records, ["43174936", "43057746", "42543234"]),
                    "peer_review": {
                        "major_concerns": ["Geographic novelty alone is weak.", "The target dataset must add independent measurement, follow-up, or transportability evidence."],
                        "required_improvements": ["Define the underrepresented population and explain its scientific value.", "Harmonize diet score, MASLD definition, confounders, and effect-modification analyses."],
                        "verdict": "Recommend for development if independent data are confirmed",
                    },
                },
                {
                    "id": "MED-MASLD-IDEA-03",
                    "title": "Mediterranean-diet adherence, insulin resistance, and liver fibrosis markers in MASLD",
                    "gap_category": "Mechanistic",
                    "evidence_gap": "The Mediterranean diet is discussed in relation to metabolic and liver mechanisms, but abstract-level evidence does not establish a consistent temporal pathway across independent cohorts.",
                    "novelty": "uncertain",
                    "feasibility": "moderate with repeated biomarkers",
                    "priority": "moderate",
                    "references": refs_by_pmid(records, ["43189858", "43057746", "43174936"]),
                    "peer_review": {
                        "major_concerns": ["Mediation analysis alone cannot establish a biological mechanism.", "Reverse causation and diet changes after diagnosis may bias associations."],
                        "required_improvements": ["Use a pre-specified causal model and repeated metabolic measurements.", "Report sensitivity to unmeasured confounding and post-diagnosis behavior change."],
                        "verdict": "Recommend only after substantial redesign",
                    },
                },
            ]
        return [
            {
                "id": "MASLD-IDEA-01",
                "title": "Prospective validation of dietary-pattern associations with MASLD progression and fibrosis",
                "gap_category": "Outcome",
                "evidence_gap": "Dietary-pattern associations with prevalent MASLD and related liver markers are represented, while prospective progression to MASH or fibrosis is less consistently represented in the retrieved empirical records.",
                "novelty": "moderate",
                "feasibility": "moderate",
                "priority": "high after redesign",
                "references": refs_by_pmid(records, ["43178561", "43163768", "42968729", "42762852", "42543234", "42592224"]),
                "peer_review": {
                    "major_concerns": ["Existing prospective evidence is present, so the claim must be framed as progression, external validation, or improved outcome ascertainment.", "Abstract-only extraction does not establish comparable dietary-pattern definitions or fibrosis endpoints."],
                    "required_improvements": ["Pre-specify a validated pattern score and a longitudinal fibrosis or MASH endpoint.", "Check overlap with existing cohorts and ensure adequate event counts."],
                    "verdict": "Recommend only after substantial redesign",
                },
            },
            {
                "id": "MASLD-IDEA-02",
                "title": "External validation of dietary-pattern and MASLD associations in an underrepresented population",
                "gap_category": "Population",
                "evidence_gap": "Retrieved evidence spans several populations and datasets, but transportability across underrepresented populations and measurement systems remains uncertain.",
                "novelty": "moderate",
                "feasibility": "moderate to high if an independent cohort is available",
                "priority": "moderate",
                "references": refs_by_pmid(records, ["43163768", "42968729", "42812655", "42543234", "42687838"]),
                "peer_review": {
                    "major_concerns": ["A geographic relabeling alone would be weak novelty.", "The new cohort must add independent measurement, outcome ascertainment, or transportability information."],
                    "required_improvements": ["Define why the target population is underrepresented.", "Use harmonized exposure and MASLD definitions and pre-specify effect-modification analyses."],
                    "verdict": "Recommend for development if independent data are confirmed",
                },
            },
            {
                "id": "MASLD-IDEA-03",
                "title": "Prospective pathway analysis of pro-inflammatory dietary patterns, insulin resistance, and MASLD",
                "gap_category": "Mechanistic",
                "evidence_gap": "A retrieved study directly evaluates insulin resistance as a mediator, but the evidence is not sufficient to establish temporal or causal pathway consistency across cohorts.",
                "novelty": "moderate",
                "feasibility": "moderate",
                "priority": "moderate",
                "references": refs_by_pmid(records, ["42592224", "42942879", "43178561"]),
                "peer_review": {
                    "major_concerns": ["Mediation analysis alone does not prove a biological mechanism.", "Reverse causation and measurement timing may be serious."],
                    "required_improvements": ["Use repeated exposure and mediator measurements where possible.", "Define a causal model before analysis and report sensitivity to unmeasured confounding."],
                    "verdict": "Recommend only after substantial redesign",
                },
            },
        ]
    if mode == "mediterranean-exposure":
        return [
            {
                "id": "MED-IDEA-01",
                "title": "Mediterranean-diet adherence and liver disease progression in a non-Mediterranean population",
                "gap_category": "Population",
                "evidence_gap": "The retrieved Mediterranean-diet literature covers many outcomes, but transferability of adherence scores and liver endpoints across non-Mediterranean populations requires direct verification.",
                "novelty": "uncertain until direct MASLD and cohort searches are completed",
                "feasibility": "depends on independent cohort and liver outcome ascertainment",
                "priority": "exploratory",
                "references": refs_by_pmid(records, ["43189858", "43174936", "43057746"]),
                "peer_review": {
                    "major_concerns": ["The broad Exposure-only search contains many unrelated outcomes.", "A new geography alone is insufficient without independent measurements or transportability value."],
                    "required_improvements": ["Run direct Mediterranean diet and liver-outcome searches.", "Define an outcome and population before claiming a research gap."],
                    "verdict": "Recommend only after substantial redesign",
                },
            },
        ]
    return []


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    keys = []
    for row in rows:
        for key in row:
            if key not in keys:
                keys.append(key)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys or ["id"], extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(row.get(key), ensure_ascii=False) if isinstance(row.get(key), (dict, list)) else row.get(key, "") for key in writer.fieldnames})


def build_report(config: dict[str, Any], records: list[dict[str, Any]], edges: list[dict[str, Any]], candidates: list[dict[str, Any]], mode: str) -> str:
    search_log = config.get("search_log", [])
    execution_date = config.get("execution_date", "")
    lines = [
        "# Qualified Epidemiological Research Idea Discovery Report",
        "",
        f"Execution date: {execution_date}",
        "Analysis level: abstract-level semantic extraction with explicit uncertainty labels",
        "",
    ]
    if mode in {"mediterranean-exposure", "mediterranean-masld", "dietary-pattern-masld"}:
        lines.extend([
            "**DEMO MODE WARNING:** Candidate ideas and reference PMIDs in this demo are pre-specified exemplars for the fixed Mediterranean/dietary-pattern and MASLD topic. They are not generated from an arbitrary query. Verify every candidate and reference against the current retrieval; use a generic mode or the Agent workflow for other topics.",
            "",
        ])
    lines.extend([
        "## Executive summary",
        "",
        f"The run analyzed {len(records)} retrieved PubMed records. It produced {len(edges)} normalized evidence edges and {len(candidates)} candidate ideas. The analysis is bounded by the recorded PubMed query and retrieval count.",
        "",
        "The report does not claim exhaustive worldwide coverage. Web of Science, citation tracking, and full-text review were unavailable unless explicitly recorded as completed.",
        "",
        "## User scope",
        "",
        f"Exposure: {config.get('exposure') or 'not specified'}",
        f"Outcome: {config.get('outcome') or 'not specified'}",
        f"Research focus: {config.get('research_focus') or 'not specified'}",
        "",
        "## Search methods",
        "",
    ])
    for item in search_log:
        lines.append(f"- {item.get('database')}: `{item.get('query')}`")
        lines.append(f"  - Date window {item.get('date_window_start')} to {item.get('date_window_end')}")
        lines.append(f"  - Result count {item.get('result_count')}, retrieved {item.get('retrieved_count')}")
    lines.extend([
        "- Deduplication used PMID, DOI, and normalized title where available.",
        "- Evidence extraction used title and abstract text. Full-text confirmation was not available.",
        "- Review-level and empirical records were counted separately.",
        "",
        "## Record classification",
        "",
    ])
    type_counts = Counter(r["evidence_class"] for r in records)
    design_counts = Counter(r["study_design_inferred"] for r in records)
    population_counts = Counter(r["population_class_inferred"] for r in records)
    lines.append("- Evidence classes " + ", ".join(f"{key} {value}" for key, value in sorted(type_counts.items())) + ".")
    lines.append("- Inferred designs " + ", ".join(f"{key} {value}" for key, value in design_counts.most_common()) + ".")
    lines.append("- Inferred populations " + ", ".join(f"{key} {value}" for key, value in population_counts.most_common()) + ".")
    lines.extend(["", "## Evidence map", ""])
    if edges:
        lines.extend(["| Dietary pattern | Outcome | Publications | Empirical | Reviews | Dataset mentions | Latest year |", "|---|---|---:|---:|---:|---:|---:|"])
        for edge in edges:
            lines.append(f"| {edge['pattern_canonical']} | {edge['outcome_canonical']} | {edge['publication_count']} | {edge['empirical_count']} | {edge['review_count']} | {edge['inferred_dataset_mentions']} | {edge['latest_year']} |")
    else:
        lines.append("No evidence edge was confirmed at the current extraction level.")
    lines.extend(["", "## Recommended research ideas", ""])
    for candidate in candidates:
        lines.extend([
            f"### {candidate['id']} — {candidate['title']}",
            "",
            f"Gap category: {candidate['gap_category']}",
            f"Evidence gap: {candidate['evidence_gap']}",
            f"Novelty assessment: {candidate['novelty']}",
            f"Feasibility: {candidate['feasibility']}",
            f"Priority: {candidate['priority']}",
            "",
            "Key references",
        ])
        for reference in candidate["references"]:
            lines.append(f"- {reference}")
        review = candidate["peer_review"]
        lines.extend(["", "Simulated peer review", "", "Major concerns"])
        lines.extend([f"- {x}" for x in review["major_concerns"]])
        lines.append("Required improvements")
        lines.extend([f"- {x}" for x in review["required_improvements"]])
        lines.append(f"Reviewer verdict: {review['verdict']}")
        lines.append("")
    lines.extend([
        "## Uncertainties and required human verification",
        "",
        "- Verify each exposure and outcome definition in the full text.",
        "- Check cohort overlap before counting independent populations or datasets.",
        "- Harmonize MASLD, MAFLD, NAFLD, MASH, and NASH definitions.",
        "- Confirm sample size, event counts, follow-up, adjustment sets, and outcome ascertainment from methods and results.",
        "- Repeat the search in Web of Science and perform bounded backward and forward citation tracking when access is available.",
        "- Treat candidate ideas as development priorities, not proof of novelty.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a conservative abstract-level epidemiology report")
    parser.add_argument("input", type=Path, help="JSON config containing records and search_log")
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--mode", choices=["mediterranean-exposure", "mediterranean-masld", "dietary-pattern-masld"], required=True)
    args = parser.parse_args()
    config = json.loads(args.input.read_text(encoding="utf-8-sig"))
    records = normalize_records(config.get("records", []), args.mode)
    edges = evidence_edges(records)
    candidates = candidates_for_mode(records, args.mode)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "semantic_records.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in records) + "\n", encoding="utf-8")
    write_csv(args.output_dir / "semantic_records.csv", records)
    (args.output_dir / "evidence_edges.json").write_text(json.dumps(edges, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(args.output_dir / "evidence_edges.csv", edges)
    (args.output_dir / "candidate_ideas.json").write_text(json.dumps(candidates, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_csv(args.output_dir / "candidate_ideas.csv", candidates)
    (args.output_dir / "qualified_report.md").write_text(build_report(config, records, edges, candidates, args.mode) + "\n", encoding="utf-8")
    print(json.dumps({"records": len(records), "edges": len(edges), "candidates": len(candidates), "output": str(args.output_dir)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

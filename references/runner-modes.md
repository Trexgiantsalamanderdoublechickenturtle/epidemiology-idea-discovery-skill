# Runner modes and panel files

`scripts/run_full_analysis.py` has three generic modes and three labeled demo modes.

## Generic modes

| Mode | Required inputs | What the helper does |
|---|---|---|
| `exposure-outcome` | one `--exposure`, one `--outcome`; `--query` optional if terms are supplied/derivable | Retrieves the direct query, builds the edge, screens optional candidates, writes the evidence map and report. |
| `outcome-only` | one `--outcome`, one `--exposure-panel` | For every exposure in the panel, retrieves a broad query and an incidence-focused query, reports evidence status, and screens candidate metadata if supplied. |
| `exposure-only` | one `--exposure`, one `--outcome-panel` | Symmetric: every outcome in the panel is screened against the fixed exposure. |

The discovery panel is the **semantic layer**: the Agent or user decides which exposures/outcomes are worth screening and supplies rationale, feasibility, and candidate metadata. The helper does not discover every possible exposure from an arbitrary disease name; that is the Agent workflow in `SKILL.md`.

Common options:

```text
--start-date YYYY-MM-DD (or "inception")
--end-date   YYYY-MM-DD
--search-period 5|10|20|inception-to-present   # metadata label; explicit dates govern retrieval
--retmax N                                      # per query; default 100
--exposure-terms / --outcome-terms              # comma/semicolon-separated synonyms
--research-focus TEXT
--api-key / --email                             # optional NCBI E-utilities options
--output-dir DIRECTORY
```

Explicit `--start-date` and `--end-date` are written to the manifest and report; the runner does not silently substitute "today minus 10 years". `--search-period` is a label that must match the intended window; it is not used to recompute explicit dates.

## Outcome-only exposure panel

A schema template is provided in `examples/outcome-only-panel.template.json`. Replace the example concepts with terms derived from the actual topic.

```json
{
  "outcome_terms": ["hypertension", "high blood pressure"],
  "concepts": [
    {
      "concept": "PTSD",
      "terms": ["PTSD", "post-traumatic stress disorder", "posttraumatic stress"],
      "query": "(optional full broad query)",
      "incidence_query": "(optional full incidence query)",
      "rationale": "Why this exposure is worth screening",
      "feasibility": "What data would be needed",
      "data_requirements": "requires dataset codebook confirmation",
      "key_pmids": ["12345678"],
      "candidate": {
        "title": "PTSD and incident hypertension in civilian and refugee populations",
        "gap_category": "Population",
        "research_question": "PECO question",
        "population": "civilian, refugee and migrant adults",
        "population_contribution": "Evidence is concentrated in military/veteran cohorts",
        "novelty_basis": "Population contribution; not a label change",
        "evidence_status": "Previously studied in military cohorts; important population gaps remain"
      }
    },
    {
      "concept": "Indoor cold",
      "terms": ["indoor cold", "cold home", "indoor temperature variability"]
    }
  ]
}
```

Rules:

- `concepts` is required and must be non-empty. Each entry needs `concept`, plus `terms` or a full `query`; the incidence query is generated from `terms` or from the fixed outcome terms when it is absent.
- A panel entry with `candidate` metadata is passed to the deterministic screen. A panel entry **without** candidate metadata produces an automatic `Association` lead only when the pair has **no evidence edge at all** in the bounded retrieval. If an edge exists, the concept is marked "not advanced" until the Agent supplies a differentiated Population/Outcome/Mechanistic candidate.
- Candidate `exposure` and `outcome` fields are filled from the run's canonical pair. If supplied and different, the run fails instead of screening the wrong edge.
- `gap_category`, if `candidate` is supplied, must be `Association`, `Population`, `Outcome`, or `Mechanistic`.

For exposure-only mode, the **same schema** is used with `--outcome-panel`; `exposure_terms` replaces `outcome_terms` at the top level, and each `concepts` entry is an outcome.

## Candidate JSON for exposure-outcome mode

```json
{
  "candidates": [
    {
      "candidate_id": "IDEA-001",
      "title": "Replication in an underrepresented population",
      "gap_category": "Population",
      "research_question": "PECO question",
      "population": "underrepresented adults",
      "population_contribution": "external validation and transportability",
      "novelty_basis": "Population contribution, not a label change",
      "key_pmids": ["12345678"]
    }
  ]
}
```

Without `--candidates`, an exposure-outcome run auto-generates one Association lead only when the retrieved evidence edge is absent. If an edge exists, no automatic candidate is created; the report says so and keeps the evidence map. Candidate design remains the Agent's semantic work.

## Auto-generated leads

Automatic leads are deliberately limited to a single conservative Association template. They are recorded as `AUTO-###`, with a statement that no publications were identified in the bounded retrieval. This is **not** a claim that no study exists. Do not present an automatic lead as a developed or peer-reviewed research idea without Agent/human review.

## Demo modes

`demo-mediterranean-exposure`, `demo-mediterranean-masld`, and `demo-dietary-pattern-masld` are included to show the report format. Their candidate ideas and reference PMIDs are pre-specified for these fixed topics. The CLI rejects a demo query that does not contain the matching demo topic terms; the report begins with a DEMO MODE WARNING. Use generic modes or the Agent workflow for any other question.

## Outputs

Generic runs write the deterministic helper outputs plus the top-level run files:

- `report.md` — evidence map, discovery panel (when present), candidates, screening, limitations
- `run_manifest.json` — execution date, explicit window, counts, source status
- `run_config.json`, `search_log.json`, `retrieved_records.json`
- `publications.csv`/`.jsonl`, `evidence_map.csv`/`.json`, `candidate_ideas.csv`/`.json`
- `discovery_panel.csv`/`.json` for panel modes
- `raw` records are not stored as a separate database; the run directory is the complete one-time output

Demo runs write the legacy semantic files plus `report.md` and `qualified_report.md`. The report is marked as demo output.

## Known limits

- Retrieval is a bounded first-N PubMed query, not a systematic review; counts are not screened study counts.
- Generic modes classify publication types and build query-level edges. They do not extract study-level population, design, method, effect direction, or adjusted estimates from abstracts; use the Agent workflow for that extraction.
- A publication is deduplicated at publication level; the simplified deterministic helper does not create separate association rows when one paper belongs to several panel concepts. Use the Agent workflow for association-level extraction.
- No Web of Science, citation tracking, or full-text review is bundled. State that those sources were not searched or reviewed.
- The PubMed adapter retries transient network failures, but a successful run still depends on NCBI E-utilities availability and rate limits.

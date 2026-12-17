# User Guide

## When to use this Skill

Use this Skill for one-time epidemiological research-idea discovery and evidence mapping. Typical use cases include the following.

- Explore possible outcomes from one Exposure.
- Work backward from one Outcome to relevant exposures.
- Assess whether a known Exposure–Outcome relationship still has population, outcome, or mechanistic opportunities.
- Decide whether a new dataset provides independent information.
- Generate a small set of defensible, feasible research candidates from the literature.

## Minimum input

Provide at least one of the following.

- One primary Exposure, such as dietary sodium.
- One primary Outcome, such as hypertension.

You may provide one Exposure and one Outcome together. Each field accepts one primary concept. If multiple concepts are supplied, choose the primary one before searching.

## Recommended request template

```text
Analyze research gaps for dietary sodium and hypertension.

My preferred design is a prospective cohort study.
My possible dataset is a large biobank.
Available modules include lifestyle, laboratory measures, and electronic health records.
Use the most recent 10 years by default.
```

If the exact dataset variables are uncertain, describe available modules instead. The Skill must not guess unverified field names. Unchecked codebook details should be labeled “requires dataset codebook confirmation”.

## Workflow

### Step 1. Validate the input

The Skill confirms the Exposure, Outcome, and search window. If both concepts are missing, it asks a short follow-up question. If multiple primary concepts are supplied, it asks the user to choose instead of silently combining them.

### Step 2. Construct searches

Queries should include canonical concepts, synonyms, abbreviations, MeSH or other controlled vocabulary, and relevant measurement and outcome expressions. Queries, dates, and result counts belong in the Search Log.

### Step 3. Search available sources

PubMed and Web of Science are reported as searched only when the relevant interface or authorized API actually works. If Web of Science access is absent, the report states why it was not searched. Generic web search can help discover leads, but it must not be described as comprehensive database searching.

If the user supplies only an Outcome or only an Exposure, the Agent first builds a discovery panel (concepts to screen and why), then runs a generic runner mode; do not require the user to know the exposure before starting. The panel is the semantic layer; retrieval and counting are the reproducible layer.

### Step 4. Deduplicate and classify evidence

Use DOI, PMID, and normalized title as preferred deduplication keys. Classify original studies, systematic reviews, meta-analyses, protocols, commentaries, and other non-empirical records separately.

### Step 5. Build the evidence map

Normalize records into Exposure–Outcome edges. Keep publication count, original empirical study count, independent dataset count, review count, result direction, and latest publication year separate. Do not count a review and its included primary studies as independent replications.

### Step 6. Generate research candidates

Candidates must use one of the following four gap categories.

1. Association Gap
2. Population Gap
3. Outcome Gap
4. Mechanistic Gap

Routine statistical extensions can support design or robustness, but they do not form a fifth novelty category.

### Step 7. Run peer review

Every serious candidate receives a critical simulated peer review covering reverse causation, residual confounding, selection bias, measurement error, outcome validity, sample size, event count, multiple testing, overfitting, and design-to-inference fit.

## Local helper commands

### Validate a configuration

```bash
python scripts/epi_engine.py validate examples/run.json
```

### Run a one-time analysis

```bash
python scripts/epi_engine.py run examples/run.json outputs/run-001
```

### Query PubMed

```bash
python scripts/epi_engine.py pubmed \
  "dietary sodium AND hypertension" \
  outputs/pubmed.json \
  --start-date 2016-12-17 \
  --end-date 2026-12-17 \
  --retmax 100
```

This command uses NCBI E-utilities to retrieve a bounded PubMed set. It does not provide Web of Science or citation relationships. For frequent use, follow NCBI rate limits and consider the API key and email options.

### Generate a generic exposure–outcome evidence report

In generic modes the Agent/user supplies the discovery panel or candidate ideas; the runner performs reproducible retrieval, evidence-edge verification, candidate screening, and report export.

```bash
python scripts/run_full_analysis.py \
  --mode exposure-outcome \
  --exposure "dietary sodium" \
  --outcome "hypertension" \
  --query '(("dietary sodium"[Title/Abstract] OR "sodium intake"[Title/Abstract] OR "salt intake"[Title/Abstract]) AND (hypertension[Title/Abstract] OR "high blood pressure"[Title/Abstract]))' \
  --start-date 2016-12-17 \
  --end-date 2026-12-17 \
  --retmax 100 \
  --output-dir outputs/sodium-hypertension
```

If `--query` is omitted, the runner builds a direct query from the concepts and their synonyms. Without `--candidates`, it creates a conservative Association lead only when no evidence edge is retrieved; if an edge exists, it does not invent candidate ideas and the report states that candidate design is still required.

### Outcome-only exposure discovery

First have the Agent build an exposure panel from recent reviews, umbrella reviews, and preliminary searches; then run:

```bash
python scripts/run_full_analysis.py \
  --mode outcome-only \
  --outcome "hypertension" \
  --exposure-panel panels/hypertension.json \
  --start-date 2016-12-17 \
  --end-date 2026-12-17 \
  --retmax 100 \
  --output-dir outputs/hypertension-panel
```

The panel JSON shape, candidate metadata, automatic-lead rules, and limitations are documented in `references/runner-modes.md`. Exposure-only mode uses `--outcome-panel` with the same schema. `demo-*` modes are format demonstrations with pre-specified candidates; do not use them for real research questions.

## Output files

| File | Purpose |
|---|---|
| `run_manifest.json` | Execution date, search window, source status, and counts |
| `publications.jsonl` | One normalized publication per line |
| `publications.csv` | Spreadsheet-friendly publication table |
| `evidence_map.csv` | Normalized Exposure–Outcome edges |
| `review_links.csv` | Review to primary-study links |
| `candidate_ideas.csv` | Recommended and rejected candidates (also `.json`/`.jsonl`) |
| `search_log.csv` | Queries, sources, dates, counts, pagination, and retry info |
| `discovery_panel.csv` | Panel modes only: evidence and candidate status per concept |
| `report.md` | Decision-oriented Markdown report |
| `run_config.json` / `retrieved_records.json` | Run settings and annotated retrieved records |

Claim Excel export only after an `.xlsx` file has actually been created and checked. Use CSV when workbook tooling is unavailable.

## Interpreting the results

### “No direct study identified”

This means that no direct study was identified in the searched sources and time window. It does not prove that no relevant study exists anywhere. An automatically generated `AUTO-###` lead means only that the bounded retrieval returned no evidence edge for the pair; it is not a proven research gap.

### Population Gap

A Population Gap can be a valid research direction. Explain whether the population is genuinely underrepresented, whether the dataset is independent, whether measurements and outcomes add value, and whether the study improves transportability or external validity.

### New dataset

A new dataset alone is not sufficient novelty. Check source population, recruitment, exposure measurement, follow-up, outcome ascertainment, and independence from earlier cohorts.

### Conflicting evidence

Conflicting findings can create a research opportunity. Examine differences in population, measurement, outcome definitions, follow-up, adjustment sets, study design, and bias.

## Common situations

### Web of Science is unavailable

Continue with accessible sources and disclose that Web of Science was not searched. Do not substitute another source and label it Web of Science.

### Only abstracts are available

Abstract-level evidence is allowed when labeled as `abstract only`. Do not treat unreported analysis details as full-text confirmed.

### No candidate passes

Report that no candidate passed and preserve the reasons. Do not add weak ideas to meet a quota.

## GitHub release checklist

```bash
python -m unittest discover -s tests -v
python scripts/validate_skill.py .
```

Remove temporary run outputs and all credentials before committing. Never commit API keys, institutional cookies, access tokens, or private datasets.

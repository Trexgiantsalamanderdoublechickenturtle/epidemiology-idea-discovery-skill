# End-to-end workflow

## Phase 0 — Intake and validation

1. Identify one primary Exposure and/or one primary Outcome.
2. If neither is present, ask for at least one before formal searching.
3. If more than one exposure or outcome is supplied, ask the user to select one primary concept in each applicable field. Do not proceed with a multi-exposure/multi-outcome matrix as the primary search design.
4. Capture optional design, statistical methods, dataset(s), available modules, research focus, and search window.
5. Default search window is the most recent 10 years. Calculate exact start/end dates at execution and report them.
6. Research focus steers candidate generation, not the scope of evidence needed to verify novelty.
7. If the user supplies only an Outcome or only an Exposure, prepare a discovery panel of concepts to screen before formal searching: exposure concepts for outcome-only, or outcome concepts for exposure-only. Record each concept's terms, rationale, and any candidate metadata. The panel is the semantic layer; the runner screens it reproducibly. Do not ask the user to supply the missing exposure as a precondition for starting.

## Phase 1 — Search planning

Prepare concept blocks for the selected exposure and/or outcome:
- canonical term;
- synonyms and spelling variants;
- abbreviations;
- controlled vocabulary (e.g., MeSH where applicable);
- common operationalizations and measurement terms;
- relevant disease or exposure umbrella terms.

For both Exposure and Outcome supplied, build:
A. direct association query (Exposure AND Outcome);
B. exposure-centered query (Exposure AND epidemiological outcomes / broad outcome terms);
C. outcome-centered query (Outcome AND epidemiological exposures / risk factors).

For Exposure-only, prioritize A/B. For Outcome-only, prioritize A/C. Avoid indiscriminate unrelated searching.

Do not assume a single query captures all papers. Use staged queries and record each query string.

## Phase 2 — Search and record management

1. Search PubMed and Web of Science if available.
2. Search from the selected start date through the execution date.
3. Include original research, systematic reviews, and meta-analyses by default.
4. Retain protocols and non-empirical records in separately labeled categories when relevant.
5. Export available metadata: title, authors, year, journal, abstract, PMID, DOI, database accession number, publication type, URL, keywords, cited references/citation counts if available.
6. Deduplicate primarily by DOI, then PMID, then normalized title + year. Keep source provenance for duplicates.
7. Record search date, database, exact query, filters, result count, export date, and any errors.
8. Never silently drop records due to incomplete metadata. Place them in an exception list.

## Phase 3 — Citation tracking

For relevant seed papers:
- Backward tracking: inspect cited references.
- Forward tracking: identify later papers citing the seed paper.
- Apply the selected date window to the main database search, but allow citation tracking to discover earlier or later papers when they are relevant. Mark each citation-derived record and its relation to the seed.
- Screen citation-derived records using the same relevance rules as database-search records.

### Stopping rules

Citation tracking is bounded, not unlimited:
1. Start with high-relevance seed papers: key original studies, recent reviews/meta-analyses, and landmark studies.
2. Track references and citing papers for each seed.
3. Add newly found relevant papers to the seed pool only when they materially expand the evidence map or reveal a new evidence strand.
4. Stop expanding a branch when a complete available citation pass yields no new high-relevance study, or when successive passes yield only duplicates/low-relevance records.
5. If a source imposes a result cap or access limitation, report it.
6. Record how many rounds/passes were completed and why tracking stopped.
7. Do not describe the evidence as saturated unless the stopping criteria were actually met. Prefer “citation tracking stopped after X passes because…” to unsupported “literature saturation.”

## Phase 4 — Relevance screening

Classify each record:
- Direct empirical study of target association;
- Related empirical study (nearby exposure/outcome);
- Review/systematic review/meta-analysis;
- Protocol;
- Commentary/editorial/letter;
- Irrelevant.

For empirical studies, confirm that the exposure and outcome were analyzed, not merely mentioned in background/discussion. Record evidence location (abstract/full text/table/figure) if known.

## Phase 5 — Full-text strategy

Use a tiered approach:
- Tier 1: full text for the most relevant studies, studies using the user's specified dataset/design, conflicting or influential findings, and key reviews/meta-analyses.
- Tier 2: abstracts and metadata for the broader evidence base.
- Tier 3: title-only records remain provisional and cannot support firm conclusions.

Do not bypass paywalls or access controls. Use legitimately available full text, institutional access, open-access repositories, or user-provided files. If full text is unavailable, label the extraction as abstract-level.

## Phase 6 — Extraction and normalization

Use `literature-schema.md`. Extract at study level, preserving both original wording and normalized concepts. Record confidence and evidence source for important fields.

Normalize concepts carefully:
- Synonyms and spelling variants map to a canonical concept.
- Different measurement instruments or operational definitions remain distinguishable.
- Parent/child concepts are linked, not collapsed.
- Composite outcomes are not equated with individual components.
- A broad exposure class is not assumed identical to a specific exposure.

## Phase 7 — Evidence mapping

Create queries/views that answer:
- What outcomes have been studied for the exposure?
- What exposures have been studied for the outcome?
- How many papers and independent datasets/cohorts support each edge?
- What populations have been studied?
- What designs and methods have been used?
- Are findings consistent, mixed, null, or context-dependent?
- What are the latest studies?
- Are reviews/meta-analyses consistent with primary evidence?

Do not sum review-level and primary-study evidence as independent studies.

## Phase 8 — Candidate generation

Generate candidate questions across the four gap categories:
1. Association Gap
2. Population Gap
3. Outcome Gap
4. Mechanistic Gap

Generate broadly within the user's topic and research focus, but do not generate implausible combinations solely by Cartesian product. Each candidate must have a scientific rationale and a plausible route to testing.

## Phase 9 — Candidate verification

For each candidate:
1. Search for direct studies using normalized terms and synonyms.
2. Search for near-equivalent exposure and outcome definitions.
3. Check reviews/meta-analyses and their included primary studies.
4. Check the latest papers.
5. Use citation tracking where available.
6. Classify evidence as sufficiently studied, partially studied, no direct study found but related evidence exists, or no direct/relevant study found in the search.
7. Record the actual search coverage and uncertainty.

## Phase 10 — Feasibility and review

Assess:
- variable availability and measurement;
- population and sample size;
- event count;
- follow-up;
- outcome ascertainment;
- confounding and covariate availability;
- selection, reverse causation, measurement error, missingness;
- design and statistical model suitability;
- independence from prior datasets;
- likely contribution.

Run simulated peer review using `idea-evaluation.md`.

## Phase 11 — Ranking and reporting

- Rank candidates using separate dimensions, not one aggregate pseudo-score.
- Default to showing up to 10 strongest candidates.
- If fewer than 10 pass, show fewer.
- Retain a list of rejected/deprioritized candidates and reasons.
- Generate report and structured files according to `output-spec.md`.

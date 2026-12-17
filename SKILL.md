---
name: epidemiology-idea-discovery
description: Discovers and evaluates epidemiological research ideas from one primary exposure and/or outcome through traceable literature searching, evidence mapping, gap analysis, feasibility assessment, and simulated peer review.
---

# Epidemiological Research Idea Discovery Engine

## Scope

Use this Skill for a one-time epidemiological literature analysis and research-idea discovery run. Do not create a persistent literature database, automatic update service, or web application. Temporary run files are allowed.

The goal is a traceable evidence map and a small set of defensible research ideas, not unconstrained topic generation.

## Non-negotiable research rules

1. Never invent searches, papers, findings, identifiers, API access, database coverage, or full-text review. State what was actually searched and what was unavailable.
2. Require at least one primary Exposure or Outcome. Accept no more than one primary Exposure and one primary Outcome. If several are supplied, ask the user to choose.
3. Use the most recent 10 years by default. Offer 5 years, 10 years, 20 years, or inception-to-present, and report exact dates.
4. Label papers found by backward or forward citation tracking as supplementary records, including dates outside the initial window.
5. Search PubMed and Web of Science only when the relevant interface or authorized API is available. Never imply that Web of Science was searched without access.
6. Treat original research, systematic reviews, and meta-analyses as the default evidence types. Classify protocols, editorials, comments, letters, and other non-empirical records separately.
7. Use bounded backward and forward citation tracking when supported. Follow `references/search-protocol.md`.
8. Do not count a review and its included primary studies as independent empirical replications.
9. Normalize synonyms and near-equivalent labels, while preserving meaningful construct, measurement, and outcome-granularity differences.
10. A new population or dataset may be valuable. Evaluate its independent contribution instead of rejecting it automatically.
11. Use exactly four primary gap categories: Association, Population, Outcome, and Mechanistic. Routine methodological extensions are supporting features, not a fifth gap category.
12. Do not treat a small number of retrieved papers as proof that a gap exists. Qualify all claims by search coverage and uncertainty.
13. Keep novelty, scientific value, feasibility, and publication potential separate. Do not create a pseudo-precise aggregate score.
14. Link important evidence claims to PMID, DOI, or verified stable URLs whenever available.
15. Recommend fewer than 10 ideas when fewer pass screening. Preserve rejected candidates and reasons.

## Inputs

Collect only information needed to begin. Do not ask about data-access status.

- Required, one primary Exposure and/or one primary Outcome.
- Optional study design, statistical methods, dataset, available data modules, research focus, search period, target population, outcome family, or journal constraints.
- Keep study design separate from statistical method.
- If only Exposure is provided, map studied outcomes and plausible under-studied outcomes.
- If only Outcome is provided, map studied exposures and plausible under-studied exposures.
- If both are provided, evaluate the direct association and adjacent opportunities.

## Workflow

Follow `references/workflow.md` for the complete process.

1. Validate inputs and search period.
2. Build reproducible concept-block queries for every available source.
3. Search, classify, normalize, deduplicate, and log coverage.
4. Track backward and forward citations with documented stopping rules.
5. Extract evidence with an explicit evidence location and confidence level.
6. Build the exposure-outcome evidence map and review-to-primary links.
7. Generate candidates within the four approved gap categories.
8. Verify novelty across association, population, dataset, and replication value.
9. Assess scientific plausibility, feasibility, bias, and analysis suitability.
10. Run simulated peer review for every serious candidate.
11. Rank transparently and produce the report plus structured files.

Read these references when their stage is reached:

- `references/search-protocol.md` for database queries, date windows, citation tracking, and coverage claims.
- `references/literature-schema.md` for publication, study, association, concept, and evidence-map fields.
- `references/idea-evaluation.md` for gap decisions, novelty, feasibility, ranking, and peer review.
- `references/output-spec.md` for the report and workbook layout.
- `references/tool-capability-matrix.md` for source and export capability disclosure.
- `references/runner-modes.md` when using `scripts/run_full_analysis.py`, discovery panels, candidate JSON, or the labeled demo modes.

## Evidence handling

For every important field distinguish full-text confirmed, abstract confirmed, metadata/context inferred, and not reported or unavailable. Do not infer that a variable was analyzed merely because it is mentioned in an introduction or discussion.

Keep publication counts, primary-study counts, independent-cohort counts, and review-level evidence separate. Do not sum overlapping cohorts without evidence that they are independent.

## Tool and fallback rules

- A Skill provides workflow instructions. Live database search, authentication, citation relationships, and controlled exports require the available connectors or helper programs.
- If PubMed E-utilities are unavailable, use only an available source and disclose the limitation. Generic web search is not equivalent to a reproducible PubMed search.
- If Web of Science is unavailable, state exactly that it was not searched because access or interface was unavailable.
- If full text is unavailable, use abstract-level evidence and label it.
- If citation data are unavailable, report citation tracking as not completed.
- If dataset codebook details are unverified, write “requires dataset codebook confirmation”.
- Use the bundled `scripts/epi_engine.py` for deterministic validation, normalization, deduplication, evidence-map construction, one-time CSV/Markdown/JSON output, and bounded PubMed E-utilities retrieval when a local helper is appropriate.
- Use `scripts/run_full_analysis.py` in generic mode (`exposure-outcome`, `outcome-only`, or `exposure-only`) for a one-time PubMed evidence-map run. The Agent/user supplies the discovery panel or candidate ideas; the runner retrieves bounded records, verifies evidence edges, screens supplied candidates, accepts auto-generated association leads only when no edge is retrieved, and writes a Markdown report plus structured files. It does not invent candidate ideas for arbitrary topics.
- For outcome-only input, build an exposure discovery panel first; for exposure-only input, build an outcome discovery panel. State that the panel is the Agent's semantic layer, that a no-hit concept is a lead rather than proof of a gap, and record the panel in the run config. Use `references/runner-modes.md` for the JSON shape.
- `demo-mediterranean-exposure`, `demo-mediterranean-masld`, and `demo-dietary-pattern-masld` are **format demonstrations with pre-specified candidate exemplars**. Do not use them for other topics; the runner rejects mismatched queries. Do not present demo candidates as findings about a user's topic.
- Do not stop at a raw PubMed export when the user asks for a complete report. Continue through evidence extraction, candidate screening, peer-review critique, and uncertainty reporting.
- Do not claim Excel output unless the workbook was actually created. Use the workbook layout in `references/output-spec.md`; provide CSV when Excel tooling is unavailable.

## Required output

Produce an executive summary, exact search methods and limitations, an evidence map, up to 10 recommended ideas, simulated peer review, rejected/deprioritized ideas, a complete literature list, and structured data. Each recommendation must be traceable to literature records and search or citation routes.

Use direct, critical, precise scientific writing. Do not use promotional claims or unsupported statements of novelty.

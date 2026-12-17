# Codex handoff: Epidemiological Research Idea Discovery Skill

## Status at v0.2.0

This document remains the product-decision baseline. v0.2 adds generic `exposure-outcome`, `outcome-only`, and `exposure-only` runner modes with Agent/user-supplied discovery panels, retry/backoff for PubMed, explicit search windows, offline end-to-end tests, CI, a lightweight validator, and an MIT license. The three historical mode names are now `demo-*` demonstrations with pre-specified candidates and fixed-topic guards. Outcome-only/exposure-only discovery still depends on an Agent/user-built panel; the deterministic runner does not invent a complete exposure or outcome concept list from a disease name alone.

## What this package is

This package defines the product behavior and research workflow for a ChatGPT Skill. It is not yet a complete executable literature-search application. The first task is to implement and test the Skill package and identify the minimum external capabilities required.

Read in this order:
1. `SKILL.md`
2. `references/workflow.md`
3. `references/search-protocol.md`
4. `references/literature-schema.md`
5. `references/idea-evaluation.md`
6. `references/output-spec.md`

## Product decisions already made

- Product: Epidemiological Research Idea Discovery Engine.
- First implementation target: ChatGPT Skill; do not replace it with a web app or desktop app.
- One-time analysis only; no persistent literature database or automatic updates in v1.
- Primary search sources: PubMed and Web of Science, but never claim access if unavailable.
- Default search window: most recent 10 years; options 5, 10, 20 years, or inception-to-present.
- Citation tracking: backward and forward, bounded by documented stopping rules; citation tracking may find papers outside the initial date window and must label them.
- Default evidence types: original research, systematic reviews, meta-analyses. Classify protocols and commentary separately.
- At least one primary topic input is required: one Exposure and/or one Outcome. Do not accept multiple primary exposures or multiple primary outcomes in a single run.
- Optional inputs: study design, statistical methods, available dataset(s), available data modules, research focus.
- Do not ask for data-access status.
- Four Research Gap categories only: Association, Population, Outcome, Mechanistic. Methodological Gap is not a default innovation category.
- Different variable naming is not novelty. New population or dataset can be a valid idea if it adds value.
- Conflicting evidence is a potentially important research opportunity.
- Run simulated peer review automatically for serious candidates.
- Generate candidates broadly, then screen. Show up to 10 strongest; do not force 10.
- Preserve rejected candidates and reasons.
- Output report plus complete literature list and structured data, preferably Excel.
- Keep novelty, scientific value, feasibility, and publication potential separate.
- No pseudo-precise aggregate score.

## Implementation tasks

### Task A — Validate Skill packaging
- Confirm the target ChatGPT Skills format and required frontmatter/schema for the current environment.
- Keep the main `SKILL.md` concise enough for reliable instruction loading; use reference files for detailed protocols.
- Do not silently remove product decisions when shortening.
- Check that all referenced files exist and paths are correct.
- Produce a ready-to-upload Skill folder or archive.

### Task B — Map tool capabilities
Inspect the actual available ChatGPT tools/connectors in the target environment. Determine whether the Skill can:
- search PubMed;
- query PubMed E-utilities;
- search Web of Science;
- retrieve citation relationships;
- access open full text;
- create Excel/CSV/Markdown files.

Do not assume a connector exists. Report which capabilities are available, unavailable, or require user credentials/subscription.

### Task C — Minimal integration design
If external APIs are required, propose the smallest robust integration:
- PubMed E-utilities for PubMed metadata and abstracts;
- Web of Science API only with authorized subscription/API access;
- optional open-access full-text sources where legally accessible;
- structured JSON/CSV intermediate records;
- LLM calls only for tasks that require semantic interpretation.

Do not build a persistent database in v1. Temporary files for one run are acceptable.

### Task D — Cost control
- Deduplicate and normalize metadata before LLM processing.
- Batch abstracts/full texts where possible.
- Use full text selectively for high-relevance papers.
- Keep source snippets and evidence locations so extraction can be checked.
- Do not send the same paper repeatedly to the model.
- Report approximate record counts and processing limitations.
- Never sacrifice accuracy by silently dropping records to reduce token use.

### Task E — Testing
Create test cases for:
1. Exposure-only input.
2. Outcome-only input.
3. Exposure + Outcome input.
4. Missing topic input.
5. Multiple exposures or outcomes supplied (should ask user to choose one).
6. Same association under different variable labels (must not be falsely novel).
7. New population replication (may be a valid Population Gap).
8. New dataset with overlapping population (dataset novelty must be qualified).
9. Conflicting results across studies.
10. Review/meta-analysis plus included primary studies (avoid double counting).
11. Abstract-only evidence.
12. Web of Science unavailable.
13. No candidate passes screening.

### Task F — Deliverables
Return:
- a validated Skill folder/archive;
- a list of actual supported tools and access prerequisites;
- any minimal helper code needed by the Skill;
- test results;
- known limitations and unresolved questions.

## Important guardrails

- Do not start implementing a web interface unless separately requested.
- Do not create a long-lived literature database in v1.
- Do not add a multi-exposure/multi-outcome input matrix.
- Do not add data-access-status questions.
- Do not reintroduce Methodological Gap as a default novelty category.
- Do not promise exhaustive worldwide literature coverage.
- Do not invent API credentials, access, search results, identifiers, or paper contents.

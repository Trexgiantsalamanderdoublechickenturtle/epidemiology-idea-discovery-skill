# Output specification

## 1. Main report (Markdown; PDF optional)

Recommended structure:

1. Title and execution date
2. Executive summary
3. User inputs and assumptions
4. Search methods
   - databases actually searched;
   - exact date window;
   - query strings;
   - result counts;
   - deduplication;
   - citation tracking and stopping reason;
   - full-text access level;
   - limitations.
5. Literature landscape
   - study types;
   - populations;
   - datasets;
   - designs and methods;
   - publication trends;
   - evidence consistency.
6. Exposure-outcome evidence map
7. Recommended research ideas (up to 10)
8. Simulated peer review for each recommended idea
9. Deprioritized/rejected candidates and reasons
10. Overall limitations and human verification checklist
11. References

## 2. Excel workbook

Create `literature_database.xlsx` with the following sheets:

### `Publications`
Publication-level fields from `literature-schema.md`.

### `Studies`
Study-level fields.

### `Associations`
Association-level exposure-outcome records.

### `Concept_Dictionary`
Canonical concepts, synonyms, hierarchy, related concepts, mapping confidence.

### `Evidence_Map`
One row per normalized exposure-outcome edge, with counts and evidence summaries.

### `Review_Links`
Links between systematic reviews/meta-analyses and included primary studies, where available.

### `Search_Log`
Database, exact query, date, date window, result count, export status, errors, notes.

### `Citation_Tracking`
Seed paper, backward/forward direction, source, pass number, screened/added counts, stop reason.

### `Candidate_Ideas`
All serious candidate ideas, category, gap status, novelty, plausibility, feasibility, priority, verdict.

### `Rejected_Ideas`
Deprioritized candidates and explicit reasons.

## 3. CSV alternatives

If Excel generation is unavailable, provide separate CSV files for major tables. Keep UTF-8 encoding and stable IDs to link tables.

For outcome-only/exposure-only runs, also provide `discovery_panel.csv`/`.json` with one row per screened concept: broad/incidence counts, retrieved records, empirical/review counts, evidence status, candidate ID, and candidate status. Automatic leads (`AUTO-###`) must be labeled as automatically generated from absence of a bounded-retrieval edge, not as developed ideas.

Generic runs write `report.md`. The historical `demo-*` semantic runs also write `qualified_report.md`; the demo report must carry a DEMO MODE WARNING and must not be presented as a finding about an arbitrary query.

## 4. Traceability

Every recommendation should be traceable to:
- publication record(s);
- association record(s);
- evidence-map edge(s);
- search query or citation-tracking discovery route.

Include PMID and DOI wherever available. Use stable URLs only when verified.

## 5. File integrity

Do not claim an export exists unless it was successfully created. If the environment cannot create files, provide the structured content in a suitable alternative and state the limitation.

## 6. Concision

Keep the main report decision-oriented. Put exhaustive publication-level detail in the workbook rather than reproducing hundreds of citations in the narrative.

# Search protocol

## Databases

### PubMed
Use PubMed and, where available, NCBI E-utilities for reproducible retrieval. Record the exact query, date, result count, pagination status, and fields retrieved. Use MeSH terms and title/abstract terms where appropriate. Do not assume PubMed covers all journals or all disciplines.

### Web of Science
Use Web of Science Core Collection when the user or execution environment has authorized access and a supported API/interface. Record collection/index coverage if known, exact query, date range, result count, export limits, and access limitations. API access and coverage depend on subscription and institutional permissions.

If Web of Science is not accessible, explicitly state “Web of Science was not searched because access/interface was unavailable.” Do not substitute Google Scholar or another source and label it Web of Science.

Record whether the retrieval was count-only or record-level, the `retmax` bound, and the pagination state. The bundled helper stores the first bounded N results and does not implement full pagination; the skill must not describe that as an exhaustive search. Transient network failures may be retried; persistent failures must be reported or stop the run rather than silently producing a partial evidence map.

## Date windows

The default is the most recent 10 years, inclusive of the execution date. User-selectable options:
- 5 years;
- 10 years (default);
- 20 years;
- inception-to-present.

Report exact dates, e.g. “2016-12-17 to 2026-12-17” rather than only “last 10 years.” When a runner accepts explicit dates, those dates govern retrieval and must be written to the manifest/report even if `search_period` is a different label. Do not silently substitute “today minus N years.”

Citation tracking may identify papers outside the date range. Mark provenance as backward citation / forward citation and explain that these were supplementary discoveries.

## Query construction

Use concept blocks, not only exact phrases. A typical query may combine:
- canonical term;
- synonyms and abbreviations;
- MeSH / controlled vocabulary;
- relevant spelling variants;
- exposure/outcome operationalization terms.

Do not use an excessively broad query that retrieves an unmanageable universe without staged screening. Start with direct association and expand to exposure-centered/outcome-centered searches as needed.

Record all query versions, including refinements. State why any query was narrowed.

## Evidence-type handling

Default inclusion:
- original observational studies;
- randomized trials where relevant;
- systematic reviews;
- meta-analyses.

Separately label:
- protocols;
- editorials;
- commentaries;
- letters;
- conference abstracts;
- case reports/series when not relevant to the question.

Do not treat protocols as evidence of an observed association.

## Citation tracking

Perform backward and forward citation tracking for selected high-relevance seed papers where supported. Record:
- seed paper DOI/PMID;
- direction (backward/forward);
- source used;
- date checked;
- number screened and added;
- limitations.

A citation graph is not a substitute for database searching. Citation tracking may be incomplete due to source coverage and access restrictions.

## Search reporting template

Include:
- execution date;
- selected date window and exact dates;
- databases searched and database versions/collections if known;
- full query strings;
- search result counts;
- deduplication method and counts;
- evidence-type inclusion rules;
- citation tracking rounds and stopping reason;
- full-text access approach;
- records excluded and main reasons;
- unavailable sources and known limitations.

## Coverage and claims

Use cautious formulations:
- “No direct study was identified in the searched sources and date window.”
- “The evidence appears sparse based on the records retrieved.”
- “The search did not establish that no study exists.”

Avoid:
- “This has never been studied” unless exhaustive evidence supports that unusually strong claim.
- “All published literature was searched” unless the search scope genuinely supports it.
- claiming a full-text review where only abstracts were available.

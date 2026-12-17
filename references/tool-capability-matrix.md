# Tool capability matrix

This file records how the Skill must describe external capabilities. It does not grant access to any source.

| Capability | Directly available from instructions alone | Minimum integration | Required disclosure |
|---|---|---|---|
| PubMed concept search | No | NCBI E-utilities or an authorized PubMed connector | Query, date, result count, pagination, fields, errors |
| PubMed abstracts and metadata | No | EFetch or connector | Retrieval status and missing fields |
| Web of Science search | No | Clarivate API or authorized institutional interface | Collection, subscription/access status, query, count, limits |
| Backward citation tracking | No | Source exposing references or full text | Seed, direction, source, date, screened and added counts |
| Forward citation tracking | No | WoS, OpenAlex, or another citation source | Coverage and stopping rule |
| Open full text | No | PMC, Europe PMC, Unpaywall, or lawful institutional access | Full-text status and license/access limitation |
| Markdown, JSON, CSV | Usually | Local file tool or helper script | Exact output path and record counts |
| Excel XLSX | Environment-dependent | Spreadsheet artifact tool or a tested XLSX exporter | Confirm file exists before claiming export |

## Source status values

Use `searched`, `available_not_searched`, `unavailable`, `authorization_required`, or `error`. Never convert `unavailable` into an implied negative finding.

## One-time run rule

Use a temporary run directory. Store a manifest, search log, normalized records, and exports for the current run only. Do not create a persistent database or automatic refresh job.

# Literature and evidence data schema

Preserve one record per publication and, where possible, a linked record per analyzed exposure-outcome association. A paper may contribute multiple association records.

## A. Publication-level fields

| Field | Description |
|---|---|
| record_id | Internal stable identifier |
| title | Exact title |
| authors | Author list as available |
| year | Publication year |
| journal | Journal title |
| doi | DOI |
| pmid | PubMed ID |
| wos_id | Web of Science accession number |
| url | Stable article or database URL |
| source_database | PubMed, Web of Science, citation tracking, other |
| discovery_route | Database query, backward citation, forward citation, user-provided |
| publication_type | Original study, systematic review, meta-analysis, protocol, commentary, etc. |
| abstract | Abstract text, if available |
| full_text_status | Full text reviewed, abstract only, metadata only, unavailable |
| extraction_date | Date of extraction |
| relevance_class | Direct, related, review, protocol, non-empirical, irrelevant |
| duplicate_group_id | Shared identifier for duplicate records |
| notes | Caveats |

## B. Study-level fields

| Field | Description |
|---|---|
| study_id | Internal study identifier |
| record_id | Linked publication |
| cohort_or_dataset | Dataset/cohort name |
| country_region | Study location |
| population | Target population and eligibility |
| sample_size | Total sample size |
| event_count | Number of outcome events, if reported |
| age_sex | Age and sex characteristics |
| study_design | Cohort, case-control, cross-sectional, RCT, etc. |
| baseline_years | Recruitment/baseline period |
| follow_up | Follow-up duration |
| inclusion_exclusion | Key criteria |
| data_source | EHR, survey, registry, biobank, trial, etc. |
| risk_of_bias_notes | Reported or apparent limitations |

## C. Association-level fields

| Field | Description |
|---|---|
| association_id | Internal association identifier |
| study_id | Linked study |
| exposure_original | Exact source wording |
| exposure_canonical | Normalized exposure concept |
| exposure_parent | Broader concept, if applicable |
| exposure_measure | Instrument, assay, questionnaire, coding, units |
| exposure_definition | Operational definition/categories/cut points |
| outcome_original | Exact source wording |
| outcome_canonical | Normalized outcome concept |
| outcome_parent | Broader disease/outcome family |
| outcome_definition | Diagnostic criteria, code set, adjudication |
| population_subgroup | Subgroup analyzed |
| estimate_type | HR, RR, OR, beta, mean difference, etc. |
| estimate | Numeric estimate, if reported |
| confidence_interval | Lower and upper CI, if reported |
| p_value | Exact or threshold p-value, if reported |
| direction | Positive, inverse, null, mixed, unclear |
| result_summary | Faithful concise result |
| adjustment_set | Main adjusted covariates |
| statistical_method | Cox, logistic, competing risk, PS weighting, etc. |
| sensitivity_analyses | Main robustness analyses |
| mediator | Mediator tested, if any |
| subgroup_analysis | Effect modification/subgroup results |
| limitations | Study limitations |
| evidence_location | Abstract, methods, results, table/figure, full text |
| extraction_confidence | High, moderate, low |
| extraction_status | Confirmed, abstract-confirmed, inferred, not reported |
| extractor_notes | Uncertainty and comments |

## D. Review-to-primary-study links

For systematic reviews and meta-analyses, preserve:
- review_record_id;
- included_primary_record_id;
- whether the primary study was actually included;
- pooled estimate and heterogeneity if reported;
- review search date and inclusion criteria if available.

Never add a review and its included primary studies as independent replications in the same count. Report publication counts, primary-study counts, and independent-cohort counts separately where possible.

## E. Concept normalization

Maintain a concept dictionary with:
- canonical_concept;
- preferred label;
- synonyms;
- broader/narrower concepts;
- related-but-distinct concepts;
- measurement-specific variants;
- mapping rationale;
- confidence;
- manual/AI review status.

Rules:
1. Normalize true synonyms and spelling/abbreviation variants.
2. Preserve operational differences (e.g., self-reported activity vs accelerometer-measured activity).
3. Preserve construct differences (e.g., BMI vs body-fat percentage).
4. Preserve outcome granularity (e.g., MACE composite vs myocardial infarction).
5. Link parent-child concepts without merging them.
6. Flag ambiguous mappings for human review.

## F. Evidence-edge summary

For each canonical exposure → canonical outcome edge, summarize:
- number of relevant publications;
- number of original empirical studies;
- number of independent datasets/cohorts;
- number of distinct populations;
- total sample size if safely aggregable;
- number of studies with positive/inverse/null/mixed findings;
- study designs;
- latest publication year;
- review/meta-analysis coverage;
- key limitations;
- confidence in evidence map.

Do not sum sample sizes across overlapping cohorts without checking overlap. If overlap is unknown, label totals as non-deduplicated or unavailable.

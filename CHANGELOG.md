# Changelog

## v0.2.0 — 2026-12-17

### Added

- Generic `exposure-outcome`, `outcome-only`, and `exposure-only` modes in `scripts/run_full_analysis.py`.
- Outcome-only/exposure-only discovery panels with a documented JSON schema (`references/runner-modes.md`).
- Generic evidence-map report with discovery-panel table, candidate details, and a clear distinction between "no candidates supplied" and "no candidate passed".
- Deterministic auto-generated `AUTO-###` Association leads only when the bounded retrieval returns no evidence edge for a concept pair.
- PubMed retry/backoff for transient network failures and explicit pagination/retry metadata in search logs.
- Explicit search windows in configs (`search_window_start`/`search_window_end`) so reports and manifests do not silently recompute "today minus N years".
- Offline tests for generic modes, panels, candidate files, date windows, and retry behavior.
- `scripts/validate_skill.py`, GitHub Actions CI, `LICENSE` (MIT), and this changelog.

### Changed

- The old generic-sounding modes were renamed to `demo-mediterranean-exposure`, `demo-mediterranean-masld`, and `demo-dietary-pattern-masld`. They are format demonstrations with pre-specified candidates; the CLI rejects queries that do not match their fixed topic and reports a DEMO MODE WARNING. The old names are accepted as deprecated aliases that emit a warning and enforce the same guards.
- The hard-coded candidate generation in the demo path is no longer presented as a general runner. Generic modes require Agent/user semantic input (discovery panel or candidate JSON) and state that boundary in the report.
- Screening diagnostics now distinguish empirical from review-level evidence edges.

## v0.1.0

- Initial research-prototype release: SKILL.md workflow, reference documents, deterministic `epi_engine.py` helper, PubMed adapter, three fixed-topic semantic demo modes, and 17 offline checks (13 handoff cases plus 4 semantic checks).

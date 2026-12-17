#!/usr/bin/env python3
import contextlib
import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_full_analysis  # noqa: E402
from epi_engine import _request_bytes, date_window  # noqa: E402


def record(pmid, title, publication_type=None, year=2025):
    return {
        "record_id": f"PMID-{pmid}",
        "pmid": str(pmid),
        "title": title,
        "year": year,
        "journal": "Fixture Journal",
        "abstract": title,
        "publication_type": publication_type or ["Journal Article"],
        "full_text_status": "abstract only",
        "source_database": "PubMed",
        "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
    }


def fetch_result(records, query="q"):
    return records, {
        "database": "PubMed",
        "interface": "NCBI E-utilities",
        "query": query,
        "date_window_start": "2020-01-01",
        "date_window_end": "2025-12-31",
        "result_count": len(records),
        "retrieved_count": len(records),
        "retmax": 10,
        "status": "searched",
    }


class GenericPipelineTests(unittest.TestCase):
    def test_exposure_outcome_with_no_records_generates_association_lead(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch("generic_discovery.fetch_pubmed", return_value=fetch_result([])):
                code = run_full_analysis.main([
                    "--mode", "exposure-outcome",
                    "--exposure", "Synthetic exposure",
                    "--outcome", "Synthetic outcome",
                    "--query", '("Synthetic exposure"[Title/Abstract]) AND ("Synthetic outcome"[Title/Abstract])',
                    "--start-date", "2020-01-01",
                    "--end-date", "2025-12-31",
                    "--retmax", "10",
                    "--output-dir", temp,
                ])
            self.assertEqual(code, 0)
            report = (Path(temp) / "report.md").read_text(encoding="utf-8")
            candidates = json.loads((Path(temp) / "candidate_ideas.json").read_text(encoding="utf-8"))
            self.assertIn("AUTO-001", report)
            self.assertEqual(candidates[0]["gap_category"], "Association")
            self.assertNotIn("MED-MASLD", report)
            self.assertIn("Search window: 2020-01-01 to 2025-12-31", report)

    def test_exposure_outcome_with_evidence_and_no_candidates_reports_no_auto_idea(self):
        records = [record("101", "Synthetic exposure and incident synthetic outcome cohort")]
        with tempfile.TemporaryDirectory() as temp:
            with patch("generic_discovery.fetch_pubmed", return_value=fetch_result(records)):
                code = run_full_analysis.main([
                    "--mode", "exposure-outcome",
                    "--exposure", "Synthetic exposure",
                    "--outcome", "Synthetic outcome",
                    "--query", "synthetic query",
                    "--start-date", "2020-01-01",
                    "--end-date", "2025-12-31",
                    "--output-dir", temp,
                ])
            self.assertEqual(code, 0)
            report = (Path(temp) / "report.md").read_text(encoding="utf-8")
            candidates_path = Path(temp) / "candidate_ideas.jsonl"
            candidates = [json.loads(x) for x in candidates_path.read_text(encoding="utf-8").splitlines() if x.strip()]
            self.assertEqual(candidates, [])
            self.assertIn("No candidate ideas were supplied or generated automatically", report)

    def test_outcome_only_panel_marks_evidence_and_generates_only_no_edge_lead(self):
        panel = {
            "outcome_terms": ["Hypertension"],
            "concepts": [
                {
                    "concept": "Alpha exposure",
                    "terms": ["Alpha exposure"],
                    "candidate": {
                        "title": "Alpha exposure in an underrepresented population",
                        "gap_category": "Population",
                        "population": "underrepresented adults",
                    },
                },
                {"concept": "Beta exposure", "terms": ["Beta exposure"]},
                {"concept": "Gamma exposure", "terms": ["Gamma exposure"]},
            ],
        }
        responses = {
            "Alpha exposure": [record("201", "Alpha exposure and hypertension cohort")],
            "Beta exposure": [],
            "Gamma exposure": [record("202", "Gamma exposure and prevalent hypertension")],
        }

        def fake_fetch(query, *args, **kwargs):
            for key, records in responses.items():
                if key in query:
                    return fetch_result(records, query)
            return fetch_result([], query)

        with tempfile.TemporaryDirectory() as temp:
            panel_path = Path(temp) / "panel.json"
            panel_path.write_text(json.dumps(panel), encoding="utf-8-sig")
            with patch("generic_discovery.fetch_pubmed", side_effect=fake_fetch):
                code = run_full_analysis.main([
                    "--mode", "outcome-only",
                    "--outcome", "Hypertension",
                    "--exposure-panel", str(panel_path),
                    "--start-date", "2020-01-01",
                    "--end-date", "2025-12-31",
                    "--retmax", "10",
                    "--output-dir", str(Path(temp) / "out"),
                ])
            self.assertEqual(code, 0)
            out = Path(temp) / "out"
            report = (out / "report.md").read_text(encoding="utf-8")
            self.assertIn("Discovery panel results", report)
            self.assertIn("Alpha exposure", report)
            self.assertIn("Beta exposure", report)
            self.assertIn("Gamma exposure", report)
            self.assertIn("IDEA-001", report)
            self.assertIn("AUTO-002", report)
            self.assertNotIn("MED-MASLD", report)
            panel_rows = json.loads((out / "discovery_panel.json").read_text(encoding="utf-8"))
            by_concept = {row["concept"]: row for row in panel_rows}
            self.assertEqual(by_concept["Alpha exposure"]["empirical_records"], 1)
            self.assertEqual(by_concept["Beta exposure"]["evidence_status"].split(";")[0], "No publications identified in the bounded retrieval")
            self.assertIn("not advanced", by_concept["Gamma exposure"]["candidate_status"])
            config = json.loads((out / "run_config.json").read_text(encoding="utf-8"))
            self.assertEqual(config["search_window_start"], "2020-01-01")
            self.assertEqual(config["search_window_end"], "2025-12-31")
            self.assertEqual(config["mode"], "outcome-only")

    def test_exposure_only_panel_generates_lead_only_for_no_edge_outcome(self):
        panel = {
            "exposure_terms": ["Synthetic exposure"],
            "concepts": [
                {"concept": "Outcome One", "terms": ["Outcome One"]},
                {"concept": "Outcome Two", "terms": ["Outcome Two"]},
            ],
        }
        responses = {
            "Outcome One": [record("401", "Synthetic exposure and Outcome One cohort")],
            "Outcome Two": [],
        }

        def fake_fetch(query, *args, **kwargs):
            for key, records in responses.items():
                if key in query:
                    return fetch_result(records, query)
            return fetch_result([], query)

        with tempfile.TemporaryDirectory() as temp:
            panel_path = Path(temp) / "outcome_panel.json"
            panel_path.write_text(json.dumps(panel), encoding="utf-8")
            with patch("generic_discovery.fetch_pubmed", side_effect=fake_fetch):
                code = run_full_analysis.main([
                    "--mode", "exposure-only",
                    "--exposure", "Synthetic exposure",
                    "--outcome-panel", str(panel_path),
                    "--start-date", "2020-01-01",
                    "--end-date", "2025-12-31",
                    "--output-dir", str(Path(temp) / "out"),
                ])
            self.assertEqual(code, 0)
            out = Path(temp) / "out"
            candidates = json.loads((out / "candidate_ideas.json").read_text(encoding="utf-8"))
            self.assertEqual([c["candidate_id"] for c in candidates], ["AUTO-002"])
            panel_rows = json.loads((out / "discovery_panel.json").read_text(encoding="utf-8"))
            by_concept = {row["concept"]: row for row in panel_rows}
            self.assertEqual(by_concept["Outcome One"]["role"], "outcome")
            self.assertIn("not advanced", by_concept["Outcome One"]["candidate_status"])
            self.assertIn("AUTO-002", by_concept["Outcome Two"]["candidate_status"])

    def test_exposure_outcome_uses_supplied_candidates(self):
        records = [record("501", "Synthetic exposure and synthetic outcome cohort")]
        candidate = {
            "candidate_id": "SUPPLIED-1",
            "title": "Replication in an underrepresented population",
            "gap_category": "Population",
            "population": "underrepresented adults",
            "population_contribution": "external validation",
        }
        with tempfile.TemporaryDirectory() as temp:
            candidate_path = Path(temp) / "candidates.json"
            candidate_path.write_text(json.dumps({"candidates": [candidate]}), encoding="utf-8")
            with patch("generic_discovery.fetch_pubmed", return_value=fetch_result(records)):
                code = run_full_analysis.main([
                    "--mode", "exposure-outcome",
                    "--exposure", "Synthetic exposure",
                    "--outcome", "Synthetic outcome",
                    "--query", "synthetic query",
                    "--candidates", str(candidate_path),
                    "--start-date", "2020-01-01",
                    "--end-date", "2025-12-31",
                    "--output-dir", str(Path(temp) / "out"),
                ])
            self.assertEqual(code, 0)
            candidates = json.loads((Path(temp) / "out" / "candidate_ideas.json").read_text(encoding="utf-8"))
            self.assertEqual([c["candidate_id"] for c in candidates], ["SUPPLIED-1"])
            self.assertEqual(candidates[0]["screen_status"], "recommended")

    def test_outcome_only_requires_panel(self):
        stderr = io.StringIO()
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stderr(stderr):
            code = run_full_analysis.main([
                "--mode", "outcome-only",
                "--outcome", "Hypertension",
                "--start-date", "2020-01-01",
                "--end-date", "2025-12-31",
                "--output-dir", temp,
            ])
        self.assertEqual(code, 2)
        self.assertIn("requires --exposure-panel", stderr.getvalue())

    def test_demo_mode_rejects_unrelated_query(self):
        stderr = io.StringIO()
        with tempfile.TemporaryDirectory() as temp, contextlib.redirect_stderr(stderr):
            code = run_full_analysis.main([
                "--mode", "demo-mediterranean-masld",
                "--query", '("dietary sodium"[Title/Abstract]) AND (hypertension[Title/Abstract])',
                "--outcome", "hypertension",
                "--start-date", "2020-01-01",
                "--end-date", "2025-12-31",
                "--output-dir", temp,
            ])
        self.assertEqual(code, 2)
        self.assertIn("demo-mediterranean-masld requires", stderr.getvalue())

    def test_demo_mode_report_is_marked_as_demo(self):
        records = [record("301", "Mediterranean diet and MASLD: a systematic review", ["Review"])]
        with tempfile.TemporaryDirectory() as temp:
            with patch("run_full_analysis.fetch_pubmed", return_value=fetch_result(records)):
                code = run_full_analysis.main([
                    "--mode", "demo-mediterranean-masld",
                    "--query", '(Mediterranean diet) AND (MASLD)',
                    "--outcome", "MASLD",
                    "--start-date", "2020-01-01",
                    "--end-date", "2025-12-31",
                    "--output-dir", temp,
                ])
            self.assertEqual(code, 0)
            report = (Path(temp) / "qualified_report.md").read_text(encoding="utf-8")
            self.assertIn("DEMO MODE WARNING", report)
            self.assertIn("MED-MASLD-IDEA-01", report)
            self.assertTrue((Path(temp) / "report.md").exists())


class RobustnessTests(unittest.TestCase):
    def test_explicit_date_window_overrides_period(self):
        start, end = date_window({
            "execution_date": "2026-12-17",
            "search_period": 10,
            "search_window_start": "2020-01-01",
            "search_window_end": "2025-12-31",
        })
        self.assertEqual((start, end), ("2020-01-01", "2025-12-31"))

    def test_request_bytes_retries_transient_url_error(self):
        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return b"ok"

        with patch("epi_engine.urllib.request.urlopen", side_effect=[urllib.error.URLError("transient"), FakeResponse()]) as mocked, patch("epi_engine.time.sleep") as sleeper:
            self.assertEqual(_request_bytes("https://example.test", retries=2, backoff=0), b"ok")
            self.assertEqual(mocked.call_count, 2)
            sleeper.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)

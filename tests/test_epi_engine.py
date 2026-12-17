#!/usr/bin/env python3
import json
import tempfile
import unittest
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from epi_engine import (  # noqa: E402
    build_evidence_map,
    build_review_links,
    prepare_records,
    run_analysis,
    screen_candidates,
    validate_topic,
)


class HandoffTestCases(unittest.TestCase):
    def test_01_exposure_only(self):
        self.assertEqual(validate_topic({"exposure": "smoking"}), [])

    def test_02_outcome_only(self):
        self.assertEqual(validate_topic({"outcome": "stroke"}), [])

    def test_03_exposure_and_outcome(self):
        self.assertEqual(validate_topic({"exposure": "smoking", "outcome": "stroke"}), [])

    def test_04_missing_topic(self):
        self.assertTrue(any("missing_topic" in e for e in validate_topic({})))

    def test_05_multiple_topics(self):
        errors = validate_topic({"exposure": ["smoking", "alcohol"], "outcome": ["stroke", "cancer"]})
        self.assertTrue(any("multiple_exposures" in e for e in errors))
        self.assertTrue(any("multiple_outcomes" in e for e in errors))

    def test_06_label_change_is_not_a_new_edge(self):
        config = {
            "exposure": "sodium intake",
            "outcome": "hypertension",
            "concept_dictionary": {"Dietary sodium": ["sodium intake", "salt intake"], "Hypertension": ["high blood pressure"]},
        }
        records, _ = prepare_records(
            [
                {"pmid": "1", "title": "A", "exposure": "salt intake", "outcome": "high blood pressure", "publication_type": "original study"},
                {"pmid": "2", "title": "B", "exposure": "sodium intake", "outcome": "hypertension", "publication_type": "original study"},
            ],
            config,
        )
        edges = build_evidence_map(records)
        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0]["publication_count"], 2)

    def test_07_new_population_can_pass(self):
        config = {"exposure": "x", "outcome": "y"}
        records, _ = prepare_records([{"pmid": "1", "title": "A", "exposure": "x", "outcome": "y"}], config)
        recommended, rejected = screen_candidates(
            [{"candidate_id": "P1", "gap_category": "Population", "exposure": "x", "outcome": "y", "population": "underrepresented population", "population_contribution": "external validation"}],
            build_evidence_map(records),
        )
        self.assertEqual([x["candidate_id"] for x in recommended], ["P1"])
        self.assertEqual(rejected, [])

    def test_08_new_dataset_requires_qualified_contribution(self):
        config = {"exposure": "x", "outcome": "y"}
        records, _ = prepare_records([{"pmid": "1", "title": "A", "exposure": "x", "outcome": "y"}], config)
        recommended, _ = screen_candidates(
            [{"candidate_id": "D1", "gap_category": "Population", "exposure": "x", "outcome": "y", "population": "same source population", "dataset_contribution": "independent measurement and follow-up", "population_contribution": "transportability"}],
            build_evidence_map(records),
        )
        self.assertEqual(len(recommended), 1)

    def test_09_conflicting_results_are_counted(self):
        config = {"exposure": "x", "outcome": "y"}
        records, _ = prepare_records(
            [
                {"pmid": "1", "title": "A", "exposure": "x", "outcome": "y", "direction": "positive"},
                {"pmid": "2", "title": "B", "exposure": "x", "outcome": "y", "direction": "null"},
            ],
            config,
        )
        edge = build_evidence_map(records)[0]
        self.assertEqual(edge["positive_count"], 1)
        self.assertEqual(edge["null_count"], 1)

    def test_10_review_and_primary_are_linked_without_double_counting(self):
        config = {"exposure": "x", "outcome": "y"}
        records, _ = prepare_records(
            [
                {"pmid": "1", "title": "Primary", "exposure": "x", "outcome": "y", "publication_type": "original study"},
                {"pmid": "2", "title": "Review", "exposure": "x", "outcome": "y", "publication_type": "systematic review", "included_pmids": ["1"]},
            ],
            config,
        )
        edge = build_evidence_map(records)[0]
        self.assertEqual(edge["publication_count"], 2)
        self.assertEqual(edge["original_empirical_study_count"], 1)
        self.assertEqual(len(build_review_links(records)), 1)

    def test_11_abstract_only_is_preserved(self):
        config = {"exposure": "x", "outcome": "y"}
        records, _ = prepare_records([{"pmid": "1", "title": "A", "full_text_status": "abstract only"}], config)
        self.assertEqual(records[0]["full_text_status"], "abstract only")

    def test_12_web_of_science_unavailable_is_reported(self):
        config = {"exposure": "x", "source_status": {"Web of Science": "unavailable"}}
        with tempfile.TemporaryDirectory() as temp:
            run_analysis(config, Path(temp))
            report = (Path(temp) / "report.md").read_text(encoding="utf-8")
        self.assertIn("Web of Science status: unavailable", report)

    def test_12b_review_only_edge_is_diagnosed(self):
        config = {"exposure": "x", "outcome": "y"}
        records, _ = prepare_records([
            {"pmid": "1", "title": "A", "exposure": "x", "outcome": "y", "publication_type": "systematic review"}
        ], config)
        edges = build_evidence_map(records)
        recommended, rejected = screen_candidates(
            [{"candidate_id": "R1", "gap_category": "Association", "exposure": "x", "outcome": "y", "novelty_basis": "new"}],
            edges,
        )
        self.assertEqual(recommended, [])
        self.assertEqual(rejected[0]["core_association_empirical_count"], 0)
        self.assertEqual(rejected[0]["core_association_review_count"], 1)
        self.assertIn("review or non-empirical", rejected[0]["screen_reasons"][0])

    def test_13_no_candidate_passes(self):
        config = {
            "exposure": "x",
            "outcome": "y",
            "records": [{"pmid": "1", "title": "A", "exposure": "x", "outcome": "y"}],
            "candidates": [{"candidate_id": "R1", "gap_category": "Association", "exposure": "x", "outcome": "y", "novelty_basis": "label-only"}],
        }
        with tempfile.TemporaryDirectory() as temp:
            manifest = run_analysis(config, Path(temp))
            report = (Path(temp) / "report.md").read_text(encoding="utf-8")
        self.assertEqual(manifest["counts"]["recommended_ideas"], 0)
        self.assertIn("No candidate passed", report)


if __name__ == "__main__":
    unittest.main(verbosity=2)

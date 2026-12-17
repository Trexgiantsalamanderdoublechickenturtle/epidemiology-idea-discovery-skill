#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from semantic_report import candidates_for_mode, evidence_edges, normalize_records  # noqa: E402


class SemanticReportTests(unittest.TestCase):
    def setUp(self):
        self.records = [
            {
                "record_id": "1",
                "pmid": "1",
                "title": "Dietary patterns and MASLD progression",
                "abstract": "A longitudinal prospective cohort study included 1130 adults with MASLD and assessed healthy and unhealthy dietary patterns.",
                "publication_type": ["Journal Article"],
                "year": 2026,
            },
            {
                "record_id": "2",
                "pmid": "2",
                "title": "Dietary patterns and MASLD: a systematic review",
                "abstract": "We reviewed the evidence.",
                "publication_type": ["Review"],
                "year": 2025,
            },
        ]

    def test_extracts_pattern_outcome_and_design(self):
        records = normalize_records(self.records, "dietary-pattern-masld")
        self.assertTrue(records[0]["pattern_hits"])
        self.assertTrue(records[0]["outcome_hits"])
        self.assertEqual(records[0]["study_design_inferred"], "prospective cohort")
        self.assertEqual(records[0]["evidence_class"], "empirical")

    def test_separates_review_from_empirical(self):
        edges = evidence_edges(normalize_records(self.records, "dietary-pattern-masld"))
        self.assertTrue(edges)
        self.assertEqual(edges[0]["empirical_count"], 1)
        self.assertEqual(edges[0]["review_count"], 1)

    def test_generates_mode_specific_candidates(self):
        records = normalize_records(self.records, "dietary-pattern-masld")
        candidates = candidates_for_mode(records, "dietary-pattern-masld")
        self.assertEqual(len(candidates), 3)
        self.assertEqual({c["gap_category"] for c in candidates}, {"Outcome", "Population", "Mechanistic"})

    def test_supports_direct_mediterranean_masld_mode(self):
        records = normalize_records(self.records, "mediterranean-masld")
        candidates = candidates_for_mode(records, "mediterranean-masld")
        self.assertEqual(len(candidates), 3)
        self.assertTrue(all(item["id"].startswith("MED-MASLD") for item in candidates))


if __name__ == "__main__":
    unittest.main(verbosity=2)

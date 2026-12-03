import unittest
import numpy as np
import pandas as pd
from portfolio_extensions import (
    review_queue,
    monitor_summary,
    area_policy,
    weighted_mean,
    review_policy,
    compare_observations,
)


class ExtensionTests(unittest.TestCase):
    def test_review_queue_orders_more_negative_scores_first(
        self,
    ):
        source = pd.DataFrame({
            "row_id": ["a", "b", "c"],
            "flagged": [1, 1, 0],
            "decision_score": [-0.01, -0.2, 0.3],
        })
        result = review_queue(source, 1)
        self.assertEqual(result.row_id.tolist(), ["b"])
        self.assertEqual(len(source), 3)
        strings = source.astype({"decision_score": str})
        self.assertEqual(
            review_queue(strings, 1).row_id.tolist(), ["b"]
        )

    def test_review_queue_rejects_bad_score(self):
        source = pd.DataFrame({
            "row_id": ["a"],
            "flagged": [1],
            "decision_score": [np.nan],
        })
        with self.assertRaises(ValueError):
            review_queue(source)

    def test_monitor_summary_reconciles_counts(self):
        state = {
            "processed": 2,
            "decisions": [
                {"row_id": "a", "flagged": 1},
                {"row_id": "b", "flagged": 0},
            ],
        }
        self.assertEqual(
            monitor_summary(state)["flagged"], 1
        )

    def test_monitor_summary_rejects_duplicate(self):
        state = {
            "processed": 2,
            "decisions": [
                {"row_id": "a", "flagged": 1},
                {"row_id": "a", "flagged": 0},
            ],
        }
        with self.assertRaises(ValueError):
            monitor_summary(state)

    def test_area_policy_retains_original_flag(self):
        result = area_policy(
            pd.DataFrame({
                "changed_pixels": [600, 18600],
                "flagged": [1, 1],
            })
        )
        self.assertEqual(result.flagged.tolist(), [1, 1])
        self.assertEqual(
            result.area_policy_flag.tolist(), [0, 1]
        )

    def test_area_policy_rejects_impossible_count(self):
        with self.assertRaises(ValueError):
            area_policy(
                pd.DataFrame({"changed_pixels": [20000]})
            )

    def test_weighted_mean_has_hand_calculated_denominator(
        self,
    ):
        result = weighted_mean(
            pd.DataFrame({
                "mean_severity": [0.3, 0.8],
                "event_count": [2, 8],
            })
        )
        self.assertIsInstance(result["events"], int)
        self.assertEqual(result["events"], 10)
        self.assertAlmostEqual(
            result["event_weighted_mean"], 0.70
        )
        self.assertAlmostEqual(
            result["unweighted_country_mean"], 0.55
        )

    def test_weighted_mean_rejects_nonpositive_count(self):
        with self.assertRaises(ValueError):
            weighted_mean(
                pd.DataFrame({
                    "mean_severity": [0.3],
                    "event_count": [0],
                })
            )

    def test_high_score_wrong_label_can_escape_review(self):
        source = pd.DataFrame({
            "label": ["malicious"],
            "prediction": ["benign"],
            "score_benign": [0.96],
            "score_malicious": [0.04],
        })
        result = review_policy(source)
        self.assertEqual(
            result.review_required.tolist(), [0]
        )
        self.assertEqual(
            result.label_agreement.tolist(), [0]
        )

    def test_review_policy_rejects_invalid_scores(self):
        source = pd.DataFrame({
            "label": ["a"],
            "prediction": ["a"],
            "score_benign": [0.9],
            "score_malicious": [0.9],
        })
        with self.assertRaises(ValueError):
            review_policy(source)

    def test_observation_join_preserves_missing_endpoint(
        self,
    ):
        before = pd.DataFrame({
            "host": ["127.0.0.1"],
            "port": [1],
            "status": ["connected"],
        })
        after = pd.DataFrame({
            "host": ["127.0.0.1"],
            "port": [2],
            "status": ["refused"],
        })
        result = compare_observations(before, after)
        self.assertEqual(len(result), 2)
        self.assertIn(
            "not_observed", result.status_after.tolist()
        )

    def test_observation_join_rejects_duplicate_endpoint(
        self,
    ):
        source = pd.DataFrame({
            "host": ["127.0.0.1"] * 2,
            "port": [1, 1],
            "status": ["connected", "refused"],
        })
        with self.assertRaises(ValueError):
            compare_observations(source, source)


if __name__ == "__main__":
    unittest.main()

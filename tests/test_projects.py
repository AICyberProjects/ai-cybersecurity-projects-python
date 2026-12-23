"""Checks for the behaviours that matter to the book's six
builds.
"""

import contextlib
import errno
import importlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd

import lab_common as common
import project01_resources as resource
import project02_monitor as monitor
import project03_motion as motion
import project04_events as events
import project05_file_features as classifier
import project06_local_lab as network


class TemporaryProject(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.silence = contextlib.redirect_stdout(
            io.StringIO()
        )
        self.silence.__enter__()
        self.addCleanup(
            self.silence.__exit__, None, None, None
        )


class CommonTests(TemporaryProject):
    def test_existing_output_is_preserved(self):
        marker = self.root / "keep.txt"
        marker.write_text("keep")
        with self.assertRaises(ValueError):
            common.new_output(self.root)
        self.assertEqual(marker.read_text(), "keep")

    def test_missing_feature_is_rejected(self):
        frame = resource.make_records(2).drop(
            columns="cpu_usage"
        )
        with self.assertRaisesRegex(ValueError, "Missing"):
            common.resource_features(frame)

    def test_non_numeric_feature_is_rejected(self):
        frame = resource.make_records(2).astype(
            {"cpu_usage": "object"}
        )
        frame.loc[0, "cpu_usage"] = "not a number"
        with self.assertRaises(ValueError):
            common.resource_features(frame)

    def test_nonfinite_values_are_rejected(self):
        for value in [np.nan, np.inf, -np.inf]:
            frame = resource.make_records(2)
            frame.loc[0, "network_in"] = value
            with self.subTest(
                value=value
            ), self.assertRaises(ValueError):
                common.resource_features(frame)

    def test_invalid_units_are_rejected(self):
        for column, value in [
            ("cpu_usage", 101),
            ("memory_usage", -1),
            ("network_in", -1),
        ]:
            frame = resource.make_records(2)
            frame.loc[0, column] = value
            with self.subTest(
                column=column
            ), self.assertRaises(ValueError):
                common.resource_features(frame)

    def test_hand_calculated_counts(self):
        result = common.binary_counts(
            [1, 1, 0, 0], [1, 0, 1, 0]
        )
        self.assertEqual(
            [result[x] for x in ["tp", "fp", "fn", "tn"]],
            [1, 1, 1, 1],
        )
        self.assertEqual(result["precision"], 0.5)
        self.assertEqual(result["recall"], 0.5)

    def test_undefined_ratio_is_explicit(self):
        result = common.binary_counts([0, 0], [0, 0])
        self.assertIsNone(result["precision"])
        self.assertIsNone(result["recall"])

    def test_invalid_binary_labels(self):
        for a, p in [([], []), ([1], [0, 1]), ([2], [0])]:
            with self.subTest(actual=a), self.assertRaises(
                ValueError
            ):
                common.binary_counts(a, p)

    def test_json_replace_and_nonfinite_rejection(self):
        path = self.root / "state.json"
        common.write_json(path, {"rows": 1})
        with self.assertRaises(ValueError):
            common.write_json(path, {"rows": float("nan")})
        self.assertEqual(
            common.read_json(path), {"rows": 1}
        )


class ResourceTests(TemporaryProject):
    def test_seed_is_repeatable(self):
        pd.testing.assert_frame_equal(
            resource.make_records(4, 2, 5),
            resource.make_records(4, 2, 5),
        )

    def test_training_labels_do_not_enter_features(self):
        data = resource.make_records(20)
        self.assertEqual(
            list(common.resource_features(data)),
            common.RESOURCE_FEATURES,
        )

    def test_saved_model_and_column_order(self):
        model = resource.fit_model(
            resource.make_records(80)
        )
        data = resource.make_records(8, 2, 43)
        before = resource.score_records(model, data)
        path = self.root / "model.joblib"
        joblib.dump(model, path)
        after = resource.score_records(
            joblib.load(path),
            data[list(reversed(data.columns))],
        )
        np.testing.assert_array_equal(
            before.flagged, after.flagged
        )
        np.testing.assert_allclose(
            before.decision_score, after.decision_score
        )

    def test_build_uses_separate_records_and_real_counts(
        self,
    ):
        out = self.root / "resource"
        counts = resource.run(out)
        train = pd.read_csv(out / "training.csv")
        scored = pd.read_csv(out / "decisions.csv")
        self.assertTrue(
            set(train.row_id).isdisjoint(scored.row_id)
        )
        self.assertEqual(len(scored), 220)
        self.assertEqual(
            sum(
                counts[k] for k in ["tp", "fp", "fn", "tn"]
            ),
            220,
        )
        self.assertEqual(counts["tp"] + counts["fn"], 20)
        self.assertEqual(
            len(pd.read_csv(out / "alerts.csv")),
            int(scored.flagged.sum()),
        )


class MonitorTests(TemporaryProject):
    def setUp(self):
        super().setUp()
        self.out = monitor.initialize(self.root / "monitor")
        monitor.poll_once(self.out)

    def test_restart_does_not_duplicate_rows(self):
        self.assertEqual(monitor.poll_once(self.out), 0)
        self.assertEqual(
            len(pd.read_csv(self.out / "decisions.csv")), 3
        )

    def test_append_processes_only_new_rows(self):
        monitor.append_demo(self.out)
        self.assertEqual(monitor.poll_once(self.out), 3)
        self.assertEqual(monitor.poll_once(self.out), 0)
        self.assertEqual(
            len(pd.read_csv(self.out / "decisions.csv")), 6
        )

    def test_truncation_preserves_committed_state(self):
        before = (self.out / "state.json").read_bytes()
        frame = pd.read_csv(self.out / "stream.csv").iloc[
            :1
        ]
        frame.to_csv(self.out / "stream.csv", index=False)
        with self.assertRaisesRegex(
            ValueError, "shortened"
        ):
            monitor.poll_once(self.out)
        self.assertEqual(
            before, (self.out / "state.json").read_bytes()
        )

    def test_same_length_edit_is_detected(self):
        frame = pd.read_csv(self.out / "stream.csv")
        frame.loc[0, "cpu_usage"] = 1.23
        frame.to_csv(self.out / "stream.csv", index=False)
        with self.assertRaisesRegex(
            ValueError, "content changed"
        ):
            monitor.poll_once(self.out)

    def test_partial_csv_line_does_not_advance_state(self):
        before = (self.out / "state.json").read_bytes()
        with (self.out / "stream.csv").open("ab") as stream:
            stream.write(b"incomplete")
        with self.assertRaisesRegex(
            ValueError, "Incomplete"
        ):
            monitor.poll_once(self.out)
        self.assertEqual(
            before, (self.out / "state.json").read_bytes()
        )

    def test_missing_export_is_recreated(self):
        (self.out / "decisions.csv").unlink()
        monitor.poll_once(self.out)
        self.assertEqual(
            len(pd.read_csv(self.out / "decisions.csv")), 3
        )

    def test_changed_model_is_rejected(self):
        with (self.out / "resource_model.joblib").open(
            "ab"
        ) as stream:
            stream.write(b"changed")
        with self.assertRaisesRegex(
            ValueError, "State/model"
        ):
            monitor.poll_once(self.out)

    def test_duplicate_identifiers_are_rejected(self):
        frame = pd.read_csv(self.out / "stream.csv")
        frame.loc[1, "row_id"] = frame.loc[0, "row_id"]
        frame.to_csv(self.out / "stream.csv", index=False)
        with self.assertRaisesRegex(ValueError, "unique"):
            monitor.poll_once(self.out)


class MotionTests(TemporaryProject):
    def test_identical_frames_are_not_flagged(self):
        image = np.zeros((10, 10), dtype=np.uint8)
        count, flag, box, _ = motion.compare_frames(
            image, image, 25, 1
        )
        self.assertEqual(count, 0)
        self.assertFalse(flag)
        self.assertIsNone(box)

    def test_darker_change_uses_signed_arithmetic(self):
        previous = np.full((10, 10), 255, dtype=np.uint8)
        current = np.zeros((10, 10), dtype=np.uint8)
        count, flag, box, _ = motion.compare_frames(
            previous, current, 25, 80
        )
        self.assertEqual(count, 100)
        self.assertTrue(flag)
        self.assertEqual(box, [0, 0, 9, 9])

    def test_bad_dimensions_and_thresholds(self):
        for a, b, threshold, count in [
            (np.zeros((2, 3)), np.zeros((3, 2)), 25, 1),
            (np.zeros((2, 2)), np.zeros((2, 2)), 0, 1),
            (np.zeros((2, 2)), np.zeros((2, 2)), 25, 0),
        ]:
            with self.subTest(
                threshold=threshold
            ), self.assertRaises(ValueError):
                motion.compare_frames(
                    a, b, threshold, count
                )

    def test_real_png_run_retains_lighting_false_alarm(
        self,
    ):
        out = self.root / "motion"
        result = motion.run(out)
        events_frame = pd.read_csv(
            out / "motion_events.csv"
        )
        self.assertEqual(result["comparisons"], 9)
        row = events_frame[
            events_frame.frame == "frame_008.png"
        ].iloc[0]
        self.assertEqual(row.flagged, 1)
        self.assertGreater(row.changed_pixels, 18000)
        self.assertEqual(
            len(list(out.glob("motion_*.png"))),
            int(events_frame.flagged.sum()),
        )

    def test_missing_input_frames_are_rejected(self):
        with self.assertRaises(ValueError):
            motion.analyze_frames([], self.root)


class EventTests(TemporaryProject):
    def test_cluster_numbers_do_not_define_order(self):
        self.assertEqual(
            events.ordered_labels([[0.8], [0.2], [0.5]]),
            {1: "lower", 2: "middle", 0: "higher"},
        )

    def test_counts_and_daily_aggregation(self):
        data = events.make_events()
        grouped, daily = events.analyze_events(data)
        self.assertEqual(
            int(grouped.event_count.sum()), len(data)
        )
        self.assertEqual(
            int(daily.event_count.sum()), len(data)
        )
        self.assertEqual(len(daily), 4)
        self.assertEqual(
            set(grouped.relative_group),
            {"lower", "middle", "higher"},
        )

    def test_insufficient_distinct_groups(self):
        frame = events.make_events()
        frame["severity"] = 0.5
        with self.assertRaisesRegex(
            ValueError, "three distinct"
        ):
            events.analyze_events(frame)

    def test_invalid_severity_country_and_time(self):
        for column, value in [
            ("severity", np.nan),
            ("severity", 1.1),
            ("country", "unknown"),
            ("timestamp", "bad"),
        ]:
            frame = events.make_events().astype(
                {column: "object"}
            )
            frame.loc[0, column] = value
            with self.subTest(
                column=column
            ), self.assertRaises(ValueError):
                events.analyze_events(frame)

    def test_html_does_not_load_external_resources(self):
        out = self.root / "events"
        events.run(out)
        page = (out / "event_view.html").read_text()
        self.assertNotIn("<script", page)
        self.assertNotIn("src=", page)
        self.assertIn("Synthetic teaching records", page)


class ClassifierTests(TemporaryProject):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.temp.name) / "classifier"
        with contextlib.redirect_stdout(io.StringIO()):
            cls.report = classifier.run(cls.path)
        cls.bundle = joblib.load(
            cls.path / "feature_model.joblib"
        )

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_split_is_disjoint_and_counts_match(self):
        train = pd.read_csv(self.path / "training.csv")
        test = pd.read_csv(self.path / "evaluation.csv")
        self.assertEqual((len(train), len(test)), (180, 60))
        self.assertTrue(
            set(train.record_id).isdisjoint(test.record_id)
        )
        self.assertEqual(
            sum(map(sum, self.report["confusion_matrix"])),
            60,
        )

    def test_persisted_named_classes(self):
        self.assertEqual(
            self.bundle["model"].classes_.tolist(),
            ["benign", "malicious"],
        )
        frame = pd.read_csv(self.path / "new_samples.csv")
        first = classifier.predict_checked(
            self.bundle, frame
        )
        second = classifier.predict_checked(
            self.bundle,
            frame[list(reversed(frame.columns))],
        )
        np.testing.assert_array_equal(
            first.prediction, second.prediction
        )
        np.testing.assert_allclose(
            first.score_benign + first.score_malicious, 1
        )

    def test_extra_feature_and_impossible_entropy(self):
        frame = pd.read_csv(self.path / "new_samples.csv")
        with self.assertRaises(ValueError):
            classifier.predict_checked(
                self.bundle, frame.assign(extra=1)
            )
        frame.loc[0, "entropy"] = 8.1
        with self.assertRaises(ValueError):
            classifier.predict_checked(self.bundle, frame)

    def test_fractional_counts_are_rejected(self):
        frame = pd.read_csv(
            self.path / "new_samples.csv"
        ).astype({"sections": "float"})
        frame.loc[0, "sections"] = 2.5
        with self.assertRaises(ValueError):
            classifier.predict_checked(self.bundle, frame)


class NetworkTests(TemporaryProject):
    def test_external_targets_are_rejected_before_scanning(
        self,
    ):
        for host in [
            "8.8.8.8",
            "192.168.1.1",
            "::1",
            "example.com",
        ]:
            with self.subTest(host=host), self.assertRaises(
                ValueError
            ):
                network.scan_ports(host, [80])

    def test_invalid_ports_and_timeout(self):
        for ports in [[], [0], [65536], [True], ["80"]]:
            with self.subTest(
                ports=ports
            ), self.assertRaises(ValueError):
                network.scan_ports("127.0.0.1", ports)
        with self.assertRaises(ValueError):
            network.scan_ports("127.0.0.1", [80], 0)

    def test_actual_loopback_connections_and_retest(self):
        out = self.root / "network"
        before, after = network.run(out)
        # Live loopback must connect to the listening port and
        # must not connect to the quiet port. A native stack
        # may explicitly refuse or time out. Preserve the
        # distinction; do not accept unrelated socket errors.
        refusal_codes = {
            errno.ECONNREFUSED,
            getattr(errno, "WSAECONNREFUSED", 10061),
            10061,
        }
        pending_codes = {
            errno.ETIMEDOUT,
            errno.EAGAIN,
            errno.EWOULDBLOCK,
            errno.EINPROGRESS,
            10060,  # WSAETIMEDOUT
            10035,  # WSAEWOULDBLOCK
            10036,  # WSAEINPROGRESS
        }
        detail = (
            "\nBefore:\n" + before.to_string(index=False)
            + "\nAfter:\n" + after.to_string(index=False)
        )
        self.assertEqual(len(before), 2, detail)
        self.assertEqual(len(after), 2, detail)
        self.assertEqual(before.port.tolist(),
                         after.port.tolist(), detail)
        self.assertEqual(len(set(before.port)), 2, detail)
        for frame, listening in [(before, 0), (after, 1)]:
            self.assertEqual(
                frame.host.tolist(), ["127.0.0.1"] * 2, detail
            )
            active = frame.iloc[listening]
            quiet = frame.iloc[1 - listening]
            self.assertEqual(active.status, "connected", detail)
            self.assertEqual(active.result_code, 0, detail)
            if quiet.status == "refused":
                self.assertIn(quiet.result_code, refusal_codes,
                              detail)
            else:
                self.assertEqual(quiet.status, "unresolved",
                                 detail)
                self.assertIn(quiet.result_code, pending_codes,
                              detail)
        self.assertTrue(
            (out / "investigation.md").is_file()
        )

        # Explicit refusal, timeout, and other error handling
        # remain separately checked, even on a platform whose
        # native quiet-port outcome is a timeout.
        cases = [
            (0, "connected"),
            (errno.ECONNREFUSED, "refused"),
            (10061, "refused"),
            (errno.ETIMEDOUT, "unresolved"),
            (errno.EWOULDBLOCK, "unresolved"),
            (errno.EINVAL, "unresolved"),
        ]
        for code, expected in cases:
            with self.subTest(code=code), patch(
                "project06_local_lab.socket.socket"
            ) as factory:
                client = factory.return_value.__enter__.return_value
                client.connect_ex.return_value = code
                result = network.scan_ports("127.0.0.1", [12345])
                self.assertEqual(result.iloc[0].status, expected)
                self.assertEqual(result.iloc[0].result_code, code)
                client.connect_ex.assert_called_once_with(
                    ("127.0.0.1", 12345)
                )

    def test_keyword_hits_keep_line_context(self):
        result = network.find_keywords(
            "safe\nROOT is a folder label\npassword"
            " omitted\nrooted plant"
        )
        self.assertEqual(
            [r["line"] for r in result], [2, 3]
        )


class CommandTests(TemporaryProject):
    def test_imports_do_not_create_outputs(self):
        script_root = Path(__file__).resolve().parents[1]
        code = (
            "import sys;sys.path.insert(0,"
            + repr(str(script_root))
            + ");"
            "import"
            " project01_resources,project02_monitor,"
            "project03_motion,project04_events,"
            "project05_file_features,project06_local_lab"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(
            result.returncode, 0, result.stderr
        )
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()

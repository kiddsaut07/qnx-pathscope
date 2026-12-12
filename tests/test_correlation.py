import json
import tempfile
import unittest
from pathlib import Path

from pathscope.correlation import correlate, parse_mount_entries
from pathscope.models import EVIDENCE_DECLARED, Registration


class CorrelationTests(unittest.TestCase):
    def test_correlates_pid_and_preserves_manifest_declaration(self):
        registration = Registration("/dev", "dev-manager", frozenset({"DIR"}), evidence=EVIDENCE_DECLARED)
        with tempfile.TemporaryDirectory() as directory:
            snapshot = Path(directory) / "snapshot.json"
            snapshot.write_text(json.dumps({
                "schema": "qnx-pathscope/snapshot-v1",
                "mount_entries": [{"path": "/dev", "pid": 42, "raw": "mount raw"}],
                "pidin": "42 devc-manager\n",
            }), encoding="utf-8")

            mounts, combined = correlate(str(snapshot), [registration])

        self.assertEqual(mounts[0].pid, 42)
        self.assertEqual(combined[0].path, "/dev")
        self.assertEqual(combined[0].pid, 42)
        self.assertEqual(combined[0].evidence, "CORRELATED")

    def test_missing_pid_is_not_fabricated(self):
        snapshot = {
            "mount_entries": [{"path": "/dev", "raw": "mount raw"}],
        }
        mounts = parse_mount_entries(snapshot)
        self.assertIsNone(mounts[0].pid)

    def test_invalid_pid_is_rejected(self):
        snapshot = {"mount_entries": [{"path": "/dev", "pid": -1}]}
        with self.assertRaisesRegex(ValueError, "positive integer"):
            parse_mount_entries(snapshot)

    def test_partial_mount_list_is_rejected_when_not_a_list(self):
        snapshot = {"mount_entries": "bad"}
        with self.assertRaisesRegex(ValueError, "JSON list"):
            parse_mount_entries(snapshot)

    def test_snapshot_schema_is_validated(self):
        with tempfile.TemporaryDirectory() as directory:
            snapshot = Path(directory) / "snapshot.json"
            snapshot.write_text(json.dumps({
                "schema": "unsupported",
                "mount_entries": [],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unsupported snapshot schema"):
                correlate(str(snapshot), [])

    def test_structured_processes_are_required_for_name_correlation(self):
        with tempfile.TemporaryDirectory() as directory:
            snapshot = Path(directory) / "snapshot.json"
            snapshot.write_text(json.dumps({
                "schema": "qnx-pathscope/snapshot-v1",
                "processes": [{"pid": 42, "name": "devc-manager", "raw": "42 devc-manager", "evidence": "OBSERVED"}],
                "mount_entries": [{"path": "/dev", "pid": 42, "raw": "mount raw"}],
                "pidin": "42 devc-manager\n",
            }), encoding="utf-8")
            mounts, combined = correlate(str(snapshot), [])
        self.assertEqual(combined[0].manager, "devc-manager")
        self.assertEqual(combined[0].evidence, "OBSERVED")

    def test_pid_is_never_derived_from_free_pidin_text(self):
        with tempfile.TemporaryDirectory() as directory:
            snapshot = Path(directory) / "snapshot.json"
            snapshot.write_text(json.dumps({
                "schema": "qnx-pathscope/snapshot-v1",
                "processes": [],
                "mount_entries": [{"path": "/dev", "pid": None, "raw": "mount raw"}],
                "pidin": "42 devc-manager\n",
            }), encoding="utf-8")
            mounts, combined = correlate(str(snapshot), [])
        self.assertIsNone(combined[0].pid)
        self.assertEqual(combined[0].manager, "unknown")

    def test_failed_mount_collection_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            snapshot = Path(directory) / "snapshot.json"
            snapshot.write_text(json.dumps({
                "schema": "qnx-pathscope/snapshot-v1",
                "collection": {"mount_status": "failed"},
                "mount_entries": [],
                "processes": [],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "mount collection"):
                correlate(str(snapshot), [])


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

from pathscope.parser import parse_registrations


class ParserTests(unittest.TestCase):
    def test_json_parser(self):
        regs = parse_registrations("examples/registrations.json")
        self.assertEqual(len(regs), 3)
        self.assertIn("DIR", regs[0].flags)

    def test_yaml_extension_is_explicitly_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "registrations.yaml"
            path.write_text("registrations:\n  - path: /dev\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "only JSON"):
                parse_registrations(str(path))

    def test_invalid_json_has_location(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text('{"registrations": [', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "line 1, column"):
                parse_registrations(str(path))

    def test_unknown_flag_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text('{"registrations":[{"path":"/dev","flags":["NOT_A_QNX_FLAG"]}]}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unsupported resmgr flag"):
                parse_registrations(str(path))

    def test_invalid_pid_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text('{"registrations":[{"path":"/dev","pid":0}]}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "positive integer"):
                parse_registrations(str(path))

    def test_malformed_paths_are_rejected(self):
        for malformed in ("/dev//diag", "/dev/./diag", "/dev/../diag", "/dev/diag/"):
            with self.subTest(path=malformed), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "bad.json"
                path.write_text(json.dumps({"registrations": [{"path": malformed}]}), encoding="utf-8")
                with self.assertRaises(ValueError):
                    parse_registrations(str(path))

    def test_absolute_path_required(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text('{"registrations":[{"path":"dev"}]}', encoding="utf-8")
            with self.assertRaises(ValueError):
                parse_registrations(str(path))

    def test_unknown_top_level_field_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text('{"registrations":[],"future_field":true}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unknown top-level"):
                parse_registrations(str(path))


if __name__ == "__main__":
    unittest.main()

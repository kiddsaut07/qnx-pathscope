import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from pathscope.cli import main


class CliTests(unittest.TestCase):
    def test_missing_registrations_file_returns_error_without_traceback(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(["trace", "/dev", "--registrations", "/missing.json"])
        self.assertEqual(exit_code, 2)
        self.assertIn("does not exist", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_invalid_trace_path_returns_error_without_traceback(self):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = main(["trace", "dev", "--registrations", "examples/registrations.json"])
        self.assertEqual(exit_code, 2)
        self.assertIn("must be absolute", stderr.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_validate_command(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            exit_code = main(["validate", "examples/registrations.json"])
        self.assertEqual(exit_code, 0)
        self.assertIn("Validated", stdout.getvalue())

    def test_write_json_report(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.json"
            exit_code = main([
                "trace", "/dev/diag/log",
                "--registrations", "examples/registrations.json",
                "--format", "json", "--output", str(output),
            ])
            self.assertEqual(exit_code, 0)
            document = output.read_text(encoding="utf-8")
            self.assertIn('"guarantee": false', document)


if __name__ == "__main__":
    unittest.main()

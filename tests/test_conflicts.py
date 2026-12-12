import unittest

from pathscope.conflicts import find_conflicts
from pathscope.models import Registration


class ConflictTests(unittest.TestCase):
    def test_nested_and_duplicate_conflicts(self):
        regs = [
            Registration("/dev", "dev", frozenset({"DIR"}), order=0),
            Registration("/dev/diag", "diag", frozenset({"DIR"}), order=1),
            Registration("/dev/diag", "diag-two", frozenset(), order=2),
        ]
        findings = find_conflicts(regs)
        types = [finding["type"] for finding in findings]
        self.assertIn("nested_registration", types)
        self.assertIn("duplicate_registration", types)
        duplicate = next(finding for finding in findings if finding["type"] == "duplicate_registration")
        self.assertIn("severity", duplicate)
        self.assertIn("evidence", duplicate)
        self.assertIn("reason", duplicate)
        self.assertIn("limitations", duplicate)


if __name__ == "__main__":
    unittest.main()

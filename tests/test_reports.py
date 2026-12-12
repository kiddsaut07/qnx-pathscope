import unittest

from pathscope.cli import build_result
from pathscope.parser import parse_registrations
from pathscope.report import render_html, render_terminal, to_json


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.regs = parse_registrations("examples/registrations.json")

    def test_terminal_report(self):
        result = build_result("/dev/diag/log", self.regs)
        output = render_terminal(result)
        self.assertIn("QNX PATHSPACE ANALYSIS", output)
        self.assertIn("log-manager", output)

    def test_json_report(self):
        result = build_result("/dev/diag/log", self.regs)
        output = to_json(result)
        self.assertIn('"selected"', output)

    def test_html_report(self):
        result = build_result("/dev/diag/log", self.regs)
        output = render_html(result)
        self.assertIn("<h1>QNX PathScope</h1>", output)


if __name__ == "__main__":
    unittest.main()

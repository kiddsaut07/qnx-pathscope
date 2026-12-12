import unittest

from pathscope.models import Registration
from pathscope.resolver import normalize_path, resolve_path


class ResolverTests(unittest.TestCase):
    def test_simple_exact_match(self):
        regs = [Registration("/dev/diag/log", "log-manager", frozenset())]
        result = resolve_path("/dev/diag/log", regs)
        self.assertEqual(result.selected.manager, "log-manager")

    def test_longest_nested_prefix(self):
        regs = [
            Registration("/dev", "dev-manager", frozenset({"DIR"}), order=0),
            Registration("/dev/diag", "diag-manager", frozenset({"DIR"}), order=1),
            Registration("/dev/diag/log", "log-manager", frozenset(), order=2),
        ]
        result = resolve_path("/dev/diag/log/status", regs)
        self.assertIsNotNone(result.selected)
        self.assertEqual(result.selected.path, "/dev/diag")

    def test_prefix_requires_dir(self):
        regs = [Registration("/dev/diag", "diag-manager", frozenset())]
        result = resolve_path("/dev/diag/log", regs)
        self.assertIsNone(result.selected)

    def test_before_after_and_normal_order(self):
        regs = [
            Registration("/dev/x", "normal-1", frozenset(), order=0),
            Registration("/dev/x", "before", frozenset({"BEFORE"}), order=1),
            Registration("/dev/x", "after", frozenset({"AFTER"}), order=2),
        ]
        result = resolve_path("/dev/x", regs)
        self.assertEqual(result.selected.manager, "before")

    def test_normalizes_dot_segments(self):
        self.assertEqual(normalize_path("/dev/../diag/./log"), "/diag/log")

    def test_component_boundary_device_not_match_dev(self):
        regs = [Registration("/dev", "dev-manager", frozenset({"DIR"}), order=0)]
        self.assertIsNone(resolve_path("/device", regs).selected)

    def test_component_boundary_dev_other_not_match_dev(self):
        regs = [Registration("/dev", "dev-manager", frozenset({"DIR"}), order=0)]
        self.assertIsNone(resolve_path("/dev-other", regs).selected)

    def test_root_registration(self):
        regs = [Registration("/", "root-manager", frozenset({"DIR"}), order=0)]
        result = resolve_path("/dev/diag", regs)
        self.assertEqual(result.selected.path, "/")

    def test_exact_match_does_not_require_dir(self):
        regs = [Registration("/dev/diag", "diag-manager", frozenset(), order=0)]
        result = resolve_path("/dev/diag", regs)
        self.assertEqual(result.selected.path, "/dev/diag")

    def test_relative_and_empty_paths_are_rejected(self):
        for path in ("", "dev/diag", "dev"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    normalize_path(path)

    def test_double_slash_normalizes(self):
        self.assertEqual(normalize_path("//dev//diag"), "/dev/diag")

    def test_opaque_is_not_silently_resolved(self):
        regs = [Registration("/dev", "dev-manager", frozenset({"DIR", "OPAQUE"}), order=0)]
        result = resolve_path("/dev/log", regs)
        self.assertIsNotNone(result.selected)
        self.assertTrue(any("OPAQUE" in unknown for unknown in result.unknowns))

    def test_self_is_not_silently_resolved(self):
        regs = [Registration("/dev/x", "self-manager", frozenset({"SELF"}), order=0)]
        result = resolve_path("/dev/x", regs)
        self.assertTrue(any("SELF" in unknown for unknown in result.unknowns))

    def test_all_matching_prefixes_are_candidates(self):
        regs = [
            Registration("/", "root-manager", frozenset({"DIR"}), order=0),
            Registration("/dev", "dev-manager", frozenset({"DIR"}), order=1),
            Registration("/dev/diag", "diag-manager", frozenset({"DIR"}), order=2),
        ]
        result = resolve_path("/dev/diag/log", regs)
        self.assertEqual([candidate.path for candidate in result.candidates], ["/dev/diag", "/dev", "/"])

    def test_normal_registration_precedes_after_and_before_precedes_normal(self):
        regs = [
            Registration("/dev/x", "normal", frozenset(), order=0),
            Registration("/dev/x", "before-first", frozenset({"BEFORE"}), order=1),
            Registration("/dev/x", "before-second", frozenset({"BEFORE"}), order=2),
            Registration("/dev/x", "after", frozenset({"AFTER"}), order=3),
        ]
        result = resolve_path("/dev/x", regs)
        self.assertEqual(result.selected.manager, "before-first")

    def test_after_is_not_selected_before_normal_when_no_before_matches(self):
        regs = [
            Registration("/dev/x", "normal-new", frozenset(), order=0),
            Registration("/dev/x", "normal-old", frozenset(), order=1),
            Registration("/dev/x", "after", frozenset({"AFTER"}), order=2),
        ]
        result = resolve_path("/dev/x", regs)
        self.assertEqual(result.selected.manager, "normal-old")


if __name__ == "__main__":
    unittest.main()

"""Regression tests for the Dec 17, 2026 unscripted catches.

Run: python3 -m unittest discover -s tests -v
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "real_benchmark"))
import autopsy  # noqa: E402
import run_benchmark  # noqa: E402


class UnscriptedCatches(unittest.TestCase):
    def test_request_reproduces_demo_budget_and_cap(self):
        payload = autopsy.build_request("packed", "subq-savant-latest")
        self.assertEqual(payload["max_tokens"], 60000)
        self.assertIn("at most 8 findings",
                      payload["messages"][0]["content"])

    def test_symlink_outside_repo_is_not_packed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "repo"
            root.mkdir()
            outside = Path(td) / "outside.py"
            outside.write_text("TOKEN = 'outside'\n")
            (root / "link.py").symlink_to(outside)
            (root / "app.py").write_text("x = 1\n")
            packed, stats = autopsy.pack(root)
            self.assertNotIn("outside", packed)
            self.assertEqual(stats["files"], 1)

    def test_env_example_is_packed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / ".env.example").write_text("KEY=example\n")
            packed, _ = autopsy.pack(root)
            self.assertIn("KEY=example", packed)

    def test_credential_file_is_not_packed(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "credentials.json").write_text('{"k": "v"}\n')
            (root / "app.py").write_text("x = 1\n")
            packed, stats = autopsy.pack(root)
            self.assertNotIn('"k"', packed)
            self.assertEqual(stats["files"], 1)

    def test_oversize_file_skipped(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "big.py").write_text("x = 1\n" * 300_000)
            packed, stats = autopsy.pack(root)
            self.assertEqual(stats["files"], 0)
            self.assertEqual(packed, "")


class BenchmarkScoring(unittest.TestCase):
    def test_demo_rescore_is_4_of_4_no_fp(self):
        r = run_benchmark.rescore_demo()
        self.assertEqual((r["tp"], r["fp"], r["fn"]), (4, 0, 0))
        self.assertEqual(r["precision"], 1.0)
        self.assertEqual(r["recall"], 1.0)

    def test_baseline_has_no_false_positives_on_fixed_controls(self):
        from cases import CASES
        for case in CASES:
            if not case["buggy"]:
                self.assertIsNone(run_benchmark.detect(case), case["id"])

    def test_baseline_recall_is_measured_not_assumed(self):
        from cases import CASES
        claimed = [c["id"] for c in CASES if run_benchmark.detect(c)]
        r = run_benchmark.score(
            claimed, [c["id"] for c in CASES if c["buggy"]])
        self.assertEqual(r["fp"], 0)
        self.assertGreaterEqual(r["tp"], 8)
        self.assertEqual(r["missed"], ["cache-key-alias-ignores-user"])


if __name__ == "__main__":
    unittest.main()

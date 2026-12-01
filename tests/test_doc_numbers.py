"""Guard the numbers the docs state against the numbers the repo proves
(Loop 11, 1 Dec 2026; see scripts/check_doc_numbers.py).

Loops 9-10 both shipped a stale number a judge then found ("225
tests" in 6 doc spots after the suite grew to 227). These tests pin
the two machine-checkable invariants so a future loop cannot regress
them silently, and anchor the frozen-matrix recomputation on the
newest provider rows.

No network, no spend. The test-count check itself lives in the
script (it needs a pytest subprocess); what is tested here is the
parsing and the run-file/matrix logic against the real committed
files.
"""
import importlib.util
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = REPO_ROOT / "results-live"

_SPEC = importlib.util.spec_from_file_location(
    "check_doc_numbers",
    REPO_ROOT / "scripts" / "check_doc_numbers.py",
)
check_doc_numbers = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_doc_numbers)


def _load_run_files():
    out = {}
    for path in sorted(RESULTS_DIR.glob("*.json")):
        try:
            doc = json.loads(path.read_text())
        except Exception:  # noqa: BLE001 — not a run file, skip
            continue
        if isinstance(doc, dict) and "total_cost_usd" in doc:
            out[path.name] = doc
    return out


class TestFindTestCounts(unittest.TestCase):
    def test_finds_suite_total_statements(self):
        text = ("Verify in 60 seconds (227 tests + the static page).\n"
                "Expected: 227 tests pass.\n"
                "expect 227 tests to pass\n"
                "full suite 227 passed.\n"
                "Test count | 227 tests, all passing\n"
                "Tests: 227, all passing\n")
        self.assertEqual(
            check_doc_numbers.find_test_counts(text),
            [(1, 227), (2, 227), (3, 227), (4, 227), (5, 227), (6, 227)])

    def test_ignores_module_and_failure_counts(self):
        # Per-module counts and bare-interpreter failure counts are
        # NOT suite totals; the guard must not flag them.
        text = ("interpreter (146 tests, 6 `eth_account` errors):\n"
                "# tests/test_escrow.py, 27 tests on the only rail\n"
                "Tests: `tests/test_metric.py` (29 tests); full\n")
        self.assertEqual(check_doc_numbers.find_test_counts(text), [])


class TestRunFileSelfConsistency(unittest.TestCase):
    def test_all_escrow_files_total_drop_billed(self):
        """Loop 10 invariant: no escrow file may read total != billed."""
        failures = check_doc_numbers.check_run_files(RESULTS_DIR)
        self.assertEqual(failures, [], f"inconsistent run files: {failures}")

    def test_before_minus_after_equals_drop(self):
        files = _load_run_files()
        checked = 0
        for name, doc in files.items():
            before = doc.get("escrow_ledger_before_usdc")
            after = doc.get("escrow_ledger_after_usdc")
            drop = doc.get("escrow_ledger_drop_usdc")
            if before is None or after is None or drop is None:
                continue
            checked += 1
            self.assertAlmostEqual(
                round(before - after, 2), drop, places=2,
                msg=f"{name}: before {before} - after {after} != drop {drop}")
        # Guards against the test silently checking nothing.
        self.assertGreaterEqual(checked, 10)


class TestFrozenMatrix(unittest.TestCase):
    def test_known_provider_rows(self):
        """Anchor the matrix on the three frozen runs judges verified.

        7377343 (Loop 11): 9/12 passed, 12/12 served, fields 44/47.
        7310731 (Loop 10): 4/12 passed, 6/12 served, fields 26/28.
        1707307 (30 Nov): 9/12 passed, 12/12 served, fields 44/47.
        """
        matrix = check_doc_numbers.frozen_matrix(RESULTS_DIR)
        self.assertEqual(
            matrix["7377343"],
            {"passed": 9, "traps": 12, "served": 12,
             "fields_ok": 44, "fields_n": 47})
        self.assertEqual(
            matrix["7310731"],
            {"passed": 4, "traps": 12, "served": 6,
             "fields_ok": 26, "fields_n": 28})
        self.assertEqual(
            matrix["1707307"],
            {"passed": 9, "traps": 12, "served": 12,
             "fields_ok": 44, "fields_n": 47})


if __name__ == "__main__":
    unittest.main()

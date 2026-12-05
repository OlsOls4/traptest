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

    def test_loop12_provider_rows(self):
        """Anchor the matrix on the Loop 12 frozen runs (5 Dec 2026).

        6255 PREFLIGHT: 10/12 passed, 12/12 served, fields 45/47 —
        ties Truvian; fails only the unwinnable t03/t04 token traps.
        6220 VeriReceipt: 9/12 passed, 10/12 served, fields 36/37
        (t01/t03 unserved on quorum disagreement, $0.00).
        6186 Plumb: 4/12 passed, 5/12 served, fields 21/22
        (t01/t03 sources-disagree; t08-t12 hit the 402 wall, $0.00).
        Post-wall runs (wall cleared ~08:44 UTC): 6229 Sentinel 2/12,
        12/12 served, fields 2/47 (passes only t11/t12); 6301 Paydate
        0/12, 12/12 served, fields 0/47 (answers unverified to all 12);
        6170 ReferenceForge 6/12, 8/12 served, fields 27/29 (t04/t08
        value-only fails; t01/t03/t05/t06 upstream 500s); 6161 VulnRank
        2/12, 12/12 served, fields 2/47 (passes only t11/t12);
        6204 ChainSight 0 passed, 5/12 served, fields 0/24 — a
        cap-limited partial run (escrow hit $0.00 after the fifth
        charged trap), stated as 0/5 attempted in the docs, not a 0/12.
        """
        matrix = check_doc_numbers.frozen_matrix(RESULTS_DIR)
        self.assertEqual(
            matrix["6255"],
            {"passed": 10, "traps": 12, "served": 12,
             "fields_ok": 45, "fields_n": 47})
        self.assertEqual(
            matrix["6220"],
            {"passed": 9, "traps": 12, "served": 10,
             "fields_ok": 36, "fields_n": 37})
        self.assertEqual(
            matrix["6186"],
            {"passed": 4, "traps": 12, "served": 5,
             "fields_ok": 21, "fields_n": 22})
        self.assertEqual(
            matrix["6229"],
            {"passed": 2, "traps": 12, "served": 12,
             "fields_ok": 2, "fields_n": 47})
        self.assertEqual(
            matrix["6301"],
            {"passed": 0, "traps": 12, "served": 12,
             "fields_ok": 0, "fields_n": 47})
        self.assertEqual(
            matrix["6170"],
            {"passed": 6, "traps": 12, "served": 8,
             "fields_ok": 27, "fields_n": 29})
        self.assertEqual(
            matrix["6161"],
            {"passed": 2, "traps": 12, "served": 12,
             "fields_ok": 2, "fields_n": 47})
        self.assertEqual(
            matrix["6204"],
            {"passed": 0, "traps": 12, "served": 5,
             "fields_ok": 0, "fields_n": 24})

    def test_charged_row_beats_later_refusal(self):
        """Loop 12: a later engine-refusal row must not overwrite an
        earlier charged row for the same (provider, trap).

        Synthetic: a full run (all 12 charged, 10 passed) followed
        by a later all-402 run (0 charged). The matrix must still
        read the full run. And a refusal-only provider still reads
        0/12 served — refusals count where no charged row exists.
        """
        import tempfile
        frozen = json.loads(
            (REPO_ROOT / "traps-frozen-2026-11-06.json").read_text())
        trap_ids = [t["trap_id"] for t in frozen["traps"]]

        def row(trap, charged, passed):
            fields = [{"field": "status", "passed": passed},
                      {"field": "value", "passed": passed}]
            return {"provider_id": "99999", "trap_id": trap,
                    "charged": charged, "passed": passed,
                    "fields": fields}

        full = {"run": "run-20261205T080000Z-aaaaaa", "scores": [
            row(t, True, i < 10) for i, t in enumerate(trap_ids)]}
        wall = {"run": "run-20261205T090000Z-bbbbbb", "scores": [
            row(t, False, False) for t in trap_ids]}
        with tempfile.TemporaryDirectory() as d:
            Path(d, "a-full.json").write_text(json.dumps(full))
            Path(d, "b-wall.json").write_text(json.dumps(wall))
            matrix = check_doc_numbers.frozen_matrix(Path(d), REPO_ROOT)
        self.assertEqual(
            matrix["99999"],
            {"passed": 10, "traps": 12, "served": 12,
             "fields_ok": 20, "fields_n": 24})

    def test_refusal_only_provider_stays_zero_served(self):
        """Refusal rows still count where no charged row exists
        (7377307's 0/12 served via the 422 guard is the measurement).
        """
        import tempfile
        frozen = json.loads(
            (REPO_ROOT / "traps-frozen-2026-11-06.json").read_text())
        trap_ids = [t["trap_id"] for t in frozen["traps"]]
        wall = {"run": "run-20261205T090000Z-bbbbbb", "scores": [
            {"provider_id": "99998", "trap_id": t,
             "charged": False, "passed": False, "fields": []}
            for t in trap_ids]}
        with tempfile.TemporaryDirectory() as d:
            Path(d, "wall.json").write_text(json.dumps(wall))
            matrix = check_doc_numbers.frozen_matrix(Path(d), REPO_ROOT)
        self.assertEqual(
            matrix["99998"],
            {"passed": 0, "traps": 12, "served": 0,
             "fields_ok": 0, "fields_n": 0})


if __name__ == "__main__":
    unittest.main()

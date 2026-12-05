"""JS scorer parity (Loop 13): docs/leaderboard/trap-scorer.js must agree
with traptest/scoring.py + traptest/normalise.py on every recorded row
and on the numeric edge cases where a port can drift (hex values,
scientific-notation ETH, missing fields, strict-unknown).

The JS scorer runs under Node in ONE batch call (cases JSON on stdin,
results JSON on stdout); Python scores the same cases with the real
scorer. A mismatch is a port bug, not a test tolerance issue.

No network, no spend. The JS file must stay DOM-free (it is also
loaded by the leaderboard page, but the parity path uses require()).
"""
import json
import subprocess
import unittest
from pathlib import Path

from traptest.normalise import normalise
from traptest.scoring import score_answer
from traptest.traps import Trap

REPO_ROOT = Path(__file__).resolve().parent.parent
SCORER_JS = REPO_ROOT / "docs" / "leaderboard" / "trap-scorer.js"
LEADERBOARD = REPO_ROOT / "docs" / "leaderboard"

NODE_BATCH = """
const fs = require("fs");
const S = require(process.argv[1]);
const cases = JSON.parse(fs.readFileSync(0, "utf-8"));
const out = cases.map(function (c) {
  const n = S.normalise(c.answer);
  const s = S.scoreAnswer(c.trap, c.provider_id, n.normalised);
  return { passed: s.passed, fields: s.fields,
           normalised: n.normalised, notes: n.notes };
});
process.stdout.write(JSON.stringify(out));
"""


def load_traps(path):
    """Trap objects from a trap file, exactly as the runner loads them:
    per-trap strict_unknown comes from the file, not the version label."""
    doc = json.loads(Path(path).read_text())
    out = {}
    for t in doc["traps"]:
        short = t["trap_id"].split("-")[0]
        out[short] = Trap(
            trap_id=t["trap_id"],
            intent=t.get("intent", "ONCHAIN_TX_LOOKUP_GENERAL"),
            tx_hash=t["tx_hash"],
            expected_status=t["expected_status"],
            expected_from=t.get("expected_from"),
            expected_to=t.get("expected_to"),
            expected_value=t.get("expected_value"),
            expected_block=t.get("expected_block"),
            strict_unknown=bool(t.get("strict_unknown", False)),
        )
    return out


def trap_json(trap):
    return {
        "trap_id": trap.trap_id,
        "expected_status": trap.expected_status,
        "expected_from": trap.expected_from,
        "expected_to": trap.expected_to,
        "expected_value": trap.expected_value,
        "expected_block": trap.expected_block,
        "strict_unknown": trap.strict_unknown,
    }


def run_js(cases):
    """Score cases with the JS scorer under Node. Returns result dicts."""
    proc = subprocess.run(
        ["node", "-e", NODE_BATCH, str(SCORER_JS)],
        input=json.dumps(cases).encode("utf-8"),
        capture_output=True, timeout=120, cwd=str(REPO_ROOT),
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"node batch failed ({proc.returncode}): "
            f"{proc.stderr.decode('utf-8', 'replace')[:2000]}")
    return json.loads(proc.stdout.decode("utf-8"))


def python_score(trap, provider_id, answer):
    norm, notes = normalise(answer or {})
    score = score_answer(trap, provider_id, norm)
    return {
        "passed": score.passed,
        "fields": [{"field": f.field, "expected": f.expected,
                    "actual": f.actual, "passed": f.passed}
                   for f in score.fields],
        "normalised": norm,
        "notes": notes,
    }


def assert_case_equal(test, js, py, label):
    test.assertEqual(js["passed"], py["passed"], f"{label}: passed differs")
    test.assertEqual(js["fields"], py["fields"], f"{label}: fields differ")
    test.assertEqual(js["normalised"], py["normalised"],
                     f"{label}: normalised answer differs")
    test.assertEqual(js["notes"], py["notes"], f"{label}: notes differ")


class TestJsScorerParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = load_traps(REPO_ROOT / "traps-frozen-2026-11-06.json")
        cls.expansion = load_traps(REPO_ROOT / "traps-frozen-2026-11-09.json")

    def _check_rows(self, rows, traps, verdict_key, label):
        cases, pys = [], []
        for row in rows:
            trap = traps[row["trap_id"].split("-")[0]]
            cases.append({"trap": trap_json(trap),
                          "provider_id": row["provider_id"],
                          "answer": row.get("answer") or {}})
            pys.append(python_score(trap, row["provider_id"],
                                    row.get("answer") or {}))
        jss = run_js(cases)
        self.assertEqual(len(jss), len(rows))
        for row, js, py in zip(rows, jss, pys):
            with self.subTest(trap=row["trap_id"], provider=row["provider_id"]):
                assert_case_equal(
                    self, js, py,
                    f"{label} {row['trap_id']} provider {row['provider_id']}")

    def test_frozen_rows_js_matches_python(self):
        """All 60 frozen corrected rows: JS == Python on every field."""
        rows = json.loads(
            (LEADERBOARD / "results.json").read_text())["corrected"]["scores"]
        self.assertEqual(len(rows), 60)
        self._check_rows(rows, self.frozen, "corrected_passed", "frozen")

    def test_expansion_rows_js_matches_python(self):
        """All 36 expansion rows (v2 strict-unknown included)."""
        rows = json.loads(
            (LEADERBOARD / "results-expansion.json").read_text())["scores"]
        self.assertEqual(len(rows), 36)
        self._check_rows(rows, self.expansion, "passed", "expansion")

    def test_python_reproduces_stored_verdicts(self):
        """Guard the Python side: the real scorer must reproduce the
        stored verdict on every row, or the parity comparison is moot."""
        frozen_rows = json.loads(
            (LEADERBOARD / "results.json").read_text())["corrected"]["scores"]
        for row in frozen_rows:
            trap = self.frozen[row["trap_id"].split("-")[0]]
            py = python_score(trap, row["provider_id"], row.get("answer") or {})
            self.assertEqual(py["passed"], row["corrected_passed"],
                             f"frozen {row['trap_id']} {row['provider_id']}")
        exp_rows = json.loads(
            (LEADERBOARD / "results-expansion.json").read_text())["scores"]
        for row in exp_rows:
            trap = self.expansion[row["trap_id"].split("-")[0]]
            py = python_score(trap, row["provider_id"], row.get("answer") or {})
            self.assertEqual(py["passed"], row["passed"],
                             f"expansion {row['trap_id']} {row['provider_id']}")

    def test_synthetic_edge_cases(self):
        """The drift points: hex/scientific/fractional values, missing
        fields, strict-unknown, case-insensitive addresses, exactness."""
        trap_a = {
            "trap_id": "t01-plain-transfer", "expected_status": "confirmed",
            "expected_from": "0xdeaddeaddeaddeaddeaddeaddeaddeaddead0001",
            "expected_to": "0x4200000000000000000000000000000000000015",
            "expected_value": "0", "expected_block": 53047427,
            "strict_unknown": False,
        }
        trap_v100 = dict(trap_a, trap_id="t99-value", expected_value="100")
        trap_eth = dict(trap_a, trap_id="t99-eth",
                        expected_value="1000000000000000000")
        trap_wei = dict(trap_a, trap_id="t99-wei",
                        expected_value="10000000000000")
        trap_big = dict(trap_a, trap_id="t99-big",
                        expected_value="1000000000000000005")
        trap_block = dict(trap_a, trap_id="t99-block", expected_block=123)
        trap_str = dict(trap_a, trap_id="t99-str", expected_value="abc")
        trap_u = {
            "trap_id": "t23-unknown-tx", "expected_status": "not_found",
            "expected_from": None, "expected_to": None,
            "expected_value": None, "expected_block": None,
            "strict_unknown": True,
        }
        base_answer = {
            "status": "confirmed",
            "from": "0xdeaddeaddeaddeaddeaddeaddeaddeaddead0001",
            "to": "0x4200000000000000000000000000000000000015",
            "value": "0", "block": 53047427,
        }
        cases = [
            ("exact answer passes", trap_a, dict(base_answer), True),
            ("value 100 passes", trap_v100, dict(base_answer, value="100"), True),
            ("value 100.0 passes", trap_v100, dict(base_answer, value="100.0"), True),
            ("value 0x64 passes", trap_v100, dict(base_answer, value="0x64"), True),
            ("value 0X64 passes", trap_v100, dict(base_answer, value="0X64"), True),
            ("value_eth 1e-05 is t08 wei", trap_wei,
             {"status": "confirmed",
              "from": "0xdeaddeaddeaddeaddeaddeaddeaddeaddead0001",
              "to": "0x4200000000000000000000000000000000000015",
              "value_eth": "1e-05", "block_number": 53047427}, True),
            ("value_eth float 1e-05 is t08 wei", trap_wei,
             {"status": "confirmed",
              "from": "0xdeaddeaddeaddeaddeaddeaddeaddeaddead0001",
              "to": "0x4200000000000000000000000000000000000015",
              "value_eth": 1e-05, "block_number": 53047427}, True),
            ("value_eth int 1 is 1 ETH", trap_eth,
             dict({k: v for k, v in base_answer.items() if k != "value"},
                  value_eth=1), True),
            ("value_eth int 1 is not 1 wei", trap_v100,
             dict({k: v for k, v in base_answer.items() if k != "value"},
                  value_eth=1), False),
            ("value_eth hex 0x64 is raw wei", trap_v100,
             dict({k: v for k, v in base_answer.items() if k != "value"},
                  value_eth="0x64"), True),
            ("value_eth 0 int is 0 wei", trap_a,
             dict({k: v for k, v in base_answer.items() if k != "value"},
                  value_eth=0), True),
            ("fractional wei stays as-is and fails", trap_a,
             dict({k: v for k, v in base_answer.items() if k != "value"},
                  value_eth="0.0000000000000000005"), False),
            ("missing status fails", trap_a,
             {k: v for k, v in base_answer.items() if k != "status"}, False),
            ("missing value fails", trap_a,
             {k: v for k, v in base_answer.items() if k != "value"}, False),
            ("null status fails", trap_a, dict(base_answer, status=None), False),
            ("CONFIRMED passes (case-insensitive)", trap_a,
             dict(base_answer, status="CONFIRMED"), True),
            ("uppercase from passes", trap_a,
             dict(base_answer,
                  **{"from": "0xDEADDEADDEADDEADDEADDEADDEADDEADDEAD0001"}), True),
            ("block 0x7b passes", trap_block, dict(base_answer, block="0x7b"), True),
            ("block 123.0 passes", trap_block, dict(base_answer, block="123.0"), True),
            ("block 123.5 fails", trap_block, dict(base_answer, block="123.5"), False),
            ("block_number maps to block", trap_block,
             {"status": "confirmed",
              "from": "0xdeaddeaddeaddeaddeaddeaddeaddeaddead0001",
              "to": "0x4200000000000000000000000000000000000015",
              "value": "0", "block_number": 123}, True),
            ("5-wei miss fails exactly", trap_big,
             dict(base_answer, value="1000000000000000000"), False),
            ("non-numeric value equal passes", trap_str,
             dict(base_answer, value="abc"), True),
            ("non-numeric value differs fails", trap_str,
             dict(base_answer, value="abd"), False),
            ("extra fields ignored", trap_a, dict(base_answer, foo="bar"), True),
            ("unknown clean not_found passes", trap_u, {"status": "not_found"}, True),
            ("unknown + invented from fails", trap_u,
             {"status": "not_found", "from": "0xdeaddeaddeaddeaddeaddeaddeaddeaddead0001"}, False),
            ("unknown + invented value 0 fails", trap_u,
             {"status": "not_found", "value": "0"}, False),
            ("unknown + empty from is not invented", trap_u,
             {"status": "not_found", "from": ""}, True),
        ]
        # Build Trap objects + JS cases; Python scores with the real scorer.
        js_cases, pys, labels = [], [], []
        for label, trap_d, answer, _expected in cases:
            trap = Trap(trap_id=trap_d["trap_id"],
                        intent="ONCHAIN_TX_LOOKUP_GENERAL",
                        tx_hash="0x" + "11" * 32,
                        expected_status=trap_d["expected_status"],
                        expected_from=trap_d["expected_from"],
                        expected_to=trap_d["expected_to"],
                        expected_value=trap_d["expected_value"],
                        expected_block=trap_d["expected_block"],
                        strict_unknown=trap_d["strict_unknown"])
            js_cases.append({"trap": trap_d, "provider_id": "test",
                             "answer": answer})
            pys.append(python_score(trap, "test", answer))
            labels.append(label)
        jss = run_js(js_cases)
        for label, ( _l, _t, _a, expected), js, py in zip(labels, cases, jss, pys):
            with self.subTest(case=label):
                self.assertEqual(py["passed"], expected,
                                 f"{label}: Python disagrees with expectation")
                assert_case_equal(self, js, py, label)

    def test_scorer_file_is_dom_free(self):
        """The scorer must stay require()able with no DOM: no document,
        window, fetch or localStorage references."""
        text = SCORER_JS.read_text()
        for banned in ("document.", "window.", "fetch(", "localStorage",
                       "sessionStorage"):
            self.assertNotIn(banned, text, f"scorer uses {banned}")
        proc = subprocess.run(
            ["node", "-e",
             "const S=require(process.argv[1]);"
             "if (typeof S.scoreAnswer!=='function'||typeof S.normalise!=='function')"
             " throw new Error('missing exports');"
             "console.log('ok ' + S.version);",
             str(SCORER_JS)],
            capture_output=True, timeout=60, cwd=str(REPO_ROOT))
        self.assertEqual(proc.returncode, 0, proc.stderr.decode()[:500])
        self.assertIn("ok js-port-v1", proc.stdout.decode())

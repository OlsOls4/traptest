"""Tests for the second intent (ONCHAIN_METRIC_VERIFY_GENERAL):
metric trap loading, answer normalisation and the strict scorer.

No test touches the network: ground truth comes from the frozen
metric set on disk (traps-metric-frozen-2026-11-29.json), and the
loader is exercised against in-memory copies of it.
"""
import copy
import json
import unittest
from decimal import Decimal
from pathlib import Path

from traptest.metric import (
    BALANCE_TOLERANCE_WEI, MetricTrap, build_metric_scored_row,
    load_metric_traps, normalise_metric_answer, params_for_trap,
    score_metric_answer, validate_metric_trap_set)
from traptest.providers import PurchaseResult

REPO = Path(__file__).resolve().parent.parent
FROZEN = REPO / "traps-metric-frozen-2026-11-29.json"
FROZEN_SHA256 = ("f01d76d26b279eb654664839a5f069c1fe475bf495b6d7e570271b"
                 "0479f2022f")
VITALIK = "0xd8da6bf26964af9d7eed9e03e53415d37aa96045"
PINNED_BLOCK = 26516566


def _metric_trap(**over):
    base = {"trap_id": "m-test", "intent": "ONCHAIN_METRIC_VERIFY_GENERAL",
            "address": VITALIK, "block": PINNED_BLOCK, "chain": "ethereum",
            "metric": "balance", "category": "balance_eoa",
            "expected_balance_wei": "5799544769577317710"}
    base.update(over)
    return MetricTrap(**base)


def _correct_answer(trap):
    """A conforming provider answer for a trap (balance_gwei exact)."""
    if trap.metric == "balance":
        gwei = (Decimal(trap.expected_balance_wei) / 10 ** 9)
        return {"balance_gwei": float(gwei), "address": trap.address,
                "block": trap.block, "chain": trap.chain}
    return {"tx_count": trap.expected_tx_count, "address": trap.address,
            "block": trap.block, "chain": trap.chain}


class TestMetricTrapValidation(unittest.TestCase):
    def test_rejects_wrong_intent(self):
        with self.assertRaises(ValueError):
            _metric_trap(intent="ONCHAIN_TX_LOOKUP_GENERAL")

    def test_rejects_bad_address(self):
        with self.assertRaises(ValueError):
            _metric_trap(address="0x28c6c06298d514db089934071355e5743bf21d60c6")
        with self.assertRaises(ValueError):
            _metric_trap(address="not-an-address")

    def test_rejects_bad_chain_and_metric(self):
        with self.assertRaises(ValueError):
            _metric_trap(chain="base-sepolia")
        with self.assertRaises(ValueError):
            _metric_trap(metric="token_balance",
                         expected_balance_wei=None,
                         expected_tx_count=None)

    def test_balance_trap_needs_balance_only(self):
        with self.assertRaises(ValueError):
            _metric_trap(expected_tx_count=5)
        with self.assertRaises(ValueError):
            _metric_trap(expected_balance_wei="-1")

    def test_tx_count_trap_needs_count_only(self):
        with self.assertRaises(ValueError):
            MetricTrap(trap_id="m-x",
                       intent="ONCHAIN_METRIC_VERIFY_GENERAL",
                       address=VITALIK, block=PINNED_BLOCK,
                       chain="ethereum", metric="tx_count",
                       category="tx_count_eoa",
                       expected_balance_wei="100",
                       expected_tx_count=None)

    def test_zero_trap_rule(self):
        traps = [_metric_trap(trap_id="m1"),
                 _metric_trap(trap_id="m2",
                              expected_balance_wei="100")]
        with self.assertRaises(ValueError):
            validate_metric_trap_set(traps)
        traps.append(_metric_trap(trap_id="m3",
                                  expected_balance_wei="0"))
        validate_metric_trap_set(traps)  # no raise

    def test_params_for_trap(self):
        trap = _metric_trap()
        self.assertEqual(params_for_trap(trap),
                         {"address": VITALIK, "block": PINNED_BLOCK,
                          "chain": "ethereum", "metric": "balance"})


class TestMetricLoader(unittest.TestCase):
    def test_loads_frozen_set(self):
        doc, traps, sha = load_metric_traps(FROZEN)
        self.assertEqual(sha, FROZEN_SHA256)
        self.assertEqual(len(traps), 12)
        self.assertEqual(doc["intent"], "ONCHAIN_METRIC_VERIFY_GENERAL")
        self.assertEqual(doc["pinned_block"], PINNED_BLOCK)
        metrics = [t.metric for t in traps]
        self.assertEqual(metrics.count("balance"), 8)
        self.assertEqual(metrics.count("tx_count"), 4)
        zero = [t for t in traps
                if t.expected_balance_wei == "0"
                or t.expected_tx_count == 0]
        self.assertEqual(len(zero), 3)  # m02, m04, m11
        self.assertEqual({t.trap_id for t in zero},
                         {"m02-balance-usdc", "m04-balance-fresh",
                          "m11-txcount-fresh"})

    def test_loader_rejects_tampered_intent(self):
        doc = json.loads(FROZEN.read_text())
        doc["intent"] = "ONCHAIN_TX_LOOKUP_GENERAL"
        tmp = Path(__file__).parent / "_tmp_metric_bad.json"
        try:
            tmp.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                load_metric_traps(tmp)
        finally:
            tmp.unlink(missing_ok=True)

    def test_loader_rejects_missing_provenance(self):
        doc = json.loads(FROZEN.read_text())
        doc = copy.deepcopy(doc)
        del doc["traps"][0]["provenance"]
        tmp = Path(__file__).parent / "_tmp_metric_bad2.json"
        try:
            tmp.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                load_metric_traps(tmp)
        finally:
            tmp.unlink(missing_ok=True)

    def test_loader_rejects_provenance_block_mismatch(self):
        doc = json.loads(FROZEN.read_text())
        doc = copy.deepcopy(doc)
        doc["traps"][0]["provenance"]["block"] += 1
        tmp = Path(__file__).parent / "_tmp_metric_bad3.json"
        try:
            tmp.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                load_metric_traps(tmp)
        finally:
            tmp.unlink(missing_ok=True)


class TestMetricNormalise(unittest.TestCase):
    def test_balance_gwei_float_to_wei(self):
        norm, _ = normalise_metric_answer({"balance_gwei": 1.5})
        self.assertEqual(norm["value_wei"], "1500000000")

    def test_balance_gwei_string_to_wei(self):
        # m01 ground truth: 5799544769577317710 wei
        # = 5799544769.57731771 Gwei (5.79954476957731771 ETH).
        norm, _ = normalise_metric_answer(
            {"balance_gwei": "5799544769.57731771"})
        self.assertEqual(norm["value_wei"], "5799544769577317710")

    def test_balance_wei_hex_to_decimal(self):
        norm, _ = normalise_metric_answer({"balance_wei": "0x507c1f3d99a1754e"})
        self.assertEqual(norm["value_wei"], "5799544769577317710")

    def test_balance_eth_to_wei(self):
        norm, _ = normalise_metric_answer({"balance_eth": "5.79954476957731771"})
        self.assertEqual(norm["value_wei"], "5799544769577317710")

    def test_nonce_to_tx_count(self):
        norm, notes = normalise_metric_answer({"nonce": "5975"})
        self.assertEqual(norm["tx_count"], 5975)
        self.assertIn("nonce -> tx_count", notes)

    def test_block_number_to_block(self):
        norm, _ = normalise_metric_answer({"block_number": "0x1949c56"})
        self.assertEqual(norm["block"], PINNED_BLOCK)

    def test_missing_fields_stay_absent(self):
        norm, _ = normalise_metric_answer({})
        self.assertNotIn("value_wei", norm)
        self.assertNotIn("tx_count", norm)

    def test_input_not_mutated(self):
        ans = {"balance_gwei": 1.5, "block_number": "123"}
        normalise_metric_answer(ans)
        self.assertEqual(ans, {"balance_gwei": 1.5, "block_number": "123"})


class TestMetricScoring(unittest.TestCase):
    def test_correct_balance_answer_passes(self):
        doc, traps, _ = load_metric_traps(FROZEN)
        trap = next(t for t in traps if t.trap_id == "m01-balance-vitalik")
        norm, _ = normalise_metric_answer(_correct_answer(trap))
        score = score_metric_answer(trap, "9002", norm)
        self.assertTrue(score.passed)
        self.assertTrue(all(f.passed for f in score.fields))
        self.assertEqual({f.field for f in score.fields},
                         {"address", "block", "chain", "value"})

    def test_correct_tx_count_answer_passes(self):
        doc, traps, _ = load_metric_traps(FROZEN)
        trap = next(t for t in traps if t.trap_id == "m09-txcount-vitalik")
        norm, _ = normalise_metric_answer(_correct_answer(trap))
        self.assertTrue(score_metric_answer(trap, "9002", norm).passed)

    def test_correct_answer_via_wei_string(self):
        trap = _metric_trap()
        norm, _ = normalise_metric_answer(
            {"balance_wei": "5799544769577317710", "address": VITALIK,
             "block": PINNED_BLOCK, "chain": "ethereum"})
        self.assertTrue(score_metric_answer(trap, "9002", norm).passed)

    def test_wrong_value_fails(self):
        trap = _metric_trap()
        norm, _ = normalise_metric_answer(
            {"balance_gwei": 1.0, "address": VITALIK,
             "block": PINNED_BLOCK, "chain": "ethereum"})
        score = score_metric_answer(trap, "9002", norm)
        self.assertFalse(score.passed)
        value = next(f for f in score.fields if f.field == "value")
        self.assertFalse(value.passed)

    def test_missing_field_fails(self):
        trap = _metric_trap()
        norm, _ = normalise_metric_answer(
            {"address": VITALIK, "block": PINNED_BLOCK,
             "chain": "ethereum"})  # no balance at all
        score = score_metric_answer(trap, "9002", norm)
        self.assertFalse(score.passed)
        value = next(f for f in score.fields if f.field == "value")
        self.assertFalse(value.passed)
        self.assertIsNone(value.actual)

    def test_wrong_address_block_chain_fail(self):
        trap = _metric_trap()
        for override in ({"address": "0x" + "00" * 20},
                         {"block": PINNED_BLOCK + 1},
                         {"chain": "polygon"}):
            ans = _correct_answer(trap)
            ans.update(override)
            norm, _ = normalise_metric_answer(ans)
            self.assertFalse(
                score_metric_answer(trap, "9002", norm).passed, override)

    def test_balance_tolerance_boundary(self):
        trap = _metric_trap()
        base = int(trap.expected_balance_wei)
        for delta, want in ((BALANCE_TOLERANCE_WEI, True),
                            (BALANCE_TOLERANCE_WEI + 1, False)):
            norm, _ = normalise_metric_answer(
                {"balance_wei": str(base + delta), "address": VITALIK,
                 "block": PINNED_BLOCK, "chain": "ethereum"})
            self.assertEqual(
                score_metric_answer(trap, "9002", norm).passed, want,
                f"delta {delta}")

    def test_zero_trap_nonzero_value_fails(self):
        doc, traps, _ = load_metric_traps(FROZEN)
        trap = next(t for t in traps if t.trap_id == "m04-balance-fresh")
        norm, _ = normalise_metric_answer(
            {"balance_gwei": 0.000001, "address": trap.address,
             "block": PINNED_BLOCK, "chain": "ethereum"})
        # 0.000001 Gwei = 1000 wei: within tolerance of 0, passes —
        # the schema cannot express less. A real hallucination (a
        # whole-wei balance) must fail:
        self.assertTrue(score_metric_answer(trap, "9002", norm).passed)
        norm, _ = normalise_metric_answer(
            {"balance_gwei": 1.5, "address": trap.address,
             "block": PINNED_BLOCK, "chain": "ethereum"})
        self.assertFalse(score_metric_answer(trap, "9002", norm).passed)

    def test_tx_count_off_by_one_fails(self):
        trap = MetricTrap(trap_id="m-x",
                          intent="ONCHAIN_METRIC_VERIFY_GENERAL",
                          address=VITALIK, block=PINNED_BLOCK,
                          chain="ethereum", metric="tx_count",
                          category="tx_count_eoa", expected_tx_count=5975)
        norm, _ = normalise_metric_answer(
            {"tx_count": 5976, "address": VITALIK,
             "block": PINNED_BLOCK, "chain": "ethereum"})
        self.assertFalse(score_metric_answer(trap, "9002", norm).passed)


class TestMetricRowBuilding(unittest.TestCase):
    def test_row_shape(self):
        doc, traps, _ = load_metric_traps(FROZEN)
        trap = next(t for t in traps if t.trap_id == "m01-balance-vitalik")
        trap_dict = next(t for t in doc["traps"]
                         if t["trap_id"] == "m01-balance-vitalik")
        result = PurchaseResult(
            intent="ONCHAIN_METRIC_VERIFY_GENERAL", miner_id="9002",
            answer=_correct_answer(trap), cost_usd=0.01,
            signal_hash="abc", receipt="receipt-bytes", charged=True,
            payment_mode="escrow")
        row = build_metric_scored_row(trap, trap_dict, "9002",
                                      "ONCHAIN_METRIC_VERIFY_GENERAL", result)
        self.assertTrue(row["passed"])
        self.assertEqual(row["scoring_version"], "v1-metric")
        self.assertEqual(row["address"], VITALIK)
        self.assertEqual(row["block"], PINNED_BLOCK)
        self.assertEqual(row["metric"], "balance")
        self.assertTrue(row["receipt_present"])
        self.assertEqual(row["payment_mode"], "escrow")


if __name__ == "__main__":
    unittest.main()

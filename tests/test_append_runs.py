"""--append per-run records (Loop 3 fix for the top-level overwrite wart).

Before the fix, an --append invocation overwrote the output file's
top-level providers/ledger fields with its own values while
total_cost_usd stayed cumulative, so the metric run file contradicted
itself (total $0.12, ledger drop $0.00, providers only 71021). Every
invocation now appends one record to the file's ``runs`` list and the
top level is derived from it: providers are the union across runs,
totals are sums, the ledger before is the first run's before and the
after is the last run's after.

Fake transports only, no network, no spend. The trap set is the real
frozen file (traps-frozen-2026-11-09.json, 12 traps); answers are
served from its own expected values, so rows are genuine scored rows
against a fixed set — only the transport is fake.
"""
import base64
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from eth_account import Account

from traptest.providers import TransportHTTPError, _HttpResponse
from traptest.run import main

INTENT = "ONCHAIN_TX_LOOKUP_GENERAL"
TODAY = date(2026, 11, 28)
PAY_TO = "0x3624EB012B5E998BB57B6bE6C9Cfc9c4bc5eb99b"
ASSET = "0xcc194e1a843B658526D0D5C431f670028582Ae17"
DIAMOND = "0x72a70e949362670bf8bcead24efc5b8f950aa08b"
USDC_SEPOLIA = "0xcc194e1a843B658526D0D5C431f670028582Ae17"


def _json_body(obj):
    return json.dumps(obj).encode("utf-8")


def _b64(obj):
    return base64.b64encode(json.dumps(obj).encode()).decode()


def _template(amount_atomic="10000"):
    return ("Telegraph Escrow Payment\n\nWallet: {from}\n"
            f"Pay To: {DIAMOND.lower()}\n"
            "Network: eip155:11155111\n"
            f"Amount: {amount_atomic} uUSDC\n"
            "Resource: /v1/ask/8453\nNonce: {nonce}\n"
            "Valid After: {validAfter}\nValid Before: {validBefore}")


def _escrow_challenge_envelope():
    env = {"x402Version": 2, "accepts": [
        {"scheme": "exact", "network": "eip155:84532", "amount": "10000",
         "asset": "0x036CbD53842c5426634e7929541eC2318f3dCF7e",
         "payTo": "0xC0A3FB6d3F1f4B54617d29ffbdA4663Af5F96e2e",
         "extra": {"name": "USDC", "version": "2"}},
        {"scheme": "escrow", "network": "eip155:11155111", "amount": "10000",
         "payTo": DIAMOND, "extra": {"message": _template()}}]}
    return _b64(env)


class _BaseFake:
    """Catalogue + 402-then-serve asks; answers from the trap file."""

    def __init__(self, by_tx):
        self.by_tx = by_tx
        self.calls = []

    def _miners(self):
        return _HttpResponse(200, _json_body({"miners": [
            {"id": "9002", "name": "TxLens", "cost_per_call": "0.00"},
            {"id": "8453", "name": "Truvian", "cost_per_call": "0.00"},
        ]}), {"Content-Type": "application/json"})

    def _answer(self, params):
        trap = self.by_tx[params["tx_hash"]]
        if trap["expected_status"] == "not_found":
            return {"status": "not_found"}
        return {"status": trap["expected_status"],
                "from": trap["expected_from"],
                "to": trap["expected_to"],
                "value": trap["expected_value"],
                "block": trap["expected_block"]}


class X402Fake(_BaseFake):
    """Body-fallback 402 (test_runner.py shape) + X-TELEGRAPH-RECEIPT."""

    def __call__(self, method, url, body, headers):
        self.calls.append((method, url, dict(headers or {}), body))
        if method == "GET" and url.endswith(f"/intents/{INTENT}/miners"):
            return self._miners()
        if method == "POST" and "/v1/ask/" in url:
            miner = url.rsplit("/ask/", 1)[1]
            paid = any(k.lower() in ("x-payment", "payment-signature")
                       for k in (headers or {}))
            if not paid:
                raise TransportHTTPError(402, _json_body(
                    {"amount_usd": 0.01, "payTo": PAY_TO,
                     "asset": ASSET, "network": "eip155:11155111"}), {})
            params = json.loads(body.decode("utf-8"))["params"]
            return _HttpResponse(200, _json_body(
                {"answer": self._answer(params), "cost_usd": 0.01,
                 "signal_hash": "mock-sig-" + miner}),
                {"Content-Type": "application/json",
                 "X-TELEGRAPH-RECEIPT": "mock-receipt-" + miner})
        raise AssertionError(f"unexpected call {method} {url}")


class EscrowFake(_BaseFake):
    """Header-envelope 402 (test_escrow.py shape) + X-PAYMENT-RESPONSE."""

    def __init__(self, by_tx, payer):
        super().__init__(by_tx)
        self.payer = payer

    def __call__(self, method, url, body, headers):
        self.calls.append((method, url, dict(headers or {}), body))
        if method == "GET" and url.endswith(f"/intents/{INTENT}/miners"):
            return self._miners()
        if method == "POST" and "/v1/ask/" in url:
            paid = any(k.lower() == "x-payment" for k in (headers or {}))
            if not paid:
                raise TransportHTTPError(
                    402, _json_body({"error": "payment required"}),
                    {"Payment-Required": _escrow_challenge_envelope()})
            params = json.loads(body.decode("utf-8"))["params"]
            receipt = _b64({"receipt_hash": "0x" + "3c" * 32,
                            "rail": "escrow", "payer": self.payer,
                            "miner": "6194", "intent": INTENT,
                            "amount_uusdc": "10000", "epoch_id": 75,
                            "settlement": "epoch", "chain": "telegraph"})
            return _HttpResponse(200, _json_body(
                {"answer": self._answer(params), "cost_usd": 0.01,
                 "signal_hash": "mock-sig-escrow"}),
                {"Content-Type": "application/json",
                 "X-PAYMENT-RESPONSE": receipt})
        raise AssertionError(f"unexpected call {method} {url}")


class AppendRunsTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.marker = self.dir / "LIVE-ACTIVATED"
        self.marker.write_text("activated")
        self.key = self.dir / "burner.key"
        self.key.write_text("0x" + Account.create().key.hex())
        root = Path(__file__).resolve().parent.parent
        self.traps_path = root / "traps-frozen-2026-11-09.json"
        self.traps_sha256 = hashlib.sha256(
            self.traps_path.read_bytes()).hexdigest()
        self.by_tx = {t["tx_hash"]: t for t in
                      json.loads(self.traps_path.read_text())["traps"]}
        self.out = self.dir / "results" / "run.json"
        self.out.parent.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def _args(self, extra=None, payment="x402"):
        args = ["--marker", str(self.marker),
                "--traps", str(self.traps_path),
                "--key", str(self.key),
                "--out", str(self.out),
                "--payment", payment]
        return args + (extra or [])

    def _run_x402(self, extra=None, transport=None):
        transport = transport if transport is not None else X402Fake(self.by_tx)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(self._args(extra), today=TODAY, transport=transport,
                        balance_reader=lambda addr: (30.0, 0.05),
                        receipt_verifier=lambda rows: (0, len(rows)))
        return code, transport


class TestAppendAccumulatesRuns(AppendRunsTestBase):
    """Append-then-append preserves both runs' totals and providers."""

    def test_two_appends_union_providers_and_sum_totals(self):
        code1, _ = self._run_x402(["--providers", "9002", "--append"])
        self.assertEqual(code1, 0)
        code2, _ = self._run_x402(["--providers", "8453", "--append"])
        self.assertEqual(code2, 0)
        doc = json.loads(self.out.read_text())
        self.assertEqual(len(doc["scores"]), 24)
        # Per-run records: one per invocation, in order.
        self.assertEqual(len(doc["runs"]), 2)
        self.assertEqual(doc["runs"][0]["provider_ids"], ["9002"])
        self.assertEqual(doc["runs"][1]["provider_ids"], ["8453"])
        self.assertEqual(doc["runs"][0]["cost_usd"], 0.12)
        self.assertEqual(doc["runs"][1]["cost_usd"], 0.12)
        self.assertEqual(doc["run_ids"],
                         [r["run_id"] for r in doc["runs"]])
        # Top level is the union / sum, not the last run alone.
        self.assertEqual(doc["provider_ids"], ["9002", "8453"])
        self.assertEqual(doc["providers"],
                         {"9002": "TxLens", "8453": "Truvian"})
        self.assertEqual(doc["total_cost_usd"], 0.24)
        self.assertEqual(doc["total_cost_usd"],
                         round(sum(r["cost_usd"] for r in doc["runs"]), 4))
        self.assertEqual(doc["total_cost_usd"],
                         round(sum(r["cost_usd"] or 0
                                   for r in doc["scores"]), 4))

    def test_append_with_no_new_pairs_still_records_run(self):
        code1, _ = self._run_x402(["--providers", "9002,8453", "--append"])
        self.assertEqual(code1, 0)
        code2, t2 = self._run_x402(["--providers", "9002,8453", "--append"])
        self.assertEqual(code2, 0)
        self.assertEqual(t2.posts if hasattr(t2, "posts") else
                         [c for c in t2.calls if c[0] == "POST"], [])
        doc = json.loads(self.out.read_text())
        self.assertEqual(len(doc["scores"]), 24)
        self.assertEqual(len(doc["runs"]), 2)
        self.assertEqual(doc["runs"][1]["cost_usd"], 0.0)
        self.assertEqual(doc["runs"][1]["rows"], 0)
        self.assertEqual(doc["total_cost_usd"], 0.24)
        self.assertEqual(doc["provider_ids"], ["9002", "8453"])

    def test_append_onto_legacy_file_synthesises_prior_run(self):
        # A pre-fix file: no "runs", top level mixes a cumulative
        # total with last-run providers.
        scores = [{"trap_id": t["trap_id"], "provider_id": "9002",
                   "passed": True, "cost_usd": 0.01}
                  for t in json.loads(self.traps_path.read_text())["traps"]]
        self.out.write_text(json.dumps({
            "data_kind": "LIVE", "run": "run-legacy",
            "run_ids": ["run-legacy"],
            "traps_sha256": self.traps_sha256,
            "provider_ids": ["9002"], "providers": {"9002": "TxLens"},
            "total_cost_usd": 0.12, "escrow_credit_usd": 0,
            "scores": scores}))
        code, _ = self._run_x402(["--providers", "8453", "--append"])
        self.assertEqual(code, 0)
        doc = json.loads(self.out.read_text())
        self.assertEqual(len(doc["runs"]), 2)
        self.assertTrue(doc["runs"][0]["synthesised_from_legacy_top_level"])
        self.assertEqual(doc["runs"][0]["cost_usd"], 0.12)
        self.assertEqual(doc["runs"][1]["provider_ids"], ["8453"])
        self.assertEqual(doc["provider_ids"], ["9002", "8453"])
        self.assertEqual(doc["total_cost_usd"], 0.24)
        self.assertEqual(len(doc["scores"]), 24)


class TestEscrowAppendAccumulatesLedger(AppendRunsTestBase):
    """Escrow --append: ledger before/after/drop are summed across runs.

    Replays the metric run's shape (two runs, $0.12 each, ledger
    $0.68 -> $0.56 -> $0.44) with fake transport: the old code would
    have reported drop $0.12 and before $0.56 (run 2 alone) against
    total $0.24."""

    def test_escrow_ledger_totals_sum_across_runs(self):
        from traptest.x402 import make_escrow_provider
        key_text = self.key.read_text().strip()
        provider = make_escrow_provider(key_text)
        payer = Account.from_key(key_text).address
        available = iter([680000, 560000, 560000, 440000])

        def ledger_reader(addr):
            return {"available": next(available), "deposited": 1500000,
                    "unbilled": 0}

        for providers in ("9002", "8453"):
            transport = EscrowFake(self.by_tx, payer)
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main(
                    self._args(["--providers", providers, "--append"],
                               payment="escrow"),
                    today=TODAY, transport=transport,
                    payment_provider=provider,
                    balance_reader=lambda addr: (26.98, 0.05),
                    receipt_verifier=lambda rows: (0, len(rows)),
                    ledger_reader=ledger_reader)
            self.assertEqual(code, 0, err.getvalue())
        doc = json.loads(self.out.read_text())
        self.assertEqual(len(doc["runs"]), 2)
        self.assertEqual(doc["runs"][0]["escrow_ledger_before_usdc"], 0.68)
        self.assertEqual(doc["runs"][0]["escrow_ledger_after_usdc"], 0.56)
        self.assertEqual(doc["runs"][0]["escrow_ledger_drop_usdc"], 0.12)
        self.assertEqual(doc["runs"][1]["escrow_ledger_before_usdc"], 0.56)
        self.assertEqual(doc["runs"][1]["escrow_ledger_after_usdc"], 0.44)
        self.assertEqual(doc["runs"][1]["escrow_ledger_drop_usdc"], 0.12)
        self.assertTrue(doc["runs"][0]["receipt_verified_ledger"])
        self.assertTrue(doc["runs"][1]["receipt_verified_ledger"])
        # Top level: first before, last after, summed drop == total.
        self.assertEqual(doc["total_cost_usd"], 0.24)
        self.assertEqual(doc["escrow_ledger_before_usdc"], 0.68)
        self.assertEqual(doc["escrow_ledger_after_usdc"], 0.44)
        self.assertEqual(doc["escrow_ledger_drop_usdc"], 0.24)
        self.assertEqual(doc["escrow_ledger_run_billed_usdc"], 0.24)
        self.assertTrue(doc["receipt_verified_ledger"])
        self.assertEqual(doc["provider_ids"], ["9002", "8453"])


class TestLegacyMissingDropBilled(AppendRunsTestBase):
    """Loop 10: a pre-fix file that recorded a ledger before/after but
    left drop/billed as None (live case: truvian-refresh-2026-11-28.json,
    $0.30 -> $0.18, drop/billed None). Before the fix, appending a
    no-new-pairs run onto such a file re-contradicted it: top level
    read total $0.12, drop $0.12, billed $0.00. The synthesis now
    derives the missing figures (drop from before-minus-after; billed
    from the drop when escrow credit is $0.00), and the top-level
    billed/credit figures are all-or-omit instead of subset sums."""

    def _legacy_truvian_refresh_shape(self, credit=0.0):
        scores = [{"trap_id": t["trap_id"], "provider_id": "8453",
                   "passed": True, "cost_usd": 0.01}
                  for t in json.loads(self.traps_path.read_text())["traps"]]
        self.out.write_text(json.dumps({
            "data_kind": "LIVE", "run": "run-20261128T210333Z-e9ba6b",
            "run_ids": ["run-20261128T210333Z-e9ba6b"],
            "traps_sha256": self.traps_sha256,
            "provider_ids": ["8453"], "providers": {"8453": "Truvian"},
            "total_cost_usd": 0.12, "escrow_credit_usd": credit,
            "escrow_ledger_before_usdc": 0.30,
            "escrow_ledger_after_usdc": 0.18,
            "escrow_ledger_drop_usdc": None,
            "escrow_ledger_run_billed_usdc": None,
            "escrow_ledger_run_credit_usdc": None,
            "escrow_ledger_unbilled_usdc": 0.12,
            "receipt_verified_ledger": True,
            "burner_balance_before_usdc": 27.98,
            "burner_balance_after_usdc": 27.98,
            "scores": scores}))

    def _append_noop_escrow(self):
        from traptest.x402 import make_escrow_provider
        key_text = self.key.read_text().strip()
        provider = make_escrow_provider(key_text)
        payer = Account.from_key(key_text).address
        available = iter([180000, 180000])

        def ledger_reader(addr):
            return {"available": next(available), "deposited": 1500000,
                    "unbilled": 0}

        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(
                self._args(["--providers", "8453", "--append"],
                           payment="escrow"),
                today=TODAY, transport=EscrowFake(self.by_tx, payer),
                payment_provider=provider,
                balance_reader=lambda addr: (27.98, 0.05),
                receipt_verifier=lambda rows: (0, len(rows)),
                ledger_reader=ledger_reader)
        return code, err.getvalue()

    def test_append_onto_legacy_missing_drop_billed_stays_consistent(self):
        self._legacy_truvian_refresh_shape(credit=0.0)
        code, err = self._append_noop_escrow()
        self.assertEqual(code, 0, err)
        doc = json.loads(self.out.read_text())
        self.assertEqual(len(doc["runs"]), 2)
        synth = doc["runs"][0]
        self.assertTrue(synth["synthesised_from_legacy_top_level"])
        self.assertEqual(synth["escrow_ledger_drop_usdc"], 0.12)
        self.assertEqual(synth["escrow_ledger_billed_usdc"], 0.12)
        self.assertEqual(synth["synthesised_derived_fields"],
                         ["escrow_ledger_drop_usdc",
                          "escrow_ledger_run_billed_usdc",
                          "escrow_ledger_run_credit_usdc"])
        # Top level: total == drop == billed, not billed $0.00.
        self.assertEqual(doc["total_cost_usd"], 0.12)
        self.assertEqual(doc["escrow_ledger_drop_usdc"], 0.12)
        self.assertEqual(doc["escrow_ledger_run_billed_usdc"], 0.12)
        self.assertEqual(doc["escrow_ledger_before_usdc"], 0.30)
        self.assertEqual(doc["escrow_ledger_after_usdc"], 0.18)

    def test_nonzero_credit_leaves_billed_unknown_not_zero(self):
        # With non-zero escrow credit the split of the drop between
        # billed and credit is genuinely ambiguous, so billed must
        # stay unknown — and the top level must carry None rather
        # than assert the new run's $0.00 as the file total.
        self._legacy_truvian_refresh_shape(credit=0.01)
        code, err = self._append_noop_escrow()
        self.assertEqual(code, 0, err)
        doc = json.loads(self.out.read_text())
        synth = doc["runs"][0]
        self.assertEqual(synth["escrow_ledger_drop_usdc"], 0.12)
        self.assertIsNone(synth["escrow_ledger_billed_usdc"])
        self.assertEqual(synth["synthesised_derived_fields"],
                         ["escrow_ledger_drop_usdc",
                          "escrow_ledger_run_credit_usdc"])
        self.assertEqual(doc["total_cost_usd"], 0.12)
        self.assertEqual(doc["escrow_ledger_drop_usdc"], 0.12)
        # Billed is unknown, not $0.00: the key carries None (the
        # legacy file's own value), never the new run's $0.00 as a
        # file total.
        self.assertIsNone(doc.get("escrow_ledger_run_billed_usdc"))


if __name__ == "__main__":
    unittest.main()

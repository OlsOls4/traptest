"""Escrow-rail tests — fake transport only, no network, no spend.

The escrow rail is the only payment rail that works on the live 402
(28 Nov 2026), and it had zero tests before this file. Every test
here uses a fresh in-test key (never persisted) and a fake transport.
The fixtures mirror the live 402 captured 28 Nov 2026 ~21:20 UTC
(unpaid POST /v1/ask/8453 — see loop-1-live-402-capture.json):
escrow payTo is the ledger diamond 0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b,
network eip155:11155111, amount "10000" uUSDC, template with the four
placeholders {from}/{nonce}/{validAfter}/{validBefore} plus literal
"Pay To:" / "Amount:" lines.
"""
import base64
import hashlib
import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from traptest.providers import (
    DirectAskClient, PaymentRequiredError, SpendCapRefusedError,
    TransportHTTPError, _HttpResponse, parse_402_challenge)

INTENT = "ONCHAIN_TX_LOOKUP_GENERAL"
TODAY = date(2026, 11, 28)
DIAMOND = "0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b"
EXACT_PAY_TO = "0xC0A3FB6d3F1f4B54617d29ffbdA4663Af5F96e2e"
USDC_SEPOLIA = "0xcc194e1a843B658526D0D5C431f670028582Ae17"
USDC_BASE = "0x036CbD53842c5426634e7929541eC2318f3dCF7e"


def _template(amount_atomic="10000"):
    # Mirrors the live template verbatim in shape: four placeholders
    # plus literal Pay To / Amount lines naming the diamond + amount.
    return ("Telegraph Escrow Payment\n\nWallet: {from}\n"
            f"Pay To: {DIAMOND.lower()}\n"
            "Network: eip155:11155111\n"
            f"Amount: {amount_atomic} uUSDC\n"
            "Resource: /v1/ask/8453\nNonce: {nonce}\n"
            "Valid After: {validAfter}\nValid Before: {validBefore}")


def _escrow_entry(**over):
    entry = {"scheme": "escrow", "network": "eip155:11155111",
             "amount": "10000", "payTo": DIAMOND,
             "extra": {"message": _template()}}
    entry.update(over)
    return entry


def _exact_entry(**over):
    entry = {"scheme": "exact", "network": "eip155:84532",
             "amount": "10000", "asset": USDC_BASE, "payTo": EXACT_PAY_TO,
             "extra": {"name": "USDC", "version": "2"}}
    entry.update(over)
    return entry


def _challenge(**escrow_over):
    return {"raw": {"accepts": [_exact_entry(), _escrow_entry(**escrow_over)]}}


def _json_body(obj):
    return json.dumps(obj).encode("utf-8")


def _b64(obj):
    return base64.b64encode(json.dumps(obj).encode()).decode()


class FakeTransport:
    """Scripted (method, path-suffix) fake transport; records calls."""

    def __init__(self, handlers):
        self.handlers = handlers
        self.calls = []

    def __call__(self, method, url, body, headers):
        self.calls.append((method, url, dict(headers or {}), body))
        for pred, fn in self.handlers:
            if pred(method, url):
                return fn(method, url, body, headers)
        raise AssertionError(f"unexpected call {method} {url}")

    @property
    def posts(self):
        return [c for c in self.calls if c[0] == "POST"]


def _is_miners_8453(method, url):
    return method == "GET" and url.endswith(f"/intents/{INTENT}/miners")


def _is_ask_8453(method, url):
    return method == "POST" and url.endswith("/v1/ask/8453")


def _catalogue_8453(method, url, body, headers):
    return _HttpResponse(200, _json_body({"miners": [
        {"id": "8453", "name": "Truvian", "cost_per_call": "0.00"}]}),
        {"Content-Type": "application/json"})


def _escrow_receipt(payer):
    return _b64({"receipt_hash": "0x" + "3c" * 32, "rail": "escrow",
                 "payer": payer, "miner": "6194", "intent": INTENT,
                 "amount_uusdc": "10000", "epoch_id": 75,
                 "settlement": "epoch", "chain": "telegraph"})


def _402_header_envelope(amount_atomic="10000"):
    env = {"x402Version": 2,
           "accepts": [_exact_entry(amount=amount_atomic),
                       _escrow_entry(amount=amount_atomic,
                                     extra={"message": _template(amount_atomic)})]}
    return _b64(env)


class TestEscrowProvider(unittest.TestCase):
    """Provider-level: signing shape + every refusal branch."""

    def _provider(self):
        from eth_account import Account
        key = Account.create().key
        from traptest.x402 import make_escrow_provider
        provider = make_escrow_provider(key)
        return provider, Account.from_key(key).address

    def test_signs_live_challenge_shape(self):
        from eth_account import Account
        from eth_account.messages import encode_defunct
        provider, payer = self._provider()
        headers = provider(_challenge())
        self.assertIn("X-PAYMENT", headers)
        self.assertNotIn("PAYMENT-SIGNATURE", headers)
        envelope = json.loads(base64.b64decode(headers["X-PAYMENT"]))
        self.assertEqual(envelope["x402Version"], 2)
        self.assertEqual(envelope["scheme"], "escrow")
        self.assertEqual(envelope["network"], "eip155:11155111")
        auth = envelope["payload"]["authorization"]
        self.assertEqual(auth["from"], payer)
        self.assertEqual(auth["to"], DIAMOND)
        self.assertEqual(auth["value"], "10000")
        self.assertEqual(len(auth["nonce"]), 66)  # "0x" + 64 hex
        self.assertEqual(int(auth["validBefore"]) - int(auth["validAfter"]), 70)
        now = int(time.time())
        self.assertLessEqual(int(auth["validAfter"]), now)
        self.assertGreaterEqual(int(auth["validBefore"]), now)
        # Signature recovery: rebuild the message exactly as the node
        # would and verify the signature against it.
        message = (_template()
                   .replace("{from}", payer.lower())
                   .replace("{nonce}", auth["nonce"])
                   .replace("{validAfter}", auth["validAfter"])
                   .replace("{validBefore}", auth["validBefore"]))
        recovered = Account.recover_message(
            encode_defunct(text=message),
            signature=bytes.fromhex(envelope["payload"]["signature"][2:]))
        self.assertEqual(recovered, payer)

    def test_refuses_escrow_without_pay_to(self):
        provider, _ = self._provider()
        entry = _escrow_entry()
        del entry["payTo"]
        with self.assertRaises(ValueError) as ctx:
            provider({"raw": {"accepts": [_exact_entry(), entry]}})
        self.assertIn("payTo", str(ctx.exception))

    def test_refuses_escrow_amount_above_ceiling(self):
        provider, _ = self._provider()
        with self.assertRaises(ValueError) as ctx:
            provider(_challenge(amount="60000",
                                extra={"message": _template("60000")}))
        self.assertIn("ceiling", str(ctx.exception))
        # Boundary: exactly $0.05 signs, value 50000 uUSDC.
        headers = provider(_challenge(amount="50000",
                                      extra={"message": _template("50000")}))
        envelope = json.loads(base64.b64decode(headers["X-PAYMENT"]))
        self.assertEqual(
            envelope["payload"]["authorization"]["value"], "50000")

    def test_refuses_escrow_wrong_network(self):
        provider, _ = self._provider()
        with self.assertRaises(ValueError) as ctx:
            provider(_challenge(network="eip155:84532"))
        self.assertIn("eip155:11155111", str(ctx.exception))

    def test_refuses_escrow_tampered_pay_to(self):
        provider, _ = self._provider()
        with self.assertRaises(ValueError) as ctx:
            provider(_challenge(
                payTo="0x000000000000000000000000000000000000dEaD"))
        self.assertIn("ledger diamond", str(ctx.exception))

    def test_refuses_escrow_without_message_template(self):
        provider, _ = self._provider()
        with self.assertRaises(ValueError) as ctx:
            provider(_challenge(extra={}))
        self.assertIn("message", str(ctx.exception))

    def test_refuses_escrow_without_amount(self):
        provider, _ = self._provider()
        entry = _escrow_entry()
        del entry["amount"]
        with self.assertRaises(ValueError):
            provider({"raw": {"accepts": [_exact_entry(), entry]}})

    def test_refuses_escrow_without_escrow_entry(self):
        provider, _ = self._provider()
        with self.assertRaises(ValueError) as ctx:
            provider({"raw": {"accepts": [_exact_entry()]}})
        self.assertIn("escrow", str(ctx.exception))

    def test_refuses_template_with_leftover_placeholder(self):
        # A placeholder the code does not substitute ({chainId}) must
        # fail closed, never sign a message with literal braces.
        provider, _ = self._provider()
        bad = _template() + "\nChain: {chainId}"
        with self.assertRaises(ValueError) as ctx:
            provider(_challenge(extra={"message": bad}))
        self.assertIn("chainId", str(ctx.exception))

    def test_template_with_to_value_placeholders_is_substituted(self):
        # {to}/{value} in the template are substituted (not left over):
        # the signed message must name the diamond payee + amount.
        from eth_account import Account
        from eth_account.messages import encode_defunct
        provider, payer = self._provider()
        tmpl = ("Pay {to} amount {value} from {from} nonce {nonce} "
                "after {validAfter} before {validBefore}")
        headers = provider(_challenge(extra={"message": tmpl}))
        envelope = json.loads(base64.b64decode(headers["X-PAYMENT"]))
        auth = envelope["payload"]["authorization"]
        message = (tmpl.replace("{from}", payer.lower())
                   .replace("{to}", DIAMOND)
                   .replace("{value}", "10000")
                   .replace("{nonce}", auth["nonce"])
                   .replace("{validAfter}", auth["validAfter"])
                   .replace("{validBefore}", auth["validBefore"]))
        self.assertIn(DIAMOND, message)
        self.assertNotIn("{", message)
        recovered = Account.recover_message(
            encode_defunct(text=message),
            signature=bytes.fromhex(envelope["payload"]["signature"][2:]))
        self.assertEqual(recovered, payer)

    def test_escrow_entry_with_price_spelling_signs(self):
        # The 1 Nov body shape carries only "price": "$0.01", no
        # "amount" — the provider parses the price spelling and signs
        # value "10000" (this is what lets the body-fallback 402 feed
        # the escrow rail at all).
        provider, _ = self._provider()
        entry = _escrow_entry()
        del entry["amount"]
        entry["price"] = "$0.01"
        headers = provider({"raw": {"accepts": [_exact_entry(), entry]}})
        envelope = json.loads(base64.b64decode(headers["X-PAYMENT"]))
        self.assertEqual(
            envelope["payload"]["authorization"]["value"], "10000")

    def test_refuses_non_integer_atomic_amount(self):
        provider, _ = self._provider()
        with self.assertRaises(ValueError):
            provider(_challenge(amount="10000.0"))

    def test_refuses_wrong_token_when_challenge_names_one(self):
        # The live escrow entry names no asset (no check possible);
        # a challenge that DOES name a token must name the accepted
        # USDC, not Circle faucet USDC.
        provider, _ = self._provider()
        with self.assertRaises(ValueError):
            provider(_challenge(
                asset="0x1c7d4b196cb0c7b01d743fbc6116a902379c7238"))
        headers = provider(_challenge(asset=USDC_SEPOLIA))
        self.assertIn("X-PAYMENT", headers)

    def test_refuses_template_missing_core_placeholder(self):
        provider, _ = self._provider()
        tmpl = _template().replace("{nonce}", "FIXED-NONCE")
        with self.assertRaises(ValueError) as ctx:
            provider(_challenge(extra={"message": tmpl}))
        self.assertIn("nonce", str(ctx.exception))


class TestEscrowBuyEndToEnd(unittest.TestCase):
    """§3.1: fake-transport escrow buy — 402, sign, X-PAYMENT, receipt."""

    def test_escrow_buy_end_to_end_fake_transport(self):
        import base64 as _b64mod
        from eth_account import Account
        from eth_account.messages import encode_defunct
        from traptest.x402 import make_escrow_provider

        key = Account.create().key
        payer = Account.from_key(key).address
        answer = {"status": "confirmed", "from": "0xaaa", "to": "0xbbb",
                  "value": "100", "block": 123}

        def ask(method, url, body, headers):
            paid = any(k.lower() == "x-payment" for k in (headers or {}))
            if not paid:
                raise TransportHTTPError(
                    402, _json_body({"error": "payment required"}),
                    {"Payment-Required": _402_header_envelope()})
            self.assertNotIn("PAYMENT-SIGNATURE", headers)
            return _HttpResponse(200, _json_body(
                {"answer": answer, "cost_usd": 0.01,
                 "signal_hash": "mock-sig-1"}),
                {"Content-Type": "application/json",
                 "X-PAYMENT-RESPONSE": _escrow_receipt(payer)})

        t = FakeTransport([(_is_miners_8453, _catalogue_8453),
                           (_is_ask_8453, ask)])
        client = DirectAskClient(transport=t,
                                 payment_provider=make_escrow_provider(key),
                                 payment_mode="escrow")
        res = client.buy_result(INTENT, "8453", {"tx_hash": "0x" + "11" * 32})
        posts = t.posts
        self.assertEqual(len(posts), 2)  # 402 challenge, then paid retry
        first_headers = posts[0][2]
        self.assertFalse(any(k.lower() in ("x-payment", "payment-signature")
                             for k in first_headers))  # no spend before 402
        second_headers = posts[1][2]
        self.assertTrue(any(k.lower() == "x-payment" for k in second_headers))
        envelope = json.loads(_b64mod.b64decode(
            [v for k, v in second_headers.items()
             if k.lower() == "x-payment"][0]))
        self.assertEqual(envelope["scheme"], "escrow")
        self.assertEqual(envelope["network"], "eip155:11155111")
        auth = envelope["payload"]["authorization"]
        self.assertEqual(auth["from"], payer)
        self.assertEqual(auth["to"], DIAMOND)
        self.assertEqual(auth["value"], "10000")
        self.assertEqual(int(auth["validBefore"]) - int(auth["validAfter"]), 70)
        message = (_template()
                   .replace("{from}", payer.lower())
                   .replace("{nonce}", auth["nonce"])
                   .replace("{validAfter}", auth["validAfter"])
                   .replace("{validBefore}", auth["validBefore"]))
        recovered = Account.recover_message(
            encode_defunct(text=message),
            signature=bytes.fromhex(envelope["payload"]["signature"][2:]))
        self.assertEqual(recovered, payer)
        self.assertTrue(res.charged)
        self.assertEqual(res.cost_usd, 0.01)
        self.assertEqual(res.payment_mode, "escrow")
        self.assertTrue(res.receipt_present)
        receipt = json.loads(_b64mod.b64decode(res.receipt))
        self.assertEqual(receipt["rail"], "escrow")
        self.assertEqual(receipt["amount_uusdc"], "10000")
        self.assertEqual(receipt["miner"], "6194")
        self.assertEqual(res.escrow_entry["payTo"], DIAMOND)
        self.assertEqual(res.escrow_entry["network"], "eip155:11155111")


class TestBodyFallback402(unittest.TestCase):
    """§3.3: a body-only 402 must still feed the escrow provider."""

    def test_body_fallback_402_preserves_escrow_accepts(self):
        live = {
            "error": "payment required",
            "accepts": [
                {"scheme": "exact", "price": "$0.01",
                 "network": "eip155:84532",
                 "payTo": "0xC0A3FB6d3F1f4B54617d29ffbdA4663Af5F96e2e"},
                {"scheme": "escrow", "price": "$0.01",
                 "network": "eip155:11155111", "payTo": DIAMOND,
                 "extra": {"message": _template()}},
            ],
        }
        ch = parse_402_challenge(402, _json_body(live), {})
        self.assertEqual(ch["amount_usd"], 0.01)
        escrow = [e for e in ch["raw"]["accepts"]
                  if e.get("scheme") == "escrow"]
        self.assertEqual(len(escrow), 1)
        self.assertEqual(escrow[0]["payTo"], DIAMOND)
        self.assertEqual(escrow[0]["amount"], "10000")  # normalised
        # And the escrow provider can actually sign from that raw.
        from eth_account import Account
        from traptest.x402 import make_escrow_provider
        headers = make_escrow_provider(Account.create().key)(ch)
        self.assertIn("X-PAYMENT", headers)

    def test_body_fallback_escrow_only_amount_is_atomic(self):
        ch = parse_402_challenge(402, _json_body(
            {"accepts": [{"scheme": "escrow", "amount": "10000",
                          "network": "eip155:11155111", "payTo": DIAMOND,
                          "extra": {"message": _template()}}]}), {})
        self.assertEqual(ch["amount_usd"], 0.01)
        self.assertEqual(ch["scheme"], "escrow")


# ---------------------------------------------------------------------------
# Run-level tests (run.main with injected fake transport + stubbed
# balance/ledger readers). Trap answers come from the frozen trap file's
# own ground truth, so every served call is charged $0.01.
# ---------------------------------------------------------------------------

def _frozen_traps():
    root = Path(__file__).resolve().parent.parent
    doc = json.loads((root / "traps-frozen-2026-11-09.json").read_text())
    return doc


class EscrowRunTransport(FakeTransport):
    """Serves frozen-trap answers over escrow; 402 first, then 200."""

    def __init__(self, payer, mode="serve", fail_tx=None):
        self.payer = payer
        self.mode = mode  # "serve" | "cap" (402 $0.02) | "ceiling" (402 $0.06)
        self.fail_tx = fail_tx  # tx_hash served as garbage 200 body
        self.doc = _frozen_traps()
        self.by_tx = {t["tx_hash"]: t for t in self.doc["traps"]}
        super().__init__([(self._is_miners, self._miners),
                          (self._is_ask, self._ask)])

    @staticmethod
    def _is_miners(method, url):
        return method == "GET" and url.endswith(f"/intents/{INTENT}/miners")

    @staticmethod
    def _is_ask(method, url):
        return method == "POST" and "/v1/ask/" in url

    def _miners(self, method, url, body, headers):
        return _HttpResponse(200, _json_body({"miners": [
            {"id": "8453", "name": "Truvian", "cost_per_call": "0.00"}]}),
            {"Content-Type": "application/json"})

    def _ask(self, method, url, body, headers):
        paid = any(k.lower() == "x-payment" for k in (headers or {}))
        params = json.loads(body.decode("utf-8"))["params"]
        trap = self.by_tx[params["tx_hash"]]
        if self.mode == "cap":
            raise TransportHTTPError(402, _json_body(
                {"amount_usd": 0.02, "payTo": DIAMOND,
                 "asset": USDC_SEPOLIA, "network": "eip155:11155111"}), {})
        if self.mode == "ceiling":
            raise TransportHTTPError(402, _json_body(
                {"amount_usd": 0.06, "payTo": DIAMOND,
                 "asset": USDC_SEPOLIA, "network": "eip155:11155111"}), {})
        if not paid:
            raise TransportHTTPError(
                402, _json_body({"error": "payment required"}),
                {"Payment-Required": _402_header_envelope()})
        if self.fail_tx and params["tx_hash"] == self.fail_tx:
            return _HttpResponse(200, b"NOT JSON {{{ garbage", {})
        if trap["expected_status"] == "not_found":
            answer = {"status": "not_found"}
        else:
            answer = {"status": trap["expected_status"],
                      "from": trap["expected_from"],
                      "to": trap["expected_to"],
                      "value": trap["expected_value"],
                      "block": trap["expected_block"]}
        return _HttpResponse(200, _json_body(
            {"answer": answer, "cost_usd": 0.01,
             "signal_hash": "mock-sig-8453"}),
            {"Content-Type": "application/json",
             "X-PAYMENT-RESPONSE": _escrow_receipt(self.payer)})


class EscrowRunTestBase(unittest.TestCase):
    def setUp(self):
        from eth_account import Account
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.marker = self.dir / "LIVE-ACTIVATED"
        self.marker.write_text("activated")
        self.key = self.dir / "burner.key"
        self.key.write_text("0x" + Account.create().key.hex())
        self.payer = Account.from_key(self.key.read_text().strip()).address
        root = Path(__file__).resolve().parent.parent
        self.traps_path = root / "traps-frozen-2026-11-09.json"
        self.traps_sha256 = hashlib.sha256(
            self.traps_path.read_bytes()).hexdigest()
        self.out = self.dir / "results" / "run.json"
        self.out.parent.mkdir()
        from traptest.x402 import make_escrow_provider
        self.provider = make_escrow_provider(self.key.read_text().strip())

    def tearDown(self):
        self.tmp.cleanup()

    def _args(self, extra=None):
        args = ["--marker", str(self.marker),
                "--traps", str(self.traps_path),
                "--providers", "8453",
                "--key", str(self.key),
                "--out", str(self.out),
                "--payment", "escrow"]
        return args + (extra or [])

    def _ledger_stub(self, before_available, after_available):
        calls = []

        def reader(addr):
            calls.append(addr)
            if len(calls) == 1:
                return {"available": before_available, "deposited": 500000,
                        "unbilled": 0}
            return {"available": after_available, "deposited": 500000,
                    "unbilled": 120000}
        reader.calls = calls
        return reader

    def _run(self, extra=None, transport=None, ledger_reader=None,
             receipt_verifier=None):
        from traptest.run import main
        transport = transport if transport is not None else EscrowRunTransport(self.payer)
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(self._args(extra), today=TODAY, transport=transport,
                        payment_provider=self.provider,
                        balance_reader=lambda addr: (30.0, 0.05),
                        receipt_verifier=(receipt_verifier
                                          or (lambda rows: (0, len(rows)))),
                        ledger_reader=(ledger_reader
                                       or self._ledger_stub(300000, 180000)))
        return code, transport, out.getvalue(), err.getvalue()


class TestEscrowLedgerRun(EscrowRunTestBase):
    """§3.1 (run-level): Truvian-refresh numbers replayed from fixtures
    — 12 calls, billed $0.12, ledger $0.30 -> $0.18, verified True."""

    def test_escrow_buy_records_ledger_verification(self):
        code, t, stdout, _ = self._run()
        self.assertEqual(code, 0)
        self.assertEqual(len(t.posts), 24)  # 12 buys x 402 + paid retry
        doc = json.loads(self.out.read_text())
        self.assertEqual(doc["total_cost_usd"], 0.12)
        self.assertTrue(doc["receipt_verified_ledger"])
        self.assertEqual(doc["escrow_ledger_before_usdc"], 0.30)
        self.assertEqual(doc["escrow_ledger_after_usdc"], 0.18)
        self.assertEqual(doc["escrow_ledger_run_billed_usdc"], 0.12)
        self.assertEqual(doc["escrow_ledger_drop_usdc"], 0.12)
        rows = doc["scores"]
        self.assertEqual(len(rows), 12)
        for r in rows:
            self.assertEqual(r.get("payment_mode"), "escrow")
            self.assertFalse(r.get("receipt_verified_onchain"))
            self.assertEqual(r["escrow_challenge"]["payTo"], DIAMOND)
            self.assertNotIn("signature", json.dumps(r))
        # Stdout must NOT print the misleading on-chain "0/N settled".
        self.assertNotIn("0/12 settled", stdout)
        self.assertIn("ledger drop", stdout)


class TestEscrowLedgerAppend(EscrowRunTestBase):
    """§2a: --append compares the ledger drop to THIS run's billed
    total only — the old formula (drop vs cumulative spent) reads
    False on a correct append run."""

    def _preseed(self, scored_traps, total_cost_usd):
        doc_traps = _frozen_traps()["traps"]
        scores = [{"trap_id": doc_traps[i]["trap_id"], "provider_id": "8453",
                   "passed": True, "cost_usd": 0.01}
                  for i in scored_traps]
        self.out.write_text(json.dumps({
            "data_kind": "LIVE", "run": "run-seed", "run_ids": ["run-seed"],
            "traps_sha256": self.traps_sha256,
            "total_cost_usd": total_cost_usd, "escrow_credit_usd": 0,
            "scores": scores}))

    def test_append_ledger_verified_against_this_run_only(self):
        self._preseed([0], 0.50)  # 1 scored pair, $0.50 cumulative
        # 11 new pairs x $0.01 = $0.11 billed this run; drop $0.11.
        # Cap raised: the seeded $0.50 cumulative total would trip
        # the default $0.30 planning cap before any buy.
        code, _, _, _ = self._run(
            ["--append", "--spend-cap", "1.00"],
            ledger_reader=self._ledger_stub(300000, 190000))
        self.assertEqual(code, 0)
        doc = json.loads(self.out.read_text())
        self.assertTrue(doc["receipt_verified_ledger"])
        self.assertEqual(doc["total_cost_usd"], 0.61)  # 0.50 + 0.11
        self.assertEqual(doc["escrow_ledger_run_billed_usdc"], 0.11)
        self.assertEqual(doc["escrow_ledger_drop_usdc"], 0.11)

    def test_append_ledger_mismatch_stays_false_but_exits_0(self):
        self._preseed([0, 1], 0.50)  # 10 new pairs, $0.10 billed
        # Ledger drops $0.12 against $0.10 billed: False, exit still 0.
        # (Cap raised as above: seeded $0.50 vs default $0.30 cap.)
        code, _, _, _ = self._run(
            ["--append", "--spend-cap", "1.00"],
            ledger_reader=self._ledger_stub(300000, 180000))
        self.assertEqual(code, 0)
        doc = json.loads(self.out.read_text())
        self.assertFalse(doc["receipt_verified_ledger"])
        self.assertEqual(doc["total_cost_usd"], 0.60)


class TestEscrowCapRows(EscrowRunTestBase):
    """§2c: a mid-run spend-guard refusal is a skipped_cap row, not a
    provider FAIL; a per-call-ceiling refusal stays a FAIL."""

    def test_spend_guard_refusal_mid_run_is_skipped_cap(self):
        code, t, stdout, _ = self._run(
            ["--spend-cap", "0.015"],
            transport=EscrowRunTransport(self.payer, mode="cap"))
        self.assertEqual(code, 0)
        paid = [c for c in t.posts
                if any(k.lower() == "x-payment" for k in c[2])]
        self.assertEqual(paid, [])  # guard refused before any signature
        doc = json.loads(self.out.read_text())
        self.assertEqual(len(doc["scores"]), 12)
        for r in doc["scores"]:
            self.assertTrue(r.get("skipped_cap"), r)
            self.assertFalse(r.get("passed"))
            self.assertIn("remaining spend cap", r.get("error") or "")
        self.assertEqual(doc["total_cost_usd"], 0)
        # Per-provider summary excludes skipped rows: "0/0 passed".
        self.assertIn("8453: 0/0 passed", stdout)

    def test_per_call_ceiling_refusal_is_not_skipped_cap(self):
        code, _, _, _ = self._run(
            transport=EscrowRunTransport(self.payer, mode="ceiling"))
        self.assertEqual(code, 0)
        doc = json.loads(self.out.read_text())
        self.assertEqual(len(doc["scores"]), 12)
        for r in doc["scores"]:
            self.assertNotIn("skipped_cap", r)
            self.assertFalse(r.get("passed"))
            self.assertIn("per-call ceiling", r.get("error") or "")

    def test_guard_skipped_pairs_rebought_with_raised_cap(self):
        self._run(["--spend-cap", "0.015"],
                  transport=EscrowRunTransport(self.payer, mode="cap"))
        doc1 = json.loads(self.out.read_text())
        self.assertEqual(len([r for r in doc1["scores"]
                              if r.get("skipped_cap")]), 12)
        # Raised cap + --append, now serving at $0.01/call: the 12
        # skipped pairs are bought, replacing the stale rows.
        serving = EscrowRunTransport(self.payer, mode="serve")
        code, t, _, _ = self._run(
            ["--append", "--spend-cap", "0.30"], transport=serving,
            ledger_reader=self._ledger_stub(300000, 180000))
        self.assertEqual(code, 0)
        doc2 = json.loads(self.out.read_text())
        self.assertEqual(len(doc2["scores"]), 12)
        self.assertFalse(any(r.get("skipped_cap") for r in doc2["scores"]))
        pairs = [(r["trap_id"], r["provider_id"]) for r in doc2["scores"]]
        self.assertEqual(len(pairs), len(set(pairs)))
        self.assertEqual(doc2["total_cost_usd"], 0.12)


class TestEscrowPreflightAndCrash(EscrowRunTestBase):
    def test_preflight_refuses_when_ledger_is_short(self):
        code, t, _, err = self._run(
            ledger_reader=self._ledger_stub(50000, 50000))  # $0.05 < $0.12
        self.assertEqual(code, 5)
        self.assertIn("ESCROW BALANCE SHORT", err)
        self.assertEqual(t.posts, [])  # nothing bought
        self.assertFalse(self.out.exists())

    def test_garbage_200_body_is_a_fail_row_not_a_crash(self):
        doc_traps = _frozen_traps()["traps"]
        code, _, _, _ = self._run(
            transport=EscrowRunTransport(
                self.payer, fail_tx=doc_traps[0]["tx_hash"]),
            ledger_reader=self._ledger_stub(300000, 190000))
        self.assertEqual(code, 0)
        doc = json.loads(self.out.read_text())
        self.assertEqual(len(doc["scores"]), 12)  # run completed
        bad = [r for r in doc["scores"]
               if r["trap_id"] == doc_traps[0]["trap_id"]][0]
        self.assertFalse(bad["passed"])
        self.assertIn("JSONDecodeError", bad.get("error") or "")
        served = [r for r in doc["scores"]
                  if r["trap_id"] != doc_traps[0]["trap_id"]]
        self.assertEqual(len(served), 11)
        self.assertTrue(all(r.get("charged") for r in served))
        self.assertEqual(doc["total_cost_usd"], 0.11)


class TestHistoricalScriptParsers(unittest.TestCase):
    """§2g: --payment passthrough on scripts/full_run.py + mini_run.py."""

    def _load(self, name):
        import importlib.util
        root = Path(__file__).resolve().parent.parent
        spec = importlib.util.spec_from_file_location(
            f"scripts_{name}", root / "scripts" / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_full_run_parser_payment_escrow(self):
        mod = self._load("full_run")
        args = mod.build_parser().parse_args(
            ["--out", "x.json", "--payment", "escrow"])
        self.assertEqual(args.payment, "escrow")
        self.assertEqual(mod.build_parser().parse_args(
            ["--out", "x.json"]).payment, "x402")  # default stays x402
        with self.assertRaises(SystemExit) as ctx:
            mod.build_parser().parse_args(["--out", "x.json",
                                           "--payment", "bogus"])
        self.assertEqual(ctx.exception.code, 2)

    def test_mini_run_parser_payment_escrow(self):
        mod = self._load("mini_run")
        args = mod.build_parser().parse_args(
            ["--out", "x.json", "--payment", "escrow"])
        self.assertEqual(args.payment, "escrow")
        self.assertEqual(mod.build_parser().parse_args(
            ["--out", "x.json"]).payment, "x402")
        with self.assertRaises(SystemExit) as ctx:
            mod.build_parser().parse_args(["--out", "x.json",
                                           "--payment", "bogus"])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()

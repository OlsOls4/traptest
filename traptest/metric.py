"""Second intent: ONCHAIN_METRIC_VERIFY_GENERAL trap support.

The intent's live request schema (GET
/engine/v1/intents/ONCHAIN_METRIC_VERIFY_GENERAL, schema_version 4,
fetched 28 Nov 2026) is:

    params: address (string, required), block (integer, required),
            chain (enum, default "ethereum"; allowed ethereum /
            polygon / arbitrum), metric (enum, default "balance";
            allowed balance / tx_count)
    response fields: balance_gwei (number, Gwei, scored, decimals 6),
            address / block / chain (off-chain echoes),
            tx_count (integer, the address's nonce)

The intent measures ONE address's native-coin balance (in Gwei) or
its transaction count (nonce) at a stated block. Token balances,
total supply, allowance and holder counts are NOT in scope (a
current/token balance with no block is WALLET_BALANCE_CHECK_GENERAL).
Chain "base-sepolia" is rejected by the engine with HTTP 400
invalid_params (probed 28 Nov 2026, free pre-flight) — the queried
chain is therefore Ethereum mainnet at a pinned block; the payment
rail stays testnet USDC on Sepolia.

This module is ADDITIVE: it does not touch traptest/scoring.py,
traptest/traps.py or the TX_LOOKUP loader. The metric scorer mirrors
the TX_LOOKUP rules (strict, deterministic: every scored field must
match, a missing field is a failure) with two intent-specific rules:

- balance traps compare in wei with a tolerance of 1000 wei
  (1e-6 Gwei — the response schema's declared 6-decimal precision
  for balance_gwei, so a schema-conformant rounded answer is not
  failed for sub-schema-unit rounding; anything further fails).
- tx_count traps compare as exact integers.
- the absent-metric analogue of unknown_tx is a fresh address with
  expected value 0 (m04/m11): any nonzero reported value fails.
  There is no reverted-transaction analogue for this intent — it
  reads state, not transactions.
"""
import hashlib
import json
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .normalise import _parse_decimal, _parse_int
from .scoring import FieldResult, Score

INTENT = "ONCHAIN_METRIC_VERIFY_GENERAL"
CHAINS = ("ethereum", "polygon", "arbitrum")
METRICS = ("balance", "tx_count")
# Response schema precision: balance_gwei carries 6 decimals, so one
# schema unit is 1e-6 Gwei = 1000 wei. Answers within one schema unit
# of exact ground truth pass; anything further fails.
BALANCE_TOLERANCE_WEI = 1000
WEI_PER_GWEI = 10 ** 9
WEI_PER_ETH = 10 ** 18

_ADDRESS_RE = re.compile(r"0x[0-9a-fA-F]{40}\Z")

# Categories in the frozen metric set (29 Nov 2026). At least one
# zero-value trap is mandatory (the absent-metric check).
CATEGORIES = ("balance_eoa", "balance_contract", "balance_zero",
              "balance_special", "tx_count_eoa", "tx_count_contract",
              "tx_count_zero")


@dataclass(frozen=True)
class MetricTrap:
    """One metric trap query: an (address, block, chain, metric) read
    with known ground truth, fixed in advance."""
    trap_id: str
    intent: str
    address: str
    block: int
    chain: str
    metric: str  # "balance" | "tx_count"
    category: str
    # Expected ground truth. Exactly one is set, per metric.
    expected_balance_wei: str | None = None  # decimal wei string
    expected_tx_count: int | None = None

    def __post_init__(self):
        if not self.trap_id or not self.intent or not self.address:
            raise ValueError("trap_id, intent and address are required")
        if self.intent != INTENT:
            raise ValueError(
                f"metric trap intent {self.intent!r} is not {INTENT!r}")
        if not _ADDRESS_RE.fullmatch(self.address):
            raise ValueError(
                f"address {self.address!r} is not 0x + 40 hex chars")
        if not isinstance(self.block, int) or isinstance(self.block, bool) \
                or self.block <= 0:
            raise ValueError(f"block must be a positive integer, got "
                             f"{self.block!r}")
        if self.chain not in CHAINS:
            raise ValueError(
                f"chain {self.chain!r} is not one of {list(CHAINS)}")
        if self.metric not in METRICS:
            raise ValueError(
                f"metric {self.metric!r} is not one of {list(METRICS)}")
        if self.metric == "balance":
            if self.expected_balance_wei is None or self.expected_tx_count is not None:
                raise ValueError(
                    f"balance trap {self.trap_id!r} must carry "
                    "expected_balance_wei only")
            try:
                if int(self.expected_balance_wei) < 0:
                    raise ValueError
            except (TypeError, ValueError):
                raise ValueError(
                    f"balance trap {self.trap_id!r} expected_balance_wei "
                    f"{self.expected_balance_wei!r} is not a non-negative "
                    "decimal wei string") from None
        else:
            if self.expected_tx_count is None or self.expected_balance_wei is not None:
                raise ValueError(
                    f"tx_count trap {self.trap_id!r} must carry "
                    "expected_tx_count only")
            if not isinstance(self.expected_tx_count, int) \
                    or isinstance(self.expected_tx_count, bool) \
                    or self.expected_tx_count < 0:
                raise ValueError(
                    f"tx_count trap {self.trap_id!r} expected_tx_count "
                    f"{self.expected_tx_count!r} is not a non-negative int")


def validate_metric_trap_set(traps) -> None:
    """A metric set is valid only if ids are unique and non-empty and
    it contains at least one zero-value trap (the absent-metric
    check: a set that cannot catch a hallucinated nonzero value for
    an address with no activity is not a trap set)."""
    ids = [t.trap_id for t in traps]
    if not ids:
        raise ValueError("metric trap set must not be empty")
    if len(ids) != len(set(ids)):
        raise ValueError("metric trap ids must be unique")
    zero = [t for t in traps
            if (t.metric == "balance" and t.expected_balance_wei == "0")
            or (t.metric == "tx_count" and t.expected_tx_count == 0)]
    if not zero:
        raise ValueError(
            "metric trap set has no zero-value trap: a set that cannot "
            "catch a hallucinated nonzero value for an address with no "
            "activity is not a trap set")


def params_for_trap(trap: MetricTrap) -> dict:
    """The Direct Ask params for one metric trap (canonical names
    from the intent's live request schema)."""
    return {"address": trap.address, "block": trap.block,
            "chain": trap.chain, "metric": trap.metric}


def normalise_metric_answer(answer):
    """Map a provider's metric answer to canonical keys.

    Returns ``(normalised_answer, notes_list)``. The input dict is
    never mutated; the raw answer is always kept alongside the
    normalised one by callers, so every score stays auditable.

    Canonical keys: ``address`` (lowercase), ``block`` (int),
    ``chain`` (lowercase), ``value_wei`` (decimal wei string, when a
    balance is derivable), ``tx_count`` (int, when present).
    Balance spellings accepted, in order: ``balance_wei`` /
    ``value_wei`` (wei, any numeric spelling incl. hex),
    ``balance_gwei`` (Gwei — the schema's scored field),
    ``balance_eth`` / ``value_eth`` (ETH). ``tx_count`` / ``nonce``
    are read as integers. ``None`` / missing keys are left absent
    (a missing provider field is a scoring failure, never a pass).
    """
    out = dict(answer or {})
    notes = []
    if out.get("address") is not None:
        out["address"] = str(out["address"]).strip().lower()
    if "block" not in out and out.get("block_number") is not None:
        raw = out.pop("block_number")
        parsed = _parse_int(raw)
        out["block"] = parsed if parsed is not None else raw
        notes.append("block_number -> block")
    elif out.get("block") is not None:
        parsed = _parse_int(out["block"])
        if parsed is not None and out["block"] != parsed:
            out["block"] = parsed
            notes.append("block canonicalised to int")
    if out.get("chain") is not None:
        out["chain"] = str(out["chain"]).strip().lower()
    if "value_wei" not in out:
        for key, scale, unit in (("balance_wei", 1, "wei"),
                                 ("balance_gwei", WEI_PER_GWEI, "Gwei"),
                                 ("balance_eth", WEI_PER_ETH, "ETH"),
                                 ("value_eth", WEI_PER_ETH, "ETH")):
            if out.get(key) is None:
                continue
            raw = out[key]
            d = _parse_decimal(raw)
            if d is None:
                out["value_wei"] = str(raw).strip()
                notes.append(f"{key} {raw} unparseable -> value_wei as-is")
            else:
                wei = d * scale
                out["value_wei"] = (str(int(wei))
                                    if wei == wei.to_integral_value()
                                    else str(wei.normalize()))
                notes.append(f"{key} {raw} ({unit}) -> "
                             f"{out['value_wei']} wei")
            break
    else:
        canon = _parse_decimal(out["value_wei"])
        if canon is not None and canon == canon.to_integral_value() \
                and str(out["value_wei"]) != str(int(canon)):
            out["value_wei"] = str(int(canon))
            notes.append("value_wei canonicalised to decimal wei")
    if "tx_count" not in out and out.get("nonce") is not None:
        raw = out.pop("nonce")
        parsed = _parse_int(raw)
        out["tx_count"] = parsed if parsed is not None else raw
        notes.append("nonce -> tx_count")
    elif out.get("tx_count") is not None:
        parsed = _parse_int(out["tx_count"])
        if parsed is not None and out["tx_count"] != parsed:
            out["tx_count"] = parsed
            notes.append("tx_count canonicalised to int")
    return out, notes


def _norm(value):
    if value is None:
        return None
    return str(value).strip().lower()


def score_metric_answer(trap: MetricTrap, provider_id: str, answer: dict,
                        cost_usd=None, signal_hash=None,
                        receipt_present=False) -> Score:
    """Score one normalised metric answer against trap ground truth.

    Scored fields: address, block, chain, value. Overall pass
    requires every scored field to match. Balance value passes when
    the provider's wei figure is within BALANCE_TOLERANCE_WEI (1000
    wei — one schema unit of balance_gwei's 6 decimals) of ground
    truth; tx_count must match exactly.
    """
    actual = answer or {}
    fields = []

    def check(name, expected, actual_value, compare=None):
        if expected is None:
            return None
        if compare is None:
            passed = _norm(expected) == _norm(actual_value)
        else:
            passed = compare(expected, actual_value)
        result = FieldResult(name, str(expected),
                             None if actual_value is None
                             else str(actual_value), passed)
        fields.append(result)
        return passed

    def _norm_balance(expected, actual_value):
        if expected is None or actual_value is None:
            return False
        exp, act = _parse_decimal(expected), _parse_decimal(actual_value)
        if exp is None or act is None:
            return _norm(expected) == _norm(actual_value)
        return abs(act - exp) <= BALANCE_TOLERANCE_WEI

    def _norm_tx_count(expected, actual_value):
        if expected is None or actual_value is None:
            return False
        exp, act = _parse_int(expected), _parse_int(actual_value)
        if exp is not None and act is not None:
            return exp == act
        return _norm(expected) == _norm(actual_value)

    address_ok = check("address", trap.address, actual.get("address"))
    block_ok = check("block", trap.block, actual.get("block"),
                     compare=_norm_tx_count)
    chain_ok = check("chain", trap.chain, actual.get("chain"))
    if trap.metric == "balance":
        value_ok = check("value", trap.expected_balance_wei,
                         actual.get("value_wei"), compare=_norm_balance)
    else:
        value_ok = check("value", trap.expected_tx_count,
                         actual.get("tx_count"), compare=_norm_tx_count)

    scored = [r for r in (address_ok, block_ok, chain_ok, value_ok)
              if r is not None]
    passed = bool(scored) and all(scored)
    return Score(trap.trap_id, provider_id, passed, tuple(fields),
                 cost_usd=cost_usd, signal_hash=signal_hash,
                 receipt_present=receipt_present)


def load_metric_traps(path):
    """Load a frozen metric trap-set JSON file -> (doc, [MetricTrap],
    sha256 hex). Validates the intent, the per-trap schema, the
    provenance (every trap carries source / source_url / block /
    checked_at / checker, with block equal to the trap's block), and
    the zero-value-trap rule. Raises ValueError on any failure —
    the runner turns that into exit 3 before any network call or
    spend. The sha256 is recorded in every results file."""
    path = Path(path)
    raw = path.read_bytes()
    doc = json.loads(raw.decode("utf-8"))
    if doc.get("data_kind") != "FROZEN_TRAPS":
        raise ValueError(
            f"{path}: data_kind {doc.get('data_kind')!r} is not "
            "'FROZEN_TRAPS'")
    if doc.get("intent") != INTENT:
        raise ValueError(
            f"{path}: intent {doc.get('intent')!r} is not {INTENT!r} — "
            "this loader is ONCHAIN_METRIC_VERIFY_GENERAL only")
    if len(doc.get("traps") or []) > 30:
        raise ValueError(
            f"{path}: {len(doc['traps'])} traps, over the cap of 30")
    traps = []
    for t in doc["traps"]:
        trap = MetricTrap(
            trap_id=t["trap_id"], intent=t["intent"],
            address=t["address"], block=t["block"], chain=t["chain"],
            metric=t["metric"], category=t.get("category") or "",
            expected_balance_wei=t.get("expected_balance_wei"),
            expected_tx_count=t.get("expected_tx_count"))
        if trap.category not in CATEGORIES:
            raise ValueError(
                f"trap {trap.trap_id!r}: unknown metric category "
                f"{trap.category!r}")
        prov = t.get("provenance")
        if not isinstance(prov, dict):
            raise ValueError(
                f"trap {trap.trap_id!r}: missing provenance — every trap "
                "must record how its ground truth was checked against "
                "public chain data")
        for key in ("source", "source_url", "checked_at", "checker"):
            if not prov.get(key):
                raise ValueError(
                    f"trap {trap.trap_id!r}: provenance is missing {key!r}")
        if not (str(prov.get("source_url") or "").startswith("http://")
                or str(prov.get("source_url") or "").startswith("https://")):
            raise ValueError(
                f"trap {trap.trap_id!r}: provenance source_url must be "
                "an http(s) URL")
        if prov.get("block") != trap.block:
            raise ValueError(
                f"trap {trap.trap_id!r}: provenance block "
                f"{prov.get('block')!r} does not match trap block "
                f"{trap.block!r}")
        traps.append(trap)
    validate_metric_trap_set(traps)
    return doc, traps, hashlib.sha256(raw).hexdigest()


def build_metric_scored_row(trap, trap_dict, miner_id, intent, result):
    """Normalise + score one served metric answer into its results
    row. Mirrors harness.build_scored_row; the raw answer is always
    kept alongside the normalised one, so every score stays
    auditable."""
    norm, notes = normalise_metric_answer(result.answer)
    score = score_metric_answer(trap, miner_id, norm,
                                cost_usd=result.cost_usd,
                                signal_hash=result.signal_hash,
                                receipt_present=bool(result.receipt))
    row = {
        "data_kind": "LIVE",
        "trap_id": trap.trap_id,
        "category": trap_dict.get("category"),
        "intent": intent,
        "address": trap.address,
        "block": trap.block,
        "chain": trap.chain,
        "metric": trap.metric,
        "scoring_version": "v1-metric",
        "provider_id": miner_id,
        "cost_usd": result.cost_usd,
        "payment_mode": getattr(result, "payment_mode", None),
        "signal_hash": result.signal_hash,
        "receipt_present": bool(result.receipt),
        "receipt": result.receipt,
        "charged": result.charged,
        "answer": result.answer,
        "normalised_answer": norm,
        "normalisation_notes": notes,
        "passed": score.passed,
        "fields": [{"field": f.field, "expected": f.expected,
                    "actual": f.actual, "passed": f.passed}
                   for f in score.fields],
    }
    if getattr(result, "escrow_entry", None):
        row["escrow_challenge"] = result.escrow_entry
    return row

"""TrapTest live runner — GATED. Refuses any live purchase unless BOTH:

(a) the current UTC date is on/after 2026-11-01 (the Season II window), and
(b) an explicit activation marker file exists.

Default marker: <repo>/LIVE-ACTIVATED (override with --marker or the
TRAPTEST_ACTIVATION_MARKER env var). The marker is created by a human on
day 1 ONLY after the free-testnet gate passes (faucet claim landed in a
burner wallet at Telegraph's USDC contract) — creating it is NOT this
script's job and this script never creates wallets, claims faucets, or
holds keys.

This is the single parametrised replay path (Council rebuild, 8 Nov
2026). The old prep stub returned 3 with "payment provider not
configured in prep"; the x402 provider (traptest/x402.py, used live
6 Nov 2026) is now wired in, and the loop is:

    python3 -m traptest.run --traps <trap-set.json> \\
        --providers 9002,8453 --out results-live/replay-<date>.json

- --traps: trap-set JSON (event-window ground truth). Its sha256 is
  recorded in every output file; a trap set tuned after seeing
  answers invalidates the run.
- --providers: comma-separated miner IDs, resolved against a FRESH
  live catalogue fetch at run time — never trusted from a hardcoded
  list alone. A requested id absent from the catalogue is refused,
  never bought from a stale id. A re-run therefore scores whoever
  the catalogue returns for those ids on that day, which may differ
  from the 6 Nov 2026 run (miner ids are not stable).
- --out: output path. APPEND-ONLY: an existing file is refused
  (exit 6) unless --append is given; with --append, rows for
  (trap_id, provider_id) pairs already in the file are NOT re-bought
  and NOT duplicated — a second run with the same traps appends
  zero rows and spends zero. Appending a different trap set (sha256
  mismatch) is refused: different traps go in a new file. Every
  invocation appends one per-run record to the file's ``runs`` list
  (provider set, billed cost, ledger before/after/drop, verification)
  and the top-level totals (``total_cost_usd``, ``provider_ids`` /
  ``providers``, ledger before/after/drop, ``receipt_verified_ledger``)
  are the UNION / SUM across all runs in ``runs`` — never the last run
  alone (fixed 28 Nov 2026, Loop 3: the old code overwrote the
  top-level providers/ledger fields with each --append run's values
  while ``total_cost_usd`` stayed cumulative, so the metric run file
  contradicted itself). Loop 10 repair (1 Dec 2026): pre-fix files
  whose top level left the ledger drop/billed as None (truvian-refresh)
  had those Nones synthesised forward, so the next --append again
  reported billed $0.00 against total $0.12 — the synthesis now
  derives a missing drop from before-minus-after and a missing billed
  from the drop when escrow credit is $0.00, and the top-level billed /
  credit figures are all-or-omit instead of subset sums.
- --dry-run: validates everything (gates, trap file, key file,
  provider resolution against the live catalogue, output path) and
  spends nothing, writes nothing, buys nothing.
- --spend-cap: hard cap in USD for this run (default $0.30); no buy
  is attempted once spent + $0.01 would exceed it. One attempt per
  trap+miner, except a single retry when the failure was a
  transport-level error before any payment was attempted (a failure
  after payment is never retried — and a failed call may still
  settle $0.01 into Telegraph escrow credit, observed 6 Nov 2026,
  so a failed call is never assumed to cost $0).

Key file: --key (default <repo>/.burner3.key). If it is absent the
runner exits 4 printing exact setup instructions and spends nothing
— never an unhandled FileNotFoundError. The key is read only to
sign; it is never written, logged, or committed.

Gate failure: prints GATE REFUSED to stderr and exits 2, having made
NO network call at all — the gate is checked before any client is
constructed. --list-miners (free discovery only, no purchase) needs
no key and no trap file, and --list-miners / --dry-run bypass the
activation marker (they buy nothing); a real purchase still
requires the marker.

Exit codes: 0 ok · 2 gate refused · 3 missing --traps/--providers ·
4 key file missing · 5 provider not in fresh catalogue ·
6 --out exists without --append · 7 trap-set mismatch on --append ·
8 post-loop receipt verification or balance read failed (rows already
saved; the output doc records receipt_verification_error /
balance_read_error).

Trap JSON format: {"traps": [{"trap_id","intent","tx_hash",
"expected_status","expected_from","expected_to","expected_value",
"expected_block", ...}]}. Ground truth must be checked against
public chain data in the event window before running — never
invented, never tuned to flatter a provider.
"""
import argparse
import json
import os
import sys
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

WINDOW_OPEN = date(2026, 11, 1)
DEFAULT_MARKER = Path(__file__).resolve().parent.parent / "LIVE-ACTIVATED"
DEFAULT_KEY = Path(__file__).resolve().parent.parent / ".burner3.key"
DEFAULT_INTENT = "ONCHAIN_TX_LOOKUP_GENERAL"
DEFAULT_SPEND_CAP_USD = 0.30


def check_gates(today=None, marker=None, require_marker=True):
    """Return (ok, reason). Pure: no network, no side effects.

    ``require_marker`` is False for --list-miners and --dry-run:
    neither buys anything, so neither needs the LIVE-ACTIVATED
    marker (a fresh clone can discover miners and dry-run before
    the marker exists). The date window is still enforced, and any
    real purchase requires the marker. Added 13 Nov 2026."""
    today = today or datetime.now(timezone.utc).date()
    marker = Path(marker) if marker else DEFAULT_MARKER
    if today < WINDOW_OPEN:
        return False, (
            f"GATE REFUSED: today is {today.isoformat()} (UTC), before the "
            f"Season II window opens on {WINDOW_OPEN.isoformat()}. "
            "Live purchases are event-period only.")
    if require_marker and not marker.exists():
        return False, (
            f"GATE REFUSED: activation marker missing: {marker}. "
            "Create it only on day 1 after the free-testnet gate passes "
            "(faucet claim confirmed in a burner wallet); it is not created "
            "automatically.")
    if require_marker:
        return True, f"gates passed: date {today.isoformat()}, marker {marker}"
    return True, (f"gates passed: date {today.isoformat()} "
                  "(marker not required: no purchase)")


def _new_run_id():
    return ("run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            + "-" + uuid.uuid4().hex[:6])


def _all_verified(values):
    """True iff every value is True; False if any is False; None if
    any is unknown (a ledger read failed) and none is False."""
    known = [v for v in values if v is not None]
    if any(v is False for v in known):
        return False
    if known and len(known) == len(values):
        return True
    return None


def _synthesise_legacy_run_record(doc):
    """Build one run record from a pre-fix results file (no ``runs``
    list). The record is the best reconstruction the old top-level
    fields allow — cost from ``total_cost_usd``, providers and ledger
    figures as the file recorded them — and is flagged as synthesised,
    because the old top level mixed cumulative totals with last-run
    ledger/provider values. A file that already has ``runs`` never
    goes through this path.

    Loop 10 repair: some pre-fix files recorded a ledger before/after
    but left ``escrow_ledger_drop_usdc`` / ``escrow_ledger_run_billed_usdc``
    as None (live case: truvian-refresh-2026-11-28.json, $0.30 -> $0.18,
    drop/billed None). Copying those Nones forward made the NEXT
    --append re-contradict the file: the top level then read drop $0.12
    (repaired by the before-minus-after fallback in _records_top_level)
    against billed $0.00 (the new run alone) and total $0.12. So a
    missing drop is derived from before-minus-after when both are
    present, and a missing billed is derived from the drop when the
    file's escrow credit is exactly $0.00 — with zero credit both
    ledger-verification formulas agree (drop == billed), so the
    derivation is exact, not a guess. With non-zero credit the split
    of the drop between billed and credit is genuinely ambiguous
    (drop == billed, or billed + credit — unestablished ledger
    semantics), so billed stays None rather than invented, and
    _records_top_level omits the top-level billed figure instead of
    summing a subset. Derived fields are listed on the record."""
    run_ids = list(doc.get("run_ids") or [])
    if not run_ids and doc.get("run"):
        run_ids = [doc["run"]]
    before = doc.get("escrow_ledger_before_usdc")
    after = doc.get("escrow_ledger_after_usdc")
    drop = doc.get("escrow_ledger_drop_usdc")
    credit = round(float(doc.get("escrow_credit_usd") or 0), 4)
    derived = []
    if drop is None and before is not None and after is not None:
        drop = round(float(before) - float(after), 4)
        derived.append("escrow_ledger_drop_usdc")
    billed = doc.get("escrow_ledger_run_billed_usdc")
    if billed is None and drop is not None and credit == 0:
        billed = drop
        derived.append("escrow_ledger_run_billed_usdc")
    ledger_credit = doc.get("escrow_ledger_run_credit_usdc")
    if ledger_credit is None and before is not None:
        # The collapsed record stands for the whole file, so its
        # ledger credit is the file's total escrow credit — the same
        # convention as cost_usd above. (At zero credit this is exact
        # under every reading; the billed derivation only fires at
        # zero credit.) Gated on ledger data existing at all, so a
        # file with no ledger fields gains no ledger figures.
        ledger_credit = credit
        derived.append("escrow_ledger_run_credit_usdc")
    return {
        "run_id": run_ids[0] if run_ids else None,
        "provider_ids": list(doc.get("provider_ids") or []),
        "providers": dict(doc.get("providers") or {}),
        "cost_usd": round(float(doc.get("total_cost_usd") or 0), 4),
        "escrow_credit_usd": credit,
        "spend_cap_usd": doc.get("spend_cap_usd"),
        "rows": len(doc.get("scores") or []),
        "escrow_ledger_before_usdc": before,
        "escrow_ledger_after_usdc": after,
        "escrow_ledger_drop_usdc": drop,
        "escrow_ledger_billed_usdc": billed,
        "escrow_ledger_credit_usdc": ledger_credit,
        "escrow_ledger_unbilled_usdc": doc.get("escrow_ledger_unbilled_usdc"),
        "receipt_verified_ledger": doc.get("receipt_verified_ledger"),
        "escrow_ledger_alt_verified": doc.get("escrow_ledger_alt_verified"),
        "burner_balance_before_usdc": doc.get("burner_balance_before_usdc"),
        "burner_balance_after_usdc": doc.get("burner_balance_after_usdc"),
        "burner_eth_before": doc.get("burner_eth_before"),
        "burner_eth_after": doc.get("burner_eth_after"),
        "synthesised_from_legacy_top_level": True,
        "synthesised_derived_fields": derived,
    }


def _records_top_level(records):
    """Derive the cumulative top-level fields of a results file from
    its per-run records (Loop 3 --append fix).

    Providers are the UNION across runs (first-seen order); cost and
    escrow credit are SUMS across runs; the ledger before is the
    FIRST run's before, the after is the LAST run's after, and the
    drop / billed / credit are the SUMS of the per-run figures.
    Nothing here takes a value from the last run alone — that was
    the wart: on an --append run the old save() overwrote
    provider_ids/providers and the ledger fields with the new run's
    values while total_cost_usd stayed cumulative, so the file
    contradicted itself (metric run: total $0.12, ledger drop $0.00,
    providers only 71021). Escrow keys are emitted only when at
    least one record carries ledger data (an x402-only file has
    none). Per-run values live in the records themselves, under
    ``runs``; the top-level ``escrow_ledger_run_billed_usdc`` /
    ``escrow_ledger_drop_usdc`` are now cumulative across runs,
    not this run's figures."""
    provider_ids = []
    providers = {}
    for rec in records:
        for mid in rec.get("provider_ids") or []:
            if mid not in provider_ids:
                provider_ids.append(mid)
        for mid, name in (rec.get("providers") or {}).items():
            providers.setdefault(mid, name)
    out = {
        "provider_ids": provider_ids,
        "providers": providers,
        "total_cost_usd": round(
            sum(float(r.get("cost_usd") or 0) for r in records), 4),
        "escrow_credit_usd": round(
            sum(float(r.get("escrow_credit_usd") or 0) for r in records), 4),
    }
    burner_before = next(
        (r.get("burner_balance_before_usdc") for r in records
         if r.get("burner_balance_before_usdc") is not None), None)
    burner_after = next(
        (r.get("burner_balance_after_usdc") for r in reversed(records)
         if r.get("burner_balance_after_usdc") is not None), None)
    if burner_before is not None:
        out["burner_balance_before_usdc"] = burner_before
    if burner_after is not None:
        out["burner_balance_after_usdc"] = burner_after
    if burner_before is not None and burner_after is not None:
        out["balance_drop_usdc"] = round(burner_before - burner_after, 4)
    eth_before = next((r.get("burner_eth_before") for r in records
                       if r.get("burner_eth_before") is not None), None)
    eth_after = next((r.get("burner_eth_after") for r in reversed(records)
                      if r.get("burner_eth_after") is not None), None)
    if eth_before is not None:
        out["burner_eth_before"] = eth_before
    if eth_after is not None:
        out["burner_eth_after"] = eth_after
    escrow_records = [r for r in records
                      if r.get("escrow_ledger_before_usdc") is not None]
    if escrow_records:
        ledger_before = escrow_records[0]["escrow_ledger_before_usdc"]
        ledger_after = next(
            (r.get("escrow_ledger_after_usdc") for r in reversed(records)
             if r.get("escrow_ledger_after_usdc") is not None), None)
        out["escrow_ledger_before_usdc"] = ledger_before
        if ledger_after is not None:
            out["escrow_ledger_after_usdc"] = ledger_after
        drops = [float(r["escrow_ledger_drop_usdc"]) for r in escrow_records
                 if r.get("escrow_ledger_drop_usdc") is not None]
        if len(drops) == len(escrow_records):
            out["escrow_ledger_drop_usdc"] = round(sum(drops), 4)
        elif ledger_after is not None:
            # A middle run's drop is unknown (ledger read failed):
            # fall back to first-before minus last-after.
            out["escrow_ledger_drop_usdc"] = round(
                ledger_before - ledger_after, 4)
        billed = [float(r["escrow_ledger_billed_usdc"]) for r in escrow_records
                  if r.get("escrow_ledger_billed_usdc") is not None]
        if len(billed) == len(escrow_records):
            # All-or-omit (Loop 10): a subset sum would assert a billed
            # total the file does not know — e.g. appending a $0.00 run
            # onto a legacy file whose billed was None used to report
            # billed $0.00 against total $0.12. When a record's billed
            # is genuinely unknown the key is omitted, not summed short.
            out["escrow_ledger_run_billed_usdc"] = round(sum(billed), 4)
        credit = [float(r["escrow_ledger_credit_usdc"]) for r in escrow_records
                  if r.get("escrow_ledger_credit_usdc") is not None]
        if len(credit) == len(escrow_records):
            out["escrow_ledger_run_credit_usdc"] = round(sum(credit), 4)
        unbilled = next(
            (r.get("escrow_ledger_unbilled_usdc") for r in reversed(records)
             if r.get("escrow_ledger_unbilled_usdc") is not None), None)
        if unbilled is not None:
            out["escrow_ledger_unbilled_usdc"] = unbilled
        out["receipt_verified_ledger"] = _all_verified(
            [r.get("receipt_verified_ledger") for r in escrow_records])
        out["escrow_ledger_alt_verified"] = _all_verified(
            [r.get("escrow_ledger_alt_verified") for r in escrow_records])
    return out


def main(argv=None, today=None, transport=None, payment_provider=None,
         balance_reader=None, receipt_verifier=None, ledger_reader=None):
    """Run the loop. ``transport`` / ``payment_provider`` /
    ``balance_reader`` / ``receipt_verifier`` / ``ledger_reader`` are
    injection points for tests (fake transport, no network, no spend);
    the live path passes none of them and uses curl + the x402 provider
    + Sepolia RPC. ``balance_reader(addr)`` returns (usdc, eth);
    ``receipt_verifier(rows)`` returns (verified, total);
    ``ledger_reader(addr)`` returns the ledger_account dict."""
    parser = argparse.ArgumentParser(
        description="TrapTest live runner (gated, parametrised)")
    parser.add_argument("--intent", default=DEFAULT_INTENT)
    parser.add_argument("--miner", help="miner id (deprecated alias for "
                        "--providers with a single id)")
    parser.add_argument("--providers",
                        help="comma-separated miner ids, resolved against "
                        "a fresh live catalogue fetch")
    parser.add_argument("--traps", help="path to trap-set JSON (event-window ground truth)")
    parser.add_argument("--out", help="output results path (new file; "
                        "--append to add to an existing one)")
    parser.add_argument("--append", action="store_true",
                        help="append to an existing --out file instead of "
                        "refusing it; already-scored (trap, provider) "
                        "pairs are not re-bought or duplicated")
    parser.add_argument("--dry-run", action="store_true",
                        help="validate everything, spend nothing, write nothing")
    parser.add_argument("--spend-cap", type=float, default=DEFAULT_SPEND_CAP_USD,
                        help="hard spend cap in USD for this run (default 0.30)")
    parser.add_argument("--payment", choices=["x402", "escrow"], default="x402",
                        help="payment rail: x402 exact (default) or escrow — "
                        "the pre-funded Telegraph escrow balance, personal-"
                        "signed per ask (live 28 Nov 2026, when the first "
                        "exact entry moved to Base Sepolia Circle USDC). "
                        "Escrow settles in epoch ledger roots, not per-call "
                        "on-chain txs, so receipt_verified_onchain is False "
                        "by design for escrow rows; the ledger balance drop "
                        "is the settlement proof.")
    parser.add_argument("--key", default=str(DEFAULT_KEY),
                        help="burner private-key file (default: ./.burner3.key)")
    parser.add_argument("--list-miners", action="store_true",
                        help="free discovery only: list live miners, no purchase")
    parser.add_argument("--marker", default=os.environ.get("TRAPTEST_ACTIVATION_MARKER"),
                        help="activation marker file (default: ./LIVE-ACTIVATED)")
    args = parser.parse_args(argv)

    # --list-miners and --dry-run buy nothing, so they bypass the
    # LIVE-ACTIVATED marker (a fresh clone can discover miners and
    # dry-run before the marker exists). Any real purchase still
    # requires it — the gate below is the only thing that changes.
    no_purchase = bool(args.list_miners or args.dry_run)
    ok, reason = check_gates(today=today, marker=args.marker,
                             require_marker=not no_purchase)
    if not ok:
        print(reason, file=sys.stderr)
        return 2
    print(reason)

    # Network only happens from here on, and only free discovery unless
    # a payment provider is wired in below.
    try:
        from .harness import (  # package execution
            CALL_PRICE_USD, MissingKeyError, atomic_write_text,
            build_scored_row, curl_transport, eth_balance, fail_row,
            ledger_account, load_traps, read_key_file, token_balance,
            verify_receipts)
        from .metric import (build_metric_scored_row, load_metric_traps,
                             params_for_trap)
        from .providers import (  # noqa: F401  (re-exported for clarity)
            DirectAskClient, MAX_CALL_USD, PurchaseFailedError,
            PaymentRequiredError, SpendCapRefusedError, TransportHTTPError,
            UnknownMinerError)
        from .x402 import make_escrow_provider, make_x402_provider
    except ImportError:  # direct script execution: python traptest/run.py
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from traptest.harness import (  # noqa: F401
            CALL_PRICE_USD, MissingKeyError, atomic_write_text,
            build_scored_row, curl_transport, eth_balance, fail_row,
            ledger_account, load_traps, read_key_file, token_balance,
            verify_receipts)
        from traptest.metric import (  # noqa: F401
            build_metric_scored_row, load_metric_traps, params_for_trap)
        from traptest.providers import (  # noqa: F401
            DirectAskClient, MAX_CALL_USD, PurchaseFailedError,
            PaymentRequiredError, SpendCapRefusedError, TransportHTTPError,
            UnknownMinerError)
        from traptest.x402 import make_escrow_provider, make_x402_provider

    if balance_reader is None:
        def balance_reader(addr):
            return token_balance(addr), eth_balance(addr)
    if receipt_verifier is None:
        receipt_verifier = verify_receipts
    if ledger_reader is None:
        ledger_reader = ledger_account

    from .harness import BURNER  # noqa: E402  (single source of the burner address)

    if args.list_miners:
        # Default engine transport is curl (harness): urllib truncates
        # this server's chunked catalogue response on this VM
        # (IncompleteRead at ~16KB of a 28KB body, observed 8 Nov 2026),
        # while curl fetches it whole. Tests inject a fake transport.
        client = DirectAskClient(transport=transport or curl_transport)
        try:
            miners = client.miners(args.intent)
        except Exception as e:  # free GET, but the engine can be flaky
            print(f"CATALOGUE FETCH FAILED: {type(e).__name__}: {e}. "
                  "No purchase was made; retry the command.", file=sys.stderr)
            return 5
        print(f"{len(miners)} live miners for {args.intent}")
        for entry in miners:
            print(json.dumps(entry)[:300])
        return 0

    wanted = []
    if args.providers:
        wanted = [p.strip() for p in args.providers.split(",") if p.strip()]
    if args.miner:
        wanted.append(args.miner.strip())
    if not args.traps or not wanted:
        print("NO PURCHASE MADE: a live run needs --traps <json> and "
              "--providers <id[,id...]> (or --miner <id>). Nothing was bought.",
              file=sys.stderr)
        return 3

    # Trap set first: its sha256 is recorded in every output file, and
    # a bad trap file must fail before any network or spend. The loader
    # is chosen by the file's own intent: ONCHAIN_METRIC_VERIFY_GENERAL
    # files go through the metric loader (traptest/metric.py), which
    # validates metric traps; everything else uses the TX_LOOKUP
    # loader. The metric path is additive — the TX_LOOKUP path is
    # unchanged.
    metric_mode = False
    try:
        _peek = json.loads(Path(args.traps).read_text())
        if _peek.get("intent") == "ONCHAIN_METRIC_VERIFY_GENERAL":
            metric_mode = True
        if metric_mode:
            trap_doc, traps, traps_sha256 = load_metric_traps(args.traps)
        else:
            trap_doc, traps, traps_sha256 = load_traps(args.traps)
    except (OSError, ValueError, KeyError) as e:
        print(f"TRAP FILE ERROR: {args.traps}: {e}", file=sys.stderr)
        return 3
    by_id = {t["trap_id"]: t for t in trap_doc["traps"]}
    print(f"{len(traps)} traps from {args.traps} "
          f"(sha256 {traps_sha256[:16]}...)")

    # Output path: append-only. Refuse to overwrite an existing file
    # unless --append; on --append the trap set must match.
    out_path = Path(args.out) if args.out else None
    existing_doc = None
    existing_pairs = set()
    retryable_pairs = set()  # cap-skipped pairs, re-buyable (see below)
    if out_path is not None and out_path.exists():
        if not args.append:
            print(f"REFUSED: output file already exists: {out_path}. "
                  "The runner is append-only and never overwrites a "
                  "results file. Re-run with --out <new file>, or pass "
                  "--append to add new rows to this file (already-scored "
                  "pairs are not re-bought).", file=sys.stderr)
            return 6
        try:
            existing_doc = json.loads(out_path.read_text())
        except (OSError, ValueError) as e:
            print(f"REFUSED: --append target is not a readable results "
                  f"file: {out_path}: {e}", file=sys.stderr)
            return 6
        if existing_doc.get("traps_sha256") != traps_sha256:
            print(f"REFUSED: --append target {out_path} was written for a "
                  "different trap set (sha256 mismatch). Different traps "
                  "go in a new --out file.", file=sys.stderr)
            return 7
        existing_pairs = {(r.get("trap_id"), r.get("provider_id"))
                          for r in existing_doc.get("scores") or []
                          if not r.get("skipped_cap")}
        # Cap-skipped rows are NOT scored pairs: they were never
        # attempted, so a re-run with a raised cap must be able to
        # buy them. They are kept in the file as history and the
        # stale row is replaced (not duplicated) when re-attempted —
        # see the loop below. Added 13 Nov 2026.
        retryable_pairs = {(r.get("trap_id"), r.get("provider_id"))
                           for r in existing_doc.get("scores") or []
                           if r.get("skipped_cap")}
        print(f"--append: {len(existing_pairs)} scored pairs already in "
              f"{out_path}; they will not be re-bought."
              + (f" {len(retryable_pairs)} cap-skipped pairs are "
                 f"retryable with a raised cap."
                 if retryable_pairs else ""))
    # Per-run records (Loop 3 --append fix): the file's "runs" list
    # carries one record per invocation. A pre-fix file has no "runs"
    # — synthesise one record from its top-level fields so its totals
    # still join the sums in _records_top_level.
    if existing_doc:
        prior_records = list(existing_doc.get("runs") or [])
        if not prior_records:
            prior_records = [_synthesise_legacy_run_record(existing_doc)]
    else:
        prior_records = []
    if out_path is None and not args.dry_run:
        print("NO PURCHASE MADE: --out <results file> is required for a "
              "live run (the runner never overwrites; point it at a new "
              "file, or an existing one with --append). Nothing was bought.",
              file=sys.stderr)
        return 3

    # Key file: friendly error, zero spend, zero network. Checked
    # before any catalogue fetch or purchase — and before the payment
    # provider is constructed (unless one was injected, e.g. by tests).
    key_path = Path(args.key)
    key = None
    if payment_provider is None:
        try:
            key = read_key_file(key_path)
        except MissingKeyError as e:
            print(str(e), file=sys.stderr)
            return 4
        if args.payment == "escrow":
            payment_provider = make_escrow_provider(key)
        else:
            payment_provider = make_x402_provider(key, validity_seconds=55)

    client = DirectAskClient(transport=transport or curl_transport,
                             payment_provider=payment_provider,
                             payment_mode=args.payment,
                             max_call_usd=MAX_CALL_USD)

    # Resolve the requested providers against a FRESH catalogue fetch.
    # A re-run scores whoever the catalogue returns for these ids;
    # an id absent from the catalogue is refused, never bought stale.
    # The fetch is a free GET; the engine can truncate a chunked
    # response, so one retry is allowed before refusing cleanly.
    miners = None
    last_err = None
    for attempt in range(2):
        try:
            miners = client.miners(args.intent)
            break
        except Exception as e:  # noqa: BLE001 — any transport failure
            last_err = e
            print(f"catalogue fetch attempt {attempt + 1} failed "
                  f"({type(e).__name__}: {e}); retrying once...",
                  file=sys.stderr)
    if miners is None:
        print(f"CATALOGUE FETCH FAILED: {type(last_err).__name__}: "
              f"{last_err}. No purchase was made; retry the command.",
              file=sys.stderr)
        return 5
    by_mid = {}
    for entry in miners:
        if isinstance(entry, dict):
            mid = entry.get("id") or entry.get("miner_id") or entry.get("minerId")
            if mid is not None:
                by_mid[str(mid)] = entry
    print(f"{len(by_mid)} live miners in fresh catalogue: {sorted(by_mid)}")
    missing = [w for w in wanted if w not in by_mid]
    if missing:
        print(f"REFUSED: provider(s) {missing} not in the freshly fetched "
              f"catalogue for {args.intent}; refusing to buy from a stale "
              f"id. Live miners: {sorted(by_mid)}", file=sys.stderr)
        return 5
    provider_ids = wanted
    for mid in provider_ids:
        print(f"provider {mid}: {by_mid[mid].get('name')} "
              f"(catalogue cost_per_call is NOT a price — price comes "
              f"from the live 402 challenge)")

    # Balance address: the payer of the key actually used (the x402
    # provider exposes it as .payer), NOT the hardcoded burner 3 —
    # the old code reported burner 3's balances even when --key
    # pointed at a different burner. Burner 3 stays the default only
    # when no key-derived payer is available (e.g. an injected
    # provider without .payer). Fixed 13 Nov 2026.
    payer_addr = getattr(payment_provider, "payer", None) or BURNER

    run_id = _new_run_id()
    if args.dry_run:
        n_new = sum(1 for t in traps for mid in provider_ids
                    if (t.trap_id, mid) not in existing_pairs)
        print(f"DRY RUN OK: {len(traps)} traps x {len(provider_ids)} "
              f"providers = {n_new} new (trap, provider) pairs, "
              f"max cost ${n_new * CALL_PRICE_USD:.2f} at the "
              f"${CALL_PRICE_USD:.2f}/call docs figure (per-call ceiling "
              f"${MAX_CALL_USD:.2f}, cap ${args.spend_cap:.2f}), run-id "
              f"would be {run_id}, payer would be {payer_addr}, output "
              f"would go to "
              f"{out_path or '(no --out given)'}. "
              f"Nothing bought, nothing written.")
        return 0

    bal_before, eth_before = balance_reader(payer_addr)
    print(f"burner before: {payer_addr} {bal_before} test USDC, "
          f"{eth_before} Sepolia ETH")

    # Escrow rail: the settlement record is the node's ledger, not a
    # per-call on-chain tx — read the escrow available balance before
    # the loop so the post-loop drop can be checked against the billed
    # total. A failed ledger read here is non-fatal (the after-read
    # and the per-row receipts still land); it is recorded below.
    ledger_before = ledger_error = None
    if args.payment == "escrow":
        try:
            ledger_before = ledger_reader(payer_addr)
            print(f"escrow before: available "
                  f"{int(ledger_before.get('available') or 0) / 1e6:.2f} "
                  f"USDC (deposited "
                  f"{int(ledger_before.get('deposited') or 0) / 1e6:.2f})")
        except Exception as e:  # noqa: BLE001 — ledger read is best-effort
            ledger_error = f"{type(e).__name__}: {e}"
            print(f"ESCROW LEDGER READ FAILED (before): {ledger_error}",
                  file=sys.stderr)

    # Pre-flight escrow-balance check (F3): refuse cleanly before
    # spending if the ledger cannot cover this run's planned cost.
    # Without it a short ledger buys until the node rejects each call
    # and the rejections land as provider FAIL rows. The check is
    # skipped when the ledger could not be read (best-effort read
    # above) — a failed read must not block a run, the node still
    # refuses any call it cannot settle.
    if args.payment == "escrow" and ledger_before is not None:
        n_new = sum(1 for t in traps for mid in provider_ids
                    if (t.trap_id, mid) not in existing_pairs
                    or (t.trap_id, mid) in retryable_pairs)
        planned = min(n_new * CALL_PRICE_USD, args.spend_cap)
        available_usd = int(ledger_before.get("available") or 0) / 1e6
        if available_usd < planned:
            print(f"ESCROW BALANCE SHORT: ledger available "
                  f"${available_usd:.2f} cannot cover this run's planned "
                  f"${planned:.2f} ({n_new} new pairs at "
                  f"${CALL_PRICE_USD:.2f}/call, cap ${args.spend_cap:.2f}). "
                  f"No purchase was made. Fund the escrow ledger first "
                  f"(depositUSDC on the ledger diamond — see "
                  f"docs/how-to-run.md §4 step 3) or narrow the run.",
                  file=sys.stderr)
            return 5

    rows = list(existing_doc.get("scores") or []) if existing_doc else []
    new_rows = []
    spent = 0.0
    escrow_credit = 0.0
    # This run's own billed/credited totals. ``spent`` above is
    # cumulative across --append runs (seeded from the existing file),
    # so the post-loop ledger check MUST compare the ledger drop
    # against run_spent only — comparing it against cumulative spent
    # reads False on every correct --append escrow run.
    run_spent = 0.0
    run_escrow_credit = 0.0
    if existing_doc:
        spent = float(existing_doc.get("total_cost_usd") or 0)
        escrow_credit = float(existing_doc.get("escrow_credit_usd") or 0)

    # Spend guard (F4): the live 402 challenge amount is checked
    # against the remaining cap BEFORE any payment is attempted, so
    # the cap is charged against the challenge amount, not the assumed
    # $0.01. The pre-loop check below is only the cheap planning
    # check; this guard is authoritative. Reads ``spent`` at call
    # time (closure over the local, which the loop updates).
    def spend_guard(amount_usd):
        return spent + amount_usd <= args.spend_cap
    client.spend_guard = spend_guard

    def _current_snapshot():
        """This invocation's run record as known so far. Ledger-after
        fields stay None until the post-loop ledger read (the final
        block replaces this snapshot with the completed record)."""
        is_escrow = ledger_before is not None
        return {
            "run_id": run_id,
            "provider_ids": list(provider_ids),
            "providers": {mid: by_mid[mid].get("name") for mid in provider_ids},
            "cost_usd": round(run_spent, 4),
            "escrow_credit_usd": round(run_escrow_credit, 4),
            "spend_cap_usd": args.spend_cap,
            "rows": len(new_rows),
            "escrow_ledger_before_usdc": (
                int(ledger_before.get("available") or 0) / 1e6
                if is_escrow else None),
            "escrow_ledger_after_usdc": None,
            "escrow_ledger_drop_usdc": None,
            "escrow_ledger_billed_usdc": (
                round(run_spent, 4) if is_escrow else None),
            "escrow_ledger_credit_usdc": (
                round(run_escrow_credit, 4) if is_escrow else None),
            "escrow_ledger_unbilled_usdc": None,
            "receipt_verified_ledger": None,
            "escrow_ledger_alt_verified": None,
            "burner_balance_before_usdc": bal_before,
            "burner_balance_after_usdc": None,
            "burner_eth_before": eth_before,
            "burner_eth_after": None,
        }

    def save():
        # Per-run records (Loop 3): the top level is DERIVED from the
        # runs list by _records_top_level — providers are the union
        # across runs, totals are sums — so an --append invocation can
        # never again overwrite the file's totals with its own values.
        # Mid-run the current record's ledger-after fields are None
        # (the post-loop ledger read has not happened yet), so the
        # ledger totals below cover completed runs only until the
        # final block replaces this record with the completed one.
        records = [*prior_records, _current_snapshot()]
        doc = dict(existing_doc) if existing_doc else {}
        doc.update({
            "data_kind": "LIVE",
            "run": run_id,
            "run_ids": ([*(existing_doc.get("run_ids") or [])]
                        if existing_doc else []) + [run_id],
            "intent": args.intent,
            "traps_file": args.traps,
            "traps_sha256": traps_sha256,
            "freeze_time_utc": trap_doc.get("freeze_time_utc"),
            "runs": records,
            "substitutions": [],
            "spend_cap_usd": args.spend_cap,
            "burner_address": payer_addr,
            "scores": rows,
        })
        doc.update(_records_top_level(records))
        # Atomic (F8): temp file + fsync + rename, so a crash mid-write
        # cannot corrupt the results file.
        atomic_write_text(out_path, json.dumps(doc, indent=2))

    def buy_once(trap, miner_id):
        # F12: pass the catalogue entry already fetched above instead
        # of re-fetching the catalogue for every buy.
        if metric_mode:
            # Metric traps carry their own canonical ask params
            # (address/block/chain/metric from the intent's live
            # request schema); TX_LOOKUP traps send tx_hash.
            params = params_for_trap(trap)
        else:
            params = {"tx_hash": trap.tx_hash, "chain": "base-sepolia"}
        return client.buy_result(args.intent, miner_id, params,
                                 miner_entry=by_mid[miner_id])

    for trap in traps:
        for miner_id in provider_ids:
            label = f"{trap.trap_id} x {miner_id}"
            if (trap.trap_id, miner_id) in existing_pairs:
                print(f"{label}: already scored in {out_path} — skipping, no re-buy")
                continue
            if (trap.trap_id, miner_id) in retryable_pairs:
                # Re-attempting a cap-skipped pair: drop its stale
                # skipped row so the fresh row replaces it instead of
                # duplicating the (trap, provider) pair in the file.
                rows[:] = [r for r in rows
                           if not (r.get("trap_id") == trap.trap_id
                                   and r.get("provider_id") == miner_id
                                   and r.get("skipped_cap"))]
            if spent + CALL_PRICE_USD > args.spend_cap:
                print(f"CAP: stopping before {label} (spent {spent})")
                row = {**fail_row(trap, miner_id, "spend cap reached, not attempted"),
                       "skipped_cap": True}
                rows.append(row)
                new_rows.append(row)
                save()
                continue
            try:
                result = buy_once(trap, miner_id)
            except SpendCapRefusedError as e:
                # The runner's own budget refused the live challenge
                # amount mid-run: a skipped_cap row, NOT a provider
                # FAIL — the provider did nothing wrong. Same row
                # shape as the pre-loop planning check, so it is
                # excluded from pass-rate denominators and re-buyable
                # with a raised cap. The per-call-ceiling refusal
                # (>$0.05) is a plain PaymentRequiredError and stays
                # a FAIL row below.
                print(f"{label}: SKIPPED (spend cap): {str(e)[:200]}")
                row = {**fail_row(trap, miner_id,
                                  f"{type(e).__name__}: {str(e)}"),
                       "skipped_cap": True}
                rows.append(row)
                new_rows.append(row)
                escrow_credit += float(row.get("escrow_credit_usd") or 0)
                run_escrow_credit += float(row.get("escrow_credit_usd") or 0)
                save()
                continue
            except (TransportHTTPError, PurchaseFailedError, PaymentRequiredError,
                    UnknownMinerError) as e:
                # Single retry ONLY if nothing was paid: transport-level
                # failure on the first POST (status 0) with no 402 seen.
                retryable = isinstance(e, TransportHTTPError) and e.response.status == 0
                if retryable:
                    print(f"{label}: transport failure pre-payment, one retry")
                    try:
                        result = buy_once(trap, miner_id)
                    except Exception as e2:
                        print(f"{label}: FAILED after retry: {type(e2).__name__}: {str(e2)[:200]}")
                        # Full error string to fail_row: it parses the
                        # payment.status structurally and truncates the
                        # stored field itself (F7). A cap refusal on
                        # the retry is still a skip, not a FAIL.
                        if isinstance(e2, SpendCapRefusedError):
                            row = {**fail_row(trap, miner_id,
                                              f"{type(e2).__name__}: {str(e2)}"),
                                   "skipped_cap": True}
                        else:
                            row = fail_row(trap, miner_id,
                                           f"{type(e2).__name__}: {str(e2)}")
                        rows.append(row)
                        new_rows.append(row)
                        escrow_credit += float(row.get("escrow_credit_usd") or 0)
                        run_escrow_credit += float(row.get("escrow_credit_usd") or 0)
                        save()
                        continue
                else:
                    print(f"{label}: FAILED: {type(e).__name__}: {str(e)[:200]} "
                          f"(a failed call may still have settled $0.01 "
                          f"into escrow credit — never assumed $0)")
                    row = fail_row(trap, miner_id,
                                   f"{type(e).__name__}: {str(e)}")
                    rows.append(row)
                    new_rows.append(row)
                    escrow_credit += float(row.get("escrow_credit_usd") or 0)
                    run_escrow_credit += float(row.get("escrow_credit_usd") or 0)
                    save()
                    continue
            except Exception as e:  # noqa: BLE001 — per-pair containment (F4)
                # One bad pair (e.g. a 200 with a garbage non-JSON
                # body) must never crash the whole run: record an
                # honest fail row with the exception type and keep
                # going. No payment was attempted on this path, so
                # no retry: the failure may be post-payment state
                # we cannot safely re-enter.
                print(f"{label}: FAILED (unexpected {type(e).__name__}): "
                      f"{str(e)[:200]} — recorded as a fail row, run continues")
                row = fail_row(trap, miner_id,
                               f"{type(e).__name__}: {str(e)}")
                rows.append(row)
                new_rows.append(row)
                escrow_credit += float(row.get("escrow_credit_usd") or 0)
                run_escrow_credit += float(row.get("escrow_credit_usd") or 0)
                save()
                continue
            if result.charged:
                # Charge the cap against what the call actually cost:
                # the served cost when reported, else the 402 challenge
                # amount that was signed (F4) — never an assumed $0.
                charged_cost = float(result.cost_usd
                                     if result.cost_usd is not None
                                     else (result.challenge_amount_usd or 0))
                spent += charged_cost
                run_spent += charged_cost
            if metric_mode:
                row = build_metric_scored_row(trap, by_id[trap.trap_id],
                                              miner_id, args.intent, result)
            else:
                row = build_scored_row(trap, by_id[trap.trap_id], miner_id,
                                       args.intent, result)
            print(f"{label}: charged={result.charged} cost={result.cost_usd} "
                  f"passed={row['passed']} status={row['normalised_answer'].get('status')!r} "
                  f"norm={row['normalisation_notes']}")
            rows.append(row)
            new_rows.append(row)
            save()

    # Verify settlement receipts on-chain for the new rows only.
    # Post-loop failures must NOT propagate as a traceback: the rows
    # are already saved, so record the failure in the output doc and
    # exit non-zero cleanly (F8).
    verification_error = None
    try:
        verified, total = receipt_verifier(new_rows)
        if total:
            if args.payment == "escrow":
                # Escrow receipts carry a receipt_hash/epoch_id and
                # NO tx_hash by design, so verify_receipts honestly
                # counts them 0/N "settled" on-chain — printing that
                # as "0/N settled" reads as a settlement failure.
                # Settlement proof for this rail is the ledger drop
                # below, not an on-chain tx.
                print(f"escrow receipts: {total} receipt(s) carry "
                      f"receipt_hash/epoch_id, no per-call on-chain tx "
                      f"by design; settlement proof is the ledger drop "
                      f"(see below)")
            else:
                print(f"receipts verified on-chain: {verified}/{total} settled")
    except Exception as e:  # noqa: BLE001 — any verifier/RPC failure
        verification_error = f"{type(e).__name__}: {e}"
        print(f"RECEIPT VERIFICATION FAILED: {verification_error}. "
              f"Rows are already saved in {out_path}; totals below are "
              f"recorded where available.", file=sys.stderr)

    balance_error = None
    bal_after = eth_after = None
    try:
        bal_after, eth_after = balance_reader(payer_addr)
    except Exception as e:  # noqa: BLE001 — any balance/RPC failure
        balance_error = f"{type(e).__name__}: {e}"
        print(f"BALANCE READ FAILED: {balance_error}. Rows are already "
              f"saved in {out_path}; after-balances are unavailable.",
              file=sys.stderr)

    # Escrow rail: read the ledger after the loop and check the
    # available-balance drop against the billed total. Escrow charges
    # land in the next ledger epoch, so the drop is the settlement
    # proof — receipt_verified_onchain stays False for escrow rows by
    # design (their receipts carry a receipt_hash/epoch_id, no tx_hash).
    ledger_after = None
    ledger_verified = None
    ledger_drop = None
    ledger_alt_verified = None
    if args.payment == "escrow":
        try:
            ledger_after = ledger_reader(payer_addr)
            if ledger_before is not None:
                ledger_drop = (int(ledger_before.get("available") or 0)
                               - int(ledger_after.get("available") or 0)) / 1e6
                # Compare the drop against THIS run's billed total
                # only (run_spent), never the cumulative total: on an
                # --append run the drop is this run's charges while
                # cumulative spent includes every earlier run.
                # Whether a failed call's escrow_credit_pending $0.01
                # also debits `available` immediately is NOT
                # established from the node's ledger semantics, so
                # the credit term is NOT in the verified comparison
                # — it is recorded as a second figure below instead
                # of silently picking the formula that reads True.
                # A False here stays evidence, not a gate: charges
                # land in the next ledger epoch, so epoch lag can
                # legitimately read False on a correct run, and it
                # never changes the exit code.
                ledger_verified = abs(ledger_drop - run_spent) < 0.005
                ledger_alt_verified = (
                    abs(ledger_drop - (run_spent + run_escrow_credit)) < 0.005)
                print(f"escrow after: available "
                      f"{int(ledger_after.get('available') or 0) / 1e6:.2f} "
                      f"USDC, drop ${ledger_drop:.2f} vs this run billed "
                      f"${run_spent:.2f} — "
                      f"ledger verified: {ledger_verified}")
        except Exception as e:  # noqa: BLE001 — ledger read is best-effort
            ledger_error = f"{type(e).__name__}: {e}"
            print(f"ESCROW LEDGER READ FAILED (after): {ledger_error}",
                  file=sys.stderr)

    doc = json.loads(out_path.read_text())
    doc["run"] = run_id
    # Persist the post-loop receipt verification flags: verify_receipts
    # mutates the in-memory rows in place, and the disk copy re-read
    # above predates those mutations — without this line the verified
    # flags (and settlement tx hashes) were silently discarded on
    # every run through this runner (found 9 Nov 2026: the 8 Nov
    # replay file and the expansion files all carried zero
    # receipt_verified_onchain flags despite "24/24 settled" logs).
    doc["scores"] = rows
    run_ids = list(doc.get("run_ids") or [])
    if run_id not in run_ids:
        run_ids.append(run_id)
    doc["run_ids"] = run_ids
    # Complete this invocation's run record with the post-loop
    # readings and re-derive the top level from the full runs list,
    # so the file's totals are the SUM across runs (and its provider
    # list the union), not this run alone — the Loop 3 --append fix.
    completed = _current_snapshot()
    completed["rows"] = len(new_rows)
    completed["burner_balance_after_usdc"] = bal_after
    completed["burner_eth_after"] = eth_after
    if args.payment == "escrow" and ledger_after is not None:
        completed["escrow_ledger_after_usdc"] = (
            int(ledger_after.get("available") or 0) / 1e6)
        completed["escrow_ledger_unbilled_usdc"] = (
            int(ledger_after.get("unbilled") or 0) / 1e6)
    if args.payment == "escrow":
        if ledger_drop is not None:
            completed["escrow_ledger_drop_usdc"] = round(ledger_drop, 4)
        completed["receipt_verified_ledger"] = ledger_verified
        completed["escrow_ledger_alt_verified"] = ledger_alt_verified
    records = [*prior_records, completed]
    doc["runs"] = records
    doc.update(_records_top_level(records))
    doc["spend_cap_usd"] = args.spend_cap
    if args.payment == "escrow":
        doc["payment_rail"] = "escrow"
        doc["escrow_settlement"] = ("epoch ledger roots — no per-call "
                                    "on-chain tx; receipt_verified_onchain "
                                    "is False by design for escrow rows")
    if verification_error:
        doc["receipt_verification_error"] = verification_error
    if balance_error:
        doc["balance_read_error"] = balance_error
    if ledger_error:
        doc["escrow_ledger_read_error"] = ledger_error
    atomic_write_text(out_path, json.dumps(doc, indent=2))
    if verification_error or balance_error:
        print(f"DONE WITH POST-LOOP ERRORS ({run_id}): {len(new_rows)} "
              f"new rows, spent ${spent:.2f}; see receipt_verification_error / "
              f"balance_read_error in {out_path}.", file=sys.stderr)
        return 8
    print(f"DONE ({run_id}): {len(new_rows)} new rows, spent ${spent:.2f}, "
          f"balance {bal_before} -> {bal_after} USDC (drop {bal_before - bal_after:.2f}), "
          f"ETH {eth_before} -> {eth_after}"
          + (f", escrow ledger verified: {ledger_verified}"
             if args.payment == "escrow" and ledger_verified is not None
             else ""))
    for mid in provider_ids:
        rs = [r for r in new_rows if r.get("provider_id") == mid and not r.get("skipped_cap")]
        p = sum(1 for r in rs if r.get("passed"))
        print(f"  {mid}: {p}/{len(rs)} passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

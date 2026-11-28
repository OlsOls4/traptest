"""Build docs/leaderboard/results-metric.json from the live metric runs.

Reads results-live/metric-run-2026-11-29.json (TxLens + ZK + 71021,
Loop 2) and results-live/metric-livecert-2026-11-28.json (LiveCert
4433, Loop 4 worker E, 28 Nov 2026) plus
traps-metric-frozen-2026-11-29.json, and derives the ranked table,
field accuracy and unservable list from the rows.
The first run file's top level is derived from per-run records
(``runs[]``) since the Loop 3 re-emit, which repaired the pre-fix
--append overwrite wart (top-level providers/ledger fields used to
describe the last run only). Run 1's ledger check — drop $0.12 ==
billed $0.12, receipt_verified_ledger True — is recorded in the
file's runs[0]. The LiveCert file is a single run:
run-20261128T233626Z-616997, ledger $0.43 -> $0.31, drop $0.12 ==
billed $0.12, receipt_verified_ledger True.

Usage: python3 scripts/build_metric_results.py   (from the repo root)
Writes docs/leaderboard/results-metric.json.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN_FILES = [ROOT / "results-live" / "metric-run-2026-11-29.json",
             ROOT / "results-live" / "metric-livecert-2026-11-28.json"]
TRAPS_FILE = ROOT / "traps-metric-frozen-2026-11-29.json"
OUT = ROOT / "docs" / "leaderboard" / "results-metric.json"

NAMES = {"9002": "TxLens",
         "732261": "ZK Authenticated Ethereum Account Metrics",
         "71021": "ETH Balance At Block",
         "4433": "LiveCert"}


def main():
    runs = [json.loads(p.read_text()) for p in RUN_FILES]
    run = runs[0]
    traps_doc = json.loads(TRAPS_FILE.read_text())
    scores = [r for f in runs for r in f["scores"]]
    run_ids = [rid for f in runs for rid in (f.get("run_ids") or [f.get("run")])]
    served = [r for r in scores if r.get("answer") is not None]
    failed = [r for r in scores if r.get("answer") is None]

    table = {}
    field_accuracy = {}
    for pid in sorted({r["provider_id"] for r in served}):
        rows = [r for r in served if r["provider_id"] == pid]
        passed = sum(1 for r in rows if r["passed"])
        fc = sum(1 for r in rows for f in r["fields"] if f["passed"])
        fs = sum(len(r["fields"]) for r in rows)
        table[pid] = {"passed": passed, "rows": len(rows),
                      "total_cost_usd": round(
                          sum(r["cost_usd"] or 0 for r in rows), 4),
                      "pass_rate_served": passed / len(rows) if rows else 0.0}
        field_accuracy[pid] = {"correct": fc, "scored": fs,
                               "accuracy": fc / fs if fs else None}

    unservable = []
    for pid in sorted({r["provider_id"] for r in failed}):
        rows = [r for r in failed if r["provider_id"] == pid]
        served_n = sum(1 for r in scores
                       if r["provider_id"] == pid and r.get("answer") is not None)
        if served_n:
            continue
        err = (rows[0].get("error") or "")[:200]
        unservable.append({
            "provider_id": pid, "name": NAMES.get(pid, pid),
            "attempts": len(rows),
            "reason": err,
            "escrow_credit_usd": sum(r.get("escrow_credit_usd") or 0
                                     for r in rows),
            "note": ("Served 0 of 12. " +
                     ("The miner itself rejected every ask with HTTP 400 "
                      "invalid_params (engine 500 wrapping it): the engine's "
                      "request builder cannot send the address param to this "
                      "miner's /metric endpoint (catalogue: 'address needs "
                      "the request builder')."
                      if pid == "732261" else
                      "The engine itself refused every ask with HTTP 503 "
                      "no_compatible_miner: no request built for a miner "
                      "serving this intent carries the resolved inputs.")),
        })

    doc = {
        "data_kind": "LIVE",
        "run": "metric-2026-11-28",
        "run_ids": run_ids,
        "source_file": ("results-live/metric-run-2026-11-29.json + "
                        "results-live/metric-livecert-2026-11-28.json"),
        "intent": "ONCHAIN_METRIC_VERIFY_GENERAL",
        "traps_file": "traps-metric-frozen-2026-11-29.json",
        "traps_sha256": run["traps_sha256"],
        "freeze_time_utc": traps_doc["freeze_time_utc"],
        "provider_ids": sorted({r["provider_id"] for r in scores}),
        "providers": {pid: NAMES.get(pid, pid)
                      for pid in sorted({r["provider_id"] for r in scores})},
        "table": table,
        "field_accuracy": field_accuracy,
        "unservable": unservable,
        "scoring_semantics": traps_doc["scoring_semantics"],
        "method": (
            "Second TrapTest intent (Loop 2, 28 Nov 2026). 12 frozen traps: "
            "8 native-balance + 4 tx_count (nonce) reads for one address at "
            "pinned Ethereum mainnet block 26516566 (hash "
            "0x298f10a7003338144952478cf0c1140754be4eb39b567df78d8eb48e59db0b38), "
            "ground truth from two independent public RPCs with exact "
            "agreement. Ask params are the intent's canonical schema "
            "(address/block/chain/metric; chain ethereum). Scored fields: "
            "address, block, chain, value. Balance value passes within "
            "1000 wei (1e-6 Gwei, the response schema's 6-decimal "
            "precision); tx_count must match exactly. Chain 'base-sepolia' "
            "is NOT in this intent: the engine rejects it with HTTP 400 "
            "invalid_params (probed free, 28 Nov 2026), so the queried "
            "chain is Ethereum mainnet while payment stays testnet USDC on "
            "Sepolia."
        ),
        "spend_usd": {
            "billed": 0.24,
            "per_provider_billed": {"9002": 0.12, "4433": 0.12,
                                    "732261": 0.0, "71021": 0.0},
            "spend_cap": 0.50,
            # Run 1 (TxLens + 732261) ledger check, from run 1's printed
            # post-loop summary — the run file's top-level ledger fields
            # were overwritten by the --append run 2 (see module
            # docstring). Run 2 (71021) billed $0.00, ledger $0.56 -> $0.56.
            "escrow_ledger_before_usdc": 0.68,
            "escrow_ledger_after_usdc": 0.56,
            "escrow_ledger_drop_usdc": 0.12,
            "receipt_verified_ledger": True,
            # LiveCert run (Loop 4 worker E, 28 Nov 2026,
            # run-20261128T233626Z-616997): billed $0.12, ledger
            # $0.43 -> $0.31, drop $0.12 == billed $0.12,
            # receipt_verified_ledger True (file level). No top-up:
            # the ledger still held $0.43 after the TX_LOOKUP
            # LiveCert probe ($0.55 -> $0.43) and the ChainWire
            # frozen retry2 ($0.43 -> $0.43, $0 billed).
            "livecert_escrow_ledger_before_usdc": 0.43,
            "livecert_escrow_ledger_after_usdc": 0.31,
            "livecert_escrow_ledger_drop_usdc": 0.12,
            "livecert_receipt_verified_ledger": True,
            "escrow_top_up_usdc": 0.50,
            "escrow_top_up_note": (
                "Ledger available was $0.18 at run time (another "
                "agent's unbilled charges had drawn it down from $0.50 "
                "earlier the same evening), below the $0.24 the run "
                "needed — the runner refused cleanly pre-flight, $0 "
                "spent. Topped up $0.50 test USDC (approve + "
                "depositUSDC, Sepolia txs "
                "0x18fbc76248167125693a1e55a8f3a4b786611bea67c2e777672246d5fd5e0166 "
                "and 0x0e2a3de4deb9ddb2d8144fe78bef15ec02885fc94ec0fed23ab8235933198299; "
                "first approve attempt reverted on out-of-gas — the mock "
                "token's approve costs ~129k gas, the 120k limit was "
                "short). Ledger $0.68 at run 1 start. The top-up is "
                "testnet USDC the project already held (burner 27.48 -> "
                "26.98); it is escrow balance, not spend — only the "
                "$0.12 billed is spend."
            ),
            "wallet_before_usdc": 26.98,
            "wallet_after_usdc": 26.98,
        },
        "scores": scores,
    }
    OUT.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"wrote {OUT}")
    print(f"  table: {table}")
    print(f"  field_accuracy: {field_accuracy}")
    print(f"  unservable: {[u['provider_id'] for u in unservable]}")
    print(f"  scores: {len(scores)} rows "
          f"({len(served)} served, {len(failed)} failed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

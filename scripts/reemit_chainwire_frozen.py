#!/usr/bin/env python3
"""One-off repair: re-emit results-live/chainwire-frozen-2026-11-28.json
with per-run ledger records (Loop 3 coordinator reconciliation,
28 Nov 2026).

The file was written by a run + an --append invocation of the pre-fix
runner, whose top level described the LAST invocation only: run =
run-20261128T231356Z-49bf13 (the append), ledger $0.55 -> $0.55,
while total_cost_usd $0.01 was cumulative. This script does NOT
re-run any provider call and does NOT edit any row: it rebuilds
only the top level from the per-run records below, using the fixed
runner's own _records_top_level() derivation, and asserts the result
is self-consistent.

Per-run evidence (no re-running; sources cited per record):
- Run 1, run-20261128T231115Z-a42723 (ChainWire 1707307): 12 rows,
  1 served (t01 passed 5/5), 11 refused HTTP 422, billed $0.01,
  ledger $0.56 -> $0.55, drop $0.01 == billed,
  receipt_verified_ledger True — worker C run log
  (hidden_files/chainwire-frozen-2026-11-28-log.md §1, DONE lines
  and ledger table). Burner 26.98/26.98, ETH
  0.04263112409908745 (file's own top level; escrow runs never move
  the wallet). Alt-verified is NOT recorded for run 1 anywhere, so
  it is None here (not invented).
- Append, run-20261128T231356Z-49bf13: 0 new rows (all 12 skipped
  as already-scored), billed $0.00, ledger $0.55 -> $0.55, drop
  $0.00, receipt_verified_ledger True — the file's own top level,
  which IS the append invocation's values (pre-fix runner wrote
  them), and the worker C run log §1.

Usage: python3 scripts/reemit_chainwire_frozen.py (from repo root)
Refuses to run twice: if the file already has a "runs" list, exit
non-zero unless --force is given.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from traptest.harness import atomic_write_text
from traptest.run import _records_top_level

ROOT = Path(__file__).resolve().parent.parent
RUN_FILE = ROOT / "results-live" / "chainwire-frozen-2026-11-28.json"

RUN_1_ID = "run-20261128T231115Z-a42723"
APPEND_ID = "run-20261128T231356Z-49bf13"


def _rows_sha(scores):
    return hashlib.sha256(
        json.dumps(scores, sort_keys=True).encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true",
                        help="rebuild even if the file already has runs")
    args = parser.parse_args()

    doc = json.loads(RUN_FILE.read_text())
    if doc.get("runs") and not args.force:
        print(f"REFUSED: {RUN_FILE} already has per-run records "
              "(re-emit already applied). Use --force to rebuild.",
              file=sys.stderr)
        return 1
    scores = doc["scores"]
    rows_before_sha = _rows_sha(scores)
    providers = dict(doc.get("providers") or {})
    assert set(providers) == {"1707307"}, providers
    assert providers["1707307"].startswith("ChainWire"), providers
    alt_append = doc.get("escrow_ledger_alt_verified")

    run_1 = {
        "run_id": RUN_1_ID,
        "provider_ids": ["1707307"],
        "providers": dict(providers),
        "cost_usd": 0.01,
        "escrow_credit_usd": 0.0,
        "spend_cap_usd": 0.15,
        "rows": 12,
        "escrow_ledger_before_usdc": 0.56,
        "escrow_ledger_after_usdc": 0.55,
        "escrow_ledger_drop_usdc": 0.01,
        "escrow_ledger_billed_usdc": 0.01,
        "escrow_ledger_credit_usdc": 0.0,
        "escrow_ledger_unbilled_usdc": None,
        "receipt_verified_ledger": True,
        "escrow_ledger_alt_verified": None,
        "burner_balance_before_usdc": 26.98,
        "burner_balance_after_usdc": 26.98,
        "burner_eth_before": 0.04263112409908745,
        "burner_eth_after": 0.04263112409908745,
        "source": ("Worker C run log §1 (chainwire-frozen-2026-11-28-log.md): "
                   "billed $0.01; ledger $0.56 -> $0.55; file-level "
                   "receipt_verified_ledger True (drop == billed). "
                   "1/12 served (t01 passed), 11/12 refused HTTP 422."),
    }
    append = {
        "run_id": APPEND_ID,
        "provider_ids": ["1707307"],
        "providers": dict(providers),
        "cost_usd": 0.0,
        "escrow_credit_usd": 0.0,
        "spend_cap_usd": 0.15,
        "rows": 0,
        "escrow_ledger_before_usdc": 0.55,
        "escrow_ledger_after_usdc": 0.55,
        "escrow_ledger_drop_usdc": 0.0,
        "escrow_ledger_billed_usdc": 0.0,
        "escrow_ledger_credit_usdc": 0.0,
        "escrow_ledger_unbilled_usdc": 0.75,
        "receipt_verified_ledger": True,
        "escrow_ledger_alt_verified": alt_append,
        "burner_balance_before_usdc": 26.98,
        "burner_balance_after_usdc": 26.98,
        "burner_eth_before": 0.04263112409908745,
        "burner_eth_after": 0.04263112409908745,
        "source": ("The file's own pre-repair top level, which the pre-fix "
                   "runner wrote from the append invocation alone. "
                   "0 new rows (all 12 skipped as already-scored)."),
    }

    # --- assertions: the records must match the recorded rows --------
    assert len(scores) == 12, f"rows: {len(scores)} != 12"
    assert doc.get("run_ids") == [RUN_1_ID, APPEND_ID], doc.get("run_ids")
    assert sum(1 for r in scores if r.get("answer") is not None) == 1
    assert sum(1 for r in scores if r.get("passed")) == 1
    assert round(sum(r.get("cost_usd") or 0 for r in scores), 4) == 0.01

    records = [dict(run_1), dict(append)]
    top = _records_top_level(records)
    doc["runs"] = records
    doc.update(top)
    doc["reemit_note"] = {
        "reemitted": "2026-11-28 Loop 3 (no provider call re-run; rows untouched)",
        "why": ("Pre-fix --append wart: the top level described the append "
                "invocation only (run run-20261128T231356Z-49bf13, ledger "
                "$0.55 -> $0.55, drop $0.00) while total_cost_usd $0.01 was "
                "cumulative. Top level is now derived from runs[] by "
                "traptest.run._records_top_level."),
        "run_1_ledger_source": run_1["source"],
        "append_ledger_source": append["source"],
        "rows_sha256_unchanged": rows_before_sha,
    }

    # --- assertions: the re-emitted top level is self-consistent -----
    assert doc["total_cost_usd"] == 0.01
    assert doc["total_cost_usd"] == round(
        sum(r["cost_usd"] for r in records), 4)
    assert doc["total_cost_usd"] == round(
        sum(r.get("cost_usd") or 0 for r in scores), 4)
    assert doc["escrow_ledger_before_usdc"] == 0.56
    assert doc["escrow_ledger_after_usdc"] == 0.55
    assert doc["escrow_ledger_drop_usdc"] == 0.01
    assert doc["escrow_ledger_drop_usdc"] == round(
        doc["escrow_ledger_before_usdc"]
        - doc["escrow_ledger_after_usdc"], 4)
    assert doc["escrow_ledger_run_billed_usdc"] == 0.01
    assert doc["receipt_verified_ledger"] is True
    assert doc["provider_ids"] == ["1707307"]
    assert _rows_sha(doc["scores"]) == rows_before_sha, "rows changed!"

    atomic_write_text(RUN_FILE, json.dumps(doc, indent=2))
    print(f"re-emitted {RUN_FILE}")
    print(f"  total_cost_usd {doc['total_cost_usd']} "
          f"(runs 0.01 + 0.00; rows sum 0.01)")
    print(f"  ledger {doc['escrow_ledger_before_usdc']} -> "
          f"{doc['escrow_ledger_after_usdc']} "
          f"(drop {doc['escrow_ledger_drop_usdc']} == billed "
          f"{doc['escrow_ledger_run_billed_usdc']}, verified "
          f"{doc['receipt_verified_ledger']})")
    print(f"  providers {doc['provider_ids']}  rows 12 (unchanged, "
          f"sha {rows_before_sha[:16]}...)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

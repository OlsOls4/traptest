#!/usr/bin/env python3
"""One-off repair: re-emit results-live/metric-run-2026-11-29.json with
per-run ledger records (Loop 3, 28 Nov 2026).

The file was written by two --append invocations of the pre-fix
runner, whose top level described the LAST run only: total_cost_usd
$0.12 but ledger drop $0.00, providers only 71021. This script does
NOT re-run any provider call and does NOT edit any row: it rebuilds
only the top level from the per-run records below, using the fixed
runner's own _records_top_level() derivation, and asserts the result
is self-consistent (top-level totals == sum of per-run records ==
sum of the rows).

Per-run evidence (no re-running; sources cited per record):
- Run 1, run-20261128T222059Z-4f4552 (TxLens 9002 + ZK 732261):
  rows 1-24 of the file, billed $0.12, ledger $0.68 -> $0.56,
  drop $0.12 == billed, receipt_verified_ledger True — Loop 2
  metric build log §4 ("Run 1", ledger values from the printed
  post-loop summary; the file's own top level never recorded them
  because run 2 overwrote it). Burner wallet 26.98 test USDC
  before/after (build log §4: 27.48 -> 26.98 after the $0.50 escrow
  top-up deposit, before run 1; escrow runs never move the wallet).
  Sepolia ETH for run 1 is NOT recorded anywhere, so it is None
  here (not invented); the top-level ETH figures come from run 2.
- Run 2, run-20261128T222459Z-9a6169 (ETH Balance At Block 71021):
  rows 25-36 of the file, billed $0.00, ledger $0.56 -> $0.56,
  drop $0.00, receipt_verified_ledger True — the file's own
  top-level fields, which ARE run 2's values (the pre-fix runner
  wrote them). Burner 26.98/26.98, ETH 0.04263112409908745,
  escrow unbilled $0.74, all from the same top level.

Usage: python3 scripts/reemit_metric_run.py   (from the repo root)
Refuses to run twice: if the file already has a "runs" list, exit
non-zero unless --force is given (which rebuilds the records from
the same sources and re-asserts).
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
RUN_FILE = ROOT / "results-live" / "metric-run-2026-11-29.json"

RUN_1_ID = "run-20261128T222059Z-4f4552"
RUN_2_ID = "run-20261128T222459Z-9a6169"

RUN_1 = {
    "run_id": RUN_1_ID,
    "provider_ids": ["9002", "732261"],
    "providers": {"9002": "TxLens",
                  "732261": "ZK Authenticated Ethereum Account Metrics"},
    "cost_usd": 0.12,
    "escrow_credit_usd": 0.0,
    "spend_cap_usd": 0.5,
    "rows": 24,
    "escrow_ledger_before_usdc": 0.68,
    "escrow_ledger_after_usdc": 0.56,
    "escrow_ledger_drop_usdc": 0.12,
    "escrow_ledger_billed_usdc": 0.12,
    "escrow_ledger_credit_usdc": 0.0,
    "escrow_ledger_unbilled_usdc": None,
    "receipt_verified_ledger": True,
    "escrow_ledger_alt_verified": True,
    "burner_balance_before_usdc": 26.98,
    "burner_balance_after_usdc": 26.98,
    "burner_eth_before": None,
    "burner_eth_after": None,
    "source": ("Loop 2 metric build log §4 (run 1): ledger $0.68 -> $0.56, "
               "drop $0.12 == billed $0.12, receipt_verified_ledger True; "
               "burner 26.98 after the $0.50 top-up deposit. Rows 1-24."),
}

RUN_2 = {
    "run_id": RUN_2_ID,
    "provider_ids": ["71021"],
    "providers": {"71021": "ETH Balance At Block"},
    "cost_usd": 0.0,
    "escrow_credit_usd": 0.0,
    "spend_cap_usd": 0.5,
    "rows": 12,
    "escrow_ledger_before_usdc": 0.56,
    "escrow_ledger_after_usdc": 0.56,
    "escrow_ledger_drop_usdc": 0.0,
    "escrow_ledger_billed_usdc": 0.0,
    "escrow_ledger_credit_usdc": 0.0,
    "escrow_ledger_unbilled_usdc": 0.74,
    "receipt_verified_ledger": True,
    "escrow_ledger_alt_verified": True,
    "burner_balance_before_usdc": 26.98,
    "burner_balance_after_usdc": 26.98,
    "burner_eth_before": 0.04263112409908745,
    "burner_eth_after": 0.04263112409908745,
    "source": ("The file's own pre-repair top level, which the pre-fix "
               "runner wrote from run 2 alone. Rows 25-36."),
}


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

    # --- assertions: the records must match the recorded rows --------
    assert len(scores) == 36, f"rows: {len(scores)} != 36"
    assert doc.get("run_ids") == [RUN_1_ID, RUN_2_ID], doc.get("run_ids")
    run1_rows, run2_rows = scores[:24], scores[24:]
    assert {r["provider_id"] for r in run1_rows} == {"9002", "732261"}
    assert sum(1 for r in run1_rows if r["provider_id"] == "9002") == 12
    assert sum(1 for r in run1_rows if r["provider_id"] == "732261") == 12
    assert all(r["provider_id"] == "71021" for r in run2_rows)
    assert round(sum(r.get("cost_usd") or 0 for r in run1_rows), 4) == 0.12
    assert round(sum(r.get("cost_usd") or 0 for r in run2_rows), 4) == 0.0
    # TxLens served 12/12, 0/12 passed, field accuracy 24/48.
    txlens = [r for r in run1_rows if r["provider_id"] == "9002"]
    assert all(r.get("receipt_present") for r in txlens)
    assert sum(1 for r in txlens if r.get("passed")) == 0
    assert sum(1 for r in txlens for f in r.get("fields", [])
               if f.get("passed")) == 24
    assert sum(len(r.get("fields", [])) for r in txlens) == 48
    # ZK + 71021 served 0/12 each (no answer, no receipt, $0).
    for pid in ("732261", "71021"):
        rows = [r for r in scores if r["provider_id"] == pid]
        assert len(rows) == 12
        assert all(r.get("answer") is None for r in rows)
        assert all(not r.get("receipt_present") for r in rows)

    records = [dict(RUN_1), dict(RUN_2)]
    top = _records_top_level(records)
    doc["runs"] = records
    doc.update(top)
    doc["reemit_note"] = {
        "reemitted": "2026-11-28 Loop 3 (no provider call re-run; rows untouched)",
        "why": ("Pre-fix --append wart: the top level described run 2 "
                "only (providers [71021], ledger $0.56 -> $0.56, drop "
                "$0.00) while total_cost_usd $0.12 was cumulative. "
                "Top level is now derived from runs[] by "
                "traptest.run._records_top_level."),
        "run_1_ledger_source": RUN_1["source"],
        "run_2_ledger_source": RUN_2["source"],
        "rows_sha256_unchanged": rows_before_sha,
    }

    # --- assertions: the re-emitted top level is self-consistent -----
    assert doc["total_cost_usd"] == 0.12
    assert doc["total_cost_usd"] == round(
        sum(r["cost_usd"] for r in records), 4)
    assert doc["total_cost_usd"] == round(
        sum(r.get("cost_usd") or 0 for r in scores), 4)
    assert doc["escrow_ledger_before_usdc"] == 0.68
    assert doc["escrow_ledger_after_usdc"] == 0.56
    assert doc["escrow_ledger_drop_usdc"] == 0.12
    assert doc["escrow_ledger_drop_usdc"] == round(
        doc["escrow_ledger_before_usdc"]
        - doc["escrow_ledger_after_usdc"], 4)
    assert doc["escrow_ledger_run_billed_usdc"] == 0.12
    assert doc["receipt_verified_ledger"] is True
    assert doc["provider_ids"] == ["9002", "732261", "71021"]
    assert doc["providers"] == {
        "9002": "TxLens",
        "732261": "ZK Authenticated Ethereum Account Metrics",
        "71021": "ETH Balance At Block"}
    assert _rows_sha(doc["scores"]) == rows_before_sha, "rows changed!"

    atomic_write_text(RUN_FILE, json.dumps(doc, indent=2))
    print(f"re-emitted {RUN_FILE}")
    print(f"  total_cost_usd {doc['total_cost_usd']} "
          f"(runs 0.12 + 0.00; rows sum 0.12)")
    print(f"  ledger {doc['escrow_ledger_before_usdc']} -> "
          f"{doc['escrow_ledger_after_usdc']} "
          f"(drop {doc['escrow_ledger_drop_usdc']} == billed "
          f"{doc['escrow_ledger_run_billed_usdc']}, verified "
          f"{doc['receipt_verified_ledger']})")
    print(f"  providers {doc['provider_ids']}  rows 36 (unchanged, "
          f"sha {rows_before_sha[:16]}...)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

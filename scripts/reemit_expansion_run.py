#!/usr/bin/env python3
"""One-off repair: re-emit results-live/expansion-run-2026-11-09.json
with a per-run ledger record (Loop 11 follow-up, 1 Dec 2026).

This is the last file carrying the pre-Loop-3 --append wart (Judge A
I3): no ``runs`` list, and its top level mixed cumulative totals with
last-run values — total_cost_usd $0.29 (cumulative across both
sub-runs) against burner balances 28.96 -> 28.91 / drop $0.05 (run 2's
window only) and provider_ids ['1707307'] (run 2's providers only).
Same pattern as Loop 10's scripts/reemit_truvian_refresh.py: build
the run records from the file's own figures, derive the top level
with the fixed runner's own ``traptest.run._records_top_level``, and
assert the result is self-consistent. This script does NOT re-run any
provider call and does NOT edit any row: the scores section is
sha-verified byte-identical before and after.

Differences from the truvian re-emit (this file is NOT truvian):
- TWO records, not one collapsed record. The file's own ``sub_runs``
  documents two sub-runs, and a single record synthesised from the
  top level would misattribute run 1 (Truvian 8453 + TxLens 9002) to
  run 2's provider (1707307). Each record is built from its
  ``sub_runs`` entry and verified against the actual rows
  partitioned by provider_id (run 1: 24 rows, $0.24; run 2: 12 rows,
  $0.05, 5 served + 7 cap-skipped).
- X402-ERA, NOT ESCROW. This file predates the escrow rail: its
  escrow ledger fields are all None and there is no ledger data to
  derive from. No escrow figures are applied to the records or the
  top level — ``_records_top_level`` emits escrow keys only when a
  record carries ledger data, so the top-level escrow fields stay
  None exactly as before. Per-row ``receipt_verified_onchain`` flags
  (backfilled 9 Nov) are untouched.
- The derived top-level ``balance_drop_usdc`` becomes $0.35, not
  $0.29. That is the wallet window (first run's before 29.26 ->
  last run's after 28.91), and it INCLUDES the $0.06 probe spend
  that happened between the two sub-runs — documented in the file's
  own ``accounting_reconciliation_note``. It is NOT the file's cost:
  the per-run drops sum to $0.24 + $0.05 = $0.29 = total_cost_usd.
  The old top-level drop ($0.05) was run 2's window only; the new
  figure is the true first-before/last-after window, and the
  per-run records now make both readings unambiguous.

Per-run evidence (no re-running; sources are the file itself):
- Run run-20261109T130832Z-ec1e41 (Truvian 8453 + TxLens 9002,
  expansion set t13-t24): 24 rows (12 per provider), 24 charged at
  $0.01, cost $0.24, burner 29.26 -> 29.02, drop $0.24. Matches the
  file's sub_runs[0] and the row partition exactly.
- Run run-20261109T132120Z-ff6620 (ChainWire 1707307, expansion
  set t13-t24): 12 rows, 5 charged at $0.01 ($0.05), 4 passed, 7
  cap-skipped ($0.00), burner 28.96 -> 28.91, drop $0.05. Matches
  the file's sub_runs[1] and the row partition exactly.

Usage: python3 scripts/reemit_expansion_run.py (from repo root)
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
RUN_FILE = ROOT / "results-live" / "expansion-run-2026-11-09.json"

RUN_1 = "run-20261109T130832Z-ec1e41"
RUN_2 = "run-20261109T132120Z-ff6620"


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

    # --- assertions: the file's own figures must agree before any
    # derivation is trusted -----------------------------------------
    assert doc.get("run") == RUN_2, doc.get("run")
    assert doc.get("run_ids") == [RUN_1, RUN_2], doc.get("run_ids")
    assert doc.get("total_cost_usd") == 0.29
    assert doc.get("escrow_credit_usd") == 0.0
    assert doc.get("escrow_ledger_before_usdc") is None
    assert doc.get("escrow_ledger_after_usdc") is None
    assert doc.get("escrow_ledger_drop_usdc") is None
    assert doc.get("escrow_ledger_run_billed_usdc") is None
    assert doc.get("escrow_ledger_run_credit_usdc") is None
    assert doc.get("receipt_verified_ledger") is None
    sub_runs = doc.get("sub_runs") or []
    assert len(sub_runs) == 2, sub_runs
    assert [s["run_id"] for s in sub_runs] == [RUN_1, RUN_2]
    assert len(scores) == 36, f"rows: {len(scores)} != 36"
    assert round(sum(r.get("cost_usd") or 0 for r in scores), 4) == 0.29

    # Row partition by provider_id must match sub_runs exactly.
    def _part(provider_ids):
        rows = [r for r in scores if r["provider_id"] in provider_ids]
        return {
            "rows": len(rows),
            "cost": round(sum(r.get("cost_usd") or 0 for r in rows), 4),
            "charged": sum(1 for r in rows if r.get("charged")),
            "passed": sum(1 for r in rows if r.get("passed")),
            "skipped": sum(1 for r in rows if r.get("skipped_cap")),
        }

    part1 = _part({"8453", "9002"})
    assert part1 == {"rows": 24, "cost": 0.24, "charged": 24,
                     "passed": 4, "skipped": 0}, part1
    assert sub_runs[0]["rows"] == 24 and sub_runs[0]["cost_usd"] == 0.24
    assert sub_runs[0]["burner_balance_before_usdc"] == 29.26
    assert sub_runs[0]["burner_balance_after_usdc"] == 29.02
    assert sub_runs[0]["balance_drop_usdc"] == 0.24
    part2 = _part({"1707307"})
    assert part2 == {"rows": 12, "cost": 0.05, "charged": 5,
                     "passed": 4, "skipped": 7}, part2
    assert sub_runs[1]["rows"] == 12 and sub_runs[1]["cost_usd"] == 0.05
    assert sub_runs[1]["rows_served"] == 5
    assert sub_runs[1]["rows_cap_skipped"] == 7
    assert sub_runs[1]["burner_balance_before_usdc"] == 28.96
    assert sub_runs[1]["burner_balance_after_usdc"] == 28.91
    assert sub_runs[1]["balance_drop_usdc"] == 0.05

    records = [
        {
            "run_id": RUN_1,
            "provider_ids": ["8453", "9002"],
            "providers": {
                "8453": "Truvian Exact On-Chain Truth Engine",
                "9002": "TxLens",
            },
            "cost_usd": 0.24,
            "escrow_credit_usd": 0.0,
            "rows": 24,
            "escrow_ledger_before_usdc": None,
            "escrow_ledger_after_usdc": None,
            "escrow_ledger_drop_usdc": None,
            "escrow_ledger_billed_usdc": None,
            "escrow_ledger_credit_usdc": None,
            "escrow_ledger_unbilled_usdc": None,
            "receipt_verified_ledger": None,
            "escrow_ledger_alt_verified": None,
            "burner_balance_before_usdc": 29.26,
            "burner_balance_after_usdc": 29.02,
            "burner_eth_before": None,
            "burner_eth_after": None,
            "synthesised_from_legacy_top_level": True,
            "synthesised_derived_fields": [],
            "synthesised_from_sub_runs": True,
            "synthesised_note": (
                "Built from the file's own sub_runs[0] and verified "
                "against the 24 rows for providers 8453/9002 "
                "(24 charged, $0.24, 4 passed). X402-era: no escrow "
                "ledger data exists, so all escrow fields are None."),
        },
        {
            "run_id": RUN_2,
            "provider_ids": ["1707307"],
            "providers": {
                "1707307": "ChainWire Cross-Checked Transaction Lookup",
            },
            "cost_usd": 0.05,
            "escrow_credit_usd": 0.0,
            "rows": 12,
            "escrow_ledger_before_usdc": None,
            "escrow_ledger_after_usdc": None,
            "escrow_ledger_drop_usdc": None,
            "escrow_ledger_billed_usdc": None,
            "escrow_ledger_credit_usdc": None,
            "escrow_ledger_unbilled_usdc": None,
            "receipt_verified_ledger": None,
            "escrow_ledger_alt_verified": None,
            "burner_balance_before_usdc": 28.96,
            "burner_balance_after_usdc": 28.91,
            "burner_eth_before": None,
            "burner_eth_after": None,
            "synthesised_from_legacy_top_level": True,
            "synthesised_derived_fields": [],
            "synthesised_from_sub_runs": True,
            "synthesised_note": (
                "Built from the file's own sub_runs[1] and verified "
                "against the 12 rows for provider 1707307 (5 charged, "
                "$0.05, 4 passed, 7 cap-skipped). X402-era: no escrow "
                "ledger data exists, so all escrow fields are None."),
        },
    ]

    top = _records_top_level(records)
    doc["runs"] = records
    doc.update(top)
    doc["reemit_note"] = {
        "reemitted": "2026-12-01 Loop 11 follow-up (no provider call "
                     "re-run; rows untouched)",
        "why": ("Pre-Loop-3 --append wart, last instance: no runs[] "
                "list, and the top level mixed cumulative totals "
                "(total $0.29, provider_ids run-2-only) with last-run "
                "balances (28.96 -> 28.91, drop $0.05). Two run "
                "records are now built from the file's own sub_runs "
                "entries, verified against the row partition by "
                "provider, and the top level is derived from runs[] "
                "by traptest.run._records_top_level."),
        "run_ledger_source": ("The file's own sub_runs entries plus "
                              "its 36 rows (24 charged $0.24 in run 1; "
                              "5 charged $0.05 + 7 cap-skipped in run "
                              "2). X402-era: no escrow ledger data "
                              "exists anywhere in the file, so no "
                              "escrow figure was derived or applied."),
        "balance_drop_note": ("Derived top-level balance_drop_usdc "
                              "$0.35 is the wallet window (first run's "
                              "before 29.26 -> last run's after 28.91) "
                              "and INCLUDES the $0.06 probe spend "
                              "between the sub-runs, per the file's "
                              "accounting_reconciliation_note. It is "
                              "NOT the file's cost: per-run drops sum "
                              "to $0.24 + $0.05 = $0.29 = "
                              "total_cost_usd. The old top-level drop "
                              "($0.05) was run 2's window only."),
        "rows_sha256_unchanged": rows_before_sha,
    }

    # --- assertions: the re-emitted top level is self-consistent ---
    assert doc["total_cost_usd"] == 0.29
    assert doc["total_cost_usd"] == round(
        sum(r["cost_usd"] for r in records), 4)
    assert doc["total_cost_usd"] == round(
        sum(r.get("cost_usd") or 0 for r in scores), 4)
    assert doc["provider_ids"] == ["8453", "9002", "1707307"]
    assert doc["providers"] == {
        "8453": "Truvian Exact On-Chain Truth Engine",
        "9002": "TxLens",
        "1707307": "ChainWire Cross-Checked Transaction Lookup",
    }
    assert doc["escrow_credit_usd"] == 0.0
    # X402-era: no escrow figure may appear at top level. The file
    # never carried escrow keys at all (.get returns None); assert
    # absence-or-None rather than indexing a missing key.
    assert doc.get("escrow_ledger_before_usdc") is None
    assert doc.get("escrow_ledger_after_usdc") is None
    assert doc.get("escrow_ledger_drop_usdc") is None
    assert doc.get("escrow_ledger_run_billed_usdc") is None
    assert doc.get("escrow_ledger_run_credit_usdc") is None
    assert doc.get("receipt_verified_ledger") is None
    # Wallet window: first-before -> last-after (includes the $0.06
    # inter-run probe spend; see balance_drop_note above).
    assert doc["burner_balance_before_usdc"] == 29.26
    assert doc["burner_balance_after_usdc"] == 28.91
    assert doc["balance_drop_usdc"] == 0.35
    assert round(sum(r["burner_balance_before_usdc"]
                     - r["burner_balance_after_usdc"]
                     for r in records), 4) == 0.29
    assert _rows_sha(doc["scores"]) == rows_before_sha, "rows changed!"

    atomic_write_text(RUN_FILE, json.dumps(doc, indent=2))
    print(f"re-emitted {RUN_FILE}")
    print(f"  total_cost_usd {doc['total_cost_usd']} "
          f"(runs 0.24 + 0.05; rows sum 0.29)")
    print(f"  providers {doc['provider_ids']}  rows 36 (unchanged, "
          f"sha {rows_before_sha[:16]}...)")
    print(f"  burner window {doc['burner_balance_before_usdc']} -> "
          f"{doc['burner_balance_after_usdc']} "
          f"(drop {doc['balance_drop_usdc']}; per-run drops sum 0.29)")
    print("  escrow fields: all None (x402-era, unchanged)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

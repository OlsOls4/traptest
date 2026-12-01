#!/usr/bin/env python3
"""One-off repair: re-emit results-live/truvian-refresh-2026-11-28.json
with a per-run ledger record (Loop 10, 1 Dec 2026).

The file was written by the pre-fix runner (no ``runs`` list): its top
level recorded a ledger $0.30 -> $0.18 but left
``escrow_ledger_drop_usdc`` / ``escrow_ledger_run_billed_usdc`` /
``escrow_ledger_run_credit_usdc`` as None. That is the residual Loop 3
wart Loop 10 fixed in the runner: appending any run onto the file
synthesised those Nones forward, and the top level then read total
$0.12, drop $0.12, billed $0.00. This script does NOT re-run any
provider call and does NOT edit any row: it builds the file's single
run record from its own top level with the fixed runner's own
``_synthesise_legacy_run_record()`` (which derives a missing drop
from before-minus-after, a missing billed from the drop when
escrow credit is $0.00, and a missing ledger credit from the file's
total escrow credit), derives the top level with the fixed
runner's own ``_records_top_level()``, and asserts the result is
self-consistent.

Per-run evidence (no re-running; sources are the file itself):
- Run run-20261128T210333Z-e9ba6b (Truvian 8453, expansion set):
  12 rows, 12 charged at $0.01, 12 passed (field 47/47), rows cost
  sum $0.12 == total_cost_usd $0.12; ledger $0.30 -> $0.18, so the
  drop is $0.12; escrow_credit_usd $0.00, so billed == drop == $0.12
  (both verification formulas agree at zero credit);
  receipt_verified_ledger True (file's own top level).
- The file's own ``escrow_ledger_unbilled_usdc`` $0.12 is preserved
  as the record's unbilled figure.

Usage: python3 scripts/reemit_truvian_refresh.py (from repo root)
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
from traptest.run import _records_top_level, _synthesise_legacy_run_record

ROOT = Path(__file__).resolve().parent.parent
RUN_FILE = ROOT / "results-live" / "truvian-refresh-2026-11-28.json"

RUN_ID = "run-20261128T210333Z-e9ba6b"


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
    assert set(providers) == {"8453"}, providers
    assert providers["8453"].startswith("Truvian"), providers
    assert doc.get("run") == RUN_ID, doc.get("run")
    assert doc.get("run_ids") == [RUN_ID], doc.get("run_ids")

    # --- assertions: the file's own figures must agree before any
    # derivation is trusted -----------------------------------------
    assert len(scores) == 12, f"rows: {len(scores)} != 12"
    assert sum(1 for r in scores if r.get("passed")) == 12
    assert sum(1 for r in scores if r.get("charged")) == 12
    assert round(sum(r.get("cost_usd") or 0 for r in scores), 4) == 0.12
    assert doc.get("total_cost_usd") == 0.12
    assert doc.get("escrow_credit_usd") == 0.0
    assert doc.get("escrow_ledger_before_usdc") == 0.30
    assert doc.get("escrow_ledger_after_usdc") == 0.18

    record = _synthesise_legacy_run_record(doc)
    assert record["synthesised_from_legacy_top_level"] is True
    assert record["escrow_ledger_drop_usdc"] == 0.12
    assert record["escrow_ledger_billed_usdc"] == 0.12
    assert record["escrow_ledger_credit_usdc"] == 0.0
    # Values, not the derived-fields list, are asserted here: on a
    # --force rebuild of an already-repaired file the drop/billed are
    # already recorded, so they are not re-derived. The derivation
    # itself is covered by tests/test_append_runs.py::TestLegacyMissingDropBilled.

    records = [record]
    top = _records_top_level(records)
    doc["runs"] = records
    doc.update(top)
    doc["reemit_note"] = {
        "reemitted": "2026-12-01 Loop 10 (no provider call re-run; rows untouched)",
        "why": ("Pre-fix --append wart, residual form: the top level "
                "recorded a ledger $0.30 -> $0.18 but left drop/billed/"
                "credit as None, so the next --append synthesised those "
                "Nones forward and the file read total $0.12, drop "
                "$0.12, billed $0.00. The single run record is now "
                "derived from the file's own top level by "
                "traptest.run._synthesise_legacy_run_record (drop from "
                "before-minus-after, billed from the drop at zero "
                "escrow credit) and the top level from runs[] by "
                "traptest.run._records_top_level."),
        "run_ledger_source": ("The file's own top level (ledger $0.30 "
                              "-> $0.18, total $0.12, credit $0.00) plus "
                              "its 12 rows (12 charged, rows cost sum "
                              "$0.12, 12 passed)."),
        "rows_sha256_unchanged": rows_before_sha,
    }

    # --- assertions: the re-emitted top level is self-consistent ---
    assert doc["total_cost_usd"] == 0.12
    assert doc["total_cost_usd"] == round(
        sum(r["cost_usd"] for r in records), 4)
    assert doc["total_cost_usd"] == round(
        sum(r.get("cost_usd") or 0 for r in scores), 4)
    assert doc["escrow_ledger_before_usdc"] == 0.30
    assert doc["escrow_ledger_after_usdc"] == 0.18
    assert doc["escrow_ledger_drop_usdc"] == 0.12
    assert doc["escrow_ledger_drop_usdc"] == round(
        doc["escrow_ledger_before_usdc"]
        - doc["escrow_ledger_after_usdc"], 4)
    assert doc["escrow_ledger_run_billed_usdc"] == 0.12
    assert doc["receipt_verified_ledger"] is True
    assert doc["provider_ids"] == ["8453"]
    assert _rows_sha(doc["scores"]) == rows_before_sha, "rows changed!"

    atomic_write_text(RUN_FILE, json.dumps(doc, indent=2))
    print(f"re-emitted {RUN_FILE}")
    print(f"  total_cost_usd {doc['total_cost_usd']} "
          f"(runs 0.12; rows sum 0.12)")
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

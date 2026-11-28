#!/usr/bin/env python3
"""Merge the Loop 2 control-completion invocations into one results file.

Loop 2 (28 Nov 2026 evening) completed the control re-run in four
runner invocations because the stock runner buys the full cross
product of (traps in file) x (providers) per invocation and --append
requires an identical traps_sha256, so the exact 31 wanted pairs could
not be bought in one invocation:

  inv1  traps-frozen-rem-8453.json  providers 8453          3 served (t10-t12 x Truvian)
  inv2  traps-frozen-rem-9002.json  providers 9002          4 served (t09-t12 x TxLens)
  inv3  traps-frozen-2026-11-09.json providers 1707307,9002 23 served (t13-t24 x ChainWire,
                                                              t13-t23 x TxLens; t24 x TxLens
                                                              cap-skipped on float 0.23000000000000007)
  inv4  traps-t24-9002.json         providers 9002          1 served (t24 x TxLens)

Each invocation file is a genuine runner output with its own ledger
verification (all four receipt_verified_ledger True). This script ONLY
concatenates the served rows (skipped_cap rows -- never attempted,
never bought -- are dropped and counted) and recomputes the file-level
totals from the rows plus the recorded per-invocation ledger values.
It never edits a row. Assertions fail loudly on any mismatch:
exactly 31 served rows, no duplicate (trap, provider) pair,
every served row receipt_present + payment_mode escrow + charged,
ledger drop (first before -> last after) == summed billed == $0.31.

This is the in-repo copy of the Loop 2 merge script: it reads the
invocation files from results-live/control-rerun-2-invocations/ (not
/tmp/loop2, which no longer exists) and the subset trap manifests
from the repo root. Two corrections vs the Loop 2 original, both
recorded in the output's merge_note: (a) the original's merge_note
mislabelled every source filename as "inv4-t24-9002.json" (a stale
loop variable); the filenames below are the real ones. (b) the
original's traps_file entry pointed at "/tmp/loop2" for the subset
files; the entries below name the in-repo subset manifests and
their sha256s.

Usage: python3 scripts/merge_control_rerun_2.py [--out <path>]
Default --out is results-live/control-rerun-2-2026-11-29.json (the
published completion file); pass a different --out to verify the
reproduction without overwriting it.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INV = ROOT / "results-live" / "control-rerun-2-invocations"
OUT_DEFAULT = ROOT / "results-live" / "control-rerun-2-2026-11-29.json"

SOURCES = [
    ("inv1", INV / "inv1-frozen-8453.json"),
    ("inv2", INV / "inv2-frozen-9002.json"),
    ("inv3", INV / "inv3-expansion.json"),
    ("inv4", INV / "inv4-t24-9002.json"),
]

# Subset trap manifests (repo root) used by inv1/inv2/inv4, with the
# sha256 each invocation file records. inv3 used the full expansion
# file traps-frozen-2026-11-09.json.
SUBSET_MANIFESTS = {
    "traps-frozen-rem-8453.json":
        "62e132aff22161873380e92388fdfd9df31bd82fcd5afee37794bd236e8a0466",
    "traps-frozen-rem-9002.json":
        "f780642f81653f93e1c15fc4d43c62e40a5272c4f12975249793fdb9743bfc45",
    "traps-t24-9002.json":
        "f3f94f67b5d29a5440fb84628aeb38a2ba266f1247eb8ce652b2eab0709dfc2b",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(OUT_DEFAULT),
                        help="merged output path (default: %(default)s)")
    args = parser.parse_args()
    out = Path(args.out)

    docs = []
    for label, path in SOURCES:
        docs.append((label, path, json.loads(path.read_text())))

    # The subset manifests in the repo root must hash to the shas the
    # invocation files record — otherwise the recipe is not the run.
    for name, sha in SUBSET_MANIFESTS.items():
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        assert actual == sha, f"{name}: sha {actual} != {sha}"

    served, skipped = [], []
    for label, path, doc in docs:
        for row in doc["scores"]:
            if row.get("skipped_cap"):
                skipped.append((label, row.get("trap_id"),
                                row.get("provider_id")))
            else:
                served.append(row)

    # --- assertions: the merge must be exact or it refuses to write -
    assert len(served) == 31, f"served rows: {len(served)} != 31"
    pairs = [(r["trap_id"], r["provider_id"]) for r in served]
    assert len(set(pairs)) == 31, "duplicate (trap, provider) pair in served rows"
    assert all(r.get("receipt_present") for r in served), "a served row lacks a receipt"
    assert all(r.get("payment_mode") == "escrow" for r in served), "a served row is not escrow"
    assert all(r.get("charged") for r in served), "a served row is not charged"
    assert all(abs(float(r.get("cost_usd") or 0) - 0.01) < 1e-9 for r in served), "a served row is not $0.01"
    for label, path, doc in docs:
        assert doc.get("receipt_verified_ledger") is True, f"{label}: ledger not verified"

    billed = round(sum(float(r["cost_usd"]) for r in served), 4)
    assert billed == 0.31, f"billed {billed} != 0.31"
    ledger_before = docs[0][2]["escrow_ledger_before_usdc"]   # 0.49 (after the $0.01 smoke)
    ledger_after = docs[-1][2]["escrow_ledger_after_usdc"]    # 0.18
    drop = round(ledger_before - ledger_after, 4)
    assert drop == billed, f"ledger drop {drop} != billed {billed}"
    assert docs[0][2]["burner_balance_before_usdc"] == docs[-1][2]["burner_balance_after_usdc"] == 27.48

    # --- per-provider tallies (served rows only) ----------------------
    def tally(provider):
        rows = [r for r in served if r["provider_id"] == provider]
        passed = sum(1 for r in rows if r.get("passed"))
        fields = [f for r in rows for f in (r.get("fields") or [])]
        fpass = sum(1 for f in fields if f.get("passed"))
        return {"rows": len(rows), "passed": passed, "fields_passed": fpass,
                "fields_total": len(fields)}

    providers = {}
    for _, _, doc in docs:
        providers.update(doc.get("providers") or {})

    doc = {
        "data_kind": "LIVE",
        "run": docs[-1][2]["run"],
        "run_ids": [d["run"] for _, _, d in docs],
        "intent": "ONCHAIN_TX_LOOKUP_GENERAL",
        "traps_file": [
            "traps-frozen-rem-8453.json + traps-frozen-rem-9002.json "
            "(frozen remainder, subset manifests in the repo root)",
            "traps-frozen-2026-11-09.json (expansion set)",
            "traps-t24-9002.json (t24 remainder, subset manifest in the repo root)",
        ],
        "traps_sha256": ["0f84494bc8a6b1773aa74f2f9e3c15b6e7eb42b397c8849bbea3068bd4a1d534",
                         "940a00400477e0aefb38afe1da20fb98cc03b187e7218da252d322fd4699b5ba"],
        "freeze_time_utc": ["2026-11-06T13:59:42Z", "2026-11-09T13:07:38Z"],
        "provider_ids": ["8453", "9002", "1707307"],
        "providers": providers,
        "substitutions": [],
        "spend_cap_usd": 0.40,
        "total_cost_usd": billed,
        "escrow_credit_usd": 0.0,
        "burner_address": docs[0][2]["burner_address"],
        "burner_balance_before_usdc": docs[0][2]["burner_balance_before_usdc"],
        "burner_eth_before": docs[0][2]["burner_eth_before"],
        "scores": served,
        "burner_balance_after_usdc": docs[-1][2]["burner_balance_after_usdc"],
        "burner_eth_after": docs[-1][2]["burner_eth_after"],
        "balance_drop_usdc": 0.0,
        "payment_rail": "escrow",
        "escrow_settlement": ("epoch ledger roots — no per-call "
                              "on-chain tx; receipt_verified_onchain "
                              "is False by design for escrow rows"),
        "escrow_ledger_before_usdc": ledger_before,
        "escrow_ledger_after_usdc": ledger_after,
        "escrow_ledger_unbilled_usdc": docs[-1][2].get("escrow_ledger_unbilled_usdc"),
        "receipt_verified_ledger": True,
        "escrow_ledger_drop_usdc": drop,
        "escrow_ledger_run_billed_usdc": billed,
        "escrow_ledger_run_credit_usdc": 0.0,
        "escrow_ledger_alt_verified": True,
        # The $0.01 gap (Loop 3 finding 7): this file starts at ledger
        # $0.49 while the partial control file ends at $0.50, because
        # the $0.01 smoke call ran between them. Preserved verbatim
        # from the published completion file, except the smoke file's
        # location, which is now in-repo (it was previously only in
        # the goal hidden_files).
        "ledger_gap_note": (
            "Ledger gap $0.01: this file starts at escrow ledger $0.49 "
            "while the partial control file "
            "results-live/control-rerun-2026-11-28.json ends at $0.50 "
            "because a $0.01 smoke call (run-20261128T221205Z-c7ec02, "
            "t01 x Truvian 8453, 28 Nov 22:12 UTC, ledger $0.50 -> $0.49, "
            "billed $0.01, receipt_verified_ledger True) ran between "
            "them; it is recorded separately in "
            "results-live/control-rerun-2-invocations/smoke-2026-11-29.json "
            "and in NEITHER control file."),
        "merge_note": {
            "merged_from": [f"{label}: {path.name} (run {d['run']}, "
                            f"billed ${d['total_cost_usd']:.2f}, "
                            f"ledger {d['escrow_ledger_before_usdc']:.2f} -> "
                            f"{d['escrow_ledger_after_usdc']:.2f}, "
                            f"receipt_verified_ledger {d['receipt_verified_ledger']})"
                            for label, path, d in docs],
            "subset_manifests": [
                {"file": name, "sha256": sha,
                 "used_by": {"traps-frozen-rem-8453.json": "inv1",
                             "traps-frozen-rem-9002.json": "inv2",
                             "traps-t24-9002.json": "inv4"}[name]}
                for name, sha in SUBSET_MANIFESTS.items()],
            "skipped_cap_rows_dropped": [
                f"{label}: {tid} x {pid} (never attempted, never bought)"
                for label, tid, pid in skipped],
            "method": ("concatenated served rows only, in invocation order; "
                       "no row edited; file-level totals recomputed from rows "
                       "and the recorded per-invocation ledger values; "
                       "assertions above fail the merge on any mismatch"),
            "why_merged": ("the stock runner buys the full traps x providers "
                           "cross product per invocation and --append requires "
                           "an identical traps_sha256, so the exact 31 wanted "
                           "pairs needed four invocations; the merged file is "
                           "the single completion file for the control re-run"),
            "smoke_excluded": ("the $0.01 smoke call (run-20261128T221205Z-c7ec02, "
                               "t01 x Truvian, ledger $0.50 -> $0.49) is NOT in "
                               "this file; it is in "
                               "results-live/control-rerun-2-invocations/smoke-2026-11-29.json"),
            "per_provider": {pid: tally(pid) for pid in ["8453", "9002", "1707307"]},
        },
    }

    out.write_text(json.dumps(doc, indent=2))
    print(f"wrote {out}")
    print(f"served rows: {len(served)}  billed: ${billed:.2f}  "
          f"ledger {ledger_before:.2f} -> {ledger_after:.2f} (drop ${drop:.2f})  "
          f"verified: True")
    print(f"skipped_cap rows dropped: {len(skipped)} -> {skipped}")
    for pid in ["8453", "9002", "1707307"]:
        t = doc["merge_note"]["per_provider"][pid]
        print(f"  {pid} ({providers.get(pid)}): {t['passed']}/{t['rows']} passed, "
              f"fields {t['fields_passed']}/{t['fields_total']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

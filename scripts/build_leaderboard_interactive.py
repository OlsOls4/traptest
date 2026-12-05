"""Build the leaderboard's interactive data files (Loop 13).

Reads ONLY recorded files — no new measurement, no network, no spend:
  - docs/leaderboard/verify-data.json: frozen + expansion trap ground
    truth (from the trap files), trap-file SHAs, and three real recorded
    provider answers as break-it examples.
  - docs/leaderboard/compare-data.json: per-(provider, trap) winning
    rows across ALL results-live/*.json, using the guard's merge rule
    (scripts/check_doc_numbers.py::frozen_matrix): charged rows beat
    uncharged rows regardless of time; same charged-ness, latest wins;
    skipped_cap rows excluded. A row from the corrected 6 Nov file
    uses corrected_passed, not the strict passed.
  - docs/leaderboard/results-replay-preflight.json: the 12 PREFLIGHT
    frozen-run rows, byte-identical to their source run file.

Fails loudly (exit != 0) when: a source file is missing, the frozen
standings disagree with the guard's frozen_matrix, the expansion
standings disagree with the Latest table (Truvian 12/12, ChainWire
11/12, TxLens 2/12), an example does not score as labelled, a provider
has no name, or any holdout trap id appears in an output.

Usage: .venv/bin/python scripts/build_leaderboard_interactive.py
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = REPO_ROOT / "results-live"
LEADERBOARD = REPO_ROOT / "docs" / "leaderboard"

_SPEC = importlib.util.spec_from_file_location(
    "check_doc_numbers", REPO_ROOT / "scripts" / "check_doc_numbers.py")
check_doc_numbers = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_doc_numbers)

sys.path.insert(0, str(REPO_ROOT))

from traptest.normalise import normalise  # noqa: E402
from traptest.scoring import score_answer  # noqa: E402
from traptest.traps import Trap  # noqa: E402

# Explicit source lists (no glob for the headline files; the compare
# merge itself reads every results-live/*.json, exactly like the guard).
FROZEN_TRAPS = REPO_ROOT / "traps-frozen-2026-11-06.json"
EXPANSION_TRAPS = REPO_ROOT / "traps-frozen-2026-11-09.json"
CATALOGUES = [
    RESULTS_DIR / "tx-catalogue-2026-12-05.json",
    RESULTS_DIR / "tx-catalogue-2026-12-01.json",
]
REPLAY_SOURCE = RESULTS_DIR / "preflight-6255-frozen-run-2026-12-05.json"

# Expected expansion standings (Latest table, 28 Nov refresh + 9 Nov).
EXPECTED_EXPANSION = {"8453": 12, "1707307": 11, "9002": 2}


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def short_id(trap_id):
    return trap_id.split("-")[0]


def load_trap_file(path):
    doc = json.loads(Path(path).read_text())
    traps = {}
    for t in doc["traps"]:
        traps[short_id(t["trap_id"])] = t
    return doc, traps


def trap_obj(t):
    return Trap(
        trap_id=t["trap_id"],
        intent=t.get("intent", "ONCHAIN_TX_LOOKUP_GENERAL"),
        tx_hash=t["tx_hash"],
        expected_status=t["expected_status"],
        expected_from=t.get("expected_from"),
        expected_to=t.get("expected_to"),
        expected_value=t.get("expected_value"),
        expected_block=t.get("expected_block"),
        strict_unknown=bool(t.get("strict_unknown", False)),
    )


def short_error(row, limit=160):
    err = row.get("error") or row.get("detail") or ""
    if not err:
        return None
    text = str(err).replace("\n", " ").strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def main():
    failures = []

    def fail(msg):
        failures.append(msg)
        print(f"FAIL: {msg}")

    for path in [FROZEN_TRAPS, EXPANSION_TRAPS, REPLAY_SOURCE, *CATALOGUES]:
        if not Path(path).exists():
            fail(f"missing source file: {path}")
    if failures:
        return 1

    frozen_doc, frozen_traps = load_trap_file(FROZEN_TRAPS)
    exp_doc, exp_traps = load_trap_file(EXPANSION_TRAPS)
    frozen_ids = {t["trap_id"] for t in frozen_doc["traps"]}
    expansion_ids = {t["trap_id"] for t in exp_doc["traps"]}

    # --- provider names: live catalogues first, then run-file dicts ----
    names = {}
    for cat_path in CATALOGUES:
        cat = json.loads(cat_path.read_text())
        for m in cat.get("miners", []):
            mid = str(m.get("id") or m.get("miner_id") or "")
            if mid and m.get("name"):
                names.setdefault(mid, m["name"])

    # --- winning rows across every run file (guard's rule) --------------
    # best[(measure, provider, trap)] -> (sort_key, row, source_file)
    best = {}
    sources = {}  # source file -> sha (for generated_from)
    for path in sorted(RESULTS_DIR.glob("*.json")):
        try:
            doc = json.loads(path.read_text())
        except Exception:
            continue
        if not isinstance(doc, dict):
            continue
        sources[path.name] = sha256_file(path)
        for pname, pname_val in (doc.get("providers") or {}).items():
            names.setdefault(str(pname), pname_val)
        key = check_doc_numbers._run_sort_key(doc.get("run"))
        for row in doc.get("scores") or doc.get("rows") or []:
            pid = row.get("provider_id")
            trap = row.get("trap_id")
            if pid is None or row.get("skipped_cap"):
                continue
            if trap in frozen_ids:
                measure = "frozen"
            elif trap in expansion_ids:
                measure = "expansion"
            else:
                continue
            cur = best.get((measure, str(pid), trap))
            if cur is not None:
                cur_charged = bool(cur[1].get("charged"))
                new_charged = bool(row.get("charged"))
                if cur_charged and not new_charged:
                    continue
                if new_charged == cur_charged and cur[0] >= key:
                    continue
            best[(measure, str(pid), trap)] = (key, row, path.name)

    def row_passed(measure, row):
        # Rows from the corrected 6 Nov file carry the disclosed
        # corrected verdict; everything else uses passed.
        if measure == "frozen" and "corrected_passed" in row:
            return bool(row["corrected_passed"])
        return bool(row.get("passed"))

    def cell(measure, row, source_file):
        fields = row.get("fields") or []
        charged = bool(row.get("charged"))
        return {
            "passed": row_passed(measure, row),
            "served": charged,
            "fields_ok": sum(1 for f in fields if f.get("passed")) if charged else 0,
            "fields_n": len(fields) if charged else 0,
            "cost_usd": row.get("cost_usd"),
            "run": row.get("run") or source_file,
            "run_file": source_file,
            "receipt_present": bool(row.get("receipt_present")),
            "signal_hash": row.get("signal_hash"),
            "error": None if charged else short_error(row),
        }

    measures = {}
    for measure, trap_ids, trap_map in (
            ("frozen", frozen_ids, frozen_traps),
            ("expansion", expansion_ids, exp_traps)):
        providers = {}
        pids = sorted({pid for (m, pid, _t) in best if m == measure})
        for pid in pids:
            traps = {}
            for trap_full in sorted(trap_ids):
                hit = best.get((measure, pid, trap_full))
                if hit is None:
                    continue
                _key, row, src = hit
                traps[short_id(trap_full)] = cell(measure, row, src)
            if not traps:
                continue
            if pid not in names:
                fail(f"no name for provider {pid} ({measure})")
            attempted = len(traps)
            served_n = sum(1 for c in traps.values() if c["served"])
            providers[pid] = {
                "name": names.get(pid, pid),
                "passed": sum(1 for c in traps.values() if c["passed"]),
                "attempted": attempted,
                "served": served_n,
                "fields_ok": sum(c["fields_ok"] for c in traps.values()),
                "fields_n": sum(c["fields_n"] for c in traps.values()),
                "cost_usd": round(sum(
                    (c["cost_usd"] or 0) for c in traps.values()), 4),
                "traps": traps,
            }
        measures[measure] = {
            "trap_ids": sorted(short_id(t) for t in trap_ids),
            "providers": providers,
        }

    # --- cross-checks ----------------------------------------------------
    guard_matrix = check_doc_numbers.frozen_matrix()
    for pid, standing in guard_matrix.items():
        ours = measures["frozen"]["providers"].get(pid)
        if ours is None:
            fail(f"frozen: guard lists {pid} but builder has no rows")
            continue
        got = (ours["passed"], ours["attempted"], ours["served"],
               ours["fields_ok"], ours["fields_n"])
        want = (standing["passed"], standing["traps"], standing["served"],
                standing["fields_ok"], standing["fields_n"])
        if got != want:
            fail(f"frozen {pid}: builder {got} != guard {want}")
    for pid, want_passed in EXPECTED_EXPANSION.items():
        ours = measures["expansion"]["providers"].get(pid)
        if ours is None:
            fail(f"expansion: missing provider {pid}")
        elif ours["passed"] != want_passed or ours["attempted"] != 12:
            fail(f"expansion {pid}: {ours['passed']}/{ours['attempted']}, "
                 f"want {want_passed}/12")

    # --- verify-data.json: trap ground truth + real-answer examples -----
    def trap_record(t):
        prov = t.get("provenance") or {}
        # Full provenance is kept on purpose: the workbench re-emits
        # these traps verbatim (plus one reviewer trap) as an extended
        # trap file, and traptest.harness.load_traps refuses a file
        # whose provenance lacks block / checker (or whose block does
        # not match expected_block).
        return {
            "trap_id": short_id(t["trap_id"]),
            "trap_id_full": t["trap_id"],
            "category": t["category"],
            "intent": t.get("intent") or INTENT,
            "tx_hash": t["tx_hash"],
            "chain": "base-sepolia",
            "expected_status": t["expected_status"],
            "expected_from": t.get("expected_from"),
            "expected_to": t.get("expected_to"),
            "expected_value": t.get("expected_value"),
            "expected_block": t.get("expected_block"),
            "value_basis": t.get("value_basis"),
            "strict_unknown": bool(t.get("strict_unknown", False)),
            "provenance": {
                "source": prov.get("source"),
                "source_url": prov.get("source_url"),
                "block": prov.get("block"),
                "checked_at": prov.get("checked_at"),
                "checker": prov.get("checker"),
                "notes": prov.get("notes"),
            },
        }

    def find_example(measure, pid, trap_short, want_passed, label):
        """Latest charged row for (provider, trap) as a real answer."""
        trap_full = next(
            t for t in (frozen_ids if measure == "frozen" else expansion_ids)
            if short_id(t) == trap_short)
        hit = best.get((measure, pid, trap_full))
        if hit is None:
            fail(f"example {label}: no row for {pid} {trap_short}")
            return None
        _key, row, src = hit
        if not row.get("charged") or row_passed(measure, row) != want_passed:
            fail(f"example {label}: row is charged={row.get('charged')} "
                 f"passed={row_passed(measure, row)}, want {want_passed}")
            return None
        return {
            "label": label, "trap_id": trap_short, "measure": measure,
            "provider_id": pid, "provider_name": names.get(pid, pid),
            "run_file": src, "answer": row.get("answer"),
            "expected_verdict": "PASS" if want_passed else "FAIL",
        }

    examples = [
        find_example("frozen", "8453", "t01", True,
                     "Truvian t01 (PASS)"),
        find_example("frozen", "9002", "t01", False,
                     "TxLens t01 (FAIL — not_found)"),
        find_example("expansion", "1707307", "t17", False,
                     "ChainWire t17 (FAIL — value 0)"),
    ]
    examples = [e for e in examples if e is not None]
    if len(examples) != 3:
        fail("expected 3 break-it examples, got "
             f"{len(examples)}")
    # Each example must score as labelled under the real scorer.
    trap_maps = {"frozen": frozen_traps, "expansion": exp_traps}
    for ex in examples:
        trap = trap_obj(trap_maps[ex["measure"]][ex["trap_id"]])
        norm, _notes = normalise(ex["answer"] or {})
        scored = score_answer(trap, ex["provider_id"], norm)
        want = ex["expected_verdict"] == "PASS"
        if scored.passed != want:
            fail(f"example {ex['label']}: scorer says "
                 f"{scored.passed}, label says {want}")

    generated_from = {
        "traps-frozen-2026-11-06.json": sha256_file(FROZEN_TRAPS),
        "traps-frozen-2026-11-09.json": sha256_file(EXPANSION_TRAPS),
        "results-live/*.json (winning rows)": sources,
    }
    verify_data = {
        "data_kind": "LEADERBOARD_INTERACTIVE_DERIVED — no new measurement",
        "generated_at": "2026-12-05",
        "generated_from": generated_from,
        "scorer": "TrapScorer js-port-v1 (port of traptest/scoring.py + "
                  "traptest/normalise.py)",
        "traps_sha256": {
            "frozen": sha256_file(FROZEN_TRAPS),
            "expansion": sha256_file(EXPANSION_TRAPS),
        },
        "scoring_version": {"frozen": "v1", "expansion": "v2-strict-unknown"},
        "traps": {
            "frozen": [trap_record(frozen_traps[s])
                       for s in sorted(frozen_traps)],
            "expansion": [trap_record(exp_traps[s])
                          for s in sorted(exp_traps)],
        },
        "examples": examples,
    }
    compare_data = {
        "data_kind": "LEADERBOARD_INTERACTIVE_DERIVED — no new measurement",
        "generated_at": "2026-12-05",
        "generated_from": generated_from,
        "merge_rule": "charged rows beat uncharged rows regardless of time; "
                      "same charged-ness, latest wins; skipped_cap excluded "
                      "(same as scripts/check_doc_numbers.py frozen_matrix)",
        "measures": measures,
    }

    # --- replay extract: PREFLIGHT 12 rows, byte-identical --------------
    replay_src = json.loads(REPLAY_SOURCE.read_text())
    replay_rows = replay_src.get("scores") or []
    if len(replay_rows) != 12:
        fail(f"replay source has {len(replay_rows)} rows, want 12")
    replay_data = {
        "data_kind": "LIVE",
        "source_file": REPLAY_SOURCE.name,
        "source_sha256": sha256_file(REPLAY_SOURCE),
        "run": replay_src.get("run"),
        "intent": replay_src.get("intent"),
        "provider_ids": replay_src.get("provider_ids"),
        "providers": replay_src.get("providers"),
        "traps_file": replay_src.get("traps_file"),
        "traps_sha256": replay_src.get("traps_sha256"),
        "total_cost_usd": replay_src.get("total_cost_usd"),
        "escrow_ledger_before_usdc": replay_src.get("escrow_ledger_before_usdc"),
        "escrow_ledger_after_usdc": replay_src.get("escrow_ledger_after_usdc"),
        "escrow_ledger_drop_usdc": replay_src.get("escrow_ledger_drop_usdc"),
        "receipt_verified_ledger": replay_src.get("receipt_verified_ledger"),
        "payment_rail": replay_src.get("payment_rail"),
        "label": "Recorded purchase, replayed — not a new purchase. "
                 "To buy it yourself, run the repo commands in "
                 "docs/how-to-run.md §4.",
        "scores": replay_rows,
    }

    # --- holdout leak guard: no h01-h06 trap id in any output -----------
    for name, doc in (("verify-data.json", verify_data),
                      ("compare-data.json", compare_data),
                      ("results-replay-preflight.json", replay_data)):
        blob = json.dumps(doc)
        for hid in ("h01", "h02", "h03", "h04", "h05", "h06"):
            if hid in blob:
                fail(f"{name} contains holdout trap id {hid}")

    if failures:
        print(f"{len(failures)} failures — no files written")
        return 1

    (LEADERBOARD / "verify-data.json").write_text(
        json.dumps(verify_data, indent=1) + "\n")
    (LEADERBOARD / "compare-data.json").write_text(
        json.dumps(compare_data, indent=1) + "\n")
    (LEADERBOARD / "results-replay-preflight.json").write_text(
        json.dumps(replay_data, indent=1) + "\n")
    print("wrote verify-data.json, compare-data.json, "
          "results-replay-preflight.json")
    for measure in ("frozen", "expansion"):
        for pid, p in sorted(measures[measure]["providers"].items()):
            print(f"  {measure} {pid} {p['name']}: {p['passed']}/"
                  f"{p['attempted']} passed, {p['served']} served, "
                  f"fields {p['fields_ok']}/{p['fields_n']}, "
                  f"cost ${p['cost_usd']:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

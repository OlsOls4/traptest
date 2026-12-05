#!/usr/bin/env python3
"""Guard the numbers the docs state against the numbers the repo proves
(Loop 11, 1 Dec 2026; Loop 12, 5 Dec 2026: charged rows beat later
engine-refusal rows in the frozen matrix — see frozen_matrix).

Recurring failure mode across Loops 9-10: a doc states a number the
repo has already moved past, and a judge finds it. Loop 10's Judge D
flag 2 caught "225 tests" in 6 doc spots after the suite had grown to
227; Loop 9 had the same shape of flag on the metric-pair counts.
Hand-checking every number before every push does not scale, so this
script recomputes the checkable numbers from their sources and fails
loudly on any mismatch:

- Check A (test count): ``pytest --collect-only`` count vs every
  "<n> tests" stated in README.md, docs/how-to-run.md,
  docs/submission-pack.md and anjoman-material/README.md.
- Check B (run-file self-consistency): every escrow run file in
  results-live/ must read total == drop == billed (the Loop 10
  --append invariant), and before - after == drop.
- Check C (frozen matrix): recompute the frozen-set provider matrix
  (passed / served / field accuracy) per-(provider, trap)
  latest-wins across all run files — the standing, not one file's
  row. Printed as the single source of truth for README / leaderboard
  / submission-pack updates; NOT asserted against prose (prose is too
  varied to parse reliably) — a human copies from this output.

Stdlib only, no network, no spend. Run from the repo root:
``.venv/bin/python scripts/check_doc_numbers.py`` — exit 0 all green,
exit 1 with the mismatches listed.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = REPO_ROOT / "results-live"
FROZEN_TRAPS = "traps-frozen-2026-11-06.json"

DOCS_WITH_TEST_COUNTS = [
    REPO_ROOT / "README.md",
    REPO_ROOT / "docs" / "how-to-run.md",
    REPO_ROOT / "docs" / "submission-pack.md",
    REPO_ROOT / "anjoman-material" / "README.md",
]

TEST_COUNT_RE = re.compile(r"(\d+)\s+tests?\b[^.\n]{0,25}pass")
TEST_COUNT_PLUS_RE = re.compile(r"(\d+)\s+tests\s*\+")
SUITE_PASSED_RE = re.compile(r"suite\s+(\d+)\s+passed")
TESTS_COLON_RE = re.compile(r"Tests:\s*(\d+)\b")
RUN_TS_RE = re.compile(r"(\d{8})T(\d{6})Z")
RUN_DATE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def collect_test_count(python=sys.executable, repo_root=REPO_ROOT):
    """Number of tests pytest collects, or (None, reason) on failure."""
    try:
        proc = subprocess.run(
            [python, "-m", "pytest", "tests/", "--collect-only", "-q"],
            cwd=str(repo_root), capture_output=True, text=True, timeout=120,
        )
    except Exception as e:  # noqa: BLE001 — report, don't crash the guard
        return None, f"pytest --collect-only failed to run: {e}"
    m = re.search(r"(\d+) tests? collected", proc.stdout + proc.stderr)
    if not m:
        return None, "could not parse a test count from pytest output"
    return int(m.group(1)), None


def find_test_counts(text):
    """[(line_no, stated_count)] for every SUITE-TOTAL test count in text.

    Only lines that state the whole-suite total match: "<n> tests
    pass[ing]", "<n> tests +" (the README 60-second line), "Tests:
    <n>", or "suite <n> passed". Per-module counts
    ("tests/test_metric.py (29 tests)"), per-area counts
    ("tests/test_escrow.py, 27 tests") and failure-mode counts
    ("146 tests, 6 eth_account errors") are deliberately NOT
    total-suite statements and are excluded — they must not be
    "fixed" to the suite total. Dated history ("227 on 1 Dec 2026"
    in starter-kit/README.md) is likewise excluded: it records what
    the suite was on that date, not what it is now.
    """
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if "tests/test_" in line:
            continue
        seen = set()
        for rx in (TEST_COUNT_RE, TEST_COUNT_PLUS_RE, SUITE_PASSED_RE,
                   TESTS_COLON_RE):
            for m in rx.finditer(line):
                # TEST_COUNT_RE's group is the count; the other two
                # also capture it as group 1.
                n = int(m.group(1))
                if n not in seen:
                    seen.add(n)
                    out.append((i, n))
    return sorted(out)


def check_test_counts(repo_root=REPO_ROOT, count=None):
    """Mismatches between the collected test count and the docs.

    Returns (failures, count): failures is a list of
    (path, line_no, stated) where stated != count. When count is None
    it is collected first; a collection failure is one failure entry
    with path None.
    """
    if count is None:
        count, err = collect_test_count(repo_root=repo_root)
        if count is None:
            return [(None, 0, err)], None
    failures = []
    for doc in DOCS_WITH_TEST_COUNTS:
        # Entries are absolute paths under REPO_ROOT.
        text = doc.read_text()
        for line_no, stated in find_test_counts(text):
            if stated != count:
                failures.append((str(doc), line_no, stated))
    return failures, count


def _cents(value):
    return None if value is None else round(float(value), 2)


def check_run_files(results_dir=RESULTS_DIR):
    """Self-consistency failures across the escrow run files.

    Returns [(file, problem)] — empty means every escrow file reads
    total == drop == billed and before - after == drop. Files with no
    ledger data (non-escrow / catalogue snapshots) are skipped.
    """
    failures = []
    for path in sorted(results_dir.glob("*.json")):
        try:
            doc = json.loads(path.read_text())
        except Exception:  # noqa: BLE001 — not a run file, skip
            continue
        if not isinstance(doc, dict) or "total_cost_usd" not in doc:
            continue
        before = _cents(doc.get("escrow_ledger_before_usdc"))
        after = _cents(doc.get("escrow_ledger_after_usdc"))
        drop = _cents(doc.get("escrow_ledger_drop_usdc"))
        billed = _cents(doc.get("escrow_ledger_run_billed_usdc"))
        if before is None and drop is None and billed is None:
            continue  # no ledger data in this file
        total = _cents(doc.get("total_cost_usd"))
        if drop is not None and billed is not None and not (
            total == drop == billed
        ):
            failures.append(
                (path.name,
                 f"total {total} != drop {drop} != billed {billed}"))
        if before is not None and after is not None and drop is not None:
            if round(before - after, 2) != drop:
                failures.append(
                    (path.name,
                     f"before {before} - after {after} != drop {drop}"))
    return failures


def _run_sort_key(run_id):
    """Sortable timestamp for a run id, or '' when unparseable.

    run-20261201T163638Z-... -> "20261201T163638Z"; the 6 Nov
    full-run id "full-run-2026-11-06" -> "20261106T000000Z".
    """
    run_id = run_id or ""
    m = RUN_TS_RE.search(run_id)
    if m:
        return f"{m.group(1)}T{m.group(2)}Z"
    m = RUN_DATE_RE.search(run_id)
    if m:
        return f"{m.group(1)}{m.group(2)}{m.group(3)}T000000Z"
    return ""


def _frozen_trap_ids(repo_root=REPO_ROOT):
    doc = json.loads((repo_root / FROZEN_TRAPS).read_text())
    return {t["trap_id"] for t in doc["traps"]}


def frozen_matrix(results_dir=RESULTS_DIR, repo_root=REPO_ROOT):
    """Current frozen-set standing per provider: {id: (passed, traps, ...)}.

    Per-(provider, trap) latest-wins across ALL run files: a provider's
    standing is the newest scored row for each of the 12 frozen traps,
    wherever it was recorded. That is the only correct reading when a
    measurement is split across files — the control re-runs (Truvian
    10/12) live half in control-rerun-2026-11-28.json and half in the
    control-rerun-2 remainder merge, and the 7310731 t07-t12
    completion files supplement rather than replace the frozen run.
    Rows flagged ``skipped_cap`` were never attempted (probe files
    stop at the $0.01 cap) and must NOT win over a real scored row.
    Same for an engine-refusal row (uncharged, e.g. a 402/422/500
    PurchaseFailedError): a later refusal must NOT overwrite an
    earlier CHARGED row for the same (provider, trap) — Loop 12
    (5 Dec 2026) proved the shape: the engine 402-walled every ask
    from ~08:32 UTC, and the PREFLIGHT re-probe's three 402 rows
    would otherwise have overwritten its 10/12 full run as 7/12.
    Charged rows therefore always beat uncharged rows, regardless of
    time; among rows with the same charged-ness, latest wins. An
    uncharged row still counts where no charged row exists (e.g.
    7377307's 0/12 served via the 422 guard is the measurement).
    A provider is reported only when all 12 frozen traps have a
    winning row. ``served`` is charged rows; field accuracy is ok/n
    over served rows' fields.
    """
    frozen_ids = _frozen_trap_ids(repo_root)
    best = {}  # (provider, trap) -> (sort_key, row)
    for path in sorted(results_dir.glob("*.json")):
        try:
            doc = json.loads(path.read_text())
        except Exception:  # noqa: BLE001 — not a run file, skip
            continue
        if not isinstance(doc, dict):
            continue
        key = _run_sort_key(doc.get("run"))
        for row in doc.get("scores") or doc.get("rows") or []:
            pid = row.get("provider_id")
            trap = row.get("trap_id")
            if pid is None or trap not in frozen_ids:
                continue
            if row.get("skipped_cap"):
                continue  # never attempted — not a serving result
            cur = best.get((pid, trap))
            if cur is not None:
                cur_charged = bool(cur[1].get("charged"))
                new_charged = bool(row.get("charged"))
                if cur_charged and not new_charged:
                    continue  # refusal must not overwrite a scored row
                if new_charged == cur_charged and cur[0] >= key:
                    continue  # same kind: latest wins
            best[(pid, trap)] = (key, row)
    matrix = {}
    providers = sorted({pid for (pid, _trap) in best})
    for pid in providers:
        rows = [best.get((pid, trap)) for trap in sorted(frozen_ids)]
        if any(r is None for r in rows):
            continue  # incomplete frozen set for this provider
        rows = [r[1] for r in rows]
        passed = sum(1 for r in rows if r.get("passed"))
        served = [r for r in rows if r.get("charged")]
        fields_ok = sum(
            1 for r in served for f in r.get("fields", []) if f.get("passed"))
        fields_n = sum(len(r.get("fields", [])) for r in served)
        matrix[pid] = {
            "passed": passed,
            "traps": len(rows),
            "served": len(served),
            "fields_ok": fields_ok,
            "fields_n": fields_n,
        }
    return matrix


def main(argv=None):
    failures = 0

    count, err = collect_test_count()
    if count is None:
        print(f"FAIL test count: {err}")
        failures += 1
    else:
        print(f"test count (pytest --collect-only): {count}")
        bad, _ = check_test_counts(count=count)
        if bad:
            failures += len(bad)
            for path, line_no, stated in bad:
                print(f"FAIL {path}:{line_no} states {stated} tests, "
                      f"suite has {count}")
        else:
            print("PASS test counts in docs match the suite")

    bad = check_run_files()
    if bad:
        failures += len(bad)
        for name, problem in bad:
            print(f"FAIL {name}: {problem}")
    else:
        print("PASS all escrow run files read total == drop == billed "
              "and before - after == drop")

    print("frozen matrix (latest run per provider, from run files):")
    for pid, row in sorted(frozen_matrix().items()):
        print(f"  {pid}: {row['passed']}/{row['traps']} passed, "
              f"{row['served']}/{row['traps']} served, "
              f"fields {row['fields_ok']}/{row['fields_n']}")

    if failures:
        print(f"{failures} failure(s)")
        return 1
    print("ALL CHECKS PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

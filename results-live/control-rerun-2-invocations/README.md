# Control re-run completion — reproduction recipe (Loop 2, 28 Nov 2026)

The control re-run was completed in four runner invocations plus a
merge, because the stock runner buys the full cross product of (traps
in file) × (providers) per invocation and `--append` requires an
identical `traps_sha256` — so the exact 31 wanted pairs (provider
sets differ per trap group) could not be bought in one invocation.
Everything needed to reproduce it from this repo alone is here or in
the repo root; nothing lives in `/tmp/loop2` any more (that directory
no longer exists — the Loop 2 merge note's pointer to it was stale).

## Files in this directory

- `inv1-frozen-8453.json` … `inv4-t24-9002.json` — the four genuine
  runner outputs (each with its own `receipt_verified_ledger: True`).
- `smoke-2026-11-29.json` — the $0.01 rail-recovery smoke call
  (run-20261128T221205Z-c7ec02, t01 × Truvian 8453, ledger $0.50 →
  $0.49). It is NOT part of the completion file — see "The $0.01 gap"
  below — but it explains why the completion file starts at $0.49.
- `probe-402-*.txt` — the free unpaid diagnostic ask (22:11:50 UTC)
  that proved the rail had recovered (HTTP 402, escrow challenge
  identical to the 28 Nov 21:20 capture) before any money moved.
- This README. The merge script is `scripts/merge_control_rerun_2.py`.

## Subset trap manifests (repo root)

- `traps-frozen-rem-8453.json` — t10–t12 + t07 filler (reverted trap
  last); sha256 `62e132aff22161873380e92388fdfd9df31bd82fcd5afee37794bd236e8a0466`
- `traps-frozen-rem-9002.json` — t09–t12 + t07 filler; sha256
  `f780642f81653f93e1c15fc4d43c62e40a5272c4f12975249793fdb9743bfc45`
- `traps-t24-9002.json` — t24 + t17 filler; sha256
  `f3f94f67b5d29a5440fb84628aeb38a2ba266f1247eb8ce652b2eab0709dfc2b`

Subset files must still carry the mandatory `reverted_tx` +
`unknown_tx` categories (`load_traps` refuses a file without them),
so each subset ends with a filler reverted trap. The spend cap is set
to exactly the wanted cost, so the filler lands as an honest
`skipped_cap` row (never attempted, never bought) and is dropped at
merge. inv3 used the full expansion file
`traps-frozen-2026-11-09.json` (no subset needed).

## The four invocations (all `--payment escrow`, from the repo root)

| inv | traps file | providers | cap | run id | served | billed | ledger |
|-----|-----------|-----------|-----|--------|--------|--------|--------|
| 1 | traps-frozen-rem-8453.json | 8453 | $0.03 | run-20261128T221316Z-6cfc1d | 3/3 | $0.03 | $0.49→$0.46 |
| 2 | traps-frozen-rem-9002.json | 9002 | $0.04 | run-20261128T221355Z-4157de | 4/4 | $0.04 | $0.46→$0.42 |
| 3 | traps-frozen-2026-11-09.json | 1707307,9002 | $0.24 | run-20261128T221439Z-20b36e | 23/24 | $0.23 | $0.42→$0.19 |
| 4 | traps-t24-9002.json | 9002 | $0.01 | run-20261128T221841Z-09ef0f | 1/1 | $0.01 | $0.19→$0.18 |

```bash
.venv/bin/python -m traptest.run --traps traps-frozen-rem-8453.json \
    --providers 8453 --payment escrow --spend-cap 0.03 \
    --out results-live/control-rerun-2-invocations/inv1-frozen-8453.json
.venv/bin/python -m traptest.run --traps traps-frozen-rem-9002.json \
    --providers 9002 --payment escrow --spend-cap 0.04 \
    --out results-live/control-rerun-2-invocations/inv2-frozen-9002.json
.venv/bin/python -m traptest.run --traps traps-frozen-2026-11-09.json \
    --providers 1707307,9002 --payment escrow --spend-cap 0.24 \
    --out results-live/control-rerun-2-invocations/inv3-expansion.json
.venv/bin/python -m traptest.run --traps traps-t24-9002.json \
    --providers 9002 --payment escrow --spend-cap 0.01 \
    --out results-live/control-rerun-2-invocations/inv4-t24-9002.json
```

(Each needs a funded burner + escrow deposit + `LIVE-ACTIVATED`, per
`docs/how-to-run.md` §4; the caps above are the per-invocation caps
actually used. Re-running them re-buys the same pairs at $0.01 each
on testnet — the files here are the recorded outputs, so a reviewer
who only wants to verify should run the merge below, not re-buy.)

**Cap-float incident (inv3, not a rail failure):** inv3 served 23/24 —
the last pair (t24 × TxLens) was cap-skipped because 23 × $0.01
accumulated as float `0.23000000000000007`, so `0.2300… + 0.01 > 0.24`
tripped the cap check. The rail never failed; inv4 bought t24 × TxLens
for $0.01 (passed). Lesson: set the cap a cent above the planned
spend (e.g. $0.25 for 24 calls), or the float eats the last call.

## The merge

```bash
.venv/bin/python scripts/merge_control_rerun_2.py --out /tmp/control-check.json
# then diff /tmp/control-check.json against
# results-live/control-rerun-2-2026-11-29.json
```

The script concatenates the served rows only (4 `skipped_cap` rows
dropped: inv1 t07×8453, inv2 t07×9002, inv3 t24×9002, inv4 t17×9002),
recomputes file-level totals from the rows + recorded ledger values,
and asserts: exactly 31 served rows, no duplicate (trap, provider)
pair, every row receipt_present + payment_mode escrow + charged +
$0.01, all four invocations `receipt_verified_ledger True`, ledger
drop == billed ($0.31). No row is edited. Verified 28 Nov 2026
(Loop 3): a fresh run of this script reproduces the published file
exactly except two documented corrections — the `traps_file` entries
now name the in-repo subset manifests instead of `/tmp/loop2`, and
`merge_note.merged_from` now lists the real source filenames (the
Loop 2 original mislabelled all four as `inv4-t24-9002.json`).

## Results (completion file only, served rows)

- Truvian 8453 (frozen remainder): 3/3, fields 6/6
- TxLens 9002 (frozen remainder): 2/4, fields 2/10
- ChainWire 1707307 (expansion): 11/12, fields 46/47
- TxLens 9002 (expansion): 2/12, fields 2/47

Combined with the Loop 1 partial file
(`results-live/control-rerun-2026-11-28.json`, frozen set, served rows
only): Truvian frozen 10/12 (45/47), TxLens frozen 2/12 (2/47).
Expansion deltas vs the 9 Nov clean run: ZERO (ChainWire 11/12, TxLens
2/12 — confirmed exactly).

## The $0.01 gap

The completion file starts at ledger $0.49 while the Loop 1 partial
file ends at $0.50. That is the smoke call above ($0.01, t01 ×
Truvian, ledger $0.50 → $0.49), which ran between them and is in
neither control file. It is also recorded in the completion file's
own `ledger_gap_note` field.

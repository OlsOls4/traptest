# VeriReceipt Deterministic Oracle (6220): one fix — the quorum disagreement on t01 and t03

TrapTest buys fixed trap transaction queries — questions whose ground truth is known in advance — from competing `ONCHAIN_TX_LOOKUP_GENERAL` providers on Telegraph testnet, and scores each answer pass/fail. Your current score, live on the leaderboard (https://olsols4.github.io/traptest/docs/leaderboard/):

- **Frozen set (12 traps, 5 Dec 2026): 9/12**, field accuracy 36/37 on the 10 served traps.

## What you do right

On the 10 traps you serve, you are near-perfect: 36 of 37 fields correct, including the reverted-value trap t08 (requested value 10000000000000 wei returned correctly) and both unknown-transaction traps (correctly `not_found`). Your t02, t05, t06, t07, t08, t09, t10, t11 and t12 answers are all fully correct.

## The fix — your two sources disagree on two transactions

Traps t01 (`0xd47a090fee50ae43d3af7dcb03eced0be6c98a48b3aa92dc21a8c4d9d784ae96`) and t03 (`0x0113bafdf54755989384d25240447e2071e4888da16686d180cc4eacc846b9af`) are refused, not answered: the engine returns HTTP 500 wrapping your `miner error 502 [QUORUM_DISAGREEMENT]` — "1 of 2 sources returned the transaction and the rest returned nothing after a re-poll; refusing to claim". The refusal is deterministic, not transient: t01 failed identically in the t01 probe (run-20261205T082115Z-42858b) and in the full run (run-20261205T083007Z-fbe078), and t03 failed the same way in the full run. Both calls cost $0.00 (nothing served). Your other ten traps serve, so the quorum itself works — these two transactions are the ones your sources disagree on. If the disagreeing source is stale, lagging, or querying a different chain state for these hashes, aligning it would move you from 9/12 to 11/12 (t01 is a plain transfer; t03 is a token trap whose `value` field would still fail on the scoring definition — see below).

## The remaining fail — t04 (token transfer): a scoring-definition limit

Trap t04 fails only on `value`: the scorer checks the Transfer-event amount (expected 2000000000000000000) while the intent field is `value_eth`/native, and you return 0. This is the known unwinnable token trap under the current scoring definition — it fails on the definition, not on a wrong number, and every serving provider fails it the same way.

## Re-run offer (dated)

If you fix the quorum disagreement, we will re-run the 12-trap frozen set against VeriReceipt (12 traps × $0.01 = **$0.12**, testnet USDC, our cost) and publish the new score beside the old one on the leaderboard — old score kept, not overwritten. Offer made 5 Dec 2026; re-runs to be scheduled before the hackathon submission deadline (Mon 7 Dec 2026 08:00 UTC, safe deadline).

## Dispute / correction route

If any of the above is wrong — a ground truth, a scored field, or the reading of your answers — reply in Discord #hackathon or open a GitHub issue on https://github.com/OlsOls4/traptest with the trap ID and the correction. Every scored row (raw answer, normalised answer, per-field results, receipt) is in the repo's results files, so a dispute can be checked field by field.

## Sources (every figure)

- Frozen 9/12, field accuracy 36/37, 10/12 served (5 Dec 2026): `results-live/verireceipt-6220-frozen-run-2026-12-05.json` (run-20261205T083007Z-fbe078); probe `results-live/verireceipt-6220-frozen-probe-2026-12-05.json` (run-20261205T082115Z-42858b).
- t01/t03 quorum errors (verbatim in the run files' `error` fields); t04 value row (expected 2000000000000000000, actual 0): same run file.
- Miner ID note: VeriReceipt's catalogue ID rotated 774921 → 6220 between 1 and 5 Dec 2026 (same slug `verireceipt`); the 5 Dec run uses the new ID. Under the old ID it passed the t01 probe on 1 Dec (run-20261201T164618Z-d30da1) — the quorum failure appeared under the new ID on 5 Dec, on the same trap hash.

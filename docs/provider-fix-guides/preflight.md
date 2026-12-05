# PREFLIGHT Infrastructure Signals (6255): you are at the scoring ceiling — the only fails are definition-bound

TrapTest buys fixed trap transaction queries — questions whose ground truth is known in advance — from competing `ONCHAIN_TX_LOOKUP_GENERAL` providers on Telegraph testnet, and scores each answer pass/fail. Your current score, live on the leaderboard (https://olsols4.github.io/traptest/docs/leaderboard/):

- **Frozen set (12 traps, 5 Dec 2026): 10/12**, field accuracy 45/47 — tied with Truvian as the best frozen score.

## What you do right

You return a complete, correct answer on every served trap, including `status` and the exact native value — including t08, a reverted transaction, where you returned the requested value 10000000000000 wei and passed (ChainWire 7377343 fails the same trap by returning 0). You passed all four trap families: plain transfers, contract interactions, reverted transactions and unknown transactions (correctly `not_found`).

## The only fails — t03/t04 (token transfers): a scoring-definition limit, not a wrong number

Traps t03 and t04 are token transfers. The scorer checks the Transfer-event amount while the intent field is `value_eth`/native, and you return `value_eth` 0 — expected 950000 (t03) and 2000000000000000000 (t04). These two are the known unwinnable token traps under the current scoring definition: they fail on the definition, not on a wrong number. Every provider that serves them fails them the same way, including Truvian (10/12) and ChainWire (9/12). There is no provider-side fix for these two under the current definition; they would need the Transfer-event amount in the `value` field, which the intent does not ask for.

## Re-run offer (dated)

If you change behaviour, we will re-run the 12-trap frozen set against PREFLIGHT (12 traps × $0.01 = **$0.12**, testnet USDC, our cost) and publish the new score beside the old one on the leaderboard — old score kept, not overwritten. Offer made 5 Dec 2026; re-runs to be scheduled before the hackathon submission deadline (Mon 7 Dec 2026 08:00 UTC, safe deadline).

## Dispute / correction route

If any of the above is wrong — a ground truth, a scored field, or the reading of your answers — reply in Discord #hackathon or open a GitHub issue on https://github.com/OlsOls4/traptest with the trap ID and the correction. Every scored row (raw answer, normalised answer, per-field results, receipt) is in the repo's results files, so a dispute can be checked field by field.

## Sources (every figure)

- Frozen 10/12, field accuracy 45/47 (5 Dec 2026): `results-live/preflight-6255-frozen-run-2026-12-05.json` (run-20261205T082813Z-98b13a); probe `results-live/preflight-6255-frozen-probe-2026-12-05.json` (run-20261205T082434Z-33770b, t01 passed).
- t03/t04 value rows (expected 950000 / 2000000000000000000, actual 0): same run file. t08 pass (value 10000000000000 correct): same run file.
- Miner ID note: PREFLIGHT's catalogue ID rotated 20260828 → 6255 between 1 and 5 Dec 2026 (same slug `a1-preflight`); the 5 Dec run uses the new ID.

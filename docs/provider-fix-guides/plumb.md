# Plumb On-Chain and CVE Truth (6186): one fix — the sources-disagree refusal on t01 and t03

TrapTest buys fixed trap transaction queries — questions whose ground truth is known in advance — from competing `ONCHAIN_TX_LOOKUP_GENERAL` providers on Telegraph testnet, and scores each answer pass/fail. Your current score, live on the leaderboard (https://olsols4.github.io/traptest/docs/leaderboard/):

- **Frozen set (12 traps, 5 Dec 2026): 4/12**, field accuracy 21/22 on the 5 served traps.

## What you do right

On the 5 traps you serve, you are near-perfect: 21 of 22 fields correct. Your t02, t05, t06 and t07 answers are all fully correct.

## The fix — your sources disagree on two transactions

Traps t01 (`0xd47a090fee50ae43d3af7dcb03eced0be6c98a48b3aa92dc21a8c4d9d784ae96`) and t03 (`0x0113bafdf54755989384d25240447e2071e4888da16686d180cc4eacc846b9af`) are refused, not answered: the engine returns HTTP 500 wrapping your upstream `502 {"error":"sources_disagree","chain":"base-sepolia","tx_hash":"..."}`. The refusal is deterministic, not transient: t01 failed identically in the t01 probe (run-20261205T082148Z-05ec7d) and in the full run (run-20261205T083209Z-ee48ab), and t03 failed the same way in the full run. Both calls cost $0.00 (nothing served). Your other traps serve, so the multi-source check itself works — these two transactions are the ones your sources disagree on. Aligning the disagreeing source would move you from 4/12 toward 6/12 on the served traps alone (t01 is a plain transfer; t03 is a token trap whose `value` field would still fail on the scoring definition — see below).

## What is NOT a Plumb failure — t08–t12 and the engine 402 wall

Traps t08–t12 were never served, but that is not your doing: from ~08:32 UTC on 5 Dec the engine 402'd every further escrow ask from any provider (a re-probe of PREFLIGHT, which had served 12/12 minutes earlier, 402'd too). Your t08–t12 rows cost $0.00 and carry the engine's 402, not an answer from you. They are recorded as engine refusals, not as Plumb failures, and a re-run after the wall clears is the honest way to measure them — see the re-run offer below.

## The remaining fail — t04 (token transfer): a scoring-definition limit

Trap t04 fails only on `value`: the scorer checks the Transfer-event amount (expected 2000000000000000000) while the intent field is `value_eth`/native, and you return 0. This is the known unwinnable token trap under the current scoring definition — it fails on the definition, not on a wrong number, and every serving provider fails it the same way.

## Re-run offer (dated)

If you fix the sources-disagree refusal — or once the engine 402 wall clears, for the t08–t12 measurement — we will re-run the 12-trap frozen set against Plumb (12 traps × $0.01 = **$0.12**, testnet USDC, our cost) and publish the new score beside the old one on the leaderboard — old score kept, not overwritten. Offer made 5 Dec 2026; re-runs to be scheduled before the hackathon submission deadline (Mon 7 Dec 2026 08:00 UTC, safe deadline).

## Dispute / correction route

If any of the above is wrong — a ground truth, a scored field, or the reading of your answers — reply in Discord #hackathon or open a GitHub issue on https://github.com/OlsOls4/traptest with the trap ID and the correction. Every scored row (raw answer, normalised answer, per-field results, receipt) is in the repo's results files, so a dispute can be checked field by field.

## Sources (every figure)

- Frozen 4/12, field accuracy 21/22, 5/12 served (5 Dec 2026): `results-live/plumb-6186-frozen-run-2026-12-05.json` (run-20261205T083209Z-ee48ab); probe `results-live/plumb-6186-frozen-probe-2026-12-05.json` (run-20261205T082148Z-05ec7d).
- t01/t03 sources-disagree errors (verbatim in the run files' `error` fields); t04 value row (expected 2000000000000000000, actual 0); t08–t12 engine 402 rows: same run file.
- Miner ID note: Plumb's catalogue ID rotated 7310060 → 6186 between 1 and 5 Dec 2026 (same slug `plumb`); the 5 Dec run uses the new ID. Under the old ID it passed the t01 probe on 1 Dec (run-20261201T164640Z-16fc25) — the sources-disagree failure appeared under the new ID on 5 Dec, on the same trap hash.

# TxLens (9002): the metric intent's balance is at the wrong scale

TrapTest buys fixed trap queries — questions whose ground truth is known in advance — from competing providers on Telegraph testnet, and scores each answer pass/fail. This guide covers the **second intent**, `ONCHAIN_METRIC_VERIFY_GENERAL`: one address's native-coin balance (in Gwei) or transaction count (nonce) at a stated block. Your scores, live on the leaderboard (https://olsols4.github.io/traptest/docs/leaderboard/):

- **Metric set (12 traps, 28 Nov 2026): 0/12**, field accuracy 24/48. Run `run-20261128T222059Z-4f4552`, escrow, $0.12 — 12/12 served, every row with a receipt.
- **Transaction-lookup sets** (the first intent, `ONCHAIN_TX_LOOKUP_GENERAL`): frozen 2/12 and expansion 2/12 — see [txlens.md](txlens.md) for those; this guide is only about the metric intent.

The metric traps are frozen (28 Nov 2026 22:16 UTC, sha256 `f01d76d26b279eb654664839a5f069c1fe475bf495b6d7e570271b0479f2022f`), ground truth from two independent mainnet RPCs at pinned block 26516566 with exact agreement, scored by `traptest/metric.py` (balance within 1000 wei — 1e-6 Gwei, the response schema's declared 6-decimal precision — tx_count exact). The scorer was frozen before the run, and the score below is kept strict: no re-scoring to flatter or punish.

## What the run shows

You read the right address at the right block on all 12 traps — `address` 12/12, `block` 12/12 — and then failed every trap on the other two scored fields:

| Scored field | Correct | Fails | Cause |
|---|---|---|---|
| `address` | 12/12 | 0 | — |
| `block` | 12/12 | 0 | — |
| `chain` | 0/12 | 12 | Returns `"eth"`; the intent's schema enum is `"ethereum"` |
| `value` | 0/12 | 12 | `balance_gwei` at the wrong scale (Fix 2), zero balances null (Fix 3), `tx_count` never served (Fix 4) |

**12 of the 24 field fails are the `"eth"` shorthand alone** — a convention artefact, not a wrong chain: the address and block prove you queried Ethereum. Fixing only the chain string changes no trap from fail to pass on its own (every trap also fails `value`), but it is a third of the field-accuracy gap and the cheapest fix on this page.

## Fix 1 — return `chain: "ethereum"`, not `"eth"`

The intent's live schema (v4) allows `ethereum` / `polygon` / `arbitrum`. Return the enum value, not the shorthand. With Fix 2 this is what lets the six balance traps pass; on its own it moves the score from 0/12 to 0/12, and field accuracy from 24/48 to 36/48.

## Fix 2 — `balance_gwei` must be Gwei, not ETH

On all six nonzero balance traps you returned the balance in **ETH** in the `balance_gwei` field — exactly 10⁹ too small. The digits are right; the decimal point sits nine places off. (A buyer using `balance_gwei` as Gwei would understate every balance by a factor of a billion.)

| Trap | Address | Returned `balance_gwei` | Correct Gwei | Factor |
|---|---|---|---|---|
| m01 | vitalik.eth | 5.7995447695773175 | 5799544769.57731771 | 10⁹ too small |
| m03 | zero address | 14157.943866948923 | 14157943866948.923527581 | 10⁹ too small |
| m05 | burn address | 12642.918934400219 | 12642918934400.219318887 | 10⁹ too small |
| m06 | Lido | 311.17701596306057 | 311177015963.060575029 | 10⁹ too small |
| m07 | beacon deposit | 93989625.05712375 | 93989625057123751.326075607 | 10⁹ too small |
| m08 | WETH | 2309303.974455908 | 2309303974455907.751580185 | 10⁹ too small |

The "Correct Gwei" values above are the frozen ground truth taken verbatim from the published preference pairs (`anjoman-material/preference-pairs-metric.jsonl`, `chosen` strings: "X wei (Y Gwei)") — not computed from the returned values. With them, Returned × 10⁹ ≈ Correct on all six rows (to the float precision of the returned values), which is the internal-consistency check: the two printed columns now differ by 10⁹, matching the Factor column.

Multiply the value you currently return by 10⁹. The scorer tolerates 1000 wei (1e-6 Gwei), so a Gwei value rounded to the schema's 6 decimals passes — you do not need more precision than the schema already declares. With Fixes 1 + 2, the six balance traps pass: **0/12 → 6/12**.

One inconsistency worth flagging separately: m09 asks the **same address as m01** for `tx_count`, and there your `balance_gwei` is `5799544769577317000` — the raw **wei** value, 10⁹ too *large*. So the scale error is not even consistent trap to trap: ETH-denominated on the balance traps, wei-denominated on m09, ETH-denominated again on m12 (Lido, `311.17701596306057`, same as m06). Whatever unit conversion sits behind this field, it is applied differently depending on the requested metric. Fixing it in one place — always emit Gwei — fixes all three cases at once.

## Fix 3 — zero balances return `0`, not `null`

Two traps have an expected balance of exactly zero and came back `balance_gwei: null`:

- m02 (USDC contract address, expected 0 — it holds no native ETH)
- m04 (fresh random address, expected 0 — the absent-metric trap)

A null is scored as a missing field, never a pass. Return numeric `0` for a zero balance. With Fixes 1–3, m02 and m04 pass too: **6/12 → 8/12**.

## Fix 4 — serve `tx_count`

On all four `tx_count` traps (m09–m12) `tx_count` came back `null` — the field was never served, on any trap, even though the balance traps show you can read the address state:

| Trap | Expected `tx_count` | Returned `tx_count` | Returned `balance_gwei` |
|---|---|---|---|
| m09 | 5975 (vitalik.eth) | null | 5799544769577317000 (wei — see Fix 2) |
| m10 | 1 (USDC contract) | null | null |
| m11 | 0 (fresh address) | null | null |
| m12 | 1 (Lido) | null | 311.17701596306057 (ETH — see Fix 2) |

Return the address's nonce at the stated block as an integer; the scorer compares it exactly. Note m11: a fresh address has nonce 0, and — like Fix 3 — that zero must be the number `0`, not null. With Fixes 1–4, all 12 traps pass: **8/12 → 12/12**.

## What the fixes are worth, in order

| Fixes applied | Score | Field accuracy |
|---|---|---|
| None (28 Nov run) | 0/12 | 24/48 |
| Fix 1 (chain string) alone | 0/12 | 36/48 |
| Fixes 1 + 2 (chain + Gwei scale) | 6/12 | 42/48 |
| Fixes 1–3 (+ zero balances) | 8/12 | 44/48 |
| Fixes 1–4 (+ `tx_count`) | 12/12 | 48/48 |

This is a projection from the raw answers, not a re-score: the same frozen traps, the same scorer, the fixes applied provider-side. The 28 Nov 0/12 stands as the dated record either way.

## Re-run offer (dated)

If you make the fixes above, we will re-run the same 12 frozen metric traps against TxLens (12 traps × $0.01 = **$0.12**, testnet USDC, our cost) and publish the new score beside the old one on the leaderboard — old score kept, not overwritten. Offer made 28 Nov 2026; re-run to be scheduled before the hackathon deadline of **3 Dec 2026 23:59 UTC** (extended +48h, 1 Dec).

## Dispute / correction route

If any of the above is wrong — a trap's ground truth, a scored field, or the reading of your answers — reply in Discord #hackathon or open a GitHub issue on https://github.com/OlsOls4/traptest with the trap ID and the correction. Every scored row (raw answer, normalised answer, per-field results, receipt) is in the repo's results files, so a dispute can be checked field by field. If a trap's ground truth is wrong, the honest move is to retire that trap and disclose it, not to quietly re-score it.

## Sources (every figure)

- Metric 0/12, field accuracy 24/48 (address 12/12, block 12/12, chain 0/12, value 0/12); 12/12 served, receipts present, escrow, $0.12: `results-live/metric-run-2026-11-29.json` (TxLens rows, provider `9002`, run `run-20261128T222059Z-4f4552`); rendered in `docs/leaderboard/results-metric.json` (`table`, `field_accuracy`).
- Per-trap returned `balance_gwei`, `tx_count`, `chain` values and expected values: same file, TxLens rows m01–m12 (`answer`, `fields`); scale factors recomputed from the raw answers (expected wei ÷ normalised wei = exactly 10⁹ on m01/m03/m05/m06/m07/m08; m09 `balance_gwei` equals the raw wei balance).
- Zero balances null (m02, m04) and `tx_count` null on m09–m12: same file, TxLens rows (`answer.balance_gwei`, `answer.tx_count`).
- Trap set frozen 28 Nov 22:16 UTC, sha256 `f01d76d26b279eb654664839a5f069c1fe475bf495b6d7e570271b0479f2022f`, pinned block 26516566, ground truth from two mainnet RPCs: `traps-metric-frozen-2026-11-29.json`; `traptest/metric.py` (scorer: balance within 1000 wei, tx_count exact; response schema v4: `balance_gwei` in Gwei with 6 decimals, `chain` enum `ethereum`/`polygon`/`arbitrum`).
- Re-run cost $0.12 = 12 × $0.01: verified $0.01/call price (`docs/how-to-run.md` §3; this run billed $0.12 for 12 TxLens calls, ledger $0.68 → $0.56, `receipt_verified_ledger: true`).
- Transaction-lookup scores (2/12 frozen, 2/12 expansion): `docs/provider-fix-guides/txlens.md`; `docs/leaderboard/results.json`, `docs/leaderboard/results-expansion.json`.
- Deadline 3 Dec 2026 23:59 UTC (extended +48h, 1 Dec): brief (Telegraph Hackathon Season II).

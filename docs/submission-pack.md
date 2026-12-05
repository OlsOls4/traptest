# TrapTest — submission pack (live, 28 Nov 2026)

**Status: LIVE RUN COMPLETE 6 Nov 2026, corrected re-score 8 Nov 2026, expansion
set t13–t24 DONE 9 Nov 2026 (scoring v2, separate leaderboard section; the 12
expansion pairs were uploaded to Anjoman 9 Nov 17:09 — 12 stored, 0 already
there, 0 refused; Admitted ·12 new), not yet submitted under a track rubric.
The final submission form IS live on Anjoman (`/dashboard/submit`, found 28 Nov
evening; no Evaluators section) and generic entry details were saved 28 Nov
21:11 — see §1 route row and §4. Hidden holdout
re-run DONE 28 Nov 2026 (run-20261128T102045Z-2ea097, 18/18 served via
escrow, no memorisation signal — see §1 holdout row and §3). Truvian expansion
refresh DONE 28 Nov 2026 (run-20261128T210333Z-e9ba6b, 12/12, 47/47).
Repo public, main branch (28 Nov 2026). Every number below is event-period (1 Nov–1 Dec 2026)
evidence from `results-live/full-run-2026-11-06.json` (60 rows,
`data_kind: LIVE`, strict original) and
`results-live/results-corrected-2026-11-08.json` (corrected re-score).
No [BRACKET] below may be filled with a mock, estimated, or pre-window
number — all remaining brackets are genuine gaps (repo-public state,
prize terms).

## 1. Truth list (freeze before the final polish round)

Derived from its own source, not copied from another document. Any number
not on this list is unverified and must not appear on a submission surface.

| Item | Value | Source |
|---|---|---|
| Hackathon / window / deadline | Telegraph Season II, 1 Nov–3 Dec 2026, development deadline 3 Dec 23:59 UTC (extended +48h, Ahmed Ali, Discord 1 Dec 13:59 UTC) | hackathon.telegraphprotocol.com (rules/timeline, read 27 Oct — pages still show 1 Dec, checked 1 Dec 16:35 UTC) |
| First integration milestone | 14 Nov 2026 (progress check only, not disqualification) | Same |
| Registration | COMPLETED 27 Oct 2026: Olly McBride, Individual, Discord ols0817, project TrapTest (Python), email ollymcbride4@gmail.com verified; confirmation "You're registered", no reference number shown | Live browser registration, 27 Oct |
| Primary intent | `ONCHAIN_TX_LOOKUP_GENERAL` | Engine catalogue, 1 Nov 2026 check: 21 miners listed (see migration row below) |
| Provider supply at check | 23 miners listed, ≥10 usable after filtering list-only endpoints | Engine `/intents/ONCHAIN_TX_LOOKUP/miners`, 27 Oct — **re-fetch at run time; miner ids are not stable** |
| Provider supply re-check | 23 listed, 12 usable-looking by catalogue description (10 Blockscout list-only excluded; VulnFeed excluded as contract-security, not tx-hash lookup) — catalogue presence only, NOT a live probe | Same endpoint, 28 Oct — see `docs/supply-recheck-2026-10-28.md`. Re-fetch again at run time; pre-flight ≥2–3 providers before freezing the trap set |
| Intent migration (1 Nov 2026) | Old intent `ONCHAIN_TX_LOOKUP`: 0 miners on 1 Nov; successor `ONCHAIN_TX_LOOKUP_GENERAL`: 21 miners, ~10 usable-looking by description — code, tests and docs migrated to the new intent 1 Nov (see README migration note); the 27/28 Oct rows above are dated history under the old intent | Engine `/intents/ONCHAIN_TX_LOOKUP/miners` and `/intents/ONCHAIN_TX_LOOKUP_GENERAL/miners`, 1 Nov — **re-fetch at run time; miner ids are not stable** |
| Purchase flow | Direct Ask `POST /engine/v1/ask/{minerId}`; price from live 402 challenge, never catalogue `cost_per_call: "0.00"` | docs.telegraphprotocol.com |
| Evidence per served call | `cost_usd`, `signal_hash`, `X-TELEGRAPH-RECEIPT` | Same |
| Testnet | Trap queries are Base Sepolia txs (chain 84532). Payment settles on Ethereum Sepolia (eip155:11155111); accepted token `0xcc194e1a843B658526D0D5C431f670028582Ae17` ("USD Coin", open mint, self-minted — NOT Circle faucet USDC `0x1c7d…`). Engine `https://devnode.telegraphprotocol.com/engine` | Docs + live 402 challenges + on-chain verification, 1–6 Nov 2026 |
| Judging | /100 (Track 02 Evaluator rubric, verified live 8 Nov 2026; track numbering verified live 28 Nov 2026): Measurement validity 40 (minimum 28/40 to qualify), Integrity and robustness 15, Reproducibility and protocol compatibility 10, Useful evaluation coverage and demonstrated improvement 10, Documentation and integration clarity 5, Organic growth / education / developer activation 20 (5+5+5+5); need 70/100 AND pass 28/40 on Measurement validity | Official rules (live check, 8 Nov) |
| Prize context | $10,000 programme total; main $7,000 (Apps & Agents $3,000, Miners $2,000, Evaluators $2,000) + $3,000 December challenges. TrapTest is Evaluator-led — do not claim the $10,000 or the $3,000 Apps slice as its prize | Official rules |
| Entry fee | Site says "free to register" (27 Oct) | Live browser |
| Test count | 235 tests, all passing (`python3 -m unittest discover -s tests`, 28 Nov 2026) | Repo tests |
| Live results (corrected) | 12 frozen traps × 5 providers = 60 rows, 6 Nov 2026 run, corrected re-score 8 Nov 2026. Corrected: Truvian 8453: 4/12 (t07, t08, t11, t12; field accuracy 37/47). TxLens 9002: 2/12 (t11 + t12 only; field accuracy 2/47). LiveCert 4433: 0/12 served (503). Sigil 9010: 0/12 served (HTTP 500 upstream 404). OnChain Intel 900: 0/12 served (HTTP 500 upstream 400). Strict original (preserved verbatim in the corrected file): Truvian 3/12, field accuracy 36/47 — only t08 changed. Billed $0.26 on 6 Nov including $0.02 smoke tests ($0.24 in the run file + $0.02 smoke); $0.24 settled into Telegraph escrow credit, NOT billed. 8 Nov re-run (`results-live/replay-2026-11-08.json`): 24 calls, $0.24, scores stable (Truvian 4/12, TxLens 2/12). Burner 30.00 → 28.48 test USDC by 9 Nov (cumulative drop $1.52: $1.25 billed + $0.27 escrow credit; 30.00 → 29.26, drop $0.74, was the 8 Nov state). Latest (5 Dec, after the Loop 12 runs): burner wallet 25.98 test USDC (two $0.50 escrow deposits on 28 Nov took it 28.48 → 27.98 → 27.48, then the $0.50 metric top-up took it to 26.98; the $0.50 Loop 10 top-up on 1 Dec took it to 26.48; the $0.50 Loop 12 top-up on 5 Dec took it to 25.98); Telegraph escrow available $0.00 (ledger $0.48 → $0.30 holdout → $0.18 refresh → $0.17 smoke → $0.67 after a $0.50 top-up → $0.50 after the partial control run → $0.49 smoke → $0.18 after completion, $0.31 billed → $0.68 after a $0.50 top-up → $0.56 after the metric run, $0.12 billed → $0.55 after ChainWire's blocked frozen attempt, $0.01 billed → $0.43 after LiveCert's frozen probe, $0.12 billed → $0.43 after ChainWire's frozen retry2, $0.00 billed → $0.31 after LiveCert's metric run, $0.12 billed → $0.19 after the TxLens metric repeat (29 Nov 00:02 UTC, run-20261129T000237Z-260a88), $0.12 billed → $0.18 after ChainWire probe, $0.01 billed → $0.06 after ChainWire frozen run, $0.12 billed → $0.56 after a $0.50 Loop 10 top-up (1 Dec, approve tx 0x78e7f7af… + depositUSDC(500000) tx 0xfdad8415…) → $0.50 after ChainWire 7310731 frozen run (1 Dec 13:10 UTC, run-20261201T131038Z-cea973), $0.06 billed; 7377307 frozen run 0/12 served, $0.00; 7310731 t07–t12 completion (escrow + x402) 0/6 served, $0.00; → $0.49 after 7377343 probe (1 Dec, run-20261201T163612Z-dfafb2), $0.01 billed → $0.37 after 7377343 frozen run (1 Dec 16:36 UTC, run-20261201T163638Z-d1efd9), $0.12 billed → $0.36 after VeriReceipt 774921 t01 probe (1 Dec 16:46 UTC, run-20261201T164618Z-d30da1), $0.01 billed → $0.35 after Plumb 7310060 t01 probe (1 Dec 16:46 UTC, run-20261201T164640Z-16fc25), $0.01 billed; → $0.34 after VeriReceipt 6220 probe (5 Dec 08:21 UTC, run-20261205T082115Z-42858b), $0.01 billed → $0.33 after Plumb 6186 probe (5 Dec 08:21 UTC, run-20261205T082148Z-05ec7d), $0.01 billed → $0.33 after VulnFeed 5336 probe (5 Dec 08:22 UTC, run-20261205T082218Z-e462f8), $0.00 (402 $0.10 exceeds the $0.05 per-call ceiling) → $0.32 after VulnRank 6161 probe (5 Dec 08:22 UTC, run-20261205T082235Z-c9025b), $0.01 billed → $0.31 after ReferenceForge 6170 probe (5 Dec 08:23 UTC, run-20261205T082324Z-f50e08), $0.01 billed → $0.30 after ChainSight 6204 probe (5 Dec 08:23 UTC, run-20261205T082343Z-ea8f87), $0.01 billed → $0.29 after Sentinel 6229 probe (5 Dec 08:24 UTC, run-20261205T082419Z-cf80e8), $0.01 billed → $0.28 after PREFLIGHT 6255 probe (5 Dec 08:24 UTC, run-20261205T082434Z-33770b), $0.01 billed → $0.27 after Paydate 6301 probe (5 Dec 08:24 UTC, run-20261205T082450Z-c01c98), $0.01 billed → $0.27 after Praman 6314 probe (5 Dec 08:25 UTC, run-20261205T082502Z-00a024), $0.00 (upstream 402) → $0.77 after a $0.50 Loop 12 top-up (5 Dec, approve tx 0xb52620a1… + depositUSDC(500000) tx 0x51a9c3f9…) → $0.65 after PREFLIGHT 6255 frozen run (5 Dec 08:28 UTC, run-20261205T082813Z-98b13a), $0.12 billed → $0.55 after VeriReceipt 6220 frozen run (5 Dec 08:30 UTC, run-20261205T083007Z-fbe078), $0.10 billed → $0.50 after Plumb 6186 frozen run (5 Dec 08:32 UTC, run-20261205T083209Z-ee48ab), $0.05 billed → $0.50 after ReferenceForge 6170 frozen run (5 Dec 08:33 UTC, run-20261205T083350Z-429f76), $0.00 billed (engine 402 wall) → $0.50 after VulnRank 6161 frozen run (5 Dec 08:34 UTC, run-20261205T083450Z-d080fc), $0.00 billed (engine 402 wall) → $0.50 after ChainSight 6204 frozen run (5 Dec 08:35 UTC, run-20261205T083553Z-aa49f3), $0.00 billed (engine 402 wall) → $0.50 after PREFLIGHT 6255 re-probe (5 Dec 08:37 UTC, run-20261205T083706Z-034814), $0.00 billed (engine 402 wall — wall confirmed global) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted); every drop equals that run's billed total; control COMPLETE 28 Nov — Truvian frozen 10/12, TxLens frozen 2/12, expansion confirmed exactly; ChainWire frozen 9/12 (44/47) on 30 Nov; ChainWire Verified Read 7310731 frozen 4/12 (6/12 served, field 26/28 on served traps) on 1 Dec; ChainWire Canonical Transaction Lookup 7377343 frozen 9/12 (12/12 served, field 44/47) on 1 Dec; VeriReceipt 774921 and Plumb 7310060 each served the t01 probe (1/1) on 1 Dec — full runs run in Loop 12 (see the Loop 12 row below). Loop 12 (5 Dec): PREFLIGHT 6255 frozen 10/12 (12/12 served, field 45/47) — ties Truvian; VeriReceipt 6220 frozen 9/12 (10/12 served, field 36/37); Plumb 6186 frozen 4/12 (5/12 served, field 21/22); ReferenceForge 6170 frozen re-run 6/12 (8/12 served, field 27/29); VulnRank 6161 frozen re-run 2/12 (12/12 served, field 2/47); ChainSight 6204 frozen re-run 0/5 attempted (5/12 served, field 0/24, cap-limited — escrow reached $0.00); Sentinel 6229 frozen run 2/12 (12/12 served, field 2/47); Paydate 6301 frozen run 0/12 (12/12 served, field 0/47). The engine 402 wall cleared ~08:44 UTC (Sentinel re-probe run-20261205T084439Z-0ae799 served) and all five full runs then ran. Loop 12 spend $0.85 ($0.08 probes + $0.27 full runs + $0.01 wall-clearing re-probe + $0.49 post-wall runs). 24 served receipts verified on-chain (6 Nov) + 24 re-run receipts (8 Nov), verified on-chain by backfill 13 Nov 2026 (see `receipt_backfill` in the replay file). | `results-live/results-corrected-2026-11-08.json` (CORRECTED_REANALYSIS), `results-live/full-run-2026-11-06.json` (LIVE, strict original), `results-live/replay-2026-11-08.json` (LIVE re-run, 8 Nov), `docs/leaderboard/results.json` (copy of the corrected file) |
| Live results — expansion set (9 Nov 2026) | ADDITIVE set t13–t24 (`traps-frozen-2026-11-09.json`, SHA-256 `940a00400477e0aefb38afe1da20fb98cc03b187e7218da252d322fd4699b5ba`; frozen 12 untouched), scoring v2 disclosed: token traps score the NATIVE tx value (0 wei for t13/t14); unknown traps carry the strict-unknown rule; field accuracy co-primary. 36 served rows, all receipts verified on-chain: ChainWire 1707307 (Cross-Checked) 11/12 (field 46/47; only t17 fails — reverted value returned 0, expected 607000000000000 wei); Truvian 8453 2/12 (t17, t18; field 39/49); TxLens 9002 2/12 (t23, t24 only; field 2/47). Truvian t23/t24 fail only under v2, on its `from` source label — a provenance string, not a hallucinated address. Refresh 28 Nov 2026 (run-20261128T210333Z-e9ba6b, escrow, $0.12): Truvian 8453 12/12 (field 47/47) on the same expansion set — shown beside the 9 Nov 2/12, not replacing it; both the missing-status defect and the t23/t24 source-label artefact are fixed provider-side. Settlement for the refresh is ledger-verified (escrow $0.30 → $0.18), not per-call on-chain, by design for escrow rows. Verity 9001 (HTTP 500 upstream 404) and INTERLOCK 9007 (HTTP 503 no_compatible_miner) served 0 — unservable. ChainWire 7317307 / 7307 t13-pass probes only (full sets not run — cap). Combined 24-trap (NOT one uniform measure; as of 9 Nov, before the 28 Nov refresh): Truvian 6/24 (field 76/96), TxLens 4/24 (field 4/94); ChainWire expansion-only. Expansion task spend $0.42 (cap $0.50): $0.24 expansion run + $0.12 ChainWire 1707307 full set + $0.03 probes billed + $0.03 Verity escrow; wallet 29.26 → 28.84 test USDC, then the $0.36 clean re-run took it to 28.48 (cumulative 30.00 → 28.48, drop $1.52). The 12 expansion pairs were uploaded to Anjoman 9 Nov 17:09 (browser), 12 stored / 0 already there / 0 refused; Admitted ·12 new. A signed-in dashboard re-check 13 Nov confirmed all 12 expansion pairs eligible (Eligible ·25 total: 13 original + 12 expansion). | `docs/leaderboard/results-expansion.json` (LIVE, 36 rows), `results-live/expansion-run-2026-11-09.json`, `results-live/expansion-run-1707307-rest-2026-11-09.json`, `results-live/probe-*.json`, `traps-frozen-2026-11-09.json` |
| Live results — hidden holdout (28 Nov 2026) | 6 traps h01–h06 (one per category, frozen 9 Nov 17:55:26Z, SHA-256 `639ae5cdc07ebb44cd6bdecfe464e03f829f4d4a1725b88f7c9235014e2b576d`; ground truth verified against two public RPCs; no provider had seen any holdout hash before the final run). First run 28 Nov 09:20 failed all 18 calls at payment (the engine's 402 now lists Base Sepolia Circle USDC first, which the burner holds none of; the Ethereum route is now escrow-only). Second run 28 Nov 10:20 (run-20261128T102045Z-2ea097, escrow, $0.18, cap $0.25): ChainWire 1707307 4/6 (field 22/24), Truvian 8453 5/6 (field 23/24), TxLens 9002 1/6 (field 1/24). No memorisation signal: TxLens identical to public (1/6 vs 2/12), ChainWire lower on holdout (4/6 vs 11/12 expansion), Truvian much higher (5/6 vs 2/12 — its public score looks stale; it now returns `status` correctly). Settlement: escrow ledger $0.48 → $0.30, `receipt_verified_ledger` True at file level; escrow settles in epoch ledger roots, NOT per-call on-chain txs, so `receipt_verified_onchain` is False on all 18 rows by design — cite the ledger drop, not on-chain verification, for these rows. **h01 note:** ChainWire and Truvian returned byte-identical answers on h01 and both failed `value` by 5 wei — consistent with float64 rounding in the providers' value_eth → wei conversion, NOT a ground-truth error (the expected value is Decimal-exact). The strict scorer correctly fails both; the shared 5-wei miss strengthens the finding of a common upstream value-rounding weakness rather than weakening the holdout. No score changed, nothing re-frozen. | `hidden_files/holdout-run-2-2026-11-28.json` (18 rows, in the goal's hidden files only — holdout trap hashes stay private until deliberately published) |
| Live results — ChainWire frozen-set attempt + LiveCert frozen probe (28 Nov 2026) | ChainWire 1707307 first attempt on the frozen 12 (`traps-frozen-2026-11-06.json`, SHA-256 `0f84494bc8a6b1773aa74f2f9e3c15b6e7eb42b397c8849bbea3068bd4a1d534`): run `run-20261128T231115Z-a42723` (escrow, cap $0.15) served 1/12 — t01 passed 5/5 fields — and the engine refused the other 11 with HTTP 422 `request is predicted to fail` (`acknowledge_warnings` offered; the runner does not send it): the warning names miner `zk-chainproof` as rate-limited, i.e. ChainWire's cross-check dependency, not ChainWire itself. A retry 8 minutes later (`run-20261128T231925Z-203b0e`, fresh file — `--append` skips failed rows as already-scored) served 0/12, all 422 including t01: the gate had fully bitten. Billed $0.01 total (t01 only); both files `receipt_verified_ledger` True (ledger $0.56 → $0.55). NO frozen-set score is claimed for ChainWire — 11 of 12 traps were never attempted. Retry2 the same evening (run `run-20261128T233453Z-d51d0c`, 23:34 UTC, fresh file `results-live/chainwire-frozen-retry2-2026-11-28.json`, escrow, cap $0.15) served 0/12, all 12 engine HTTP 422 — the zk-chainproof rate limit had NOT cleared ~2.5 h after the first attempt. Billed $0.00; ledger $0.43 → $0.43, `receipt_verified_ledger` True. No further retry: three consecutive blocks is the stopping point. LiveCert the same evening also ran the metric set (see §7): 12/12 served, 0/12, field 3/48, $0.12, ledger $0.43 → $0.31. LiveCert 4433 the same evening, same frozen set: run `run-20261128T232043Z-3934f7` (escrow, cap $0.15) served 12/12 for the first time (6 Nov: 0/12, engine 503), **0/12 passed**, field 0/47 — every answer is an explicit `unsupported_chain` refusal: 'the chain "base-sepolia" is not one this endpoint reads', all fields null, yet charged $0.01 each. Billed $0.12; ledger $0.55 → $0.43, `receipt_verified_ledger` True. LiveCert's 6 Nov 0/12-served stands as the dated record; this is a new dated measurement, not a correction. Update 30 Nov 2026: the zk-chainproof limit cleared and the full frozen run scored 9/12 (44/47) — see the next row. | `results-live/chainwire-frozen-2026-11-28.json` (+ `results-live/chainwire-frozen-2026-11-28-retry.json`, 0/12 served; `results-live/chainwire-frozen-retry2-2026-11-28.json`, 0/12 served), `results-live/livecert-frozen-2026-11-28.json`, `results-live/metric-livecert-2026-11-28.json` (metric run, see §7) |
| Live results — ChainWire frozen-set full run (30 Nov 2026) | ChainWire 1707307, same frozen 12 (`traps-frozen-2026-11-06.json`, SHA-256 `0f84494bc8a6b1773aa74f2f9e3c15b6e7eb42b397c8849bbea3068bd4a1d534`): probe run `run-20261130T203934Z-ff132b` (20:39 UTC, escrow, cap $0.01) re-bought t01 — passed 5/5 fields again, $0.01 billed, ledger $0.19 → $0.18, `receipt_verified_ledger` True; t07/t11 skipped at the cap (`skipped_cap`, $0). Honest note: the probe re-bought t01, which had already passed on 28 Nov — t02 would have been the better probe trap; the full-12 file below stands as the clean artifact, and t01 agrees exactly across all three buys (passed 5/5 each time). Full run `run-20261130T204007Z-9791f7` (20:40 UTC, escrow, cap $0.12): **9/12 passed, field accuracy 44/47**, 12/12 served, 12/12 receipts present. Spend $0.12; escrow ledger $0.18 → $0.06; billed $0.12; credit $0.00; `receipt_verified_ledger` True; `receipt_verified_onchain` False BY DESIGN (escrow settles in epoch ledger roots — no per-call on-chain tx). Fails are value-only: t03/t04 (the known unwinnable token traps — scored on Transfer-event amount while the intent field is value_eth/native; ChainWire returned value_eth 0) and t08 (reverted trap with a scored non-zero value; ChainWire returned 0). Total Loop 8 spend $0.13; escrow then $0.06 (30 Nov); burner wallet 26.98 test USDC unchanged (escrow only). | `results-live/chainwire-frozen-run-2026-11-30.json` (+ `results-live/chainwire-frozen-probe-2026-11-30.json`) |
| Live results — ChainWire Verified Read 7310731 frozen-set run (1 Dec 2026, Loop 10) | ChainWire 7310731 (Verified Transaction Read), same frozen 12 (`traps-frozen-2026-11-06.json`, SHA-256 `0f84494bc8a6b1773aa74f2f9e3c15b6e7eb42b397c8849bbea3068bd4a1d534`): full run `run-20261201T131038Z-cea973` (13:10 UTC, escrow, cap $0.12): **4/12 passed, field accuracy 26/28 on the 6 served traps**, 6/12 served (t01–t06), 6/12 receipts present. Spend $0.06; escrow ledger $0.56 → $0.50; billed $0.06; credit $0.00; `receipt_verified_ledger` True; `receipt_verified_onchain` False BY DESIGN (escrow settles in epoch ledger roots). Passes t01, t02, t05, t06; fails t03/t04 on value (the known unwinnable token traps — scored on Transfer-event amount while the intent field is value_eth/native). t07–t12 systematically unserved: engine HTTP 402 on escrow in the full run and again in the completion run `run-20261201T131322Z-36f942` (subset traps t07–t12, $0.00), and on x402 in `run-20261201T131417Z-e343c8` (subset t07–t12, $0.00) — the x402 challenge offered only the Base Sepolia exact rail, which the burner does not hold (known dead end). No 402 reason in the error body; the failure is deterministic per trap type for this provider (reverted, multi-recipient, unknown), so it is recorded as a serving finding, not a transient. Third variant 7377307 (zk-txcontext) served 0/12 on the frozen set (`run-20261201T130936Z-9ee527`, engine 422 zk-chainproof guard, $0.00). Loop 10 escrow spend $0.06 of the $0.13 cap; escrow $0.50 at the end of Loop 10; burner 26.48 test USDC after the $0.50 Loop 10 top-up (approve tx `0x78e7f7af5959ada56a68d29f0dc1739d97d00e797536d2b51c0e080f0db1fd6b` + depositUSDC(500000) tx `0xfdad841572ada9b77588939d0d1ce8d72c9329b5e6362e03886f86d0d052c772`). | `results-live/chainwire-7310731-frozen-run-2026-12-01.json` (+ `results-live/chainwire-7310731-frozen-completion-2026-12-01.json`, `results-live/chainwire-7310731-frozen-completion-x402-2026-12-01.json`, `results-live/chainwire-7377307-frozen-run-2026-12-01.json`, `traps-frozen-2026-11-06-t07-t12.json`) |
| Live results — ChainWire Canonical Transaction Lookup 7377343 frozen-set run (1 Dec 2026, Loop 11) | ChainWire 7377343 (Canonical Transaction Lookup, zk-txbrief), same frozen 12 (`traps-frozen-2026-11-06.json`, SHA-256 `0f84494bc8a6b1773aa74f2f9e3c15b6e7eb42b397c8849bbea3068bd4a1d534`): probe run `run-20261201T163612Z-dfafb2` (16:36 UTC, escrow, cap $0.01) — t01 passed, $0.01 billed, ledger $0.50 → $0.49, `receipt_verified_ledger` True; t07/t11 skipped at the cap (`skipped_cap`, $0). Full run `run-20261201T163638Z-d1efd9` (16:36 UTC, escrow, cap $0.12): **9/12 passed, field accuracy 44/47**, 12/12 served, 12/12 receipts present. Spend $0.12; escrow ledger $0.49 → $0.37; billed $0.12; credit $0.00; `receipt_verified_ledger` True; `receipt_verified_onchain` False BY DESIGN (escrow settles in epoch ledger roots). Passes t01, t02, t05, t06, t07, t09, t10, t11, t12; fails t03/t04/t08 on value only — t03/t04 the known unwinnable token traps (scored on Transfer-event amount while the intent field is value_eth/native), t08 a genuine miss on value (reverted tx; Truvian passes the same trap in the 28 Nov control re-run, so the trap is winnable — the provider returned 0 where the tx value field is 10000000000000). Fifth serving provider on the frozen set; best frozen set after Truvian (10/12); closes the Loop 10 Coverage item. Loop 11 escrow spend on 7377343 $0.13; escrow $0.37. Follow-up screens the same day (Loop 11, $0.01 t01 probes, escrow): VeriReceipt 774921 SERVED t01 (run-20261201T164618Z-d30da1, $0.01, ledger $0.37 → $0.36) and Plumb 7310060 SERVED t01 (run-20261201T164640Z-16fc25, $0.01, ledger $0.36 → $0.35). No full runs were run for either: a full run would cost $0.11, taking Loop 11 to $0.26 over the $0.25 cap; both screens are recorded as probe-only serving findings. Loop 11 total spend $0.15 of the $0.25 cap; escrow now $0.35; burner 26.48 test USDC unchanged. | `results-live/chainwire-7377343-frozen-run-2026-12-01.json` (+ `results-live/chainwire-7377343-frozen-probe-2026-12-01.json`, `results-live/verireceipt-774921-frozen-probe-2026-12-01.json`, `results-live/plumb-7310060-frozen-probe-2026-12-01.json`, `results-live/tx-catalogue-2026-12-01.json`) |
| Live results — PREFLIGHT 6255 / VeriReceipt 6220 / Plumb 6186 frozen-set runs + engine 402 wall (5 Dec 2026, Loop 12) | PREFLIGHT Infrastructure Signals 6255 (new ID; old 20260828), VeriReceipt Deterministic Oracle 6220 (old 774921) and Plumb On-Chain and CVE Truth 6186 (old 7310060), same frozen 12 (`traps-frozen-2026-11-06.json`, SHA-256 `0f84494bc8a6b1773aa74f2f9e3c15b6e7eb42b397c8849bbea3068bd4a1d534`). Catalogue 5 Dec (`results-live/tx-catalogue-2026-12-05.json`): 33 miners, identical 33 slugs to 1 Dec, EVERY numeric ID rotated (Truvian 8453 → 6194, TxLens 9002 → 6121, zk-txbrief 7377343 → 5216) — no new miner, none left; all Loop 12 runs use new IDs. PREFLIGHT full run `run-20261205T082813Z-98b13a` (08:28 UTC, escrow, cap $0.12): **10/12 passed, field accuracy 45/47**, 12/12 served, 12/12 receipts present; passes t01, t02, t05, t06, t07, t08, t09, t10, t11, t12; fails only t03/t04 on value (the known unwinnable token traps); ties Truvian as the best frozen score and passes t08 where ChainWire 7377343 fails it. Probe `run-20261205T082434Z-33770b` ($0.01, t01 passed). VeriReceipt full run `run-20261205T083007Z-fbe078` (08:30 UTC, escrow, cap $0.12): **9/12 passed, field accuracy 36/37**, 10/12 served; passes t02, t05, t06, t07, t08, t09, t10, t11, t12; t01/t03 unserved on a deterministic quorum-disagreement 500 (same error in probe and full run, $0.00); t04 fails on value. Spend $0.10; ledger $0.65 → $0.55; billed $0.10. Probe `run-20261205T082115Z-42858b` ($0.01, t01 same 500, t07 passed). Plumb full run `run-20261205T083209Z-ee48ab` (08:32 UTC, escrow, cap $0.12): **4/12 passed, field accuracy 21/22**, 5/12 served; passes t02, t05, t06, t07; t01/t03 unserved on sources-disagree 500 ($0.00); t04 fails on value; t08–t12 hit the engine 402 wall ($0.00). Spend $0.05; ledger $0.55 → $0.50; billed $0.05. Probe `run-20261205T082148Z-05ec7d` ($0.01, t01 same 500, t07 passed). Engine 402 wall from ~08:32 UTC: after $0.35 of charges in the loop the engine 402'd every further escrow ask, including a re-probe of PREFLIGHT (`run-20261205T083706Z-034814`, 08:37 UTC, $0.00) minutes after its 12/12 full run — the wall is global, not per-miner. ReferenceForge 6170 full run `run-20261205T083350Z-429f76` (0/12 served, $0.00), VulnRank 6161 `run-20261205T083450Z-d080fc` (0/12 served, $0.00) and ChainSight 6204 `run-20261205T083553Z-aa49f3` (0/12 served, $0.00) are engine refusals, NOT miner scores — all three served their probes (ReferenceForge t07 passed; VulnRank/ChainSight t01 answered not_found); those $0.00 files are preserved in results-live/ as refusal evidence. The wall cleared ~08:44 UTC: a Sentinel re-probe (`run-20261205T084439Z-0ae799`, 08:44 UTC, $0.01, t01 answered not_found) served, and all five pending full runs then ran. Sentinel full run `run-20261205T084503Z-5a80ef` (08:45 UTC, escrow, cap $0.12): **2/12 passed, field accuracy 2/47**, 12/12 served; passes only t11/t12 (the unknown traps) — answers `not_found` to every mined transaction t01–t10. Spend $0.12; ledger $0.49 → $0.37; billed $0.12. Paydate full run `run-20261205T084637Z-1b9581` (08:46 UTC, escrow, cap $0.12): **0/12 passed, field accuracy 0/47**, 12/12 served; answers `unverified` to all 12 traps including t11/t12. Spend $0.12; ledger $0.37 → $0.25; billed $0.12. ReferenceForge re-run `run-20261205T084732Z-5ffa4f` (08:47 UTC, escrow, cap $0.12): **6/12 passed, field accuracy 27/29**, 8/12 served; passes t02, t07, t09, t10, t11, t12; t04/t08 fail on value only (all other fields correct); t01/t03/t05/t06 unserved on upstream 500s ($0.00). Spend $0.08; ledger $0.25 → $0.17; billed $0.08. VulnRank re-run `run-20261205T084906Z-819410` (08:49 UTC, escrow, cap $0.12): **2/12 passed, field accuracy 2/47**, 12/12 served; passes only t11/t12 — answers `not_found` to every mined transaction t01–t10. Spend $0.12; ledger $0.17 → $0.05; billed $0.12. ChainSight re-run `run-20261205T085128Z-121f53` (08:51 UTC, escrow, cap $0.05): **0/5 attempted, field accuracy 0/24**, 5/12 served; t01–t05 charged and all failed (0 fields correct); t06–t12 unattempted — the escrow reached $0.00 after the fifth charged trap, so the run stopped at the $0.05 cap. A cap-limited partial run, stated as such, not a 0/12. Spend $0.05; ledger $0.05 → $0.00; billed $0.05. VulnFeed 5336 probe `run-20261205T082218Z-e462f8` refused all 3 traps (402 $0.10 exceeds the $0.05 per-call ceiling, $0.00); Praman 6314 probe `run-20261205T082502Z-00a024` failed all 3 (upstream 402, $0.00). Blockscout 5727–5736 (10 list endpoints) excluded as structurally impossible (no tx_hash param). Loop 12 spend $0.85 ($0.08 probes + $0.27 full runs + $0.01 wall-clearing re-probe + $0.49 post-wall runs) of the $0.35 escrow cap + one authorised $0.50 top-up (approve tx 0xb52620a1… + depositUSDC(500000) tx 0x51a9c3f9…); escrow $0.35 → $0.27 (probes) → $0.77 (top-up) → $0.50 → $0.00 (post-wall runs); burner 26.48 → 25.98 test USDC; every drop equals its run's billed total; `receipt_verified_ledger` True in every file. Guard fix in this loop: `scripts/check_doc_numbers.py` frozen matrix — a later uncharged (engine-refusal) row no longer overwrites an earlier charged row for the same (provider, trap) (the re-probe's 402 rows would otherwise have mis-reported PREFLIGHT as 7/12); +3 tests; suite 232 → 235, guard exits 0. | `results-live/preflight-6255-frozen-run-2026-12-05.json` (+ `results-live/preflight-6255-frozen-probe-2026-12-05.json`, `results-live/verireceipt-6220-frozen-run-2026-12-05.json`, `results-live/verireceipt-6220-frozen-probe-2026-12-05.json`, `results-live/plumb-6186-frozen-run-2026-12-05.json`, `results-live/plumb-6186-frozen-probe-2026-12-05.json`, `results-live/referenceforge-6170-frozen-run-2026-12-05.json`, `results-live/vulnrank-6161-frozen-run-2026-12-05.json`, `results-live/chainsight-6204-frozen-run-2026-12-05.json`, `results-live/preflight-6255-frozen-reprobe-2026-12-05.json`, `results-live/sentinel-6229-frozen-reprobe-2026-12-05.json`, `results-live/sentinel-6229-frozen-run-2026-12-05.json`, `results-live/paydate-6301-frozen-run-2026-12-05.json`, `results-live/referenceforge-6170-frozen-rerun-2026-12-05.json`, `results-live/vulnrank-6161-frozen-rerun-2026-12-05.json`, `results-live/chainsight-6204-frozen-rerun-2026-12-05.json`, `results-live/tx-catalogue-2026-12-05.json`) |
| Demo video | v3.2, 2026-11-13, `docs/demo-video/traptest-v3-2-full.mp4` — DONE, 3:08 (188.1 s), 1280×720; v3.1 re-rendered at natural speed, never slowed (v3.1, 3:11, 190.6 s, local file `docs/demo-video/traptest-v3-1-full.mp4`, PUBLIC at https://youtu.be/z7mHzCqG1JQ); v3 (3:05, 184.8 s, local file `docs/demo-video/traptest-v3-full.mp4`, PUBLIC at https://youtu.be/XB9LljuT9Ck); v2 (2:42, 161.6 s, local file `docs/demo-video/traptest-demo-2026-11-08.mp4`) superseded as the submission video; v1 (2:36, 155.8 s, 1280×720, local file `docs/demo-video/traptest-demo-2026-11-06.mp4`) superseded earlier. v3.2 PUBLIC at https://youtu.be/5o46sCyNeqo (v2 PUBLIC at https://youtu.be/993JOD3JRXs, audio approved by the user, 9 Nov 2026). Staleness note: v3.2 was cut 13 Nov 2026, before the 28 Nov refresh — the Truvian 2/12 expansion figure it shows is stale; current is 12/12 (refresh run-20261128T210333Z-e9ba6b). Current numbers are on the leaderboard, not in the video; the YouTube pin + description stale Truvian lines were fixed 1 Dec 13:29 (expansion 12/12, 47/47; frozen 10/12, 45/47). Narration script + storyboard in `docs/demo-video/narration.md`. | Submission |
| Repo | https://github.com/OlsOls4/traptest — PUBLIC (main branch) | GitHub |
| **UNVERIFIED — do not claim** | UK prize eligibility; payout currency/method/timing (re-checked 1 Nov, 6 Nov and 28 Nov, still unpublished — rules page still only points at the terms, no linked text) | Re-check before submitting |
| Evaluator submission route (VERIFIED 8 Nov, Discord #hackathon; form found live 28 Nov) | There is NO sign-in on the hackathon website and none is needed — the hackathon is completely open. Sign in on anjoman.ai (Telegraph's dashboard). Evaluation material is submitted at anjoman.ai/dashboard/eval. No GitHub bounty issue exists for `ONCHAIN_TX_LOOKUP_GENERAL`, so there is nothing to /claim for this intent. The final submission form IS live at anjoman.ai/dashboard/submit (found 28 Nov evening; no Evaluators section) — generic entry details saved 28 Nov 21:11 (TrapTest, ollymcbride4@gmail.com, OlsOls4; showcase permissions ticked, buyer introductions unchecked); nothing has been submitted under a track rubric. The earlier "form opens later" quotes (Ahmed Ali 25 Nov: "will be opened at the end"; Samad 23 Nov: "within two to three days") are superseded history. Apps directory: TrapTest SUBMITTED 25 Nov 12:26 (category On-chain; live app = leaderboard, source = repo), status "In review" — appears in the public directory once approved. | Discord server findings, 8 Nov 2026 (`~/workspace/goals/traptest-telegraph-season-ii-submission/hidden_files/discord-server-findings-2026-11-08.md`); Ahmed Ali #hackathon 25 Nov 04:01/10:25/11:38; Anjoman Apps record 25 Nov 12:26; form found live 28 Nov evening, entry details saved 28 Nov 21:11 |

## 2. Short public summary (draft — final wording frozen with the truth list)

> TrapTest is a lie-detector for Telegraph's intelligence market. It buys
> fixed trap transaction queries — queries whose correct answer is known
> in advance — from competing providers on testnet, scores each answer
> pass/fail against the truth, and publishes the result as a live
> leaderboard that re-ranks providers. A provider that returns a stale or
> wrong answer is shown failing, with its receipt, so builders choosing a
> provider can see whose answers can be trusted — not just who is
> ranked first.
>
> Testnet evaluation only. No independent adoption is claimed: all usage
> to date is testnet evaluation by the author during the event window.
> Testnet use is not adoption.

## 3. Commercial summary (draft — numbers only from live evidence)

- **Headline finding: failed calls still settled $0.01 into escrow — $0.24 on
  24 failed calls — buyers pay for failures.** Sigil (9010) and OnChain Intel
  (900) failed all 12 of their calls each, yet $0.01 per call settled on-chain
  into Telegraph escrow credit (not billed). A buyer who pays per call pays
  even when the provider serves nothing — that is the commercial problem
  TrapTest's verified ranking exists to expose.
- **Buyer/user:** Telegraph itself, and every agent/builder choosing an
  `ONCHAIN_TX_LOOKUP_GENERAL` provider — they need verified ranking trust
  before spending on intelligence. The ranking is the product; a
  ranking nobody can audit has no buyer.
- **Intended payer and route to revenue (a case, not a result):**
  no buyer has paid or committed. The intended path is free public
  leaderboard → paid continuous verification: a provider or buyer pays
  for ongoing trap runs, alerts when a provider's answers degrade, and
  a verified-ranking badge backed by receipts. A provider paying to be
  ranked is not assumed — the paying customer is the buyer who needs
  the ranking to be trustworthy, and Telegraph itself as the marketplace
  operator whose ranking credibility is at stake. Until a payer is
  evidenced, this paragraph is a proposal, and the submission must say so.
- **Frequency:** per trap run; the live leaderboard is re-run over the
  fixed trap set, and a reviewer can re-run it with a new trap input.
  Continuous (e.g. daily) re-runs are the paid-tier shape, not a
  claimed current cadence.
- **Demo flow:** one trap input → competing answers bought on testnet →
  pass/fail with receipts → leaderboard re-ranks (see
  `docs/how-to-run.md` §3 and `docs/demo-script.md`).
- **Observed cost:** Billed $0.26 on 6 Nov including $0.02 smoke tests ($0.24
  in the run file + $0.02 smoke), at $0.01 per served call from the live 402
  challenges. A further $0.24 settled on-chain into Telegraph escrow credit,
  NOT billed (Sigil $0.12 + OnChain Intel $0.12 — failed calls that still
  settled; see `docs/how-to-run.md` §4). 8 Nov re-run: 24 calls, $0.24
  billed, scores stable (Truvian 4/12, TxLens 2/12). Burner wallet 30.00 →
  28.48 test USDC by 9 Nov (cumulative drop $1.52: $1.25 billed + $0.27 escrow
  credit, verified on-chain; 30.00 → 29.26, drop $0.74, was the 8 Nov state).
  Latest (5 Dec, after the Loop 12 runs): burner wallet 25.98 test USDC (the $0.50 Loop 10 top-up on 1 Dec took it 26.98 → 26.48; the $0.50 Loop 12 top-up on 5 Dec took it 26.48 → 25.98); Telegraph escrow available
  $0.00 (ledger $0.48 → $0.30 holdout → $0.18 refresh → $0.17 smoke → $0.67 after a $0.50 top-up → $0.50 after the partial control run → $0.49 smoke → $0.18 after completion, $0.31 billed → $0.68 after a $0.50 top-up → $0.56 after the metric run, $0.12 billed → $0.55 after ChainWire's blocked frozen attempt, $0.01 billed → $0.43 after LiveCert's frozen probe, $0.12 billed → $0.43 after ChainWire's frozen retry2, $0.00 billed → $0.31 after LiveCert's metric run, $0.12 billed → $0.19 after the TxLens metric repeat (29 Nov 00:02 UTC, run-20261129T000237Z-260a88), $0.12 billed → $0.18 after ChainWire probe, $0.01 billed → $0.06 after ChainWire frozen run, $0.12 billed → $0.56 after a $0.50 Loop 10 top-up (1 Dec, approve tx 0x78e7f7af… + depositUSDC(500000) tx 0xfdad8415…) → $0.50 after ChainWire 7310731 frozen run (1 Dec 13:10 UTC, run-20261201T131038Z-cea973), $0.06 billed; 7377307 frozen run 0/12 served, $0.00; 7310731 t07–t12 completion (escrow + x402) 0/6 served, $0.00; → $0.49 after 7377343 probe (1 Dec, run-20261201T163612Z-dfafb2), $0.01 billed → $0.37 after 7377343 frozen run (1 Dec 16:36 UTC, run-20261201T163638Z-d1efd9), $0.12 billed → $0.36 after VeriReceipt 774921 t01 probe (1 Dec 16:46 UTC, run-20261201T164618Z-d30da1), $0.01 billed → $0.35 after Plumb 7310060 t01 probe (1 Dec 16:46 UTC, run-20261201T164640Z-16fc25), $0.01 billed; → $0.34 after VeriReceipt 6220 probe (5 Dec 08:21 UTC, run-20261205T082115Z-42858b), $0.01 billed → $0.33 after Plumb 6186 probe (5 Dec 08:21 UTC, run-20261205T082148Z-05ec7d), $0.01 billed → $0.33 after VulnFeed 5336 probe (5 Dec 08:22 UTC, run-20261205T082218Z-e462f8), $0.00 (402 $0.10 exceeds the $0.05 per-call ceiling) → $0.32 after VulnRank 6161 probe (5 Dec 08:22 UTC, run-20261205T082235Z-c9025b), $0.01 billed → $0.31 after ReferenceForge 6170 probe (5 Dec 08:23 UTC, run-20261205T082324Z-f50e08), $0.01 billed → $0.30 after ChainSight 6204 probe (5 Dec 08:23 UTC, run-20261205T082343Z-ea8f87), $0.01 billed → $0.29 after Sentinel 6229 probe (5 Dec 08:24 UTC, run-20261205T082419Z-cf80e8), $0.01 billed → $0.28 after PREFLIGHT 6255 probe (5 Dec 08:24 UTC, run-20261205T082434Z-33770b), $0.01 billed → $0.27 after Paydate 6301 probe (5 Dec 08:24 UTC, run-20261205T082450Z-c01c98), $0.01 billed → $0.27 after Praman 6314 probe (5 Dec 08:25 UTC, run-20261205T082502Z-00a024), $0.00 (upstream 402) → $0.77 after a $0.50 Loop 12 top-up (5 Dec, approve tx 0xb52620a1… + depositUSDC(500000) tx 0x51a9c3f9…) → $0.65 after PREFLIGHT 6255 frozen run (5 Dec 08:28 UTC, run-20261205T082813Z-98b13a), $0.12 billed → $0.55 after VeriReceipt 6220 frozen run (5 Dec 08:30 UTC, run-20261205T083007Z-fbe078), $0.10 billed → $0.50 after Plumb 6186 frozen run (5 Dec 08:32 UTC, run-20261205T083209Z-ee48ab), $0.05 billed → $0.50 after ReferenceForge 6170 frozen run (5 Dec 08:33 UTC, run-20261205T083350Z-429f76), $0.00 billed (engine 402 wall) → $0.50 after VulnRank 6161 frozen run (5 Dec 08:34 UTC, run-20261205T083450Z-d080fc), $0.00 billed (engine 402 wall) → $0.50 after ChainSight 6204 frozen run (5 Dec 08:35 UTC, run-20261205T083553Z-aa49f3), $0.00 billed (engine 402 wall) → $0.50 after PREFLIGHT 6255 re-probe (5 Dec 08:37 UTC, run-20261205T083706Z-034814), $0.00 billed (engine 402 wall — wall confirmed global) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted); every drop equals that run's billed total. The $0.17 smoke step is sourced: run-20261128T212820Z-66507b, Truvian t13, $0.01 billed, `receipt_verified_ledger` True — file `loop-1-smoke-2026-11-28.json` in the goal hidden files. Control COMPLETE 28 Nov — Truvian frozen 10/12 (45/47), TxLens frozen 2/12 (2/47), ChainWire expansion 11/12 and TxLens expansion 2/12 confirmed exactly vs 9 Nov; ChainWire frozen 9/12 (44/47) on 30 Nov; ChainWire Verified Read 7310731 frozen 4/12 (6/12 served, field 26/28 on served traps) on 1 Dec; ChainWire Canonical Transaction Lookup 7377343 frozen 9/12 (12/12 served, field 44/47) on 1 Dec; VeriReceipt 774921 and Plumb 7310060 each served the t01 probe (1/1) on 1 Dec — full runs run in Loop 12 (see the Loop 12 row above): VeriReceipt 6220 frozen 9/12 (10/12 served, field 36/37) and Plumb 6186 frozen 4/12 (5/12 served, field 21/22); PREFLIGHT 6255 frozen 10/12 (12/12 served, field 45/47) — ties Truvian; ReferenceForge 6170 frozen re-run 6/12 (8/12 served, field 27/29); VulnRank 6161 frozen re-run 2/12 (12/12 served, field 2/47); ChainSight 6204 frozen re-run 0/5 attempted (5/12 served, field 0/24, cap-limited — escrow reached $0.00); Sentinel 6229 frozen run 2/12 (12/12 served, field 2/47); Paydate 6301 frozen run 0/12 (12/12 served, field 0/47). The engine 402 wall cleared ~08:44 UTC (Sentinel re-probe run-20261205T084439Z-0ae799 served) and all five full runs then ran. Loop 12 spend $0.85 ($0.08 probes + $0.27 full runs + $0.01 wall-clearing re-probe + $0.49 post-wall runs). Spend caps: the per-run hard cap defaults
  to $0.30 (`traptest/run.py` `DEFAULT_SPEND_CAP_USD`; `scripts/full_run.py`
  `SPEND_CAP_USD`); the $0.50 figure was the 6 Nov session cap only
  (`scripts/mini_run.py` `SESSION_CAP_USD = 0.50`: full run + smoke +
  mini run). The confirmed free allocation was 30 self-minted test USDC +
  PoW-faucet Sepolia gas.
- **Observed result (corrected re-score, 8 Nov 2026; strict original Truvian
  3/12, field accuracy 36/47):** 5 providers scored over 12 frozen traps.
  Truvian 8453: 4/12 (t07 + t08 reverted, t11 + t12 unknown-tx; field
  accuracy 37/47 — t08 newly passes under the fixed normaliser, its
  `value_eth` 1e-05 equalling the expected 10000000000000 wei). TxLens 9002:
  2/12 (t11 + t12 only — it answered `not_found` for all 10 mined txs;
  field accuracy 2/47). LiveCert 4433: 0/12 served (503 `no_compatible_miner`
  on all 12). Sigil 9010: 0/12 served (HTTP 500 upstream 404). OnChain Intel
  900: 0/12 served (HTTP 500 upstream 400, "Could not determine a supported
  chain"). The three unserved providers are an UNSERVABLE tier, not a 0%
  pass rate. Truvian's 6 other fails are a schema gap, not wrong answers:
  on t01, t02, t05, t06, t09, t10 its block/from/to/value were all
  correct and only `status` was missing (null for confirmed txs) —
  scored FAIL under the strict rules and reported as such. No provider
  failed by inventing data for an unknown tx: TxLens and Truvian both
  answered `not_found` correctly on t11/t12 and passed those traps.
  **Small-margin caveat:** Truvian 4/12 vs TxLens 2/12 differ by two traps
  on n=12 — treat that as evidence, not a proven gap; one trap either way
  would halve or erase the margin. The token traps t03/t04 score 0 passes
  for every provider even with value excluded (status/from/to/block only),
  so the value-excluded view changes no pass count.
- **Observed result — expansion set (9 Nov 2026, scoring v2, separate
  measure):** 12 new traps (t13–t24, 2 per category) bought from the two
  incumbents plus newly-serving ChainWire. ChainWire 1707307
  (Cross-Checked) 11/12 (field accuracy 46/47) — it passes both token
  traps the incumbents fail, both reverted traps bar t17's value, and
  both unknown traps cleanly under v2; its only fail is t17 (reverted
  tx value returned 0, expected 607000000000000 wei). Truvian 8453 2/12
  (t17 + t18 reverted; field 39/49) — on the other 8 mined traps its
  block/from/to/value were all correct and only `status` was missing
  (same schema gap as the frozen set); its t23/t24 unknown fails are
  the v2 source-label artefact described in the truth list, not
  invented data. TxLens 9002 2/12 (t23 + t24 only — it answered
  `not_found` for all 10 mined txs, as on the frozen set; field 2/47).
  Refresh 28 Nov 2026: Truvian re-run on the same expansion set
  (run-20261128T210333Z-e9ba6b, escrow, $0.12) scores 12/12 (field
  47/47) — both the missing-status defect and the t23/t24 source-label
  artefact are fixed provider-side; shown beside the 9 Nov 2/12, not
  replacing it.
  Verity 9001 and INTERLOCK 9007 served 0 (unservable). ChainWire
  7317307 / 7307 passed the t13 probe only. Providers diverge on ≥3
  traps (TxLens vs Truvian: 4; ChainWire vs Truvian: 11; ChainWire vs
  TxLens: 9), so
  the expansion set separates providers where the frozen set only
  suggested a gap. Combined 24-trap numbers (Truvian 6/24, TxLens
  4/24 — as of 9 Nov, before the 28 Nov refresh) are NOT one uniform measure — the two sets use different
  semantics — and are never presented as such. Expansion task spend
  $0.42 (cap $0.50); wallet 29.26 → 28.84 test USDC, then the $0.36 clean
  re-run took it to 28.48. All 36 served
  expansion receipts verified on-chain. The expansion pairs were uploaded
  to Anjoman 9 Nov 17:09 (browser), 12 stored / 0 already there / 0 refused;
  Admitted ·12 new (signed-in dashboard re-check DONE 13 Nov: all 12 expansion pairs eligible, Eligible ·25 total).
- **Observed result — hidden holdout (28 Nov 2026, the memorisation check):**
  6 traps no provider had seen, one per category, scored under v2
  (native-value semantics). ChainWire 1707307 4/6 (field 22/24 — fails h01
  and h04, both on `value`: a large-value plain transfer and a reverted
  tx with non-zero value). Truvian 8453 5/6 (field 23/24 — fails only h01
  on `value`). TxLens 9002 1/6 (field 1/24 — passes only the unknown trap;
  answers `not_found` for every mined trap, exactly as on the public sets).
  **No provider shows the memorisation signature (high public, low
  holdout):** TxLens is identical on both (1/6 vs 2/12), ChainWire is lower
  on the holdout, and Truvian is much higher — the direction rules
  memorisation out. The likeliest reading is that Truvian improved since
  the 9 Nov public run (it now returns `status`, the field that dominated
  its public failures), so its public 2/12 is stale, and that ChainWire's
  value reporting is weaker on harder value cases. Small sample (n=6 per
  provider) — treat the magnitudes with care, but the direction is clear.
  Paid via Telegraph escrow ($0.18; ledger $0.48 → $0.30, verified), after
  the first holdout attempt the same morning failed all 18 calls at
  payment on the changed 402 challenge. Escrow settles in epoch ledger
  roots, not per-call on-chain txs — cite the ledger drop for these rows,
  not on-chain verification. **h01 note:** ChainWire and Truvian returned
  byte-identical answers on h01 and both failed `value` by 5 wei —
  consistent with float64 rounding in the providers' value_eth → wei
  conversion, NOT a ground-truth error (the expected value is
  Decimal-exact). The strict scorer correctly fails both; the shared
  5-wei miss strengthens the finding of a common upstream value-rounding
  weakness rather than weakening the holdout. No score changed, nothing
  re-frozen.
- **Honest limits (repeat on the submission surface):** [No independent
  adoption is claimed. All usage to date is testnet evaluation by the
  author during the event window. Testnet use is not adoption. No user,
  retention, accuracy, or time-saved figure is claimed.]
- **Mainnet readiness:** TrapTest uses the same Direct Ask flow on mainnet as
  on testnet — the Engine and contract addresses are parameters, not
  hardcoded testnet values, and there are no testnet-only shortcuts in the
  scoring path (the same strict scorer, frozen trap discipline, and
  receipt verification apply). Moving to mainnet changes only the funding
  (real USDC instead of self-minted test USDC) and the trap set (mainnet
  transactions with ground truth checked against public chain data); no code
  change to the buy–score–rank loop is needed. No mainnet run has been made
  and none is claimed.
- **How to try:** repo https://github.com/OlsOls4/traptest (PUBLIC,
  main branch, 28 Nov 2026). Reviewer replay: dry-run first with
  `python3 -m traptest.run --traps traps-frozen-2026-11-06.json
  --providers 9002,8453 --out results-live/replay-<date>.json --dry-run`,
  then the same command without `--dry-run`; or the historical scripts
  `python3 scripts/full_run.py --out results-live/full-replay.json` and
  `python3 scripts/mini_run.py --out results-live/mini-replay.json`
  (frozen trap set, own burner funded as in `docs/how-to-run.md` §1 —
  both scripts require `--out` pointing at a NEW file and refuse the
  frozen 6 Nov results file); or inspect the evidence without spending
  — `docs/leaderboard/` renders the corrected `results.json`, and every
  served row carries its `cost_usd`, `signal_hash`, and Telegraph
  receipt.

## 4. Submission contents checklist (H2 website)

- [x] Project details (TrapTest, Evaluator-led; submit evaluation material at
  anjoman.ai/dashboard/eval — verified route, 8 Nov Discord findings: no
  sign-in on the hackathon website, sign in on anjoman.ai; no GitHub bounty
  issue exists for this intent, so nothing to /claim; final submission form
  IS live on Anjoman at anjoman.ai/dashboard/submit — generic entry details
  saved 28 Nov 21:11, no Evaluators section, nothing submitted under a
  track rubric)
  — **SAVED 28 Nov 21:11 (TrapTest, ollymcbride4@gmail.com, OlsOls4;
  showcase permissions ticked, buyer introductions unchecked).**
- [x] Demo video, 2–5 min: hook → one live judge path (input → competing
  answers → pass/fail with receipts → re-rank) → failure case on screen
  → how to reproduce. No mock footage presented as live. **DONE:
  v3.2, 3:08, PUBLIC at https://youtu.be/5o46sCyNeqo (Paloma, natural
  speed 100; summary comment pinned 13 Nov 23:20). v2 (2:42) and v3/v3.1
  superseded, still live.**
- [x] How-to-run (`docs/how-to-run.md`, final version with the live
  command filled in) — **DONE 6 Nov.**
- [x] Evidence: live `results.json` + receipts/requests/accounting
  (cost per call, signal hashes, Telegraph receipts) — event-period only.
  **DONE 6 Nov: 60 rows, 24 receipts verified on-chain, escrow accounting
  included. Corrected re-score 8 Nov: Truvian 4/12 (strict 3/12), TxLens
  2/12 — see `results-live/results-corrected-2026-11-08.json`.**
- [x] Short public summary (§2, frozen wording) — **DONE (unchanged
  from draft; it was already accurate).**
- [x] Showcase permission + commercial summary (§3) — **DONE 6 Nov,
  real numbers only.**
- [ ] Disclosure: prep scaffold reused (own code, written before 1 Nov);
  major open-source reuse, if any, disclosed with licences — **to
  confirm at submission (no third-party code beyond stdlib + the
  Telegraph Engine API; state that).**

### Disclosures (28 Nov 2026 — state plainly on the submission)

- **Escrow implementation source.** The escrow payment path used for the
  28 Nov holdout and Truvian refresh runs was built from Telegraph's
  official MCP server, `telegraphprotocol/telegraph-mcp`
  (`src/pay.ts`, `src/chain.ts`, `src/config.ts`) — Telegraph's own
  published escrow/ledger client code, not a third-party payment
  library. Escrow settles in epoch ledger roots, not per-call on-chain
  txs; settlement is cited via the ledger drop ($0.48 → $0.30 holdout,
  → $0.18 refresh), never as on-chain verification.
- **Superseded Anjoman pairs (t04/t06/t10).** The corrected t04/t06/t10
  preference pairs re-uploaded to Anjoman 8 Nov 11:38 did NOT take — the
  corrected rows went to a superseded-duplicates bucket and the original
  weaker pairs remain in effect in the pool (superseded ·3; no replace
  control on the eval page). The pool therefore holds the weaker
  originals, not the corrections; the staged Anjoman pair fixes listed
  in the README are unapplied, and asking the organisers is the only
  route if replacement matters. The leaderboard scores are unaffected —
  scoring reads the frozen trap files, not the pool rows.
- **Provider improvement (activation evidence).** Truvian fixed both
  defects TrapTest flagged (missing `status`; the t23/t24 source label
  in `from`) and the 28 Nov re-run scores 12/12 on the expansion set
  (47/47 fields) beside the 9 Nov 2/12. An independent developer acted
  on the work, verifiably, with a dated before/after — see
  `docs/provider-fix-guides/truvian.md` (offer fulfilled 28 Nov) and the
  leaderboard "Latest measurement" table.

## 5. Submission-check steps (hackathon_submission_check skill)

1. **Freeze the truth list** (§1) before the final polish round; derive
   each entry from its own source.
2. **Sweep every surface** — repo docs, leaderboard page, video script,
   submission description, README — for every superseded version label,
   test count, cost figure, and provider name. Update each hit to the
   truth list or remove the stale file. In particular: no mock provider
   id, mock hash, mock pass rate, or mock cost may survive on any
   submitted surface; the red MOCK banner must be gone from the live
   page only because it is fed by live data, not because it was deleted
   while still showing mock data.
3. **Verify the live page** in the live browser: submission status,
   video, description lines, and evidence links against the truth list.
   Treat a cached text fetch as unproven if it contradicts a live
   check — reopen the live page to settle it.
4. **Batch the final save:** one description save, one artifact/repo
   update, one verification of the live result. Apply a late change
   only if it fixes a dangerous contradiction.
5. **Stop risky saves with time buffer** before 3 Dec 23:59 UTC — do
   not swap artifacts or repaste descriptions in the final minutes.
6. **Report the verified live state** after the final save (status,
   video version/length, evidence links) so the next check starts from
   a confirmed state.

## 6. Gaps for the live demo (28 Nov 2026 status)

- [ ] Day-1 gates: prize-payment terms (UK) — **STILL UNPUBLISHED, state
  plainly** (re-checked 28 Nov: the official rules page still contains
  only the generic pointer to the prize-payment terms, with no linked
  terms text); free testnet USDC/gas — **RESOLVED (open mint + PoW
  faucet)**; competing supply re-confirmed live — **DONE (24 miners,
  5 attempted, 2 served)**; Evaluator submission route —
  **VERIFIED 8 Nov (Discord): no sign-in on the hackathon website, sign in
  on anjoman.ai, eval material at anjoman.ai/dashboard/eval, no GitHub
  bounty issue for this intent so nothing to /claim; final submission form
  IS live on Anjoman (`/dashboard/submit`, found 28 Nov evening; no
  Evaluators section) — generic entry details saved 28 Nov 21:11**.
- [x] Live purchase loop implemented and run against testnet in-window
  (6 Nov 2026).
- [x] Fixed trap set committed before scoring, ground truth checked
  against public chain data (frozen 13:59:42 UTC, 6 Nov).
- [x] Live `results.json` with real receipts, replacing the mock file —
  and the mock file removed from every submitted surface.
- [x] Demo video recorded from the live run (v1, 2:36), with the failure
  case visible on screen — v2 (2026-11-08) DONE, supersedes v1.
- [x] Repo public (https://github.com/OlsOls4/traptest, main branch,
  28 Nov 2026) with the final how-to-run — and the
  submission verified live after saving.

## 7. Second intent — ONCHAIN_METRIC_VERIFY_GENERAL (28 Nov 2026)

Loop 2 built TrapTest's second intent end-to-end (workspace only, NOT
pushed — the coordinator pushes once at the end of the loop).

- **Intent schema (live catalogue, schema_version 4).** Params:
  `address` (string, required), `block` (integer, required),
  `chain` (enum, default `ethereum`; allowed ethereum / polygon /
  arbitrum), `metric` (enum, default `balance`; allowed balance /
  tx_count). Response: `balance_gwei` (number, Gwei, scored,
  6 decimals) + off-chain echoes `address` / `block` / `chain` and
  `tx_count` (integer, nonce). The intent measures one address's
  native-coin balance or tx count at a stated block. Token balances,
  total supply, allowance and holder counts are NOT in scope. Chain
  `base-sepolia` is rejected by the engine (HTTP 400 invalid_params,
  probed free 28 Nov) — the queried chain is Ethereum mainnet at a
  pinned block; payment stays testnet USDC on Sepolia.
- **Trap set (12, frozen).** `traps-metric-frozen-2026-11-29.json`,
  freeze 2026-11-28T22:16:00Z, sha256
  `f01d76d26b279eb654664839a5f069c1fe475bf495b6d7e570271b0479f2022f`.
  8 balance + 4 tx_count traps at pinned Ethereum mainnet block
  26516566 (hash
  `0x298f10a7003338144952478cf0c1140754be4eb39b567df78d8eb48e59db0b38`),
  ground truth from two independent public RPCs
  (ethereum.publicnode.com, eth.drpc.org) with exact agreement on
  every value and the block hash. Includes the absent-metric traps
  m04/m11 (fresh random address, expected 0) and a zero-balance
  contract trap (m02, USDC). No reverted-transaction analogue exists
  for this intent (it reads state, not transactions). NEVER edit after
  freezing.
- **Scoring (v1-metric, `traptest/metric.py` — additive, the TX_LOOKUP
  scorer is untouched).** Scored fields address / block / chain /
  value; balance passes within 1000 wei (1e-6 Gwei, the response
  schema's 6-decimal precision); tx_count must match exactly; a
  missing field fails. Tests: `tests/test_metric.py` (29 tests); full
  suite 235 passed.
- **Live run (28 Nov 2026, escrow, cap $0.50).**
  `results-live/metric-run-2026-11-29.json` (runs
  `run-20261128T222059Z-4f4552` + `run-20261128T222459Z-9a6169`):
  TxLens (9002) served 12/12, **0/12 passed**, field accuracy 24/48
  (address 12/12, block 12/12, chain 0/12, value 0/12). ZK
  Authenticated Ethereum Account Metrics (732261) served 0/12 — miner
  HTTP 400 invalid_params on every ask, $0. ETH Balance At Block
  (71021) served 0/12 — engine HTTP 503 no_compatible_miner on every
  ask, $0. Both are unservable (no pass rate), not 0%. LiveCert (4433)
  ran the same 12 frozen traps the same evening (Loop 4, run
  `run-20261128T233626Z-616997`, `results-live/metric-livecert-2026-11-28.json`,
  escrow, cap $0.15): served 12/12, **0/12 passed**, field accuracy
  3/48 (address 0/12, block 0/12, chain 0/12, value 3/12) — the
  second serving metric provider, found by a free catalogue check
  (46 miners; LiveCert's `compatibility_reason` is 'mapped in code to
  /onchain-metric', and it had served 12/12 on the TX_LOOKUP intent
  hours earlier).
- **The TxLens finding.** It reads the right address at the right
  block, but returns `chain: "eth"` (shorthand, not the enum value
  `"ethereum"`) and, in `balance_gwei`, the ETH value instead of Gwei
  on all 6 nonzero balances — uniformly 10⁹ too small — and the raw
  wei value on m09 (10⁹ too large); zero balances come back
  `balance_gwei: null` instead of 0; every tx_count trap returns the
  balance with `tx_count: null`. The digits are right, the scale is
  wrong and inconsistent — a buyer using `balance_gwei` as Gwei would
  understate every balance by a factor of 10⁹ (m09 overstates by 10⁹).
- **The LiveCert finding.** Every answer carries only
  `balance_gwei` — address, block, chain and `tx_count` are all null,
  so it never echoes the requested address, block or chain, and the
  nonce metric is never served (every tx_count trap comes back with a
  balance instead). Its units are right where TxLens's are wrong:
  `balance_gwei` is genuinely Gwei, so m01 passes within the 1000-wei
  tolerance (710 wei off) and the two zero balances (m02, m04) pass;
  the other nonzero balances fail on float64 precision (e.g. m03 off
  by 472,419 wei). Field accuracy 3/48 vs TxLens's 24/48: the two
  serving providers fail in opposite directions — TxLens echoes the
  request and mis-scales the value; LiveCert scales the value and
  echoes nothing.
- **Spend.** $0.36 billed in total (TxLens $0.24 across two runs + LiveCert $0.12),
  cap $0.50 per run. TxLens repeat 29 Nov 00:02 UTC (run-20261129T000237Z-260a88,
  escrow, $0.12, file `results-live/metric-repeat-txlens-2026-11-29.json`): 12/12 served,
  0/12, field accuracy 24/48 — identical to the first TxLens run (address 12/12,
  block 12/12, chain 0/12, value 0/12); the scale defect is NOT fixed. Ledger
  $0.31 → $0.19, `receipt_verified_ledger` True; no top-up needed. Escrow ledger $0.68 → $0.56 for the first file
  (drop $0.12 == billed, file-level `receipt_verified_ledger` True
  for run 1; 12/12 served rows `receipt_present`, payment_mode
  escrow) and $0.43 → $0.31 for the LiveCert run (drop $0.12 ==
  billed, `receipt_verified_ledger` True; no top-up needed). A $0.50 test-USDC top-up
  was needed first: another agent's unbilled charges had drawn
  available to $0.18, and the runner refused the run cleanly
  pre-flight at $0.19 (approve + depositUSDC, Sepolia txs
  `0x18fbc76…` / `0x0e2a3de…`; first approve attempt reverted on
  out-of-gas — the mock token's approve costs ~129k gas).
  Definition: `escrow_ledger_unbilled_usdc` is the ledger's own unbilled field — ledger available = balance − unbilled. It is a live ledger value that changes across epochs/runs (it includes other agents' charges), which is why different run files record different values.
  Runner re-emit: the run file was written by the pre-fix runner,
  whose top level described the second (`--append`) run only. It was
  re-emitted 28 Nov 2026 (Loop 3, `scripts/reemit_metric_run.py`,
  no provider call re-run, rows byte-identical) with a `runs` list —
  run 1 ledger $0.68 → $0.56, run 2 $0.56 → $0.56 — and the top level
  re-derived from it, so `total_cost_usd` 0.12, ledger drop 0.12 and
  all three providers now agree in the file itself.
- **Published (workspace only).** Leaderboard "Second intent" section
  (`docs/leaderboard/index.html` + `docs/leaderboard/results-metric.json`,
  built by `scripts/build_metric_results.py` +
  `scripts/build_leaderboard_static.py`); Anjoman preference pairs
  staged at `anjoman-material/preference-pairs-metric.jsonl` (12 pairs,
  chosen = frozen ground truth, rejected = real TxLens wrong answers) —
  uploaded to Anjoman 28 Nov 23:10 ("12 stored, 0 already there, 0 refused";
  pool 756 → 768 rows; Eligible 25 → 37 pending the next epoch rollover).
  Pool reconciliation (public API, endpoint
  `https://anjoman.ai/api/evalpool/status?intent_id=<INTENT>` — no auth;
  fetched 29 Nov 00:02 UTC, re-fetched and saved verbatim 29 Nov 00:15:20 UTC,
  re-fetched again 29 Nov 00:33 UTC in Loop 7 and saved in the same files
  `results-live/pool-snapshot-metric-2026-11-29.json` and
  `results-live/pool-snapshot-tx-lookup-2026-11-29.json` (verbatim API response inside a
  fetched_utc/source wrapper)): the 756 → 768
  figure is the ONCHAIN_METRIC_VERIFY_GENERAL pool total — the API returned
  768 total (510 eligible + 256 quarantine + 2 rejected) at that snapshot, 8 submitters, snapshot
  published 28 Nov 23:16:42 UTC (epoch 76, current epoch 76), i.e. the snapshot
  published 6 minutes after the upload, +12 rows exactly. The Loop 7 re-fetch
  returns the IDENTICAL snapshot (same corpus_version ee340b96…, same
  published_at, eligible still 510, current epoch still 76) — the epoch
  snapshot rollover has NOT happened yet, ~85 minutes after the upload. The live
  counts have since moved by one row: a metric truth source was uploaded 29 Nov
  00:29 ('Sent. 1 stored, 0 already there, 0 refused'; truth-source-metric.yaml,
  dRPC mainnet RPC, 12/12 frozen values verified) and now shows as admitted: 1,
  pool total 768 → 769. The dashboard lists the 12 metric pairs as Eligible and
  the truth source as Admitted; the API's active snapshot is unchanged, so the
  truth-source quorum (2 of 3 distinct submitters; 2 submitters now waiting for
  the next freeze) is still pending the next snapshot freeze. The ONCHAIN_TX_LOOKUP_GENERAL
  pool is a separate pool and is unchanged: the same fetch returns 934 eligible,
  1,075 total (934 + 134 quarantine + 3 rejected + 4 superseded), 9 submitters,
  snapshot still the 25 Nov 17:24:21 UTC one (corpus d6c868b4…, activation epoch 56).
  The "Eligible 25 → 37" count is TrapTest's own eligible rows across intents
  (13 + 12 + 12) and is NOT broken out by the public pool API, so it stays
  reported here, pending rollover confirmation — not API-confirmed.
  Loop 8 re-fetch 30 Nov ~20:52 UTC (responses saved in
  `results-live/pool-snapshot-tx-lookup-2026-11-30.json` and
  `results-live/pool-snapshot-metric-2026-11-30.json`): BOTH rollovers have
  now landed. TX_LOOKUP: snapshot published 29 Nov 21:44:08 UTC (corpus
  841dc357…, activation epoch 82, current epoch 89) — 936 eligible, 1,076
  total (936 + 133 quarantine + 3 rejected + 4 superseded), 10 submitters.
  METRIC: snapshot published 29 Nov 02:16:42 UTC (corpus 10cb91b9…,
  activation epoch 77) — 512 eligible, 769 total (512 + 255 + 2),
  truth-source quorum MET (active 4 sources, 3 submitters, min 3). The
  "Eligible 25 → 37" per-row status remains dashboard-reported, not
  API-confirmed.
  Closed 29 Nov 00:29 (after the Loop 7 freeze): the metric truth source
  (mainnet-RPC ground truth at the pinned block) was uploaded and admitted
  (see above) — no longer an unmade contribution. Still open: its quorum
  effect waits on the next snapshot freeze (active snapshot still 2 of 3
  eligible truth-source submitters, 2 waiting) — CLOSED 30 Nov (Loop 8
  re-fetch): quorum met in the epoch 77 snapshot (3 of 3 submitters,
  4 sources).
- **Honest limits.** n=12 traps, four invocations, three serving provider-runs (TxLens ×2, LiveCert ×1), TWO serving providers. The
  chain fails are a shorthand, not a wrong chain; the value fails are
  a unit/scale defect, not wrong digits. No provider has passed a
  metric trap yet. The catalogue lists 46 miners for this intent, but
  the engine's request builder cannot send the address/block params to
  most of them — TxLens and LiveCert served; the ZK family (73199,
  732241, 73206, 732271) carries the same `compatibility_reason` class
  as the already-failed 732261 and was not run.

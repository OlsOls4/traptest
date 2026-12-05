# TrapTest — live build (6 Nov 2026, corrected re-score 8 Nov 2026; holdout + Truvian refresh 28 Nov 2026; ChainWire frozen 9/12, 30 Nov 2026; ChainWire Verified Read 7310731 frozen 4/12 (6/12 served), 1 Dec 2026; ChainWire Canonical 7377343 frozen 9/12 (12/12 served), 1 Dec 2026; PREFLIGHT frozen 10/12 (12/12 served), VeriReceipt frozen 9/12 (10/12 served), Plumb frozen 4/12 (5/12 served), Sentinel frozen 2/12 (12/12 served), Paydate frozen 0/12 (12/12 served), ReferenceForge frozen 6/12 (8/12 served), VulnRank frozen 2/12 (12/12 served), ChainSight frozen 0/5 attempted (5/12 served), 5 Dec 2026)

**In 60 seconds:** TrapTest is a lie-detector for Telegraph's intelligence
market. It buys fixed trap transaction queries — queries whose correct answer
is known in advance — from competing providers on testnet, scores each answer
pass/fail against the truth, and publishes the result as a live leaderboard.
A provider that returns a stale or wrong answer is shown failing, with its
receipt, so builders choosing a provider can see whose answers can be
trusted — not just who is ranked first.

**Results:**
- Expansion set (9 Nov 2026, t13–t24, scoring v2): ChainWire 1707307 — 11/12 (field accuracy 46/47).
- Frozen set (6 Nov 2026, corrected re-score 8 Nov): Truvian 8453 — 4/12 (control re-run 28 Nov: 10/12, field 45/47 — see leaderboard), TxLens 9002 — 2/12.
- **Frozen set — ChainWire (30 Nov 2026): 9/12 (field accuracy 44/47)** — first full frozen-set run after the 28 Nov zk-chainproof rate limit cleared (run-20261130T204007Z-9791f7, escrow, $0.12); 12/12 served, 12/12 receipts present; fails only t03/t04/t08 on value. Shown beside the 28 Nov 1/12-served history, not replacing it.
- **Truvian refresh (28 Nov 2026, same expansion set): 12/12 (field accuracy 47/47)** — both defects fixed provider-side; shown beside the 9 Nov 2/12, not replacing it (run-20261128T210333Z-e9ba6b, escrow, $0.12).
- **Second intent — ONCHAIN_METRIC_VERIFY_GENERAL (28 Nov 2026, 12 frozen traps, SHA-256 `f01d76d2…`): TxLens 12/12 served but 0/12 passed (field accuracy 24/48)** — ground truth from two Ethereum mainnet public RPCs at pinned block 26516566; reads only, zero real money (mainnet reads, testnet escrow payment $0.12). TxLens returns `chain: "eth"` shorthand, balance values uniformly 10⁹ too small (m09 raw wei, 10⁹ too large), zero balances as null, and never serves `tx_count`; ZK 732261 and ETH Balance At Block 71021 served 0/12. LiveCert (4433) ran the same 12 traps the same evening (Loop 4, run-20261128T233626Z-616997, escrow, $0.12): 12/12 served, 0/12, field accuracy 3/48 — only `balance_gwei` ever populated, correct Gwei units but address/block/chain/`tx_count` all null. TxLens metric REPEAT 29 Nov 00:02 UTC (Loop 5, run-20261129T000237Z-260a88, escrow, $0.12): 12/12 served, 0/12 again, field accuracy 24/48 — identical to the first run, scale defect NOT fixed. A first measurement, not a ranking — four invocations, three serving provider-runs (TxLens ×2, LiveCert ×1), two serving providers, no provider has passed a metric trap yet (see `results-live/metric-run-2026-11-29.json` + `results-live/metric-livecert-2026-11-28.json` + `results-live/metric-repeat-txlens-2026-11-29.json`, submission pack §7, leaderboard Second intent section).
- **Hidden holdout (28 Nov 2026, h01–h06, six traps no provider had seen): ChainWire 4/6, Truvian 5/6, TxLens 1/6 — no memorisation signal** (run-20261128T102045Z-2ea097, escrow, $0.18). Four measures now (frozen + expansion + holdout + metric), never combined.
- **Frozen set — PREFLIGHT (5 Dec 2026, Loop 12): 10/12 (field accuracy 45/47)** — ties Truvian as the best frozen score; passes t01, t02, t05, t06, t07, t08, t09, t10, t11, t12; fails only t03/t04 on value (the known unwinnable token traps). 12/12 served, 12/12 receipts present (run-20261205T082813Z-98b13a, escrow, $0.12). First full frozen run for a provider Loop 10 had excluded on description grounds — the catalogue's miner IDs rotated wholesale between 1 and 5 Dec (same 33 slugs, all new IDs), and the re-probe under the new IDs found it serving. Shown beside all older scores, not replacing them.
- **Frozen set — VeriReceipt (5 Dec 2026, Loop 12): 9/12 (field accuracy 36/37 on the 10 served traps)** — passes t02, t05, t06, t07, t08, t09, t10, t11, t12; t01/t03 unserved on a deterministic quorum-disagreement 500 (same error in probe and full run, $0.00); t04 fails on value (token trap). 10/12 served (run-20261205T083007Z-fbe078, escrow, $0.10).
- **Frozen set — Plumb (5 Dec 2026, Loop 12): 4/12 (field accuracy 21/22 on the 5 served traps)** — passes t02, t05, t06, t07; t01/t03 unserved on sources-disagree 500 ($0.00); t04 fails on value; t08–t12 hit the engine-wide 402 wall (see below), $0.00. 5/12 served (run-20261205T083209Z-ee48ab, escrow, $0.05).
- **Engine 402 wall (5 Dec 2026, Loop 12, ~08:32–08:44 UTC):** after $0.35 of charges in the loop, the engine 402'd every further escrow ask — including a re-probe of PREFLIGHT, which had served 12/12 minutes earlier. ReferenceForge 6170, VulnRank 6161 and ChainSight 6204 full runs all read 0/12 served at $0.00 — engine refusals, NOT miner scores (all three served their t01/t07 probes); those $0.00 files are preserved in results-live/ as refusal evidence. The wall cleared ~08:44 UTC: a Sentinel re-probe (run-20261205T084439Z-0ae799, $0.01, t01 answered not_found) served, and all five full runs below then ran. Ledger at wall: available $0.50, unbilled $0.35, epoch 121 (cutoff 08:16:36 UTC passed ~16 min before onset); mechanism unevidenced, stated as observed, not attributed.
- **Frozen set — Sentinel (5 Dec 2026, Loop 12): 2/12 (field accuracy 2/47)** — passes only t11/t12 (the unknown traps); answers `not_found` to every mined transaction t01–t10. 12/12 served (run-20261205T084503Z-5a80ef, escrow, $0.12). Probe run-20261205T082419Z-cf80e8, $0.01, t01 answered not_found.
- **Frozen set — Paydate (5 Dec 2026, Loop 12): 0/12 (field accuracy 0/47)** — answers `unverified` to all 12 traps, including the unknown traps t11/t12. 12/12 served (run-20261205T084637Z-1b9581, escrow, $0.12). Probe run-20261205T082450Z-c01c98, $0.01, t01 answered unverified.
- **Frozen set — ReferenceForge (5 Dec 2026, Loop 12): 6/12 (field accuracy 27/29 on the 8 served traps)** — passes t02, t07, t09, t10, t11, t12; t04/t08 fail on value only (token trap / reverted-value 0, all other fields correct); t01/t03/t05/t06 unserved on upstream 500s ($0.00). 8/12 served (run-20261205T084732Z-5ffa4f, escrow, $0.08). Probe run-20261205T082324Z-f50e08, $0.01 — t01 same upstream 422, t07 passed.
- **Frozen set — VulnRank (5 Dec 2026, Loop 12): 2/12 (field accuracy 2/47)** — passes only t11/t12 (the unknown traps); answers `not_found` to every mined transaction t01–t10. 12/12 served (run-20261205T084906Z-819410, escrow, $0.12). Probe run-20261205T082235Z-c9025b, $0.01, t01 answered not_found.
- **Frozen set — ChainSight (5 Dec 2026, Loop 12): 0/5 attempted (field accuracy 0/24 on the 5 served traps)** — t01–t05 charged and all failed (0 fields correct); t06–t12 unattempted — the escrow reached $0.00 after the fifth charged trap, so the run stopped at the $0.05 cap (run-20261205T085128Z-121f53, escrow, $0.05). A cap-limited partial run, stated as such, not a 0/12. Probe run-20261205T082343Z-ea8f87, $0.01, t01 answered not_found.
- Leaderboard: `docs/leaderboard/` (live at https://olsols4.github.io/traptest/docs/leaderboard/) · Demo video v3.2: https://youtu.be/5o46sCyNeqo (3:08; v3.1 at https://youtu.be/z7mHzCqG1JQ, v3 at https://youtu.be/XB9LljuT9Ck, v2 at https://youtu.be/993JOD3JRXs). Staleness note: v3.2 was cut 13 Nov 2026, before the 28 Nov refresh — the Truvian 2/12 expansion figure it shows is stale; current is 12/12. Current numbers are on the leaderboard, not in the video.

**Next step:**
- Open the leaderboard (`docs/leaderboard/`, or the live link above) and check all four ranked tables and all four verdicts — plus the "Latest measurement (5 Dec 2026)" table at the top, which is the current ranking.
- Verify in 60 seconds with no spend: the checks in `docs/how-to-run.md` §2 (235 tests + the static leaderboard page).
- One-command replay (tests + live miners + dry-run; spends and writes nothing): `./scripts/replay.sh` — or the dry-run directly: `.venv/bin/python -m traptest.run --traps traps-frozen-2026-11-09.json --providers 9002,8453 --key .burner3.key --out results-live/replay-<date>.json --dry-run --payment escrow`

**New in the repo (28 Nov 2026):**
- Hidden holdout — 6 traps (h01–h06, frozen 9 Nov, SHA-256 `639ae5cd…`), run 28 Nov 10:20 (run-20261128T102045Z-2ea097, escrow, $0.18): ChainWire 4/6, Truvian 5/6, TxLens 1/6. No memorisation signal — Truvian is higher on unseen traps than on the public set, ChainWire lower, TxLens identical. A first run the same morning failed all 18 calls at payment (the engine's 402 now lists Base Sepolia Circle USDC first); the escrow route is the working payment path. Holdout trap hashes stay private (goal hidden files only).
- Truvian refresh — the provider fixed both defects TrapTest flagged (missing `status`; the t23/t24 source label in `from`) and the 28 Nov re-run scores 12/12 on the expansion set (field 47/47, run-20261128T210333Z-e9ba6b, escrow, $0.12), beside the 9 Nov 2/12. That is an independent developer acting on the work, verifiably, with a dated before/after — the activation evidence the entry's growth case rests on.
- Final submission form is LIVE on Anjoman (`/dashboard/submit`, found 28 Nov evening; no Evaluators section). Generic entry details saved 28 Nov 21:11 (TrapTest, ollymcbride4@gmail.com, OlsOls4; showcase permissions ticked, buyer introductions unchecked). Nothing has been submitted under a track rubric.
- Repo public, main branch (28 Nov; ChainWire frozen 9/12 added 30 Nov). Burner wallet 25.98 test USDC (5 Dec, after the $0.50 Loop 12 escrow top-up took it 26.48 → 25.98); Telegraph escrow available $0.00 (ledger $0.48 → $0.30 holdout → $0.18 refresh → $0.17 smoke → $0.67 top-up → $0.50 after the partial control run → $0.49 smoke → $0.18 after completion, $0.31 billed → $0.68 top-up → $0.56 metric → $0.55 after ChainWire’s blocked frozen attempt, $0.01 billed → $0.43 after LiveCert’s frozen probe, $0.12 billed → $0.43 after ChainWire’s frozen retry2, $0.00 billed → $0.31 after LiveCert’s metric run, $0.12 billed → $0.19 after the TxLens metric repeat (29 Nov 00:02 UTC, run-20261129T000237Z-260a88), $0.12 billed → $0.18 after ChainWire probe, $0.01 billed → $0.06 after ChainWire frozen run, $0.12 billed → $0.56 after a $0.50 Loop 10 top-up (1 Dec, approve tx 0x78e7f7af… + depositUSDC(500000) tx 0xfdad8415…) → $0.50 after ChainWire 7310731 frozen run (1 Dec 13:10 UTC, run-20261201T131038Z-cea973), $0.06 billed; 7377307 frozen run 0/12 served, $0.00; 7310731 t07–t12 completion (escrow + x402) 0/6 served, $0.00; → $0.49 after 7377343 probe (1 Dec, run-20261201T163612Z-dfafb2), $0.01 billed → $0.37 after 7377343 frozen run (1 Dec 16:36 UTC, run-20261201T163638Z-d1efd9), $0.12 billed → $0.36 after VeriReceipt 774921 t01 probe (1 Dec 16:46 UTC, run-20261201T164618Z-d30da1), $0.01 billed → $0.35 after Plumb 7310060 t01 probe (1 Dec 16:46 UTC, run-20261201T164640Z-16fc25), $0.01 billed; → $0.34 after VeriReceipt 6220 probe (5 Dec 08:21 UTC, run-20261205T082115Z-42858b), $0.01 billed → $0.33 after Plumb 6186 probe (5 Dec 08:21 UTC, run-20261205T082148Z-05ec7d), $0.01 billed → $0.33 after VulnFeed 5336 probe (5 Dec 08:22 UTC, run-20261205T082218Z-e462f8), $0.00 (402 $0.10 exceeds the $0.05 per-call ceiling) → $0.32 after VulnRank 6161 probe (5 Dec 08:22 UTC, run-20261205T082235Z-c9025b), $0.01 billed → $0.31 after ReferenceForge 6170 probe (5 Dec 08:23 UTC, run-20261205T082324Z-f50e08), $0.01 billed → $0.30 after ChainSight 6204 probe (5 Dec 08:23 UTC, run-20261205T082343Z-ea8f87), $0.01 billed → $0.29 after Sentinel 6229 probe (5 Dec 08:24 UTC, run-20261205T082419Z-cf80e8), $0.01 billed → $0.28 after PREFLIGHT 6255 probe (5 Dec 08:24 UTC, run-20261205T082434Z-33770b), $0.01 billed → $0.27 after Paydate 6301 probe (5 Dec 08:24 UTC, run-20261205T082450Z-c01c98), $0.01 billed → $0.27 after Praman 6314 probe (5 Dec 08:25 UTC, run-20261205T082502Z-00a024), $0.00 (upstream 402) → $0.77 after a $0.50 Loop 12 top-up (5 Dec, approve tx 0xb52620a1… + depositUSDC(500000) tx 0x51a9c3f9…) → $0.65 after PREFLIGHT 6255 frozen run (5 Dec 08:28 UTC, run-20261205T082813Z-98b13a), $0.12 billed → $0.55 after VeriReceipt 6220 frozen run (5 Dec 08:30 UTC, run-20261205T083007Z-fbe078), $0.10 billed → $0.50 after Plumb 6186 frozen run (5 Dec 08:32 UTC, run-20261205T083209Z-ee48ab), $0.05 billed → $0.50 after ReferenceForge 6170 frozen run (5 Dec 08:33 UTC, run-20261205T083350Z-429f76), $0.00 billed (engine 402 wall) → $0.50 after VulnRank 6161 frozen run (5 Dec 08:34 UTC, run-20261205T083450Z-d080fc), $0.00 billed (engine 402 wall) → $0.50 after ChainSight 6204 frozen run (5 Dec 08:35 UTC, run-20261205T083553Z-aa49f3), $0.00 billed (engine 402 wall) → $0.50 after PREFLIGHT 6255 re-probe (5 Dec 08:37 UTC, run-20261205T083706Z-034814), $0.00 billed (engine 402 wall — wall confirmed global) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted); every drop equals that run's billed total; control COMPLETE 28 Nov — Truvian frozen 10/12, TxLens frozen 2/12, expansion confirmed exactly; ChainWire frozen 9/12 (44/47) on 30 Nov; ChainWire Verified Read 7310731 frozen 4/12 (6/12 served, field 26/28 on served traps) on 1 Dec; ChainWire Canonical Transaction Lookup 7377343 frozen 9/12 (12/12 served, field 44/47) on 1 Dec; VeriReceipt 774921 and Plumb 7310060 each served the t01 probe (1/1) on 1 Dec — full runs not run (Loop 11 follow-up) — see `results-live/control-rerun-2-2026-11-29.json` and `hidden_files/council-loops-2026-11-28/loop-2-control-completion-log.md` in the goal files). Loop 12 (5 Dec): PREFLIGHT 6255 frozen 10/12 (12/12 served, field 45/47) — ties Truvian; VeriReceipt 6220 frozen 9/12 (10/12 served, field 36/37); Plumb 6186 frozen 4/12 (5/12 served, field 21/22); ReferenceForge 6170 frozen re-run 6/12 (8/12 served, field 27/29); VulnRank 6161 frozen re-run 2/12 (12/12 served, field 2/47); ChainSight 6204 frozen re-run 0/5 attempted (5/12 served, field 0/24, cap-limited — escrow reached $0.00); Sentinel 6229 frozen run 2/12 (12/12 served, field 2/47); Paydate 6301 frozen run 0/12 (12/12 served, field 0/47). The engine 402 wall cleared ~08:44 UTC (Sentinel re-probe run-20261205T084439Z-0ae799 served) and all five full runs then ran. Burner wallet 25.98 test USDC after the $0.50 Loop 12 top-up; escrow available $0.00; Loop 12 spend $0.85 ($0.08 probes + $0.27 full runs + $0.01 wall-clearing re-probe + $0.49 post-wall runs).**

**New in the repo (30 Nov–1 Dec 2026):**
- ChainWire frozen full run — the zk-chainproof rate limit cleared and ChainWire scored **9/12 (field accuracy 44/47)** on the frozen set (run-20261130T204007Z-9791f7, escrow, $0.12), beside the 28 Nov 1/12-served history. Probe run-20261130T203934Z-ff132b re-bought t01 (passed 5/5 again, $0.01) — t02 would have been the better probe trap; t01 agrees exactly across all three buys. Total Loop 8 spend $0.13; escrow then $0.06 (30 Nov); burner wallet 26.98 test USDC unchanged (escrow only).
- ChainWire Verified Read 7310731 (1 Dec 2026, Loop 10) — new serving provider on the frozen set: **4/12 (field 26/28 on the 6 served traps)**, run-20261201T131038Z-cea973, escrow, $0.06; passes t01, t02, t05, t06; fails t03/t04 on value (the known unwinnable token traps). t07–t12 systematically unserved: engine 402 on escrow (two runs) and on x402 (one run), $0.00 — a serving finding, not a payment failure on our side. Third ChainWire variant 7377307 served 0/12 (engine 422 zk-chainproof guard, $0.00). Loop 10 escrow spend $0.06 of the $0.13 cap; escrow $0.50 at the end of Loop 10; burner 26.48 test USDC after the $0.50 top-up.
- ChainWire Canonical Transaction Lookup 7377343 (1 Dec 2026, Loop 11) — fifth serving provider on the frozen set: **9/12 (field 44/47, 12/12 served)**, run-20261201T163638Z-d1efd9, escrow, $0.12; passes t01, t02, t05, t06, t07, t09, t10, t11, t12; fails t03/t04 on value (the known unwinnable token traps) and t08 on value (a genuine miss — Truvian passes the same trap in the 28 Nov control re-run). Probe run-20261201T163612Z-dfafb2, $0.01, t01 passed. Loop 11 escrow spend on 7377343 $0.13 ($0.01 probe + $0.12 full run); escrow $0.50 → $0.37. Follow-up screens the same day (Loop 11, $0.01 t01 probes, escrow): VeriReceipt 774921 SERVED t01 (run-20261201T164618Z-d30da1) and Plumb 7310060 SERVED t01 (run-20261201T164640Z-16fc25) — two further providers served the t01 probe. No full runs were run for either: a full run would cost $0.11, taking Loop 11 to $0.26 over the $0.25 cap; both screens are recorded as probe-only serving findings. Loop 11 total spend $0.15 of the $0.25 cap; escrow now $0.35; burner 26.48 test USDC unchanged.
- Use cases: all 37 additional use cases assessed NOT viable (researchers + engineers agree); #49 recorded as conditional runner-up only. No new trap set was built.

**New in the repo (5 Dec 2026, Loop 12):**
- Miner-ID rotation — the fresh catalogue (5 Dec, `results-live/tx-catalogue-2026-12-05.json`, 33 miners) has the identical 33 slugs as 1 Dec but EVERY numeric ID changed (e.g. Truvian 8453 → 6194, TxLens 9002 → 6121, ChainWire zk-txbrief 7377343 → 5216). No new miner appeared and none left; Loop 11's "catalogue exhausted" conclusion holds at slug level, but any re-run must use the new IDs — the old IDs are the 1 Dec registry. All Loop 12 runs use new IDs.
- PREFLIGHT Infrastructure Signals 6255 (new ID; old 20260828) — **10/12 (field 45/47, 12/12 served)**, run-20261205T082813Z-98b13a, escrow, $0.12; passes t01, t02, t05, t06, t07, t08, t09, t10, t11, t12; fails only t03/t04 on value (the known unwinnable token traps). Ties Truvian as the best frozen score, and passes t08 where ChainWire 7377343 fails it. Probe run-20261205T082434Z-33770b, $0.01, t01 passed. Loop 10 had excluded PREFLIGHT on description grounds ("infrastructure signals, not tx lookup") — the probe proved that exclusion wrong. Sixth serving provider on the frozen set.
- VeriReceipt Deterministic Oracle 6220 (old 774921) — **9/12 (field 36/37 on the 10 served traps)**, run-20261205T083007Z-fbe078, escrow, $0.10; passes t02, t05, t06, t07, t08, t09, t10, t11, t12; t01/t03 unserved on a deterministic quorum-disagreement 500 (same error in the probe and the full run, $0.00); t04 fails on value. Probe run-20261205T082115Z-42858b, $0.01 — t01 failed the same way, t07 passed. Seventh serving provider; closes the Loop 11 follow-up (full run never run for the $0.25 cap).
- Plumb On-Chain and CVE Truth 6186 (old 7310060) — **4/12 (field 21/22 on the 5 served traps)**, run-20261205T083209Z-ee48ab, escrow, $0.05; passes t02, t05, t06, t07; t01/t03 unserved on sources-disagree 500 ($0.00); t04 fails on value; t08–t12 hit the engine 402 wall ($0.00). Probe run-20261205T082148Z-05ec7d, $0.01 — t01 failed the same way, t07 passed. Eighth serving provider; also closes the Loop 11 follow-up.
- Engine 402 wall (~08:32–08:44 UTC, 5 Dec) — after $0.35 of charges in the loop, the engine 402'd every further escrow ask, including a re-probe of PREFLIGHT (run-20261205T083706Z-034814, $0.00) minutes after its 12/12 full run. ReferenceForge 6170, VulnRank 6161 and ChainSight 6204 full runs all read 0/12 served at $0.00 — engine refusals, not miner scores; the matrix guard now keeps charged rows over later refusal rows so these files cannot overwrite the probe measurements. The wall cleared ~08:44 UTC (Sentinel re-probe run-20261205T084439Z-0ae799, $0.01, served) and all five pending full runs then ran — see the five bullets below. VulnFeed 5336 refused all 3 probe traps (402 $0.10 exceeds the $0.05 per-call ceiling, $0.00) and Praman 6314 failed all 3 (upstream 402, $0.00) — neither serves. Blockscout 5727–5736 (10 list endpoints) excluded as structurally impossible (no tx_hash param), same as Loop 10. Loop 12 spend $0.85 of the $0.35 escrow cap + one authorised $0.50 top-up (approve tx 0xb52620a1… + depositUSDC(500000) tx 0x51a9c3f9…); escrow $0.35 → $0.27 (probes) → $0.77 (top-up) → $0.50 → $0.00 (post-wall runs); burner 26.48 → 25.98 test USDC.
- Sentinel: 2/12 (field accuracy 2/47) — passes only t11/t12 (the unknown traps); answers `not_found` to every mined transaction t01–t10. 12/12 served (run-20261205T084503Z-5a80ef, escrow, $0.12). Probe run-20261205T082419Z-cf80e8, $0.01, t01 answered not_found.
- Paydate: 0/12 (field accuracy 0/47) — answers `unverified` to all 12 traps, including the unknown traps t11/t12. 12/12 served (run-20261205T084637Z-1b9581, escrow, $0.12). Probe run-20261205T082450Z-c01c98, $0.01, t01 answered unverified.
- ReferenceForge: 6/12 (field accuracy 27/29 on the 8 served traps) — passes t02, t07, t09, t10, t11, t12; t04/t08 fail on value only (token trap / reverted-value 0, all other fields correct); t01/t03/t05/t06 unserved on upstream 500s ($0.00). 8/12 served (run-20261205T084732Z-5ffa4f, escrow, $0.08). Probe run-20261205T082324Z-f50e08, $0.01 — t01 same upstream 422, t07 passed.
- VulnRank: 2/12 (field accuracy 2/47) — passes only t11/t12 (the unknown traps); answers `not_found` to every mined transaction t01–t10. 12/12 served (run-20261205T084906Z-819410, escrow, $0.12). Probe run-20261205T082235Z-c9025b, $0.01, t01 answered not_found.
- ChainSight: 0/5 attempted (field accuracy 0/24 on the 5 served traps) — t01–t05 charged and all failed (0 fields correct); t06–t12 unattempted — the escrow reached $0.00 after the fifth charged trap, so the run stopped at the $0.05 cap (run-20261205T085128Z-121f53, escrow, $0.05). A cap-limited partial run, stated as such, not a 0/12. Probe run-20261205T082343Z-ea8f87, $0.01, t01 answered not_found.
- Guard fix — `scripts/check_doc_numbers.py` frozen matrix: a later uncharged (engine-refusal) row no longer overwrites an earlier charged row for the same (provider, trap); +3 tests (`tests/test_doc_numbers.py`); suite 232 → 235, guard exits 0.

**New in the repo (13 Nov 2026):**
- Starter kit — reuse the trap format on a new intent: `starter-kit/` (template + worked example; the example files are teaching examples only — never submit them to Anjoman as real material).
- How to evaluate a tx-intelligence provider: `docs/how-to-evaluate-a-provider.md` — the method, the strict scoring rules, and the escrow and x402 payment findings.
- Provider fix guides: `docs/provider-fix-guides/` — what Truvian, TxLens, ChainWire, PREFLIGHT, VeriReceipt and Plumb would need to change to improve their scores, each with a dated re-run offer.

## Build log (28 Nov 2026)

**Status: LIVE RUN COMPLETE 6 Nov 2026, corrected re-score 8 Nov 2026,
re-run 8 Nov 2026 (24 calls, $0.24, scores stable); expansion clean re-run
9 Nov 2026 (36 calls, $0.36, 36/36 receipts verified). Repo PUBLIC
(https://github.com/OlsOls4/traptest, main branch, 28 Nov 2026).
Registered 27 Oct 2026 (Olly McBride, Individual, Discord ols0817, project
TrapTest). 24 frozen traps (12 on 6 Nov + 12 expansion on 9 Nov), all
event-period (1 Nov–1 Dec 2026): frozen set 12 traps × 5 providers =
60 scored rows in `results-live/full-run-2026-11-06.json`
(`data_kind: LIVE`, strict original) and
`results-live/results-corrected-2026-11-08.json`
(`data_kind: CORRECTED_REANALYSIS`), rendered at `docs/leaderboard/`.
Corrected: Truvian 8453 — 4/12, TxLens 9002 — 2/12, LiveCert 4433 / Sigil
9010 / OnChain Intel 900 — 0/12 served (unservable). Billed $0.50 on 6–8 Nov
($0.26 on 6 Nov incl. $0.02 smoke + $0.24 re-run 8 Nov); $0.24 settled
into Telegraph escrow credit, NOT billed. Expansion 9 Nov: $0.42 task spend
+ $0.36 clean re-run. Wallet 30.00 → 28.48 test USDC (cumulative drop
$1.52: $1.25 billed + $0.27 escrow credit).
Demo video v3.2 (2026-11-13) PUBLIC at https://youtu.be/5o46sCyNeqo —
3:08 (188.1 s), 1280×720 — v3.1 re-rendered at natural speed, never slowed
(v3.1, 2026-11-13, at https://youtu.be/z7mHzCqG1JQ; v3 at
https://youtu.be/XB9LljuT9Ck; v2, 2026-11-08, at https://youtu.be/993JOD3JRXs,
audio approved by the user). Anjoman evaluation
material ADMITTED 8 Nov 11:20–11:21 (12 preference pairs + 1 truth source);
rollover VERIFIED 8 Nov 17:36 — all 13 rows eligible (pool 702 rows,
5 eligible submitters at that snapshot). Expansion pairs UPLOADED 9 Nov
17:09 (browser): 12 stored, 0 already there, 0 refused; Admitted ·12 new;
pool 1,045 → 1,057 rows from 6 contributors. Live pool API snapshot
25 Nov 17:24 UTC: 934 eligible, 1,075 total, 9 submitters — re-verified 29 Nov 00:33 UTC (Loop 7), same 25 Nov snapshot still active (eligible 934, quarantine 134, rejected 3, superseded 4, total 1,075, 9 submitters; current epoch 76). Metric-intent pool (separate intent): 769 total (510 eligible, 256 quarantine, 2 rejected, 1 admitted), 8 submitters, snapshot 28 Nov 23:16:42 UTC, epoch 76, still active at the 00:33 UTC re-fetch (same corpus_version, eligible still 510 — no snapshot rollover yet). The +1 admitted is TrapTest's metric truth source, uploaded 29 Nov 00:29 ('1 stored'; dRPC mainnet RPC, 12/12 frozen values verified) — the dashboard lists the 12 metric pairs as Eligible and the truth source as Admitted; its quorum effect (2 of 3 → 3 of 3 distinct truth-source submitters) waits on the next snapshot freeze. Reconciles with the reported 756 → 768 (+12 uploaded pairs) → 769 (+1 truth source). Loop 8 re-fetch 30 Nov ~20:52 UTC: BOTH rollovers have now landed — TX_LOOKUP snapshot published 29 Nov 21:44:08 UTC (epoch 82): 936 eligible, 1,076 total (936 + 133 quarantine + 3 rejected + 4 superseded), 10 submitters, current epoch 89; METRIC snapshot published 29 Nov 02:16:42 UTC (epoch 77): 512 eligible, 769 total (512 + 255 + 2), truth-source quorum MET (3 of 3 submitters, 4 sources). The per-row "Eligible 25 → 37" status is still not API-confirmed (the API does not break out per-submitter rows). A signed-in
dashboard re-check 13 Nov confirmed all 12 expansion pairs eligible
(Eligible ·25 total: 13 original + 12 expansion). Bounties repo starred. X posts 1–3 all LIVE
(posted by the user himself: post 1, 8 Nov
https://x.com/OlsOls4/status/2119431200389447911; post 2, 12 Nov
https://x.com/OlsOls4/status/2121001361965789577; post 3, 12 Nov);
milestone post scheduled 14 Nov 09:00 GMT (revised draft approved 13 Nov)
— that date is 14 days past and its live status is UNVERIFIED; struck as
a next step, do not claim it as live. Final submission form IS live on
Anjoman (`/dashboard/submit`, found 28 Nov evening; no Evaluators
section); generic entry details saved 28 Nov 21:11. Latest balances (5 Dec, after the Loop 12 runs):
burner wallet 25.98 test USDC (two $0.50 escrow deposits on 28 Nov took it 28.48 → 27.98 → 27.48, then the $0.50 metric top-up took it to 26.98; the $0.50 Loop 10 top-up on 1 Dec took it to 26.48; the $0.50 Loop 12 top-up on 5 Dec took it to 25.98); Telegraph escrow available $0.00 (ledger $0.48 → $0.30 holdout → $0.18 refresh → $0.17 smoke → $0.67 top-up → $0.50 after the partial control run → $0.49 smoke → $0.18 after completion, $0.31 billed → $0.68 top-up → $0.56 metric → $0.55 after ChainWire’s blocked frozen attempt, $0.01 billed → $0.43 after LiveCert’s frozen probe, $0.12 billed → $0.43 after ChainWire’s frozen retry2, $0.00 billed → $0.31 after LiveCert’s metric run, $0.12 billed → $0.19 after the TxLens metric repeat (29 Nov 00:02 UTC, run-20261129T000237Z-260a88), $0.12 billed → $0.18 after ChainWire probe, $0.01 billed → $0.06 after ChainWire frozen run, $0.12 billed → $0.56 after a $0.50 Loop 10 top-up (1 Dec, approve tx 0x78e7f7af… + depositUSDC(500000) tx 0xfdad8415…) → $0.50 after ChainWire 7310731 frozen run (1 Dec 13:10 UTC, run-20261201T131038Z-cea973), $0.06 billed; 7377307 frozen run 0/12 served, $0.00; 7310731 t07–t12 completion (escrow + x402) 0/6 served, $0.00; → $0.49 after 7377343 probe (1 Dec, run-20261201T163612Z-dfafb2), $0.01 billed → $0.37 after 7377343 frozen run (1 Dec 16:36 UTC, run-20261201T163638Z-d1efd9), $0.12 billed → $0.36 after VeriReceipt 774921 t01 probe (1 Dec 16:46 UTC, run-20261201T164618Z-d30da1), $0.01 billed → $0.35 after Plumb 7310060 t01 probe (1 Dec 16:46 UTC, run-20261201T164640Z-16fc25), $0.01 billed; → $0.34 after VeriReceipt 6220 probe (5 Dec 08:21 UTC, run-20261205T082115Z-42858b), $0.01 billed → $0.33 after Plumb 6186 probe (5 Dec 08:21 UTC, run-20261205T082148Z-05ec7d), $0.01 billed → $0.33 after VulnFeed 5336 probe (5 Dec 08:22 UTC, run-20261205T082218Z-e462f8), $0.00 (402 $0.10 exceeds the $0.05 per-call ceiling) → $0.32 after VulnRank 6161 probe (5 Dec 08:22 UTC, run-20261205T082235Z-c9025b), $0.01 billed → $0.31 after ReferenceForge 6170 probe (5 Dec 08:23 UTC, run-20261205T082324Z-f50e08), $0.01 billed → $0.30 after ChainSight 6204 probe (5 Dec 08:23 UTC, run-20261205T082343Z-ea8f87), $0.01 billed → $0.29 after Sentinel 6229 probe (5 Dec 08:24 UTC, run-20261205T082419Z-cf80e8), $0.01 billed → $0.28 after PREFLIGHT 6255 probe (5 Dec 08:24 UTC, run-20261205T082434Z-33770b), $0.01 billed → $0.27 after Paydate 6301 probe (5 Dec 08:24 UTC, run-20261205T082450Z-c01c98), $0.01 billed → $0.27 after Praman 6314 probe (5 Dec 08:25 UTC, run-20261205T082502Z-00a024), $0.00 (upstream 402) → $0.77 after a $0.50 Loop 12 top-up (5 Dec, approve tx 0xb52620a1… + depositUSDC(500000) tx 0x51a9c3f9…) → $0.65 after PREFLIGHT 6255 frozen run (5 Dec 08:28 UTC, run-20261205T082813Z-98b13a), $0.12 billed → $0.55 after VeriReceipt 6220 frozen run (5 Dec 08:30 UTC, run-20261205T083007Z-fbe078), $0.10 billed → $0.50 after Plumb 6186 frozen run (5 Dec 08:32 UTC, run-20261205T083209Z-ee48ab), $0.05 billed → $0.50 after ReferenceForge 6170 frozen run (5 Dec 08:33 UTC, run-20261205T083350Z-429f76), $0.00 billed (engine 402 wall) → $0.50 after VulnRank 6161 frozen run (5 Dec 08:34 UTC, run-20261205T083450Z-d080fc), $0.00 billed (engine 402 wall) → $0.50 after ChainSight 6204 frozen run (5 Dec 08:35 UTC, run-20261205T083553Z-aa49f3), $0.00 billed (engine 402 wall) → $0.50 after PREFLIGHT 6255 re-probe (5 Dec 08:37 UTC, run-20261205T083706Z-034814), $0.00 billed (engine 402 wall — wall confirmed global) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted) → $0.49 after Sentinel 6229 re-probe (5 Dec 08:44 UTC, run-20261205T084439Z-0ae799), $0.01 billed (wall cleared — t01 answered not_found) → $0.37 after Sentinel 6229 frozen run (5 Dec 08:45 UTC, run-20261205T084503Z-5a80ef), $0.12 billed → $0.25 after Paydate 6301 frozen run (5 Dec 08:46 UTC, run-20261205T084637Z-1b9581), $0.12 billed → $0.17 after ReferenceForge 6170 frozen re-run (5 Dec 08:47 UTC, run-20261205T084732Z-5ffa4f), $0.08 billed → $0.05 after VulnRank 6161 frozen re-run (5 Dec 08:49 UTC, run-20261205T084906Z-819410), $0.12 billed → $0.00 after ChainSight 6204 frozen re-run (5 Dec 08:51 UTC, run-20261205T085128Z-121f53), $0.05 billed (cap-limited, 5/12 attempted); every drop equals that run's billed total; control COMPLETE 28 Nov — Truvian frozen 10/12, TxLens frozen 2/12, expansion confirmed exactly; ChainWire frozen 9/12 (44/47) on 30 Nov; ChainWire Verified Read 7310731 frozen 4/12 (6/12 served, field 26/28 on served traps) on 1 Dec; ChainWire Canonical Transaction Lookup 7377343 frozen 9/12 (12/12 served, field 44/47) on 1 Dec; VeriReceipt 774921 and Plumb 7310060 each served the t01 probe (1/1) on 1 Dec — full runs run in Loop 12 (see below). Loop 12 (5 Dec): PREFLIGHT 6255 frozen 10/12 (12/12 served, field 45/47) — ties Truvian; VeriReceipt 6220 frozen 9/12 (10/12 served, field 36/37); Plumb 6186 frozen 4/12 (5/12 served, field 21/22); ReferenceForge 6170 frozen re-run 6/12 (8/12 served, field 27/29); VulnRank 6161 frozen re-run 2/12 (12/12 served, field 2/47); ChainSight 6204 frozen re-run 0/5 attempted (5/12 served, field 0/24, cap-limited — escrow reached $0.00); Sentinel 6229 frozen run 2/12 (12/12 served, field 2/47); Paydate 6301 frozen run 0/12 (12/12 served, field 0/47). The engine 402 wall cleared ~08:44 UTC (Sentinel re-probe run-20261205T084439Z-0ae799 served) and all five full runs then ran. Loop 12 spend $0.85 ($0.08 probes + $0.27 full runs + $0.01 wall-clearing re-probe + $0.49 post-wall runs).**

**Submission status (28 Nov–1 Dec 2026):**
- Submitted: evaluation material admitted on Anjoman 8 Nov 11:20–11:21 (12 preference pairs + 1 truth source; pool went 4 → 5 contributors, activation threshold met). Rollover verified 8 Nov 17:36 — all 13 rows eligible (pool 702 rows, 5 eligible submitters at that snapshot). Expansion pairs uploaded 9 Nov 17:09 (browser): 12 stored, 0 already there, 0 refused; Admitted ·12 new; pool 1,045 → 1,057 rows from 6 contributors. Live pool API snapshot 25 Nov 17:24 UTC: 934 eligible, 1,075 total, 9 submitters — re-verified 29 Nov 00:33 UTC (Loop 7), same 25 Nov snapshot still active (eligible 934, quarantine 134, rejected 3, superseded 4, total 1,075, 9 submitters; current epoch 76). Metric-intent pool (separate intent): 769 total (510 eligible, 256 quarantine, 2 rejected, 1 admitted), 8 submitters, snapshot 28 Nov 23:16:42 UTC, epoch 76, still active at the 00:33 UTC re-fetch (same corpus_version, eligible still 510 — no snapshot rollover yet). The +1 admitted is TrapTest's metric truth source, uploaded 29 Nov 00:29 ('1 stored'; dRPC mainnet RPC, 12/12 frozen values verified) — the dashboard lists the 12 metric pairs as Eligible and the truth source as Admitted; its quorum effect (2 of 3 → 3 of 3 distinct truth-source submitters) waits on the next snapshot freeze. Reconciles with the reported 756 → 768 (+12 uploaded pairs) → 769 (+1 truth source). Loop 8 re-fetch 30 Nov ~20:52 UTC: BOTH rollovers have now landed — TX_LOOKUP snapshot published 29 Nov 21:44:08 UTC (epoch 82): 936 eligible, 1,076 total, 10 submitters; METRIC snapshot published 29 Nov 02:16:42 UTC (epoch 77): 512 eligible, 769 total, truth-source quorum MET (3 of 3 submitters, 4 sources). A signed-in dashboard re-check 13 Nov confirmed all 12 expansion pairs eligible (Eligible ·25 total: 13 original + 12 expansion). Final project submission form IS live on Anjoman (`/dashboard/submit`, found 28 Nov evening; no Evaluators section) — generic entry details saved 28 Nov 21:11 (TrapTest, ollymcbride4@gmail.com, OlsOls4; showcase permissions ticked, buyer introductions unchecked). Nothing has been submitted under a track rubric.
- Done and ready: live run (60 rows), corrected re-score, 8 Nov re-run (24 calls, scores stable), expansion clean re-run 9 Nov (36 calls, $0.36, 36/36 receipts verified), hidden holdout run 28 Nov (18 calls, escrow, $0.18, no memorisation signal), Truvian expansion refresh 28 Nov (12 calls, escrow, $0.12, 12/12), ChainWire frozen full run 30 Nov (12 calls, escrow, $0.12, 9/12, 44/47), leaderboard page (all three sets pre-rendered, plus the "Latest measurement (5 Dec 2026)" table), how-to-run, submission pack, evaluation material for Anjoman (`anjoman-material/`; 36 preference pairs + 2 truth sources submitted — 24 TX + 12 metric pairs), demo video v3.2 PUBLIC (https://youtu.be/5o46sCyNeqo; v3.1 at https://youtu.be/z7mHzCqG1JQ, v3 at https://youtu.be/XB9LljuT9Ck, v2 at https://youtu.be/993JOD3JRXs), repo public (main branch), bounties repo starred, X posts 1–3 all live (posted by the user himself 8 + 12 Nov).
- Not yet: final submission under a track rubric (the form has no Evaluators section; entry details saved, nothing submitted); milestone post (scheduled 14 Nov 09:00 GMT — date passed, live status UNVERIFIED, struck as a next step).
- Next step: the staged Anjoman pair fixes (t04/t06/t10) were re-uploaded 8 Nov 11:38 and did NOT take — the corrected rows went to a superseded-duplicates bucket and the original weaker pairs remain in effect (no replace control on the eval page; asking the organisers is the only route if replacement matters). Final submission form is live on Anjoman (`/dashboard/submit`); entry details saved 28 Nov 21:11 — nothing submitted under a track rubric yet (the form has no Evaluators section).
- Expansion set DONE 9 Nov 2026 (t13–t24, scoring v2, separate leaderboard section): ChainWire 1707307 — 11/12 (field 46/47); Truvian 8453 — 2/12 (field 39/49) — refreshed 28 Nov 2026 to 12/12 (field 47/47), both defects fixed provider-side; TxLens 9002 — 2/12 (field 2/47); Verity 9001 / INTERLOCK 9007 unservable; ChainWire 7317307 / 7307 t13-pass probes only. Combined 24-trap (NOT one uniform measure; as of 9 Nov, before the 28 Nov refresh): Truvian 6/24, TxLens 4/24. Expansion task spend $0.42 (cap $0.50); clean re-run $0.36; wallet 28.84 → 28.48 test USDC after the clean re-run (cumulative 30.00 → 28.48, drop $1.52: $1.25 billed + $0.27 escrow credit). Expansion pairs uploaded to Anjoman 9 Nov 17:09 (browser), 12 stored / 0 already there / 0 refused; Admitted ·12 new.

TrapTest (Telegraph Hackathon Season II, Evaluator-led): trap queries with known
ground truth are bought from competing transaction-intelligence providers on
testnet, scored pass/fail against the truth, and published as a live leaderboard.

## Truth list (freeze before submission, per hackathon_submission_check skill)

- Hackathon: Telegraph Season II, 1 Nov–3 Dec 2026, development deadline 3 Dec 23:59 UTC (extended +48h, announced by Ahmed Ali on Discord 1 Dec 13:59 UTC; the official rules pages still showed 1 Dec at last check 1 Dec 16:35 UTC).
- Primary intent: `ONCHAIN_TX_LOOKUP_GENERAL` (21 miners live on the Engine at
  verification on 1 Nov 2026; re-fetch at run time — miner IDs are NOT stable,
  never hardcode them).
- Purchase flow: Direct Ask `POST /engine/v1/ask/{minerId}` (auto-routed ask
  picks one miner and cannot be used to compare competitors). Price is read
  from the live 402 challenge, never from the catalogue `cost_per_call` field.
- Evidence per served call: `cost_usd`, `signal_hash`, Telegraph receipt
  (`X-TELEGRAPH-RECEIPT`).
- Judging (Track 02 Evaluator rubric, verified live 8 Nov 2026; track numbering verified live 28 Nov 2026): /100 —
  Measurement validity 40 (minimum 28/40 to qualify), Integrity and
  robustness 15, Reproducibility and protocol compatibility 10, Useful
  evaluation coverage and demonstrated improvement 10, Documentation and
  integration clarity 5, Organic growth / education / developer activation
  20 (5+5+5+5); need 70/100 AND pass 28/40 on Measurement validity.
- Live results (6 Nov 2026, frozen trap set `traps-frozen-2026-11-06.json`,
  frozen 13:59 UTC; corrected re-score 8 Nov 2026 in
  `results-live/results-corrected-2026-11-08.json`): Truvian 8453 — 4/12
  (t07, t08, t11, t12; field accuracy 37/47; strict original 3/12, 36/47 —
  only t08 changed, under the fixed normaliser); TxLens 9002 — 2/12 (field
  accuracy 2/47); LiveCert 4433 — 0/12 served (503 no_compatible_miner);
  Sigil 9010 — 0/12 served (HTTP 500 upstream 404); OnChain Intel 900 —
  0/12 served (HTTP 500 upstream 400, "Could not determine a supported
  chain"). The three unserved providers are an UNSERVABLE tier, not a 0%
  pass rate. Truvian 4/12 vs TxLens 2/12 differ by two traps on n=12 —
  treat a small margin as evidence, not a proven gap. Billed $0.26 total
  including $0.02 smoke tests ($0.24 in the run file + $0.02 smoke);
  $0.24 settled into Telegraph escrow credit, not billed (Sigil + OnChain
  Intel, $0.12 each — failed calls that still settled); burner 3
  wallet 30.00 → 29.26 test USDC (cumulative drop $0.74: $0.50 billed —
  $0.26 on 6 Nov incl. $0.02 smoke + $0.24 re-run 8 Nov — plus $0.24
  escrow credit). 8 Nov re-run (`results-live/replay-2026-11-08.json`):
  24 calls, $0.24, scores stable (Truvian 4/12, TxLens 2/12), wallet
  29.50 → 29.26.
  All 24 served receipts verified on-chain (backfilled 13 Nov 2026:
  the flags were null in the file until re-verified on-chain — see
  `receipt_backfill` in `results-live/replay-2026-11-08.json`).
- Expansion set (9 Nov 2026, `traps-frozen-2026-11-09.json`, frozen
  13:07:38 UTC, SHA-256
  `940a00400477e0aefb38afe1da20fb98cc03b187e7218da252d322fd4699b5ba`,
  ADDITIVE — the frozen 12 are untouched): 2 traps per category,
  t13–t24, under scoring v2 (disclosed, never retroactive): token
  traps score the NATIVE tx value (0 wei for t13/t14, scored
  explicitly — the frozen t03/t04 scored the Transfer-event amount,
  which no provider returns in `value`); unknown traps carry the
  strict-unknown rule (a `not_found` answer with any invented
  from/to/value/block fails outright); field-weighted accuracy is a
  co-primary metric alongside pass rate. Results (36 served rows in
  `docs/leaderboard/results-expansion.json`, all receipts verified
  on-chain): ChainWire 1707307 (Cross-Checked) — 11/12 (field accuracy
  46/47; only t17 fails — reverted tx value returned 0, expected
  607000000000000 wei); Truvian 8453 — 2/12 (t17, t18; field 39/49) —
  refreshed 28 Nov 2026 to 12/12 (field 47/47, run-20261128T210333Z-e9ba6b,
  escrow, $0.12), both defects fixed provider-side — see the 28 Nov
  section above;
  TxLens 9002 — 2/12 (t23, t24 only; field 2/47). Truvian's t23/t24
  fail ONLY under the v2 rule, on its `from` source label ("Truvian
  onchain lookup over public JSON-RPC") — a provenance string, not a
  hallucinated sender address; reported as a schema-convention
  artefact. Verity 9001 (HTTP 500 upstream 404) and INTERLOCK 9007
  (HTTP 503 `no_compatible_miner`) served 0 — unservable. ChainWire
  7317307 / 7307 each served and passed the t13 probe only (full sets
  not run — the task's $0.50 cap allowed one full new-miner set, run
  on 1707307); not ranked on 1 trap. Combined 24-trap numbers
  (frozen 12 + expansion 12) are NOT one uniform measure (different
  semantics per set): Truvian 6/24 (field 76/96), TxLens 4/24 (field
  4/94) — as of 9 Nov, before the 28 Nov Truvian refresh; ChainWire ran
  the expansion set only. Providers diverge on
  ≥3 traps on the expansion set (TxLens vs Truvian: 4; ChainWire vs
  Truvian: 11; ChainWire vs TxLens: 9). Expansion task spend $0.42 total (hard cap
  $0.50): $0.24 expansion run + $0.12 ChainWire 1707307 full set +
  $0.03 probes billed + $0.03 Verity escrow credit (failed calls that
  still settled); wallet 29.26 → 28.84 test USDC. The 7 cap-skipped
  rows in the expansion run file (1707307 t18–t24, file-cumulative
  cap) are excluded from scoring; the 7 bought rows are in
  `results-live/expansion-run-1707307-rest-2026-11-09.json`. The 12
  expansion pairs were uploaded to Anjoman 9 Nov 17:09 (browser),
  12 stored / 0 already there / 0 refused; Admitted ·12 new. The clean
  re-run (36 calls, $0.36) took the wallet 28.84 → 28.48 test USDC;
  cumulative 30.00 → 28.48 (drop $1.52: $1.25 billed + $0.27 escrow
  credit). Tests: 235, all passing (`python3 -m unittest discover
  -s tests`, 28 Nov 2026).
- Comparator WASM: KILLED with evidence 9 Nov 2026 — see
  `docs/comparator-wasm-kill.md` (one-integer scoring cannot express
  multi-field strict scoring; generic fallback already scores the
  intent; activation blocked by platform bug #171; Sireadell reg 118
  pending since 3 Nov).
- Ground truth re-checked 9 Nov 2026 against a SECOND public Base
  Sepolia RPC (`https://sepolia.base.org`, not the freeze-time source):
  22/24 txs match the frozen ground truth on every scored field —
  see `results-live/ground-truth-recheck-2026-11-09.json`. The two
  exceptions (t03/t04) differ on `value` only because the frozen file
  records the Transfer-event amount (documented v1 flaw), while the
  native tx value is 0; the second RPC's own receipts confirm the
  frozen event amounts exactly (950000 and 2000000000000000000).
- Payment: Direct Ask 402, $0.01/call, settlement Ethereum Sepolia
  (eip155:11155111), accepted token `0xcc194e1a843B658526D0D5C431f670028582Ae17`
  ("USD Coin") — NOT Circle faucet USDC. The token has an open mint
  (self-mint, as other builders do); no Telegraph faucet exists. Gas:
  Sepolia ETH from the PoW faucet (sepolia-faucet.pk910.de). Zero real money.

## Intent migration note — 1 Nov 2026

- Old intent `ONCHAIN_TX_LOOKUP`: 0 miners on 1 Nov 2026
  (`/engine/v1/intents/ONCHAIN_TX_LOOKUP/miners` returned
  `{"count":0,"miners":[]}`) — the prep default was stale and is no longer
  usable.
- New intent `ONCHAIN_TX_LOOKUP_GENERAL`: 21 miners on 1 Nov 2026
  (~10 usable-looking by catalogue description after excluding
  Blockscout list-only endpoints and VulnFeed; catalogue presence is
  not a live probe, and no provider is scored until it answers a
  Direct Ask).
- Migrated 1 Nov 2026 across code (`traptest/run.py` `--intent`
  default, `traptest/trap_catalog.py` `INTENT` constant and validation,
  `traptest/traps.py` docstring), tests (intent constants/fixtures in
  `test_providers.py`, `test_scoring.py`, `test_trap_catalog.py` — these
  tests hardcoded the old intent, so they were updated to the new one;
  no test logic was weakened), and docs (README truth list, `docs/
  how-to-run.md`, `docs/submission-pack.md` truth list, `traptest/
  trap_design.md`, `docs/demo-script.md`). Dated historical records
  (`docs/supply-recheck-2026-10-28.md`, `docs/judge-review.md`) were
  deliberately left untouched. Other catalogue rules are unchanged:
  30-trap cap, mandatory reverted + unknown categories, provenance
  validation.

## Gates (27 Oct 2026; outcomes 6 Nov 2026)

- Provider supply: VERIFIED (see IDEATION.md verification section).
- Entry fee: site says "free to register" (live browser check 27 Oct).
- Prize-payment terms (UK eligibility, payout currency/method/timing):
  STILL UNVERIFIED 6 Nov — rules say they must be available before the
  competition opens (1 Nov); re-checked 1 Nov and 6 Nov, still
  unpublished. State this plainly in the submission; do not claim a UK
  payout.
- Free testnet USDC/gas acquisition: RESOLVED 6 Nov WITHOUT a faucet —
  no Telegraph faucet exists (web/docs/GitHub/Discord checked). The
  accepted token (`0xcc19…`) has an open mint; burner 3 self-minted 30
  test USDC (other builders self-mint 1/10/20 the same way). Sepolia gas
  from the PoW faucet (0.05284 ETH, 1 Nov). Zero real money, no purchase
  or bridge.
- Registration: COMPLETED 27 Oct 2026 — Olly McBride, Individual, Discord ols0817, project TrapTest, email ollymcbride4@gmail.com verified. Confirmation "You're registered", no reference number shown.
- Submission route (VERIFIED 8 Nov 2026, Discord #hackathon): there is NO
  sign-in on the hackathon website and none is needed — the hackathon is
  completely open. Sign in on anjoman.ai (Telegraph's dashboard) and submit
  evaluation material at anjoman.ai/dashboard/eval. No GitHub bounty issue
  exists for `ONCHAIN_TX_LOOKUP_GENERAL`, so there is nothing to /claim for
  this intent. The final submission form IS live on Anjoman
  (`/dashboard/submit`, found 28 Nov evening; no Evaluators section);
  generic entry details were saved 28 Nov 21:11 — nothing has been
  submitted under a track rubric.

## Prep rules

- Code written before 1 Nov is framework only: trap schema, scoring,
  leaderboard aggregation, provider-client interface, tests with MOCK
  fixtures. H2-specific activity and transaction evidence must come from the
  event period (1 Nov–1 Dec) — mock fixtures in tests are NEVER event
  evidence and must never be submitted as real results.
- Zero-cost (conditional): online/testnet only, no travel, local deterministic
  scoring, no paid model/API/dataset/GPU/hosting. Per-call spend is in
  Telegraph's accepted test USDC on Ethereum Sepolia
  (`0xcc194e1a843B658526D0D5C431f670028582Ae17`, self-minted via its open
  mint, $0.01/call), capped by the frozen 12-trap set — see the live
  results in the truth list above. No real money was spent.

## Layout

- `traptest/traps.py` — trap definition + validation.
- `traptest/scoring.py` — deterministic pass/fail scoring vs ground truth.
- `traptest/leaderboard.py` — per-provider aggregation + ranking.
- `traptest/providers.py` — provider-client interface + live catalogue fetch
  + Direct Ask client (fresh catalogue check, 402 handling, receipt/cost
  capture; payment execution delegated to a caller-supplied payment
  provider — no wallet/keys in prep; see module docstring).
- `traptest/run.py` — gated live runner: refuses (exit 2, no network call)
  unless UTC date ≥ 2026-11-01 AND `./LIVE-ACTIVATED` marker exists.
  Even gated, it buys nothing without a trap set + payment provider.
- `tests/` — stdlib unittest, mock fixtures only (`test_providers.py`:
  mocked transport, no network; `test_run.py`: gate behaviour).
- `docs/leaderboard/` — zero-cost static leaderboard page (`index.html`,
  renders `results.json`; shipped file is the corrected re-analysis of the
  6 Nov 2026 LIVE run, 60 rows — corrected Truvian 4/12, TxLens 2/12, strict
  original preserved alongside).
- `docs/how-to-run.md` — reviewer guide: judge-in-60-seconds path,
  reproduction checklist, day-1 gates (with 6–8 Nov outcomes).
- `docs/demo-video/` — demo video v3.2 (2026-11-13, 3:08, https://youtu.be/5o46sCyNeqo; v2
  2026-11-08, 2:42, superseded; v1 2:36 local file superseded), narration script + storyboard, build script.
- `scripts/full_run.py` — full scored run (12 traps × TxLens + LiveCert).
- `scripts/mini_run.py` — second-provider mini-run (Sigil → OnChain
  Intel → Truvian, fresh catalogue, escrow-aware accounting).
- `docs/submission-pack.md` — submission skeleton: frozen truth list,
  public/commercial summary drafts, submission-check steps, live gaps.

## Replay the run (reviewer commands)

From the repo root, with your own burner funded as in
`docs/how-to-run.md` §1 (these buy traps on testnet at $0.01 per served
call; the per-run hard spend cap defaults to $0.30 — see
`traptest/run.py` `DEFAULT_SPEND_CAP_USD`). Validate first without
spending or writing anything, with the parametrised runner:

```bash
python3 -m traptest.run --traps traps-frozen-2026-11-06.json \
    --providers 9002,8453 --out results-live/replay-<date>.json --dry-run
```

Then run it (same command without `--dry-run`). The historical
6 Nov scripts replay the same shapes but now REQUIRE `--out` pointing
at a NEW file — they refuse the frozen results file and refuse an
`--out` that already exists (and they have no `--dry-run` flag; use
the parametrised runner above to dry-run):

```bash
python3 scripts/full_run.py --out results-live/full-replay.json   # 12 frozen traps × TxLens (9002) + LiveCert (4433)
python3 scripts/mini_run.py --out results-live/mini-replay.json   # 12 frozen traps × Sigil (9010) → OnChain Intel (900) → Truvian (8453)
```

Both scripts read the FROZEN trap set (`traps-frozen-2026-11-06.json`, never
edited), buy via Direct Ask with the x402 provider, score with
`traptest/scoring.py`, and write `data_kind: LIVE` rows to the NEW
`--out` file (never to the frozen 6 Nov file). The leaderboard renders
the corrected re-score
(`results-live/results-corrected-2026-11-08.json`, copied to
`docs/leaderboard/results.json`).

## Run prep tests

```
python3 -m unittest discover -s tests -v
```

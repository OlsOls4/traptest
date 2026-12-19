# Wave 1 Pool Material batch D — VERIFY

Date: 18 Dec 2026. Deadline context: 1 Jan 2027 23:59 UTC. No browser, no uploads, no Discord, no commit/push.

## Result: 60 pairs (46 real chosen + 14 truth-repeat chosen flagged)

| Intent | Class/schema | Traps | Probe rows | Pairs | Real chosen | Truth-repeat chosen |
|---|---|---|---|---|---|---|
| STOCK_PRICE_US_EQUITY | deterministic, param `ticker`; scored `price_usd`, comparator 100bps | 12 | 38 | 12 | 10 | 2 |
| WEATHER_CHECK_TEMPERATURE | deterministic, param `location`; scored `temperature_c`, comparator 20bps/scale 10 | 12 | 37 | 12 | 2 | 10 |
| ONCHAIN_TX_LOOKUP_GENERAL (mainnet) | judgment, params `tx_hash`+`chain`; status enum + from/to/block/value | 12 | 36 | 12 | 12 | 0 |
| FACT_CHECK_GENERAL | judgment, param `claim` (≤256B); verdict enum | 12 | 40 | 12 | 10 | 2 |
| SENTIMENT_ANALYSIS_GENERAL | judgment, param `text` (≤256B); sentiment enum | 12 | 52 | 12 | 12 | 0 |

Pairs format exactly `{prompt, truth, chosen, rejected}` per row; all 60 prompts distinct.
Copied byte-identical to `~/workspace/telegraph-traptest/anjoman-material/part2-pairs-<INTENT>.jsonl`
(TX: `part2-pairs-ONCHAIN_TX_LOOKUP_GENERAL-mainnet.jsonl`, avoiding any Part 1 overwrite).

Intent 5 choice: **SENTIMENT_ANALYSIS_GENERAL over ACADEMIC_SEARCH_GENERAL** — enum label with
unambiguous authored texts gives deterministic scoring; academic relevance is non-unique (many
papers are valid answers), so a "rejected" paper could be unfair.

## Spend / ledger (testnet escrow only, zero real cost)

- Cap **$1.80**; counted spend **$1.79** (probe-state.json; every presented 402 challenge counted
  incl. failures, per-call ceiling $0.02, all challenges $0.01; 203 attempts, 203 probe rows, 162 ok).
  Base plan was 3 miners/trap × 60 = 180 attempts ($1.59 counted; some failures presented no
  challenge); the $0.21 headroom funded 23 extra hunt calls (sentiment chosen-miner hunt etc.).
- Ledger before: balance $10.27, available $5.61, unbilled $4.66, deposited $13.
- Ledger after: balance $4.59, available $3.99, unbilled $0.60 (an epoch settled during the run:
  prior unbilled moved into charged; available delta $1.62 ≈ billed successes).

## Frozen traps (frozen before probing, sha256)

- `traps-STOCK_PRICE_US_EQUITY.json` 2ed895b41d61eb606a13b0ecca7d59060f0e7b24087067bc516d99ec57cf3b44
- `traps-WEATHER_CHECK_TEMPERATURE.json` f00612a4f02f8dd8b0689ea39f542c979514307f736e8bfa7c086a125ad908ad
- `traps-ONCHAIN_TX_LOOKUP_GENERAL.json` 6d9ebab24f19c50e7323c1753e8f13ec44ab69d5aaff6022bab05ef810bfeb9d
- `traps-FACT_CHECK_GENERAL.json` d9567a7e78005d3ac9b9ef6688107e4e706f5035d05924aa25349cd24e0a4b5d
- `traps-SENTIMENT_ANALYSIS_GENERAL.json` 4baa3dcfba009ed7179dab14a241f2119e98cc9a5a7215e41340b9092f0023c7

Truth sources:
- Stock: Yahoo Finance chart API + StockAnalysis history API (both keyless; stooq JS-blocked,
  Nasdaq API timed out from this VM). 10 tickers on stated 2026 dates, sources agree <0.5%;
  TWTR delisted final close 2022-10-27 $53.70 (StockAnalysis only — Yahoo 404 confirms delisting;
  flagged single-price-source in the trap); ZZZZZ invalid (both sources return no series).
  Date encoded in `ticker` param (schema has no date param), stated in prompt.
- Weather: Open-Meteo archive (ERA5) hourly temperature_2m at stated city/date/hour UTC,
  cross-checked against NASA POWER hourly T2M (time-standard=UTC). Grid-model spread up to ~6 °C
  at extremes (Chicago/Mumbai/Tokyo), recorded per trap; truth is the Open-Meteo value.
  Date/hour encoded in `location` param. Extreme historical hours chosen so current-temperature
  answers are clearly wrong.
- TX: Ethereum **mainnet** (Part 1 was Base Sepolia — distinct batch), categories plain /
  plain-large / ERC20 transfer / ERC20 approve / NFT transfer / contract creation / reverted /
  multi-log / payable call / zero-value call / self-transfer / unknown hash, scanned from recent
  mainnet blocks (~26660090–26660112) and verified on eth.drpc.org +
  eth-mainnet.public.blastapi.io + mainnet.gateway.tenderly.co (publicnode CF-blocked,
  llamarpc 525 from this VM; at least one independent RPC agreed per tx, recorded in traps).
- Fact-check: 4 true / 5 false / 3 nuanced science-geography-records claims, reference fact in
  truth (Everest, Au, boiling point, Venus day; Great Wall, bats, 10% brain, seasons, lightning;
  Sahara-largest-desert, Napoleon height, glass flow). No political/contested topics.
- Sentiment: 5 positive / 5 negative / 2 neutral authored unambiguous texts, label rationale in traps.

## Scoring tolerances (deterministic)

Stock correct ≤1% of frozen close, rejected >2% / invented price for invalid / non-answer (1–2% gap).
Weather correct ≤2.0 °C of Open-Meteo archive, rejected >3.5 °C / non-answer (gap between).
TX status exact; stated block/from/to/value must match (value ≤1%); unknown correct only as not_found.
Fact: true→True/Mostly True, false→False/Mostly False, nuanced→Mostly False/Misleading/Mixed
(plain False on nuanced = gap, Unverified = gap); opposite verdict rejected.
Sentiment exact label. Rejected preference: wrong-value (hardest) over non-answer.

## Miner scores (correct/total probed)

- Stock: a1-preflight 10/12 (date-aware, exact closes; found:false on TWTR/ZZZZZ — non-answers),
  twelve-data 0/12 (401 apikey error), nightshift-stock 0/12 (quote reads failed),
  stock-stockanalysis 0/2 (no_compatible_miner on date-encoded ticker).
- Weather: pinpoint-weather 2/12 (Sydney/Oslo — current temperature coincidentally within 2 °C of
  the historical value; other 10 are current temps 10–30 °C off, hard wrong-value rejected),
  a1-preflight 0/12 (found:false, date-encoded location not geocoded), nightshift-weather 0/12
  (geocoder rejects date-encoded location), isobar-weather 0/1 (503).
- TX: a1-preflight 12/12 (incl. reverted + unknown not_found), verity-onchain-lookup 0/12
  (chain-param contract violation / 503), otx-bs-eth-blocks 0/12 (503 not routed).
- Fact: wikipedia-fact-check 10/12 (plain False on the 2 nuanced Sahara/glass claims = gap),
  factwire-fact-check 1/12 (Unverified on 11), fact-ddg 0/12 (empty/non-answer),
  telegraph-verity 0/2 + assay 0/2 on the nuanced pair.
- Sentiment: a1-preflight 12/12 (extra hunt), telegraph-verity 2/2, sadio 1/2 (Neutral on sent-01),
  aiwire/langwire 0/12 each (model unavailable), sent-hn-top 0/12 (HN id lists).

## Flags / caveats

1. **14/60 chosen are truth-repeat** (weather 10, stock 2, fact 2), flagged
   `TRUTH_REPEAT_FLAGGED` in `pairs-<intent>.meta.json`. Weather: no probed miner answers the
   historical hour — date-encoded location breaks geocoders and pinpoint returns current temp.
   Real-chosen weather coverage is 2/12 (both current-temp coincidences) without truth-repeat;
   the 10 truth-repeat weather pairs still carry real wrong-value (current-temp) rejected.
   If submission quality prefers real-chosen only, drop those 14 and submit 46.
2. Stock TWTR price is single-source (StockAnalysis $53.70); Yahoo 404 confirms delisting only.
3. Rejected are mostly real non-answers (dead/unrouted miners) except weather (10 wrong-value)
   and sentiment sent-01 (sadio Neutral). Pairs discriminate correct vs non-answer elsewhere.
4. Fact nuanced scoring treats plain "False" as a gap, not correct — wikipedia's Sahara/glass
   answers are therefore neither chosen nor rejected; those 2 pairs are truth-repeat vs non-answer.

## Independent verification

`verify.py` (separate scoring/provenance path from `build_pairs.py`): **exit 0, PASS 517 FAIL 0**
(`verify-output.txt`). Checks: spend ≤ cap, traps sha256 matches probe record, pair keys exact,
prompts in frozen traps and all distinct, truth matches frozen, chosen≠rejected, chosen/rejected
provenance in raw probe rows (truth-repeat noted + no correct row exists for those traps), chosen
correct and rejected wrong/non-answer under independent scoring, anjoman copies byte-identical,
secret scan clean.

## Files

- `traps-<INTENT>.json`, `probe-results-<INTENT>.json`, `pairs-<INTENT>.jsonl`,
  `pairs-<INTENT>.meta.json`, `build-summary.json`, `probe-state.json`, `probe.log`, `verify-output.txt`
- Scripts: `freeze.py` / `freeze_rest.py` (TX/fact/sentiment rerun), `probe.py`, `probe_extra.py`,
  `build_pairs.py`, `verify.py`
- No secrets in outputs (burner key read only for signing, never printed/written).

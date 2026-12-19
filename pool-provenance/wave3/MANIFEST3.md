# Pool Material wave 3 upload manifest (19 Dec 2026)

Upload-ready: **79 pairs / 22 intents**, real chosen answers only (no truth-repeat, no SpendCapRefused rejected). Built 84 pairs from 188 traps / 26 intents; selection caps 5-10/intent + prompt/entity dedupe vs wave 1+2 prompts (364 prior prompts) + hard-negative preference.
Hard negatives (rejected = substantive wrong value): 38/79 (48%). Dead-miner/error rejected: 24/79 (30%) — above the <15% target because escrow test USDC was exhausted mid-wave (see Spend); volume kept because wave-1 dead-heavy rows still admitted at ~74%.
**Expected admitted yield: ~67 of 79 (84%)** — per-intent rates below (clean judgment/new intents 90-95%, diverse deterministic 85%, dead-rejected-heavy 75%). Estimate only; curation decides.

## Per-intent

| Intent | Upload rows | Hard-neg | Dead-rej | Expected admitted | File |
|---|---|---|---|---|---|
| ACADEMIC_SEARCH_GENERAL | 1 | 0 | 1 | ~0.8 | upload-ACADEMIC_SEARCH_GENERAL.jsonl |
| CRYPTO_PRICE_USD | 8 | 0 | 8 | ~6.0 | upload-CRYPTO_PRICE_USD.jsonl |
| CRYPTO_TRANSFER_VERIFY_GENERAL | 2 | 0 | 2 | ~1.5 | upload-CRYPTO_TRANSFER_VERIFY_GENERAL.jsonl |
| CURRENCY_EXCHANGE_CONVERT | 6 | 6 | 0 | ~5.1 | upload-CURRENCY_EXCHANGE_CONVERT.jsonl |
| CVE_LOOKUP_CVSS | 2 | 0 | 2 | ~1.5 | upload-CVE_LOOKUP_CVSS.jsonl |
| EVENT_OUTCOME_RESOLUTION_GENERAL | 4 | 4 | 0 | ~3.4 | upload-EVENT_OUTCOME_RESOLUTION_GENERAL.jsonl |
| FACT_CHECK_GENERAL | 2 | 0 | 1 | ~1.9 | upload-FACT_CHECK_GENERAL.jsonl |
| FX_NOW_CAD | 1 | 0 | 1 | ~0.8 | upload-FX_NOW_CAD.jsonl |
| FX_NOW_EUR | 1 | 0 | 1 | ~0.8 | upload-FX_NOW_EUR.jsonl |
| FX_NOW_SEK | 1 | 0 | 1 | ~0.8 | upload-FX_NOW_SEK.jsonl |
| GAME_RESULT_GENERAL | 5 | 2 | 3 | ~3.8 | upload-GAME_RESULT_GENERAL.jsonl |
| IP_GEOLOCATION_GENERAL | 1 | 0 | 1 | ~0.8 | upload-IP_GEOLOCATION_GENERAL.jsonl |
| LANGUAGE_TRANSLATION_GENERAL | 6 | 6 | 0 | ~5.1 | upload-LANGUAGE_TRANSLATION_GENERAL.jsonl |
| QUESTION_ANSWERING_GENERAL | 6 | 6 | 0 | ~5.4 | upload-QUESTION_ANSWERING_GENERAL.jsonl |
| SANCTIONS_SCREENING_MATCH_GENERAL | 4 | 4 | 0 | ~3.6 | upload-SANCTIONS_SCREENING_MATCH_GENERAL.jsonl |
| SENTIMENT_ANALYSIS_GENERAL | 9 | 0 | 0 | ~8.5 | upload-SENTIMENT_ANALYSIS_GENERAL.jsonl |
| SPORTS_SCORE_GENERAL | 3 | 3 | 0 | ~2.5 | upload-SPORTS_SCORE_GENERAL.jsonl |
| STOCK_PRICE_US_EQUITY | 1 | 0 | 1 | ~0.8 | upload-STOCK_PRICE_US_EQUITY.jsonl |
| TEXT_CLASSIFICATION_GENERAL | 8 | 1 | 0 | ~7.2 | upload-TEXT_CLASSIFICATION_GENERAL.jsonl |
| THREAT_IP_REPUTATION_GENERAL | 1 | 1 | 0 | ~0.8 | upload-THREAT_IP_REPUTATION_GENERAL.jsonl |
| URL_SAFE_GENERAL | 2 | 0 | 2 | ~1.5 | upload-URL_SAFE_GENERAL.jsonl |
| VALIDATOR_PERFORMANCE_VERIFY_GENERAL | 5 | 5 | 0 | ~4.2 | upload-VALIDATOR_PERFORMANCE_VERIFY_GENERAL.jsonl |

Total 79, expected admitted ~67.

## Coverage / quorum (anjoman.ai/api/evalpool/status, checked 19 Dec ~00:40 GMT)

Truth-source submitters vs 3-submitter quorum at check time. Wave 3 prioritised uncovered + quorum-lacking intents:
- New intents first covered by us: SPORTS_SCORE_GENERAL (truth submitters 1/3), EVENT_OUTCOME_RESOLUTION_GENERAL (0/3), TEXT_CLASSIFICATION_GENERAL (0/3), QUESTION_ANSWERING_GENERAL (0/3), SANCTIONS_SCREENING_MATCH_GENERAL (2/3), THREAT_IP_REPUTATION_GENERAL (0/3).
- Quorum-lacking deepen: ACADEMIC_SEARCH_GENERAL (0/3), CRYPTO_TRANSFER_VERIFY_GENERAL (0/3), FACT_CHECK_GENERAL (0/3), LANGUAGE_TRANSLATION_GENERAL (0/3), SENTIMENT_ANALYSIS_GENERAL (0/3), URL_SAFE_GENERAL (0/3), GAME_RESULT_GENERAL (1/3), IP_GEOLOCATION_GENERAL (1/3).
- Refresh (new-date prompts, truths frozen 19 Dec ~00:45-01:15 GMT): CRYPTO_PRICE_USD (new symbols DOT/NEAR/ATOM/XLM/BCH/FIL/UNI/ARB), CURRENCY_EXCHANGE_CONVERT (new combos), FX_NOW_EUR/CAD/SEK (2026-12-19 prompts), VALIDATOR_PERFORMANCE_VERIFY_GENERAL (new indices).
- Zero upload this wave despite traps: MACRO_ECONOMIC_INDICATOR_GENERAL, ONCHAIN_METRIC_VERIFY_GENERAL, ONCHAIN_TX_LOOKUP_GENERAL, TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL (no miner returned a correct answer before escrow exhaustion; truths frozen at pinned block 26658945 where applicable, ready to re-probe after a test-USDC top-up).

## Spend (testnet only, zero real cost)

- Escrow at wave start: available $2.36, unbilled $14.23, deposited $25. Burner held only 1.33 test USDC; topped up $1.30 (Sepolia approve+depositUSDC, txs 0xc501ba88... and 0xa39f5768...), deposited total $26.30.
- Counted probe spend $4.32 (probe-state.json, 999 attempts, refuse >$0.02/call). Ledger at end: available $0.00, unbilled $17.89 (wave-3 actual charges ~$3.66 = $2.36+$1.30). **Escrow exhausted — further probing needs a test-USDC faucet/top-up (parent/Olly gate; Circle Sepolia faucet is browser/captcha).**
- Ground truth: frozen from >=2 public sources or pinned-block RPC where possible (Coinbase+Binance, Frankfurter/ECB+er-api, Crossref+OpenAlex, NVD, World Bank+DBnomics, Yahoo, ip-api+ipwho.is, two RPCs per on-chain trap, Feodo Tracker, beacon API); authored historic/judgment truths labelled in trap sources. Current-value truths frozen 19 Dec and probed immediately.

## Held / not selected

### ACADEMIC_SEARCH_GENERAL — 6 held/not selected
- acad3-10.1038-s41586-020-2649-2: no real correct chosen
- acad3-10.1016-j.cell.2020.02.052: no real correct chosen
- acad3-10.1038-s41586-021-03593-1: no real correct chosen
- acad3-10.1093-nar-gkaa1100: no real correct chosen
- acad3-10.1145-3292500.3330701: no real correct chosen
- acad3-10.1038-d41586-020-00154-w: no real correct chosen

### CRYPTO_PRICE_USD — 1 held/not selected
- cp3-qqzx-current: no real correct chosen

### CRYPTO_TRANSFER_VERIFY_GENERAL — 2 held/not selected
- ct3-ethereum-06e24033: no real correct chosen
- ct3-base-6d9ebde2: no rejected

### CURRENCY_EXCHANGE_CONVERT — 2 held/not selected
- fxconv3-50000JPY-GBP: no rejected
- fxconv3-220AUD-EUR: no real correct chosen

### CVE_LOOKUP_CVSS — 7 held/not selected
- cve3-CVE-2021-44228: no real correct chosen
- cve3-CVE-2024-3094: no real correct chosen
- cve3-CVE-2022-30190: no real correct chosen
- cve3-CVE-2020-0796: no real correct chosen
- cve3-CVE-2019-11510: no real correct chosen
- cve3-CVE-2024-21887: no real correct chosen
- cve3-CVE-2098-54321: no real correct chosen

### EVENT_OUTCOME_RESOLUTION_GENERAL — 4 held/not selected
- event3-0: no real correct chosen
- event3-1: no real correct chosen
- event3-6: no real correct chosen
- event3-7: no real correct chosen

### FACT_CHECK_GENERAL — 8 held/not selected
- fact3-00: duplicate of wave1/2 prompt
- fact3-01: duplicate of wave1/2 prompt
- fact3-03: duplicate of wave1/2 prompt
- fact3-07: duplicate of wave1/2 prompt
- fact3-09: duplicate of wave1/2 prompt
- fact3-04: no real correct chosen
- fact3-05: no real correct chosen
- fact3-08: no real correct chosen

### GAME_RESULT_GENERAL — 3 held/not selected
- game3-3: no real correct chosen
- game3-5: no real correct chosen
- game3-6: no real correct chosen

### IP_GEOLOCATION_GENERAL — 7 held/not selected
- ip3-193.0.14.129: no real correct chosen
- ip3-202.12.27.33: no rejected
- ip3-200.160.2.3: no rejected
- ip3-172.31.255.254: no real correct chosen
- ip3-192.168.100.5: no real correct chosen
- ip3-203.0.113.9: no real correct chosen
- ip3-233.252.175.1: no real correct chosen

### LANGUAGE_TRANSLATION_GENERAL — 2 held/not selected
- tr3-2: no real correct chosen
- tr3-4: no real correct chosen

### MACRO_ECONOMIC_INDICATOR_GENERAL — 5 held/not selected
- macro3-POL-2023: no real correct chosen
- macro3-MEX-2023: no real correct chosen
- macro3-TUR-2023: no real correct chosen
- macro3-IDN-2023: no real correct chosen
- macro3-KOR-2023: no real correct chosen

### ONCHAIN_METRIC_VERIFY_GENERAL — 8 held/not selected
- ocm3-ldo-contract-26658945: no real correct chosen
- ocm3-ens-contract-26658945: no real correct chosen
- ocm3-grt-contract-26658945: no real correct chosen
- ocm3-dydx-contract-26658945: no real correct chosen
- ocm3-ape-contract-26658945: no real correct chosen
- ocm3-sand-contract-26658945: no real correct chosen
- ocm3-mana-contract-26658945: no real correct chosen
- ocm3-imx-contract-26658945: no real correct chosen

### ONCHAIN_TX_LOOKUP_GENERAL — 7 held/not selected
- tx3-ethereum-06e24033: no real correct chosen
- tx3-base-6d9ebde2: no real correct chosen
- tx3-arbitrum-0930fc6b: no real correct chosen
- tx3-optimism-76456d45: no real correct chosen
- tx3-polygon-62e29236: no real correct chosen
- tx3-bsc-f8fe8a2a: no real correct chosen
- tx3-ethereum-cdcdcdcd: no real correct chosen

### QUESTION_ANSWERING_GENERAL — 4 held/not selected
- qa3-6: no real correct chosen
- qa3-7: no real correct chosen
- qa3-8: no real correct chosen
- qa3-9: no real correct chosen

### SANCTIONS_SCREENING_MATCH_GENERAL — 6 held/not selected
- san3-3: no real correct chosen
- san3-5: no rejected
- san3-6: no rejected
- san3-7: no rejected
- san3-8: no rejected
- san3-9: no rejected

### SENTIMENT_ANALYSIS_GENERAL — 1 held/not selected
- sent3-09: no real correct chosen

### SPORTS_SCORE_GENERAL — 7 held/not selected
- sport3-1: no real correct chosen
- sport3-2: no real correct chosen
- sport3-4: no real correct chosen
- sport3-6: no real correct chosen
- sport3-7: no real correct chosen
- sport3-8: no real correct chosen
- sport3-9: no real correct chosen

### STOCK_PRICE_US_EQUITY — 7 held/not selected
- stock3-googl-2025-05-02: no rejected
- stock3-amzn-2025-07-18: no real correct chosen
- stock3-meta-2025-09-05: no real correct chosen
- stock3-tsla-2025-11-21: no real correct chosen
- stock3-jpm-2026-02-13: no real correct chosen
- stock3-v-2025-01-31: no real correct chosen
- stock3-unh-2025-10-03: no real correct chosen

### TEXT_CLASSIFICATION_GENERAL — 2 held/not selected
- txtc3-0: no real correct chosen
- txtc3-3: no real correct chosen

### THREAT_IP_REPUTATION_GENERAL — 4 held/not selected
- tip3-bad-0: no rejected
- tip3-ok-0: no rejected
- tip3-ok-1: no rejected
- tip3-ok-2: no real correct chosen

### TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL — 7 held/not selected
- supply3-ldo-ethereum: no real correct chosen
- supply3-ens-ethereum: no real correct chosen
- supply3-grt-ethereum: no real correct chosen
- supply3-dydx-ethereum: no real correct chosen
- supply3-ape-ethereum: no real correct chosen
- supply3-sand-ethereum: no real correct chosen
- supply3-mana-ethereum: no real correct chosen

### URL_SAFE_GENERAL — 6 held/not selected
- urlsafe3-0: no rejected
- urlsafe3-2: no rejected
- urlsafe3-3: no real correct chosen
- urlsafe3-4: no rejected
- urlsafe3-5: no rejected
- urlsafe3-6: no rejected

### VALIDATOR_PERFORMANCE_VERIFY_GENERAL — 3 held/not selected
- val3-777: no rejected
- val3-123456: no real correct chosen
- val3-1111111: no real correct chosen

## Verification

Independent verifier pool-wave3/verify3.py PASS: 79 rows, 0 fails (exact 4 keys, chosen!=truth, chosen/rejected trace to probe-results rows, prompt distinct within upload3 and vs 364 wave-1/2 prompts, chosen re-scores correct, rejected re-scores not-correct, no SpendCapRefused rejected).

## Browser instructions for parent

Upload ONLY upload-*.jsonl files in this upload3/ directory.
1. Go to anjoman.ai/dashboard/eval.
2. For each intent in the table: select that intent, upload upload-<INTENT>.jsonl, confirm accepted/row count matches Upload rows before moving on.
3. After all uploads, go to anjoman.ai/dashboard/submit and in the Pool Material section submit eligible entries after the epoch flip.
4. Held/not-selected rows above are not uploaded. Re-probe MACRO/METRIC/TX/SUPPLY traps after a test-USDC top-up for a wave 4.

## SHA-256 of upload files

- `upload-ACADEMIC_SEARCH_GENERAL.jsonl` (1 rows) `167f54144e7d50f5d5734add50df15f7fbb8695e2922195c203027a6f321071f`
- `upload-CRYPTO_PRICE_USD.jsonl` (8 rows) `cdc66c4c480d9a20a65ddab885079bb91fb64abe1c88469de31c12b0459907c6`
- `upload-CRYPTO_TRANSFER_VERIFY_GENERAL.jsonl` (2 rows) `2cc777345fd8bb8f7c6ba7aa6b600bcabbdbe7a0b3c7218c82d397322a9ec6d0`
- `upload-CURRENCY_EXCHANGE_CONVERT.jsonl` (6 rows) `e4938b068eccb3f869f0de3ae2f420454f69260e2c3315c05db5a2810346a3de`
- `upload-CVE_LOOKUP_CVSS.jsonl` (2 rows) `93a88501f6d6dc75dc31bf3ac74770019c68468df6946086a02d8433f768bafb`
- `upload-EVENT_OUTCOME_RESOLUTION_GENERAL.jsonl` (4 rows) `7723b7b3ba5bd40f7291fa48a4121b2148714cec2151d1cfc1f52b1ff66c5621`
- `upload-FACT_CHECK_GENERAL.jsonl` (2 rows) `0d6db76f9337648cfa07c753c404e6051c67ee63428c1be67eda1ddf5ca41280`
- `upload-FX_NOW_CAD.jsonl` (1 rows) `227aed3086ac5da22201d4672cfcfd175c63f6201a8c61acbb567df58215414a`
- `upload-FX_NOW_EUR.jsonl` (1 rows) `9b55df518fb49684b6db1c3e6d31e648499c2c363269d133b4e5ef21cdd8eecd`
- `upload-FX_NOW_SEK.jsonl` (1 rows) `c0409a162d04d933075708666fac3ebccf4c5808ced9e4f5065700dc515a7826`
- `upload-GAME_RESULT_GENERAL.jsonl` (5 rows) `97814ba61db557dbd39b16fd06c49a9407815ed858f4f961777f58be612695eb`
- `upload-IP_GEOLOCATION_GENERAL.jsonl` (1 rows) `3b1b80d1c1d146c97a38001bf0637ea8ce65dff29631243ec19284a54ff9471e`
- `upload-LANGUAGE_TRANSLATION_GENERAL.jsonl` (6 rows) `067392b3ef30fd6f13148a18ccd3ee071c878137c873f89867c50fb8656960c2`
- `upload-QUESTION_ANSWERING_GENERAL.jsonl` (6 rows) `37c37f735f21233df1ec867bb2b51c28a21ce4a271391324016355151d1da971`
- `upload-SANCTIONS_SCREENING_MATCH_GENERAL.jsonl` (4 rows) `b592c894c008e2cc39f55f368ef3a5b648e3b99b555abca82551db4632e309df`
- `upload-SENTIMENT_ANALYSIS_GENERAL.jsonl` (9 rows) `24c618af66d9a4798153d640f58a0859262458efa38da2dc89dec81dddb7bf4b`
- `upload-SPORTS_SCORE_GENERAL.jsonl` (3 rows) `da4509c214f3902d756d4ec51d44c454b3e126385ca5ce381472ffbe9730fd77`
- `upload-STOCK_PRICE_US_EQUITY.jsonl` (1 rows) `07eb10f5f1708537df60a821f050ae77527ff079f2e571bdf3ed54d7fe653b8d`
- `upload-TEXT_CLASSIFICATION_GENERAL.jsonl` (8 rows) `010ff4f6185425a9821b7628230732c24972ed2d3d590210fb8d898758021340`
- `upload-THREAT_IP_REPUTATION_GENERAL.jsonl` (1 rows) `b8faaa6ed8fb59cd21990c2b0ad352033454350e919f7691a46d984222e6a3d5`
- `upload-URL_SAFE_GENERAL.jsonl` (2 rows) `df59c368d27a38ca2f1dd969210bbf5d6b1c316eb2f989df8761a64647e1af26`
- `upload-VALIDATOR_PERFORMANCE_VERIFY_GENERAL.jsonl` (5 rows) `8f94455cf646bbb472673f711b9dad6e3aca5e9bcc642712f489a13b7423a2a4`

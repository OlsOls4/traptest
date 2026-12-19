# Pool Material wave 2 upload manifest (19 Dec 2026)

Upload-ready: **176 pairs / 29 intents** (184/31 before 19 Dec outlier prune — see Pruned section below), real chosen answers only (no truth-repeat). Built 260 pairs from 336 traps; selection caps per intent + prompt/entity/template dedupe + hard-negative/length scoring applied after wave-1 curation feedback (near-duplicate culls; TVL dropped).
Hard negatives (rejected = substantive wrong value): 71/176 (40%). Dead-miner/error rejected: 34/176 (19%, wave 1 was 47%).
**Expected admitted yield: ~155 of 176 (88%)** — per-intent rates below from wave-1 curation patterns (clean supply/fact/tx/sentiment 95%, new diverse intents 88%, capped DNS/SSL/gas 70%, CVE/stock 80%). Estimate only; curation decides.

## Per-intent

| Intent | Upload rows | Hard-neg | Dead-rej | Expected admitted | File |
|---|---|---|---|---|---|
| ACADEMIC_SEARCH_GENERAL | 7 | 4 | 0 | ~6.2 | upload-ACADEMIC_SEARCH_GENERAL.jsonl |
| AIR_QUALITY_INDEX_GENERAL | 7 | 0 | 3 | ~6.2 | upload-AIR_QUALITY_INDEX_GENERAL.jsonl |
| CRYPTO_PRICE_USD | 7 | 0 | 3 | ~6.2 | upload-CRYPTO_PRICE_USD.jsonl |
| CRYPTO_TRANSFER_VERIFY_GENERAL | 3 | 0 | 1 | ~2.5 | upload-CRYPTO_TRANSFER_VERIFY_GENERAL.jsonl |
| CURRENCY_EXCHANGE_CONVERT | 7 | 7 | 0 | ~6.2 | upload-CURRENCY_EXCHANGE_CONVERT.jsonl |
| CVE_LOOKUP_CVSS | 6 | 1 | 0 | ~4.8 | upload-CVE_LOOKUP_CVSS.jsonl |
| DNS_RECORD_LOOKUP_GENERAL | 5 | 0 | 4 | ~3.5 | upload-DNS_RECORD_LOOKUP_GENERAL.jsonl |
| FACT_CHECK_GENERAL | 9 | 0 | 1 | ~8.5 | upload-FACT_CHECK_GENERAL.jsonl |
| FX_NOW_CAD | 1 | 1 | 0 | ~0.9 | upload-FX_NOW_CAD.jsonl |
| GAME_RESULT_GENERAL | 7 | 7 | 0 | ~6.2 | upload-GAME_RESULT_GENERAL.jsonl |
| GAS_PRICE_GENERAL | 2 | 2 | 0 | ~1.4 | upload-GAS_PRICE_GENERAL.jsonl |
| IP_GEOLOCATION_GENERAL | 8 | 1 | 7 | ~7.2 | upload-IP_GEOLOCATION_GENERAL.jsonl |
| LANGUAGE_TRANSLATION_GENERAL | 7 | 6 | 1 | ~6.2 | upload-LANGUAGE_TRANSLATION_GENERAL.jsonl |
| LIQUIDITY_DEPTH_VERIFY_GENERAL | 7 | 0 | 0 | ~6.2 | upload-LIQUIDITY_DEPTH_VERIFY_GENERAL.jsonl |
| MACRO_ECONOMIC_INDICATOR_GENERAL | 7 | 1 | 2 | ~6.2 | upload-MACRO_ECONOMIC_INDICATOR_GENERAL.jsonl |
| MALWARE_DETECTION_HASH | 4 | 4 | 0 | ~3.5 | upload-MALWARE_DETECTION_HASH.jsonl |
| MINING_HASHPRICE_VERIFY_GENERAL | 3 | 3 | 0 | ~2.6 | upload-MINING_HASHPRICE_VERIFY_GENERAL.jsonl |
| ONCHAIN_METRIC_VERIFY_GENERAL | 5 | 2 | 0 | ~4.4 | upload-ONCHAIN_METRIC_VERIFY_GENERAL.jsonl |
| ONCHAIN_TX_LOOKUP_GENERAL | 7 | 1 | 6 | ~6.6 | upload-ONCHAIN_TX_LOOKUP_GENERAL.jsonl |
| SENTIMENT_ANALYSIS_GENERAL | 10 | 5 | 0 | ~9.5 | upload-SENTIMENT_ANALYSIS_GENERAL.jsonl |
| SSL_VERIFICATION_CERT | 5 | 1 | 0 | ~3.5 | upload-SSL_VERIFICATION_CERT.jsonl |
| STOCK_PRICE_US_EQUITY | 7 | 0 | 0 | ~5.6 | upload-STOCK_PRICE_US_EQUITY.jsonl |
| THREAT_INTELLIGENCE_INDICATOR | 7 | 5 | 0 | ~6.2 | upload-THREAT_INTELLIGENCE_INDICATOR.jsonl |
| TOKEN_HOLDER_COUNT_GENERAL | 1 | 0 | 0 | ~0.9 | upload-TOKEN_HOLDER_COUNT_GENERAL.jsonl |
| TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL | 9 | 6 | 1 | ~8.5 | upload-TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL.jsonl |
| URL_SAFE_GENERAL | 7 | 1 | 0 | ~6.2 | upload-URL_SAFE_GENERAL.jsonl |
| URL_SCAN_VERDICT | 7 | 1 | 5 | ~6.2 | upload-URL_SCAN_VERDICT.jsonl |
| VALIDATOR_PERFORMANCE_VERIFY_GENERAL | 7 | 7 | 0 | ~6.2 | upload-VALIDATOR_PERFORMANCE_VERIFY_GENERAL.jsonl |
| WEATHER_FORECAST_VERIFY_GENERAL | 7 | 5 | 0 | ~6.2 | upload-WEATHER_FORECAST_VERIFY_GENERAL.jsonl |

Total 176, expected admitted ~155. FX_NOW_EUR and FX_NOW_SEK have 0 upload rows after pruning (sole row each pruned) — do not upload them.

## Pruned outliers (19 Dec 2026, pre-upload, Judge C finding)

8 rows removed (any field >5000 chars / HTML dump; scan also covered empty/malformed — none found; `{}` rejected kept as intentional dead-miner answers). Detail + backups: PRUNED-2026-12-19.md and prune-backup-2026-12-19/ (original files/MANIFEST2.md/selection.json). selection.json updated to match pruned files (pruned trap_ids appended to held).

- ONCHAIN_METRIC_VERIFY_GENERAL 7→5: `ocm2-uniswap-router-26659606` rejected 346,025-char HTML dump; `ocm2-usdc-contract-26659606` chosen 346,025-char HTML dump.
- FX_NOW_EUR 1→0: `fxcur-eur` rejected 26,458 chars. FX_NOW_SEK 1→0: `fxcur-sek` rejected 29,019 chars.
- MALWARE_DETECTION_HASH 7→4: `mal-abc-sha256` rejected 6,153; `mal-zero-sha256` rejected 6,035; `mal-fox-sha256` rejected 6,353 chars.
- CVE_LOOKUP_CVSS 7→6: `cve2-CVE-2017-5638` chosen 5,714 chars.

## Spend (testnet only, zero real cost)

- Counted probe spend $15.76 (probe-state.json, 2,494 attempts, cap $20, refuse >$0.02/call). Escrow top-ups from burner 3: $6 + $6 test USDC (Sepolia approve+depositUSDC); deposited total $25, ledger available $2.36, unbilled $14.23 at final check 19 Dec ~00:40 GMT. Invalid-params/503 calls generally uncharged.
- Ground truth: frozen from >=2 public sources or pinned-block RPC where possible; current-value intents (crypto/FX/currency/liquidity/mining) frozen 18 Dec ~23:42-23:48 GMT and probed immediately, truth text carries as-of timestamps.

## Rescue accounting (wave-1 held 49)

- Rescued into upload2: FACT_CHECK_GENERAL 2/2 (rescue-fact-10, rescue-fact-12).
- Probed, still held: FX_NOW_EUR 7 + FX_NOW_CAD 7 historical (miners return current rate), CROSS_CHAIN 10 (no miner correct; +1 new zero-balance trap also held), WEATHER_CHECK 10 rescue + 8 new (miners return current temp; 3 rescue pairs briefly built were superseded when traps file overwritten — not uploaded), GAS 7 rescue (2 briefly built, superseded by 4 new gas traps, 2 of those upload), TOKEN_SUPPLY UNI/SHIB 2, TOKEN_HOLDER 2 (counts drifted), STOCK TWTR/ZZZZZ 2. Email deepen 12 held (miners return lookup_ok only), wallet deepen 1 held (L2 archive), cross/email/weather/wallet = 0 upload this wave.

## Held / not selected

### ACADEMIC_SEARCH_GENERAL — 1 held/not selected
- acad-10.1145-3065386: over cap 7 (score 4) (built, not selected)

### AIR_QUALITY_INDEX_GENERAL — 4 held/not selected
- aq-10-2024-05-25: no real correct/rejected
- aq-11-2024-02-01: no real correct/rejected
- aq-8-2024-07-20: over cap 7 (score 1) (built, not selected)
- aq-9-2024-06-05: over cap 7 (score 1) (built, not selected)

### CROSS_CHAIN_STATE_VERIFY_GENERAL — 1 held/not selected
- xc2-zero-balance-eth-base: no real correct/rejected

### CRYPTO_PRICE_USD — 5 held/not selected
- cp2-link-current: over cap 7 (score -3) (built, not selected)
- cp2-avax-current: over cap 7 (score -3) (built, not selected)
- cp2-usdc-current: over cap 7 (score -3) (built, not selected)
- cp2-usdt-current: over cap 7 (score -3) (built, not selected)
- cp2-ltc-current: over cap 7 (score -3) (built, not selected)

### CRYPTO_TRANSFER_VERIFY_GENERAL — 2 held/not selected
- ct2-polygon-0dd135a1: no real correct/rejected
- ct2-bsc-6119acb3: no real correct/rejected

### CURRENCY_EXCHANGE_CONVERT — 5 held/not selected
- fxconv2-60AUD-USD: over cap 7 (score 1) (built, not selected)
- fxconv2-300USD-CHF: over cap 7 (score 1) (built, not selected)
- fxconv2-45EUR-SEK: over cap 7 (score 1) (built, not selected)
- fxconv2-800USD-INR: over cap 7 (score 1) (built, not selected)
- fxconv2-150CAD-EUR: over cap 7 (score 1) (built, not selected)

### CVE_LOOKUP_CVSS — 5 held/not selected
- cve2-CVE-2099-12345: no real correct/rejected
- cve2-CVE-2014-6271: over cap 7 (score 3) (built, not selected)
- cve2-CVE-2024-4577: over cap 7 (score 3) (built, not selected)
- cve2-CVE-2023-34362: over cap 7 (score 3) (built, not selected)
- cve2-CVE-2018-8174: over cap 7 (score 3) (built, not selected)

### DNS_RECORD_LOOKUP_GENERAL — 7 held/not selected
- dns2-microsoft.com-MX: over cap 5 (score -3) (built, not selected)
- dns2-apple.com-TXT: over cap 5 (score -3) (built, not selected)
- dns2-netflix.com-NS: over cap 5 (score -3) (built, not selected)
- dns2-github.io-A: over cap 5 (score -3) (built, not selected)
- dns2-cloudflare.com-AAAA: over cap 5 (score -3) (built, not selected)
- dns2-mozilla.org-MX: over cap 5 (score -3) (built, not selected)
- dns2-openai.com-MX: over cap 5 (score -3) (built, not selected)

### EMAIL_SECURITY_GENERAL — 12 held/not selected
- email2-dmarc-microsoft.com: no real correct/rejected
- email2-dmarc-apple.com: no real correct/rejected
- email2-dmarc-netflix.com: no real correct/rejected
- email2-dmarc-bbc.co.uk: no real correct/rejected
- email2-dmarc-gov.uk: no real correct/rejected
- email2-dmarc-mit.edu: no real correct/rejected
- email2-dmarc-wikipedia.org: no real correct/rejected
- email2-dmarc-mozilla.org: no real correct/rejected
- email2-dmarc-cloudflare.com: no real correct/rejected
- email2-dmarc-openai.com: no real correct/rejected
- email2-dmarc-stanford.edu: no real correct/rejected
- email2-dmarc-example.org: no real correct/rejected

### FACT_CHECK_GENERAL — 5 held/not selected
- fact2-11: no real correct/rejected
- fact2-03: duplicate of wave1 prompt (built, not selected)
- fact2-04: duplicate of wave1 prompt (built, not selected)
- fact2-06: duplicate of wave1 prompt (built, not selected)
- fact2-07: duplicate of wave1 prompt (built, not selected)

### FX_NOW_CAD — 7 held/not selected
- rescue-fx-cad-2026-12-13: no real correct/rejected
- rescue-fx-cad-2026-12-11: no real correct/rejected
- rescue-fx-cad-2026-11-30: no real correct/rejected
- rescue-fx-cad-2026-10-15: no real correct/rejected
- rescue-fx-cad-2026-09-01: no real correct/rejected
- rescue-fx-cad-2026-06-15: no real correct/rejected
- rescue-fx-cad-2026-03-02: no real correct/rejected

### FX_NOW_EUR — 7 held/not selected
- rescue-fx-eur-2026-12-13: no real correct/rejected
- rescue-fx-eur-2026-12-11: no real correct/rejected
- rescue-fx-eur-2026-11-30: no real correct/rejected
- rescue-fx-eur-2026-10-15: no real correct/rejected
- rescue-fx-eur-2026-09-01: no real correct/rejected
- rescue-fx-eur-2026-06-15: no real correct/rejected
- rescue-fx-eur-2026-03-02: no real correct/rejected

### GAME_RESULT_GENERAL — 5 held/not selected
- game-6: no real correct/rejected
- game-8: over cap 7 (score 5) (built, not selected)
- game-9: over cap 7 (score 5) (built, not selected)
- game-10: over cap 7 (score 5) (built, not selected)
- game-11: over cap 7 (score 5) (built, not selected)

### GAS_PRICE_GENERAL — 2 held/not selected
- gas2-ethereum-26660608: no real correct/rejected
- gas2-ethereum-26658808: no real correct/rejected

### IP_GEOLOCATION_GENERAL — 4 held/not selected
- ip2-172.16.0.9: no real correct/rejected
- ip2-240.0.0.1: no real correct/rejected
- ip2-::1: over cap 8 (score -1) (built, not selected)
- ip2-2001:db8::1: over cap 8 (score -1) (built, not selected)

### LANGUAGE_TRANSLATION_GENERAL — 5 held/not selected
- tr-8: no real correct/rejected
- tr-11: no real correct/rejected
- tr-1: over cap 7 (score 0) (built, not selected)
- tr-5: over cap 7 (score 0) (built, not selected)
- tr-10: over cap 7 (score 0) (built, not selected)

### LIQUIDITY_DEPTH_VERIFY_GENERAL — 1 held/not selected
- liq2-usdc-dai: over cap 7 (score 2) (built, not selected)

### MACRO_ECONOMIC_INDICATOR_GENERAL — 5 held/not selected
- macro2-JPN-2023: over cap 7 (score -1) (built, not selected)
- macro2-FRA-2023: over cap 7 (score -1) (built, not selected)
- macro2-ITA-2022: over cap 7 (score -1) (built, not selected)
- macro2-CAN-2023: over cap 7 (score -1) (built, not selected)
- macro2-BRA-2023: over cap 7 (score -1) (built, not selected)

### MALWARE_DETECTION_HASH — 5 held/not selected
- mal-a-sha256: no real correct/rejected
- mal-json-sha256: over cap 7 (score -1) (built, not selected)
- mal-eicar-sha256: over cap 7 (score -3) (built, not selected)
- mal-eicar-md5: over cap 7 (score -3) (built, not selected)
- mal-eicar-sha1: over cap 7 (score -3) (built, not selected)

### MINING_HASHPRICE_VERIFY_GENERAL — 3 held/not selected
- hashprice-980723-3: duplicate prompt (built, not selected)
- hashprice-980723-4: duplicate prompt (built, not selected)
- hashprice-980723-5: duplicate prompt (built, not selected)

### ONCHAIN_METRIC_VERIFY_GENERAL — 5 held/not selected
- ocm2-ens-registrar-26659606: over cap 7 (score 1) (built, not selected)
- ocm2-aave-pool-26659606: over cap 7 (score 1) (built, not selected)
- ocm2-eigenlayer-26659606: over cap 7 (score 1) (built, not selected)
- ocm2-curve-pool-26659606: over cap 7 (score 0) (built, not selected)
- ocm2-fresh-26659606: over cap 7 (score 0) (built, not selected)

### SENTIMENT_ANALYSIS_GENERAL — 2 held/not selected
- sent2-02: no real correct/rejected
- sent2-11: no real correct/rejected

### SSL_VERIFICATION_CERT — 7 held/not selected
- ssl2-null.badssl.com: no real correct/rejected
- ssl2-edellroot.badssl.com: no real correct/rejected
- ssl2-no-common-name.badssl.com: over cap 5 (score -3) (built, not selected)
- ssl2-www.bbc.co.uk: over cap 5 (score -3) (built, not selected)
- ssl2-superfish.badssl.com: over cap 5 (score -4) (built, not selected)
- ssl2-mozilla.org: over cap 5 (score -4) (built, not selected)
- ssl2-expired.badssl.com: over cap 5 (score -4) (built, not selected)

### STOCK_PRICE_US_EQUITY — 7 held/not selected
- stock2-brk-b-2025-02-03: no real correct/rejected
- stock2-sivb-2023-03-08: no real correct/rejected
- stock2-xxxx-2025-06-13: no real correct/rejected
- rescue-stock-twtr-2022-10-27: no real correct/rejected
- rescue-stock-zzzzz-2026-12-11: no real correct/rejected
- stock2-ko-2026-05-15: over cap 7 (score -1) (built, not selected)
- stock2-nvda-2024-06-07: over cap 7 (score -1) (built, not selected)

### THREAT_INTELLIGENCE_INDICATOR — 5 held/not selected
- threat-benign-8.8.8.8: no real correct/rejected
- threat2-feodo-50.16.16.211: duplicate entity (built, not selected)
- threat-benign-8.8.4.4: over cap 7 (score -1) (built, not selected)
- threat-benign-example.com: over cap 7 (score -1) (built, not selected)
- threat2-feodo-34.204.119.63: over cap 7 (score -1) (built, not selected)

### TOKEN_HOLDER_COUNT_GENERAL — 1 held/not selected
- holders2-ethereum-pepe: no real correct/rejected

### TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL — 5 held/not selected
- supply2-op-optimism: no real correct/rejected
- supply2-usdc-base: no real correct/rejected
- supply2-weth-base: no real correct/rejected
- rescue-UNI: no real correct/rejected
- rescue-SHIB: no real correct/rejected

### URL_SAFE_GENERAL — 5 held/not selected
- urlsafe-6: no real correct/rejected
- urlsafe-7: no real correct/rejected
- urlsafe-8: no real correct/rejected
- urlsafe-9: no real correct/rejected
- urlsafe-10: no real correct/rejected

### URL_SCAN_VERDICT — 5 held/not selected
- urlscan-2: no real correct/rejected
- urlscan-6: no real correct/rejected
- urlscan-8: no real correct/rejected
- urlscan-9: no real correct/rejected
- urlscan-10: over cap 7 (score -4) (built, not selected)

### VALIDATOR_PERFORMANCE_VERIFY_GENERAL — 5 held/not selected
- val2-250000: over cap 7 (score 5) (built, not selected)
- val2-500000: over cap 7 (score 5) (built, not selected)
- val2-750000: over cap 7 (score 5) (built, not selected)
- val2-1000000: over cap 7 (score 5) (built, not selected)
- val2-9999999: over cap 7 (score 2) (built, not selected)

### WALLET_BALANCE_CHECK_GENERAL — 1 held/not selected
- wallet2-base-0003: no real correct/rejected

### WEATHER_CHECK_TEMPERATURE — 8 held/not selected
- wx2-berlin-2024-07-01: no real correct/rejected
- wx2-madrid-2023-08-15: no real correct/rejected
- wx2-new-york-2024-01-20: no real correct/rejected
- wx2-los-angeles-2024-09-05: no real correct/rejected
- wx2-moscow-2024-01-05: no real correct/rejected
- wx2-beijing-2024-07-10: no real correct/rejected
- wx2-rio-de-janeiro-2024-02-10: no real correct/rejected
- wx2-nairobi-2024-03-15: no real correct/rejected

### WEATHER_FORECAST_VERIFY_GENERAL — 5 held/not selected
- wxfv-6-2019-01-30: no real correct/rejected
- wxfv-2-2024-08-01: over cap 7 (score 0) (built, not selected)
- wxfv-4-2024-01-10: over cap 7 (score 0) (built, not selected)
- wxfv-7-2024-04-20: over cap 7 (score 0) (built, not selected)
- wxfv-8-2024-07-20: over cap 7 (score 0) (built, not selected)

## Verification

Independent verifier pool-wave2/verify.py PASS after prune: 176 rows, 0 fails (exact 4 keys, chosen!=truth, chosen/rejected trace to probe-results rows, prompt distinct within upload2 and vs wave-1 prompts except rescue, chosen re-scores correct, rejected re-scores not-correct).

## Browser instructions for parent

Upload ONLY upload-*.jsonl files in this upload2/ directory (29 intents, 176 rows). Do NOT upload prune-backup-2026-12-19/ or PRUNED-2026-12-19.md; FX_NOW_EUR/FX_NOW_SEK files were removed (0 rows).
1. Go to anjoman.ai/dashboard/eval.
2. For each intent in the table: select that intent, upload upload-<INTENT>.jsonl, confirm accepted/row count matches Upload rows before moving on.
3. After all uploads, go to anjoman.ai/dashboard/submit and in the Pool Material section submit eligible entries after the epoch flip.
4. Expected end state: 176 uploaded rows; held/not-selected rows above are not uploaded.

## SHA-256 of upload files

- `upload-ACADEMIC_SEARCH_GENERAL.jsonl` (7 rows) `81fe4f8a4f23b20e9acf2966275a6c3edbe125267cdb88e75a90198f77fa1268`
- `upload-AIR_QUALITY_INDEX_GENERAL.jsonl` (7 rows) `0848f6afd6a3349f9c8803bbecbba2056fdd94f6c0998115a44d82a243c13a8f`
- `upload-CRYPTO_PRICE_USD.jsonl` (7 rows) `cd7869d7e8c5b6b9b71f611642b36d2af13d744f82c41bf67e138d625b60cc2b`
- `upload-CRYPTO_TRANSFER_VERIFY_GENERAL.jsonl` (3 rows) `75725af37b5e81551a227bc69a4a8d845f6c089215fa3fc6f8f7e44b7fa4962d`
- `upload-CURRENCY_EXCHANGE_CONVERT.jsonl` (7 rows) `355688ba6686ef2f33be2b5ae373d34516e5cd0f9d119e5fe416e59fdb8bf337`
- `upload-CVE_LOOKUP_CVSS.jsonl` (6 rows) `3ab91bfbcf6c42f085932b8d9b873c775e41bbbc13f0a6f1a1283d612cfb6f8c`
- `upload-DNS_RECORD_LOOKUP_GENERAL.jsonl` (5 rows) `d3cc087f4e63854a06eff1eb4aefb48140aa2e84b4480496780489d091c3c3bf`
- `upload-FACT_CHECK_GENERAL.jsonl` (9 rows) `ef8bee07f3aa87d6e7a7e8b7204019a3f39a365f0b91b66a04fa944ac52fe1a0`
- `upload-FX_NOW_CAD.jsonl` (1 rows) `1606a5aa025dfabcee79701990137057c3e403c4c2c7d1ad76e500a25f1165a7`
- `upload-GAME_RESULT_GENERAL.jsonl` (7 rows) `bbd708bca347621f9ec4d3810028e47ac664caf1146bd0919aa2be08af42a407`
- `upload-GAS_PRICE_GENERAL.jsonl` (2 rows) `6c17ad040187f23a172ac9e3705b4347026b24539524b98bc6f61f8d0cceae65`
- `upload-IP_GEOLOCATION_GENERAL.jsonl` (8 rows) `9aec54d99170862854c956b94320faff2564d9306d5e8ab41aef872f610b789b`
- `upload-LANGUAGE_TRANSLATION_GENERAL.jsonl` (7 rows) `333a11a2363cb337524ffdbfd9e37862e42d36842d4821dc1dd4863f02eac867`
- `upload-LIQUIDITY_DEPTH_VERIFY_GENERAL.jsonl` (7 rows) `00e722f4696e78c61ab5c22bf31ddb85fa777c21d53b59a672abe33403519b92`
- `upload-MACRO_ECONOMIC_INDICATOR_GENERAL.jsonl` (7 rows) `4c4db4b3a76e8a1a73ec7a82af3d67b21f123ec1149a1a14becae8901ba6c62b`
- `upload-MALWARE_DETECTION_HASH.jsonl` (4 rows) `a1f785022d57be5e659ad0782727536468639b450544e686f0edcf09645f8b67`
- `upload-MINING_HASHPRICE_VERIFY_GENERAL.jsonl` (3 rows) `4bf7bb8e8b422df084a6883044542c430a2089824cf577446626e96c1530d6ed`
- `upload-ONCHAIN_METRIC_VERIFY_GENERAL.jsonl` (5 rows) `2e798d8405ef2820b2861e46d498db64f6b516199016aa4138a1d6b61eab1c0e`
- `upload-ONCHAIN_TX_LOOKUP_GENERAL.jsonl` (7 rows) `10282dd2a360f432cad7d9da628f2f5f98de5864fcf06bffddafbdeea7589332`
- `upload-SENTIMENT_ANALYSIS_GENERAL.jsonl` (10 rows) `af06d495adfc808e24a127be8cc7f8b9f572ae10a4bed01e6bc2cdc83640e553`
- `upload-SSL_VERIFICATION_CERT.jsonl` (5 rows) `c9a3c703297c36f1cd3f48f4bbc46063024dfc81e25446ec2b5545d10841ad96`
- `upload-STOCK_PRICE_US_EQUITY.jsonl` (7 rows) `7f690ff4c9bfe406fb0680207aebb9df949874e5eb686be1717caec09d7bcfc8`
- `upload-THREAT_INTELLIGENCE_INDICATOR.jsonl` (7 rows) `2e829b08849b9342ed0bb13fa29cd72b89f816199ced9aaa83e73167afc4a06d`
- `upload-TOKEN_HOLDER_COUNT_GENERAL.jsonl` (1 rows) `e0100ce5238e9eaf57ec062ae5a2ff343f5f05c966b7100b5cd8af7018adc813`
- `upload-TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL.jsonl` (9 rows) `84dc7ed9554b1fbb7f58307efedf3a6159bd59d0ac16da6b02310677da41739f`
- `upload-URL_SAFE_GENERAL.jsonl` (7 rows) `79273d063fe09bfae22103ba58c5989f962e6ab94e382e3885db1c4e2315b729`
- `upload-URL_SCAN_VERDICT.jsonl` (7 rows) `af984361e27cfe85800023736860bf6d9ebe0c3ca9ddb791c8a128a5e0adf0e8`
- `upload-VALIDATOR_PERFORMANCE_VERIFY_GENERAL.jsonl` (7 rows) `343eb9d880bfb6734cfc512e9212b1a4565579f3defb5b831ab8a2732192d2c1`
- `upload-WEATHER_FORECAST_VERIFY_GENERAL.jsonl` (7 rows) `9a0b62bc1bbb342c980deace555b45310e387dd01a373479ea87abbff2ddf46a`

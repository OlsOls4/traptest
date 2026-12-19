# Pool Material upload manifest — real-chosen only (Telegraph Part 2)

Built 18 Dec 2026 by `build_upload.py`; independently re-checked by `check_upload.py` (see `check-output.txt`). No browser/upload/spend/Discord was done for this manifest.

**Upload-ready total: 141 rows** across 19 intent files, filtered from 190 built pairs. Held back: 49 rows (45 truth-repeat chosen + 4 flagged gas rows).

| Batch | Source pairs | Upload | Held |
|---|---:|---:|---:|
| A | 48 | 46 | 2 |
| B | 39 | 22 | 17 |
| C | 43 | 27 | 16 |
| D | 60 | 46 | 14 |
| **Total** | **190** | **141** | **49** |

This matches the expected A46 B22 C27 D46 = 141 exactly; no deviation to reconcile. Note batch B `VERIFY.md` is the pre-improvement snapshot (20 truth-repeat); `IMPROVE.md` + updated `build-summary.json` supersede it (13 truth-repeat, 26 real chosen, minus the 4 flagged gas rows = 22 upload).

## Method / alignment

- Source rows are the batch `pairs-<INTENT>.jsonl` files (asserted byte-identical to the `anjoman-material/part2-pairs-*.jsonl` copies; ONCHAIN copy carries the `-mainnet` suffix). Kept rows are copied as exact source line bytes, in source order.
- Truth-repeat identification from per-pair meta, aligned to pairs-file order: batch A `pairs-<intent>.meta.json` `pairs_meta`; batch B `build-summary.json` `pair_meta`; batches C/D `pairs-<intent>.meta.json` `meta` filtered to `pair=true` entries (that list is per-trap, 12 entries, so unfiltered indexing would misalign e.g. TOKEN_HOLDER_COUNT_GENERAL).
- Alignment verified for all 190 rows: meta `trap_id` resolves to the frozen trap whose prompt equals the pair prompt at the same position; and the meta truth-repeat flag agrees exactly with the `chosen == truth` text check on every row (45 flagged = 45 text-equal, no exceptions either way).
- Additionally excluded despite real chosen: batch B `gas03-base-72185480`, `gas04-base-72182510`, `gas11-bsc-140133109`, `gas12-bsc-140130139` (chosen by truvian-onchain-truth, latest reads ignoring the pinned block, per batch B `IMPROVE.md`).

## Per-intent files

| Batch | Upload under intent | File (in this `upload/` dir) | Source rows | Upload rows | Held |
|---|---|---|---:|---:|---:|
| A | CVE_LOOKUP_CVSS | `upload-CVE_LOOKUP_CVSS.jsonl` | 12 | 12 | 0 |
| A | DNS_RECORD_LOOKUP_GENERAL | `upload-DNS_RECORD_LOOKUP_GENERAL.jsonl` | 12 | 12 | 0 |
| A | TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL | `upload-TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL.jsonl` | 12 | 10 | 2 |
| A | WALLET_BALANCE_CHECK_GENERAL | `upload-WALLET_BALANCE_CHECK_GENERAL.jsonl` | 12 | 12 | 0 |
| B | CROSS_CHAIN_STATE_VERIFY_GENERAL | `upload-CROSS_CHAIN_STATE_VERIFY_GENERAL.jsonl` | 12 | 2 | 10 |
| B | CRYPTO_TRANSFER_VERIFY_GENERAL | `upload-CRYPTO_TRANSFER_VERIFY_GENERAL.jsonl` | 10 | 10 | 0 |
| B | GAS_PRICE_GENERAL | `upload-GAS_PRICE_GENERAL.jsonl` | 12 | 5 | 7 |
| B | SSL_VERIFICATION_CERT | `upload-SSL_VERIFICATION_CERT.jsonl` | 5 | 5 | 0 |
| C | EMAIL_SECURITY_GENERAL | `upload-EMAIL_SECURITY_GENERAL.jsonl` | 5 | 5 | 0 |
| C | FX_NOW_CAD | `upload-FX_NOW_CAD.jsonl` | 8 | 1 | 7 |
| C | FX_NOW_EUR | `upload-FX_NOW_EUR.jsonl` | 8 | 1 | 7 |
| C | IP_GEOLOCATION_GENERAL | `upload-IP_GEOLOCATION_GENERAL.jsonl` | 3 | 3 | 0 |
| C | TOKEN_HOLDER_COUNT_GENERAL | `upload-TOKEN_HOLDER_COUNT_GENERAL.jsonl` | 7 | 5 | 2 |
| C | TVL_LOOKUP_GENERAL | `upload-TVL_LOOKUP_GENERAL.jsonl` | 12 | 12 | 0 |
| D | FACT_CHECK_GENERAL | `upload-FACT_CHECK_GENERAL.jsonl` | 12 | 10 | 2 |
| D | ONCHAIN_TX_LOOKUP_GENERAL | `upload-ONCHAIN_TX_LOOKUP_GENERAL-mainnet.jsonl` | 12 | 12 | 0 |
| D | SENTIMENT_ANALYSIS_GENERAL | `upload-SENTIMENT_ANALYSIS_GENERAL.jsonl` | 12 | 12 | 0 |
| D | STOCK_PRICE_US_EQUITY | `upload-STOCK_PRICE_US_EQUITY.jsonl` | 12 | 10 | 2 |
| D | WEATHER_CHECK_TEMPERATURE | `upload-WEATHER_CHECK_TEMPERATURE.jsonl` | 12 | 2 | 10 |
| | **Total** | | **190** | **141** | **49** |

## Held rows (every excluded row, with reason)

Source line = 1-based line number in the batch `pairs-<INTENT>.jsonl` file.

### CVE_LOOKUP_CVSS (batch A, source `pool-batchA/pairs-CVE_LOOKUP_CVSS.jsonl`) — 0 held, 12 upload
- none held; all rows upload.

### DNS_RECORD_LOOKUP_GENERAL (batch A, source `pool-batchA/pairs-DNS_RECORD_LOOKUP_GENERAL.jsonl`) — 0 held, 12 upload
- none held; all rows upload.

### TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL (batch A, source `pool-batchA/pairs-TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL.jsonl`) — 2 held, 10 upload
- line 6 `UNI` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 8 `SHIB` — truth-repeat chosen (chosen == truth, flagged in meta)

### WALLET_BALANCE_CHECK_GENERAL (batch A, source `pool-batchA/pairs-WALLET_BALANCE_CHECK_GENERAL.jsonl`) — 0 held, 12 upload
- none held; all rows upload.

### CROSS_CHAIN_STATE_VERIFY_GENERAL (batch B, source `pool-batchB/pairs-CROSS_CHAIN_STATE_VERIFY_GENERAL.jsonl`) — 10 held, 2 upload
- line 2 `xc02-usdc-supply-eth-arb` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 4 `xc04-weth-supply-eth-arb` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 5 `xc05-vitalik-balance-eth-base` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 6 `xc06-vitalik-balance-eth-arb` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 7 `xc07-vitalik-nonce-eth-base` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 8 `xc08-usdc-balanceof-vitalik-eth-base` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 9 `xc09-usdc-supply-polygon-eth` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 10 `xc10-usdc-code-eth-base` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 11 `xc11-weth-balanceof-vitalik-eth-op` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 12 `xc12-vitalik-balance-polygon-bsc` — truth-repeat chosen (chosen == truth, flagged in meta)

### CRYPTO_TRANSFER_VERIFY_GENERAL (batch B, source `pool-batchB/pairs-CRYPTO_TRANSFER_VERIFY_GENERAL.jsonl`) — 0 held, 10 upload
- none held; all rows upload.

### GAS_PRICE_GENERAL (batch B, source `pool-batchB/pairs-GAS_PRICE_GENERAL.jsonl`) — 7 held, 5 upload
- line 2 `gas02-ethereum-26656771` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 3 `gas03-base-72185480` — real chosen but excluded: truvian-onchain-truth latest read ignoring pinned block (batch B IMPROVE.md honesty flag)
- line 4 `gas04-base-72182510` — real chosen but excluded: truvian-onchain-truth latest read ignoring pinned block (batch B IMPROVE.md honesty flag)
- line 9 `gas09-polygon-99281289` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 10 `gas10-polygon-99278319` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 11 `gas11-bsc-140133109` — real chosen but excluded: truvian-onchain-truth latest read ignoring pinned block (batch B IMPROVE.md honesty flag)
- line 12 `gas12-bsc-140130139` — real chosen but excluded: truvian-onchain-truth latest read ignoring pinned block (batch B IMPROVE.md honesty flag)

### SSL_VERIFICATION_CERT (batch B, source `pool-batchB/pairs-SSL_VERIFICATION_CERT.jsonl`) — 0 held, 5 upload
- none held; all rows upload.

### EMAIL_SECURITY_GENERAL (batch C, source `pool-batchC/pairs-EMAIL_SECURITY_GENERAL.jsonl`) — 0 held, 5 upload
- none held; all rows upload.

### FX_NOW_CAD (batch C, source `pool-batchC/pairs-FX_NOW_CAD.jsonl`) — 7 held, 1 upload
- line 2 `fx-cad-2026-12-13` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 3 `fx-cad-2026-12-11` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 4 `fx-cad-2026-11-30` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 5 `fx-cad-2026-10-15` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 6 `fx-cad-2026-09-01` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 7 `fx-cad-2026-06-15` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 8 `fx-cad-2026-03-02` — truth-repeat chosen (chosen == truth, flagged in meta)

### FX_NOW_EUR (batch C, source `pool-batchC/pairs-FX_NOW_EUR.jsonl`) — 7 held, 1 upload
- line 2 `fx-eur-2026-12-13` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 3 `fx-eur-2026-12-11` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 4 `fx-eur-2026-11-30` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 5 `fx-eur-2026-10-15` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 6 `fx-eur-2026-09-01` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 7 `fx-eur-2026-06-15` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 8 `fx-eur-2026-03-02` — truth-repeat chosen (chosen == truth, flagged in meta)

### IP_GEOLOCATION_GENERAL (batch C, source `pool-batchC/pairs-IP_GEOLOCATION_GENERAL.jsonl`) — 0 held, 3 upload
- none held; all rows upload.

### TOKEN_HOLDER_COUNT_GENERAL (batch C, source `pool-batchC/pairs-TOKEN_HOLDER_COUNT_GENERAL.jsonl`) — 2 held, 5 upload
- line 4 `holders-base-usdc` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 7 `holders-base-aero` — truth-repeat chosen (chosen == truth, flagged in meta)

### TVL_LOOKUP_GENERAL (batch C, source `pool-batchC/pairs-TVL_LOOKUP_GENERAL.jsonl`) — 0 held, 12 upload
- none held; all rows upload.

### FACT_CHECK_GENERAL (batch D, source `pool-batchD/pairs-FACT_CHECK_GENERAL.jsonl`) — 2 held, 10 upload
- line 10 `fact-10` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 12 `fact-12` — truth-repeat chosen (chosen == truth, flagged in meta)

### ONCHAIN_TX_LOOKUP_GENERAL (batch D, source `pool-batchD/pairs-ONCHAIN_TX_LOOKUP_GENERAL.jsonl`) — 0 held, 12 upload
- none held; all rows upload.

### SENTIMENT_ANALYSIS_GENERAL (batch D, source `pool-batchD/pairs-SENTIMENT_ANALYSIS_GENERAL.jsonl`) — 0 held, 12 upload
- none held; all rows upload.

### STOCK_PRICE_US_EQUITY (batch D, source `pool-batchD/pairs-STOCK_PRICE_US_EQUITY.jsonl`) — 2 held, 10 upload
- line 11 `stock-twtr-2022-10-27` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 12 `stock-zzzzz-2026-12-11` — truth-repeat chosen (chosen == truth, flagged in meta)

### WEATHER_CHECK_TEMPERATURE (batch D, source `pool-batchD/pairs-WEATHER_CHECK_TEMPERATURE.jsonl`) — 10 held, 2 upload
- line 1 `wx-london-2022-07-19` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 2 `wx-phoenix-2023-07-15` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 3 `wx-reykjavik-2024-01-10` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 4 `wx-tokyo-2024-08-01` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 6 `wx-karachi-2024-05-25` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 7 `wx-chicago-2019-01-30` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 8 `wx-dubai-2023-08-10` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 10 `wx-mumbai-2024-04-20` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 11 `wx-toronto-2024-07-20` — truth-repeat chosen (chosen == truth, flagged in meta)
- line 12 `wx-cairo-2024-06-05` — truth-repeat chosen (chosen == truth, flagged in meta)

## Browser instructions for parent

Upload ONLY the `upload-*.jsonl` files in this directory — never the unfiltered `anjoman-material/part2-pairs-*.jsonl` sources (those still contain the held rows).

1. Go to `anjoman.ai/dashboard/eval`.
2. For each row of the per-intent table above (19 intents): select that intent, upload the named `upload-*.jsonl` file from this `upload/` directory, and confirm the accepted/row count matches the table's Upload rows for that intent before moving on.
3. `upload-ONCHAIN_TX_LOOKUP_GENERAL-mainnet.jsonl` (batch D mainnet TX pairs) uploads under intent **ONCHAIN_TX_LOOKUP_GENERAL** — the `-mainnet` suffix is only a filename guard against Part 1 confusion, not a separate intent.
4. After all 19 intent uploads, go to `anjoman.ai/dashboard/submit` and, in the Pool Material section, submit the eligible entries **after the epoch flip** (do not submit before the flip if eligibility has not yet rolled over).
5. Expected end state: 141 uploaded rows total (A46 B22 C27 D46); the 49 held rows listed above are not uploaded.

## SHA-256 of upload files

- `upload-CVE_LOOKUP_CVSS.jsonl` (12 rows) `56cff1e20f270ff18e684c801a2f65ffb250d05d7935b09e8960e5082da6c72a`
- `upload-DNS_RECORD_LOOKUP_GENERAL.jsonl` (12 rows) `9d3e78d36b39311f4a521a65208979d754edc5f14521e977a2a132ccd747216d`
- `upload-TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL.jsonl` (10 rows) `d8e8f5fc58d806d9f1a075d6465ef5caadd352f1f88a1cf87951ae154ad2412b`
- `upload-WALLET_BALANCE_CHECK_GENERAL.jsonl` (12 rows) `2494911a7a2b6eddbb94fcd54dd8cbbfe1ecfccbe1d03882a0f7c098b0aad8dc`
- `upload-CROSS_CHAIN_STATE_VERIFY_GENERAL.jsonl` (2 rows) `c6d891271aecb9fe10478f1cee52839f46af32047e5ad4ae49688fbbf76310e7`
- `upload-CRYPTO_TRANSFER_VERIFY_GENERAL.jsonl` (10 rows) `f7357d477ce6b16b89bd70baa581c0e5dfccd789cfbd689718dbe30006c9071c`
- `upload-GAS_PRICE_GENERAL.jsonl` (5 rows) `133cf15162ac798a2a0bdf223c610ba5a6e5675451f4b96690958ad93a01a5f6`
- `upload-SSL_VERIFICATION_CERT.jsonl` (5 rows) `c6eb58f031cc05c721a8f66be303356a33d221a5fb90c4974928b960fdf8422d`
- `upload-EMAIL_SECURITY_GENERAL.jsonl` (5 rows) `cabc3f3281766f7e64f585de7cec01d57354611f196d981256cbeda90093c05b`
- `upload-FX_NOW_CAD.jsonl` (1 rows) `71f928123be07b0759ee3b2a69c9d6b87f12d786e96c9db5ba11cd190940aeae`
- `upload-FX_NOW_EUR.jsonl` (1 rows) `0bc37ec53de0635e897f023e0a64e4dd5c27e81f1fe66fe8878bbfdbcf3072c8`
- `upload-IP_GEOLOCATION_GENERAL.jsonl` (3 rows) `e4204a0d68325b54b503eca7b1bb9dbc201464787a9cf8da4cf69bd0dc46830e`
- `upload-TOKEN_HOLDER_COUNT_GENERAL.jsonl` (5 rows) `5c9b66b3a62a99d66316a797fe6828ab3ecefdd092a6711604b034b25c01ac1d`
- `upload-TVL_LOOKUP_GENERAL.jsonl` (12 rows) `142c086fd587844fe4294bc996b536766fb0a344a63906330306bddd7e365cd7`
- `upload-FACT_CHECK_GENERAL.jsonl` (10 rows) `0a7abf3e6039c94bc2a452e3a23a19e28f87441235688412a1002a2c98180fdd`
- `upload-ONCHAIN_TX_LOOKUP_GENERAL-mainnet.jsonl` (12 rows) `a86c4495d1a2865f30ce805a61e26da951468396e4056f481f39e1d747ceccd0`
- `upload-SENTIMENT_ANALYSIS_GENERAL.jsonl` (12 rows) `587e36710c6e22572cd972f3393cc5e3a6daf097f0c99e4eb8ebe1593fac0783`
- `upload-STOCK_PRICE_US_EQUITY.jsonl` (10 rows) `91688c1578b8ebec5052f8865067b772699d98d2e47a833cfef41bf6fa4efb08`
- `upload-WEATHER_CHECK_TEMPERATURE.jsonl` (2 rows) `f686dfccbd7499887ffffdc356a9695136db0af8f6551bbc3bbd4d791a31e11a`

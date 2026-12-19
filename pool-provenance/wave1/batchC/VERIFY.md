# Wave 1 Pool Material batch C — VERIFY

Date: 18 Dec 2026. Deadline context: 1 Jan 2027 23:59 UTC. No browser, no uploads, no Discord, no commit/push.

## Result: 43 pairs (27 real chosen + 16 truth-repeat chosen flagged)

| Intent | Class/schema | Traps | Probe rows | Pairs | Real chosen | Truth-repeat chosen |
|---|---|---|---|---|---|---|
| FX_NOW_EUR | deterministic, param `currency`; scored `rate` EUR-per-USD, 50bps comparator | 8 | 28 | 8 | 1 | 7 |
| FX_NOW_CAD | deterministic, param `currency`; scored `rate` CAD-per-USD, 50bps | 8 | 21 | 8 | 1 | 7 |
| TVL_LOOKUP_GENERAL | judgment, param `protocol`; scored `tvl_usd` | 12 | 36 | 12 | 12 | 0 |
| TOKEN_HOLDER_COUNT_GENERAL | judgment, params `token`+`chain`; scored `holders_count` | 12 | 39 | 7 | 5 | 2 |
| IP_GEOLOCATION_GENERAL | judgment, param `ip`; scored `country`/lat/lon | 12 | 42 | 3 | 3 | 0 |
| EMAIL_SECURITY_GENERAL | judgment, params `domain`+`record_type`; scored `lookup_ok` only | 12 | 30 | 5 | 5 | 0 |

Pairs format exactly `{prompt, truth, chosen, rejected}` per row; all 43 prompts distinct.
Copied byte-identical to `~/workspace/telegraph-traptest/anjoman-material/part2-pairs-<INTENT>.jsonl`.

## Spend / ledger (testnet escrow only, zero real cost)

- Cap **$1.80**; counted spend **$1.80 exactly** (probe-state.json; every presented 402 challenge counted
  incl. failures, per-call ceiling $0.02, all challenges $0.01; 196 probe rows, 166 ok, 197 attempts —
  one TVL attempt was in flight during a service restart and is inside the counted cap).
- Ledger before: balance $10.27, available $7.97, unbilled $2.30, deposited $13.
- Ledger after: balance $10.27, available $5.61, unbilled $4.66. The $2.36 available/unbilled delta
  exceeds this batch's counted $1.80 because a parallel agent spent from the same escrow (≤$0.80 per brief).

## Frozen traps (frozen before probing, sha256)

- `traps-FX_NOW_EUR.json` ed7bd0397a8df870d9d101007c86c51a50dacf1833b90654b56313f7bde77a29
- `traps-FX_NOW_CAD.json` b3624875b0c92a1b2c852c517c668d90fab783fb4e754799717ad3d56d52a524
- `traps-TVL_LOOKUP_GENERAL.json` 29dc3d5d046ab3ab56579c8878e5bd99a7c48dc959bfa89d15030816997a2a70
- `traps-TOKEN_HOLDER_COUNT_GENERAL.json` 2d82702cd6e69162e61926c2ddd9f29b24f6ac2387c2e44327525ca62f6d4c16
- `traps-IP_GEOLOCATION_GENERAL.json` 5545fff6f0f06a4a352b5e2e9c60c10417f9490c136a517bd3d0233730600d21
- `traps-EMAIL_SECURITY_GENERAL.json` 30f3b3457cd20a116bbf5242ebecc5fcf3b69a788fd0d5218001818bb4cbf865

Truth sources:
- FX: Frankfurter (ECB) historical fixing cross-checked against ECB eurofxref-hist.xml direct
  (EUR-per-USD = 1/USD-per-EUR; CAD-per-USD = CAD-per-EUR/USD-per-EUR; agreement <0.1%).
  Dates 2026-12-18/13 (Sun, prior Fri fixing)/11, 11-30, 10-15, 09-01, 06-15, 03-02 per currency.
  exchangerate.host now requires an access key (401), so ECB direct was the second source.
  Date encoded in the `currency` param (schema has no date param) and stated in the prompt.
- TVL: DefiLlama `/tvl/{slug}` + `/protocol/{slug}` currentChainTvls (protocols list where present);
  chains via `/v2/chains` + `/v2/historicalChainTvl` last point. 10 protocols + Ethereum/Base chains.
- Token holders: Blockscout token endpoint primary (eth/base); second source Routescan
  tokenholdercount (Ethereum; definitions differ 0–9%) and Blockscout `/counters` exact (Base).
- IP: ip-api + country.is + GeoJS + ipwho.is; only IPs where all reporting sources agree on country
  kept (151.101.1.69 and 2001:4860:4860::8888 dropped: CA vs US disagreement). 10 public +
  192.168.1.1 private + 203.0.113.10 TEST-NET-3 reserved. City provider-dependent, not scored.
- Email: Cloudflare + Google DoH TXT agreeing (status + records). DMARC p=none/reject/quarantine,
  strict example.com (p=reject;adkim=s;aspf=s), no-DMARC neverssl.com, null SPF example.com
  (`v=spf1 -all`), redirect SPF gmail, -all outlook, ~all google, DKIM selector2 outlook.
  Survey of 15 domains + DKIM selectors in `email-survey.json`.

## Scoring tolerances (deterministic)

FX correct ≤0.5% (comparator 50bps), rejected >0.5% definite rate or non-answer.
TVL correct ≤2%, rejected >5% or non-answer (2–5% gap = neither).
Holders correct ≤5% of Blockscout, rejected >10% or non-answer (5–10% gap = neither; explorer
definitions differ). IP country exact; private/reserved correct only with no country claimed.
Email `lookup_ok` exact (engine strips answers to `{lookup_ok: bool}`; all 12 traps are NOERROR=true).
Rejected preference: wrong-value (hardest/smallest deviation) over non-answer.

## Miner scores (correct/total probed)

- FX EUR: praman 1/2, a1-preflight 0/8 (date-aware but inverse USD-per-EUR on every date — hard
  rejected), verifywire 0/2 (current rate, ignores date), 12 other miners 0 (date-in-currency
  rejected: contract violation / 3-letter-code errors / no compatible miner).
- FX CAD: verifywire 1/2, a1-preflight 0/8 (inverse), 0-fxmix-boc 0/3 (bad_input), others 0.
- TVL: tvl-llama-tvl 10/12 (fails both chains), nightshift-tvl 2/12 (resolves sub-protocols:
  Aave V3, Uniswap V3, Ethena USDe, EthereumPoW — wrong-value rejected), webin 1/4 (Base chain exact,
  Ethereum 0), a1-preflight 1/1 (Ethereum chain exact), finwire 0/4 (null), optivis 0/2 (null).
- Token: a1-preflight 8/12, chainwire 5/7, breadwinner 6/12, livecert 0/2, zk-holders-pro 0/3 (null),
  tok-bs-usdt-counters 0/3 (not routed). Base USDC/AERO: every miner ~13.5M/730k vs Blockscout
  16.11M/820k (Etherscan-family definition) → truth-repeat chosen vs real wrong rejected.
- IP: webin-ip-rdap 12/12, sadio 11/12 (wrong US for GitHub 140.82.121.4 in DE), ipgeo-ipapi 4/4,
  nightshift 4/4, a1/txlens 2/2, dbip 1/2 (ZZ for TEST-NET-3), countryis 0/2 (404 errors),
  geojs 1/2 (null country for 1.1.1.1). 9/12 traps: every probed miner correct → no honest rejected, no pair.
- Email: guardwire 7/7, zk-email/aegis 4/4, vulnrank 1/6 (`lookup_ok:false` on 5 NOERROR lookups —
  rejected), others 1–2/2. 5 traps unprobed and 2 probed traps all-correct when the $1.80 cap hit.

## Flags / caveats

1. **16/43 chosen are truth-repeat** (FX 14 + token 2), flagged `TRUTH_REPEAT_FLAGGED` in
   `pairs-<intent>.meta.json`. FX: no miner among 15 (EUR) / 9 (CAD) probed gives the historical
   fixing in the scored orientation — a1-preflight is date-aware but inverse; verifywire/praman give
   the current rate. Real-chosen FX coverage is 1/8 per currency (18 Dec) without truth-repeat.
   If submission quality prefers real-chosen only, drop those 16 and submit 27.
2. Email pairs are thin by construction: engine strips to `{lookup_ok: bool}`, so chosen/rejected
   carry no SPF/DMARC content even though prompt/truth do. Neverssl pair: chosen true = NOERROR
   lookup (record absent, per truth), rejected false.
3. Token/IP coverage gaps are budget/all-correct driven, not truth problems: token 5 traps have no
   rejected outside the 5–10% explorer-definition gap; IP 9 traps all-correct; email 5 traps unprobed.
   A follow-up spend (~$0.30–0.50) hunting rejected miners could add pairs there.
4. TVL/holder truths are freeze-timestamp values; chosen/rejected are real answers minutes later.

## Independent verification

`verify.py` (separate scoring/provenance path from `build_pairs.py`): **exit 0, PASS 376 FAIL 0**
(`verify-output.txt`). Checks: spend ≤ cap, traps sha256 matches probe record, pair keys exact,
prompts in frozen traps and all distinct, truth matches frozen, chosen≠rejected, chosen/rejected
provenance in raw probe rows (truth-repeat noted + flag count), chosen correct and rejected not
correct under independent scoring, anjoman copies byte-identical, secret scan clean.

## Files

- `traps-<INTENT>.json`, `probe-results-<INTENT>.json`, `pairs-<INTENT>.jsonl`,
  `pairs-<INTENT>.meta.json`, `build-summary.json`, `probe-state.json`, `email-survey.json`
- Scripts: `freeze.py` (FX/TVL/token), `freeze2.py` (IP + email survey), `freeze_email.py`,
  `probe.py`, `build_pairs.py`, `verify.py`
- No secrets in outputs (burner key read only for signing, never printed/written).

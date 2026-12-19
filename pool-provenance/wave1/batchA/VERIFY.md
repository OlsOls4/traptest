# Pool Material batch A — VERIFY (18 Dec 2026)

Independent verifier `verify.py` (separate parsing/scoring from `build_pairs.py`): **exit 0, no errors**.
It re-checks every pair against frozen traps + raw probe rows: chosen correct (or flagged truth-repeat),
rejected incorrect and from a real probe row, prompts/truth match frozen traps, no duplicate prompts,
anjoman copies byte-identical, secret scan clean (one public Google DNS TXT verification string allowlisted).

## Counts / spend
| Intent | Traps | Probe rows | Pairs | Truth-repeats | Counted spend |
|---|---|---|---|---|---|
| CVE_LOOKUP_CVSS | 12 | 36 | 12 | 0 | $0.36 |
| TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL | 12 | 36 | 12 | 2 (UNI, SHIB) | $0.36 |
| WALLET_BALANCE_CHECK_GENERAL | 12 | 39 | 12 | 0 | $0.39 |
| DNS_RECORD_LOOKUP_GENERAL | 12 | 39 | 12 | 0 | $0.39 |
| **Total** | 48 | 150 | **48** | 2 | **$1.50 counted (cap)** |

Counted spend charges every failed ask $0.01 per instructions. Ledger evidence: before balance $5.27 /
available $5.27 / unbilled $0; after balance $5.27 (epoch 220 unsettled) / available $4.13 / unbilled $1.14
= exactly the 114 successful calls — the 36 failed asks did not settle on escrow. One extra CVE call may
have been in flight when the serial prober was killed to parallelise; it is inside the counted cap either way.
Shared escrow: batch B may also spend from this account; unbilled matched batch A successes at final check.

## Ground truth (frozen before probing, sha256 in each traps file)
- CVE: NVD API primary CVSS v3.1 (secondary where no primary: CVE-2025-29927, CVE-2025-32433), CVE.org
  cross-check recorded. Mix CRITICAL/HIGH/MEDIUM/LOW, Log4Shell, 2025 CVEs, disputed CVE-2025-24813
  (NVD primary 9.8 vs secondary 10.0), nonexistent CVE-2026-999999. No NONE-severity CVE found in NVD
  2025-01-01..2025-04-01 search (0 results).
- Token supply / wallet: pinned blocks Ethereum 26659772, Base 72185726, Arbitrum 534576807,
  Sepolia 12365171; ≥2 agreeing public RPCs per value (raw values in traps files). Tolerance 0.5%
  relative (miners answer near-current; wrong scale/circulating-vs-total fails).
- DNS: Cloudflare + Google DoH agreeing, queried 2026-12-18T21:01:41Z; exact boolean. Includes null-MX
  example.com, no-record CAA/SRV/CNAME, NXDOMAIN-style subdomain.

## Per-miner scores (correct/total)
- CVE: a1-preflight 12/12, verireceipt 9/12 (10.0 vs 9.8 on disputed CVE; 2 errors), cve-osv 0/12
  (null score, severity-only, sometimes wrong severity).
- Token: a1-preflight 10/12 (UNI/SHIB circulating supply, not total), verireceipt 0/12
  ("unsupported chain: ethereum at block N" — pinned-block param breaks its parser),
  supply-coingecko 0/12 (constant 122,314,364.20 for every token it answered).
- Wallet: a1-preflight 12/12, verireceipt 12/12, trustgate-wallet-balance 0/12 (all errors),
  bal-bs-eth-vitalik 0/3 extra probes (errors).
- DNS: a1-preflight 12/12, guardwire-dns-record-lookup 12/12, dns-cf-a 0/12 (all errors),
  telegraph-verity-intelligence 3/3 extra probes.

## Flags
- Truth-repeat chosen (flagged, last resort): UNI and SHIB token supply — no miner gave total supply
  (preflight gave circulating; coingecko constant/error). Rejected are real wrong miner answers.
- Wallet + DNS rejected are all real non-answers (dead miners trustgate / dns-cf-a error on every trap);
  no wrong-value rejected exists in probe data. Extra probes (verity DNS 3/3 correct, bal-bs wallet
  errors) did not upgrade these. Pairs still discriminate correct vs non-answer; parent may spend more
  later hunting wrong-value miners for these two intents.
- CVE rejected mostly severity-only/no-score (cve-osv) plus 3 non-answers; one hard negative
  (verireceipt 10.0 vs NVD-primary 9.8).
- Token rejected mostly supply-coingecko's constant wrong value; UNI rejected is preflight circulating
  supply (hard negative).
- Unserved/broken miners: trustgate-wallet-balance, dns-cf-a, bal-bs-eth-vitalik (errors only);
  verireceipt token-supply parser rejects pinned-block phrasing.

## Files
- pool-batchA/: traps-<intent>.json, probe-results-<intent>.json, pairs-<intent>.jsonl,
  pairs-<intent>.meta.json, freeze.py/freeze_rest.py, probe.py/probe_extra.py, build_pairs.py, verify.py
- Copies: ~/workspace/telegraph-traptest/anjoman-material/part2-pairs-<intent>.jsonl (not committed)

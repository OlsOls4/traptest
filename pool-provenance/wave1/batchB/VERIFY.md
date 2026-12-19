# Wave 1 Pool Material batch B — VERIFY

Date: 18 Dec 2026. Deadline context: 1 Jan 2027 23:59 UTC. No browser, no uploads, no Discord, no commit/push.

## Result: 39 pairs (19 real chosen + 20 truth-repeat chosen flagged)

| Intent | Class/schema | Traps | Probe rows | Pairs | Real chosen | Truth-repeat chosen |
|---|---|---|---|---|---|---|
| CRYPTO_TRANSFER_VERIFY_GENERAL | judgment, no input schema (free-form top-level `query`) | 12 | 36 | 10 | 8 | 2 (ct06, ct08 Sepolia) |
| CROSS_CHAIN_STATE_VERIFY_GENERAL | judgment, params `reference`+`chains` (strings, ≤256B) | 12 | 40 | 12 | 1 (xc03) | 11 |
| GAS_PRICE_GENERAL | judgment, param `chain`; scored `gas_price_gwei` | 12 | 36 | 12 | 5 | 7 |
| SSL_VERIFICATION_CERT | deterministic, param `host`; scored `certificate_valid` | 12 | 40 | 5 | 5 | 0 |

Pairs format exactly `{prompt, truth, chosen, rejected}` per row. All 39 prompts distinct.
Copied to `~/workspace/telegraph-traptest/anjoman-material/part2-pairs-<INTENT>.jsonl` (identical bytes).

## Spend / ledger (testnet escrow only, zero real cost)

- Cap for this batch: **$1.50**. Counted spend: **$1.50 exactly** (every presented 402 challenge counted, incl. failures; per-call ceiling $0.02, all challenges were $0.01).
  - Crypto $0.36, Cross $0.40 (incl. $0.04 extra), Gas $0.34, SSL $0.40 (incl. $0.04 extra).
  - 152 probe rows total (144 main + 8 extra targeted). 11 unpaid shape/smoke probes (HTTP 400/402, no payment) $0.
- Ledger before probing: balance $5.27, available $4.13, unbilled $1.14.
- Ledger after probing: balance $5.27, available $2.97, unbilled $2.30.
  - Available/unbilled deltas do **not** isolate this batch: batch A was spending from the same escrow in parallel and epochs settle in batches. The $1.50 figure is this batch's own challenge-counted spend (probe-state.json).

## Frozen traps (frozen before probing, sha256)

- `traps-CRYPTO_TRANSFER_VERIFY_GENERAL.json` 222e431de1a00c86999fb2ec65302d2195986b6415c9dfac64d4536542c00b94 (frozen 2026-12-18T20:54:54Z)
- `traps-CROSS_CHAIN_STATE_VERIFY_GENERAL.json` 98a00c93986eb0a89ff7a992317115f2e84be0689da3b44ddc08eeee53568ab1 (20:56:51Z)
- `traps-GAS_PRICE_GENERAL.json` 5fda9686d0f2068efe1de1da61c1afaeb099b9024c2fcaf842b36a13db577365 (20:57:48Z)
- `traps-SSL_VERIFICATION_CERT.json` 35c305980720c531236f5891a90830148a16e6644a4d57e89bfa0dd7cbc10ac6 (21:22:28Z; refrozen pre-probe after replacing two timeout-only badssl hosts with verifiable hosts)

Truth sources:
- Crypto: immutable tx+receipt from 2 public RPCs per chain (drpc/cloudflare-eth, base.org/base.drpc, sepolia.drpc/tenderly). Cases: plain eth/base/sepolia, ERC20 eth/base, reverted eth, contract creation eth/sepolia, zero-value, self-transfer, nonexistent hash (null on 2 RPCs), wrong-chain (Base hash asked on Ethereum, null on 2 Eth RPCs).
- Cross-chain: pinned-block reads (pins = latest−30 at freeze: eth 26659736, base 72185159, arb 534576395, op 161014288, polygon 99281232, bsc 140132897), 2 RPCs per chain exact agreement. USDC/WETH totalSupply, balances, nonce, balanceOf, code length, same-address WETH base vs optimism.
- Gas: pinned blocks (latest−30 and latest−3000 × ethereum/base/arbitrum/optimism/polygon/bsc); truth = baseFeePerGas + eth_feeHistory 50th-percentile reward, 2 RPCs exact agreement. Prompt asks "at block N"; chain param encoded the pinned block (schema allows only `chain`). BSC baseFee=0, truth = median priority 0.05 gwei. Polygon baseFee was exactly 250 gwei on both RPCs.
- SSL: live verified handshake (python ssl, system trust) + openssl s_client verify code/issuer/dates at freeze; crt.sh attempted per host (mostly 502/unavailable at freeze, recorded per trap; earlier google/github queries returned entries). Hosts: google/github/example/wikipedia valid; expired/self-signed/wrong.host/untrusted-root badssl + expired-rsa-dv.ssl.com invalid; **revoked.badssl.com currently serves a valid cert** (verified true, Let's Encrypt, exp Feb 2027) — livecert said false, nightshift true; sha256.badssl valid; nonexistent .invalid false. badssl = designed test endpoints.

## Miner scores (mean fraction of deterministic points; see probe-results-*.json `scored`)

- Crypto: livecert 0.847, txlens 0.847, ctx-cg 0.000 (returns ETH USD price / {}). Sepolia traps: both strong miners refuse/not-found (unsupported chain) → truth-repeat chosen.
  No pair ct04/ct10: all answering miners correct, no honest rejected.
- Cross: zk-xstate-ledger 0, livecert 0, xchain-worm-ops2 0 (all error/refusal: "needs bridge message hash/GUID", "global block selector cannot override per-chain heights"); extra zk-xstate-general 0.25 over 4 totalSupply traps — exact both values at pinned blocks on xc03 (real chosen), refused others ("name exactly one token/address"). Hence 11 truth-repeat chosen vs real refusal rejected.
- Gas: paydate 0.375, a1-preflight 0 (gas_price_gwei null), gas-polygon 0. Paydate exact on arbitrum/optimism (priority ≈0), base-fee-only on ethereum gas01 (0.105189355 vs truth 0.115189355, within 10%, real chosen), unsupported/null elsewhere → 7 truth-repeat.
- SSL: nightshift-ssl 1.000 (12/12), livecert 0.917 (wrong only on revoked.badssl), ssl-crtsh 0 (all error), extra ssl-ssllabs-google 0 (4/4 no verdict, IN_PROGRESS/DNS) → rejected on 4 invalid hosts. No pair on 7 hosts where all answering miners were correct. Engine strips SSL answers to `{certificate_valid: bool}` for nightshift/livecert — pair texts are correspondingly thin but real.

Scoring tolerances: crypto status/addresses/block/value exact (ETH-decimal equivalent accepted); cross exact integer or exact Decimal-scaled (1e6/1e18) value per chain; gas correct within max(2%, 0.001 gwei), partial within max(10%, 0.005); SSL boolean exact (hostname stripped before keyword verdict so badssl names can't leak the answer).

## Truth-repeat flag (parent decision point)

20/39 chosen are truth-repeat (chosen == truth), used only where no real miner answer was (near-)correct and a real wrong/refusal rejected exists, per brief's last-resort rule. They are identified per trap in `build-summary.json` (`chosen_slug: TRUTH_REPEAT_FLAGGED`) and listed in the table above. If submission quality prefers real-chosen only, drop those 20 and submit 19; coverage then: crypto 8, cross 1, gas 5, ssl 5.

## Independent verification

`verify.py` (separate scoring/provenance path from `build_pairs.py`): **exit 0, 240 PASS, 0 FAIL** (`verify-output.txt`).
Checks: spend ≤ cap, 12 traps/intent, traps sha256 matches probe record, ≥36 rows/intent, pair keys exact, prompts are frozen trap prompts and all distinct, chosen≠rejected, chosen/rejected provenance chunks found in raw probe answers (truth-repeat chosen noted, not provenance-checked), chosen contains truth markers (sender+block / both exact cross values / gas within 10% / SSL verdict).

## Files

- `traps-<INTENT>.json`, `probe-results-<INTENT>.json` (raw answers + scored), `pairs-<INTENT>.jsonl` in this directory.
- Scripts: `freeze.py`/`freeze2.py`/`freeze3.py`/`freeze4.py` (split so refreezes couldn't overwrite frozen intents), `probe.py`, `extra_probe.py`, `build_pairs.py`, `verify.py`; logs `probe-*.log`; `probe-state.json`, `build-summary.json`.
- No secrets in any output file (burner key read only for signing, never printed/written).

## Flags / caveats

1. Cross-chain intent as served is bridge-message shaped; pinned state-read prompts mostly get refusals — pairs discriminate refusal vs exact state, but real-chosen coverage is 1/12 without truth-repeat.
2. Gas schema has no block param; pinned block was encoded in the `chain` string — some miners then reject the chain as unsupported. That is recorded in params_sent per row.
3. SSL crt.sh was 502 for most hosts at freeze; truth rests on two handshake methods (python ssl + openssl), CT recorded where available.
4. Cross/gas pinned blocks will age; truth values are frozen in traps/pairs, chosen/rejected are real answers at probe time.

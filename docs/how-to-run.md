# TrapTest — how to run (reviewer guide)

Audience: a Telegraph Season II judge/reviewer reproducing TrapTest from
scratch. **Live build, 6 Nov 2026, corrected re-score 8 Nov 2026: the full
scored run is done — 12 frozen traps × 5 providers, 60 rows,
`results-live/full-run-2026-11-06.json` (`data_kind: LIVE`, strict
original) and `results-live/results-corrected-2026-11-08.json` (corrected:
Truvian 4/12, TxLens 2/12), rendered at `docs/leaderboard/`.** Mock
fixtures exist only in `tests/` (framework testing, labelled MOCK, never
event evidence).

## 0. What this is, in one paragraph

TrapTest (Evaluator-led, Telegraph Hackathon Season II, 1 Nov–1 Dec 2026)
buys fixed trap transaction queries — queries whose ground truth is known
in advance — from competing `ONCHAIN_TX_LOOKUP_GENERAL` providers on testnet,
scores each answer pass/fail against that truth, and publishes a
leaderboard that re-ranks providers. A provider that returns a stale or
wrong answer is shown failing, not hidden. That failure-on-screen is the
point of the entry: it is the thing that proves whether the ranking
itself can be trusted.

## 1. Prerequisites (zero cost)

- Python 3.12. Create a venv first — system Python has no
  `eth-account` (and no pytest), so the suite fails on a bare
  interpreter (146 tests, 6 `eth_account` errors):
  ```bash
  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
  ```
  Every command below uses `.venv/bin/python` (or `source
  .venv/bin/activate` first). `requirements.txt` pins
  `eth-account==0.14.0` (which `traptest/x402.py` imports for
  signing) and `pytest==9.2.0` (the test runner). No API keys, no
  account, no hosting.
- `curl` — the live engine transport defaults to curl
  (`traptest/harness.py` `curl_transport`): urllib truncates the live
  catalogue, while curl fetches it whole. Tests inject a fake transport,
  so curl is only needed for the live loop.
- A browser (for the static leaderboard page).
- For the LIVE loop only: a burner wallet holding Telegraph's accepted
  test USDC (`0xcc194e1a843B658526D0D5C431f670028582Ae17` on Ethereum
  Sepolia, self-minted via the token's open mint — no Telegraph faucet
  exists) plus a little Sepolia ETH for the one-time mint, **deposited
  into the Telegraph escrow ledger** (see §4 step 3 — the live 402
  pays from the pre-funded escrow balance, not from the wallet), and
  network access to `https://devnode.telegraphprotocol.com/engine`.
  No card, purchase, bridge, or mainnet spend is ever required or used.
  The 6 Nov run used burner 3
  (`0x170DfA67D1e37915d8130eaB9bD3b0a4E115f0C0`); its key is
  local-only (`.burner3.key`, mode 600, never committed) — a reviewer
  re-running the loop funds their own burner the same way.

## 2. Prep checks that work today (no Telegraph purchase)

```bash
# From ~/workspace/telegraph-traptest/
.venv/bin/python -m unittest discover -s tests -v
# Expected: 232 tests pass (scoring strictness + ranking + gates +
# parametrised-runner guards: no-overwrite, missing-key, dry-run,
# append-without-duplicates — plus the escrow suite in
# tests/test_escrow.py, 27 tests on the only rail that works on the
# live 402). `pytest tests/ -q` runs the same suite.
# These tests use MOCK fixtures and are NOT event evidence.

# Leaderboard (LIVE data — the 6 Nov 2026 run, 60 rows):
cd docs/leaderboard
python3 -m http.server
# Open http://localhost:8000/
```

What to check on the live page: the verdict strip (Truvian 4/12 vs TxLens 2/12
— a two-trap margin on n=12, evidence not a proven gap), the ranking order
(pass rate, then traps run, then lower cost), the corrected table beside the
strict original (Truvian 3/12), the per-trap field table, the `FAIL` rows
(TxLens fails 10 traps on a wrong `status` — it answers `not_found` for
every mined tx; Truvian fails 8, six of them only on a missing `status`
for confirmed txs), and the unservable providers listed at 0/12 served with
their returned error strings (LiveCert 503 on all 12; Sigil HTTP 500 upstream
404; OnChain Intel HTTP 500 upstream 400). Then check the expansion section
below it (ChainWire 11/12, Truvian 2/12, TxLens 2/12 — a separate measure,
not combined with the frozen set).

## 3. Judge path — verify in 60 seconds (no spend), replay in ~15 min (testnet)

1. **Verify first — no spend. Stop here if you only want to verify.**
   Run the §2 prep checks above (`.venv/bin/python -m unittest
   discover -s tests -v` — expect 232 tests to pass) and open the static leaderboard page
   (`docs/leaderboard/`, served locally). That is the whole 60-second
   verification: the pre-run evidence — the leaderboard, the corrected
   results file, and every receipt — costs nothing to inspect and is what a
   reviewer should check first. **Stop here if you only want to verify;
   steps 2–5 below only apply if you want to buy traps yourself on testnet.**
2. **Competing answers bought.** TrapTest buys that trap from at least
   two competing `ONCHAIN_TX_LOOKUP_GENERAL` providers via Direct Ask
   (`POST /engine/v1/ask/{minerId}` — one miner at a time; the
   auto-routed ask cannot compare competitors). Miner ids are re-fetched
   from the live catalogue at run time, never hardcoded.
3. **Pass/fail with receipts.** Each answer is scored by
   `traptest/scoring.py`: status must match exactly (a status mismatch
   fails the trap outright), every scored field must match, and a
   missing provider field is a failure, never a pass. Each served call
   records `cost_usd`, `signal_hash`, and the Telegraph receipt
   (`X-TELEGRAPH-RECEIPT`). Price is read from the live 402 challenge,
   never from the catalogue's `cost_per_call: "0.00"` field.
4. **Leaderboard re-ranks.** `traptest/leaderboard.py` re-ranks by pass
   rate, then traps run, then lower total testnet cost. The page at
   `docs/leaderboard/` renders the corrected re-score
   (`docs/leaderboard/results.json`, copy of
   `results-live/results-corrected-2026-11-08.json` — corrected Truvian 4/12,
   TxLens 2/12, strict original 3/12/2/12 preserved alongside). The prep mock
   page is gone — the fixture was replaced by the live file, not
   deleted while still showing mock data.
5. **Failure case, on screen.** Pick a trap where a provider is stale or
   wrong (the live results file marks at least one such row) and confirm
   it renders `FAIL` with the mismatching field highlighted, and that
   the provider's pass rate drops accordingly. If no provider ever
   fails, say so honestly — a leaderboard with no failures is a weaker
   result, not a reason to invent one.

> Live-run commands — the replay path for a judge is the
> parametrised runner (`traptest/run.py`). It takes a trap file,
> provider ids and an output path, resolves providers against a fresh
> catalogue fetch, and refuses to overwrite any existing results file.
> Every live command below uses `--payment escrow`: the runner's
> default is `x402`, but the live 402 as of 28 Nov 2026 requires the
> escrow rail — the first `exact` entry moved to Base Sepolia Circle
> USDC the burner does not hold, and escrow is the entry that settles
> (12/12 Truvian refresh, 28 Nov). Escrow settles in epoch ledger
> roots, not per-call on-chain txs: `receipt_verified_onchain` is
> False by design for escrow rows, and the settlement proof is the
> ledger `available` drop equalling the billed total
> (`receipt_verified_ledger` in the output file).
>
> ```bash
> # Replay with the frozen 12-trap set (for a NEW 1-trap file of
> # your own, build it first — see §4 step 2 — and use its path
> # in place of traps-frozen-2026-11-09.json):
> .venv/bin/python -m traptest.run --traps traps-frozen-2026-11-09.json \
>     --providers 9002,8453 --payment escrow \
>     --out results-live/replay-<date>.json
>
> # Validate everything first without spending or writing anything:
> # the dry-run needs a key file to exist (it validates it) but spends
> # nothing and needs no funds in it — funding is only for the live run:
> .venv/bin/python -m traptest.run --traps traps-frozen-2026-11-09.json \
>     --providers 9002,8453 --payment escrow \
>     --out results-live/replay-<date>.json --dry-run
>
> # Append more providers to the same file later (already-scored
> # pairs are not re-bought or duplicated):
> .venv/bin/python -m traptest.run --traps traps-frozen-2026-11-09.json \
>     --providers 9010 --payment escrow \
>     --out results-live/replay-<date>.json --append
> ```
>
> Historical runs (6 Nov 2026; their results file is frozen and they
> now refuse to write to it — they need `--out <new file>`):
>
> ```bash
> .venv/bin/python scripts/full_run.py --out results-live/full-replay.json --payment escrow
> .venv/bin/python scripts/mini_run.py --out results-live/mini-replay.json --payment escrow
> ```
>
> All three runners read a trap set, buy via Direct Ask with the escrow
> provider on a burner key, score with `traptest/scoring.py`, and
> write `data_kind: LIVE` rows. The runner records the trap file's
> sha256 in every output file, so a re-run can be checked against the
> exact trap set it scored. One attempt per trap+miner (single retry
> only for a transport failure before any payment). Per-run hard spend
> cap defaults to $0.30 (`traptest/run.py` `DEFAULT_SPEND_CAP_USD`;
> `scripts/full_run.py` `SPEND_CAP_USD = 0.30`); the $0.50 figure is
> the 6 Nov session cap only (`scripts/mini_run.py` `SESSION_CAP_USD =
> 0.50`: full run + smoke + mini run) — see §4 for the accounting,
> including the escrow-credit finding. A re-run scores whoever the
> live catalogue returns for the requested ids on that day — miner ids
> are not stable, so a replay's provider set may differ from 6 Nov.

## 4. Reproduce from instructions (reviewer checklist)

- [ ] **List the live miners first (free discovery, no purchase):**
  `.venv/bin/python -m traptest.run --list-miners` lists the miners the live
  catalogue currently returns for the intent, with no key, no trap
  file, and no spend — use it to confirm the requested provider ids
  are live before funding a burner or running anything.
- [ ] Trap set is fixed **before** scoring begins: confirm the trap file
  (ids, intents, tx hashes, expected status/from/to/value/block) is
  committed and unchanged after the first scored purchase. A set tuned
  after seeing answers — to flatter any provider — invalidates the run.
- [ ] Ground truth is checked against public chain data for each trap
  (status and decoded fields), not invented and not copied from a
  provider's answer.
- [ ] A **new input** works: supply a trap tx hash that is in the fixed
  set but was not in the demo video, run the loop, and confirm the new
  row appears scored with a receipt. Concrete replay with a new trap
  hash (all commands from the repo root; nothing here overwrites the
  frozen 6 Nov results):
  1. Pick a Base Sepolia tx and verify its ground truth against the
     public RPC (`https://base-sepolia-rpc.publicnode.com`:
     `eth_getTransactionByHash` + `eth_getTransactionReceipt` for
     status/from/to/value/block). Never copy ground truth from a
     provider's answer.
  2. Write it as a 1-trap file, e.g. `traps-replay-new.json`:
     `{"intent": "ONCHAIN_TX_LOOKUP_GENERAL", "traps": [{"trap_id":
     "r01-new-trap", "intent": "ONCHAIN_TX_LOOKUP_GENERAL", "tx_hash":
     "0x…", "expected_status": "confirmed", "expected_from": "0x…",
     "expected_to": "0x…", "expected_value": "0",
     "expected_block": 12345678}]}`. Freeze it before scoring.
  3. Fund a burner: create a disposable testnet-only key, save it
     (hex, 0x-prefixed, mode 600) to `.burner3.key`; get Sepolia
     ETH for gas from the PoW faucet
     (`https://sepolia-faucet.pk910.de`); mint the accepted test USDC
     (`0xcc194e1a843B658526D0D5C431f670028582Ae17` on Ethereum Sepolia,
     open `mint()` — there is no Telegraph faucet; NOT Circle faucet
     USDC `0x1c7d…`). Then deposit that USDC into the Telegraph
     escrow ledger — the live 402 pays from the pre-funded escrow
     balance, not from the wallet: call
     `LedgerFacet.depositUSDC(amount)` on the ledger diamond
     `0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b` (the live 402's own
     funding note, 28 Nov 2026; a standard ERC-20 `approve` to the
     diamond first if the token requires it). Then check the ledger:
     `curl https://devnode.telegraphprotocol.com/v1/ledger/account/<burner-address>`
     and confirm `available` (micro-USDC) covers the run cost — the
     runner refuses to start an escrow run the ledger cannot cover.
     `available` drops as soon as a call is charged; `unbilled` is
     the part of the current epoch not yet folded into `charged` /
     `balance`, so `available = balance − unbilled`. If the key file
     is missing the runner exits non-zero printing these exact steps
     and spends nothing.
  4. Create the activation marker (only in the event window, 1 Nov–
     1 Dec 2026): `touch LIVE-ACTIVATED`.
  5. Dry-run first (validates traps, key, providers, output path;
     spends and writes nothing — the key file must exist, but it needs
     no funds in it; funding is only for the live run in step 6):
     `.venv/bin/python -m traptest.run --traps traps-replay-new.json
     --providers 9002,8453 --payment escrow --key .burner3.key
     --out results-live/replay-new.json --dry-run`
  6. Run it (max $0.02 for 1 trap × 2 providers; default cap $0.30):
     same command without `--dry-run`. The output file records the
     trap file's sha256 (`traps_sha256`) — confirm it matches
     `sha256sum traps-replay-new.json`. A second run with
     `--append` to the same file adds no duplicate rows and buys
     nothing already scored; pointing `--out` at an existing file
     without `--append` is refused. For escrow runs the output file
     also records `receipt_verified_ledger`: the ledger `available`
     drop must equal this run's billed total (`escrow_ledger_drop_usdc`
     vs `escrow_ledger_run_billed_usdc`); `receipt_verified_onchain`
     is False by design on escrow rows (no per-call on-chain tx).
- [ ] **Inspect a receipt:** pick any scored row, confirm `cost_usd`,
  `signal_hash`, and a Telegraph receipt are recorded for that call,
  and that the cost matches the live 402 challenge for that miner.
- [ ] **Test a failure case:** confirm at least one failing row renders
  `FAIL` with the mismatching field named (status mismatch, or a
  missing field) — or, if none exists, record that honestly.
- [ ] **Reproduce the ranking:** re-run the aggregation from the raw
  scored rows and confirm the displayed order matches pass rate →
  traps run → lower cost.
- [ ] **Cost cap:** total testnet spend stays inside the confirmed free
  testnet allocation; the trap set is 12 traps × 5 providers (60 rows).
  Per-run hard cap defaults to $0.30 (`traptest/run.py`
  `DEFAULT_SPEND_CAP_USD`). Session accounting, verified on-chain:
  6 Nov 2026 billed $0.26 total including $0.02 smoke tests ($0.24 in
  the run file + $0.02 smoke); $0.24 settled into Telegraph escrow
  credit, NOT billed (Sigil $0.12 + OnChain Intel $0.12 — a failed call
  can still settle $0.01 on-chain; Telegraph's message says the amount
  is credited to escrow, and the burner balance drop confirms it);
  burner wallet 30.00 → 29.50 test USDC on 6 Nov (drop $0.50). The
  $0.50 figure was the 6 Nov session cap only (`scripts/mini_run.py`
  `SESSION_CAP_USD = 0.50`). 8 Nov re-run
  (`results-live/replay-2026-11-08.json`): 24 calls, $0.24, scores
  stable (Truvian 4/12, TxLens 2/12), wallet 29.50 → 29.26; cumulative
  drop 30.00 → 29.26 ($0.74: $0.50 billed + $0.24 escrow credit) at 8 Nov.
  Expansion 9 Nov ($0.42 task spend + $0.36 clean re-run) took the wallet
  to 28.48; cumulative drop 30.00 → 28.48 ($1.52: $1.25 billed + $0.27
  escrow credit). Any
  further spend needs a fresh explicit approval — never a silent
  purchase or bridge. 28 Nov 2026 escrow runs (holdout re-run $0.18,
  Truvian refresh $0.12) settle from the ledger, not the wallet:
  ledger `available` $0.48 → $0.30 → $0.18 across the two runs, each
  drop equalling that run's billed total (`receipt_verified_ledger:
  true` in both files); the wallet USDC balance does not move on an
  escrow run.

### Worked receipt example (TxLens t01, 6 Nov 2026)

Pick the first served row in the corrected results file — TxLens (9002),
trap `t01-plain-transfer`, tx
`0xd47a090fee50ae43d3af7dcb03eced0be6c98a48b3aa92dc21a8c4d9d784ae96`.
Its base64 `X-TELEGRAPH-RECEIPT` decodes to:

```json
{"receipt_hash": "0x4e97a41ee98c74bde4c2c3bfab22dd1db598761c0367fa70c525899b41bf5626",
 "rail": "x402", "payer": "0x170DfA67D1e37915d8130eaB9bD3b0a4E115f0C0",
 "miner": "5078", "intent": "ONCHAIN_TX_LOOKUP_GENERAL",
 "amount_uusdc": "10000", "epoch_id": 2027, "settlement": "onchain",
 "chain": "eip155:11155111",
 "tx_hash": "0xca5bfa75ae22f984b7d75857bd64e3f364ff68950ed8df77372ccc8a870d9984",
 "timestamp": 1793973868}
```

Reading it: `payer` is burner 3; `amount_uusdc` "10000" is $0.01 (10,000
micro-USDC), matching `cost_usd: 0.01` and the live 402 challenge;
`settlement: "onchain"` on `eip155:11155111` (Ethereum Sepolia); the receipt's
`tx_hash` is the settlement transaction, and it is also recorded as
`receipt_settlement_tx` on the row — verify it on the explorer:
https://sepolia.etherscan.io/tx/0xca5bfa75ae22f984b7d75857bd64e3f364ff68950ed8df77372ccc8a870d9984
The row's `signal_hash` is
`0xc26add9f3e8a05f81a3ea2eeb3e7f1c7218f23f3e261aa6dae3f03f5d1c744b2`.
The answer itself failed the trap (TxLens answered `not_found` for a mined,
confirmed tx) — the receipt proves the call was bought and paid for, not
that the answer was right.

**Receipt miner IDs (observed values):** the `miner` field in the decoded
receipts is `5078` on all 12 TxLens (catalogue 9002) calls and `172` on all
12 Truvian (catalogue 8453) calls. These are the values observed in the
receipts as received, associated by row with the provider whose call the
receipt arrived on. No registry explanation for the mapping is claimed —
the catalogue miner ID and the receipt miner ID are different numbers, and
that is simply what the receipts say. (For example, the Truvian t08 receipt
— the trap whose correction moves Truvian 3/12 → 4/12 — has
`receipt_hash` `0x6a7b751a869cd69d4aae8d740094292fd7a2d98a3315873b8606c110a497850c`,
`miner` `172`, same payer, amount, epoch, and chain as above, and
`tx_hash` `0xf420adde8c02245a3c4917b4f332b0f1524dbd10e933200c9363a80c7584afe3`.)

## 5. Day-1 gates — outcomes (6–8 Nov 2026)

1. **Prize-payment terms published** (rules say before the competition
   opens): **STILL UNPUBLISHED 6 Nov** — UK eligibility, payout
   currency/method, and timing are unverified. Registration alone
   confirms none of these. The submission states this plainly.
2. **Free testnet USDC/gas obtained:** RESOLVED WITHOUT a faucet — no
   Telegraph faucet exists (web, docs, GitHub, Discord checked; organiser
   email 1 Nov unanswered after 5 days). The accepted token
   (`0xcc194e1a843B658526D0D5C431f670028582Ae17`) has an open `mint`
   function; burner 3 self-minted 30 test USDC, as other builders do
   (on-chain: distinct wallets self-minting 1/10/20). Sepolia gas from
   the PoW faucet (0.05284 ETH, 1 Nov). No real money, no purchase.
3. **Competing-provider supply re-confirmed live:** 24 miners in the
   fresh 6 Nov catalogue; 5 providers attempted, 2 served (TxLens 9002,
   Truvian 8453), 3 unservable for this intent (LiveCert 4433, Sigil
   9010, OnChain Intel 900) — see the live results file.
4. **Evaluator submission route** (VERIFIED 8 Nov 2026, Discord #hackathon):
   there is NO sign-in on the hackathon website and none is needed — the
   hackathon is completely open. Sign in on anjoman.ai (Telegraph's
   dashboard) and submit evaluation material at anjoman.ai/dashboard/eval.
   No GitHub bounty issue exists for `ONCHAIN_TX_LOOKUP_GENERAL`, so there
   is nothing to /claim for this intent. The final submission form IS
   live on Anjoman (anjoman.ai/dashboard/submit, found 28 Nov evening —
   never announced on Discord or the H2 site) but has NO Evaluators
   section (Miners / WASM / Apps only). Evaluator material goes through
   anjoman.ai/dashboard/eval (already submitted); the form's generic
   "Your entry" details were saved 28 Nov 21:11 with no track section
   touched.

## 6. Honest limits (say these on every surface)

- Testnet use is **not** adoption, and manufactured adoption (e.g. a
  self-purchase counted as a buyer) is a disqualifier. No adoption,
  user, accuracy, or time-saved figure exists for TrapTest yet — do not
  invent one.
- The entry covers two Intents: `ONCHAIN_TX_LOOKUP_GENERAL` (frozen +
  expansion + holdout measures) and `ONCHAIN_METRIC_VERIFY_GENERAL`
  (second intent, 12 frozen metric traps, 28 Nov 2026 — see submission
  pack §7 and the leaderboard's Second intent section); it does not claim
  coverage of any other Intent.
- If the live leaderboard UI slips, the fallback is a scored table +
  receipts for the same fixed trap set — same evidence, plainer layout.
- Scores: judging is /100 under the Evaluator track rubric (verified
  live 8 Nov 2026): Measurement validity 40 (minimum 28/40 to qualify),
  Integrity and robustness 15, Reproducibility and protocol compatibility
  10, Useful evaluation coverage and demonstrated improvement 10,
  Documentation and integration clarity 5, Organic growth / education /
  developer activation 20 (5+5+5+5); need 70/100 AND pass 28/40 on
  Measurement validity. TrapTest's honest ceiling on Organic growth is
  low (see above); its case rests on Measurement validity, Integrity
  and robustness, and Reproducibility.
- Schema gaps are not lies: Truvian returns no `status` for confirmed
  transactions (its block/from/to/value were all correct on 6 such
  traps) — those traps score FAIL under the strict rules (a missing
  field is a failure), and the gap is reported as a gap, not as a wrong
  answer. TxLens's `not_found` answers ARE wrong answers (the txs are
  mined and confirmed), not a schema gap.
- Failed calls can still settle: Sigil and OnChain Intel failed every
  call, yet $0.01 per call settled on-chain into Telegraph escrow
  credit (not billed). The run log records this per row
  (`escrow_credit_usd`) and in the totals — a reviewer checking the
  burner balance against billed cost will find the $0.24 difference
  explained, not hidden.

## 7. Mainnet readiness

TrapTest uses the same Direct Ask flow on mainnet as on testnet: the Engine
and contract addresses are parameters, not hardcoded testnet values, and
there are no testnet-only shortcuts in the scoring path — the same strict
scorer, frozen trap discipline, and receipt verification apply. Moving to
mainnet changes only the funding (real USDC instead of self-minted test
USDC) and the trap set (mainnet transactions with ground truth checked
against public chain data); no code change to the buy–score–rank loop is
needed. No mainnet run has been made and none is claimed.

## 8. Second intent — `ONCHAIN_METRIC_VERIFY_GENERAL` (28 Nov 2026)

TrapTest's second intent measures a different question from the tx-lookup
intent: one address's native-coin balance or transaction count (nonce) at
a stated block. It is a separate measure, never combined with the frozen
tx-lookup set. Live run: `results-live/metric-run-2026-11-29.json`
(36 rows), rendered as `docs/leaderboard/results-metric.json` and
`docs/submission-pack.md` §7.

### 8.1 The intent (live schema, not guessed)

Fetched 28 Nov 2026 (`GET /engine/v1/intents/ONCHAIN_METRIC_VERIFY_GENERAL`,
schema_version 4; 46 miners in the catalogue): request params `address`
(required), `block` (integer, required), `chain` (enum, default
`ethereum`; allowed only ethereum / polygon / arbitrum), `metric` (enum,
default `balance`; allowed balance / tx_count). Response fields:
`balance_gwei` (number, Gwei, scored, 6 decimals), `tx_count` (integer,
nonce), plus `address` / `block` / `chain` echoes.

**Mainnet deviation — read this before replaying:** the queried chain is
Ethereum **mainnet**, not Base Sepolia. The engine REJECTS
`chain: "base-sepolia"` with HTTP 400 `invalid_params` (probed free,
28 Nov 2026), and token balances / total supply / allowance / holder
counts are NOT in this intent's scope. Payment is still testnet USDC on
Sepolia via the escrow rail — only the *queried* chain is mainnet, which
is how the intent is defined (its canonical example is an Ethereum
mainnet block). Ground-truth reads are reads only: no mainnet spend, no
mainnet transaction, no real money anywhere in this intent.

### 8.2 Replay commands

```bash
# Free discovery for this intent (no key, no purchase):
.venv/bin/python -m traptest.run --intent ONCHAIN_METRIC_VERIFY_GENERAL --list-miners

# Dry-run first (validates traps, key, providers, output path):
.venv/bin/python -m traptest.run --intent ONCHAIN_METRIC_VERIFY_GENERAL \
    --traps traps-metric-frozen-2026-11-29.json \
    --providers 9002,732261 --payment escrow --spend-cap 0.50 \
    --out results-live/metric-replay-<date>.json --dry-run

# Live replay, as run 28 Nov 2026 (two invocations; the second appends):
.venv/bin/python -m traptest.run --intent ONCHAIN_METRIC_VERIFY_GENERAL \
    --traps traps-metric-frozen-2026-11-29.json \
    --providers 9002,732261 --payment escrow --spend-cap 0.50 \
    --out results-live/metric-replay-<date>.json
.venv/bin/python -m traptest.run --intent ONCHAIN_METRIC_VERIFY_GENERAL \
    --traps traps-metric-frozen-2026-11-29.json \
    --providers 71021 --payment escrow --spend-cap 0.50 \
    --out results-live/metric-replay-<date>.json --append
```

Miner ids are re-fetched from the live catalogue at run time, never
hardcoded — a replay's provider set may differ from 28 Nov. The output
file carries one record per invocation in its `runs` list (provider set,
billed cost, escrow ledger before/after/drop, verification); the
top-level totals are the sum / union across `runs`
(`traptest/run.py`, `_records_top_level`) — see §8.5 for why that
matters. The same §4 checklist applies (fund a burner, deposit into the
escrow ledger, `touch LIVE-ACTIVATED`, dry-run first); the escrow
pre-flight refuses a run the ledger cannot cover, as it did at $0.19
before the 28 Nov top-up.

### 8.3 Building the trap set

The frozen set is `traps-metric-frozen-2026-11-29.json` (frozen 28 Nov
2026 22:16 UTC, sha256
`f01d76d26b279eb654664839a5f069c1fe475bf495b6d7e570271b0479f2022f`,
recorded in every results file). To build a new set, use
`scripts/freeze_metric_traps.py` — it refuses to write unless every
ground-truth value agrees exactly across the two RPCs (below), and it
refuses to overwrite an existing frozen file:

1. Pick a **pinned block**: the freeze script takes the latest finalised
   block minus ~96 and records its hash; a staleness guard refuses the
   freeze if the pinned block ages past 120 blocks (publicnode's free
   archive window ends ~96–127 blocks back; drpc serves deeper).
2. Pick addresses covering the categories: `balance_eoa` ×1,
   `balance_contract` ×4, `balance_zero` ×1 (a fresh random address,
   expected 0 — the absent-metric analogue of `unknown_tx`: any nonzero
   reported value is a hallucination and fails), `balance_special` ×2
   (zero address, burn address), `tx_count_eoa` ×1, `tx_count_contract`
   ×2, `tx_count_zero` ×1. 12 traps: 8 balance + 4 tx_count. The frozen
   set uses vitalik.eth (the intent's own example address), the USDC,
   Lido stETH, Beacon deposit and WETH contracts, the zero and burn
   addresses, and one fresh random address.
3. Read ground truth with `eth_getBalance` / `eth_getTransactionCount`
   at the pinned block from **two independent public RPCs** —
   `https://ethereum.publicnode.com` and `https://eth.drpc.org` — and
   require exact agreement on every value **and** on the pinned block
   hash. The script validates address format up front and retries the
   alternate block-hex spelling when the two RPCs disagree on it
   (publicnode rejects odd-length hex, drpc rejects leading zeros).
4. Freeze **before** the first scored purchase, and never edit the file
   after freezing. There is no reverted-transaction analogue for this
   intent (it reads state, not transactions).

### 8.4 Ground-truth provenance

- Pinned block **26516566**, hash
  `0x298f10a7003338144952478cf0c1140754be4eb39b567df78d8eb48e59db0b38`.
- Two mainnet RPCs, exact agreement required (see §8.3 step 3); every
  trap carries its own `provenance` (both RPC URLs, block, block hash,
  `checked_at`, checker script). Spot-checks after the freeze re-read
  m01/m07/m09 from a fresh code path and agreed.
- Reads only. The queried chain is mainnet, the money is testnet: no
  mainnet spend is made or claimed, and the zero-real-money claim in §6
  survives unchanged.

### 8.5 Scoring — `traptest/metric.py`

The runner dispatches on the trap file's own intent: metric files use
the metric loader, metric ask params (`address`/`block`/`chain`/`metric`)
and `build_metric_scored_row`; the TX_LOOKUP path is byte-identical.
Scored fields per trap: address, block, chain, value. Balance passes
when the provider's balance in wei (from `balance_gwei` × 1e9,
`balance_wei` / `value_wei`, or `balance_eth` × 1e18) is within **1000
wei** of expected (1e-6 Gwei — the response schema's declared 6-decimal
precision, so schema-conformant rounding is not failed); `tx_count`
must match exactly. A missing field is a field failure, never a pass.
Tests: `tests/test_metric.py` (loader, normaliser, scorer incl. the
1000-pass / 1001-fail tolerance boundary, zero-trap rules,
frozen-ground-truth correct/wrong/missing).

### 8.6 What the 28 Nov run found

- **TxLens (9002): 12/12 served, 0/12 passed, field accuracy 24/48**
  (address 12/12, block 12/12, chain 0/12, value 0/12). It reads the
  right address at the right block but returns `chain: "eth"`
  (shorthand, not the enum `"ethereum"`) and, in `balance_gwei`, the
  ETH value instead of Gwei on all 6 nonzero balances — uniformly
  10⁹ too small — and the raw wei value on m09 (10⁹ too large); zero
  balances come back `balance_gwei: null` instead of 0; every tx_count
  trap returns the balance with `tx_count: null`. Digits right, scale
  wrong — a buyer using `balance_gwei` as Gwei would understate every
  balance by a factor of 10⁹ (m09 overstates by 10⁹). The score is kept
  strict (the scorer was frozen before the run).
- **ZK Authenticated Ethereum Account Metrics (732261): 0/12 served.**
  Every ask: engine 500 wrapping miner HTTP 400 `invalid_params` — the
  engine's request builder cannot send the address param to this
  miner's `/metric` endpoint. $0 charged. Unservable, no pass rate.
- **ETH Balance At Block (71021): 0/12 served.** Every ask: engine
  HTTP 503 `no_compatible_miner`. $0 charged. Unservable, no pass rate.
- Spend $0.12 of a $0.50 cap (TxLens only). Escrow ledger $0.68 →
  $0.56, drop $0.12 == billed, `receipt_verified_ledger: True`. The
  ledger needed a $0.50 test-USDC top-up first (approve + depositUSDC,
  Sepolia txs in `docs/leaderboard/results-metric.json`) because
  another agent's unbilled charges had drawn available to $0.18.
  (`escrow_ledger_unbilled_usdc` is the ledger's own unbilled field —
  ledger available = balance − unbilled; a live ledger value that
  changes across epochs/runs, which is why different run files record
  different values.)
- **Per-run records note:** the run file was written by the pre-fix
  runner, whose top level described the second (`--append`) run only.
  It was re-emitted 28 Nov 2026 (Loop 3, `scripts/reemit_metric_run.py`,
  no provider call re-run, rows byte-identical) with a `runs` list —
  run 1 ledger $0.68 → $0.56, run 2 $0.56 → $0.56 — and the top level
  re-derived from it, so `total_cost_usd` 0.12, ledger drop 0.12 and
  all three providers now agree in the file itself. Verify from the
  file alone: total == sum of `runs[].cost_usd` == sum of row
  `cost_usd`; ledger drop == sum of `runs[].escrow_ledger_drop_usdc`
  == before − after.
- Honest limit: n=12 traps, four invocations, three serving provider-runs (TxLens ×2, LiveCert ×1), TWO serving providers — a first
  measurement of a second intent, not a ranking. No provider has
  passed a metric trap yet. LiveCert (4433) ran the same 12 frozen
  traps the same evening (Loop 4, run-20261128T233626Z-616997, escrow,
  $0.12, ledger $0.43 → $0.31): 12/12 served, 0/12, field accuracy
  3/48 — only `balance_gwei` ever populated, correct Gwei units but
  address/block/chain/`tx_count` all null. The 12 staged preference pairs built from
  this run (`anjoman-material/preference-pairs-metric.jsonl`, chosen =
  frozen ground truth, rejected = real TxLens live answers) were
  uploaded to Anjoman 28 Nov 23:10 ("12 stored, 0 already there, 0 refused";
  pool 756 → 768 rows; Eligible 25 → 37 pending the next epoch rollover).
  Rollover check, Loop 7 (29 Nov 00:33 UTC): the public pool API
  (`https://anjoman.ai/api/evalpool/status?intent_id=ONCHAIN_METRIC_VERIFY_GENERAL`,
  no auth; responses saved (verbatim API response inside a fetched_utc/source wrapper) in
  `results-live/pool-snapshot-metric-2026-11-29.json` and
  `results-live/pool-snapshot-tx-lookup-2026-11-29.json`) returns the IDENTICAL
  metric snapshot (corpus ee340b96…, published 28 Nov 23:16:42 UTC, eligible
  still 510, current epoch still 76) — the rollover has NOT happened yet,
  ~85 minutes after the upload. The live counts moved by one row after the
  00:28 freeze: a metric truth source was uploaded 29 Nov 00:29 ('1 stored';
  dRPC mainnet RPC) and now shows as admitted: 1, pool total 768 → 769; the
  dashboard lists the 12 metric pairs as Eligible and the truth source as
  Admitted. The truth-source quorum (2 of 3 eligible, 2 submitters waiting)
  still waits on the next snapshot freeze. Loop 8 re-fetch 30 Nov ~20:52 UTC:
  the rollover HAS now landed — metric snapshot published 29 Nov 02:16:42 UTC
  (epoch 77, corpus 10cb91b9…): 512 eligible, 769 total; truth-source quorum
  MET (3 of 3 submitters, 4 sources). TX_LOOKUP snapshot also rolled:
  published 29 Nov 21:44:08 UTC (epoch 82): 936 eligible, 1,076 total, 10
  submitters. Responses saved in
  `results-live/pool-snapshot-tx-lookup-2026-11-30.json` and
  `results-live/pool-snapshot-metric-2026-11-30.json`.
  TxLens metric REPEAT, 29 Nov 00:02 UTC (Loop 5, run-20261129T000237Z-260a88,
  escrow, $0.12, ledger $0.31 → $0.19, receipt_verified_ledger True): the same 12
  frozen traps re-run against TxLens alone — 12/12 served, 0/12 passed, field
  accuracy 24/48, every raw answer identical to the first run (address 12/12,
  block 12/12, chain 0/12, value 0/12). The scale defect is NOT fixed. This is
  stability evidence, not a new measurement: it is recorded separately in
  `docs/leaderboard/results-metric.json` under `repeats` (with
  `identical_to_first_run: true`, machine-checked by
  `scripts/build_metric_results.py`) and in
  `results-live/metric-repeat-txlens-2026-11-29.json`, never merged into the
  first-measurement table. Metric spend is now $0.36 billed (TxLens $0.24
  across two runs + LiveCert $0.12).
  Parent-reported; not verifiable from the repo — recorded here as
  reported, eligibility pending the rollover, not yet live.

# How to verify a provider — the TrapTest workbench

The leaderboard at https://olsols4.github.io/traptest/docs/leaderboard/
ships an interactive workbench (Loop 13, 5 Dec 2026). It lets a reviewer
check a provider's answers without spending anything, and — for the one
step that costs money — buy the same check with their own testnet burner
through the repo commands. The browser itself never buys anything.

## 1. Score a pasted answer (no spend)

Open **Verify this tx** at the top of the leaderboard. Pick a trap set
(Frozen 12, 6 Nov, or Expansion 12, 9 Nov) and a trap, then paste a
provider answer as JSON and press **Score this answer**. The verdict
comes from a BigInt-only JavaScript port of the repo's own scorer
(`traptest/scoring.py` + `traptest/normalise.py`, in
`docs/leaderboard/trap-scorer.js`), so the rules are the same as the
leaderboard: a status mismatch fails the trap outright, and a missing
field is a failure, never a pass.

Try the one-click **Break it** examples first — real recorded answers:

- Truvian t01 (PASS) — a correct answer, all five fields right.
- TxLens t01 (FAIL — not_found) — the provider answered `not_found`
  for a mined transaction.
- ChainWire t17 (FAIL — value 0) — a reverted trap where the provider
  returned value 0 instead of the tx value field.

Edit the passing answer's value and re-score it: it flips to FAIL.
Pasted answers are labelled user input and are never leaderboard rows.
You can copy the verdict as text or download it as JSON
(`kind: "browser-rescore-of-pasted-answer — NOT a purchase"`).

The JS scorer is parity-tested against the Python scorer on every
recorded frozen and expansion score (`tests/test_js_scorer_parity.py`),
and on the 5 Dec 2026 live verification run
(run-20261205T101223Z-5314f5, 24 rows: 24/24 verdicts agree, 84/84
scored fields agree).

## 2. Check a transaction of your own (no spend, no wallet)

In the same section, **Check a transaction of your own**: paste any
Base Sepolia tx hash. Ground truth is fetched live from the Blockscout
public API (read-only, no key, no spend) and shown as a trap:

- confirmed plain transfer → `plain_transfer`, scored on the tx value
  field, raw wei;
- ERC-20 `transfer()` call → `token_transfer`, scored on the Transfer
  event amount (from/to/amount decoded from the receipt log) — the
  same basis as frozen t03/t04;
- contract call → `contract_interaction`, scored on
  status/from/to/block only (value unscored unless non-zero);
- reverted tx → `reverted_tx` (a provider reporting it as confirmed
  fails outright on status);
- hash with no record → `unknown_tx`, the only passing answer is
  `not_found` with no other fields.

You can then paste an answer to that trap and score it in the browser,
exactly as in step 1.

## 3. Buy the same check yourself ($0.26 of your testnet USDC)

Press **Download trap file + repo command**. The download is the 12
frozen traps verbatim (SHA-256 `0f84494b…`, file
`traps-frozen-2026-11-06.json`) plus your trap as a 13th — an extended
set, not a frozen set. A lone 1-trap file cannot validate: the repo's
loader (`traptest.harness.load_traps`) requires the mandatory
`reverted_tx` + `unknown_tx` categories, which the frozen 12 supply.
The file was validated with the repo's own loader before this doc was
written (`--dry-run` OK, 13 traps × 2 providers, $0.26).

The command (from the repo root) is:

```
touch LIVE-ACTIVATED
.venv/bin/python -m traptest.run --traps traps-reviewer-<hash8>.json \
  --providers <live ids> --payment escrow \
  --key <your-burner-key-file> \
  --out results-live/replay-<date>.json --dry-run
```

Run `--dry-run` first: it validates the trap file, the key, the
providers and the output path, and spends $0. Then drop `--dry-run`
to buy: 13 traps × 2 providers × $0.01 = **$0.26 of your testnet USDC**
($0 of ours; inside the runner's default $0.30 spend cap). The two
default providers are the top serving providers that are live at the
moment you click — miner IDs rotate wholesale, so the page checks the
live catalogue when it builds the command and warns you if it cannot.
To check more providers, add their (live) IDs and raise `--spend-cap`.

Funding a burner (testnet only) is in `docs/how-to-run.md` §4: Sepolia
ETH from the PoW faucet, mint the accepted test USDC
(`0xcc194e1a843B658526D0D5C431f670028582Ae17` on Ethereum Sepolia),
then `LedgerFacet.depositUSDC` on the ledger diamond
`0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b`.

## 4. Load the run file back (no spend)

In **Load a run file and re-score it in the browser**, pick the
`results-live/replay-<date>.json` file the command wrote. Every row is
re-scored with the JavaScript scorer and compared with the recorded
verdict. A disagreement means the recorded answer does not reproduce
under the current scorer — report it, do not trust either side blindly.
Metric and holdout rows are never re-scored here.

## What the workbench cannot do

- **It cannot buy in the browser.** The F2 experiment (5 Dec 2026)
  proved the engine ignores an escrow payment envelope sent as a JSON
  body field or query param — both returned a 402 byte-identical to
  the unpaid ask — while the same envelope in the `X-PAYMENT` header
  was parsed and served (PREFLIGHT t01, HTTP 200). The header route
  is blocked by the browser's CORS preflight, so the only purchase
  path is the repo command with your own burner. Any page claiming to
  buy in-browser is not this page.
- **It never re-scores the holdout or the metric intent.** The holdout
  (h01–h06) stays sealed — summary only, no trap data in any new file.
- **It never combines measures.** Frozen, expansion, holdout and
  metric counts are never added together anywhere on the page.
- **Miner IDs rotate.** Any ID in a downloaded command or an old table
  may already be stale — the live catalogue panel and
  `--list-miners` are the checks before you spend.

## The other sections

- **Live catalogue** — fetches the live miners in your browser (GET,
  no wallet, no spend) and shows each beside its frozen score from
  the 5 Dec run files. Never copy an ID from an old table without
  re-checking here.
- **Explore traps** — every frozen and expansion trap with its ground
  truth and how each measured provider did on it.
- **Recorded purchase, replayed** — the PREFLIGHT frozen run
  (run-20261205T082813Z-98b13a, escrow, $0.12) replayed step by step:
  ask → stored 402 challenge → receipt → answer → score. A recording,
  labelled as such throughout — not a new purchase.
- **Buyer advisor** — three questions, ranked serving providers, with
  the failure modes stated (including the t03/t04 token-trap honesty:
  no provider passes the frozen token traps as specified). Rankings
  use the same tie-breaks as `traptest/leaderboard.py`, testnet only,
  n=12 per provider.

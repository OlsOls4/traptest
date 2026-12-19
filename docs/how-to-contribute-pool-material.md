# How to contribute Pool Material that survives curation (Telegraph Part 2)

What we learned building 435 preference pairs across 42 intents for the
Telegraph Season II Part 2 Pool Material track (17 Dec 2026 – 1 Jan 2027).
Wave 1 taught us the hard lesson; waves 2–4 applied it. Everything below is
from our own uploads and curation feedback — no shortcuts, no synthetic
"chosen" answers passed off as real.

## The shape of a pair

Each pair is one prompt for one intent, a **chosen** answer (correct), and a
**rejected** answer (wrong in an instructive way). The pool trains/evaluates
judgment adapters, so the pair only teaches something if the difference
between chosen and rejected is real and checkable.

## 1. Freeze the truth before you probe

- Decide the ground truth from a primary source *before* asking any miner:
  on-chain state at a pinned block, a CVE record, a DNS answer, an ECB rate.
- Write the frozen value down with its source and timestamp. If truth can
  move (prices, FX, gas), either pin it (block number, date) or expect the
  pair to age out — fast-moving values were our biggest source of waste.
- Never let a miner's answer become the truth. Miners are what you're
  measuring.

## 2. Probe for real answers — chosen must be earned

- Buy real answers from real miners (Direct Ask / escrow). Our chosen
  answers are verbatim correct miner responses; rejected answers are
  verbatim wrong ones where possible.
- A "dead miner" non-answer (timeout, `not_found` to everything, empty
  fields) is a weak rejected: it teaches "prefer something over nothing",
  not judgment. Wave 1 was 47% dead-miner rejected; by wave 4 we cut that
  to 14% by probing more miners per prompt and keeping the *hardest* wrong
  answer — plausible, well-formed, and wrong on the value that matters
  (wrong chain, stale block, off-by-one, scale error, wrong token).
- Aim for hard negatives: roughly 40–58% of our later waves.

## 3. Dedupe like the curator will

Wave 1: 141 uploaded → 104 admitted, 37 rejected, nearly all
**near-duplicates**. Curation compares your pairs against each other *and*
the existing pool. What worked after that:

- **Per-intent caps** (we used 5–10 per intent per wave). Twenty pairs on
  one intent mostly duplicate each other.
- **Vary the entity, not just the wording.** Same prompt template with a
  different token/domain/address is a new pair; same entity rephrased is a
  near-duplicate.
- **Check truth-repeats.** If the chosen answer is identical across pairs
  (same supply figure, same rate), curators may treat them as repeats even
  if prompts differ. We held back truth-repeat rows rather than upload them.
- **Rich prompts for sparse intents.** Short prompts (e.g. crypto-transfer
  verification) got rejected as too thin; longer, fully-specified prompts
  with explicit fields survived.

## 4. Verify mechanically before upload

Every wave ran a local verifier before upload: schema valid, chosen matches
frozen truth within tolerance, rejected actually differs, no duplicate
prompt/entity/template within the batch, size sane. Waves 2–4 verifiers
passed 176/176, 79/79, 76/76 rows. A pair that fails your own verifier will
not survive curation.

## 5. Mind the quorum and the epoch

- Some intents lack truth-source quorum (fewer than 3 independent
  submitters). Pairs there may be stored but not called for ranking —
  check the pool status per intent and spread effort where quorum exists
  or where your truth source could help reach it.
- Admissions land on epoch rollover, not instantly. Upload early enough
  that admitted rows are eligible before you tick them in your submission,
  and never tick a row still showing Rejected.

## Honest numbers from our run

- 435 pairs ready across 42 intents; wave 1 admitted 104/141.
- Expected admitted ≈392 — an estimate from wave-1 feedback, not a promise.
- Counted spend ≈$34 in testnet escrow across ~5,000 probe attempts.
  Testnet only; no real money moved.

Provenance (scripts, verifiers, manifests) lives in `pool-provenance/` in
this repo. If you build pairs this way and they get admitted, that's the
pool working as intended — good luck, and may your negatives be hard.

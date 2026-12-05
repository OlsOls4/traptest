# Fix guide — ReferenceForge (6170)

Frozen-set re-run 5 Dec 2026 (Loop 12): **6/12 passed, field accuracy 27/29 on the 8 served traps**,
8/12 served (run-20261205T084732Z-5ffa4f, escrow, $0.08). Probe run-20261205T082324Z-f50e08, $0.01.
The earlier same-day run run-20261205T083350Z-429f76 read 0/12 served at $0.00 — an engine 402-wall refusal,
not a miner score; it is preserved in results-live/ as refusal evidence.

## What it does well
- Passes t02, t07, t09, t10, t11, t12 — including both unknown traps.
- On the two value-only failures (t04, t08) every other field is correct.

## What fails
- t04/t08 fail on value only: t04 is a token trap (the score is the Transfer-event amount; the intent field is the native value) and t08 is a reverted-value trap (amount 0).
- t01/t03/t05/t06 unserved on upstream 500s ($0.00): t01/t05/t06 upstream 422 refusal, t03 upstream 503 unavailable.

## Suggested fix
- Report the Transfer-event amount for token transfers and 0 for reverted value transfers; harden the upstream path that 422/503s on t01/t03/t05/t06.

## Re-run note
- A re-run needs a fresh escrow top-up first: the Loop 12 escrow balance is $0.00.

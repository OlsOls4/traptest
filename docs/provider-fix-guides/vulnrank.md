# Fix guide — VulnRank - Security, Compliance and Verified Lookups (6161)

Frozen-set re-run 5 Dec 2026 (Loop 12): **2/12 passed, field accuracy 2/47**, 12/12 served
(run-20261205T084906Z-819410, escrow, $0.12). Probe run-20261205T082235Z-c9025b, $0.01.
The earlier same-day run run-20261205T083450Z-d080fc read 0/12 served at $0.00 — an engine 402-wall refusal,
not a miner score; it is preserved in results-live/ as refusal evidence.

## What it does well
- Passes t11/t12, the unknown traps — it correctly reports transactions that do not exist as not found.

## What fails
- Answers `not_found` to every mined transaction t01–t10 — it serves the lookup but finds nothing it should find.

## Suggested fix
- Index the transactions the trap set queries (or return the mined transactions the provider claims to cover); the unknown-trap behaviour is already correct, so the gap is coverage, not the not_found path.

## Re-run note
- A re-run needs a fresh escrow top-up first: the Loop 12 escrow balance is $0.00.

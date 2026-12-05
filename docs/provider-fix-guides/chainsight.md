# Fix guide — ChainSight — Universal Intelligence & Data Oracle (6204)

Frozen-set re-run 5 Dec 2026 (Loop 12): **0/5 attempted, field accuracy 0/24 on the 5 served traps**,
5/12 served (run-20261205T085128Z-121f53, escrow, $0.05). Probe run-20261205T082343Z-ea8f87, $0.01.
The earlier same-day run run-20261205T083553Z-aa49f3 read 0/12 served at $0.00 — an engine 402-wall refusal,
not a miner score; it is preserved in results-live/ as refusal evidence.

## What it does well
- Nothing measured: t01–t05 were charged and all failed with 0 fields correct.

## What fails
- t01–t05: answers `not_found`, 0 fields correct on every served trap.
- t06–t12 unattempted — the escrow reached $0.00 after the fifth charged trap, so the run stopped at the $0.05 cap. This is a cap-limited partial run, stated as such, not a 0/12.

## Suggested fix
- Index the transactions the trap set queries; the unknown-trap behaviour is untested because the run stopped before t11/t12.

## Re-run note
- A re-run needs a fresh escrow top-up first: the Loop 12 escrow balance is $0.00.

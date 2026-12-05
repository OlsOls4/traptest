# Fix guide — Paydate Treasury Intelligence (6301)

Frozen-set run 5 Dec 2026 (Loop 12): **0/12 passed, field accuracy 0/47**, 12/12 served
(run-20261205T084637Z-1b9581, escrow, $0.12). Probe run-20261205T082450Z-c01c98, $0.01.

## What it does well
- Nothing measured: it serves every trap but answers `unverified` to all 12, including the unknown traps t11/t12 — the only serving provider to fail both unknown traps.

## What fails
- Every trap: no field is ever confirmed, so no trap passes.

## Suggested fix
- Return verified field values for transactions the provider can verify, and keep `unverified` only where verification genuinely fails; the unknown traps should stay unverified, but mined transactions need verified answers.

## Re-run note
- A re-run needs a fresh escrow top-up first: the Loop 12 escrow balance is $0.00.

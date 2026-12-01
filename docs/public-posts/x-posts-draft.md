# X post drafts — TrapTest (Telegraph Hackathon Season II, Evaluator track)

Posts 1–3 are LIVE as posted 8 + 12 Nov 2026 (X posts cannot be edited); Post 2 below is the corrected re-post text, not the posted text.

DRAFT ONLY — do NOT post from here. Olly publishes these himself (the X post must be published by a human). Each post is ≤280 characters, tags @Telegraphprotoc, and links the repo. Demo video v3.2 is public: https://youtu.be/5o46sCyNeqo (3:08, 13 Nov 2026).

## Post 1 — the problem

Tx-intelligence providers all claim to know what happened on-chain. Nobody checks them. TrapTest does: 12 frozen traps with known ground truth, bought live from competing providers on testnet. @Telegraphprotoc https://github.com/OlsOls4/traptest

## Post 2 — the live result

Live results (frozen set, 6 Nov; control re-run 28 Nov): Truvian 10/12, TxLens 2/12 — and 3 providers served 0/12. 24 calls, $0.24. Sharpest finding: failed calls still settled $0.24 into Telegraph escrow credit. @Telegraphprotoc https://github.com/OlsOls4/traptest

## Post 3 — how to reproduce

Reproduce it yourself: frozen trap set + 2-command replay in the repo. Same traps, same providers, same $0.01/call — verify our numbers or beat them. @Telegraphprotoc https://github.com/OlsOls4/traptest https://youtu.be/993JOD3JRXs

(Note: post 3 is live since 12 Nov with the v2 video link — a live post cannot be edited. The current video is v3.2: https://youtu.be/5o46sCyNeqo.)

## Post 4 — 28 Nov update: holdout + Truvian refresh (DRAFT, NOT posted)

28 Nov TrapTest update: Truvian fixed both defects we flagged — expansion 2/12 → 12/12 (47/47 fields) on a re-run. Hidden holdout (6 unseen traps): Truvian 5/6, ChainWire 4/6, TxLens 1/6. No memorisation. Leaderboard: https://olsols4.github.io/traptest/docs/leaderboard/

Honesty notes (for the poster, not the post): Truvian 2/12 → 12/12 is the 9 Nov expansion score vs the 28 Nov refresh on the same set (run-20261128T210333Z-e9ba6b, escrow, $0.12); both defects fixed provider-side. Holdout is n=6 per provider (run-20261128T102045Z-2ea097, escrow, $0.18); "no memorisation" is the direction (Truvian higher, ChainWire lower, TxLens identical), not a proof — magnitudes are small-n. This is the third-date growth update (posts 1–3 were 8 + 12 Nov). Post must be published by Olly himself.

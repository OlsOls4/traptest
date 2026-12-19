# Pool Material provenance (Telegraph Season II Part 2)

Reproduction evidence for the Pool Material entry: batch freeze/probe/build/select/verify
scripts and upload manifests for waves 1-3 (18-19 Dec 2026).

Method: traps frozen from >=2 public sources or pinned-block RPC; real miner answers
bought via escrow Direct Ask (refuse >$0.02/call, testnet only); pairs are
{prompt, truth, chosen, rejected} with real chosen answers only (no truth-repeat);
selection caps per intent + prompt/entity dedupe across waves; independent verifier
re-scores chosen/rejected and traces both to probe rows.

- wave1/: batches A-D scripts + VERIFY.md + MANIFEST.md (104 admitted / 37 near-duplicate rejected)
- wave2/: scripts + MANIFEST2.md (184 upload-ready / 31 intents)
- wave3/: scripts + MANIFEST3.md (79 upload-ready / 22 intents, incl. 6 newly covered intents)

Secrets excluded: no keys/tokens; probe scripts read the burner key from a local file
path only. Pair JSONL uploads themselves are submitted via anjoman.ai, not committed here.

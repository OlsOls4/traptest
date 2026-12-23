# TrapTest evaluator adapters — revision 4 (23 Dec 2026)

Revision 4 packages for TOKEN_TOTAL_SUPPLY_VERIFY and ONCHAIN_METRIC_VERIFY.

**Disclosure:** tensor payload/weights are byte-identical to revision 1 (hosted at commit
fde14f3ba9f0a7312c080851e0e0ed1f9dd9105f, adapters/). The only change is
safetensors `__metadata__`: `x-revision: 4` and an updated `x-repackaged` note.
Reason: revision 3 registrations (reg1969 supply, reg1970 metric, 22 Dec 2026)
reached pending/awaiting_compatible_material, but their Kaggle trycloudflare
runnable tunnels died on 23 Dec before the remote check and registered runnable
URLs are immutable — revision 4 exists solely to get a fresh wasm hash for
registration against new runnable URLs. Earlier: revision 1 (reg1757/reg1758)
was rejected after tunnels died and the registry permanently rejects duplicate
wasm hash; revision 2 (adapters-v2/, cdbc1a4ca11b8943ba99b959eb897f7add573708)
used metadata keys `revision`/`repackaged`, which the executor rejects
(extension keys must start `x-`) — never register or serve revision 2.
No retraining was performed; training and quality are unchanged.

- TOKEN_TOTAL_SUPPLY_VERIFY.safetensors — 6,309,352 B
  sha256 e41b527021f7bae1c29a22ae5faf75e67c605d9e1a9c17ae0f8a0ca81a24791b
  keccak256 0x5c65e836ec32d6381a0703e8d9edcd5dcf3c6273ce061c20d6bf01a4bc79d53a
- ONCHAIN_METRIC_VERIFY.safetensors — 3,163,488 B
  sha256 c937b472c4ba1928779987caf2f3fe772b6babaf67d9148d58073cef271718b3
  keccak256 0x06dd00d1fa19043a2ee521de2b6f9d189e95235a30fe82a0f13157252c6348c8

Staged for upload to adapters-v4/ in OlsOls4/traptest; pin raw URLs at the
upload commit before registering. **Served bytes must be these revision 4
files exactly** (download adapters-v4/, verify sha256) — serving revision 3
bytes against a revision 4 registration would mismatch the registered hash.

Training: synthetic-only LoRA (see summary.json for revision 4 package
hashes/sizes, disclosure, configs, dataset gates, held-out scores carried
over unchanged from revision 1). Supply test 0.8865 vs foundation 0.6595;
metric test 0.8944 vs 0.7611.

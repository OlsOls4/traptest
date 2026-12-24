# TrapTest evaluator adapters — revision 5 (23 Dec 2026)

Revision 5 packages for TOKEN_TOTAL_SUPPLY_VERIFY and ONCHAIN_METRIC_VERIFY.

**Disclosure:** tensor payload/weights are byte-identical to revision 1 (hosted at commit
fde14f3ba9f0a7312c080851e0e0ed1f9dd9105f, adapters/). The only change is
safetensors `__metadata__`: `x-revision: 5` and an updated `x-repackaged` note.
Reason: revision 4 registrations (reg2042 supply, reg2043 metric, 23 Dec 2026,
packages at commit bc40e58171c2e5ceb61a91f9cde342b2730e6e21, adapters-v4/)
reached pending/awaiting_compatible_material, but their Kaggle trycloudflare
runnable tunnels (impacts-conversation-actions-whether supply,
wise-component-citizen-lodge metric) died on 23 Dec 2026 23:48Z before the
remote check and registered runnable URLs are immutable — revision 5 exists
solely to get a fresh wasm hash for registration against new runnable URLs.
Earlier: revision 1 (reg1757/reg1758) was rejected after tunnels died and the
registry permanently rejects duplicate wasm hash; revision 2 (adapters-v2/,
cdbc1a4ca11b8943ba99b959eb897f7add573708) used metadata keys
`revision`/`repackaged`, which the executor rejects (extension keys must start
`x-`) — never register or serve revision 2; revision 3 (reg1969/reg1970,
adapters-v3/, a231a4e3990596ed4b431464173458ce4692dfac) reached
pending/awaiting_compatible_material but its tunnels died 23 Dec.
No retraining was performed; training and quality are unchanged.

- TOKEN_TOTAL_SUPPLY_VERIFY.safetensors — 6,309,528 B
  sha256 c257b4274779d2503cc2b19cddf65dc3cea80501c93f2c3d2ce913b58fd3f022
  keccak256 0x5f366f8e00ac49988972b5e57e36d538c3bf32425ca6d096607145c6e2a97b4e
- ONCHAIN_METRIC_VERIFY.safetensors — 3,163,664 B
  sha256 34a3b447a4d8299902fe8d5e4a549ff7a16b4f0494e4e601bb8729cfe30943ff
  keccak256 0x8e7fab1d33f50faa4bf24e07e029d2c02cdf3ce8ab10412064bee8991260cf67

Staged for upload to adapters-v5/ in OlsOls4/traptest; pin raw URLs at the
upload commit before registering. **Served bytes must be these revision 5
files exactly** (download adapters-v5/, verify sha256) — serving revision 4
bytes against a revision 5 registration would mismatch the registered hash.

Training: synthetic-only LoRA (see summary.json for revision 5 package
hashes/sizes, full revision 1–5 disclosure, configs, dataset gates, held-out
scores carried over unchanged from revision 1). Supply test 0.8865 vs
foundation 0.6595; metric test 0.8944 vs 0.7611.

# TrapTest evaluator adapters — revision 2 (22 Dec 2026)

Revision 2 packages for TOKEN_TOTAL_SUPPLY_VERIFY and ONCHAIN_METRIC_VERIFY.

**Disclosure:** tensor payload/weights are byte-identical to revision 1 (hosted at commit
fde14f3ba9f0a7312c080851e0e0ed1f9dd9105f, adapters/). The only change is
safetensors `__metadata__`: added `revision: 2` and a `repackaged` note.
Reason: revision 1 registrations (reg1757 supply, reg1758 metric) were
rejected after the serving tunnels died before the remote check, and the
registry permanently rejects re-registering the same wasm hash
("duplicate wasm hash"). Tensor payload bytes, training, and quality are
unchanged; no retraining was performed.

- TOKEN_TOTAL_SUPPLY_VERIFY.safetensors — 6,308,976 B
  sha256 b2ccda0353f85d232f0813797a97211d3b9afe1954357017213000f90b1e527c
  keccak256 0x35b1771e5ba97ec7439bc1e41b49377544ae04ee6cc44d9fd4c40e0a81316860
- ONCHAIN_METRIC_VERIFY.safetensors — 3,163,120 B
  sha256 f32c250d2828666fcaca0c4d7a100932be7077feac51e2f69fcbf931c85a1098
  keccak256 0x36f2d2cd0000fce18f192afa369e9118aa92c0855cb196c1d5ad9e441cec5472

Packages pinned at commit cdbc1a4ca11b8943ba99b959eb897f7add573708:
- https://raw.githubusercontent.com/OlsOls4/traptest/cdbc1a4ca11b8943ba99b959eb897f7add573708/adapters-v2/TOKEN_TOTAL_SUPPLY_VERIFY.safetensors
- https://raw.githubusercontent.com/OlsOls4/traptest/cdbc1a4ca11b8943ba99b959eb897f7add573708/adapters-v2/ONCHAIN_METRIC_VERIFY.safetensors

Training: synthetic-only LoRA (see summary.json in this directory for the
revision 2 package hashes/sizes/URLs, revision disclosure, configs, dataset
gates, and held-out scores carried over unchanged from revision 1).
Supply test 0.8865 vs foundation 0.6595; metric test 0.8944 vs 0.7611.

# TrapTest evaluator adapters — revision 3 (22 Dec 2026)

Revision 3 packages for TOKEN_TOTAL_SUPPLY_VERIFY and ONCHAIN_METRIC_VERIFY.

**Disclosure:** tensor payload/weights are byte-identical to revision 1 (hosted at commit
fde14f3ba9f0a7312c080851e0e0ed1f9dd9105f, adapters/). The only change is
safetensors `__metadata__`: added `x-revision: 3` and an `x-repackaged` note.
Reasons: (1) revision 1 registrations (reg1757 supply, reg1758 metric) were
rejected after the serving tunnels died before the remote check, and the
registry permanently rejects re-registering the same wasm hash
("duplicate wasm hash"); (2) revision 2 (adapters-v2/, commit
cdbc1a4ca11b8943ba99b959eb897f7add573708) used metadata keys
`revision`/`repackaged`, which the executor rejects — extension metadata keys
must start with `x-` — so the hosted revision 2 bytes are invalid for the
executor and must not be registered or served. Revision 3 fixes only the
metadata key names. Tensor payload bytes, training, and quality are
unchanged; no retraining was performed.

- TOKEN_TOTAL_SUPPLY_VERIFY.safetensors — 6,309,184 B
  sha256 331bb0ed323e32bee49bc0b9ed718a0cbd76516e1b0c35e972a40b746f6e030d
  keccak256 0x1a15492a617110747a12f039415bb983d31e9b803c2803a052fab0b88a4db195
- ONCHAIN_METRIC_VERIFY.safetensors — 3,163,328 B
  sha256 6fe1e6429e24487111ee1e0971f8392a088ecc6a449601cc712d95f0f72974e7
  keccak256 0x54afc08842c1e8103efdf037ef50ffd7652b0575087f7192b800e3fff52e1aa0

Staged for upload to adapters-v3/ in OlsOls4/traptest; pin raw URLs at the
upload commit before registering. Served bytes must match these hashes.

Training: synthetic-only LoRA (see summary.json in this directory for the
revision 3 package hashes/sizes, revision disclosure, configs, dataset
gates, and held-out scores carried over unchanged from revision 1).
Supply test 0.8865 vs foundation 0.6595; metric test 0.8944 vs 0.7611.

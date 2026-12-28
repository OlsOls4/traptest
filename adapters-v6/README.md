# TrapTest evaluator adapter — metric revision 6-short (28 Dec 2026)

Metric-only genuinely retrained package for ONCHAIN_METRIC_VERIFY.
Supply v5 reg2067 (canonical champion 27/29) is untouched.

**Disclosure:** 720-row stratified subset of the v6 synthetic data
(504 public-material-style synthetic + 216 v1 synthetic, seed 42, fictional
addresses disjoint across splits), 2 epochs lr5e-5 LoRA r8/alpha16 batch8,
val200 selection. Real public/pool rows were a held-out diagnostic only
(23/23), never trained or selected on. Kit test300 pairwise accuracy
0.8867 (gate PASS). Foundation-only test300 was not re-measured for
v6-short; no foundation-delta claim is made. Replaces metric v5 reg2068,
rejected 27 Dec 2026 at the public-pair floor (10/15 < 70%): v5 training
had no error/HTML/schema-format hierarchy examples; v6-short adds them.

The staged file adds safetensors `__metadata__` `x-revision: 6-short`
and an `x-repackaged` note only; tensor payload is byte-identical to the
Lightning export (payload sha256
8cc44fdc87199037c175cdc1a6ecfa9fcedda3cd7acbdb8d1f996d37cdd42d75).
Do not register/serve the pre-metadata export bytes.

- ONCHAIN_METRIC_VERIFY.safetensors — 3,163,520 B
  sha256 01c935dcfc82fbe94ec4429a113563687a57bf2068e86c9acc4f1d8e215b7257
  keccak256 0xc9c534461562cf03b0329c0c6a04f7caa2c0c712f4d90b8644da863f64ab52e7

Staged for upload to adapters-v6/ in OlsOls4/traptest; pin raw URL at the
upload commit before registering. Served bytes must be this file exactly.

# Evaluator adapters — Telegraph Part 2

LoRA delta packages (safetensors, `lora-v2`, judgment class) for the
MiniCheck-DeBERTa-v3-Large foundation, trained on synthetic-only pairs
(see `summary.json` for configs, dataset gates, and held-out scores).

| File | Intent | Bytes | sha256 | keccak256 |
|---|---|---|---|---|
| `TOKEN_TOTAL_SUPPLY_VERIFY.safetensors` | TOKEN_TOTAL_SUPPLY_VERIFY | 6,308,792 | `2f3b2cbeb6895fe1f55938723d3a3dae8e9aad4b562b5d908278a6b1e0318bf4` | `0x967695545720a2eb2d32a09d9558cfcf148e29e4a5551023af9f84123653b134` |
| `ONCHAIN_METRIC_VERIFY.safetensors` | ONCHAIN_METRIC_VERIFY | 3,162,928 | `482f47c81cb36503091cffa0b8a878c1c7798c43a36b0e0a92d1bf834591b859` | `0x6a3076f18810be8616f96c97540c3b1fdd77e71d5779503e9d1979857b58c1a9` |

- Supply: rank 16, alpha 32, seed 42, lr 7e-05, 3 epochs; val 0.8811 / test 0.8865 (foundation test 0.6595).
- Metric: rank 8, alpha 16, seed 7, lr 1e-04, 3 epochs; val 0.9000 / test 0.8944 (foundation test 0.7611).
- Foundation hash `ec915083f2861de46875bfafee1a9c93070d81d71a91cb22689a4adb4705b726`,
  tokenizer hash `8bfb874b90f3b3ea9481289bf351eef77462f0935f526ea107f53789708cc5d4`.
- Registration URLs pin these files at a specific commit:
  `https://raw.githubusercontent.com/OlsOls4/traptest/<commit>/adapters/<INTENT>.safetensors`

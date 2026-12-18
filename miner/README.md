# TrapTest Verity — Telegraph miner

Deterministic, keyless, Python-stdlib-only miner for fourteen Telegraph
intents. Every answer is read from public sources at request time and
cross-checked across independent sources where possible. Definitive
negative answers (tx `not_found`, DNS `has_record: false`, TLS
`certificate_valid: false`) are HTTP 200 answers; unsupported input is
4xx; 5xx only when no upstream source answered at all.

| Intent | Endpoint | Sources |
|---|---|---|
| `ONCHAIN_TX_LOOKUP_GENERAL` | `GET /v1/tx?tx_hash=&chain=` | 2–4 public RPCs/chain in parallel + Blockscout fallback for pruned txs |
| `WALLET_BALANCE_CHECK_GENERAL` | `GET /v1/wallet-balance?address=&chain=&token=` | Pinned-block balance from 2 RPCs; ENS resolution; ERC-20 by contract or known symbol (on-chain `symbol()` verified) |
| `GAS_PRICE_GENERAL` | `GET /v1/gas?chain=` | Median `eth_gasPrice` (3 RPCs), `eth_feeHistory` base fee, native price for transfer fee |
| `CVE_LOOKUP_CVSS` | `GET /v1/cve?cve_id=` | NVD API 2.0, CVE Services fallback; 24h CDN cache |
| `DNS_RECORD_LOOKUP_GENERAL` | `GET /v1/dns?name=&record_type=` | Cloudflare + Google DoH |
| `EMAIL_SECURITY_GENERAL` | `GET /v1/email-security?domain=&record_type=` | Cloudflare + Google DoH; `lookup_ok` = DNS status 0 |
| `SSL_VERIFICATION_CERT` | `GET /v1/ssl?host=` | Direct TLS handshake, full verification; verified-HTTPS fallback |
| `FX_NOW_EUR`, `FX_NOW_CAD`, `FX_NOW_SEK` | `GET /v1/fx?currency=` | Median of Coinbase, Frankfurter (ECB), ExchangeRate-API |
| `CURRENCY_EXCHANGE_CONVERT` | `GET /v1/fx-convert?from_currency=&to_currency=&amount=` | Cross rate of median USD FX readings |
| `WEATHER_CHECK_TEMPERATURE` | `GET /v1/weather?location=` | Open-Meteo geocoding + current conditions, wttr.in fallback |
| `TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL` | `GET /v1/token-supply?token=` | On-chain `totalSupply()`/`decimals()`, symbol verified |
| `CRYPTO_PRICE_USD` | `GET /v1/crypto-price?symbol=` | Median of Coinbase, Kraken, Bitstamp |

Registration 6496, slug `traptest-verity`, live at
https://traptest-verity.vercel.app — self-evaluation evidence at
`/evidence.json`.

Chains: ethereum, base, arbitrum, optimism, polygon, bsc, avalanche,
ethereum-sepolia, base-sepolia (aliases + numeric ids accepted; unknown
chain on tx lookup triggers a search across supported chains).

## Run locally

```bash
python3 server.py 8787
curl 'http://127.0.0.1:8787/v1/tx?tx_hash=0xd47a090fee50ae43d3af7dcb03eced0be6c98a48b3aa92dc21a8c4d9d784ae96&chain=base-sepolia'
```

## Tests

```bash
python3 -m unittest discover -s tests -v   # offline, faked upstreams
python3 tests/live_smoke.py                # live, read-only, ~1 min
python3 scripts/validate_yaml.py miner.yaml
```

## Deploy (Vercel, no build step, no dependencies)

The deployment root is this directory. `api/*.py` are serverless
handlers (thin wrappers over `verity.py`); `vercel.json` rewrites
`/v1/*` to them and serves `miner.yaml` statically at `/miner.yaml`.
Note `api/ssl-check.py` is deliberately not `api/ssl.py`, which would
shadow the stdlib `ssl` module.

After deploying, confirm the production URL. If it is not
`https://traptest-verity.vercel.app`, edit `base_url` in `miner.yaml`
and redeploy **before** registering: the node verifies the hosted YAML
bytes against the on-chain SHA-256.

## Register (Ethereum Sepolia, test USDC bond)

```bash
PYTHONPATH=$HOME/.local/lib/python3.12/site-packages \
  python3 scripts/register.py \
  --yaml-url https://traptest-verity.vercel.app/miner.yaml
# dry-run: balances, bond quote, canonical checks, slug check, simulation
# add --send --i-confirm-register to approve the bond and register
```

Bond for 10 intents: 1.87 test USDC (freely mintable). `minPriceUsdc`
is 10000 ($0.01, the floor). Activation takes ~10–15 minutes, then the
node grades up to 5 validation questions per intent; every intent must
pass. Scoring epochs are 3 hours; two consecutive unreachable epochs
disqualify an intent, so the deployment must stay up through judging.
Fix a rejected YAML with `--update-id <id>` (same id/slug), never by
re-registering the slug.

## Live deployment (Part 2, 18 Dec 2026)

- Endpoint: https://traptest-verity.vercel.app (`GET /health`,
  `GET /miner.yaml`)
- Registered on Ethereum Sepolia (testnet): registrationId 6496,
  slug `traptest-verity`, bond 1.87 test USDC for 10 intents,
  registerMiner tx
  `0x509479d7b66908a375fffa1537b94a8ae8e42f73f800041656e9ab8fb3c2c2e5`
  (block 12365743). Zero real cost; testnet only.

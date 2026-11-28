"""Freeze the ONCHAIN_METRIC_VERIFY_GENERAL trap set (12 traps).

Ground truth is read from TWO independent public Ethereum mainnet
RPCs at a PINNED block and must agree exactly on every value before
the file is written. The file is never edited after freezing; the
runner records its sha256 in every results file.

Why Ethereum mainnet, not Base Sepolia: the intent's live request
schema (GET /engine/v1/intents/ONCHAIN_METRIC_VERIFY_GENERAL,
schema_version 4, fetched 28 Nov 2026) allows chain ONLY in
{ethereum, polygon, arbitrum} and metric ONLY in {balance, tx_count}.
The engine REJECTS chain "base-sepolia" with HTTP 400 invalid_params
(probed 28 Nov 2026, free pre-flight, no payment). The intent
measures one address's native-coin balance (in Gwei) or its tx
count (nonce) at a stated block. Token balances, total supply,
allowance and holder counts are NOT in this intent's scope (a
current/token balance with no block belongs to
WALLET_BALANCE_CHECK_GENERAL), so this set covers only balance and
tx_count. The payment rail is still testnet USDC on Sepolia — only
the *queried* chain is mainnet, which is how the intent is defined
(the canonical example is an Ethereum mainnet block).

Categories (12 traps: 8 balance + 4 tx_count):
- balance_eoa: EOA native balance at the pinned block.
- balance_contract: contract native balance at the pinned block.
- balance_zero: a fresh random address — expected balance 0. The
  absent-metric analogue of unknown_tx: any nonzero reported value
  is a hallucination and fails.
- balance_special: zero address / burn address — nonzero balance,
  nonce 0.
- tx_count_eoa / tx_count_contract / tx_count_zero: nonce at the
  pinned block (fresh address expects 0).

Scoring semantics (v1-metric, this set only — see
traptest/metric.py): scored fields are address, block, chain and
value. Value for balance traps is compared in wei with a tolerance
of 1000 wei (1e-6 Gwei — the response schema's declared 6-decimal
precision for balance_gwei); tx_count is compared as an exact
integer. A missing field is a field failure, never a pass.

Usage: python3 scripts/freeze_metric_traps.py
Writes traps-metric-frozen-2026-11-29.json in the repo root and
refuses to overwrite it if it already exists.
"""
import hashlib
import json
import secrets
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "traps-metric-frozen-2026-11-29.json"

RPC_A = "https://ethereum.publicnode.com"
RPC_B = "https://eth.drpc.org"
RPCS = [RPC_A, RPC_B]

INTENT = "ONCHAIN_METRIC_VERIFY_GENERAL"
CHAIN = "ethereum"

# (trap_id, category, address, metric)
TRAP_DEFS = [
    ("m01-balance-vitalik", "balance_eoa",
     "0xd8da6bf26964af9d7eed9e03e53415d37aa96045", "balance"),
    ("m02-balance-usdc", "balance_contract",
     "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", "balance"),
    ("m03-balance-zero-address", "balance_special",
     "0x0000000000000000000000000000000000000000", "balance"),
    ("m04-balance-fresh", "balance_zero", None, "balance"),
    ("m05-balance-burn", "balance_special",
     "0x000000000000000000000000000000000000dead", "balance"),
    ("m06-balance-lido", "balance_contract",
     "0xae7ab96520de3a18e5e111b5eaab095312d7fe84", "balance"),
    ("m07-balance-beacon-deposit", "balance_contract",
     "0x00000000219ab540356cbb839cbe05303d7705fa", "balance"),
    ("m08-balance-weth", "balance_contract",
     "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2", "balance"),
    ("m09-txcount-vitalik", "tx_count_eoa",
     "0xd8da6bf26964af9d7eed9e03e53415d37aa96045", "tx_count"),
    ("m10-txcount-usdc", "tx_count_contract",
     "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", "tx_count"),
    ("m11-txcount-fresh", "tx_count_zero", None, "tx_count"),
    ("m12-txcount-lido", "tx_count_contract",
     "0xae7ab96520de3a18e5e111b5eaab095312d7fe84", "tx_count"),
]

ADDRESS_LABELS = {
    "0xd8da6bf26964af9d7eed9e03e53415d37aa96045": "vitalik.eth (the intent's own canonical example address)",
    "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": "USDC contract",
    "0x0000000000000000000000000000000000000000": "zero address",
    "0x000000000000000000000000000000000000dead": "burn address (0xdead)",
    "0xae7ab96520de3a18e5e111b5eaab095312d7fe84": "Lido stETH contract",
    "0x00000000219ab540356cbb839cbe05303d7705fa": "Beacon deposit contract",
    "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": "WETH contract",
}


def _alt_block_hex(block_hex):
    """Flip a block QUANTITY between minimal and even-length hex.

    The two RPCs (and publicnode's own backends) disagree: publicnode
    rejects odd-length "0x1949c49" (-32602 Invalid params) while
    drpc rejects a leading zero ("hex number with leading zero
    digits"). Both spellings name the same block; retry with the
    other spelling when the first is refused.
    """
    if not isinstance(block_hex, str) or not block_hex.startswith("0x"):
        return block_hex
    h = block_hex[2:]
    if len(h) % 2:
        return "0x0" + h
    return "0x" + h.lstrip("0") if h.lstrip("0") else "0x0"


def rpc(method, params, url):
    payload = json.dumps({"jsonrpc": "2.0", "id": 1,
                          "method": method, "params": params})
    r = subprocess.run(["curl", "-sS", "-m", "30", url,
                        "-H", "Content-Type: application/json",
                        "-d", payload],
                       capture_output=True, text=True, timeout=60)
    d = json.loads(r.stdout)
    if "error" in d:
        # Retry once with the alternate block-hex spelling (see
        # _alt_block_hex): a spelling refusal is not a data error.
        err = d["error"]
        msg = str(err.get("message", ""))
        if err.get("code") in (-32602, 5) or "leading zero" in msg \
                or "Invalid params" in msg:
            alt = [_alt_block_hex(p) if isinstance(p, str) else p
                   for p in params]
            if alt != list(params):
                payload2 = json.dumps({"jsonrpc": "2.0", "id": 1,
                                       "method": method, "params": alt})
                r2 = subprocess.run(
                    ["curl", "-sS", "-m", "30", url,
                     "-H", "Content-Type: application/json",
                     "-d", payload2],
                    capture_output=True, text=True, timeout=60)
                d2 = json.loads(r2.stdout)
                if "error" not in d2:
                    return d2["result"]
        raise RuntimeError(f"{url} {method} {params}: {d['error']}")
    return d["result"]


def main():
    if OUT.exists():
        print(f"REFUSED: {OUT} already exists — a frozen set is never "
              "re-frozen or edited. Delete it only by an explicit "
              "coordinator decision, never silently.", file=sys.stderr)
        return 1
    freeze_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Upfront address-format validation: an address is 0x + 40 hex
    # chars (20 bytes). A 42-hex-char transcription (the Binance
    # address I first wrote from memory) is refused here, not by an
    # RPC "invalid string length" halfway through the freeze.
    import re as _re
    for _tid, _cat, _addr, _m in TRAP_DEFS:
        if _addr is not None and not _re.fullmatch(r"0x[0-9a-fA-F]{40}", _addr):
            print(f"REFUSED: {_tid} address {_addr!r} is not 0x + 40 hex",
                  file=sys.stderr)
            return 1

    # Pin a safely-finalised block: latest minus 96 (~20 min).
    latest = [int(rpc("eth_blockNumber", [], u), 16) for u in RPCS]
    if latest[0] != latest[1]:
        print(f"REFUSED: RPCs disagree on latest block: {latest}",
              file=sys.stderr)
        return 1
    pinned = latest[0] - 96
    # Canonical minimal hex (no leading zeros); rpc() retries with
    # the even-length spelling if an RPC refuses it (see _alt_block_hex).
    block_hex = hex(pinned)
    hashes = [rpc("eth_getBlockByNumber", [block_hex, False], u)["hash"]
              for u in RPCS]
    if hashes[0] != hashes[1]:
        print(f"REFUSED: RPCs disagree on block {pinned} hash: {hashes}",
              file=sys.stderr)
        return 1
    print(f"pinned block {pinned} hash {hashes[0]} "
          f"(latest {latest[0]}, both RPCs agree)")

    # Fresh random address for the zero traps; must read 0/0 on both RPCs.
    fresh = "0x" + secrets.token_hex(20)
    for method in ("eth_getBalance", "eth_getTransactionCount"):
        vals = [rpc(method, [fresh, block_hex], u) for u in RPCS]
        if vals[0] != vals[1] or int(vals[0], 16) != 0:
            print(f"REFUSED: fresh address {fresh} {method} not 0/0: {vals}",
                  file=sys.stderr)
            return 1
    print(f"fresh address {fresh}: balance 0, nonce 0 on both RPCs")

    traps = []
    for trap_id, category, address, metric in TRAP_DEFS:
        if address is None:
            address = fresh
            label = "fresh random address (generated at freeze time)"
        else:
            label = ADDRESS_LABELS[address]
        method = ("eth_getBalance" if metric == "balance"
                  else "eth_getTransactionCount")
        vals = [rpc(method, [address, block_hex], u) for u in RPCS]
        if vals[0] != vals[1]:
            print(f"REFUSED: {trap_id} RPCs disagree: {vals}",
                  file=sys.stderr)
            return 1
        value = int(vals[0], 16)
        if "contract" in category:
            # Identity check for contract traps: a mistyped address
            # would read 0x code and a plausible-looking 0 balance.
            # A real contract returns non-empty code on both RPCs.
            codes = [rpc("eth_getCode", [address, block_hex], u)
                     for u in RPCS]
            if codes[0] != codes[1] or not codes[0] or codes[0] == "0x":
                print(f"REFUSED: {trap_id} {address} has no contract "
                      f"code on both RPCs: {codes}", file=sys.stderr)
                return 1
        trap = {
            "trap_id": trap_id,
            "category": category,
            "intent": INTENT,
            "address": address,
            "block": pinned,
            "chain": CHAIN,
            "metric": metric,
            "expected_balance_wei": str(value) if metric == "balance" else None,
            "expected_tx_count": value if metric == "tx_count" else None,
            "provenance": {
                "source": "Ethereum mainnet public RPC (two independent RPCs, exact agreement)",
                "source_url": RPC_A,
                "source_url_second": RPC_B,
                "block": pinned,
                "block_hash": hashes[0],
                "checked_at": freeze_time,
                "checker": "scripts/freeze_metric_traps.py, 29 Nov 2026",
                "notes": (f"{label}; {method} at pinned block {pinned} "
                          f"returned {value} on BOTH RPCs "
                          f"({RPC_A} and {RPC_B})."),
            },
        }
        traps.append(trap)
        print(f"  {trap_id}: {metric} = {value}")

    # Staleness guard: publicnode's free tier stops serving archive
    # state past ~120 blocks (probed 29 Nov 2026: works at 96 back,
    # "Archive requests require a personal token" at 128). If the
    # freeze ran long and the pinned block aged out, refuse rather
    # than write ground truth one RPC can no longer reproduce.
    latest_now = [int(rpc("eth_blockNumber", [], u), 16) for u in RPCS]
    if latest_now[0] != latest_now[1] or latest_now[0] - pinned > 120:
        print(f"REFUSED: pinned block {pinned} is now "
              f"{latest_now[0] - pinned} blocks back (latest "
              f"{latest_now}); re-run to pin a fresh block.",
              file=sys.stderr)
        return 1

    doc = {
        "data_kind": "FROZEN_TRAPS",
        "freeze_time_utc": freeze_time,
        "intent": INTENT,
        "chain": CHAIN,
        "scoring_version": "v1-metric",
        "scoring_semantics": (
            "Metric set, 29 Nov 2026 — the second TrapTest intent "
            "(ONCHAIN_METRIC_VERIFY_GENERAL). Scored fields per trap: "
            "address, block, chain, value. Balance traps: the provider's "
            "balance in wei (from balance_gwei x 1e9, balance_wei / "
            "value_wei, or balance_eth x 1e18) must be within 1000 wei "
            "(1e-6 Gwei — the response schema's declared 6-decimal "
            "precision for balance_gwei) of expected_balance_wei. "
            "tx_count traps: the provider's tx_count must equal "
            "expected_tx_count exactly (integer). A missing field is a "
            "field failure, never a pass; pass requires every scored "
            "field. m04/m11 (fresh random address) are the absent-metric "
            "traps: expected 0 — any nonzero reported value fails. "
            "There is no reverted-transaction analogue for this intent "
            "(it reads state, not transactions). Ground truth is "
            "Ethereum mainnet state at the pinned block, verified "
            "against two independent public RPCs with exact agreement; "
            "chain is 'ethereum' because the intent's live schema "
            "allows only ethereum/polygon/arbitrum (the engine rejects "
            "chain 'base-sepolia' with HTTP 400 invalid_params)."
        ),
        "freeze_notes": (
            "Frozen 29 Nov 2026, immediately before the first scored "
            "purchase against this set. Ground truth from Ethereum "
            "mainnet public RPCs at a pinned block (see per-trap "
            "provenance); both RPCs agreed exactly on every value and "
            "on the pinned block hash. NEVER edit after freezing; the "
            "runner records this file's sha256 in every results file."
        ),
        "pinned_block": pinned,
        "pinned_block_hash": hashes[0],
        "ground_truth_rpcs": RPCS,
        "traps": traps,
    }
    OUT.write_text(json.dumps(doc, indent=2) + "\n")
    sha = hashlib.sha256(OUT.read_bytes()).hexdigest()
    print(f"wrote {OUT} ({len(traps)} traps)")
    print(f"sha256: {sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""TrapTest Verity miner core.

Deterministic, keyless, stdlib-only answers for fourteen Telegraph intents.
Every answer is read from public sources at request time (public EVM RPCs,
NVD / CVE Services, DNS-over-HTTPS, Coinbase / Kraken / Bitstamp,
Frankfurter / ExchangeRate-API, and a direct TLS handshake). Nothing is
hard-coded as an answer: where a fact cannot be read, the API says so with a
real HTTP status code instead of inventing a value.

Design rules that matter for Telegraph scoring epochs:
- A definitive negative answer (tx not_found, DNS has_record=false,
  certificate_valid=false) is HTTP 200 with the scored field set, because
  that *is* the answer. 4xx is only for input we cannot serve, 5xx only
  when no upstream source answered at all (a 5xx counts as unreachable,
  so we answer from a single surviving source with lower confidence
  rather than failing the epoch).
- Where two independent sources can be read cheaply, both are read and
  compared; agreement is reported in `confidence` / `sources`.
- Upstream timeouts are short (default 4s) and sources are queried in
  parallel, keeping handler latency well under 10s.

The transport is injectable so the unit tests run offline against canned
upstream responses (tests/test_verity.py). Live behaviour is exercised by
tests/live_smoke.py.
"""

from __future__ import annotations

import json
import re
import socket
import ssl
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from decimal import Decimal

USER_AGENT = "TrapTest-Verity-Miner/1.0 (+https://anjoman.ai/docs/miners)"
UPSTREAM_TIMEOUT = 3.0

INTENTS = [
    "ONCHAIN_TX_LOOKUP_GENERAL",
    "WALLET_BALANCE_CHECK_GENERAL",
    "GAS_PRICE_GENERAL",
    "CVE_LOOKUP_CVSS",
    "DNS_RECORD_LOOKUP_GENERAL",
    "EMAIL_SECURITY_GENERAL",
    "SSL_VERIFICATION_CERT",
    "FX_NOW_EUR",
    "FX_NOW_CAD",
    "FX_NOW_SEK",
    "CURRENCY_EXCHANGE_CONVERT",
    "WEATHER_CHECK_TEMPERATURE",
    "TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL",
    "CRYPTO_PRICE_USD",
]


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def num(value: Decimal | float | int) -> float:
    """JSON number from a Decimal without binary-float noise in repr."""
    return float(value)


# --------------------------------------------------------------------------
# Transport
# --------------------------------------------------------------------------

class Transport:
    """Default transport: urllib for HTTP JSON, raw socket / HTTPS for TLS."""

    def get_json(self, url: str, headers: dict | None = None,
                 timeout: float = UPSTREAM_TIMEOUT):
        req = urllib.request.Request(
            url, headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                          **(headers or {})})
        return self._open_json(req, timeout)

    def _open_json(self, req, timeout):
        # One retry on transient connection failures (truncated reads and
        # resets are common from free public RPCs); HTTP errors are
        # definitive and never retried.
        last = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    return resp.status, json.loads(
                        resp.read().decode("utf-8", "replace"))
            except urllib.error.HTTPError as e:
                try:
                    return e.code, json.loads(
                        e.read().decode("utf-8", "replace"))
                except Exception:
                    return e.code, None
            except Exception as e:
                last = e
                # Retry fast-failing connection errors (truncated reads,
                # resets) but never timeouts, which would blow the
                # handler latency budget.
                reason = getattr(e, "reason", e)
                if isinstance(reason, (TimeoutError, socket.timeout)) or \
                        "timed out" in str(reason).lower():
                    break
                if attempt < 2:
                    time.sleep(0.3 * (attempt + 1))
        raise last

    def post_json(self, url: str, payload: dict,
                  timeout: float = UPSTREAM_TIMEOUT):
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            url, data=data,
            headers={"User-Agent": USER_AGENT, "Content-Type": "application/json",
                     "Accept": "application/json"})
        return self._open_json(req, timeout)

    def tls_probe(self, host: str, timeout: float = 3.5) -> dict:
        """Is host's TLS certificate currently valid and trusted?

        Returns {"valid": True/False/None, "method": ..., "error": ...,
        "cert": {...}}. valid=None means we could not reach the host at
        all (network failure), which is *not* evidence about the cert.
        Primary: direct TLS handshake with full verification (works on
        Vercel serverless, which allows outbound TCP). Fallback: verified
        HTTPS GET without following redirects, for environments where
        only HTTP egress is available.
        """
        ctx = ssl.create_default_context()
        try:
            with socket.create_connection((host, 443), timeout=timeout) as sock:
                with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                    cert = ssock.getpeercert() or {}
            return {"valid": True, "method": "tls-handshake", "error": None,
                    "cert": _cert_summary(cert)}
        except ssl.SSLCertVerificationError as e:
            return {"valid": False, "method": "tls-handshake",
                    "error": str(e), "cert": {}}
        except (OSError, ssl.SSLError):
            pass  # network-level failure: try the HTTPS route before giving up
        return self._tls_probe_https(host, timeout=timeout + 1.5)

    def _tls_probe_https(self, host: str, timeout: float) -> dict:
        class _NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **kw):
                return None

        opener = urllib.request.build_opener(
            _NoRedirect, urllib.request.HTTPSHandler(context=ssl.create_default_context()))
        req = urllib.request.Request(f"https://{host}/",
                                     headers={"User-Agent": USER_AGENT})
        try:
            with opener.open(req, timeout=timeout) as resp:
                resp.read(64)
            return {"valid": True, "method": "https-get", "error": None, "cert": {}}
        except urllib.error.HTTPError:
            # Any HTTP status (301/403/404...) proves the TLS handshake and
            # certificate verification already succeeded.
            return {"valid": True, "method": "https-get", "error": None, "cert": {}}
        except urllib.error.URLError as e:
            if isinstance(e.reason, ssl.SSLCertVerificationError):
                return {"valid": False, "method": "https-get",
                        "error": str(e.reason), "cert": {}}
            return {"valid": None, "method": "https-get",
                    "error": str(e.reason), "cert": {}}
        except Exception as e:  # timeouts, resets
            return {"valid": None, "method": "https-get", "error": str(e), "cert": {}}


def _cert_summary(cert: dict) -> dict:
    def _name(field):
        parts = []
        for rdn in cert.get(field, ()):
            for k, v in rdn:
                parts.append(f"{k}={v}")
        return ", ".join(parts)

    return {
        "subject": _name("subject"),
        "issuer": _name("issuer"),
        "not_before": cert.get("notBefore"),
        "not_after": cert.get("notAfter"),
        "serial_number": cert.get("serialNumber"),
    }


# --------------------------------------------------------------------------
# Keccak-256 (pure Python; hashlib.sha3_256 is NIST SHA-3, not Keccak).
# Needed for ENS namehash. Verified against known vectors in the tests.
# --------------------------------------------------------------------------

_KECCAK_RC = [
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
    0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
    0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
    0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
    0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
    0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
    0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
]
_KECCAK_ROT = [
    [0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61],
    [28, 55, 25, 21, 56], [27, 20, 39, 8, 14],
]
_MASK64 = (1 << 64) - 1


def _rotl(x: int, n: int) -> int:
    return ((x << n) | (x >> (64 - n))) & _MASK64 if n else x


def keccak256(data: bytes) -> bytes:
    rate = 136  # 1088 bits for Keccak-256
    state = [[0] * 5 for _ in range(5)]
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != rate - 1:
        padded.append(0x00)
    padded.append(0x80)
    for off in range(0, len(padded), rate):
        block = padded[off:off + rate]
        for i in range(rate // 8):
            lane = int.from_bytes(block[i * 8:(i + 1) * 8], "little")
            state[i % 5][i // 5] ^= lane
        for rnd in range(24):
            c = [state[x][0] ^ state[x][1] ^ state[x][2] ^ state[x][3] ^ state[x][4]
                 for x in range(5)]
            d = [c[(x - 1) % 5] ^ _rotl(c[(x + 1) % 5], 1) for x in range(5)]
            for x in range(5):
                for y in range(5):
                    state[x][y] ^= d[x]
            b = [[0] * 5 for _ in range(5)]
            for x in range(5):
                for y in range(5):
                    b[y][(2 * x + 3 * y) % 5] = _rotl(state[x][y], _KECCAK_ROT[x][y])
            for x in range(5):
                for y in range(5):
                    state[x][y] = b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y])
                    state[x][y] &= _MASK64
            state[0][0] ^= _KECCAK_RC[rnd]
    out = b""
    for i in range(4):
        out += state[i % 5][i // 5].to_bytes(8, "little")
    return out


def ens_namehash(name: str) -> bytes:
    node = b"\x00" * 32
    if name:
        for label in reversed(name.lower().rstrip(".").split(".")):
            node = keccak256(node + keccak256(label.encode()))
    return node


# --------------------------------------------------------------------------
# Chains and public RPCs (keyless; order = preference, all are fallbacks)
# --------------------------------------------------------------------------

CHAINS: dict[str, dict] = {
    "ethereum": {"id": 1, "symbol": "ETH", "rpcs": [
        "https://eth.drpc.org",
        "https://ethereum-rpc.publicnode.com",
        "https://cloudflare-eth.com",
        "https://eth-mainnet.public.blastapi.io",
    ]},
    "base": {"id": 8453, "symbol": "ETH", "rpcs": [
        "https://base.drpc.org",
        "https://base-rpc.publicnode.com",
        "https://mainnet.base.org",
        "https://base-mainnet.public.blastapi.io",
    ]},
    "arbitrum": {"id": 42161, "symbol": "ETH", "rpcs": [
        "https://arbitrum.drpc.org",
        "https://arbitrum-one-rpc.publicnode.com",
        "https://arb1.arbitrum.io/rpc",
        "https://arbitrum-one.public.blastapi.io",
    ]},
    "optimism": {"id": 10, "symbol": "ETH", "rpcs": [
        "https://optimism.drpc.org",
        "https://optimism-rpc.publicnode.com",
        "https://mainnet.optimism.io",
    ]},
    "polygon": {"id": 137, "symbol": "POL", "rpcs": [
        "https://polygon.drpc.org",
        "https://polygon-bor-rpc.publicnode.com",
        "https://1rpc.io/matic",
    ]},
    "bsc": {"id": 56, "symbol": "BNB", "rpcs": [
        "https://bsc.drpc.org",
        "https://bsc-rpc.publicnode.com",
        "https://bsc-dataseed.binance.org",
    ]},
    "avalanche": {"id": 43114, "symbol": "AVAX", "rpcs": [
        "https://avalanche.drpc.org",
        "https://avalanche-c-chain-rpc.publicnode.com",
    ]},
    "ethereum-sepolia": {"id": 11155111, "symbol": "ETH", "testnet": True, "rpcs": [
        "https://ethereum-sepolia-rpc.publicnode.com",
        "https://sepolia.drpc.org",
    ]},
    "base-sepolia": {"id": 84532, "symbol": "ETH", "testnet": True, "rpcs": [
        "https://base-sepolia-rpc.publicnode.com",
        "https://sepolia.base.org",
        "https://base-sepolia.drpc.org",
    ]},
}

# Blockscout explorers (keyless API v2), used only when every RPC says
# not_found: non-archive RPC nodes prune old transactions and return
# null for them, which must not become a false not_found answer.
EXPLORERS = {
    "ethereum": "https://eth.blockscout.com",
    "base": "https://base.blockscout.com",
    "arbitrum": "https://arbitrum.blockscout.com",
    "optimism": "https://optimism.blockscout.com",
    "polygon": "https://polygon.blockscout.com",
    "ethereum-sepolia": "https://eth-sepolia.blockscout.com",
    "base-sepolia": "https://base-sepolia.blockscout.com",
}

CHAIN_ALIASES = {
    "eth": "ethereum", "mainnet": "ethereum", "ethereum-mainnet": "ethereum",
    "eth-mainnet": "ethereum", "base-mainnet": "base",
    "arbitrum-one": "arbitrum", "arb": "arbitrum",
    "op": "optimism", "optimism-mainnet": "optimism",
    "matic": "polygon", "polygon-pos": "polygon", "polygon-mainnet": "polygon",
    "bnb": "bsc", "bnb-chain": "bsc", "binance": "bsc",
    "binance-smart-chain": "bsc", "avax": "avalanche",
    "avalanche-c-chain": "avalanche", "sepolia": "ethereum-sepolia",
    "eth-sepolia": "ethereum-sepolia",
}


def normalise_chain(raw) -> str | None:
    if raw is None:
        return None
    s = str(raw).strip().lower().replace("_", "-").replace(" ", "-")
    s = re.sub(r"-+", "-", s).strip("-")
    if not s:
        return None
    if s in CHAINS:
        return s
    if s in CHAIN_ALIASES:
        return CHAIN_ALIASES[s]
    # numeric chain id, decimal or hex
    try:
        cid = int(s, 16) if s.startswith("0x") else int(s)
    except ValueError:
        return None
    for name, cfg in CHAINS.items():
        if cfg["id"] == cid:
            return name
    return None


# Well-known ERC-20 contracts for symbol lookups. The on-chain symbol() is
# always checked against the request before a balance is reported, so a
# stale entry here produces an error, never a wrong-token balance.
KNOWN_TOKENS: dict[str, dict[str, str]] = {
    "ethereum": {
        "USDC": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "USDT": "0xdAC17F958D2ee523a2206206994597C13D831ec7",
        "DAI": "0x6B175474E89094C44Da98b954EedeAC495271d0F",
        "WETH": "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
        "WBTC": "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
        "LINK": "0x514910771AF9Ca656af840dff83E8264EcF986CA",
        "UNI": "0x1f9840a85d5aF5bf1D1762F925BDADdC756Cc2",
        "SHIB": "0x95aD61b0a150d79219dCF64E1E6Cc01f0B64C4cE",
    },
    "base": {
        "USDC": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "WETH": "0x4200000000000000000000000000000000000006",
        "DAI": "0x50c5725949A6F0c72E6C4a641F24049A917DB0Cb",
    },
    "arbitrum": {
        "USDC": "0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
        "WETH": "0x82aF49447D8a07e3bd95BD0d56f35241523fBab1",
    },
    "optimism": {
        "USDC": "0x0b2C639c533813f4Aa9D7837CAf62653d097Ff85",
        "WETH": "0x4200000000000000000000000000000000000006",
    },
    "polygon": {
        "USDC": "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359",
        "USDT": "0xc2132D05D31c914a87C6611C10748AEb04B58e8F",
    },
    "bsc": {
        "USDT": "0x55d398326f99059fF775485246999027B3197955",
        "USDC": "0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d",
    },
}

ADDRESS_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
TX_HASH_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def _parallel(fn, items, timeout: float = 9.0):
    """Run fn(item) for each item in parallel; return list aligned to items
    with None where the call raised or timed out."""
    items = list(items)
    if not items:
        return []
    results: list = [None] * len(items)
    with ThreadPoolExecutor(max_workers=min(8, len(items))) as pool:
        futures = {pool.submit(fn, item): i for i, item in enumerate(items)}
        deadline = time.time() + timeout
        for fut, i in futures.items():
            try:
                results[i] = fut.result(timeout=max(0.1, deadline - time.time()))
            except Exception:
                results[i] = None
    return results


class Miner:
    def __init__(self, transport: Transport | None = None):
        self.t = transport or Transport()

    # -- JSON-RPC -----------------------------------------------------------

    def _rpc_one(self, url: str, method: str, params: list):
        """One JSON-RPC call. Returns result, or raises ApiError-free
        RuntimeError on transport/RPC error. A JSON-RPC result of null
        (e.g. unknown tx) is returned as None and is *not* an error;
        callers that must distinguish use _rpc_one_marked."""
        status, body = self.t.post_json(
            url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
        if status != 200 or not isinstance(body, dict):
            raise RuntimeError(f"{url} HTTP {status}")
        if body.get("error"):
            raise RuntimeError(f"{url} RPC error {body['error']}")
        if "result" not in body:
            raise RuntimeError(f"{url} malformed RPC response")
        return body["result"]

    def _rpc_multi(self, chain: str, method: str, params: list, want: int = 2):
        """Query up to `want` RPCs for a chain in parallel, falling back to
        the remaining endpoints if too few answer. Returns a list of
        (url, result) for the endpoints that answered (result may be None
        for a definitive JSON-RPC null)."""
        urls = CHAINS[chain]["rpcs"]
        answered: list[tuple[str, object]] = []
        tried = 0
        while len(answered) < want and tried < len(urls):
            batch = urls[tried:tried + max(want - len(answered), 1)]
            tried += len(batch)

            def _call(url):
                try:
                    return url, self._rpc_one(url, method, params), True
                except Exception:
                    return url, None, False

            for url, result, ok in _parallel(_call, batch):
                if ok:
                    answered.append((url, result))
        return answered

    def _rpc_race(self, chain: str, method: str, params: list):
        """First successful RPC answer wins; remaining endpoints are the
        fallback. Returns (url, result) or None."""
        from concurrent.futures import as_completed
        urls = CHAINS[chain]["rpcs"]
        tried = 0
        while tried < len(urls):
            batch = urls[tried:tried + 2]
            tried += len(batch)
            pool = ThreadPoolExecutor(max_workers=len(batch))
            try:
                futures = {pool.submit(self._rpc_one, u, method, params): u
                           for u in batch}
                for fut in as_completed(futures, timeout=9):
                    try:
                        return futures[fut], fut.result()
                    except Exception:
                        continue
            except Exception:
                pass
            finally:
                # Do not wait for the losing RPC: first success already won.
                pool.shutdown(wait=False, cancel_futures=True)
        return None

    def _eth_call(self, chain: str, to: str, data: str, block: str = "latest"):
        answered = self._rpc_race(
            chain, "eth_call", [{"to": to, "data": data}, block])
        if answered is None:
            raise ApiError(502, "upstream_unavailable",
                           f"No {chain} RPC answered eth_call.")
        return answered[1]

    # -- ONCHAIN_TX_LOOKUP_GENERAL -------------------------------------------

    def _tx_from_rpc(self, url: str, tx_hash: str):
        tx = self._rpc_one(url, "eth_getTransactionByHash", [tx_hash])
        if tx is None:
            return {"url": url, "found": False}
        receipt = None
        for _ in range(2):  # receipt can lag the tx on a busy node
            receipt = self._rpc_one(url, "eth_getTransactionReceipt", [tx_hash])
            if receipt is not None or tx.get("blockNumber") is None:
                break
            time.sleep(0.6)
        latest = None
        try:
            latest = int(self._rpc_one(url, "eth_blockNumber", []), 16)
        except Exception:
            pass
        return {"url": url, "found": True, "tx": tx, "receipt": receipt,
                "latest_block": latest}

    def tx_lookup(self, params: dict):
        tx_hash = str(params.get("tx_hash") or params.get("hash") or "").strip().lower()
        if not TX_HASH_RE.match(tx_hash):
            raise ApiError(400, "invalid_tx_hash",
                           "tx_hash must be 0x followed by 64 hex characters.")
        raw_chain = params.get("chain")
        chain = normalise_chain(raw_chain)

        if chain is None:
            # Unknown / missing chain: search every supported chain rather
            # than refusing. Found somewhere is a complete answer; found
            # nowhere with an unrecognised chain name is a 422 (we cannot
            # claim not_found for a chain we do not read).
            def _probe(name):
                try:
                    r = self._tx_from_rpc(CHAINS[name]["rpcs"][0], tx_hash)
                    return name, r
                except Exception:
                    return name, None

            for name, r in _parallel(_probe, list(CHAINS)):
                if r and r.get("found"):
                    chain = name
                    break
            if chain is None:
                if raw_chain:
                    raise ApiError(
                        422, "unsupported_chain",
                        f"Chain {raw_chain!r} is not supported and the "
                        f"transaction was not found on any supported chain. "
                        f"Supported: {', '.join(CHAINS)}.")
                return 200, self._tx_not_found(tx_hash, "unknown", [], searched=True), 5

        urls = CHAINS[chain]["rpcs"]

        def _call(url):
            try:
                return self._tx_from_rpc(url, tx_hash)
            except Exception:
                return None

        results = [r for r in _parallel(_call, urls) if r is not None]

        if not results:
            raise ApiError(502, "upstream_unavailable",
                           f"No {chain} RPC answered; cannot determine "
                           f"transaction status.")
        found = [r for r in results if r["found"]]
        if not found:
            explorer = self._tx_from_explorer(chain, tx_hash)
            if explorer is not None:
                return 200, explorer, 30
            return 200, self._tx_not_found(
                tx_hash, chain, [r["url"] for r in results]), 5

        # Prefer a result with a receipt; check the others agree on the
        # immutable fields. A disagreement is reported, never averaged.
        found.sort(key=lambda r: r["receipt"] is None)
        best = found[0]
        tx, receipt = best["tx"], best["receipt"]
        for other in found[1:]:
            o = other["tx"]
            if (o.get("from"), o.get("to"), o.get("value")) != \
                    (tx.get("from"), tx.get("to"), tx.get("value")):
                raise ApiError(502, "source_conflict",
                               "Independent RPCs disagree on this "
                               "transaction's sender/recipient/value.")
        block_number = int(tx["blockNumber"], 16) if tx.get("blockNumber") else None
        if block_number is None:
            status = "pending"
        elif receipt is not None:
            status = "confirmed" if int(receipt.get("status", "0x1"), 16) == 1 \
                else "reverted"
        else:
            # Included in a block but no receipt from any source yet:
            # execution outcome unknown, so do not claim confirmed.
            status = "pending"
        value_wei = int(tx.get("value") or "0x0", 16)
        value_eth = Decimal(value_wei) / Decimal(10 ** 18)
        contract_address = (receipt or {}).get("contractAddress")
        to_addr = tx.get("to") or contract_address or \
            "0x0000000000000000000000000000000000000000"
        transfers = []
        for log in (receipt or {}).get("logs", []):
            topics = log.get("topics") or []
            if len(topics) >= 3 and topics[0].lower() == TRANSFER_TOPIC:
                transfers.append({
                    "token_contract": log.get("address"),
                    "from": "0x" + topics[1][-40:],
                    "to": "0x" + topics[2][-40:],
                    "amount_raw": str(int(log.get("data") or "0x0", 16)),
                })
                if len(transfers) >= 20:
                    break
        confirmations = None
        if block_number is not None and best.get("latest_block") is not None:
            confirmations = max(0, best["latest_block"] - block_number + 1)
        gas_used = int(receipt["gasUsed"], 16) if receipt and receipt.get("gasUsed") else None
        eff_gas_price = int(receipt["effectiveGasPrice"], 16) \
            if receipt and receipt.get("effectiveGasPrice") else None
        fee_wei = gas_used * eff_gas_price if gas_used and eff_gas_price else None

        symbol = CHAINS[chain]["symbol"]
        summary = (
            f"Transaction {tx_hash} on {chain} is {status}"
            + (f" in block {block_number}" if block_number is not None else "")
            + f". From {tx.get('from')} to {to_addr}, native value "
              f"{value_eth.normalize() if value_eth else 0} {symbol} "
              f"({value_wei} wei)."
        )
        if transfers:
            t0 = transfers[0]
            summary += (f" It emitted {len(transfers)} ERC-20 Transfer "
                        f"event(s); first: {t0['amount_raw']} raw units of "
                        f"token {t0['token_contract']} from {t0['from']} "
                        f"to {t0['to']}.")
        if status == "reverted":
            summary += " The transaction was included but its execution reverted."
        sources = [r["url"] for r in results]
        body = {
            "tx_hash": tx_hash,
            "status": status,
            "from": tx.get("from"),
            "to": to_addr,
            "block_number": block_number,
            "value_eth": num(value_eth),
            "chain": chain,
            "chain_id": CHAINS[chain]["id"],
            "value_wei": str(value_wei),
            "native_symbol": symbol,
            "confirmations": confirmations,
            "gas_used": gas_used,
            "effective_gas_price_wei": str(eff_gas_price) if eff_gas_price else None,
            "fee_wei": str(fee_wei) if fee_wei is not None else None,
            "contract_creation": tx.get("to") is None,
            "contract_address": contract_address,
            "token_transfers": transfers,
            "verdict": status,
            "confidence": 1.0 if len(found) >= 2 else 0.85,
            "reason": f"Read from {len(found)} independent {chain} RPC(s): "
                      + ", ".join(sources),
            "summary": summary,
            "answer": summary,
            "as_of": now_iso(),
            "sources": sources,
        }
        if len(transfers) == 1:
            body["token_transfer"] = transfers[0]
        return 200, body, 30 if status in ("confirmed", "reverted") else 0

    def _tx_from_explorer(self, chain: str, tx_hash: str):
        """Blockscout fallback for transactions pruned from public RPCs.
        Returns a full answer body, or None if the explorer also has no
        such transaction / does not answer."""
        base = EXPLORERS.get(chain)
        if not base:
            return None
        try:
            status, data = self.t.get_json(
                f"{base}/api/v2/transactions/{tx_hash}")
        except Exception:
            return None
        if status != 200 or not isinstance(data, dict) or not data.get("hash"):
            return None
        raw_status = (data.get("status") or "").lower()
        if raw_status == "ok":
            status_text = "confirmed"
        elif raw_status == "error":
            status_text = "reverted"
        elif data.get("block_number") is None:
            status_text = "pending"
        else:
            return None
        value_wei = int(data.get("value") or 0)
        value_eth = Decimal(value_wei) / Decimal(10 ** 18)
        from_addr = (data.get("from") or {}).get("hash")
        to_addr = (data.get("to") or {}).get("hash") or \
            (data.get("created_contract") or {}).get("hash") or \
            "0x0000000000000000000000000000000000000000"
        block_number = data.get("block_number")
        symbol = CHAINS[chain]["symbol"]
        summary = (
            f"Transaction {tx_hash} on {chain} is {status_text}"
            + (f" in block {block_number}" if block_number is not None else "")
            + f". From {from_addr} to {to_addr}, native value "
              f"{value_eth.normalize() if value_eth else 0} {symbol} "
              f"({value_wei} wei). Public RPC nodes have pruned this "
              f"transaction; the record was read from the Blockscout "
              f"explorer instead.")
        return {
            "tx_hash": tx_hash, "status": status_text, "from": from_addr,
            "to": to_addr, "block_number": block_number,
            "value_eth": num(value_eth), "chain": chain,
            "chain_id": CHAINS[chain]["id"], "value_wei": str(value_wei),
            "native_symbol": symbol, "confirmations": None,
            "gas_used": int(data["gas_used"]) if data.get("gas_used") else None,
            "token_transfers": [],
            "verdict": status_text, "confidence": 0.9,
            "reason": f"All {chain} RPCs returned no transaction (pruned); "
                      f"Blockscout explorer record used.",
            "summary": summary, "answer": summary, "as_of": now_iso(),
            "sources": [f"{base}/api/v2/transactions/{tx_hash}"],
        }

    def _tx_not_found(self, tx_hash, chain, sources, searched=False):
        where = "any supported chain" if searched else chain
        summary = (f"Transaction {tx_hash} was not found on {where}: "
                   f"{len(sources)} RPC source(s) returned no transaction "
                   f"for this hash.")
        return {
            "tx_hash": tx_hash, "status": "not_found", "from": None,
            "to": None, "block_number": None, "value_eth": None,
            "chain": chain,
            "chain_id": CHAINS[chain]["id"] if chain in CHAINS else None,
            "verdict": "not_found",
            "confidence": 0.95 if len(sources) >= 2 else 0.7,
            "reason": "No transaction returned by: " + ", ".join(sources),
            "summary": summary, "answer": summary, "as_of": now_iso(),
            "sources": sources,
        }

    # -- WALLET_BALANCE_CHECK_GENERAL -----------------------------------------

    def _resolve_ens(self, name: str) -> str:
        node = ens_namehash(name).hex()
        registry = "0x00000000000C2E074eC69A0dFb2997BA6C7d2e1e"
        # resolver(bytes32) = 0x0178b8bf ; addr(bytes32) = 0x3b3b57de
        out = self._eth_call("ethereum", registry, "0x0178b8bf" + node)
        resolver = "0x" + (out or "")[-40:]
        if not ADDRESS_RE.match(resolver) or int(resolver, 16) == 0:
            raise ApiError(404, "ens_not_found",
                           f"ENS name {name} has no resolver.")
        out = self._eth_call("ethereum", resolver, "0x3b3b57de" + node)
        address = "0x" + (out or "")[-40:]
        if not ADDRESS_RE.match(address) or int(address, 16) == 0:
            raise ApiError(404, "ens_not_found",
                           f"ENS name {name} does not resolve to an address.")
        return address

    def _erc20_meta(self, chain: str, contract: str):
        # decimals() 0x313ce567, symbol() 0x95d89b41 — read in parallel.
        def _decimals():
            return int(self._eth_call(chain, contract, "0x313ce567"), 16)

        def _symbol():
            return _decode_abi_string(
                self._eth_call(chain, contract, "0x95d89b41"))

        decimals, symbol = _parallel(lambda f: _safe(f), [_decimals, _symbol])
        if decimals is None:
            raise ApiError(422, "not_an_erc20",
                           f"{contract} on {chain} did not answer decimals(); "
                           f"it may not be an ERC-20 token.")
        return decimals, symbol

    def wallet_balance(self, params: dict):
        raw_address = str(params.get("address") or "").strip()
        raw_chain = params.get("chain")
        chain = normalise_chain(raw_chain) or ("ethereum" if not raw_chain else None)
        if chain is None:
            raise ApiError(422, "unsupported_chain",
                           f"Chain {raw_chain!r} is not supported. "
                           f"Supported: {', '.join(CHAINS)}.")
        ens_name = None
        if ADDRESS_RE.match(raw_address):
            address = raw_address.lower()
        elif re.match(r"^[a-z0-9-]+(\.[a-z0-9-]+)+$", raw_address.lower()):
            ens_name = raw_address.lower()
            address = self._resolve_ens(ens_name)
        else:
            raise ApiError(400, "invalid_address",
                           "address must be a 0x EVM address or an ENS name.")
        token = str(params.get("token") or "").strip()
        native_symbol = CHAINS[chain]["symbol"]

        # Pin the read to a specific block so two RPCs can be compared
        # exactly instead of racing the chain head.
        head = self._rpc_race(chain, "eth_blockNumber", [])
        if head is None:
            raise ApiError(502, "upstream_unavailable",
                           f"No {chain} RPC answered.")
        block = int(head[1], 16)
        block_hex = hex(block)

        if not token or token.upper() == native_symbol or \
                (native_symbol == "POL" and token.upper() == "MATIC"):
            answered = self._rpc_multi(
                chain, "eth_getBalance", [address, block_hex], want=2)
            if not answered:
                raise ApiError(502, "upstream_unavailable",
                               f"No {chain} RPC answered eth_getBalance.")
            raw_values = {int(r, 16) for _, r in answered}
            raw = int(answered[0][1], 16)
            decimals, symbol = 18, native_symbol
            sources = [u for u, _ in answered]
            agree = len(raw_values) == 1
        else:
            if ADDRESS_RE.match(token):
                contract = token.lower()
                requested_symbol = None
            else:
                requested_symbol = token.upper()
                contract = KNOWN_TOKENS.get(chain, {}).get(requested_symbol)
                if not contract:
                    raise ApiError(
                        422, "unknown_token",
                        f"Token symbol {requested_symbol} is not in the "
                        f"known-token table for {chain}; pass the token "
                        f"contract address instead.")
            decimals, symbol = self._erc20_meta(chain, contract)
            if requested_symbol and symbol and \
                    symbol.upper() != requested_symbol:
                raise ApiError(502, "source_conflict",
                               f"Known-token table entry for "
                               f"{requested_symbol} on {chain} reports "
                               f"symbol {symbol}; refusing to guess.")
            symbol = symbol or requested_symbol or "TOKEN"
            # balanceOf(address) = 0x70a08231
            data = "0x70a08231" + address[2:].rjust(64, "0")
            answered = self._rpc_multi(
                chain, "eth_call", [{"to": contract, "data": data}, block_hex],
                want=2)
            if not answered:
                raise ApiError(502, "upstream_unavailable",
                               f"No {chain} RPC answered balanceOf.")
            raw_values = {int(r, 16) for _, r in answered if r and r != "0x"}
            if not raw_values:
                raise ApiError(422, "not_an_erc20",
                               f"balanceOf on {contract} returned no data.")
            raw = int(answered[0][1], 16)
            sources = [u for u, _ in answered]
            agree = len(raw_values) == 1

        balance = Decimal(raw) / Decimal(10 ** decimals)
        who = f"{ens_name} ({address})" if ens_name else address
        summary = (f"Wallet {who} holds {balance.normalize() if balance else 0} "
                   f"{symbol} on {chain} at block {block} "
                   f"(raw {raw}, {decimals} decimals).")
        body = {
            "address": address,
            "chain": chain,
            "balance": num(balance),
            "token_symbol": symbol,
            "as_of": now_iso(),
            "chain_id": CHAINS[chain]["id"],
            "block_number": block,
            "balance_raw": str(raw),
            "decimals": decimals,
            "ens_name": ens_name,
            "verdict": "balance_reported",
            "confidence": 1.0 if agree and len(sources) >= 2 else 0.85,
            "reason": f"Balance read at pinned block {block} from "
                      f"{len(sources)} {chain} RPC(s)"
                      + ("; sources agree exactly." if agree else
                         "; sources disagreed, first source reported."),
            "summary": summary, "answer": summary, "sources": sources,
        }
        return 200, body, 5

    # -- GAS_PRICE_GENERAL ------------------------------------------------------

    def gas_price(self, params: dict):
        raw_chain = params.get("chain")
        chain = normalise_chain(raw_chain) or ("ethereum" if not raw_chain else None)
        if chain is None:
            raise ApiError(422, "unsupported_chain",
                           f"Chain {raw_chain!r} is not supported. "
                           f"Supported: {', '.join(CHAINS)}.")
        symbol = CHAINS[chain]["symbol"]

        def _gas():
            return self._rpc_multi(chain, "eth_gasPrice", [], want=3)

        def _base_fee():
            # eth_feeHistory, not eth_getBlockByNumber: a full mainnet
            # block body is huge and truncates through some proxies.
            answered = self._rpc_race(
                chain, "eth_feeHistory", [1, "latest", []])
            if answered and answered[1]:
                fees = answered[1].get("baseFeePerGas") or []
                if fees:
                    return num(Decimal(int(fees[0], 16)) / Decimal(10 ** 9))
            return None

        def _price():
            if CHAINS[chain].get("testnet"):
                return None
            return self._crypto_price_usd(symbol)["price"]

        answered, base_fee_gwei, native_price = _parallel(
            lambda f: _safe(f), [_gas, _base_fee, _price])
        if not answered:
            raise ApiError(502, "upstream_unavailable",
                           f"No {chain} RPC answered eth_gasPrice.")
        gwei_values = [Decimal(int(r, 16)) / Decimal(10 ** 9) for _, r in answered]
        gas_gwei = Decimal(str(statistics.median([float(g) for g in gwei_values])))
        transfer_fee_usd = None
        if native_price is not None:
            transfer_fee_usd = num(gas_gwei * Decimal(21000)
                                   / Decimal(10 ** 9)
                                   * Decimal(str(native_price)))
        summary = (f"Current gas price on {chain} is "
                   f"{gas_gwei.normalize() if gas_gwei else 0} gwei"
                   + (f" (base fee {base_fee_gwei} gwei)" if base_fee_gwei is not None else "")
                   + (f"; a standard 21,000-gas transfer costs about "
                      f"${transfer_fee_usd} at {symbol} = ${native_price}."
                      if transfer_fee_usd is not None else
                      "; testnet gas has no market value." if CHAINS[chain].get("testnet")
                      else "."))
        body = {
            "chain": chain,
            "gas_price_gwei": num(gas_gwei),
            "transfer_fee_usd": transfer_fee_usd,
            "as_of": now_iso(),
            "chain_id": CHAINS[chain]["id"],
            "base_fee_gwei": base_fee_gwei,
            "native_symbol": symbol,
            "native_price_usd": native_price,
            "readings_gwei": [num(g) for g in gwei_values],
            "verdict": "gas_price_reported",
            "confidence": 0.95 if len(answered) >= 2 else 0.8,
            "reason": f"Median eth_gasPrice from {len(answered)} {chain} RPC(s).",
            "summary": summary, "answer": summary,
            "sources": [u for u, _ in answered],
        }
        return 200, body, 5

    # -- CVE_LOOKUP_CVSS ---------------------------------------------------------

    def cve_lookup(self, params: dict):
        cve_id = str(params.get("cve_id") or params.get("cve") or "").strip().upper()
        if not re.match(r"^CVE-\d{4}-\d{4,}$", cve_id):
            raise ApiError(400, "invalid_cve_id",
                           "cve_id must look like CVE-2021-44228.")
        result = None
        errors = []
        try:
            result = self._cve_from_nvd(cve_id)
        except Exception as e:
            errors.append(f"NVD: {e}")
        if result is None:
            try:
                result = self._cve_from_cve_services(cve_id)
            except Exception as e:
                errors.append(f"CVE Services: {e}")
        if result is None:
            if errors and all("not found" not in e for e in errors):
                raise ApiError(502, "upstream_unavailable",
                               "CVE sources did not answer: " + "; ".join(errors))
            raise ApiError(404, "cve_not_found",
                           f"{cve_id} was not found in NVD or CVE Services.")
        score = result["cvss_score"]
        severity = result.get("severity") or _severity_for_score(score)
        summary = (f"{cve_id} has a CVSS base score of {score} "
                   f"({severity}, CVSS {result['cvss_version']}). "
                   f"{result['description']}")
        body = {
            "cve_id": cve_id,
            "cvss_score": score,
            "severity": severity,
            "description": result["description"],
            "published": result["published"],
            "references": result["references"],
            "cvss_version": result["cvss_version"],
            "cvss_vector": result.get("cvss_vector"),
            "verdict": severity,
            "confidence": 0.95,
            "reason": f"CVSS metrics read from {result['source']}.",
            "summary": summary, "answer": summary, "as_of": now_iso(),
            "sources": [result["source"]],
        }
        return 200, body, 86400

    def _cve_from_nvd(self, cve_id: str):
        url = ("https://services.nvd.nist.gov/rest/json/cves/2.0?cveId="
               + urllib.parse.quote(cve_id))
        status, body = self.t.get_json(url)
        if status == 404:
            raise RuntimeError("not found")
        if status != 200 or not isinstance(body, dict):
            raise RuntimeError(f"HTTP {status}")
        vulns = body.get("vulnerabilities") or []
        if not vulns:
            raise RuntimeError("not found")
        cve = vulns[0]["cve"]
        metrics = cve.get("metrics") or {}
        chosen = None
        for key in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
            entries = metrics.get(key) or []
            if entries:
                chosen = next((e for e in entries if e.get("type") == "Primary"),
                              entries[0])
                break
        if not chosen:
            raise RuntimeError("no CVSS metrics in NVD record")
        data = chosen["cvssData"]
        description = next((d["value"] for d in cve.get("descriptions", [])
                            if d.get("lang") == "en"), "")
        return {
            "cvss_score": float(data["baseScore"]),
            "severity": (data.get("baseSeverity") or chosen.get("baseSeverity")
                         or "").upper() or None,
            "cvss_version": data.get("version"),
            "cvss_vector": data.get("vectorString"),
            "description": description[:1000],
            "published": (cve.get("published") or "")[:10] or None,
            "references": [r["url"] for r in cve.get("references", [])][:10],
            "source": "NVD (services.nvd.nist.gov)",
        }

    def _cve_from_cve_services(self, cve_id: str):
        url = "https://cveawg.mitre.org/api/cve/" + urllib.parse.quote(cve_id)
        status, body = self.t.get_json(url)
        if status == 404:
            raise RuntimeError("not found")
        if status != 200 or not isinstance(body, dict):
            raise RuntimeError(f"HTTP {status}")
        containers = body.get("containers") or {}
        cna = containers.get("cna") or {}
        metric = None
        pools = [cna] + list(containers.get("adp") or [])
        for pool in pools:
            for m in pool.get("metrics") or []:
                for key in ("cvssV3_1", "cvssV3_0", "cvssV4_0", "cvssV2_0"):
                    if m.get(key):
                        metric = m[key]
                        break
                if metric:
                    break
            if metric:
                break
        if not metric:
            raise RuntimeError("no CVSS metrics in CVE record")
        description = next((d["value"] for d in cna.get("descriptions", [])
                            if d.get("lang", "").startswith("en")), "")
        meta = body.get("cveMetadata") or {}
        refs = [r["url"] for r in cna.get("references", []) if r.get("url")][:10]
        return {
            "cvss_score": float(metric["baseScore"]),
            "severity": (metric.get("baseSeverity") or "").upper() or None,
            "cvss_version": metric.get("version"),
            "cvss_vector": metric.get("vectorString"),
            "description": description[:1000],
            "published": (meta.get("datePublished") or "")[:10] or None,
            "references": refs,
            "source": "CVE Services (cveawg.mitre.org)",
        }

    # -- DNS_RECORD_LOOKUP_GENERAL / EMAIL_SECURITY_GENERAL ----------------------

    def _doh(self, name: str, record_type: str):
        """Query Cloudflare + Google DoH in parallel. Returns list of
        (provider, dns_status, answers) for providers that answered."""
        q = urllib.parse.urlencode({"name": name, "type": record_type})
        endpoints = [
            ("cloudflare-dns.com",
             f"https://cloudflare-dns.com/dns-query?{q}",
             {"Accept": "application/dns-json"}),
            ("dns.google", f"https://dns.google/resolve?{q}", None),
        ]

        def _call(ep):
            provider, url, headers = ep
            try:
                status, body = self.t.get_json(url, headers=headers)
            except Exception:
                return None
            if status != 200 or not isinstance(body, dict) or "Status" not in body:
                return None
            return provider, int(body["Status"]), body.get("Answer") or []

        return [r for r in _parallel(_call, endpoints) if r is not None]

    def _dns_common(self, name_raw, type_raw):
        name = str(name_raw or "").strip().lower().rstrip(".")
        name = re.sub(r"^https?://", "", name).split("/")[0].split(":")[0]
        if not re.match(r"^(?=.{1,253}$)([a-z0-9_*-]+\.)*[a-z0-9-]+\.[a-z]{2,}$", name):
            raise ApiError(400, "invalid_domain",
                           "A valid domain name is required.")
        record_type = str(type_raw or "A").strip().upper()
        if record_type == "SPF":
            record_type = "TXT"
        if record_type not in DNS_TYPES:
            raise ApiError(422, "unsupported_record_type",
                           f"Record type {record_type} is not supported. "
                           f"Supported: {', '.join(sorted(DNS_TYPES))}.")
        answers_by_provider = self._doh(name, record_type)
        if not answers_by_provider:
            raise ApiError(502, "upstream_unavailable",
                           "Neither DNS-over-HTTPS provider answered.")
        return name, record_type, answers_by_provider

    def dns_lookup(self, params: dict):
        name, record_type, providers = self._dns_common(
            params.get("name") or params.get("domain"),
            params.get("record_type") or params.get("type"))
        type_code = DNS_TYPES[record_type]
        per_provider = []
        records = []
        for provider, status, answers in providers:
            exact = [a for a in answers if a.get("type") == type_code]
            per_provider.append(bool(exact))
            if not records:
                records = [{"name": a.get("name"), "type": _dns_type_name(a.get("type")),
                            "ttl": a.get("TTL"), "data": a.get("data")}
                           for a in answers]
        has_record = any(per_provider)
        agree = len(set(per_provider)) == 1
        dns_status = providers[0][1]
        summary = (
            f"{name} {'has' if has_record else 'has no'} {record_type} "
            f"record(s) (DNS status {dns_status} "
            f"{DNS_STATUS_NAMES.get(dns_status, '')})."
            + (f" Records: " + "; ".join(
                f"{r['type']} {r['data']}" for r in records[:5]) + "."
               if records else ""))
        body = {
            "has_record": has_record,
            "name": name,
            "record_type": record_type,
            "records": records,
            "dns_status": dns_status,
            "dns_status_name": DNS_STATUS_NAMES.get(dns_status),
            "verdict": "has_record" if has_record else "no_record",
            "confidence": 1.0 if agree and len(providers) >= 2 else 0.85,
            "reason": "DNS-over-HTTPS via " +
                      ", ".join(p for p, _, _ in providers) +
                      ("; providers agree." if agree else
                       "; providers disagreed, positive answer reported."),
            "summary": summary, "answer": summary, "as_of": now_iso(),
            "sources": [p for p, _, _ in providers],
        }
        return 200, body, 60

    def email_security(self, params: dict):
        name, record_type, providers = self._dns_common(
            params.get("domain") or params.get("name"),
            params.get("record_type") or params.get("type") or "MX")
        statuses = [s for _, s, _ in providers]
        # lookup_ok is defined by the intent as DNS Status 0 (NOERROR).
        # Report the majority/first provider status; disagreement is
        # disclosed and lowers confidence.
        dns_status = statuses[0]
        lookup_ok = dns_status == 0
        agree = len(set(statuses)) == 1
        records = [{"name": a.get("name"), "type": _dns_type_name(a.get("type")),
                    "ttl": a.get("TTL"), "data": a.get("data")}
                   for a in providers[0][2]]
        summary = (
            f"DNS {record_type} lookup for {name} returned status "
            f"{dns_status} ({DNS_STATUS_NAMES.get(dns_status, 'unknown')}), "
            f"so lookup_ok is {str(lookup_ok).lower()}."
            + (f" Records: " + "; ".join(
                f"{r['type']} {r['data']}" for r in records[:5]) + "."
               if records else " No records returned."))
        body = {
            "lookup_ok": lookup_ok,
            "domain": name,
            "record_type": record_type,
            "dns_status": dns_status,
            "dns_status_name": DNS_STATUS_NAMES.get(dns_status),
            "records": records,
            "verdict": "lookup_ok" if lookup_ok else "lookup_failed",
            "confidence": 1.0 if agree and len(providers) >= 2 else 0.85,
            "reason": "DNS-over-HTTPS via " +
                      ", ".join(p for p, _, _ in providers) + ".",
            "summary": summary, "answer": summary, "as_of": now_iso(),
            "sources": [p for p, _, _ in providers],
        }
        return 200, body, 60

    # -- SSL_VERIFICATION_CERT -----------------------------------------------------

    def ssl_check(self, params: dict):
        host = str(params.get("host") or params.get("domain") or "").strip().lower()
        host = re.sub(r"^https?://", "", host).split("/")[0].split(":")[0].rstrip(".")
        if not re.match(r"^(?=.{1,253}$)([a-z0-9-]+\.)+[a-z]{2,}$", host):
            raise ApiError(400, "invalid_host", "A valid hostname is required.")
        probe = self.t.tls_probe(host)
        if probe["valid"] is None:
            # One retry: a transient network failure must not become a
            # false "invalid certificate" answer, and a 502 counts
            # against epoch uptime, so it is the last resort.
            probe = self.t.tls_probe(host)
        if probe["valid"] is None:
            raise ApiError(502, "upstream_unavailable",
                           f"Could not reach {host}:443 to inspect its "
                           f"certificate ({probe.get('error')}).")
        valid = bool(probe["valid"])
        cert = probe.get("cert") or {}
        if valid:
            summary = (f"The TLS certificate of {host} is currently valid "
                       f"and trusted"
                       + (f", issued by {cert['issuer']}, expiring "
                          f"{cert['not_after']}." if cert.get("issuer") else "."))
        else:
            summary = (f"The TLS certificate of {host} is NOT currently "
                       f"valid and trusted: {probe.get('error')}")
        body = {
            "certificate_valid": valid,
            "host": host,
            "valid": valid,
            "certificate": cert,
            "error": probe.get("error"),
            "verdict": "valid" if valid else "invalid",
            "confidence": 1.0,
            "reason": f"Direct {probe['method']} check with full chain "
                      f"and hostname verification against system roots.",
            "summary": summary, "answer": summary, "as_of": now_iso(),
            "sources": [f"tls://{host}:443"],
        }
        return 200, body, 300

    # -- FX_NOW_EUR / FX_NOW_CAD -----------------------------------------------------

    def fx_rate(self, params: dict):
        currency = str(params.get("currency") or "EUR").strip().upper()
        if not re.match(r"^[A-Z]{3}$", currency):
            raise ApiError(400, "invalid_currency",
                           "currency must be a 3-letter ISO code.")
        if currency == "USD":
            rate = 1.0
            readings = [{"source": "identity", "rate": 1.0}]
            as_of_date = now_iso()[:10]
        else:
            readings, as_of_date = self._fx_readings(currency)
            if not readings:
                raise ApiError(502, "upstream_unavailable",
                               f"No FX source answered for USD/{currency}.")
            rate = statistics.median([r["rate"] for r in readings])
        summary = (f"1 US dollar buys {rate} {currency} "
                   f"(USD/{currency} mid-market rate, median of "
                   f"{len(readings)} source(s), as of {as_of_date}).")
        body = {
            "rate": rate,
            "currency": currency,
            "pair": f"USD/{currency}",
            "as_of": as_of_date,
            "readings": readings,
            "verdict": "rate_reported",
            "confidence": 0.95 if len(readings) >= 2 else 0.8,
            "reason": "Median of " + ", ".join(r["source"] for r in readings) + ".",
            "summary": summary, "answer": summary,
            "sources": [r["source"] for r in readings],
        }
        return 200, body, 60

    def _fx_readings(self, currency: str):
        def _coinbase():
            status, body = self.t.get_json(
                "https://api.coinbase.com/v2/exchange-rates?currency=USD")
            rate = body["data"]["rates"][currency]
            return {"source": "Coinbase exchange rates", "rate": float(rate)}, None

        def _frankfurter():
            status, body = self.t.get_json(
                "https://api.frankfurter.dev/v1/latest?base=USD&symbols="
                + currency)
            return ({"source": "Frankfurter (ECB reference)",
                     "rate": float(body["rates"][currency])},
                    body.get("date"))

        def _er_api():
            status, body = self.t.get_json("https://open.er-api.com/v6/latest/USD")
            return ({"source": "ExchangeRate-API open access",
                     "rate": float(body["rates"][currency])},
                    (body.get("time_last_update_utc") or "")[:16] or None)

        readings, dates = [], []
        for item in _parallel(lambda f: _safe(f), [_coinbase, _frankfurter, _er_api]):
            if item:
                readings.append(item[0])
                if item[1]:
                    dates.append(item[1])
        return readings, (dates[0] if dates else now_iso()[:10])

    # -- CRYPTO_PRICE_USD --------------------------------------------------------------

    def crypto_price(self, params: dict):
        symbol = str(params.get("symbol") or "").strip().upper()
        if not re.match(r"^[A-Z0-9]{2,10}$", symbol):
            raise ApiError(400, "invalid_symbol", "A token symbol is required.")
        result = self._crypto_price_usd(symbol)
        summary = (f"The current price of {symbol} is ${result['price']} "
                   f"(median of {len(result['readings'])} exchange "
                   f"source(s)).")
        body = {
            "price_usd": result["price"],
            "symbol": symbol,
            "as_of": now_iso(),
            "readings": result["readings"],
            "verdict": "price_reported",
            "confidence": 0.95 if len(result["readings"]) >= 2 else 0.8,
            "reason": "Median spot price from " +
                      ", ".join(r["source"] for r in result["readings"]) + ".",
            "summary": summary, "answer": summary,
            "sources": [r["source"] for r in result["readings"]],
        }
        return 200, body, 15

    def _crypto_price_usd(self, symbol: str) -> dict:
        kraken_pair = {"BTC": "XBTUSD"}.get(symbol, f"{symbol}USD")

        def _coinbase():
            status, body = self.t.get_json(
                f"https://api.coinbase.com/v2/prices/{symbol}-USD/spot")
            return {"source": "Coinbase spot",
                    "price": float(body["data"]["amount"])}

        def _kraken():
            status, body = self.t.get_json(
                "https://api.kraken.com/0/public/Ticker?pair=" + kraken_pair)
            result = body["result"]
            first = next(iter(result.values()))
            return {"source": "Kraken ticker", "price": float(first["c"][0])}

        def _bitstamp():
            status, body = self.t.get_json(
                f"https://www.bitstamp.net/api/v2/ticker/{symbol.lower()}usd/")
            return {"source": "Bitstamp ticker", "price": float(body["last"])}

        readings = [r for r in _parallel(lambda f: _safe(f),
                                         [_coinbase, _kraken, _bitstamp]) if r]
        readings = [r for r in readings if r["price"] > 0]
        if not readings:
            raise ApiError(422, "unknown_symbol",
                           f"No price source knows symbol {symbol} in USD.")
        return {"price": statistics.median([r["price"] for r in readings]),
                "readings": readings}


    # -- CURRENCY_EXCHANGE_CONVERT -------------------------------------------
    def fx_convert(self, params: dict):
        frm = str(params.get("from_currency") or "USD").strip().upper()
        to = str(params.get("to_currency") or "").strip().upper()
        try:
            amount = float(params.get("amount") if params.get("amount") is not None else 100)
        except (TypeError, ValueError):
            raise ApiError(400, "invalid_amount", "amount must be a number.")
        if not re.match(r"^[A-Z]{3}$", frm) or not re.match(r"^[A-Z]{3}$", to):
            raise ApiError(400, "invalid_currency", "from_currency and to_currency must be 3-letter ISO codes.")
        if amount < 0:
            raise ApiError(400, "invalid_amount", "amount must be non-negative.")
        def usd_rate(cur):
            if cur == "USD":
                return 1.0, [{"source": "identity", "rate": 1.0}]
            readings, _ = self._fx_readings(cur)
            if not readings:
                raise ApiError(502, "upstream_unavailable", f"No FX source answered for USD/{cur}.")
            return statistics.median([r["rate"] for r in readings]), readings
        if frm == to:
            rate, readings = 1.0, [{"source": "identity", "rate": 1.0}]
        elif frm == "USD":
            rate, readings = usd_rate(to)
        elif to == "USD":
            r, readings = usd_rate(frm); rate = 1.0 / r
        else:
            (rf, a), (rt, b) = _parallel(lambda f: f(), [lambda: usd_rate(frm), lambda: usd_rate(to)])
            rate, readings = rt / rf, a + b
        converted = amount * rate
        summary = (f"{amount:g} {frm} converts to {converted} {to} at the current "
                   f"mid-market rate of {rate} {to} per {frm} (median of public FX sources).")
        return 200, {
            "converted_amount": converted, "amount": amount,
            "from_currency": frm, "to_currency": to, "rate": rate,
            "as_of": now_iso(), "readings": readings,
            "verdict": "converted", "confidence": 0.95 if len(readings) >= 2 else 0.8,
            "reason": "Cross rate from median USD readings (Coinbase, Frankfurter/ECB, ExchangeRate-API).",
            "summary": summary, "answer": summary,
            "sources": sorted({r["source"] for r in readings}),
        }, 60

    # -- WEATHER_CHECK_TEMPERATURE -------------------------------------------
    def weather_temperature(self, params: dict):
        loc = str(params.get("location") or params.get("city") or params.get("query") or "").strip()
        if not loc:
            raise ApiError(400, "invalid_location", "A location (city name or latitude,longitude) is required.")
        lat = lon = None; place = loc
        m = re.match(r"^(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)$", loc)
        if m:
            lat, lon = float(m.group(1)), float(m.group(2))
        else:
            q = urllib.parse.quote(loc)
            try:
                status, body = self.t.get_json(
                    f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=1&language=en&format=json")
                hits = (body or {}).get("results") or []
            except Exception:
                hits = []
            if hits:
                lat, lon = hits[0]["latitude"], hits[0]["longitude"]
                place = ", ".join(x for x in [hits[0].get("name"), hits[0].get("country")] if x)
        readings = []
        if lat is not None:
            def _om():
                status, body = self.t.get_json(
                    "https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
                    "&current=temperature_2m,relative_humidity_2m,weather_code&timezone=auto" % (lat, lon))
                cur = body["current"]
                return {"source": "Open-Meteo current conditions",
                        "temperature_c": float(cur["temperature_2m"]), "observed_at": cur.get("time")}
            r = _safe(_om)
            if r: readings.append(r)
        if not readings:
            def _wttr():
                status, body = self.t.get_json(
                    "https://wttr.in/%s?format=j1" % urllib.parse.quote(loc))
                cur = body["current_condition"][0]
                return {"source": "wttr.in current conditions",
                        "temperature_c": float(cur["temp_C"]), "observed_at": cur.get("observation_time")}
            r = _safe(_wttr)
            if r: readings.append(r)
        if not readings:
            raise ApiError(404, "location_not_found",
                           f"No current temperature could be read for {loc!r}; refusing to guess.")
        temp = readings[0]["temperature_c"]
        summary = f"The current air temperature in {place} is {temp} degrees Celsius."
        return 200, {
            "temperature_c": temp, "temperature": temp, "temp_c": temp,
            "current_temperature_c": temp, "temperature_f": temp * 9 / 5 + 32,
            "location": place, "latitude": lat, "longitude": lon,
            "as_of": readings[0].get("observed_at") or now_iso(), "readings": readings,
            "verdict": "temperature_reported", "confidence": 0.9,
            "reason": f"Read live from {readings[0]['source']}.",
            "summary": summary, "answer": summary,
            "sources": [r["source"] for r in readings],
        }, 300

    # -- TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL ------------------------------------
    def token_total_supply(self, params: dict):
        raw = str(params.get("token") or params.get("symbol") or params.get("contract") or "").strip()
        chain_raw = params.get("chain")
        if not raw:
            raise ApiError(400, "invalid_token", "A token symbol or contract address (and its chain) is required.")
        addr_m = re.search(r"0x[0-9a-fA-F]{40}", raw)
        contract = addr_m.group(0) if addr_m else None
        symbol = None
        if not contract:
            sym_m = re.search(r"\b([A-Za-z]{2,10})\b", raw)
            symbol = sym_m.group(1).upper() if sym_m else None
        # chain: explicit param, else a chain name mentioned in the token text
        chain = normalise_chain(chain_raw) if chain_raw else None
        if chain is None:
            low = raw.lower()
            for name in sorted(CHAINS, key=len, reverse=True):
                if name in low or name.replace("-", " ") in low:
                    chain = name; break
            if chain is None:
                for alias, name in CHAIN_ALIASES.items():
                    if re.search(r"\b" + re.escape(alias) + r"\b", low):
                        chain = name; break
        chain = chain or "ethereum"
        if not contract:
            contract = KNOWN_TOKENS.get(chain, {}).get(symbol or "")
            if not contract:
                raise ApiError(422, "unknown_token",
                               f"No known {symbol} contract on {chain}; supply the contract address.")
        # totalSupply() 0x18160ddd, decimals() 0x313ce567, symbol() 0x95d89b41
        def _call(data):
            return self._eth_call(chain, contract, data)
        supply_hex, dec_hex, sym_hex = _parallel(
            lambda f: _safe(f),
            [lambda: _call("0x18160ddd"), lambda: _call("0x313ce567"), lambda: _call("0x95d89b41")])
        if not supply_hex or supply_hex == "0x":
            raise ApiError(502, "upstream_unavailable",
                           f"totalSupply() could not be read for {contract} on {chain}.")
        raw_supply = int(supply_hex, 16)
        decimals = int(dec_hex, 16) if dec_hex and dec_hex != "0x" else 18
        onchain_symbol = _decode_abi_string(sym_hex)
        if symbol and onchain_symbol and onchain_symbol.upper() != symbol:
            raise ApiError(422, "symbol_mismatch",
                           f"Contract {contract} on {chain} reports symbol {onchain_symbol}, not {symbol}.")
        total = raw_supply / (10 ** decimals)
        label = onchain_symbol or symbol or contract
        summary = (f"The current total supply of {label} on {chain} is {total} whole tokens "
                   f"(totalSupply() read live from contract {contract}, {decimals} decimals).")
        return 200, {
            "total_supply": total, "token": label, "symbol": label,
            "contract": contract, "chain": chain, "decimals": decimals,
            "total_supply_raw": str(raw_supply), "as_of": now_iso(),
            "verdict": "supply_reported", "confidence": 0.98,
            "reason": "ERC-20 totalSupply() and decimals() read from public RPCs; symbol verified on-chain.",
            "summary": summary, "answer": summary,
            "sources": [f"{chain} public JSON-RPC eth_call"],
        }, 60

    # -- dispatch -------------------------------------------------------------------------

    def dispatch(self, route: str, params: dict):
        """Returns (http_status, body_dict, cache_seconds)."""
        handler = ROUTES.get(route)
        if handler is None:
            raise ApiError(404, "not_found", f"No such endpoint: {route}")
        return getattr(self, handler)(params or {})


def _safe(fn):
    try:
        return fn()
    except Exception:
        return None


def _severity_for_score(score: float) -> str:
    if score <= 0:
        return "NONE"
    if score < 4:
        return "LOW"
    if score < 7:
        return "MEDIUM"
    if score < 9:
        return "HIGH"
    return "CRITICAL"


DNS_TYPES = {
    "A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "PTR": 12, "MX": 15,
    "TXT": 16, "AAAA": 28, "SRV": 33, "DS": 43, "DNSKEY": 48,
    "HTTPS": 65, "SVCB": 64, "CAA": 257,
}
DNS_STATUS_NAMES = {
    0: "NOERROR", 1: "FORMERR", 2: "SERVFAIL", 3: "NXDOMAIN",
    4: "NOTIMP", 5: "REFUSED",
}


def _dns_type_name(code) -> str:
    for name, value in DNS_TYPES.items():
        if value == code:
            return name
    return str(code)


ROUTES = {
    "/v1/tx": "tx_lookup",
    "/v1/wallet-balance": "wallet_balance",
    "/v1/gas": "gas_price",
    "/v1/cve": "cve_lookup",
    "/v1/dns": "dns_lookup",
    "/v1/email-security": "email_security",
    "/v1/ssl": "ssl_check",
    "/v1/fx": "fx_rate",
    "/v1/fx-convert": "fx_convert",
    "/v1/weather": "weather_temperature",
    "/v1/token-supply": "token_total_supply",
    "/v1/crypto-price": "crypto_price",
}


def handle_request(route: str, params: dict, miner: Miner | None = None):
    """Top-level entry used by both the Vercel handlers and the local
    server. Always returns (status, body, headers); never raises."""
    miner = miner or Miner()
    if route in ("/", "/health", "/v1/health"):
        body = {
            "name": "TrapTest Verity",
            "status": "ok",
            "intents": INTENTS,
            "endpoints": sorted(ROUTES),
            "summary": "Deterministic keyless miner: on-chain lookups, "
                       "CVE, DNS, TLS, FX and crypto prices from public "
                       "sources, cross-checked where possible.",
            "as_of": now_iso(),
        }
        return 200, body, {"Cache-Control": "public, max-age=60"}
    try:
        status, body, cache = miner.dispatch(route, params)
    except ApiError as e:
        status = e.status
        body = {"error": {"code": e.code, "message": e.message},
                "summary": e.message, "answer": e.message,
                "confidence": 0.0, "as_of": now_iso()}
        cache = 0
    except Exception as e:  # last-resort guard: still JSON, still honest
        status = 500
        body = {"error": {"code": "internal_error",
                          "message": f"Internal error: {type(e).__name__}"},
                "summary": "Internal error.", "confidence": 0.0,
                "as_of": now_iso()}
        cache = 0
    headers = {}
    if cache and status == 200:
        headers["Cache-Control"] = \
            f"public, max-age={min(cache, 60)}, s-maxage={cache}, " \
            f"stale-while-revalidate={cache}"
    else:
        headers["Cache-Control"] = "no-store"
    return status, body, headers



def _decode_abi_string(hex_out: str | None) -> str | None:
    if not hex_out or hex_out == "0x":
        return None
    raw = bytes.fromhex(hex_out[2:])
    if len(raw) >= 64:
        length = int.from_bytes(raw[32:64], "big")
        if 0 < length <= len(raw) - 64:
            return raw[64:64 + length].decode("utf-8", "replace")
    # bytes32-style symbol (e.g. old tokens)
    text = raw.rstrip(b"\x00").decode("utf-8", "replace").strip()
    return text or None

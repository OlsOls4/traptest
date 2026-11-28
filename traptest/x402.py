"""x402 "exact" payment provider for Direct Ask (live work, 1 Nov 2026).

SECURITY — READ BEFORE USE:
- This module takes a private key as an argument and NEVER writes it
  anywhere: not to disk, not to the repo, not to logs, not to memory.
  The caller holds the key in session context only. A disposable
  testnet burner only; never a real wallet, never mainnet.
- The provider signs an EIP-3009 ``transferWithAuthorization`` for the
  USDC contract named in the challenge's ``Payment-Required`` header
  (live 1 Nov 2026: Ethereum Sepolia, eip155:11155111, token
  0xcc194e1a843B658526D0D5C431f670028582Ae17, EIP-712 name "USD Coin").
  That token is NOT Circle's faucet USDC (0x1c7d…), and signing for
  the wrong token is silently rejected with another 402. The payer
  only signs; the Telegraph facilitator settles the transfer, so payer
  gas is not needed for the "exact" scheme. A failed retry is not a
  billed served call, but it may still settle $0.01 into Telegraph
  escrow credit (observed 6 Nov 2026) — never assume a failed call
  cost $0.
- Amount: the challenge's ``amount_usd`` converted to smallest-unit
  USDC (6 decimals) — $0.01 -> 10000, matching the live challenge's
  own "Amount: 10000 uUSDC" line. The provider refuses a challenge
  with no pay_to, no amount, or an unknown settlement network.

Also in this module: ``make_escrow_provider`` for the engine's
``escrow`` 402 entry (live 28 Nov 2026, when the first ``exact``
entry moved to Base Sepolia Circle USDC the burner does not hold):
personal-sign the challenge's message template and pay from the
pre-funded Telegraph escrow balance (ledger diamond
``LedgerFacet.depositUSDC``). Escrow settles in epoch ledger roots,
not per-call on-chain txs, so its receipts carry no ``tx_hash`` and
the on-chain receipt check does not apply — the ledger balance drop
is the settlement proof (see ``make_escrow_provider``).
"""
import base64
import json
import re
import secrets
import time

from eth_account import Account
from eth_account.messages import encode_defunct

from .providers import MAX_CALL_USD, USDC_BY_NETWORK, USDC_SEPOLIA

X402_VERSION = 1

# EIP-712 token names are per-TOKEN, not per-network: Sepolia alone
# hosts Circle USDC ("USDC", 0x1c7d…) and Telegraph's accepted token
# ("USD Coin", 0xcc19…). The provider therefore takes the name from
# the challenge's header envelope first, then from the asset address,
# and refuses to sign when neither is known — signing with the wrong
# name produces a signature the facilitator cannot verify.
#
# NOTE (Council, 8 Nov 2026): the old TOKEN_NAME_BY_NETWORK map was
# DELETED, not fixed. It was dead code (nothing read it) and wrong
# for Sepolia ("USDC" — Circle's name — for a network that hosts two
# tokens with different names). A per-network name cannot be correct
# here; TOKEN_NAME_BY_ASSET above is the map that is actually used.
TOKEN_NAME_BY_ASSET = {
    "0xcc194e1a843b658526d0d5c431f670028582ae17": "USD Coin",
    "0x1c7d4b196cb0c7b01d743fbc6116a902379c7238": "USDC",
}

# Escrow rail pins — GATED on a live 402 capture, 28 Nov 2026 ~21:20 UTC
# (unpaid POST /v1/ask/8453; see
# goals/traptest-telegraph-season-ii-submission/hidden_files/
# council-loops-2026-11-28/loop-1-live-402-capture.json). The live
# escrow entry's payTo IS the ledger diamond below — not the 1 Nov
# exact-entry payTo 0x3624EB012B5E998BB57B6bE6C9Cfc9c4bc5eb99b (which
# was the exact rail's payee then; the exact entry has since rotated
# to a Base Sepolia payee). The escrow entry carries NO asset/token
# field, so the token is only enforced when the challenge names one.
ESCROW_PAY_TO = "0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b"  # ledger diamond, Sepolia
ESCROW_NETWORK = "eip155:11155111"
ESCROW_TOKEN = USDC_SEPOLIA  # Telegraph's accepted USDC, 6 decimals


def _escrow_amount_atomic(escrow: dict) -> int:
    """Smallest-unit USDC amount for an escrow entry, or raise.

    Accepts the header spelling (``amount: "10000"``, atomic uUSDC)
    and the body spelling (``price: "$0.01"``). A non-integer atomic
    amount (e.g. ``"10000.0"``) is refused: ``str(amount)`` would put
    it verbatim into ``authorization.value`` and the node would
    reject it."""
    raw_amount = escrow.get("amount")
    if raw_amount is not None:
        text = str(raw_amount).strip()
        if not re.fullmatch(r"\d+", text):
            raise ValueError(
                f"escrow amount {raw_amount!r} is not an integer atomic "
                "amount; refusing to sign")
        return int(text)
    price = escrow.get("price") or escrow.get("price_usd")
    if price is not None:
        try:
            usd = float(str(price).replace("$", "").replace(",", "").strip())
        except (TypeError, ValueError):
            raise ValueError(
                f"escrow entry has no usable amount ({price!r}); refusing to sign")
        if usd <= 0:
            raise ValueError("escrow entry has no positive amount; refusing to sign")
        return int(round(usd * 1_000_000))
    raise ValueError("escrow entry has no usable amount; refusing to sign")


def _chain_id(network: str) -> int:
    """eip155:<chainId> -> int. Raises on anything else."""
    if not isinstance(network, str) or not network.startswith("eip155:"):
        raise ValueError(f"unsupported settlement network: {network!r}")
    return int(network.split(":", 1)[1])


def make_escrow_provider(private_key):
    """Return a DirectAskClient ``payment_provider`` for the Telegraph
    escrow scheme (the engine's 402 ``escrow`` entry, live 28 Nov 2026).

    Mirrors the official Telegraph MCP server's ``Payer.escrowHeader``
    (telegraphprotocol/telegraph-mcp, src/pay.ts): the challenge's
    escrow ``extra.message`` template is filled with the payer (lower-
    cased), a random 32-byte nonce, validAfter = now-10s and
    validBefore = now+60s (the node allows a window of 2 minutes at
    most), personal-signed (EIP-191), and sent as the ``X-PAYMENT``
    header with envelope ``{x402Version: 2, scheme: "escrow",
    network, payload: {signature, authorization}}``.

    The signature proves intent only; it cannot move funds. Charges
    are taken from the caller's pre-funded Telegraph escrow balance
    (the ledger diamond, ``LedgerFacet.depositUSDC``) in the next
    ledger epoch — a failed ask is never billed. There is NO per-call
    on-chain settlement tx for this rail, so escrow receipts carry a
    ``receipt_hash``/``epoch_id`` (settlement "epoch"), not a
    ``tx_hash``; the on-chain receipt check in receipts.py does not
    apply and the ledger balance drop is the settlement proof.
    """
    account = Account.from_key(private_key)
    payer = account.address

    def provider(challenge: dict) -> dict:
        raw = challenge.get("raw") or {}
        accepts = raw.get("accepts") or []
        escrow = next(
            (e for e in accepts
             if isinstance(e, dict) and e.get("scheme") == "escrow"),
            None)
        if escrow is None:
            raise ValueError(
                "402 challenge offers no escrow entry; refusing to sign")
        network = escrow.get("network")
        pay_to = escrow.get("payTo") or escrow.get("pay_to")
        if not pay_to:
            raise ValueError("escrow entry has no payTo; refusing to sign")
        # Pin: the live escrow payTo is the ledger diamond (captured
        # 28 Nov 2026, see ESCROW_PAY_TO). A tampered 402 naming any
        # other payee is refused before any signature, exactly as the
        # per-call ceiling is enforced at the signer.
        if str(pay_to).lower() != ESCROW_PAY_TO.lower():
            raise ValueError(
                f"escrow payTo {pay_to!r} is not the ledger diamond "
                f"{ESCROW_PAY_TO}; refusing to sign")
        if str(network) != ESCROW_NETWORK:
            raise ValueError(
                f"escrow network {network!r} is not {ESCROW_NETWORK}; "
                "refusing to sign")
        # Token binding, where the challenge provides one: the live
        # escrow entry carries no asset field, so this only fires on
        # a challenge that names a (wrong) token.
        asset = escrow.get("asset") or escrow.get("token")
        if asset and str(asset).lower() != ESCROW_TOKEN.lower():
            raise ValueError(
                f"escrow entry names asset {asset!r}, not the accepted "
                f"USDC {ESCROW_TOKEN}; refusing to sign")
        amount_atomic = _escrow_amount_atomic(escrow)
        amount_usd = amount_atomic / 1_000_000
        if amount_usd <= 0:
            raise ValueError("escrow entry has no positive amount; refusing to sign")
        if amount_usd > MAX_CALL_USD:
            raise ValueError(
                f"escrow amount ${amount_usd:.2f} exceeds the per-call "
                f"ceiling of ${MAX_CALL_USD:.2f}; refusing to sign")
        extra = escrow.get("extra") or {}
        template = extra.get("message") if isinstance(extra, dict) else None
        if not template:
            raise ValueError(
                "the escrow challenge has no message to sign; refusing")
        now = int(time.time())
        authorization = {
            "from": payer,
            "to": pay_to,
            "value": str(amount_atomic),
            "validAfter": str(now - 10),
            "validBefore": str(now + 60),
            "nonce": "0x" + secrets.token_hex(32),
        }
        # The node rebuilds the message with the wallet lowercased.
        # All four core placeholders must be present, {to}/{value}/
        # {amount} are substituted when the template uses them, and
        # the rendered message must contain no leftover placeholder
        # and must itself name the payee and the amount (the live
        # template embeds both as literal lines) — otherwise the
        # signature would authorise text the node cannot verify, or
        # text that does not bind this payment. Fail closed.
        missing = [p for p in ("{from}", "{nonce}", "{validAfter}", "{validBefore}")
                   if p not in template]
        if missing:
            raise ValueError(
                f"escrow message template is missing placeholders {missing}; "
                "refusing to sign")
        message = (template
                   .replace("{from}", payer.lower())
                   .replace("{to}", pay_to)
                   .replace("{value}", str(amount_atomic))
                   .replace("{amount}", str(amount_atomic))
                   .replace("{nonce}", authorization["nonce"])
                   .replace("{validAfter}", authorization["validAfter"])
                   .replace("{validBefore}", authorization["validBefore"]))
        leftover = re.findall(r"\{[^}]*\}", message)
        if leftover:
            raise ValueError(
                f"escrow message template has unsubstituted placeholders "
                f"{leftover}; refusing to sign")
        if pay_to.lower() not in message.lower():
            raise ValueError(
                "rendered escrow message does not name the payTo; refusing to sign")
        if str(amount_atomic) not in message:
            raise ValueError(
                "rendered escrow message does not name the amount; refusing to sign")
        signed = account.sign_message(encode_defunct(text=message))
        envelope = {
            "x402Version": 2,
            "scheme": "escrow",
            "network": network,
            "payload": {
                "signature": "0x" + signed.signature.hex(),
                "authorization": authorization,
            },
        }
        header = base64.b64encode(
            json.dumps(envelope).encode("utf-8")).decode("ascii")
        return {"X-PAYMENT": header}

    provider.payer = payer
    return provider


def make_x402_provider(private_key, validity_seconds: int = 3600):
    """Return a DirectAskClient ``payment_provider`` for one burner key.

    ``private_key`` is used only to sign; it is never stored or logged.
    The returned callable takes a parsed 402 challenge dict (from
    ``providers.parse_402_challenge``) and returns ``{"X-PAYMENT": ...}``.
    """
    account = Account.from_key(private_key)
    payer = account.address

    def provider(challenge: dict) -> dict:
        network = challenge.get("network")
        pay_to = challenge.get("pay_to")
        amount_usd = challenge.get("amount_usd")
        asset = challenge.get("asset") or USDC_BY_NETWORK.get(str(network))
        if not pay_to:
            raise ValueError("402 challenge has no pay_to; refusing to sign")
        if amount_usd is None or float(amount_usd) <= 0:
            raise ValueError("402 challenge has no positive amount; refusing to sign")
        if float(amount_usd) > MAX_CALL_USD:
            # Per-call spend ceiling (F4): the signer is the last line
            # of defence — even a caller that bypasses the client's
            # check cannot sign more than $0.05 on one call.
            raise ValueError(
                f"402 challenge amount ${float(amount_usd):.2f} exceeds "
                f"the per-call ceiling of ${MAX_CALL_USD:.2f}; refusing to sign")
        if not asset:
            raise ValueError(f"no known USDC contract for network {network!r}; refusing to sign")
        chain_id = _chain_id(network)
        value = int(round(float(amount_usd) * 1_000_000))  # USDC: 6 decimals
        now = int(time.time())
        nonce = "0x" + secrets.token_hex(32)
        # validAfter is set 120s in the past, not to "now": the contract
        # requires validAfter <= the settling block's timestamp, and a
        # block's timestamp lags wall-clock time by up to a block
        # interval — signing with validAfter == wall-clock "now" reverts
        # as "authorization is not yet valid" (observed 1 Nov 2026).
        valid_after = now - 120
        token_name = (
            challenge.get("token_name")
            or TOKEN_NAME_BY_ASSET.get(str(asset).lower())
        )
        if not token_name:
            raise ValueError(
                f"no EIP-712 token name known for asset {asset}; refusing to sign")
        domain = {
            "name": token_name,
            "version": challenge.get("token_version") or "2",
            "chainId": chain_id,
            "verifyingContract": asset,
        }
        message_types = {
            "TransferWithAuthorization": [
                {"name": "from", "type": "address"},
                {"name": "to", "type": "address"},
                {"name": "value", "type": "uint256"},
                {"name": "validAfter", "type": "uint256"},
                {"name": "validBefore", "type": "uint256"},
                {"name": "nonce", "type": "bytes32"},
            ]
        }
        message = {
            "from": payer,
            "to": pay_to,
            "value": value,
            "validAfter": valid_after,
            "validBefore": now + validity_seconds,
            "nonce": nonce,
        }
        signed = account.sign_typed_data(domain, message_types, message)
        # x402 v2 (the live Telegraph challenge, x402Version 2) needs the
        # credential in the PAYMENT-SIGNATURE header, NOT X-PAYMENT (v1
        # only — the server silently ignores X-PAYMENT and re-issues the
        # 402), with the v2 payload shape: the echoed `accepted`
        # requirement + `resource` + payload, and the authorization's
        # numeric fields as STRINGS (the facilitator's verifier parses
        # them as strings; JSON numbers fail verification and the call
        # comes back 402). Verified live 6 Nov 2026: this exact shape
        # returns 200 from TxLens; X-PAYMENT, v1-shaped, and numeric
        # fields all return 402 (one wrong-token attempt returned 400
        # "Invalid payment"). The signature itself was always valid —
        # on-chain transferWithAuthorization simulation succeeds and
        # signer recovery matches the payer.
        wire_auth = {
            "from": message["from"],
            "to": message["to"],
            "value": str(message["value"]),
            "validAfter": str(message["validAfter"]),
            "validBefore": str(message["validBefore"]),
            "nonce": message["nonce"],
        }
        inner = {
            "signature": "0x" + signed.signature.hex(),
            "authorization": wire_auth,
        }
        version = challenge.get("x402_version") or X402_VERSION
        if version == 2:
            raw = challenge.get("raw") or {}
            accepted = next(
                (e for e in (raw.get("accepts") or [])
                 if isinstance(e, dict) and e.get("scheme") == "exact"),
                None)
            payload = {
                "x402Version": 2,
                "accepted": accepted,
                "resource": raw.get("resource"),
                "payload": inner,
            }
            header = base64.b64encode(
                json.dumps(payload).encode("utf-8")).decode("ascii")
            return {"PAYMENT-SIGNATURE": header}
        payload = {
            "x402Version": version,
            "scheme": "exact",
            "network": network,
            "payload": inner,
        }
        header = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
        return {"X-PAYMENT": header}

    provider.payer = payer
    return provider

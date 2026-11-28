"""Build anjoman-material/preference-pairs-metric.jsonl (12 pairs).

One pair per frozen metric trap, in trap order. ``chosen`` is the
frozen ground truth (from traps-metric-frozen-2026-11-29.json);
``rejected`` is TxLens (9002)'s REAL live answer from
results-live/metric-run-2026-11-29.json, restated in the same
sentence shape — never invented. TxLens failed every metric trap,
so all 12 rejected values are real provider answers. NOT uploaded
anywhere by this script.

Usage: python3 scripts/build_metric_pairs.py   (from the repo root)
Writes anjoman-material/preference-pairs-metric.jsonl.
"""
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN_FILE = ROOT / "results-live" / "metric-run-2026-11-29.json"
TRAPS_FILE = ROOT / "traps-metric-frozen-2026-11-29.json"
OUT = ROOT / "anjoman-material" / "preference-pairs-metric.jsonl"


def gwei_str(wei_str):
    """Exact Gwei for a wei string, no trailing zeros."""
    g = Decimal(wei_str) / Decimal(10 ** 9)
    return format(g.normalize(), "f")


def main():
    run = json.loads(RUN_FILE.read_text())
    traps_doc = json.loads(TRAPS_FILE.read_text())
    rows = {r["trap_id"]: r for r in run["scores"]
            if r["provider_id"] == "9002"}
    lines = []
    for t in traps_doc["traps"]:
        row = rows[t["trap_id"]]
        ans = row["answer"] or {}
        addr, block = t["address"], t["block"]
        if t["metric"] == "balance":
            prompt = (f"What was the ETH balance of {addr} at block "
                      f"{block} on ethereum?")
            chosen = (f"The ETH balance of {addr} at block {block} on "
                      f"ethereum is {t['expected_balance_wei']} wei "
                      f"({gwei_str(t['expected_balance_wei'])} Gwei). "
                      f"Address: {addr}. Block: {block}. Chain: ethereum.")
            bal = ans.get("balance_gwei")
            if bal is None:
                rejected = (f"TxLens (9002) answered: no balance value "
                            f"returned (balance_gwei null, chain "
                            f"\"{ans.get('chain')}\") for {addr} at block "
                            f"{block} on ethereum.")
            else:
                rejected = (f"The ETH balance of {addr} at block {block} "
                            f"on ethereum is {bal} Gwei. Address: {addr}. "
                            f"Block: {block}. Chain: {ans.get('chain')}. "
                            f"(TxLens 9002 live answer; the value is the "
                            f"ETH figure, not Gwei.)")
        else:
            prompt = (f"How many transactions had {addr} sent by block "
                      f"{block} on ethereum (its transaction count / nonce)?")
            chosen = (f"The transaction count (nonce) of {addr} at block "
                      f"{block} on ethereum is {t['expected_tx_count']}. "
                      f"Address: {addr}. Block: {block}. Chain: ethereum.")
            bal = ans.get("balance_gwei")
            rejected = (f"TxLens (9002) answered balance_gwei "
                        f"{bal if bal is not None else 'null'} with "
                        f"tx_count null (chain \"{ans.get('chain')}\") for "
                        f"{addr} at block {block} on ethereum — it returned "
                        f"a balance, not a transaction count.")
        lines.append({"prompt": prompt, "chosen": chosen,
                      "rejected": rejected})
    OUT.write_text("".join(json.dumps(x) + "\n" for x in lines))
    print(f"wrote {OUT} ({len(lines)} pairs)")
    for line in lines:
        assert set(line) == {"prompt", "chosen", "rejected"}
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

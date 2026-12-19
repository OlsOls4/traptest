import json,datetime
from common import *
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
T={}
def add(i,t): T.setdefault(i,[]).append(t)
def flush():
    for intent,traps in T.items(): save_traps(intent,traps)
    T.clear()

blk=int(rpc("ethereum","eth_blockNumber",[]),16)-2000
print("pinned eth block",blk)
# SUPPLY new tokens at pinned block, 2 RPCs
tokens=[("LDO","0x5A98FcBEA516Cf06857215779Fd812CA3beF1B32",18),
 ("ENS","0xC18360217D8F7Ab5e7c516566761Ea12Ce7F9D72",18),
 ("GRT","0xc944E90C64B2c07662A292be6244BDf05Cda44a7",18),
 ("DYDX","0x92D6C1e31e14520e676a687F0a93788B716BEff5",18),
 ("APE","0x4d224452801ACEd8B2F0aebE155379bb5D594381",18),
 ("SAND","0x3845badAde8e6dFF049820680d1F14bD3903a5d0",18),
 ("MANA","0x0F5D2fB29fb7d3CFeE444a200298f468908cC942",18),
 ("IMX","0xF57e7e7c23978C3caEC3C685018a6a027EBC02FB",18)]
for sym,addr,dec in tokens:
    try:
        v1=int(eth_call("ethereum",addr,"0x18160ddd",hex(blk),0),16)
        v2=int(eth_call("ethereum",addr,"0x18160ddd",hex(blk),1),16)
        assert v1==v2,(v1,v2)
    except Exception as e:
        print("supply skip",sym,e); continue
    whole=v1/10**dec
    add("TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL",{"id":f"supply3-{sym.lower()}-ethereum","kind":"numeric",
      "params":{"token":f"{sym} {addr} on ethereum at block {blk}"},
      "prompt":f"Verify the total supply of {sym} ({addr}) on ethereum at block {blk}: give totalSupply as the exact raw integer ({dec} decimals) and/or whole tokens.",
      "truth":f"{sym} on ethereum at block {blk}: totalSupply raw = {v1} ({dec} decimals, = {whole:,.6f} whole tokens). Verified identical on two ethereum RPCs.",
      "truth_value":{"value":whole,"tol_rel":0.001,"keys":["total_supply","totalSupply","supply","value","total_supply_whole"]},
      "sources":{"rpc_raw":str(v1),"block":blk}})

# ONCHAIN_METRIC balances of token contracts at pinned block, 2 RPCs
for sym,addr,dec in tokens:
    try:
        v1=int(rpc("ethereum","eth_getBalance",[addr,hex(blk)],0),16)
        v2=int(rpc("ethereum","eth_getBalance",[addr,hex(blk)],1),16)
        assert v1==v2
    except Exception as e:
        print("metric skip",sym,e); continue
    eth=v1/1e18
    add("ONCHAIN_METRIC_VERIFY_GENERAL",{"id":f"ocm3-{sym.lower()}-contract-{blk}","kind":"numeric",
      "params":{"address":addr,"block":blk,"metric":"balance"},
      "prompt":f"Onchain metric verify at a pinned block: what was the ETH balance of {addr} on Ethereum at block {blk}? Give the balance in ETH.",
      "truth":f"{addr} ETH balance at Ethereum block {blk} = {eth} ETH ({v1} wei). Verified identical on two Ethereum RPCs.",
      "truth_value":{"value":eth,"tol_abs":0.001,"tol_rel":0.01,"keys":["balance_eth","balance","value","eth_balance"]},
      "sources":{"rpc_wei":str(v1),"block":blk}})

# TX lookup + CRYPTO_TRANSFER: recent txs per chain, receipt on 2 RPCs
for chain in ["ethereum","base","arbitrum","optimism","polygon","bsc"]:
    try:
        bn=int(rpc(chain,"eth_blockNumber",[]),16)-50
        b=rpc(chain,"eth_getBlockByNumber",[hex(bn),True],0)
        txs=b["transactions"]
        pick=next(t for t in txs if t.get("to"))
        h=pick["hash"]; r=rpc(chain,"eth_getTransactionReceipt",[h],0)
        r2=rpc(chain,"eth_getTransactionReceipt",[h],1)
        status="confirmed" if r["status"]=="0x1" else "reverted"
        assert r["blockNumber"]==r2["blockNumber"]
        blkno=int(r["blockNumber"],16)
    except Exception as e:
        print("tx skip",chain,e); continue
    add("ONCHAIN_TX_LOOKUP_GENERAL",{"id":f"tx3-{chain}-{h[2:10]}","kind":"tx",
      "params":{"tx_hash":h,"chain":chain},
      "prompt":f"Look up {chain} transaction {h} in detail: what is its status (confirmed, reverted, pending or not_found) and block number?",
      "truth":f"{chain} tx {h}: status={status}, block={blkno}, from={pick['from']}, to={pick['to']}. Verified on two {chain} RPCs.",
      "truth_value":{"status":status,"block_number":blkno},
      "sources":{"receipt_block":blkno,"chain":chain}})
    if chain in ("ethereum","base","arbitrum","optimism"):
        add("CRYPTO_TRANSFER_VERIFY_GENERAL",{"id":f"ct3-{chain}-{h[2:10]}","kind":"tx",
          "params":{"query":f"Verify this {chain} crypto transfer in full detail: {h}. Report whether it is confirmed or reverted, its block number, sender and recipient."},
          "prompt":f"Verify this {chain} crypto transfer in full detail: {h}. Report whether it is confirmed or reverted, its block number, sender and recipient.",
          "truth":f"{chain} transfer {h}: status={status}, block={blkno}, from={pick['from']}, to={pick['to']}. Verified on two {chain} RPCs.",
          "truth_value":{"status":status,"block_number":blkno},
          "sources":{"receipt_block":blkno,"chain":chain}})
# fake tx not_found
fake="0x"+"cd"*32
add("ONCHAIN_TX_LOOKUP_GENERAL",{"id":"tx3-ethereum-cdcdcdcd","kind":"tx",
  "params":{"tx_hash":fake,"chain":"ethereum"},
  "prompt":f"Look up ethereum transaction {fake} in detail: what is its status (confirmed, reverted, pending or not_found) and block number?",
  "truth":f"ethereum tx {fake}: status=not_found (no such transaction).",
  "truth_value":{"status":"not_found","block_number":None},"sources":{}})
flush()
print("part3 done",now)

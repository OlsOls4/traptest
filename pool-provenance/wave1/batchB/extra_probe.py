#!/usr/bin/env python3
import json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/workspace/telegraph-traptest"))
from traptest.providers import DirectAskClient
from traptest.x402 import make_escrow_provider
OUT=os.path.dirname(os.path.abspath(__file__))
key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
spent=[0.0]
def guard(amount):
    if spent[0]+amount>0.04: return False
    spent[0]=round(spent[0]+amount,6); return True
client=DirectAskClient(payment_provider=make_escrow_provider(key),payment_mode="escrow",max_call_usd=0.02,spend_guard=guard)
jobs=[]
# SSL weak fixed-host miner on false hosts
for tid in ["ssl04-expired.badssl.com","ssl05-self-signed.badssl.com","ssl06-wrong.host.badssl.com","ssl08-untrusted-root.badssl.com"]:
    jobs.append(("SSL_VERIFICATION_CERT","ssl-ssllabs-google",tid,None))
# Cross totalSupply specialist, simplified reference
for tid in ["xc01-usdc-supply-eth-base","xc02-usdc-supply-eth-arb","xc03-weth-supply-base-op-same-address","xc09-usdc-supply-polygon-eth"]:
    jobs.append(("CROSS_CHAIN_STATE_VERIFY_GENERAL","zk-xstate-general",tid,"simple"))
only=sys.argv[1]
for intent,slug,tid,mode in jobs:
    if intent!=only: continue
    traps={t["id"]:t for t in json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]}
    trap=traps[tid]
    if mode=="simple":
        items=[(c,v) for c,v in trap["truth"].items() if c!="unit"]
        def addr(v): return v["read"].split()[2]
        ref=(f"totalSupply {addr(items[0][1])} {items[0][0]} block {items[0][1]['block']} vs "
             f"totalSupply {addr(items[1][1])} {items[1][0]} block {items[1][1]['block']}")
        params={"reference":ref,"chains":",".join(c for c,_ in items)}
    else:
        params={"host":trap["host"]}
    catalogue=client.miners(intent)
    entry=next((m for m in catalogue if m.get("slug")==slug),None)
    print(intent,tid,slug,entry["id"] if entry else None,params,flush=True)
    res_path=os.path.join(OUT,f"probe-results-{intent}.json")
    results=json.load(open(res_path))
    if any(r["trap_id"]==tid and r["slug"]==slug for r in results["rows"]):
        print("already done"); continue
    t0=time.time()
    try:
        r=client.buy(intent,entry["id"],params,miner_entry=entry)
        row={"trap_id":tid,"slug":slug,"miner_id":entry["id"],"ok":True,"params_sent":params,
             "cost_usd":r.get("cost_usd"),"challenge_amount_usd":r.get("challenge_amount_usd"),
             "signal_hash":r.get("signal_hash"),"receipt_present":r.get("receipt_present"),
             "answer":r.get("answer"),"elapsed_s":round(time.time()-t0,1),"extra_probe":True}
        print("OK",json.dumps(r.get("answer"))[:600],flush=True)
    except Exception as e:
        row={"trap_id":tid,"slug":slug,"miner_id":entry["id"],"ok":False,"params_sent":params,
             "error":f"{type(e).__name__}: {e}"[:600],"elapsed_s":round(time.time()-t0,1),"extra_probe":True}
        print("ERR",row["error"][:250],flush=True)
    results["rows"].append(row)
    json.dump(results,open(res_path,"w"),indent=1)
print("spent_counted",spent[0])
json.dump({"spend_counted_usd":spent[0]},open(os.path.join(OUT,f"extra-state-{only}.json"),"w"))

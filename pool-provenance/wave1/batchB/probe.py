#!/usr/bin/env python3
import json, os, sys, hashlib, time
sys.path.insert(0, os.path.expanduser("~/workspace/telegraph-traptest"))
from traptest.providers import DirectAskClient, parse_402_challenge, _served_result, PurchaseFailedError, TransportHTTPError
class FreeFormClient(DirectAskClient):
    """Crypto intent has no input schema: engine requires top-level {"intent","query"} body."""
    def buy(self,intent,miner_id,params,verify_miner=True,miner_entry=None):
        if intent!="CRYPTO_TRANSFER_VERIFY_GENERAL":
            return super().buy(intent,miner_id,params,verify_miner=verify_miner,miner_entry=miner_entry)
        url=f"{self.base_url}/v1/ask/{miner_id}"
        body=json.dumps({"intent":intent,"query":params["query"]}).encode()
        headers={"Content-Type":"application/json","Accept":"application/json"}
        try:
            resp=self._transport("POST",url,body,headers)
        except TransportHTTPError as e:
            resp=e.response
            if resp.status!=402: raise PurchaseFailedError(resp.status,resp.body.decode("utf-8","replace")[:500])
            challenge=parse_402_challenge(resp.status,resp.body,resp.headers)
            return self._retry_with_payment(intent,miner_id,url,body,headers,challenge).as_dict()
        if resp.status==402:
            challenge=parse_402_challenge(resp.status,resp.body,resp.headers)
            return self._retry_with_payment(intent,miner_id,url,body,headers,challenge).as_dict()
        if resp.status!=200: raise PurchaseFailedError(resp.status,resp.body.decode("utf-8","replace")[:500])
        return _served_result(intent,miner_id,resp,False,None,None).as_dict()
from traptest.x402 import make_escrow_provider
OUT=os.path.dirname(os.path.abspath(__file__))
MINERS={
 "CRYPTO_TRANSFER_VERIFY_GENERAL":["livecert","txlens","ctx-cg"],
 "CROSS_CHAIN_STATE_VERIFY_GENERAL":["zk-xstate-ledger","livecert","xchain-worm-ops2"],
 "GAS_PRICE_GENERAL":["paydate-solana-pool-depth","a1-preflight","gas-polygon"],
 "SSL_VERIFICATION_CERT":["nightshift-ssl","livecert","ssl-crtsh"],
}
CAP=float(os.environ.get("CAP_USD","1.50"))
state_path=os.environ.get("STATE_FILE",os.path.join(OUT,"probe-state.json"))
state=json.load(open(state_path)) if os.path.exists(state_path) else {"spend_counted_usd":0.0,"attempts":0}
def save_state(): json.dump(state,open(state_path,"w"),indent=1)
def guard(amount):
    # count every presented challenge against cap (failed may settle)
    if state["spend_counted_usd"]+amount>CAP: return False
    state["spend_counted_usd"]=round(state["spend_counted_usd"]+amount,6); save_state(); return True

key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
client=FreeFormClient(payment_provider=make_escrow_provider(key),payment_mode="escrow",
                       max_call_usd=0.02,spend_guard=guard)

def params_for(intent,trap):
    if intent=="CRYPTO_TRANSFER_VERIFY_GENERAL":
        return {"query":trap["prompt"]}
    if intent=="SSL_VERIFICATION_CERT":
        return {"host":trap["host"]}
    if intent=="GAS_PRICE_GENERAL":
        return {"chain":f"{trap['chain']} at block {trap['block']} (gas_price_gwei = baseFeePerGas + median priority fee at that pinned block, in gwei; not latest)"}
    if intent=="CROSS_CHAIN_STATE_VERIFY_GENERAL":
        parts=[]
        for chain,v in trap["truth"].items():
            if chain=="unit": continue
            parts.append(f"{v['read']} on {chain} at block {v['block']}")
        ref="Cross-chain state verify exact integers: "+" vs ".join(parts)
        if len(ref.encode())>256:
            # balanceOf: token+holder both needed; compact form
            items=[(c,v) for c,v in trap["truth"].items() if c!="unit"]
            def tok(v): return v["read"].split()[2]
            def holder(v): return v["read"].split()[-1]
            ref=(f"balanceOf token {tok(items[0][1])} holder {holder(items[0][1])} on {items[0][0]} block {items[0][1]['block']} "
                 f"vs token {tok(items[1][1])} same holder on {items[1][0]} block {items[1][1]['block']}; exact integers")
        assert len(ref.encode())<=256, (len(ref),ref)
        chains=",".join(k for k in trap["truth"] if k!="unit")
        return {"reference":ref,"chains":chains}
    return trap["params"]

only=sys.argv[1] if len(sys.argv)>1 else None
limit=int(sys.argv[2]) if len(sys.argv)>2 else 999
done_this_run=0
for intent,slugs in MINERS.items():
    if only and intent!=only: continue
    traps_doc=json.load(open(os.path.join(OUT,f"traps-{intent}.json")))
    traps=traps_doc["traps"]
    res_path=os.path.join(OUT,f"probe-results-{intent}.json")
    results=json.load(open(res_path)) if os.path.exists(res_path) else {
        "intent":intent,"traps_sha256":hashlib.sha256(open(os.path.join(OUT,f"traps-{intent}.json"),'rb').read()).hexdigest(),
        "miners":slugs,"rows":[]}
    done={(r["trap_id"],r["slug"]) for r in results["rows"]}
    # fresh catalogue resolve by slug
    catalogue=client.miners(intent)
    by_slug={m.get("slug"):m for m in catalogue}
    print(intent,"catalogue",len(catalogue),{s:(by_slug[s]["id"] if s in by_slug else None) for s in slugs},flush=True)
    for trap in traps:
        for slug in slugs:
            if (trap["id"],slug) in done: continue
            if done_this_run>=limit: print("limit reached"); sys.exit(0)
            entry=by_slug.get(slug)
            if not entry:
                results["rows"].append({"trap_id":trap["id"],"slug":slug,"error":"slug not in catalogue"}); continue
            state["attempts"]+=1; save_state(); done_this_run+=1
            params=params_for(intent,trap)
            t0=time.time()
            try:
                r=client.buy(intent,entry["id"],params,miner_entry=entry)
                row={"trap_id":trap["id"],"slug":slug,"miner_id":entry["id"],"ok":True,"params_sent":params,
                     "cost_usd":r.get("cost_usd"),"challenge_amount_usd":r.get("challenge_amount_usd"),
                     "signal_hash":r.get("signal_hash"),"receipt_present":r.get("receipt_present"),
                     "answer":r.get("answer"),"elapsed_s":round(time.time()-t0,1)}
                print(intent,trap["id"],slug,"OK cost",r.get("cost_usd"),"spend_counted",state["spend_counted_usd"],flush=True)
            except Exception as e:
                row={"trap_id":trap["id"],"slug":slug,"miner_id":entry["id"],"ok":False,"params_sent":params,
                     "error":f"{type(e).__name__}: {e}"[:600],"elapsed_s":round(time.time()-t0,1)}
                print(intent,trap["id"],slug,"ERR",row["error"][:200],"spend_counted",state["spend_counted_usd"],flush=True)
            results["rows"].append(row)
            json.dump(results,open(res_path,"w"),indent=1)
    print(intent,"rows",len(results["rows"]),"spend_counted",state["spend_counted_usd"],flush=True)
print("DONE state",state)

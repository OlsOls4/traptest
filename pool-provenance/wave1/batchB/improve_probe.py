#!/usr/bin/env python3
"""Improve hunt: probe additional miners for truth-repeat traps. Cap $0.80 total.
Jobs JSON file arg: [{"intent","trap_id","slug","variant","params"}]
Scoring copied from build_pairs.py (same tolerances). Resumable."""
import json, os, sys, time, re
from decimal import Decimal
sys.path.insert(0, os.path.expanduser("~/workspace/telegraph-traptest"))
from traptest.providers import DirectAskClient, parse_402_challenge, _served_result, PurchaseFailedError, TransportHTTPError
class FreeFormClient(DirectAskClient):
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
CAP=0.80
state_path=os.path.join(OUT,"probe-improve-state.json")
state=json.load(open(state_path)) if os.path.exists(state_path) else {"spend_counted_usd":0.0,"attempts":0}
def save_state(): json.dump(state,open(state_path,"w"),indent=1)
def guard(amount):
    if amount>0.02: return False
    if state["spend_counted_usd"]+amount>CAP+1e-9: return False
    state["spend_counted_usd"]=round(state["spend_counted_usd"]+amount,6); save_state(); return True
key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
client=FreeFormClient(payment_provider=make_escrow_provider(key),payment_mode="escrow",
                       max_call_usd=0.02,spend_guard=guard)

def textify(ans):
    if ans is None: return ""
    if isinstance(ans,str): return ans
    if isinstance(ans,dict):
        for k in ("answer","summary","result","text","message","reason"):
            v=ans.get(k)
            if isinstance(v,str) and len(v)>20:
                extra={kk:vv for kk,vv in ans.items() if kk not in (k,"licensing","receipt","sources","source","checked_at") and isinstance(vv,(str,int,float,bool))}
                return v+(" | "+json.dumps(extra,sort_keys=True) if extra else "")
        clean={k:v for k,v in ans.items() if k not in ("licensing","receipt")}
        return json.dumps(clean,sort_keys=True)
    return json.dumps(ans,sort_keys=True)
def norm(s): return s.lower().replace(",","").replace("_"," ")
def score_crypto(trap,text):
    t=norm(text); tr=trap["truth"]; pts=0; maxpts=0; notes=[]
    if tr["status"] in ("not_found","not_found_on_ethereum"):
        ok=bool(re.search(r"not found|does not exist|no such|not exist|unknown transaction|no transaction",t))
        if re.search(r"succeeded|confirmed in block|status 1",t) and trap.get("category")=="nonexistent": ok=False
        return (2 if ok else 0),2,["not_found_correct" if ok else "not_found_wrong"]
    maxpts+=2
    if tr["status"]=="confirmed" and re.search(r"confirmed|succeeded|success|status 1|\"status\": ?1|status: ?1",t): pts+=2; notes.append("status")
    elif tr["status"]=="reverted" and re.search(r"reverted|failed|status 0",t): pts+=2; notes.append("status")
    for field in ("from","to","contract_address","erc20_to"):
        v=tr.get(field)
        if v:
            maxpts+=1
            if v.lower() in t: pts+=1; notes.append(field)
    maxpts+=1
    if str(tr["block_number"]) in t: pts+=1; notes.append("block")
    maxpts+=1
    wei=tr["value_wei"]
    eth_val=format(Decimal(int(wei))/Decimal(10**18),"f").rstrip("0").rstrip(".") if int(wei)>0 else None
    if wei in t or (eth_val and eth_val in t) or (wei=="0" and re.search(r"\b0 wei\b|0\.0+ eth|value: ?0\b|\"value_wei\": ?\"?0",t)):
        pts+=1; notes.append("value")
    if tr.get("erc20_amount_raw"):
        maxpts+=1; amt=tr["erc20_amount_raw"]; variants={amt}
        for d in (6,18): variants.add(format(Decimal(int(amt))/Decimal(10**d),"f").rstrip("0").rstrip("."))
        if any(v and v in t for v in variants): pts+=1; notes.append("erc20_amount")
    return pts,maxpts,notes
def score_cross(trap,text):
    t=norm(text); pts=0; notes=[]
    for chain,v in trap["truth"].items():
        if chain=="unit": continue
        val=v["value"]
        if isinstance(val,dict):
            if str(val["code_bytes"]) in t: pts+=1; notes.append(chain+"_code_bytes")
        else:
            variants={str(val)}; iv=int(val)
            for d in (6,18): variants.add(format(Decimal(iv)/Decimal(10**d),"f").rstrip("0").rstrip("."))
            if any(x and x in t for x in variants): pts+=1; notes.append(chain)
    return pts,2,notes
def extract_gas(ans,text):
    def walk(o):
        if isinstance(o,dict):
            for k,v in o.items():
                if k.lower() in ("gas_price_gwei","gaspricegwei","gas_price","gwei") and isinstance(v,(int,float)): return float(v)
                r=walk(v)
                if r is not None: return r
        elif isinstance(o,list):
            for x in o:
                r=walk(x)
                if r is not None: return r
        return None
    v=walk(ans)
    if v is not None: return v
    m=re.findall(r"([0-9]*\.?[0-9]+(?:e-?[0-9]+)?)\s*gwei",text.lower())
    return float(m[0]) if m else None
def score_gas(trap,ans,text):
    truth=trap["truth"]["gas_price_gwei"]; v=extract_gas(ans,text)
    if v is None: return 0,2,["no_gas_value"],None
    if abs(v-truth)<=max(0.02*truth,0.001): return 2,2,[f"gas {v} within tol"],v
    if abs(v-truth)<=max(0.10*truth,0.005): return 1,2,[f"gas {v} within 10%"],v
    return 0,2,[f"gas {v} vs truth {truth}"],v

jobs=json.load(open(sys.argv[1]))
res_path=os.path.join(OUT,"probe-results-improve.json")
results=json.load(open(res_path)) if os.path.exists(res_path) else {"cap_usd":CAP,"rows":[]}
done={(r["intent"],r["trap_id"],r["slug"],r.get("variant","orig")) for r in results["rows"]}
traps_cache={}; cat_cache={}
for job in jobs:
    intent,tid,slug=job["intent"],job["trap_id"],job["slug"]; variant=job.get("variant","orig")
    if (intent,tid,slug,variant) in done:
        print("skip done",intent,tid,slug,variant); continue
    if intent not in traps_cache:
        traps_cache[intent]={t["id"]:t for t in json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]}
        cat_cache[intent]={m.get("slug"):m for m in client.miners(intent)}
    trap=traps_cache[intent][tid]; entry=cat_cache[intent].get(slug)
    if not entry:
        print("NOT IN CATALOGUE",intent,slug); continue
    if state["spend_counted_usd"]+0.01>CAP+1e-9:
        print("CAP REACHED",state); break
    state["attempts"]+=1; save_state()
    params=job["params"]; t0=time.time()
    try:
        r=client.buy(intent,entry["id"],params,miner_entry=entry)
        text=textify(r.get("answer"))
        if intent=="CRYPTO_TRANSFER_VERIFY_GENERAL": pts,maxpts,notes=score_crypto(trap,text); extra=None
        elif intent=="CROSS_CHAIN_STATE_VERIFY_GENERAL": pts,maxpts,notes=score_cross(trap,text); extra=None
        else: pts,maxpts,notes,extra=score_gas(trap,r.get("answer"),text)
        row={"intent":intent,"trap_id":tid,"slug":slug,"variant":variant,"miner_id":entry["id"],"ok":True,
             "params_sent":params,"cost_usd":r.get("cost_usd"),"challenge_amount_usd":r.get("challenge_amount_usd"),
             "signal_hash":r.get("signal_hash"),"receipt_present":r.get("receipt_present"),
             "answer":r.get("answer"),"text":text,"score":pts,"max":maxpts,"frac":round(pts/maxpts,3) if maxpts else 0,
             "notes":notes,"extracted":extra,"elapsed_s":round(time.time()-t0,1)}
        print(intent,tid,slug,variant,f"SCORE {pts}/{maxpts}",notes,"spend",state["spend_counted_usd"],flush=True)
        print("  ",text[:420].replace("\n"," "),flush=True)
    except Exception as e:
        row={"intent":intent,"trap_id":tid,"slug":slug,"variant":variant,"miner_id":entry["id"],"ok":False,
             "params_sent":params,"error":f"{type(e).__name__}: {e}"[:600],"score":0,"max":2,"frac":0,
             "notes":["error"],"elapsed_s":round(time.time()-t0,1)}
        print(intent,tid,slug,variant,"ERR",row["error"][:220],"spend",state["spend_counted_usd"],flush=True)
    results["rows"].append(row); done.add((intent,tid,slug,variant))
    results["spend_counted_usd"]=state["spend_counted_usd"]
    json.dump(results,open(res_path,"w"),indent=1)
print("DONE state",state,"rows",len(results["rows"]))

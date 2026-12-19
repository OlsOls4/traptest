#!/usr/bin/env python3
"""Generic wave2 prober. Usage: probe.py plan.json [cap_usd]
plan: {intent: {"miners":[slugs], "trap_ids":[ids]|null, "params_override":{trap_id:params}}}
Resumable: skips (trap_id,slug,params_hash) already in probe-results-{intent}.json
Parallel 8. Spend guard cap total across wave2 (probe-state.json), refuse >$0.02/call.
"""
import json,os,sys,hashlib,time,threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,os.path.expanduser("~/workspace/telegraph-traptest"))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from traptest.providers import DirectAskClient
from traptest.x402 import make_escrow_provider
from common import OUT,load_traps
plan=json.load(open(sys.argv[1])); CAP=float(sys.argv[2]) if len(sys.argv)>2 else 8.0
state_path=os.path.join(OUT,"probe-state.json")
state=json.load(open(state_path)) if os.path.exists(state_path) else {"spend_counted_usd":0.0,"attempts":0}
lock=threading.Lock()
def save_state(): json.dump(state,open(state_path,"w"),indent=1)
def guard(amount):
    with lock:
        if amount>0.02: return False
        if state["spend_counted_usd"]+amount>CAP+1e-9: return False
        state["spend_counted_usd"]=round(state["spend_counted_usd"]+amount,6); save_state(); return True
key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
class FreeFormClient(DirectAskClient):
    _ff_lock=threading.Lock()
    def buy(self,intent,miner_id,params,miner_entry=None):
        if isinstance(params,dict) and set(params)=={"query"}:
            # no-schema intents: free-form query at top level. Reuse buy_result by
            # temporarily encoding query as params string via custom body hook:
            orig=self._transport
            def transport(method,url,body,headers):
                import json as _j
                d=_j.loads(body)
                if "params" not in d: return orig(method,url,body,headers)
                q=d["params"]["query"]
                return orig(method,url,_j.dumps({"intent":intent,"query":q}).encode(),headers)
            with self._ff_lock:
                self._transport=transport
                try: return super().buy(intent,miner_id,params,miner_entry=miner_entry)
                finally: self._transport=orig
        return super().buy(intent,miner_id,params,miner_entry=miner_entry)
client=FreeFormClient(payment_provider=make_escrow_provider(key),payment_mode="escrow",max_call_usd=0.02,spend_guard=guard)
jobs=[]; results_by={}
for intent,cfg in plan.items():
    traps=load_traps(intent)
    if cfg.get("trap_ids"): traps=[t for t in traps if t["id"] in cfg["trap_ids"]]
    res_path=os.path.join(OUT,f"probe-results-{intent}.json")
    results=json.load(open(res_path)) if os.path.exists(res_path) else {"intent":intent,"rows":[]}
    results_by[intent]=(results,res_path)
    import subprocess
    catalogue=None
    for _try in range(5):
        out=subprocess.run(["curl","-sL","-m","30","-A","TrapTest/1.0",f"https://devnode.telegraphprotocol.com/engine/v1/intents/{intent}/miners"],capture_output=True,text=True)
        try:
            d=json.loads(out.stdout); catalogue=d if isinstance(d,list) else d.get("miners") or d.get("data") or []
            if catalogue: break
        except Exception as e: print(intent,"catalogue retry",out.stdout[:100]); time.sleep(3)
    assert catalogue,intent
    by_slug={m.get("slug"):m for m in catalogue}
    print(intent,"catalogue",len(catalogue),{s:(by_slug[s]["id"] if s in by_slug else None) for s in cfg["miners"]},flush=True)
    done={(r["trap_id"],r["slug"],r.get("params_hash")) for r in results["rows"]}
    for trap in traps:
        params=(cfg.get("params_override") or {}).get(trap["id"],trap["params"])
        ph=hashlib.sha256(json.dumps(params,sort_keys=True).encode()).hexdigest()[:12]
        for slug in cfg["miners"]:
            if (trap["id"],slug,ph) in done: continue
            jobs.append((intent,trap,slug,by_slug.get(slug),params,ph))
print("jobs",len(jobs),"spend start",state,flush=True)
def run(job):
    intent,trap,slug,entry,params,ph=job
    results,res_path=results_by[intent]
    if not entry:
        row={"trap_id":trap["id"],"slug":slug,"params_hash":ph,"error":"slug not in catalogue"}
        with lock: results["rows"].append(row); json.dump(results,open(res_path,"w"),indent=1)
        return
    with lock: state["attempts"]+=1; save_state()
    t0=time.time()
    try:
        r=client.buy(intent,entry["id"],params,miner_entry=entry)
        row={"trap_id":trap["id"],"slug":slug,"miner_id":entry["id"],"ok":True,"params_sent":params,"params_hash":ph,
             "cost_usd":r.get("cost_usd"),"challenge_amount_usd":r.get("challenge_amount_usd"),
             "signal_hash":r.get("signal_hash"),"receipt_present":r.get("receipt_present"),
             "answer":r.get("answer"),"elapsed_s":round(time.time()-t0,1)}
        print(trap["id"],slug,"OK",str(r.get("answer"))[:160],flush=True)
    except Exception as e:
        row={"trap_id":trap["id"],"slug":slug,"miner_id":entry["id"],"ok":False,"params_sent":params,"params_hash":ph,
             "error":f"{type(e).__name__}: {e}"[:600],"elapsed_s":round(time.time()-t0,1)}
        print(trap["id"],slug,"ERR",row["error"][:160],flush=True)
    with lock: results["rows"].append(row); json.dump(results,open(res_path,"w"),indent=1)
with ThreadPoolExecutor(8) as ex: list(ex.map(run,jobs))
print("DONE state",state)

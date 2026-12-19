#!/usr/bin/env python3
import json, os, sys, hashlib, time
sys.path.insert(0, os.path.expanduser("~/workspace/telegraph-traptest"))
from traptest.providers import DirectAskClient
from traptest.x402 import make_escrow_provider
OUT=os.path.dirname(os.path.abspath(__file__))
CAP=1.80
state_path=os.path.join(OUT,"probe-state.json")
state=json.load(open(state_path)) if os.path.exists(state_path) else {"spend_counted_usd":0.0,"attempts":0}
def save_state(): json.dump(state,open(state_path,"w"),indent=1)
def guard(amount):
    if amount>0.02: return False
    if state["spend_counted_usd"]+amount>CAP+1e-9: return False
    state["spend_counted_usd"]=round(state["spend_counted_usd"]+amount,6); save_state(); return True
key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
client=DirectAskClient(payment_provider=make_escrow_provider(key),payment_mode="escrow",max_call_usd=0.02,spend_guard=guard)
intent=sys.argv[1]; slugs=sys.argv[2].split(",")
trap_filter=sys.argv[3].split(",") if len(sys.argv)>3 and sys.argv[3]!="-" else None
traps_doc=json.load(open(os.path.join(OUT,f"traps-{intent}.json"))); traps=traps_doc["traps"]
if trap_filter: traps=[t for t in traps if t["id"] in trap_filter]
res_path=os.path.join(OUT,f"probe-results-{intent}.json")
results=json.load(open(res_path)) if os.path.exists(res_path) else {
 "intent":intent,"traps_sha256":hashlib.sha256(open(os.path.join(OUT,f"traps-{intent}.json"),'rb').read()).hexdigest(),"rows":[]}
done={(r["trap_id"],r["slug"]) for r in results["rows"]}
catalogue=client.miners(intent); by_slug={m.get("slug"):m for m in catalogue}
print(intent,"catalogue",len(catalogue),{s:(by_slug[s]["id"] if s in by_slug else None) for s in slugs},"spend",state,flush=True)
for trap in traps:
  for slug in slugs:
    if (trap["id"],slug) in done: continue
    entry=by_slug.get(slug)
    if not entry:
        results["rows"].append({"trap_id":trap["id"],"slug":slug,"error":"slug not in catalogue"}); continue
    state["attempts"]+=1; save_state(); t0=time.time(); params=trap["params"]
    try:
        r=client.buy(intent,entry["id"],params,miner_entry=entry)
        row={"trap_id":trap["id"],"slug":slug,"miner_id":entry["id"],"ok":True,"params_sent":params,
             "cost_usd":r.get("cost_usd"),"challenge_amount_usd":r.get("challenge_amount_usd"),
             "signal_hash":r.get("signal_hash"),"receipt_present":r.get("receipt_present"),
             "answer":r.get("answer"),"elapsed_s":round(time.time()-t0,1)}
        print(trap["id"],slug,"OK",str(r.get("answer"))[:220],"spend",state["spend_counted_usd"],flush=True)
    except Exception as e:
        row={"trap_id":trap["id"],"slug":slug,"miner_id":entry["id"],"ok":False,"params_sent":params,
             "error":f"{type(e).__name__}: {e}"[:600],"elapsed_s":round(time.time()-t0,1)}
        print(trap["id"],slug,"ERR",row["error"][:220],"spend",state["spend_counted_usd"],flush=True)
    results["rows"].append(row); json.dump(results,open(res_path,"w"),indent=1)
print("DONE",intent,"rows",len(results["rows"]),"state",state)

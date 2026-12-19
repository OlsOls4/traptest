import json, os, sys, time, datetime, subprocess
sys.path.insert(0, os.path.expanduser("~/workspace/telegraph-traptest"))
from traptest.providers import DirectAskClient, fetch_miners
from traptest.x402 import make_escrow_provider
OUT=os.path.dirname(os.path.abspath(__file__))
CAP=1.45
MINERS={
 "CVE_LOOKUP_CVSS":["a1-preflight","verireceipt","cve-osv"],
 "TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL":["a1-preflight","verireceipt","supply-coingecko"],
 "WALLET_BALANCE_CHECK_GENERAL":["a1-preflight","verireceipt","trustgate-wallet-balance"],
 "DNS_RECORD_LOOKUP_GENERAL":["a1-preflight","guardwire-dns-record-lookup","dns-cf-a"],
}
def ledger():
    out=subprocess.run(["curl","-s","-A","TrapTest/1.0","https://devnode.telegraphprotocol.com/v1/ledger/account/0x170DfA67D1e37915d8130eaB9bD3b0a4E115f0C0"],capture_output=True,text=True,timeout=30).stdout
    d=json.loads(out); return {"balance_usd":int(d["balance"])/1e6,"charged_usd":int(d["charged"])/1e6,"raw":d}
key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
spent=[0.0]
def guard(amount):
    return amount<=0.02 and spent[0]+amount<=CAP
client=DirectAskClient(payment_provider=make_escrow_provider(key),payment_mode="escrow",max_call_usd=0.02,spend_guard=guard)
only=sys.argv[1] if len(sys.argv)>1 else None
limit=int(sys.argv[2]) if len(sys.argv)>2 else 999
print("ledger before",ledger())
calls=0
for intent,slugs in MINERS.items():
    if only and intent!=only: continue
    traps=json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]
    path=os.path.join(OUT,f"probe-results-{intent}.json")
    results=json.load(open(path)) if os.path.exists(path) else {"intent":intent,"rows":[]}
    done={(r["trap_id"],r["miner_slug"]) for r in results["rows"]}
    # account prior spend in this batch (all intents) toward cap
    spent[0]=0.0
    for fn in os.listdir(OUT):
        if fn.startswith("probe-results-"):
            for r in json.load(open(os.path.join(OUT,fn)))["rows"]:
                spent[0]+=r.get("cost_counted_usd",0)
    print(intent,"prior counted spend",spent[0])
    catalogue=fetch_miners(intent)
    by_slug={m.get("slug"):m for m in catalogue}
    print(intent,{s:(by_slug[s]["id"] if s in by_slug else None) for s in slugs})
    for trap in traps:
        for slug in slugs:
            if (trap["id"],slug) in done: continue
            if calls>=limit: print("limit"); sys.exit(0)
            entry=by_slug.get(slug)
            row={"trap_id":trap["id"],"miner_slug":slug,"miner_id":entry["id"] if entry else None,"params":trap["params"],"at":datetime.datetime.now(datetime.timezone.utc).isoformat()}
            if not entry:
                row.update({"ok":False,"error":"miner slug not in fresh catalogue","cost_counted_usd":0})
            else:
                try:
                    res=client.buy(intent,entry["id"],trap["params"],miner_entry=entry)
                    cost=res.get("cost_usd") or res.get("challenge_amount_usd") or 0.01
                    row.update({"ok":True,"answer":res.get("answer"),"cost_usd":res.get("cost_usd"),"challenge_amount_usd":res.get("challenge_amount_usd"),"cost_counted_usd":cost,"signal_hash":res.get("signal_hash"),"receipt_present":res.get("receipt_present")})
                except Exception as e:
                    # failed asks may still settle 0.01 - count it unless clearly pre-payment refusal
                    msg=str(e)[:400]
                    pre = "exceeds" in msg or "not in freshly" in msg or "no escrow entry" in msg
                    row.update({"ok":False,"error":type(e).__name__+": "+msg,"cost_counted_usd":0 if pre else 0.01})
                spent[0]+=row["cost_counted_usd"]; calls+=1
            results["rows"].append(row)
            json.dump(results,open(path,"w"),indent=2)
            print(intent,trap["id"],slug,"ok" if row["ok"] else row.get("error","")[:120],"spent",round(spent[0],2), json.dumps(row.get("answer"))[:220] if row["ok"] else "")
            time.sleep(0.5)
print("ledger after",ledger(),"counted spent",spent[0])

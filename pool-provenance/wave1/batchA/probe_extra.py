import json,os,sys,datetime
sys.path.insert(0,os.path.expanduser("~/workspace/telegraph-traptest"))
from traptest.providers import DirectAskClient, fetch_miners
from traptest.x402 import make_escrow_provider
OUT=os.path.dirname(os.path.abspath(__file__))
# 6 calls max: counted spend incl. failures goes 1.44 -> 1.50 cap exactly
EXTRA=[("DNS_RECORD_LOOKUP_GENERAL","telegraph-verity-intelligence","example.com MX"),
("DNS_RECORD_LOOKUP_GENERAL","telegraph-verity-intelligence","www.google.com CNAME"),
("DNS_RECORD_LOOKUP_GENERAL","telegraph-verity-intelligence","definitely-not-real-xyz123.example.com A"),
("WALLET_BALANCE_CHECK_GENERAL","bal-bs-eth-vitalik","zero address, native (not zero!)"),
("WALLET_BALANCE_CHECK_GENERAL","bal-bs-eth-vitalik","dead address, SHIB"),
("WALLET_BALANCE_CHECK_GENERAL","bal-bs-eth-vitalik","Vitalik on Base, USDC")]
key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
client=DirectAskClient(payment_provider=make_escrow_provider(key),payment_mode="escrow",max_call_usd=0.02,spend_guard=lambda a:a<=0.02)
for intent,slug,trap_id in EXTRA:
    traps=json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]
    trap=next(t for t in traps if t["id"]==trap_id)
    path=os.path.join(OUT,f"probe-results-{intent}.json"); results=json.load(open(path))
    if any(r["trap_id"]==trap_id and r["miner_slug"]==slug for r in results["rows"]): print("skip done",slug,trap_id); continue
    entry=next((m for m in fetch_miners(intent) if m.get("slug")==slug),None)
    row={"trap_id":trap_id,"miner_slug":slug,"miner_id":entry["id"] if entry else None,"params":trap["params"],"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"extra_probe":True}
    if not entry: row.update({"ok":False,"error":"slug not in catalogue","cost_counted_usd":0})
    else:
        try:
            res=client.buy(intent,entry["id"],trap["params"],miner_entry=entry)
            row.update({"ok":True,"answer":res.get("answer"),"cost_usd":res.get("cost_usd"),"challenge_amount_usd":res.get("challenge_amount_usd"),"cost_counted_usd":res.get("cost_usd") or 0.01,"signal_hash":res.get("signal_hash")})
        except Exception as e:
            row.update({"ok":False,"error":type(e).__name__+": "+str(e)[:400],"cost_counted_usd":0.01})
    results["rows"].append(row); json.dump(results,open(path,"w"),indent=2)
    print(intent,slug,trap_id,row["ok"],json.dumps(row.get("answer"))[:250] if row["ok"] else row["error"][:150])

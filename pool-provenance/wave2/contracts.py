import json,os,sys
sys.path.insert(0,os.path.expanduser("~/workspace/telegraph-traptest"))
from traptest.providers import DirectAskClient
from traptest.x402 import make_escrow_provider
from plans import MINERS
key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
def guard(a): return a<=0.02
client=DirectAskClient(payment_provider=make_escrow_provider(key),payment_mode="escrow",max_call_usd=0.02,spend_guard=guard)
out={}
for intent in MINERS:
    try:
        cat=client.miners(intent); entry=cat[0]
        r=client.buy(intent,entry["id"],{},miner_entry=entry)
        out[intent]=f"OK?! {str(r.get('answer'))[:200]}"
    except Exception as e:
        out[intent]=str(e)[:900]
    print(intent,out[intent],flush=True)
json.dump(out,open("contracts.json","w"),indent=1)

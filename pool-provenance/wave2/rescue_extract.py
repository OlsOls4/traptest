import json,os,re
from common import OUT
BASE=os.path.dirname(OUT)
held={
 "TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL":("pool-batchA",["UNI","SHIB"]),
 "CROSS_CHAIN_STATE_VERIFY_GENERAL":("pool-batchB",[f"xc{i:02d}" for i in [2,4,5,6,7,8,9,10,11,12]]),
 "GAS_PRICE_GENERAL":("pool-batchB",["gas02","gas03","gas04","gas09","gas10","gas11","gas12"]),
 "FX_NOW_CAD":("pool-batchC",None),"FX_NOW_EUR":("pool-batchC",None),
 "TOKEN_HOLDER_COUNT_GENERAL":("pool-batchC",["holders-base-usdc","holders-base-aero"]),
 "FACT_CHECK_GENERAL":("pool-batchD",["fact-10","fact-12"]),
 "STOCK_PRICE_US_EQUITY":("pool-batchD",["stock-twtr-2022-10-27","stock-zzzzz-2026-12-11"]),
 "WEATHER_CHECK_TEMPERATURE":("pool-batchD",None),
}
# FX/weather held = all except the 1-2 uploaded; identify via upload prompts
upload_prompts=set()
for f in os.listdir(os.path.join(BASE,"upload")):
    if f.endswith(".jsonl"):
        for line in open(os.path.join(BASE,"upload",f)): upload_prompts.add(json.loads(line)["prompt"])
for intent,(batch,ids) in held.items():
    d=json.load(open(os.path.join(BASE,batch,f"traps-{intent}.json")))
    traps=[]
    for t in d["traps"]:
        if ids is not None:
            if not any(t["id"].startswith(i) for i in ids): continue
        else:
            if t["prompt"] in upload_prompts: continue
        nt=dict(t); nt["id"]="rescue-"+t["id"]; nt["rescue"]=True
        tv=t.get("truth_value") or t.get("truth") or {}
        if intent.startswith("FX_"):
            nt["kind"]="numeric"; nt["truth_value"]={"value":tv["rate"],"tol_rel":0.005,"keys":["rate","exchange_rate","value"]}
            nt["truth"]=t["truth"] if isinstance(t.get("truth"),str) else f"rate={tv['rate']}"
        elif intent=="WEATHER_CHECK_TEMPERATURE":
            nt["kind"]="numeric"; nt["truth_value"]={"value":tv["temperature_c"],"tol_abs":2.0,"tol_rel":0,"keys":["temperature_c","temp_c","temperature"]}
        elif intent=="GAS_PRICE_GENERAL":
            nt["kind"]="numeric"; nt["truth_value"]={"value":tv["gas_price_gwei"],"tol_rel":0.02,"tol_abs":0.001,"keys":["gas_price_gwei","gas_price","gwei"]}
            nt["truth"]=t.get("truth_text") or json.dumps(tv)
        elif intent=="CROSS_CHAIN_STATE_VERIFY_GENERAL":
            # truth values embedded in truth_text/truth dict
            tt=t.get("truth_text") or (t["truth"] if isinstance(t.get("truth"),str) else json.dumps(t.get("truth")))
            nt["truth"]=tt
            vals=re.findall(r"\b\d{6,}\b",tt)
            # filter block numbers (8-9 digits near 'block') - take longest two
            vals=sorted(set(vals),key=len,reverse=True)[:2]
            nt["kind"]="exact_ints"; nt["truth_value"]={"values":vals}
            print(intent,t["id"],"vals",vals,"truth",tt[:200])
        elif intent=="TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL":
            nt["kind"]="numeric"; nt["truth_value"]={"value":tv["total_supply"],"tol_rel":0.001,"keys":["total_supply","supply","value"]}
        elif intent=="TOKEN_HOLDER_COUNT_GENERAL":
            nt["kind"]="numeric"; nt["truth_value"]={"value":tv["holders_count"],"tol_rel":0.03,"keys":["holders_count","holder_count","holders"]}
        elif intent=="FACT_CHECK_GENERAL":
            nt["kind"]="fact"; nt["truth_value"]={"verdict":tv["verdict"]}
        elif intent=="STOCK_PRICE_US_EQUITY":
            if tv.get("close_usd") is None: nt["kind"]="notfound"; nt["truth_value"]={"value":None}
            else: nt["kind"]="numeric"; nt["truth_value"]={"value":tv["close_usd"],"tol_rel":0.01,"keys":["price_usd","close","price"]}
        traps.append(nt)
    # append to existing wave2 traps file if present
    path=os.path.join(OUT,f"traps-{intent}.json")
    if os.path.exists(path):
        cur=json.load(open(path)); cur["traps"]=[x for x in cur["traps"] if not x.get("rescue")]+traps
        json.dump(cur,open(path,"w"),indent=1); print(intent,"appended rescue",len(traps),"total",len(cur["traps"]))
    else:
        json.dump({"intent":intent,"traps":traps},open(path,"w"),indent=1); print(intent,"rescue only",len(traps))

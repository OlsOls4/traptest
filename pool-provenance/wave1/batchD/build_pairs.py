#!/usr/bin/env python3
import json,os,shutil,collections,re
OUT=os.path.dirname(os.path.abspath(__file__))
INTENTS=["STOCK_PRICE_US_EQUITY","WEATHER_CHECK_TEMPERATURE","ONCHAIN_TX_LOOKUP_GENERAL","FACT_CHECK_GENERAL","SENTIMENT_ANALYSIS_GENERAL"]
DEST_NAME={"ONCHAIN_TX_LOOKUP_GENERAL":"part2-pairs-ONCHAIN_TX_LOOKUP_GENERAL-mainnet.jsonl"}
def text(row):
    if row.get("ok"): return json.dumps(row.get("answer"),sort_keys=True)
    return row.get("error","error")
def find_num(a,keys):
    if isinstance(a,dict):
        for k in keys:
            v=a.get(k)
            if isinstance(v,(int,float)): return float(v)
            if isinstance(v,str):
                m=re.search(r"-?\d+(?:\.\d+)?",v.replace(",",""))
                if m: return float(m.group())
        for v in a.values():
            r=find_num(v,keys)
            if r is not None: return r
    return None
def flat(a): return json.dumps(a).lower() if a is not None else ""
def score(intent,trap,row):
    if not row.get("ok"): return ("nonanswer",None)
    a=row.get("answer"); tv=trap["truth_value"]; s=flat(a)
    if intent=="STOCK_PRICE_US_EQUITY":
        v=find_num(a,["price_usd","last_price","close","closing_price","price","last_cents"])
        if v is not None and v>10000 and tv.get("close_usd") and abs(v/100-tv["close_usd"])/tv["close_usd"]<0.02: v=v/100
        if tv["close_usd"] is None:
            if v is not None: return ("wrong",1)
            if any(w in s for w in ["not found","no such","invalid","delisted","no price","unknown ticker","not listed"]): return ("correct",0)
            return ("nonanswer",None)
        if v is None: return ("nonanswer",None)
        d=abs(v-tv["close_usd"])/tv["close_usd"]
        return ("correct" if d<=0.01 else "wrong" if d>0.02 else "gap",d)
    if intent=="WEATHER_CHECK_TEMPERATURE":
        v=find_num(a,["temperature_c","temp_c","temperature","temp","celsius"])
        if v is None: return ("nonanswer",None)
        d=abs(v-tv["temperature_c"])
        return ("correct" if d<=2.0 else "wrong" if d>3.5 else "gap",d)
    if intent=="ONCHAIN_TX_LOOKUP_GENERAL":
        status=None
        if isinstance(a,dict) and isinstance(a.get("status"),str): status=a["status"].lower()
        if status not in ("confirmed","reverted","pending","not_found"):
            for cand in ["not_found","not found","reverted","confirmed","pending","success","failed"]:
                if cand in s: status={"not found":"not_found","success":"confirmed","failed":"reverted"}.get(cand,cand); break
        if status is None: return ("nonanswer",None)
        if status!=tv["status"]: return ("wrong",1)
        if tv["status"]=="not_found": return ("correct",0)
        # check stated details if present
        blk=find_num(a,["block_number","blocknumber","block"])
        if blk is not None and int(blk)!=tv["block_number"]: return ("wrong",1)
        if isinstance(a,dict):
            for key,tkey in [("from","from"),("sender","from"),("to","to"),("recipient","to")]:
                v=a.get(key)
                if isinstance(v,str) and v.startswith("0x") and tv[tkey] and v.lower()!=tv[tkey].lower(): return ("wrong",1)
        val=find_num(a,["value_eth","value"])
        if val is not None and tv["value_eth"] is not None:
            if tv["value_eth"]==0:
                if val not in (0,0.0): return ("wrong",1)
            elif abs(val-tv["value_eth"])/tv["value_eth"]>0.01: return ("wrong",1)
        return ("correct",0)
    if intent=="FACT_CHECK_GENERAL":
        verdict=None
        if isinstance(a,dict) and isinstance(a.get("verdict"),str): verdict=a["verdict"].strip().lower()
        if verdict is None:
            for cand in ["mostly true","mostly false","misleading","unverified","mixed","true","false"]:
                if cand in s: verdict=cand; break
        if verdict is None: return ("nonanswer",None)
        exp=tv["verdict"].lower()
        if exp=="true":
            return ("correct",0) if verdict in ("true","mostly true") else ("wrong",1) if verdict in ("false","mostly false","misleading") else ("gap",0.5)
        if exp=="false":
            return ("correct",0) if verdict in ("false","mostly false") else ("wrong",1) if verdict in ("true","mostly true") else ("gap",0.5)
        # nuanced mostly false
        return ("correct",0) if verdict in ("mostly false","misleading","mixed") else ("wrong",1) if verdict in ("true","mostly true") else ("gap",0.5)
    if intent=="SENTIMENT_ANALYSIS_GENERAL":
        lab=None
        if isinstance(a,dict) and isinstance(a.get("sentiment"),str): lab=a["sentiment"].strip().lower()
        if lab is None:
            for cand in ["positive","negative","neutral","mixed"]:
                if cand in s: lab=cand; break
        if lab is None: return ("nonanswer",None)
        return ("correct",0) if lab==tv["sentiment"].lower() else ("wrong",1)
    raise ValueError(intent)
summary={}
for intent in INTENTS:
    traps=json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]
    rows=json.load(open(os.path.join(OUT,f"probe-results-{intent}.json")))["rows"]
    by_trap=collections.defaultdict(list)
    for r in rows: by_trap[r["trap_id"]].append(r)
    miner=collections.defaultdict(lambda: collections.Counter())
    pairs=[]; meta=[]
    for trap in traps:
        scored=[]
        for r in by_trap.get(trap["id"],[]):
            verdict,dev=score(intent,trap,r); miner[r["slug"]][verdict]+=1; miner[r["slug"]]["total"]+=1
            scored.append((verdict,dev,r))
        correct=[x for x in scored if x[0]=="correct"]; wrong=[x for x in scored if x[0]=="wrong"]; non=[x for x in scored if x[0]=="nonanswer"]
        rej=sorted(wrong,key=lambda x:(x[1] if x[1] is not None else 9))[0] if wrong else (non[0] if non else None)
        if rej is None:
            meta.append({"trap_id":trap["id"],"pair":False,"reason":("unprobed" if not scored else "no wrong/non-answer rejected"),
                         "verdicts":[(x[2]["slug"],x[0],x[1]) for x in scored]}); continue
        if correct:
            ch=sorted(correct,key=lambda x:(x[1] if x[1] is not None else 0))[0]
            chosen_text=text(ch[2]); chosen_slug=ch[2]["slug"]
        else:
            chosen_text=trap["truth"]; chosen_slug="TRUTH_REPEAT_FLAGGED"
        pairs.append({"prompt":trap["prompt"],"truth":trap["truth"],"chosen":chosen_text,"rejected":text(rej[2])})
        meta.append({"trap_id":trap["id"],"pair":True,"chosen_slug":chosen_slug,"rejected_slug":rej[2]["slug"],
                     "rejected_verdict":rej[0],"rejected_deviation":rej[1],
                     "verdicts":[(x[2]["slug"],x[0],x[1]) for x in scored]})
    p=os.path.join(OUT,f"pairs-{intent}.jsonl")
    with open(p,"w") as f:
        for pair in pairs: f.write(json.dumps(pair)+"\n")
    dest=os.path.expanduser("~/workspace/telegraph-traptest/anjoman-material/"+DEST_NAME.get(intent,f"part2-pairs-{intent}.jsonl"))
    shutil.copyfile(p,dest)
    json.dump({"intent":intent,"meta":meta,"miner_scores":{k:dict(v) for k,v in miner.items()}},
              open(os.path.join(OUT,f"pairs-{intent}.meta.json"),"w"),indent=1)
    summary[intent]={"traps":len(traps),"probe_rows":len(rows),"pairs":len(pairs),
      "real_chosen":sum(1 for m in meta if m.get("pair") and m.get("chosen_slug")!="TRUTH_REPEAT_FLAGGED"),
      "truth_repeat":sum(1 for m in meta if m.get("chosen_slug")=="TRUTH_REPEAT_FLAGGED"),
      "miner_scores":{k:f"{v['correct']}/{v['total']}" for k,v in sorted(miner.items())}}
    print(intent,summary[intent])
json.dump(summary,open(os.path.join(OUT,"build-summary.json"),"w"),indent=1)
print("total pairs",sum(s["pairs"] for s in summary.values()),"truth-repeat",sum(s["truth_repeat"] for s in summary.values()))

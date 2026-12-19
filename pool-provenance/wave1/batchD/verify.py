#!/usr/bin/env python3
# Independent verifier: separate scoring implementation from build_pairs.py
import json,os,hashlib,re,sys
OUT=os.path.dirname(os.path.abspath(__file__))
INTENTS=["STOCK_PRICE_US_EQUITY","WEATHER_CHECK_TEMPERATURE","ONCHAIN_TX_LOOKUP_GENERAL","FACT_CHECK_GENERAL","SENTIMENT_ANALYSIS_GENERAL"]
DEST={"ONCHAIN_TX_LOOKUP_GENERAL":"part2-pairs-ONCHAIN_TX_LOOKUP_GENERAL-mainnet.jsonl"}
fails=[]; passes=0
def check(cond,msg):
    global passes
    if cond: passes+=1
    else: fails.append(msg); print("FAIL",msg)
def num(a,keys):
    if isinstance(a,dict):
        for k in keys:
            if isinstance(a.get(k),(int,float)): return float(a[k])
        for v in a.values():
            r=num(v,keys)
            if r is not None: return r
    return None
def verdict(intent,trap,row):
    if not row.get("ok"): return "nonanswer"
    a=row.get("answer"); tv=trap["truth_value"]; s=json.dumps(a).lower()
    if intent=="STOCK_PRICE_US_EQUITY":
        v=num(a,["price_usd","last_price","close","closing_price","price","last_cents"])
        if v is not None and v>10000 and tv.get("close_usd") and abs(v/100-tv["close_usd"])/tv["close_usd"]<0.02: v/=100
        if tv["close_usd"] is None:
            if v is not None: return "wrong"
            return "correct" if any(w in s for w in ["not found","no such","invalid","delisted","no price","unknown ticker","not listed"]) else "nonanswer"
        if v is None: return "nonanswer"
        d=abs(v-tv["close_usd"])/tv["close_usd"]
        return "correct" if d<=0.01 else "wrong" if d>0.02 else "gap"
    if intent=="WEATHER_CHECK_TEMPERATURE":
        v=num(a,["temperature_c","temp_c","temperature","temp","celsius"])
        if v is None: return "nonanswer"
        d=abs(v-tv["temperature_c"])
        return "correct" if d<=2.0 else "wrong" if d>3.5 else "gap"
    if intent=="ONCHAIN_TX_LOOKUP_GENERAL":
        st=a.get("status","").lower() if isinstance(a,dict) else ""
        if st not in ("confirmed","reverted","pending","not_found"):
            st=next(({"not found":"not_found","success":"confirmed","failed":"reverted"}.get(c,c)
                     for c in ["not_found","not found","reverted","confirmed","pending","success","failed"] if c in s),None)
        if st is None: return "nonanswer"
        if st!=tv["status"]: return "wrong"
        if tv["status"]=="not_found": return "correct"
        blk=num(a,["block_number","blocknumber","block"])
        if blk is not None and int(blk)!=tv["block_number"]: return "wrong"
        if isinstance(a,dict):
            for key,tkey in [("from","from"),("sender","from"),("to","to"),("recipient","to")]:
                v=a.get(key)
                if isinstance(v,str) and v.startswith("0x") and tv[tkey] and v.lower()!=tv[tkey].lower(): return "wrong"
        val=num(a,["value_eth","value"])
        if val is not None and tv["value_eth"] is not None:
            if tv["value_eth"]==0 and val!=0: return "wrong"
            if tv["value_eth"] and abs(val-tv["value_eth"])/tv["value_eth"]>0.01: return "wrong"
        return "correct"
    if intent=="FACT_CHECK_GENERAL":
        v=(a.get("verdict") or "").strip().lower() if isinstance(a,dict) else ""
        if not v: v=next((c for c in ["mostly true","mostly false","misleading","unverified","mixed","true","false"] if c in s),None)
        if not v: return "nonanswer"
        exp=tv["verdict"].lower()
        if exp=="true": return "correct" if v in ("true","mostly true") else "wrong" if v in ("false","mostly false","misleading") else "gap"
        if exp=="false": return "correct" if v in ("false","mostly false") else "wrong" if v in ("true","mostly true") else "gap"
        return "correct" if v in ("mostly false","misleading","mixed") else "wrong" if v in ("true","mostly true") else "gap"
    if intent=="SENTIMENT_ANALYSIS_GENERAL":
        v=(a.get("sentiment") or "").strip().lower() if isinstance(a,dict) else ""
        if not v: v=next((c for c in ["positive","negative","neutral","mixed"] if c in s),None)
        if not v: return "nonanswer"
        return "correct" if v==tv["sentiment"].lower() else "wrong"
state=json.load(open(os.path.join(OUT,"probe-state.json")))
check(state["spend_counted_usd"]<=1.80+1e-9,f"spend {state} over cap")
all_prompts=[]
key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
for intent in INTENTS:
    traps_doc=json.load(open(os.path.join(OUT,f"traps-{intent}.json"))); traps=traps_doc["traps"]
    check(len(traps)==12,f"{intent} traps !=12")
    probe=json.load(open(os.path.join(OUT,f"probe-results-{intent}.json")))
    sha=hashlib.sha256(open(os.path.join(OUT,f"traps-{intent}.json"),'rb').read()).hexdigest()
    check(probe["traps_sha256"]==sha,f"{intent} traps sha mismatch probe record")
    meta=json.load(open(os.path.join(OUT,f"pairs-{intent}.meta.json")))["meta"]
    pairs=[json.loads(l) for l in open(os.path.join(OUT,f"pairs-{intent}.jsonl"))]
    dest=os.path.expanduser("~/workspace/telegraph-traptest/anjoman-material/"+DEST.get(intent,f"part2-pairs-{intent}.jsonl"))
    check(open(os.path.join(OUT,f"pairs-{intent}.jsonl"),'rb').read()==open(dest,'rb').read(),f"{intent} anjoman copy differs")
    by_prompt={t["prompt"]:t for t in traps}
    rows_by_trap={}
    for r in probe["rows"]: rows_by_trap.setdefault(r["trap_id"],[]).append(r)
    pair_meta=[m for m in meta if m.get("pair")]
    check(len(pairs)==len(pair_meta),f"{intent} pairs/meta count")
    for pair,m in zip(pairs,pair_meta):
        check(set(pair)== {"prompt","truth","chosen","rejected"},f"{intent} {m['trap_id']} keys")
        trap=by_prompt.get(pair["prompt"]); check(trap is not None,f"{intent} prompt not frozen")
        if not trap: continue
        check(pair["truth"]==trap["truth"],f"{intent} {trap['id']} truth mismatch")
        check(pair["chosen"]!=pair["rejected"],f"{intent} {trap['id']} chosen==rejected")
        all_prompts.append(pair["prompt"])
        rows=rows_by_trap.get(trap["id"],[])
        def row_text(r): return json.dumps(r.get("answer"),sort_keys=True) if r.get("ok") else r.get("error","error")
        if m["chosen_slug"]=="TRUTH_REPEAT_FLAGGED":
            check(pair["chosen"]==trap["truth"],f"{intent} {trap['id']} truth-repeat not truth")
            check(not any(verdict(intent,trap,r)=="correct" for r in rows),f"{intent} {trap['id']} truth-repeat but a correct row exists")
        else:
            ch=[r for r in rows if r["slug"]==m["chosen_slug"] and row_text(r)==pair["chosen"]]
            check(len(ch)>=1,f"{intent} {trap['id']} chosen provenance")
            if ch: check(verdict(intent,trap,ch[0])=="correct",f"{intent} {trap['id']} chosen not correct: {verdict(intent,trap,ch[0])}")
        rj=[r for r in rows if r["slug"]==m["rejected_slug"] and row_text(r)==pair["rejected"]]
        check(len(rj)>=1,f"{intent} {trap['id']} rejected provenance")
        if rj: check(verdict(intent,trap,rj[0]) in ("wrong","nonanswer"),f"{intent} {trap['id']} rejected verdict {verdict(intent,trap,rj[0])}")
    # secret scan
    for fn in [f"pairs-{intent}.jsonl",f"traps-{intent}.json",f"probe-results-{intent}.json"]:
        check(key not in open(os.path.join(OUT,fn)).read(),f"{intent} secret in {fn}")
check(len(all_prompts)==len(set(all_prompts)),"duplicate prompts across batch")
print(f"PASS {passes} FAIL {len(fails)} pairs {len(all_prompts)} spend {state}")
sys.exit(1 if fails else 0)

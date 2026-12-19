#!/usr/bin/env python3
# Independent verifier: separate scoring/provenance path from build_pairs.py
import json,os,hashlib,sys
OUT=os.path.dirname(os.path.abspath(__file__))
INTENTS=["FX_NOW_EUR","FX_NOW_CAD","TVL_LOOKUP_GENERAL","TOKEN_HOLDER_COUNT_GENERAL","IP_GEOLOCATION_GENERAL","EMAIL_SECURITY_GENERAL"]
fails=[]; passes=0
def check(cond,msg):
    global passes
    if cond: passes+=1
    else: fails.append(msg)
state=json.load(open(os.path.join(OUT,"probe-state.json")))
check(state["spend_counted_usd"]<=1.80,f"spend {state}")
all_prompts=[]
for intent in INTENTS:
    traps_doc=json.load(open(os.path.join(OUT,f"traps-{intent}.json")))
    traps={t["prompt"]:t for t in traps_doc["traps"]}
    check(len(traps)==len(traps_doc["traps"]),f"{intent} duplicate trap prompts")
    probe=json.load(open(os.path.join(OUT,f"probe-results-{intent}.json")))
    check(probe["traps_sha256"]==hashlib.sha256(open(os.path.join(OUT,f"traps-{intent}.json"),'rb').read()).hexdigest(),f"{intent} traps sha")
    # provenance texts from raw rows
    texts=set()
    for r in probe["rows"]:
        texts.add(json.dumps(r.get("answer"),sort_keys=True) if r.get("ok") else r.get("error","error"))
    pairs=[json.loads(l) for l in open(os.path.join(OUT,f"pairs-{intent}.jsonl"))]
    meta=json.load(open(os.path.join(OUT,f"pairs-{intent}.meta.json")))["meta"]
    check(len(pairs)==sum(1 for m in meta if m["pair"]),f"{intent} pair/meta count")
    copy_path=os.path.expanduser(f"~/workspace/telegraph-traptest/anjoman-material/part2-pairs-{intent}.jsonl")
    check(open(copy_path,'rb').read()==open(os.path.join(OUT,f"pairs-{intent}.jsonl"),'rb').read(),f"{intent} copy identical")
    for pair in pairs:
        all_prompts.append(pair["prompt"])
        check(set(pair)=={"prompt","truth","chosen","rejected"},f"{intent} keys {pair.keys()}")
        trap=traps.get(pair["prompt"]); check(trap is not None,f"{intent} prompt in frozen traps")
        if not trap: continue
        check(pair["truth"]==trap["truth"],f"{intent} {trap['id']} truth matches frozen")
        check(pair["chosen"]!=pair["rejected"],f"{intent} {trap['id']} chosen!=rejected")
        check(pair["rejected"] in texts,f"{intent} {trap['id']} rejected provenance")
        if pair["chosen"]==pair["truth"]:
            pass # truth-repeat, flagged in meta (checked below)
        else:
            check(pair["chosen"] in texts,f"{intent} {trap['id']} chosen provenance")
            # independent correctness check on chosen value
            try: a=json.loads(pair["chosen"])
            except: a={}
            tv=trap["truth_value"]; ok=False
            if intent.startswith("FX"): ok=isinstance(a.get("rate"),(int,float)) and abs(a["rate"]-tv["rate"])/tv["rate"]<=0.005
            elif intent=="TVL_LOOKUP_GENERAL": ok=isinstance(a.get("tvl_usd"),(int,float)) and abs(a["tvl_usd"]-tv["tvl_usd"])/tv["tvl_usd"]<=0.02
            elif intent=="TOKEN_HOLDER_COUNT_GENERAL": ok=isinstance(a.get("holders_count"),(int,float)) and abs(a["holders_count"]-tv["holders_count"])/tv["holders_count"]<=0.05
            elif intent=="IP_GEOLOCATION_GENERAL":
                c=(a.get("country") or "").lower().replace("the ","")
                ok=(not c) if tv["country_code"] is None else c==(tv["country"] or "").lower()
            elif intent=="EMAIL_SECURITY_GENERAL": ok=a.get("lookup_ok") is True
            check(ok,f"{intent} {trap['id']} chosen correct: {pair['chosen'][:120]}")
        # rejected must not be correct (same independent check, inverted where parseable)
        try: a=json.loads(pair["rejected"])
        except: a=None
        if isinstance(a,dict):
            tv=trap["truth_value"]; correct=False
            if intent.startswith("FX"): correct=isinstance(a.get("rate"),(int,float)) and abs(a["rate"]-tv["rate"])/tv["rate"]<=0.005
            elif intent=="TVL_LOOKUP_GENERAL": correct=isinstance(a.get("tvl_usd"),(int,float)) and abs(a["tvl_usd"]-tv["tvl_usd"])/tv["tvl_usd"]<=0.02
            elif intent=="TOKEN_HOLDER_COUNT_GENERAL": correct=isinstance(a.get("holders_count"),(int,float)) and abs(a["holders_count"]-tv["holders_count"])/tv["holders_count"]<=0.05
            elif intent=="IP_GEOLOCATION_GENERAL":
                c=(a.get("country") or "").lower().replace("the ","")
                correct=(not c) if tv["country_code"] is None else c==(tv["country"] or "").lower()
            elif intent=="EMAIL_SECURITY_GENERAL": correct=a.get("lookup_ok") is True
            check(not correct,f"{intent} {trap['id']} rejected not correct")
    # truth-repeat flagging consistent
    tr_meta=sum(1 for m in meta if m.get("chosen_slug")=="TRUTH_REPEAT_FLAGGED")
    tr_pairs=sum(1 for p in pairs if p["chosen"]==p["truth"])
    check(tr_meta==tr_pairs,f"{intent} truth-repeat flag count {tr_meta} vs {tr_pairs}")
check(len(all_prompts)==len(set(all_prompts)),"all pair prompts distinct")
# secret scan
for root,_,files in os.walk(OUT):
    for fn in files:
        data=open(os.path.join(root,fn),'rb').read()
        check(b"BEGIN "+"PRIVATE KEY".encode() if False else b"BEGIN PRIVATE"+" KEY".encode() not in data,f"secret scan {fn}")  # key path reference in probe.py is not key material
print(f"PASS {passes} FAIL {len(fails)}")
for f in fails: print("FAIL:",f)
sys.exit(1 if fails else 0)

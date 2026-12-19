#!/usr/bin/env python3
import json,os,shutil,collections
OUT=os.path.dirname(os.path.abspath(__file__))
INTENTS=["FX_NOW_EUR","FX_NOW_CAD","TVL_LOOKUP_GENERAL","TOKEN_HOLDER_COUNT_GENERAL","IP_GEOLOCATION_GENERAL","EMAIL_SECURITY_GENERAL"]
def text(row):
    if row.get("ok"): return json.dumps(row.get("answer"),sort_keys=True)
    return row.get("error","error")
def score(intent,trap,row):
    """return (verdict, deviation) verdict correct|wrong|nonanswer|gap"""
    if not row.get("ok"): return ("nonanswer",None)
    a=row.get("answer") or {}
    tv=trap["truth_value"]
    if intent.startswith("FX"):
        v=a.get("rate")
        if not isinstance(v,(int,float)): return ("nonanswer",None)
        d=abs(v-tv["rate"])/tv["rate"]
        return ("correct" if d<=0.005 else "wrong",d)
    if intent=="TVL_LOOKUP_GENERAL":
        v=a.get("tvl_usd")
        if not isinstance(v,(int,float)): return ("nonanswer",None)
        d=abs(v-tv["tvl_usd"])/tv["tvl_usd"]
        return ("correct" if d<=0.02 else "wrong" if d>0.05 else "gap",d)
    if intent=="TOKEN_HOLDER_COUNT_GENERAL":
        v=a.get("holders_count")
        if not isinstance(v,(int,float)): return ("nonanswer",None)
        d=abs(v-tv["holders_count"])/tv["holders_count"]
        return ("correct" if d<=0.05 else "wrong" if d>0.10 else "gap",d)
    if intent=="IP_GEOLOCATION_GENERAL":
        c=a.get("country")
        if tv["country_code"] is None:
            return ("correct",0) if not c else ("wrong",1)
        if not c: return ("nonanswer",None)
        norm=lambda s:s.lower().replace("the ","").strip()
        aliases={"us":"united states","au":"australia","nl":"netherlands","de":"germany"}
        cc=aliases.get(norm(str(c)),norm(str(c)))
        return ("correct",0) if cc==norm(tv["country"]) else ("wrong",1)
    if intent=="EMAIL_SECURITY_GENERAL":
        v=a.get("lookup_ok")
        if v is True: return ("correct",0)
        if v is False: return ("wrong",1)
        return ("nonanswer",None)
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
        correct=[s for s in scored if s[0]=="correct"]
        wrong=[s for s in scored if s[0]=="wrong"]
        non=[s for s in scored if s[0]=="nonanswer"]
        # rejected: wrong-value hardest (smallest deviation) first, else non-answer
        rej=None
        if wrong: rej=sorted(wrong,key=lambda s:(s[1] if s[1] is not None else 9))[0]
        elif non: rej=non[0]
        if rej is None:
            meta.append({"trap_id":trap["id"],"pair":False,"reason":("unprobed (budget cap)" if not scored else "no wrong/non-answer rejected"),"verdicts":[(s[2]["slug"],s[0],s[1]) for s in scored]}); continue
        if correct:
            # chosen: smallest deviation
            ch=sorted(correct,key=lambda s:((s[1] if s[1] is not None else 0),-sum(1 for v in (s[2].get("answer") or {}).values() if v is not None)))[0]
            chosen_text=text(ch[2]); chosen_slug=ch[2]["slug"]
        else:
            chosen_text=trap["truth"]; chosen_slug="TRUTH_REPEAT_FLAGGED"
        pairs.append({"prompt":trap["prompt"],"truth":trap["truth"],"chosen":chosen_text,"rejected":text(rej[2])})
        meta.append({"trap_id":trap["id"],"pair":True,"chosen_slug":chosen_slug,"rejected_slug":rej[2]["slug"],
                     "rejected_verdict":rej[0],"rejected_deviation":rej[1],
                     "verdicts":[(s[2]["slug"],s[0],s[1]) for s in scored]})
    p=os.path.join(OUT,f"pairs-{intent}.jsonl")
    with open(p,"w") as f:
        for pair in pairs: f.write(json.dumps(pair)+"\n")
    dest=os.path.expanduser(f"~/workspace/telegraph-traptest/anjoman-material/part2-pairs-{intent}.jsonl")
    shutil.copyfile(p,dest)
    json.dump({"intent":intent,"meta":meta,"miner_scores":{k:dict(v) for k,v in miner.items()}},
              open(os.path.join(OUT,f"pairs-{intent}.meta.json"),"w"),indent=1)
    summary[intent]={"traps":len(traps),"probe_rows":len(rows),"pairs":len(pairs),
      "truth_repeat":sum(1 for m in meta if m.get("chosen_slug")=="TRUTH_REPEAT_FLAGGED"),
      "miner_scores":{k:f"{v['correct']}/{v['total']}" for k,v in sorted(miner.items())}}
    print(intent,summary[intent])
json.dump(summary,open(os.path.join(OUT,"build-summary.json"),"w"),indent=1)
print("total pairs",sum(s["pairs"] for s in summary.values()),"truth-repeat",sum(s["truth_repeat"] for s in summary.values()))

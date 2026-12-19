#!/usr/bin/env python3
import json,os,collections,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import OUT,load_traps
from scorers import score,text
# intents from traps files present, or argv
intents=sys.argv[1:] or sorted(f[6:-5] for f in os.listdir(OUT) if f.startswith("traps-") and f.endswith(".json"))
summary={}
for intent in intents:
    traps=load_traps(intent)
    rp=os.path.join(OUT,f"probe-results-{intent}.json")
    rows=json.load(open(rp))["rows"] if os.path.exists(rp) else []
    by=collections.defaultdict(list)
    for r in rows: by[r["trap_id"]].append(r)
    miner=collections.defaultdict(collections.Counter); pairs=[]; meta=[]
    for trap in traps:
        scored=[]
        for r in by.get(trap["id"],[]):
            v,d=score(trap,r); miner[r["slug"]][v]+=1; miner[r["slug"]]["total"]+=1
            scored.append((v,d,r))
        correct=[x for x in scored if x[0]=="correct"]
        wrong=[x for x in scored if x[0]=="wrong"]
        gap=[x for x in scored if x[0]=="gap"]
        non=[x for x in scored if x[0]=="nonanswer"]
        # hard negative preference: substantive wrong (long, ok) > wrong > gap > nonanswer
        def rej_key(x):
            t=text(x[2]); return (0 if x[2].get("ok") else 1, -min(len(t),800))
        rej_pool=[x for x in (wrong or gap or non) if "SpendCapRefused" not in text(x[2])]
        rej=sorted(rej_pool,key=rej_key)[0] if rej_pool else None
        if not correct or rej is None:
            meta.append({"trap_id":trap["id"],"pair":False,
              "reason":"no real correct chosen" if not correct else "no rejected",
              "verdicts":[(x[2]["slug"],x[0]) for x in scored]}); continue
        # chosen: prefer substantive length (avoid too-short), then deviation
        ch=sorted(correct,key=lambda x:(0 if len(text(x[2]))>=60 else 1, x[1] if x[1] is not None else 0, -min(len(text(x[2])),800)))[0]
        if text(ch[2])==trap["truth"] or text(ch[2])==text(rej[2]):
            meta.append({"trap_id":trap["id"],"pair":False,"reason":"chosen==truth or ==rejected"}); continue
        pairs.append({"prompt":trap["prompt"],"truth":trap["truth"],"chosen":text(ch[2]),"rejected":text(rej[2])})
        meta.append({"trap_id":trap["id"],"pair":True,"chosen_slug":ch[2]["slug"],"rejected_slug":rej[2]["slug"],
          "rejected_verdict":rej[0],"chosen_len":len(text(ch[2])),"rejected_len":len(text(rej[2])),
          "verdicts":[(x[2]["slug"],x[0]) for x in scored]})
    with open(os.path.join(OUT,f"pairs-{intent}.jsonl"),"w") as f:
        for p in pairs: f.write(json.dumps(p)+"\n")
    json.dump({"intent":intent,"meta":meta,"miner_scores":{k:dict(v) for k,v in miner.items()}},
              open(os.path.join(OUT,f"pairs-{intent}.meta.json"),"w"),indent=1)
    summary[intent]={"traps":len(traps),"probe_rows":len(rows),"pairs":len(pairs),
      "held":len(traps)-len(pairs),
      "hard_neg":sum(1 for m in meta if m.get("pair") and m.get("rejected_verdict")=="wrong"),
      "miner_scores":{k:f"{v['correct']}/{v['total']}" for k,v in sorted(miner.items())}}
    print(intent,summary[intent])
json.dump(summary,open(os.path.join(OUT,"build-summary.json"),"w"),indent=1)
print("TOTAL pairs",sum(s["pairs"] for s in summary.values()),"held",sum(s["held"] for s in summary.values()))

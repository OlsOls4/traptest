#!/usr/bin/env python3
"""Independent verifier for upload2: structural + traceability + re-score."""
import json,os,sys,hashlib,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from scorers import score,text
OUT=os.path.dirname(os.path.abspath(__file__)); UP=os.path.join(os.path.dirname(OUT),"upload2")
wave1=set(json.load(open(os.path.join(OUT,"wave1-prompts.json"))))
sel=json.load(open(os.path.join(UP,"selection.json")))["selected"]
fails=[]; total=0; seen_prompts=set()
for intent,rows in sel.items():
    pairs=[json.loads(l) for l in open(os.path.join(UP,f"upload-{intent}.jsonl"))]
    traps={t["id"]:t for t in json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]}
    probe=json.load(open(os.path.join(OUT,f"probe-results-{intent}.json")))["rows"]
    probe_texts={text(r) for r in probe}
    assert len(pairs)==len(rows),intent
    for p,m in zip(pairs,rows):
        total+=1; tid=m["trap_id"]; trap=traps[tid]
        if set(p.keys())!={"prompt","truth","chosen","rejected"}: fails.append((tid,"keys"))
        if p["prompt"]!=trap["prompt"]: fails.append((tid,"prompt mismatch trap"))
        if p["truth"]!=trap["truth"]: fails.append((tid,"truth mismatch"))
        if p["chosen"]==p["truth"]: fails.append((tid,"chosen==truth"))
        if p["chosen"]==p["rejected"]: fails.append((tid,"chosen==rejected"))
        if p["prompt"] in seen_prompts: fails.append((tid,"dup prompt in upload2"))
        seen_prompts.add(p["prompt"])
        if p["prompt"] in wave1 and not tid.startswith("rescue-"): fails.append((tid,"dup wave1 prompt"))
        if p["chosen"] not in probe_texts: fails.append((tid,"chosen not in probe rows"))
        if p["rejected"] not in probe_texts: fails.append((tid,"rejected not in probe rows"))
        # re-score chosen/rejected as synthetic rows
        for label,txt,want in [("chosen",p["chosen"],"correct"),("rejected",p["rejected"],None)]:
            try: ans=json.loads(txt)
            except Exception: ans=txt
            row={"ok":not txt.startswith(("PurchaseFailedError","RemoteDisconnected")),"answer":ans,"error":txt}
            v,d=score(trap,row)
            if label=="chosen" and v!="correct": fails.append((tid,f"chosen re-score {v}"))
            if label=="rejected" and v=="correct": fails.append((tid,"rejected re-score correct"))
print("total",total,"fails",len(fails))
for f in fails: print("FAIL",f)
sys.exit(1 if fails else 0)

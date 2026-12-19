"""Independent verifier for upload3: structural + traceability + re-score + prior-wave dedupe."""
import json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from scorers import score,text
OUT=os.path.dirname(os.path.abspath(__file__)); UP=os.path.join(os.path.dirname(OUT),"upload3")
prior=set(json.load(open(os.path.join(OUT,"prior-prompts.json"))))
sel=json.load(open(os.path.join(UP,"selection.json")))["selected"]
fails=[]; total=0; seen=set()
for intent,rows in sel.items():
    pairs=[json.loads(l) for l in open(os.path.join(UP,f"upload-{intent}.jsonl"))]
    traps={t["id"]:t for t in json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]}
    probe=json.load(open(os.path.join(OUT,f"probe-results-{intent}.json")))["rows"]
    probe_texts={text(r) for r in probe}
    assert len(pairs)==len(rows),intent
    for p,m in zip(pairs,rows):
        total+=1; tid=m["trap_id"]; trap=traps[tid]
        if set(p.keys())!={"prompt","truth","chosen","rejected"}: fails.append((tid,"keys"))
        if p["prompt"]!=trap["prompt"]: fails.append((tid,"prompt mismatch"))
        if p["truth"]!=trap["truth"]: fails.append((tid,"truth mismatch"))
        if p["chosen"]==p["truth"]: fails.append((tid,"chosen==truth"))
        if p["chosen"]==p["rejected"]: fails.append((tid,"chosen==rejected"))
        if p["prompt"] in seen: fails.append((tid,"dup prompt upload3"))
        seen.add(p["prompt"])
        if p["prompt"] in prior: fails.append((tid,"dup wave1/2 prompt"))
        if p["chosen"] not in probe_texts: fails.append((tid,"chosen not in probe rows"))
        if p["rejected"] not in probe_texts: fails.append((tid,"rejected not in probe rows"))
        if "SpendCapRefused" in p["rejected"]: fails.append((tid,"spendcap rejected"))
        for label,txt in [("chosen",p["chosen"]),("rejected",p["rejected"])]:
            try: ans=json.loads(txt)
            except Exception: ans=txt
            row={"ok":not txt.startswith(("PurchaseFailedError","RemoteDisconnected","IncompleteRead")),"answer":ans,"error":txt}
            v,d=score(trap,row)
            if label=="chosen" and v!="correct": fails.append((tid,f"chosen re-score {v}"))
            if label=="rejected" and v=="correct": fails.append((tid,"rejected re-score correct"))
print("total",total,"fails",len(fails))
for f in fails: print("FAIL",f)
sys.exit(1 if fails else 0)

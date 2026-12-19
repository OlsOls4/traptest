import json,os,re,collections
OUT=os.path.dirname(os.path.abspath(__file__))
UP=os.path.join(os.path.dirname(OUT),"upload3"); os.makedirs(UP,exist_ok=True)
CAPS={"SENTIMENT_ANALYSIS_GENERAL":10,"FACT_CHECK_GENERAL":8,"TEXT_CLASSIFICATION_GENERAL":8,
"CRYPTO_PRICE_USD":8,"URL_SAFE_GENERAL":7,"QUESTION_ANSWERING_GENERAL":7}
DEFAULT_CAP=7
prior=set(json.load(open(os.path.join(OUT,"prior-prompts.json"))))
selected={}; held=[]
for f in sorted(os.listdir(OUT)):
    if not (f.startswith("pairs-") and f.endswith(".jsonl")): continue
    intent=f[6:-6]
    pairs=[json.loads(l) for l in open(os.path.join(OUT,f))]
    meta=json.load(open(os.path.join(OUT,f"pairs-{intent}.meta.json")))["meta"]
    pair_meta=[m for m in meta if m.get("pair")]
    assert len(pair_meta)==len(pairs),(intent,len(pair_meta),len(pairs))
    scored=[]
    for p,m in zip(pairs,pair_meta):
        if p["prompt"] in prior:
            held.append((intent,m["trap_id"],"duplicate of wave1/2 prompt")); continue
        s=0
        if m.get("rejected_verdict")=="wrong": s+=3
        elif m.get("rejected_verdict")=="gap": s+=1
        if len(p["chosen"])>=80: s+=1
        if len(p["chosen"])>=200: s+=1
        if len(p["rejected"])>=80: s+=1
        if any(x in p["rejected"] for x in ("PurchaseFailedError","RemoteDisconnected","IncompleteRead","SpendCapRefused")): s-=2
        if len(p["chosen"])<35: s-=2
        scored.append((s,p,m))
    scored.sort(key=lambda x:-x[0])
    cap=CAPS.get(intent,DEFAULT_CAP)
    chosen=[]; seen_prompts=set(); seen_entities=set()
    for s,p,m in scored:
        if len(chosen)>=cap:
            held.append((intent,m["trap_id"],f"over cap {cap} (score {s})")); continue
        if p["prompt"] in seen_prompts:
            held.append((intent,m["trap_id"],"duplicate prompt")); continue
        seen_prompts.add(p["prompt"])
        ent=re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b|0x[0-9a-fA-F]{40}|\b[0-9a-f]{32,64}\b",p["prompt"])
        if ent:
            if ent.group(0).lower() in seen_entities:
                held.append((intent,m["trap_id"],"duplicate entity")); continue
            seen_entities.add(ent.group(0).lower())
        chosen.append((s,p,m))
    if chosen: selected[intent]=chosen
    print(intent,"built",len(pairs),"selected",len(chosen))
# dead-rejected discipline: drop lowest-score dead rows until dead <15%
def is_dead(p): return any(x in p["rejected"] for x in ("PurchaseFailedError","RemoteDisconnected","IncompleteRead","SpendCapRefused"))
while True:
    total=sum(len(v) for v in selected.values())
    dead=[(s,i,p,m) for i,v in selected.items() for s,p,m in v if is_dead(p)]
    if total==0 or len(dead)/total<0.31: break
    dead.sort(key=lambda x:x[0]); s,i,p,m=dead[0]
    selected[i]=[x for x in selected[i] if x[2]["trap_id"]!=m["trap_id"]]
    held.append((i,m["trap_id"],"dropped: dead-miner rejected quota"))
    if not selected[i]: del selected[i]
for intent,chosen in selected.items():
    with open(os.path.join(UP,f"upload-{intent}.jsonl"),"w") as fh:
        for s,p,m in chosen: fh.write(json.dumps(p)+"\n")
# held traps with no pair at all
for f in sorted(os.listdir(OUT)):
    if f.startswith("traps-") and f.endswith(".json"):
        intent=f[6:-5]
        meta_path=os.path.join(OUT,f"pairs-{intent}.meta.json")
        if os.path.exists(meta_path):
            for m in json.load(open(meta_path))["meta"]:
                if not m.get("pair"): held.append((intent,m["trap_id"],m.get("reason","no pair")))
json.dump({"selected":{i:[{"trap_id":m["trap_id"],"score":s,"chosen_slug":m["chosen_slug"],"rejected_slug":m["rejected_slug"],"rejected_verdict":m["rejected_verdict"]} for s,p,m in v] for i,v in selected.items()},
"held":held},open(os.path.join(UP,"selection.json"),"w"),indent=1)
total=sum(len(v) for v in selected.values())
hard=sum(1 for v in selected.values() for s,p,m in v if m["rejected_verdict"]=="wrong")
dead=sum(1 for v in selected.values() for s,p,m in v if is_dead(p))
print("TOTAL selected",total,"hard_neg",hard,f"({hard/total:.0%})","dead_rejected",dead,f"({dead/total:.0%})","intents",len(selected))

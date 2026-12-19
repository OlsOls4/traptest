import json,os,hashlib,collections
OUT=os.path.dirname(os.path.abspath(__file__))
UP=os.path.join(os.path.dirname(OUT),"upload2"); os.makedirs(UP,exist_ok=True)
CAPS={"DNS_RECORD_LOOKUP_GENERAL":5,"CVE_LOOKUP_CVSS":7,"STOCK_PRICE_US_EQUITY":7,"SSL_VERIFICATION_CERT":5,
"GAS_PRICE_GENERAL":6,"EMAIL_SECURITY_GENERAL":6,"WALLET_BALANCE_CHECK_GENERAL":6,
"FACT_CHECK_GENERAL":10,"ONCHAIN_TX_LOOKUP_GENERAL":10,"SENTIMENT_ANALYSIS_GENERAL":10,
"TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL":10,"IP_GEOLOCATION_GENERAL":8,"ACADEMIC_SEARCH_GENERAL":7,"LIQUIDITY_DEPTH_VERIFY_GENERAL":7,"URL_SCAN_VERDICT":7,"TOKEN_HOLDER_COUNT_GENERAL":10}
DEFAULT_CAP=7
wave1=set(json.load(open(os.path.join(OUT,"wave1-prompts.json"))))
# also upload1 prompts (subset) - wave1 all prompts is stricter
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
        if p["prompt"] in wave1 and not m["trap_id"].startswith("rescue-"):
            held.append((intent,m["trap_id"],"duplicate of wave1 prompt")); continue
        s=0
        if m.get("rejected_verdict")=="wrong": s+=3
        elif m.get("rejected_verdict")=="gap": s+=1
        if len(p["chosen"])>=80: s+=1
        if len(p["chosen"])>=200: s+=1
        if len(p["rejected"])>=80: s+=1
        if "PurchaseFailedError" in p["rejected"] or "RemoteDisconnected" in p["rejected"]: s-=2
        if len(p["chosen"])<35: s-=2
        scored.append((s,p,m))
    scored.sort(key=lambda x:-x[0])
    cap=CAPS.get(intent,DEFAULT_CAP)
    chosen=[]; seen_templates=set(); seen_slugs=collections.Counter(); seen_prompts=set(); seen_entities=set()
    for s,p,m in scored:
        if len(chosen)>=cap:
            held.append((intent,m["trap_id"],f"over cap {cap} (score {s})")); continue
        if p["prompt"] in seen_prompts:
            held.append((intent,m["trap_id"],"duplicate prompt")); continue
        seen_prompts.add(p["prompt"])
        import re as _re
        ent=_re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b|0x[0-9a-fA-F]{40}|\b[0-9a-f]{32,64}\b",p["prompt"])
        if ent:
            if ent.group(0).lower() in seen_entities:
                held.append((intent,m["trap_id"],"duplicate entity")); continue
            seen_entities.add(ent.group(0).lower())
        tmpl=" ".join(p["prompt"].lower().split()[:5])
        # soft diversity: skip if template seen 3+ times and score low
        if list(seen_templates).count(tmpl)>=3 and s<3:
            held.append((intent,m["trap_id"],"template diversity")); continue
        seen_templates.add(tmpl); chosen.append((s,p,m))
    if chosen:
        selected[intent]=chosen
        with open(os.path.join(UP,f"upload-{intent}.jsonl"),"w") as fh:
            for s,p,m in chosen: fh.write(json.dumps(p)+"\n")
    print(intent,"built",len(pairs),"selected",len(chosen))
json.dump({"selected":{i:[{"trap_id":m["trap_id"],"score":s,"chosen_slug":m["chosen_slug"],"rejected_slug":m["rejected_slug"],"rejected_verdict":m["rejected_verdict"]} for s,p,m in v] for i,v in selected.items()},
"held":held},open(os.path.join(UP,"selection.json"),"w"),indent=1)
total=sum(len(v) for v in selected.values())
hard=sum(1 for v in selected.values() for s,p,m in v if m["rejected_verdict"]=="wrong")
dead=sum(1 for v in selected.values() for s,p,m in v if "PurchaseFailedError" in p["rejected"] or "RemoteDisconnected" in p["rejected"])
print("TOTAL selected",total,"hard_neg",hard,"dead_rejected",dead)

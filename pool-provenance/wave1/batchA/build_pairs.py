import json, os, re, math
OUT=os.path.dirname(os.path.abspath(__file__))
INTENTS=["CVE_LOOKUP_CVSS","TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL","WALLET_BALANCE_CHECK_GENERAL","DNS_RECORD_LOOKUP_GENERAL"]
def find(ans,key):
    if isinstance(ans,dict):
        if key in ans: return ans[key]
        for v in ans.values():
            r=find(v,key)
            if r is not None: return r
    return None
def text_of(ans):
    return json.dumps(ans).lower() if ans is not None else ""
def notfound(ans):
    t=text_of(ans)
    return any(p in t for p in ["not found","not_found","no such","does not exist","doesn't exist","no record found","unknown cve","no cve","not a token","no token","invalid token","no contract","no published","no vulnerability record","not_found"])
def num(v):
    if isinstance(v,bool): return None
    if isinstance(v,(int,float)): return float(v)
    if isinstance(v,str):
        m=re.search(r"-?\d[\d,]*\.?\d*(?:[eE][+-]?\d+)?",v.replace(",",""))
        return float(m.group()) if m else None
    return None
def score_row(intent,trap,row):
    """returns (correct:bool, rank:float higher=better, rendered:str, detail)"""
    ans=row.get("answer"); tv=trap["truth_value"]
    if not row.get("ok"):
        return False,-10,"No answer was returned for this query.","error"
    if intent=="CVE_LOOKUP_CVSS":
        cve=trap["params"]["cve_id"]; s=num(find(ans,"cvss_score")); sev=find(ans,"severity")
        sev=str(sev).upper() if sev else None
        if not tv["found"]:
            if notfound(ans) and (s is None or s==0):
                return True,2,f"{cve} was not found; it has no CVSS score or severity.","notfound-correct"
            return False,0,f"{cve} has a CVSS v3.1 base score of {s:g} ({sev})." if s is not None else f"No CVSS score was reported for {cve}.","invented-score"
        if s is None:
            if notfound(ans): return False,-1,f"{cve} was not found; it has no CVSS score or severity.","false-notfound"
            if sev: return False,-3,f"No CVSS score was reported for {cve}; its severity was reported as {sev}.","severity-only"
            return False,-2,f"No CVSS score was reported for {cve}.","missing"
        rendered=f"{cve} has a CVSS v3.1 base score of {s:g} ({sev})." if sev else f"{cve} has a CVSS v3.1 base score of {s:g}."
        if abs(s-tv["cvss_score"])<=0.05 and sev==tv["severity"]: return True,2,rendered,"exact"
        if abs(s-tv["cvss_score"])<=0.05: return False,1,rendered,"score-only"
        return False,-5-abs(s-tv["cvss_score"]),rendered,f"wrong-score err={abs(s-tv['cvss_score']):.1f}"
    if intent in ("TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL","WALLET_BALANCE_CHECK_GENERAL"):
        key="total_supply" if "SUPPLY" in intent else "balance"
        v=num(find(ans,key)); truth=tv.get(key)
        label=trap["id"]
        if truth is None:
            if notfound(ans):
                return True,2,"There is no ERC-20 token at that address; it has no total supply to report.","notfound-correct"
            if v is None: return False,-2,"No total supply value was reported.","missing"
            return False,-5,f"The total supply is {v:,.2f} whole tokens.","invented-supply"
        unit="whole tokens" if key=="total_supply" else tv.get("unit","")
        if v is None:
            if notfound(ans): return False,-1,"It was not found; no value was reported.","false-notfound"
            return False,-2,"No value was reported.","missing"
        rendered=(f"The total supply of {label} is {v:,.2f} whole tokens." if key=="total_supply"
                  else f"The balance is {v:,.6f} {unit} (whole units).")
        if truth==0:
            return (abs(v)<=1e-6), (2 if abs(v)<=1e-6 else -5-math.log10(abs(v)+1)), rendered, f"zero-truth v={v}"
        rel=abs(v-truth)/abs(truth)
        return rel<=0.005, (2-rel if rel<=0.005 else -5-math.log10(rel+1e-12)), rendered, f"rel_err={rel:.4%}"
    if intent=="DNS_RECORD_LOOKUP_GENERAL":
        v=find(ans,"has_record")
        if isinstance(v,str): v={"true":True,"yes":True,"1":True,"false":False,"no":False,"0":False}.get(v.strip().lower())
        if isinstance(v,(int,float)) and not isinstance(v,bool): v=bool(v)
        name,typ=trap["params"]["name"],trap["params"]["record_type"]
        if v is None:
            t=text_of(ans)
            if "no record" in t or "does not have" in t or "not found" in t: v=False
            elif "has_record" in t: pass
        if v is None: return False,-2,f"No clear yes/no answer was reported for whether {name} has a {typ} record.","missing"
        rendered=f"{'Yes' if v else 'No'} — {name} {'has' if v else 'does not have'} a DNS {typ} record."
        # append record values if miner gave them
        recs=find(ans,"records") or find(ans,"answers") or find(ans,"record_values") or find(ans,"values")
        if v and isinstance(recs,list) and recs: rendered+=" Record(s): "+"; ".join(str(x)[:80] for x in recs[:3])+"."
        return v==tv["has_record"], (2 if v==tv["has_record"] else -5), rendered, f"has={v}"
    raise ValueError(intent)

summary={}
for intent in INTENTS:
    traps=json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]
    rows=json.load(open(os.path.join(OUT,f"probe-results-{intent}.json")))["rows"]
    pairs=[]; flags=[]; miner_scores={}
    for trap in traps:
        scored=[]
        for row in [r for r in rows if r["trap_id"]==trap["id"]]:
            correct,rank,rendered,detail=score_row(intent,trap,row)
            scored.append({**row,"correct":correct,"rank":rank,"rendered":rendered,"detail":detail})
            ms=miner_scores.setdefault(row["miner_slug"],{"correct":0,"total":0})
            ms["total"]+=1; ms["correct"]+=int(correct)
        corrects=[s for s in scored if s["correct"]]
        wrongs=[s for s in scored if not s["correct"] and s["rank"]>-10]  # prefer real wrong answers over errors
        if not wrongs: wrongs=[s for s in scored if not s["correct"]]
        if corrects and wrongs:
            chosen=max(corrects,key=lambda s:s["rank"]); rejected=min(wrongs,key=lambda s:s["rank"])
            if chosen["rendered"]!=rejected["rendered"]:
                pairs.append({"prompt":trap["prompt"],"truth":trap["truth"],"chosen":chosen["rendered"],"rejected":rejected["rendered"],
                              "_meta":{"trap_id":trap["id"],"chosen_miner":chosen["miner_slug"],"rejected_miner":rejected["miner_slug"],"rejected_detail":rejected["detail"]}})
            else: flags.append(f"{trap['id']}: chosen==rejected text, skipped")
        elif corrects and not wrongs:
            flags.append(f"{trap['id']}: all miners correct, no honest rejected — no pair")
        elif wrongs and not corrects:
            rejected=min(wrongs,key=lambda s:s["rank"])
            pairs.append({"prompt":trap["prompt"],"truth":trap["truth"],"chosen":trap["truth"],"rejected":rejected["rendered"],
                          "_meta":{"trap_id":trap["id"],"chosen_miner":"TRUTH-REPEAT (flagged)","rejected_miner":rejected["miner_slug"],"rejected_detail":rejected["detail"]}})
            flags.append(f"{trap['id']}: no miner correct — TRUTH-REPEAT chosen (flagged), rejected from {rejected['miner_slug']}")
        else:
            flags.append(f"{trap['id']}: no usable answers — no pair")
    # strip _meta into sidecar, pairs file is clean 4-field
    meta=[p.pop("_meta") for p in pairs]
    with open(os.path.join(OUT,f"pairs-{intent}.jsonl"),"w") as f:
        for p in pairs: f.write(json.dumps(p)+"\n")
    json.dump({"pairs_meta":meta,"flags":flags,"miner_scores":miner_scores},open(os.path.join(OUT,f"pairs-{intent}.meta.json"),"w"),indent=2)
    spend=sum(r.get("cost_counted_usd",0) for r in rows)
    summary[intent]={"pairs":len(pairs),"traps":len(traps),"miner_scores":miner_scores,"flags":flags,"spend_counted":round(spend,2),"probe_rows":len(rows)}
    print(intent,summary[intent])
json.dump(summary,open(os.path.join(OUT,"build-summary.json"),"w"),indent=2)

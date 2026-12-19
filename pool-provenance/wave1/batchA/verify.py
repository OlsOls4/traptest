# Independent verification: separate parsing/scoring path from build_pairs.py.
import json, os, re, sys
OUT=os.path.dirname(os.path.abspath(__file__))
INTENTS=["CVE_LOOKUP_CVSS","TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL","WALLET_BALANCE_CHECK_GENERAL","DNS_RECORD_LOOKUP_GENERAL"]
errors=[]; total_spend=0; report={}
def flat(ans,prefix=""):
    out={}
    if isinstance(ans,dict):
        for k,v in ans.items(): out.update(flat(v,prefix+k+"."))
    else: out[prefix[:-1]]=ans
    return out
def get(ans,key):
    for k,v in flat(ans).items():
        if k.split(".")[-1]==key: return v
    return None
def asnum(v):
    try: return float(str(v).replace(",",""))
    except Exception: return None
def verdict(intent,trap,ans,ok):
    if not ok: return False
    tv=trap["truth_value"]; blob=json.dumps(ans).lower()
    nf=any(x in blob for x in ["not found","does not exist","no such","no published","no vulnerability record","no contract","not a token","not_found"])
    if intent=="CVE_LOOKUP_CVSS":
        if not tv["found"]: return nf and asnum(get(ans,"cvss_score")) in (None,0.0)
        s=asnum(get(ans,"cvss_score"))
        return s is not None and abs(s-tv["cvss_score"])<0.051 and str(get(ans,"severity")).upper()==tv["severity"]
    if intent=="DNS_RECORD_LOOKUP_GENERAL":
        v=get(ans,"has_record")
        if isinstance(v,str): v=v.lower() in ("true","yes","1")
        return bool(v)==tv["has_record"] if v is not None else False
    key="total_supply" if "SUPPLY" in intent else "balance"
    truth=tv.get(key); v=asnum(get(ans,key))
    if truth is None: return nf
    if v is None: return False
    if truth==0: return abs(v)<=1e-6
    return abs(v-truth)/abs(truth)<=0.005
for intent in INTENTS:
    traps={t["prompt"]:t for t in json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]}
    rows=json.load(open(os.path.join(OUT,f"probe-results-{intent}.json")))["rows"]
    meta=json.load(open(os.path.join(OUT,f"pairs-{intent}.meta.json")))
    pairs=[json.loads(l) for l in open(os.path.join(OUT,f"pairs-{intent}.jsonl")) if l.strip()]
    spend=sum(r.get("cost_counted_usd",0) for r in rows); total_spend+=spend
    if len({p["prompt"] for p in pairs})!=len(pairs): errors.append(f"{intent}: duplicate prompts")
    if len(pairs)!=len(meta["pairs_meta"]): errors.append(f"{intent}: pair/meta count mismatch")
    for p,m in zip(pairs,meta["pairs_meta"]):
        if set(p.keys())!={"prompt","truth","chosen","rejected"}: errors.append(f"{intent} {m['trap_id']}: fields {set(p.keys())}")
        trap=traps.get(p["prompt"])
        if not trap: errors.append(f"{intent} {m['trap_id']}: prompt not in frozen traps"); continue
        if p["truth"]!=trap["truth"]: errors.append(f"{intent} {m['trap_id']}: truth mismatch vs frozen")
        if p["chosen"]==p["rejected"]: errors.append(f"{intent} {m['trap_id']}: chosen==rejected")
        # rejected must correspond to a real probe row that is incorrect
        rej=[r for r in rows if r["trap_id"]==m["trap_id"] and r["miner_slug"]==m["rejected_miner"]]
        if not rej: errors.append(f"{intent} {m['trap_id']}: rejected miner row missing")
        elif verdict(intent,trap,rej[0].get("answer"),rej[0].get("ok")): errors.append(f"{intent} {m['trap_id']}: rejected is actually CORRECT")
        if "TRUTH-REPEAT" in m["chosen_miner"]:
            if p["chosen"]!=p["truth"]: errors.append(f"{intent} {m['trap_id']}: truth-repeat chosen != truth")
        else:
            cho=[r for r in rows if r["trap_id"]==m["trap_id"] and r["miner_slug"]==m["chosen_miner"]]
            if not cho: errors.append(f"{intent} {m['trap_id']}: chosen miner row missing")
            elif not verdict(intent,trap,cho[0].get("answer"),cho[0].get("ok")): errors.append(f"{intent} {m['trap_id']}: chosen is NOT correct")
    report[intent]={"pairs":len(pairs),"probe_rows":len(rows),"spend_counted":round(spend,2),
                    "truth_repeats":sum(1 for m in meta["pairs_meta"] if "TRUTH-REPEAT" in m["chosen_miner"])}
    # copy check
    copy=os.path.expanduser(f"~/workspace/telegraph-traptest/anjoman-material/part2-pairs-{intent}.jsonl")
    if os.path.exists(copy):
        if open(copy).read()!=open(os.path.join(OUT,f"pairs-{intent}.jsonl")).read(): errors.append(f"{intent}: anjoman copy differs")
    else: errors.append(f"{intent}: anjoman copy missing")
    # secret scan
    for fn in [f"pairs-{intent}.jsonl",f"probe-results-{intent}.json",f"traps-{intent}.json"]:
        txt=open(os.path.join(OUT,fn)).read()
        if re.search(r"\b[0-9a-fA-F]{64}\b",txt) and "sha256" not in fn:
            # allow tx-like hashes only if labelled; flag for manual check
            for mm in re.finditer(r"\b[0-9a-fA-F]{64}\b",txt):
                ctx=txt[max(0,mm.start()-40):mm.start()]
                if "sha256" not in ctx and "signal_hash" not in ctx and "verification" not in ctx: errors.append(f"{intent} {fn}: possible secret hex near {ctx!r}")
if total_spend>1.50: errors.append(f"total counted spend {total_spend} > cap 1.50")
print(json.dumps({"report":report,"total_spend_counted":round(total_spend,2),"errors":errors},indent=2))
sys.exit(1 if errors else 0)

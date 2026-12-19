import json,re
def flat(a): return json.dumps(a,sort_keys=True) if a is not None else ""
def text(row):
    return flat(row.get("answer")) if row.get("ok") else row.get("error","error")
def find_num(a,keys):
    if isinstance(a,dict):
        for k in keys:
            for kk,v in a.items():
                if kk.lower()==k.lower():
                    if isinstance(v,(int,float)) and not isinstance(v,bool): return float(v)
                    if isinstance(v,str):
                        m=re.search(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?",v.replace(",",""))
                        if m: return float(m.group())
        for v in a.values():
            r=find_num(v,keys)
            if r is not None: return r
    if isinstance(a,list):
        for v in a:
            r=find_num(v,keys)
            if r is not None: return r
    return None
def all_nums(a):
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?",flat(a).replace(",",""))]
def bool_fields(a):
    out={}
    if isinstance(a,dict):
        for k,v in a.items():
            if isinstance(v,bool): out[k.lower()]=v
            else: out.update(bool_fields(v))
    elif isinstance(a,list):
        for v in a: out.update(bool_fields(v))
    return out
def score(trap,row):
    """return (verdict, deviation) verdict correct|wrong|gap|nonanswer"""
    if not row.get("ok"): return ("nonanswer",None)
    a=row.get("answer"); tv=trap.get("truth_value") or {}; kind=trap.get("kind"); s=flat(a).lower()
    if kind=="numeric":
        v=None
        bg=find_num(a,["balance_gwei"])
        if bg is not None and "balance_eth" in (tv.get("keys") or []): v=bg/1e9
        bw=find_num(a,["balance_wei","wei"])
        if v is None and bw is not None and "balance_eth" in (tv.get("keys") or []): v=bw/1e18
        if v is None: v=find_num(a,tv.get("keys") or ["value","price","result"])
        if v is not None and "effective_balance" in (tv.get("keys") or []) and v>1e6: v=v/1e9
        if v is None:
            # fall back: any number close?
            cands=all_nums(a)
            if not cands: return ("nonanswer",None)
            v=min(cands,key=lambda x:abs(x-tv["value"]))
            # only accept fallback if clearly the value (within tol) else nonanswer-ish wrong if single number
            if len(cands)>6: 
                d=abs(v-tv["value"]); tol=max(tv.get("tol_abs",0),abs(tv["value"])*tv.get("tol_rel",0.02))
                return ("correct",d) if d<=tol else ("nonanswer",None)
        d=abs(v-tv["value"]); tol=max(tv.get("tol_abs",0),abs(tv["value"])*tv.get("tol_rel",0.02))
        if d<=tol: return ("correct",d)
        if d<=tol*2.5: return ("gap",d)
        return ("wrong",d)
    if kind=="notfound":
        if any(w in s for w in ["not found","no such","invalid","unknown","not listed","no price","does not exist","not_found","unrecognized","no data"]):
            # but if it also gives a numeric price field, wrong
            v=find_num(a,["price_usd","price","close"])
            if v is not None and v>0: return ("wrong",1)
            return ("correct",0)
        v=find_num(a,["price_usd","price","close","value"])
        return ("wrong",1) if v is not None else ("nonanswer",None)
    if kind=="exact_ints":
        clean=flat(a).replace(",","").replace("_","")
        vals=tv["values"]
        present=[v in clean for v in vals]
        # also scientific/float representation check
        if all(present): return ("correct",0)
        if any(present): return ("gap",0.5)
        # numeric close within 0.1% counts gap (latest-block near miss), else wrong if numbers present
        nums=all_nums(a)
        if not nums: return ("nonanswer",None)
        for v in vals:
            fv=float(v)
            if fv!=0 and any(abs(n-fv)/abs(fv)<0.001 for n in nums): return ("gap",0.5)
        return ("wrong",1)
    if kind=="label":
        exp=tv["expected"].lower()
        # explicit status/verdict field first
        cand=None
        if isinstance(a,dict):
            for k in ["status","verdict","label","result","classification","sentiment"]:
                if isinstance(a.get(k),str): cand=a[k].strip().lower().replace(" ","_"); break
        if cand is None:
            for lab in tv.get("labels",[exp]):
                if lab.lower() in s: cand=lab.lower(); break
        if cand is None: return ("nonanswer",None)
        return ("correct",0) if cand==exp else ("wrong",1)
    if kind in ("bool_safe","bool_malicious","bool_accurate","bool_valid","bool_listed"):
        exp=tv["expected"]
        bf=bool_fields(a)
        # map field names to proposition
        pos_keys={"bool_safe":["safe","is_safe","trusted"],"bool_malicious":["malicious","is_malicious","known_malware","malware","threat"],
                  "bool_accurate":["accurate","is_accurate","within_2c","correct"],"bool_valid":["valid","certificate_valid","is_valid","trusted","has_record"],
                  "bool_listed":["listed","sanctioned","is_listed","match","matched"]}[kind]
        neg_keys={"bool_safe":["malicious","phishing","unsafe","harmful"],"bool_malicious":["safe","benign","clean"],
                  "bool_accurate":["inaccurate"],"bool_valid":["expired","invalid"],"bool_listed":["clear","not_listed"]}[kind]
        for k in pos_keys:
            if k in bf: return ("correct",0) if bf[k]==exp else ("wrong",1)
        for k in neg_keys:
            if k in bf: return ("correct",0) if bf[k]!=exp else ("wrong",1)
        # verdict string
        verdict=None
        if isinstance(a,dict):
            for k in ["verdict","result","status","classification","risk","threat_level","safety"]:
                if isinstance(a.get(k),str): verdict=a[k].lower(); break
        hay=verdict or s
        if kind=="bool_safe":
            if any(w in hay for w in ["phishing","malware","unsafe","harmful","not safe","dangerous","unwanted"]): got=False
            elif any(w in hay for w in ["safe","benign","legitimate","trusted","clean"]): got=True
            else: return ("nonanswer",None)
        elif kind=="bool_malicious":
            if any(w in hay for w in ["not malicious","benign","clean","no threat","not known","no matches","not found","unknown"]): got=False
            elif any(w in hay for w in ["malicious","malware","c2","botnet","threat","eicar","test signature"]): got=True
            else: return ("nonanswer",None)
        elif kind=="bool_accurate":
            if any(w in hay for w in ["inaccurate","not accurate","outside","false"]): got=False
            elif any(w in hay for w in ["accurate","within","true"]): got=True
            else: return ("nonanswer",None)
        elif kind=="bool_valid":
            if any(w in hay for w in ["invalid","expired","not valid","untrusted","self-signed","self signed","false"]): got=False
            elif any(w in hay for w in ["valid","trusted","true"]): got=True
            else: return ("nonanswer",None)
        else:
            if any(w in hay for w in ["not listed","no match","clear","not sanctioned","false"]): got=False
            elif any(w in hay for w in ["listed","sanctioned","match","true"]): got=True
            else: return ("nonanswer",None)
        return ("correct",0) if got==exp else ("wrong",1)
    if kind=="contains":
        for group in tv.get("must_any",[]):
            if all(re.search(rf"\b{re.escape(str(x))}\b",flat(a)) for x in group):
                return ("correct",0)
        return ("wrong",1) if all_nums(a) else ("nonanswer",None)
    if kind=="ip_private":
        if isinstance(a,dict) and not a.get("country") and not a.get("city"): return ("correct",0)
        if any(w in s for w in ["private","rfc1918","documentation","reserved"]): return ("correct",0)
        return ("wrong",1)
    if kind=="contains_any":
        ok=all(x.lower() in s for x in tv.get("must_all",[]))
        return ("correct",0) if ok else ("wrong",1)
    if kind=="contains_title":
        title=tv["title"].lower()
        words=[w for w in re.findall(r"[a-z0-9]+",title) if len(w)>3]
        hit=sum(1 for w in words if w in s)
        if words and hit/len(words)>=0.7: return ("correct",0)
        if hit==0: return ("nonanswer",None) if len(s)<40 else ("wrong",1)
        return ("gap",0.5)
    if kind=="cve":
        if tv.get("score") is None:
            if any(w in s for w in ["not found","no such","invalid","rejected","does not exist","not_found","no cvss","unassigned"]): return ("correct",0)
            v=find_num(a,["cvss_score","score","base_score"])
            return ("wrong",1) if v is not None else ("nonanswer",None)
        v=find_num(a,["cvss_v3_score","cvss_score","base_score","score","cvss"])
        if v is None: return ("nonanswer",None)
        d=abs(v-tv["score"])
        return ("correct",d) if d<=0.11 else ("gap",d) if d<=0.6 else ("wrong",d)
    if kind=="dns":
        exp=[str(x).lower().rstrip(".") for x in tv.get("values",[])]
        if not exp:
            if any(w in s for w in ["nxdomain","not found","no record","no such","does not exist","empty","no answer"]): return ("correct",0)
            return ("wrong",1) if len(s)>30 else ("nonanswer",None)
        hit=sum(1 for e in exp if e in s)
        if hit==len(exp): return ("correct",0)
        if hit>0: return ("gap",0.5)
        return ("wrong",1) if len(s)>20 else ("nonanswer",None)
    if kind=="tx":
        status=None
        if isinstance(a,dict) and isinstance(a.get("status"),str): status=a["status"].lower()
        if status not in ("confirmed","reverted","pending","not_found"):
            for cand in ["not_found","not found","reverted","confirmed","pending","success","failed"]:
                if cand in s: status={"not found":"not_found","success":"confirmed","failed":"reverted"}.get(cand,cand); break
        if status is None: return ("nonanswer",None)
        if status!=tv["status"]: return ("wrong",1)
        if tv["status"]=="not_found": return ("correct",0)
        blk=find_num(a,["block_number","blocknumber","block"])
        if blk is not None and tv.get("block_number") and int(blk)!=tv["block_number"]: return ("wrong",1)
        return ("correct",0)
    if kind=="fact":
        verdict=None
        if isinstance(a,dict) and isinstance(a.get("verdict"),str): verdict=a["verdict"].strip().lower()
        if verdict is None:
            for cand in ["mostly true","mostly false","misleading","unverified","mixed","true","false"]:
                if cand in s: verdict=cand; break
        if verdict is None: return ("nonanswer",None)
        exp=tv["verdict"].lower()
        ok={"true":["true","mostly true"],"false":["false","mostly false"],
            "mostly false":["mostly false","misleading","mixed","false"],
            "mostly true":["mostly true","true","mixed"],
            "misleading":["misleading","mostly false","mixed"]}[exp]
        bad={"true":["false","mostly false","misleading"],"false":["true","mostly true"],
             "mostly false":["true","mostly true"],"mostly true":["false","mostly false"],
             "misleading":["true","mostly true"]}[exp]
        return ("correct",0) if verdict in ok else ("wrong",1) if verdict in bad else ("gap",0.5)
    if kind=="sentiment":
        lab=None
        if isinstance(a,dict) and isinstance(a.get("sentiment"),str): lab=a["sentiment"].strip().lower()
        if lab is None:
            for cand in ["positive","negative","neutral","mixed"]:
                if cand in s: lab=cand; break
        if lab is None: return ("nonanswer",None)
        exp=tv["sentiment"].lower()
        if lab==exp: return ("correct",0)
        if exp=="mixed" and lab in ("positive","negative"): return ("gap",0.5)
        return ("wrong",1)
    raise ValueError(kind)

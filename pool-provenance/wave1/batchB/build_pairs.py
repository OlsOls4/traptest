#!/usr/bin/env python3
import json, os, re, hashlib
from decimal import Decimal
OUT=os.path.dirname(os.path.abspath(__file__))
INTENTS=["CRYPTO_TRANSFER_VERIFY_GENERAL","CROSS_CHAIN_STATE_VERIFY_GENERAL","GAS_PRICE_GENERAL","SSL_VERIFICATION_CERT"]

def textify(ans):
    if ans is None: return ""
    if isinstance(ans,str): return ans
    if isinstance(ans,dict):
        for k in ("answer","summary","result","text","message","reason"):
            v=ans.get(k)
            if isinstance(v,str) and len(v)>20:
                extra={kk:vv for kk,vv in ans.items() if kk not in (k,"licensing","receipt","sources","source","checked_at") and isinstance(vv,(str,int,float,bool))}
                return v+(" | "+json.dumps(extra,sort_keys=True) if extra else "")
        clean={k:v for k,v in ans.items() if k not in ("licensing","receipt")}
        return json.dumps(clean,sort_keys=True)
    return json.dumps(ans,sort_keys=True)

def norm(s): return s.lower().replace(",","").replace("_"," ")

def score_crypto(trap,text):
    t=norm(text); tr=trap["truth"]; pts=0; maxpts=0; notes=[]
    if tr["status"] in ("not_found","not_found_on_ethereum"):
        ok=bool(re.search(r"not found|does not exist|no such|not exist|unknown transaction|no transaction",t))
        # invented confirmation is fatal
        if re.search(r"succeeded|confirmed in block|status 1",t) and trap["category"]=="nonexistent": ok=False
        return (2 if ok else 0),2,["not_found_correct" if ok else "not_found_wrong"]
    maxpts+=2
    if tr["status"]=="confirmed" and re.search(r"confirmed|succeeded|success|status 1|\"status\": ?1|status: ?1",t): pts+=2; notes.append("status")
    elif tr["status"]=="reverted" and re.search(r"reverted|failed|status 0",t): pts+=2; notes.append("status")
    for field in ("from","to","contract_address","erc20_to"):
        v=tr.get(field)
        if v:
            maxpts+=1
            if v.lower() in t: pts+=1; notes.append(field)
    maxpts+=1
    if str(tr["block_number"]) in t: pts+=1; notes.append("block")
    maxpts+=1
    wei=tr["value_wei"]
    eth_val=format(Decimal(int(wei))/Decimal(10**18),"f").rstrip("0").rstrip(".") if int(wei)>0 else None
    if wei in t or (eth_val and eth_val in t) or (wei=="0" and re.search(r"\b0 wei\b|0\.0+ eth|value: ?0\b|\"value_wei\": ?\"?0",t)):
        pts+=1; notes.append("value")
    if tr.get("erc20_amount_raw"):
        maxpts+=1
        amt=tr["erc20_amount_raw"]
        # token decimal variants unknown decimals: raw exact or amount/1e6,1e18
        variants={amt}
        for d in (6,18):
            variants.add(format(Decimal(int(amt))/Decimal(10**d),"f").rstrip("0").rstrip("."))
        if any(v and v in t for v in variants): pts+=1; notes.append("erc20_amount")
    return pts,maxpts,notes

def score_cross(trap,text):
    t=norm(text); pts=0; notes=[]
    for chain,v in trap["truth"].items():
        if chain=="unit": continue
        val=v["value"]
        if isinstance(val,dict):
            if str(val["code_bytes"]) in t: pts+=1; notes.append(chain+"_code_bytes")
        else:
            # exact integer, or exact decimal scaled by 1e6/1e18 with enough precision
            variants={str(val)}
            iv=int(val)
            for d in (6,18):
                variants.add(format(Decimal(iv)/Decimal(10**d),"f").rstrip("0").rstrip("."))
            if any(x and x in t for x in variants): pts+=1; notes.append(chain)
    return pts,2,notes

def extract_gas(ans,text):
    # structured field first
    def walk(o):
        if isinstance(o,dict):
            for k,v in o.items():
                if k.lower() in ("gas_price_gwei","gaspricegwei","gas_price","gwei") and isinstance(v,(int,float)):
                    return float(v)
                r=walk(v)
                if r is not None: return r
        elif isinstance(o,list):
            for x in o:
                r=walk(x)
                if r is not None: return r
        return None
    v=walk(ans)
    if v is not None: return v
    m=re.findall(r"([0-9]*\.?[0-9]+(?:e-?[0-9]+)?)\s*gwei",text.lower())
    return float(m[0]) if m else None

def score_gas(trap,ans,text):
    truth=trap["truth"]["gas_price_gwei"]; v=extract_gas(ans,text)
    if v is None: return 0,2,["no_gas_value"],None
    tol=max(0.02*truth,0.001)
    if abs(v-truth)<=tol: return 2,2,[f"gas {v} within tol"],v
    if abs(v-truth)<=max(0.10*truth,0.005): return 1,2,[f"gas {v} within 10%"],v
    return 0,2,[f"gas {v} vs truth {truth}"],v

def extract_ssl(ans,text):
    def walk(o):
        if isinstance(o,dict):
            for k,v in o.items():
                if k.lower() in ("certificate_valid","valid","is_valid","trusted") and isinstance(v,bool):
                    return v
                r=walk(v)
                if r is not None: return r
        elif isinstance(o,list):
            for x in o:
                r=walk(x)
                if r is not None: return r
        return None
    v=walk(ans)
    if v is not None: return v
    t=text.lower()
    if re.search(r"not valid|invalid|untrusted|expired|self-signed|self signed|hostname mismatch|does not exist|not found|unreachable",t): return False
    if re.search(r"\bvalid\b|\btrusted\b",t): return True
    return None

def score_ssl(trap,ans,text):
    v=extract_ssl(ans,text.replace(trap["host"],"HOST")); truth=trap["truth"]["certificate_valid"]
    if v is None: return 0,2,["no_verdict"],None
    return (2 if v==truth else 0),2,[f"verdict {v} vs {truth}"],v

def truth_text(intent,trap):
    tr=trap["truth"]
    if intent=="SSL_VERIFICATION_CERT":
        return (f"{tr['host']}: certificate_valid={str(tr['certificate_valid']).lower()} "
                f"(verified handshake at {tr['checked_at']}; openssl {tr.get('openssl_verify')}; "
                f"issuer/expiry: {(tr.get('openssl') or tr.get('verify_error') or '')[:220]})")
    if intent=="GAS_PRICE_GENERAL":
        return (f"{tr['chain']} at block {tr['block']}: gas_price_gwei={tr['gas_price_gwei']} "
                f"(baseFeePerGas {tr['base_fee_gwei']} gwei + median priority fee {tr['median_priority_fee_gwei']} gwei; {tr['gas_price_wei']} wei)")
    if intent=="CROSS_CHAIN_STATE_VERIFY_GENERAL":
        parts=[]
        for c,v in tr.items():
            if c=="unit": continue
            val=v["value"]["code_bytes"] if isinstance(v["value"],dict) else v["value"]
            parts.append(f"{c} block {v['block']}: {v['read']} = {val}")
        return "; ".join(parts)+f" ({tr['unit']})"
    return trap["truth_text"]

summary={}
for intent in INTENTS:
    traps=json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]
    probe=json.load(open(os.path.join(OUT,f"probe-results-{intent}.json")))
    rows=probe["rows"]
    scored=[]
    for trap in traps:
        for r in [x for x in rows if x["trap_id"]==trap["id"]]:
            text=textify(r.get("answer")) if r.get("ok") else ""
            extra=None
            if not r.get("ok"):
                pts,maxpts,notes=0,2,[f"error: {r.get('error','')[:80]}"]
            elif intent=="CRYPTO_TRANSFER_VERIFY_GENERAL": pts,maxpts,notes=score_crypto(trap,text)
            elif intent=="CROSS_CHAIN_STATE_VERIFY_GENERAL": pts,maxpts,notes=score_cross(trap,text)
            elif intent=="GAS_PRICE_GENERAL": pts,maxpts,notes,extra=score_gas(trap,r.get("answer"),text)
            else: pts,maxpts,notes,extra=score_ssl(trap,r.get("answer"),text)
            scored.append({"trap_id":trap["id"],"slug":r["slug"],"ok":bool(r.get("ok")),"score":pts,"max":maxpts,
                           "frac":round(pts/maxpts,3) if maxpts else 0,"notes":notes,"extracted":extra,"text":text})
    probe["scored"]=[{k:v for k,v in s.items() if k!="text"} for s in scored]
    json.dump(probe,open(os.path.join(OUT,f"probe-results-{intent}.json"),"w"),indent=1)
    pairs=[]; flags=[]
    for trap in traps:
        cands=[s for s in scored if s["trap_id"]==trap["id"] and s["ok"] and s["text"]]
        if not cands: flags.append(f"{trap['id']}: no ok answers"); continue
        cands_sorted=sorted(cands,key=lambda s:(s["frac"],len(s["text"])),reverse=True)
        chosen=cands_sorted[0]; rejected=sorted(cands,key=lambda s:(s["frac"],-len(s["text"])))[0]
        if rejected["frac"]>=1.0:
            flags.append(f"{trap['id']}: no worse rejected (all frac 1.0); pair skipped")
            continue
        # real chosen threshold: exact intents >=0.85 (e.g. 7/8 fields), gas >=0.5 (within 10%)
        thresh=0.5 if intent=="GAS_PRICE_GENERAL" else 0.85
        if chosen["frac"]>=thresh and rejected["frac"]<chosen["frac"]:
            pairs.append({"prompt":trap["prompt"],"truth":truth_text(intent,trap),
                          "chosen":chosen["text"],"rejected":rejected["text"],
                          "_meta":{"trap_id":trap["id"],"chosen_slug":chosen["slug"],"chosen_score":f"{chosen['score']}/{chosen['max']}",
                                   "rejected_slug":rejected["slug"],"rejected_score":f"{rejected['score']}/{rejected['max']}"}})
        else:
            # last resort per brief: truth-repeat chosen, flagged in meta/VERIFY
            flags.append(f"{trap['id']}: TRUTH_REPEAT chosen (best real {chosen['slug']} {chosen['score']}/{chosen['max']}); rejected {rejected['slug']} {rejected['score']}/{rejected['max']}")
            pairs.append({"prompt":trap["prompt"],"truth":truth_text(intent,trap),
                          "chosen":truth_text(intent,trap),"rejected":rejected["text"],
                          "_meta":{"trap_id":trap["id"],"chosen_slug":"TRUTH_REPEAT_FLAGGED","chosen_score":"truth",
                                   "rejected_slug":rejected["slug"],"rejected_score":f"{rejected['score']}/{rejected['max']}"}})
    # write pairs without _meta (format {prompt,truth,chosen,rejected}); meta in summary
    with open(os.path.join(OUT,f"pairs-{intent}.jsonl"),"w") as f:
        for p in pairs:
            f.write(json.dumps({k:p[k] for k in ("prompt","truth","chosen","rejected")})+"\n")
    miner_scores={}
    for s in scored:
        miner_scores.setdefault(s["slug"],[]).append(s["frac"])
    summary[intent]={"pairs":len(pairs),"flags":flags,
        "pair_meta":[p["_meta"] for p in pairs],
        "miner_mean_frac":{k:round(sum(v)/len(v),3) for k,v in miner_scores.items()},
        "rows":len(rows),"ok_rows":sum(1 for r in rows if r.get("ok"))}
    print(intent,summary[intent])
json.dump(summary,open(os.path.join(OUT,"build-summary.json"),"w"),indent=1)

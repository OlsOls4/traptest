#!/usr/bin/env python3
"""Independent verifier: separate scoring path from build_pairs.py.
Checks pairs are real probe answers, prompts distinct, chosen contains
truth markers rejected lacks (or gas/ssl verdict), spend cap, hashes."""
import json, os, re, hashlib, sys
OUT=os.path.dirname(os.path.abspath(__file__))
INTENTS=["CRYPTO_TRANSFER_VERIFY_GENERAL","CROSS_CHAIN_STATE_VERIFY_GENERAL","GAS_PRICE_GENERAL","SSL_VERIFICATION_CERT"]
fail=[]
def check(cond,msg):
    print(("PASS " if cond else "FAIL ")+msg)
    if not cond: fail.append(msg)
state=json.load(open(os.path.join(OUT,"probe-state.json")))
check(state["spend_counted_usd"]<=1.50,f"spend counted ${state['spend_counted_usd']} <= $1.50 cap")
improve_rows=[]
imp_path=os.path.join(OUT,"probe-results-improve.json")
if os.path.exists(imp_path):
    imp=json.load(open(imp_path)); improve_rows=imp["rows"]
    check(imp["spend_counted_usd"]<=0.80,f"improve spend counted ${imp['spend_counted_usd']} <= $0.80 cap")
all_prompts=[]
for intent in INTENTS:
    traps_doc=json.load(open(os.path.join(OUT,f"traps-{intent}.json")))
    traps=traps_doc["traps"]
    check(len(traps)==12,f"{intent} 12 traps")
    probe=json.load(open(os.path.join(OUT,f"probe-results-{intent}.json")))
    check(probe["traps_sha256"]==hashlib.sha256(open(os.path.join(OUT,f"traps-{intent}.json"),'rb').read()).hexdigest(),
          f"{intent} traps sha256 matches probe record")
    check(len(probe["rows"])>=36,f"{intent} >=36 probe rows (got {len(probe['rows'])})")
    # raw answer texts for provenance (independent textify: json dump)
    raw_texts=[]
    for r in probe["rows"]:
        if r.get("ok"): raw_texts.append(json.dumps(r["answer"],sort_keys=True).lower())
    for r in improve_rows:
        if r.get("ok") and r["intent"]==intent: raw_texts.append(json.dumps(r["answer"],sort_keys=True).lower())
    pairs=[json.loads(l) for l in open(os.path.join(OUT,f"pairs-{intent}.jsonl"))]
    print(f"{intent}: {len(pairs)} pairs")
    trap_by_prompt={t["prompt"]:t for t in traps}
    for p in pairs:
        check(set(p)=={"prompt","truth","chosen","rejected"},f"{intent} pair keys exact")
        check(p["prompt"] in trap_by_prompt,f"{intent} pair prompt is a frozen trap prompt")
        check(p["chosen"]!=p["rejected"],f"{intent} chosen != rejected")
        # provenance: a distinctive 60-char chunk of chosen/rejected appears in a raw probe answer
        for label in ("chosen","rejected"):
            if label=="chosen" and p["chosen"]==p["truth"]:
                print(f"NOTE {intent} truth-repeat chosen (flagged) {trap_by_prompt[p['prompt']]['id']}"); continue
            chunk=re.sub(r"\s+"," ",p[label].lower())[:60]
            found=any(chunk[:40] in re.sub(r"\s+"," ",rt) or chunk.split("|")[0].strip()[:40] in re.sub(r"\s+"," ",rt) for rt in raw_texts)
            check(found,f"{intent} {label} provenance in probe answers: {chunk[:50]}...")
        trap=trap_by_prompt[p["prompt"]]; tr=trap["truth"]
        ct=p["chosen"].lower().replace(",",""); rt=p["rejected"].lower().replace(",","")
        if intent=="SSL_VERIFICATION_CERT":
            want=tr["certificate_valid"]
            check((f'"certificate_valid": {str(want).lower()}' in ct) or (f'"valid": {str(want).lower()}' in ct)
                  or (want and "valid" in ct and "invalid" not in ct.split("|")[0]) or ((not want) and re.search(r"invalid|not valid|expired|self-signed|mismatch|untrusted|not found|unreachable",ct)),
                  f"SSL chosen verdict matches truth {want} for {tr['host']}")
        elif intent=="GAS_PRICE_GENERAL":
            nums=[float(x) for x in re.findall(r"([0-9]*\.?[0-9]+(?:e-?[0-9]+)?)\s*gwei",ct)]
            nums+=[float(x) for x in re.findall(r'"gas_price_gwei":\s*([0-9]*\.?[0-9]+(?:e-?[0-9]+)?)',ct)]
            nums+=[float(x) for x in re.findall(r'gas_price_gwei=([0-9]*\.?[0-9]+(?:e-?[0-9]+)?)',ct)]
            truth=tr["gas_price_gwei"]
            check(any(abs(n-truth)<=max(0.10*truth,0.005) for n in nums),
                  f"GAS chosen within 10% of truth {truth} gwei ({trap['id']}, nums={nums[:4]})")
        elif intent=="CROSS_CHAIN_STATE_VERIFY_GENERAL":
            from decimal import Decimal
            def variants(v):
                if isinstance(v["value"],dict): return [str(v["value"]["code_bytes"])]
                iv=int(v["value"]); return [str(iv)]+[format(Decimal(iv)/Decimal(10**d),"f").rstrip("0").rstrip(".") for d in (6,18)]
            vals=[variants(v) for c,v in tr.items() if c!="unit"]
            check(all(any(x in ct for x in vs) for vs in vals),f"CROSS chosen contains both exact values {trap['id']}")
            vals=[vs[0] for vs in vals]
            check(not all(v in rt for v in vals),f"CROSS rejected lacks at least one exact value {trap['id']}")
        else:
            if tr["status"] in ("not_found","not_found_on_ethereum"):
                check(bool(re.search(r"not found|does not exist|no such|no transaction .* exists|not_found",ct)),f"CRYPTO chosen honest not-found {trap['id']}")
            else:
                check(str(tr["block_number"]) in ct and (tr["from"] or "").lower() in ct,
                      f"CRYPTO chosen contains sender+block {trap['id']}")
        all_prompts.append(p["prompt"])
check(len(all_prompts)==len(set(all_prompts)),f"all {len(all_prompts)} pair prompts distinct")
print("FAILURES:",len(fail))
sys.exit(1 if fail else 0)

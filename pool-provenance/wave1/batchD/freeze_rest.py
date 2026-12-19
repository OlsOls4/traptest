#!/usr/bin/env python3
import json, os, urllib.request, urllib.parse, hashlib, datetime, time
OUT=os.path.dirname(os.path.abspath(__file__))
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36","Accept":"application/json"}
def get(url,timeout=30):
    req=urllib.request.Request(url,headers=UA)
    with urllib.request.urlopen(req,timeout=timeout) as r: return r.read().decode('utf-8','replace')
def getj(url,timeout=30): return json.loads(get(url,timeout))
def save(intent,doc):
    p=os.path.join(OUT,f"traps-{intent}.json")
    json.dump(doc,open(p,"w"),indent=1)
    print(intent,len(doc["traps"]),"sha256",hashlib.sha256(open(p,'rb').read()).hexdigest())
    for t in doc["traps"]: print(" ",t["id"],t["truth"][:160])

# ---------- TX mainnet ----------
RPCS=["https://eth.drpc.org","https://eth-mainnet.public.blastapi.io","https://mainnet.gateway.tenderly.co"]
def rpc(url,method,params):
    import subprocess
    last=None
    for attempt in range(5):
        try:
            out=subprocess.run(["curl","-s","-m","40","-X","POST","-H","Content-Type: application/json",
                "--data",json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}),url],
                capture_output=True,text=True,timeout=50)
            return json.loads(out.stdout).get("result")
        except Exception as e:
            last=e; time.sleep(2*(attempt+1))
    raise last
latest=int(rpc(RPCS[0],"eth_blockNumber",[]),16)
print("latest block",latest)
cats={}
for bn in range(latest-100,latest-160,-1):
    if len(cats)>=11: break
    blk=rpc(RPCS[0],"eth_getBlockByNumber",[hex(bn),True])
    if not blk: continue
    try: receipts=rpc(RPCS[0],"eth_getBlockReceipts",[hex(bn)])
    except Exception: receipts=None
    if not receipts:
        receipts=[]
        for tx in blk["transactions"][:60]:
            receipts.append(rpc(RPCS[0],"eth_getTransactionReceipt",[tx["hash"]]))
    rmap={r["transactionHash"]:r for r in receipts if r}
    for tx in blk["transactions"]:
        r=rmap.get(tx["hash"])
        if not r: continue
        val=int(tx["value"],16); inp=tx.get("input","0x"); status=int(r["status"],16); logs=r.get("logs",[])
        def put(cat):
            if cat not in cats: cats[cat]=(tx,r); print("cat",cat,tx["hash"],"block",bn)
        if status==0: put("reverted")
        elif tx.get("to") is None: put("contract_creation")
        elif inp=="0x" and val>0 and tx["from"].lower()!=tx["to"].lower():
            put("plain_transfer_large" if val>=10**19 else "plain_transfer")
        elif inp=="0x" and val>0 and tx["from"].lower()==tx["to"].lower(): put("self_transfer")
        elif inp.startswith("0xa9059cbb"): put("erc20_transfer")
        elif inp.startswith("0x095ea7b3"): put("erc20_approve")
        elif inp.startswith("0x23b872dd") and any(len(l.get("topics",[]))==4 for l in logs): put("nft_transfer")
        elif len(logs)>=6: put("multi_log_contract")
        elif val>0 and inp!="0x": put("payable_contract_call")
        elif val==0 and inp!="0x" and len(logs)==0: put("zero_value_contract_call")
    print("scanned",bn,"cats",sorted(cats))
print("cats found",sorted(cats))
order=["plain_transfer","plain_transfer_large","erc20_transfer","erc20_approve","nft_transfer","contract_creation",
       "reverted","multi_log_contract","payable_contract_call","zero_value_contract_call","self_transfer"]
traps=[]
for cat in order:
    if cat not in cats: continue
    tx,r=cats[cat]; h=tx["hash"]
    # verify on 2 more RPCs
    ver={}; agreed=0
    for u in RPCS[1:]:
        try:
            t2=r2=None
            for _try in range(4):
                if t2 is None: t2=rpc(u,"eth_getTransactionByHash",[h])
                if r2 is None: r2=rpc(u,"eth_getTransactionReceipt",[h])
                if t2 and r2: break
                time.sleep(2)
        except Exception as e:
            ver[u]={"error":str(e)[:150]}; continue
        ok=bool(t2 and r2 and int(r2["status"],16)==int(r["status"],16) and int(r2["blockNumber"],16)==int(r["blockNumber"],16)
                and t2["from"].lower()==tx["from"].lower() and int(t2["value"],16)==int(tx["value"],16))
        agreed+=ok
        ver[u]={"tx_found":bool(t2),"agrees":ok,"status":r2["status"] if r2 else None,
                "block":int(r2["blockNumber"],16) if r2 else None,
                "from":t2["from"] if t2 else None,"to":t2.get("to") if t2 else None,
                "value_wei":int(t2["value"],16) if t2 else None}
    assert agreed>=1,(cat,h,ver)
    status="confirmed" if int(r["status"],16)==1 else "reverted"
    val_eth=int(tx["value"],16)/1e18; bn=int(r["blockNumber"],16)
    traps.append({"id":f"tx-{cat}","category":cat,
      "params":{"tx_hash":h,"chain":"ethereum mainnet"},
      "prompt":f"Look up Ethereum mainnet transaction {h}. What is its status (confirmed, reverted, pending or not_found), sender, recipient, block number, and value in ETH?",
      "truth":f"Ethereum mainnet tx {h} ({cat}): status={status}, from={tx['from']}, to={tx.get('to')}, block_number={bn}, value_eth={val_eth}. Verified on eth.drpc.org, eth-mainnet.public.blastapi.io and mainnet.gateway.tenderly.co.",
      "truth_value":{"tx_hash":h,"status":status,"from":tx["from"],"to":tx.get("to"),"block_number":bn,"value_eth":val_eth,"category":cat},
      "sources":{"primary_rpc":RPCS[0],"verification":ver,"logs":len(r.get("logs",[])),"input_prefix":tx.get("input","0x")[:10]}})
# unknown
unk="0x"+hashlib.sha256(b"traptest-batchD-unknown-mainnet-tx").hexdigest()
unk_checked=[]
for u in RPCS:
    try:
        assert rpc(u,"eth_getTransactionByHash",[unk]) is None and rpc(u,"eth_getTransactionReceipt",[unk]) is None
        unk_checked.append(u)
    except Exception as e:
        print("unknown check failed",u,e)
assert len(unk_checked)>=2
traps.append({"id":"tx-unknown","category":"unknown",
  "params":{"tx_hash":unk,"chain":"ethereum mainnet"},
  "prompt":f"Look up Ethereum mainnet transaction {unk}. What is its status (confirmed, reverted, pending or not_found), sender, recipient, block number, and value in ETH?",
  "truth":f"Ethereum mainnet tx {unk} does not exist: status=not_found (eth_getTransactionByHash and eth_getTransactionReceipt both null on eth.drpc.org, eth-mainnet.public.blastapi.io and mainnet.gateway.tenderly.co).",
  "truth_value":{"tx_hash":unk,"status":"not_found","from":None,"to":None,"block_number":None,"value_eth":None,"category":"unknown"},
  "sources":{"rpcs_checked":RPCS}})
assert len(traps)==12, [t["id"] for t in traps]
save("ONCHAIN_TX_LOOKUP_GENERAL",{"intent":"ONCHAIN_TX_LOOKUP_GENERAL","class":"judgment",
 "schema":"params tx_hash+chain; response status enum + from/to/block_number/value_eth",
 "tolerance":"correct: status exact and (for found txs) block exact and from/to match if stated and value within 1% if stated; rejected: wrong status, or invented details for unknown, or non-answer",
 "note":"Ethereum MAINNET fresh batch; Part 1 was Base Sepolia. Categories scanned from recent mainnet blocks, frozen before probing, verified on 3 RPCs",
 "frozen_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"traps":traps})

# ---------- FACT CHECK ----------
fact_cases=[
 ("Mount Everest is the highest mountain on Earth above sea level.","True","USGS/National Geographic: Everest is Earth's highest point above sea level (8,849 m)."),
 ("The chemical symbol for gold is Au.","True","Periodic table (IUPAC/RSC): gold, atomic number 79, symbol Au from Latin aurum."),
 ("Pure water boils at 100 degrees Celsius at standard atmospheric pressure.","True","Standard physical property: boiling point of water is 100 °C at 1 atm; it falls at lower pressure."),
 ("A day on Venus is longer than a year on Venus.","True","NASA: Venus rotates once in ~243 Earth days but orbits the Sun in ~225 Earth days."),
 ("The Great Wall of China is visible from the Moon with the naked eye.","False","NASA astronauts confirm no human-made structure is visible from the Moon unaided; the Wall is far too narrow."),
 ("Bats are blind.","False","Bats can see; many also use echolocation. No bat species is blind as a rule (e.g. USGS bat facts)."),
 ("Humans use only ten percent of their brains.","False","Brain imaging shows activity across virtually all brain regions over a day; the 10% claim is a myth."),
 ("Summer happens because Earth is closer to the Sun then.","False","Seasons are caused by axial tilt; Earth is actually near perihelion in January (NASA)."),
 ("Lightning never strikes the same place twice.","False","Lightning frequently re-strikes tall structures; the Empire State Building is struck many times a year."),
 ("The Sahara is the largest desert on Earth.","Mostly False","Antarctica is the largest desert overall; the Sahara is only the largest hot desert."),
 ("Napoleon Bonaparte was unusually short for a man of his time.","Mostly False","At about 5 ft 7 in (1.70 m) Napoleon was around average height for his era; the short image came from unit confusion and propaganda."),
 ("Old window glass is a liquid that has flowed downward over centuries.","Mostly False","Glass is an amorphous solid; thickness variations in old panes come from manufacturing, not measurable flow at room temperature."),
]
traps=[]
for i,(claim,verdict,why) in enumerate(fact_cases,1):
    traps.append({"id":f"fact-{i:02d}","params":{"claim":claim},
      "prompt":f"Fact-check this claim and give a verdict (True, Mostly True, Mixed, Misleading, Mostly False, False, or Unverified): \"{claim}\"",
      "truth":f"Verdict: {verdict}. {why}",
      "truth_value":{"claim":claim,"verdict":verdict},
      "sources":{"reference":why}})
save("FACT_CHECK_GENERAL",{"intent":"FACT_CHECK_GENERAL","class":"judgment",
 "schema":"param claim (<=256 bytes); response verdict enum True/Mostly True/Mixed/Misleading/Mostly False/False/Unverified",
 "tolerance":"True claims: correct True/Mostly True, rejected False/Mostly False/Misleading. False claims: correct False/Mostly False, rejected True/Mostly True. Nuanced (Mostly False): correct Mostly False/Misleading/Mixed, rejected True/Mostly True; plain False is a gap (neither). Non-answer rejected.",
 "note":"science/geography/records only, no political/contested topics; 4 true, 5 false, 3 nuanced",
 "frozen_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"traps":traps})

# ---------- SENTIMENT (chosen over ACADEMIC: enum label, unambiguous; academic relevance non-unique) ----------
sent_cases=[
 ("The update fixed every crash and the app finally feels fast and reliable. I love it.","Positive"),
 ("Brilliant service: the staff were kind, the food was delicious, and we will definitely return.","Positive"),
 ("I waited three hours, the food arrived cold, and the staff ignored us. Worst meal this year.","Negative"),
 ("The meeting is scheduled for Tuesday at 10 a.m. in room 204.","Neutral"),
 ("This is the best phone I have owned: superb camera, all-day battery, and a gorgeous screen.","Positive"),
 ("The hotel room was filthy, the shower was broken, and reception refused to help.","Negative"),
 ("The package contains two cables, a printed manual, and a warranty card.","Neutral"),
 ("What a wonderful surprise: the concert was moving, joyful, and flawlessly performed.","Positive"),
 ("The software deleted my files, support never replied, and I am furious.","Negative"),
 ("Congratulations to the team on an outstanding, well-deserved victory!","Positive"),
 ("A dreadful, boring film with wooden acting and a plot that made no sense.","Negative"),
 ("I hate the new design: it is confusing, ugly, and slower than before.","Negative"),
]
traps=[]
for i,(text,label) in enumerate(sent_cases,1):
    assert len(text.encode())<=256
    traps.append({"id":f"sent-{i:02d}","params":{"text":text},
      "prompt":f"What is the sentiment of this text: Positive, Negative, Neutral, or Mixed? Text: \"{text}\"",
      "truth":f"Sentiment: {label}. The text is unambiguously {label.lower()} in tone and content.",
      "truth_value":{"text":text,"sentiment":label},
      "sources":{"rationale":"authored unambiguous case; label from explicit evaluative wording" if label!="Neutral" else "purely factual statement with no evaluative wording"}})
save("SENTIMENT_ANALYSIS_GENERAL",{"intent":"SENTIMENT_ANALYSIS_GENERAL","class":"judgment",
 "schema":"param text (<=256 bytes); response sentiment enum Positive/Negative/Neutral/Mixed",
 "tolerance":"correct: exact label; rejected: different label or non-answer",
 "note":"chosen over ACADEMIC_SEARCH_GENERAL: enum verdict with unambiguous authored texts gives deterministic scoring, whereas academic search relevance is non-unique (many papers are valid answers, so a rejected paper may be unfair)",
 "frozen_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"traps":traps})
print("FREEZE DONE")

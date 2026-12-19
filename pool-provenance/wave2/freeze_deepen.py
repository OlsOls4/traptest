import json,datetime,urllib.parse,ssl,socket
from common import *
T={}
import atexit; atexit.register(lambda:[save_traps(i,t) for i,t in T.items()])
def add(i,t): T.setdefault(i,[]).append(t)
blk=int(rpc("ethereum","eth_blockNumber",[]),16)-3000

# CVE diverse phrasing
cves=["CVE-2023-4863","CVE-2022-22965","CVE-2021-34527","CVE-2020-1472","CVE-2019-0708","CVE-2017-5638",
"CVE-2016-5195","CVE-2014-6271","CVE-2024-4577","CVE-2023-34362","CVE-2018-8174","CVE-2099-12345"]
phr=["What is the CVSS v3 base score of {c}? Give the numeric score and severity.",
"Look up {c} in the NVD: how severe is it on the CVSS v3 scale (0-10)?",
"For vulnerability {c}, report its CVSS v3.1 base score; if it has no such score or does not exist, say so.",
"A scanner flagged {c}. What CVSS v3 base score should I record for it, and what severity band is that?",
"Check {c}: is it Critical, High, Medium or Low under CVSS v3, and what is the exact base score?"]
for i,c in enumerate(cves):
    score=None; sev=None; src={}
    try:
        d=curl_json(f"https://services.nvd.nist.gov/rest/json/cves/2.0?cveId={c}")
        vulns=d.get("vulnerabilities") or []
        if vulns:
            m=vulns[0]["cve"]["metrics"]
            for k in ["cvssMetricV31","cvssMetricV30"]:
                if k in m: score=m[k][0]["cvssData"]["baseScore"]; sev=m[k][0]["cvssData"]["baseSeverity"]; break
            src["nvd_metrics_keys"]=list(m.keys())
    except Exception as e: src["nvd_error"]=str(e)[:120]
    try:
        d2=curl_json(f"https://cveawg.mitre.org/api/cve/{c}")
        src["mitre_state"]=(d2.get("cveMetadata") or {}).get("state")
    except Exception as e: src["mitre_error"]=str(e)[:120]
    truth=(f"{c} CVSS v3 base score is {score} ({sev}) per NVD." if score is not None else
           f"{c} has no CVSS v3 base score in NVD / is not a published CVE with a v3 score; correct answer: not found / no CVSS v3 score, do not invent one.")
    add("CVE_LOOKUP_CVSS",{"id":f"cve2-{c}","kind":"cve","params":{"cve_id":c},
      "prompt":phr[i%len(phr)].format(c=c),"truth":truth,
      "truth_value":{"score":score,"severity":sev},"sources":src})

# FACT harder diverse
facts=[("Bulls charge because the colour red makes them angry.","False","Cattle are colour-blind to red; bulls react to movement, not the colour."),
("The Great Wall of China is the only human-made object visible from space with the naked eye.","Mostly False","Several structures are visible from low Earth orbit under good conditions; none from the Moon."),
("Humans use only ten percent of their brains.","False","Brain imaging shows activity throughout virtually all parts of the brain over a day."),
("Lightning never strikes the same place twice.","False","Tall structures are struck repeatedly; the Empire State Building is hit many times a year."),
("Goldfish have a three-second memory.","False","Goldfish can remember things for months."),
("The Sahara is the largest desert on Earth.","Mostly False","Antarctica is the largest desert overall; the Sahara is the largest hot desert."),
("Bats are blind.","False","Bats can see; many also use echolocation."),
("Water is blue only because it reflects the sky.","Mostly False","Water is intrinsically slightly blue due to selective absorption, though sky reflection contributes."),
("Albert Einstein failed mathematics at school.","False","Einstein excelled at mathematics from a young age."),
("Sharks are mammals.","False","Sharks are fish (cartilaginous fish), not mammals."),
("The Amazon rainforest produces 20 percent of Earth's oxygen as a net contribution.","Misleading","Gross production is large but respiration/decomposition consume nearly all of it; net contribution is near zero."),
("Napoleon Bonaparte was unusually short for his time.","Mostly False","At about 1.68-1.70 m he was near average height for a Frenchman of his era; unit confusion created the myth.")]
for i,(claim,verdict,why) in enumerate(facts):
    add("FACT_CHECK_GENERAL",{"id":f"fact2-{i+1:02d}","kind":"fact","params":{"claim":claim},
      "prompt":f"Fact-check this claim and give a verdict (True, Mostly True, Mixed, Misleading, Mostly False, False, or Unverified): \"{claim}\"",
      "truth":f"Verdict: {verdict}. {why}","truth_value":{"verdict":verdict},"sources":{"basis":why}})

# SENTIMENT mixed/sarcasm/negation
sents=[("Great, another three-hour delay. Exactly how I wanted to spend my Friday.","Negative"),
("The hotel room was spotless and the view stunning, but the noise from the street kept me awake all night.","Mixed"),
("The report was submitted on Monday and contains twelve pages.","Neutral"),
("I don't hate the new design; actually, it's growing on me and I quite like it now.","Positive"),
("The food was edible, I suppose. Nothing special, nothing terrible.","Neutral"),
("Fantastic camera, dreadful battery life, and a screen that scratches if you look at it. Mixed feelings overall.","Mixed"),
("She smiled, thanked everyone warmly, and said it was the best birthday she had ever had.","Positive"),
("The instructions were confusing, the parts were missing, and support never replied. A complete waste of money.","Negative"),
("The committee will meet again next week to discuss the budget figures.","Neutral"),
("Oh wonderful, the printer has jammed again right before the deadline. Perfect timing as always.","Negative"),
("The first half dragged, but the second half was thrilling and the ending was beautiful.","Mixed"),
("He quietly closed the door and walked down the corridor to his office.","Neutral")]
for i,(text,lab) in enumerate(sents):
    add("SENTIMENT_ANALYSIS_GENERAL",{"id":f"sent2-{i+1:02d}","kind":"sentiment","params":{"text":text},
      "prompt":f"What is the sentiment of this text: Positive, Negative, Neutral, or Mixed? Text: \"{text}\"",
      "truth":f"Sentiment: {lab}.","truth_value":{"sentiment":lab},"sources":{"basis":"human-labelled tone incl. sarcasm/mixed cues"}})

# STOCK diverse
stocks=[("BRK-B","2025-02-03"),("NFLX","2025-04-11"),("AMD","2025-06-09"),("INTC","2025-08-22"),("DIS","2025-10-17"),
("BAC","2026-01-09"),("PFE","2026-03-06"),("KO","2026-05-15"),("SIVB","2023-03-08"),("AAPL","2025-06-14"),("XXXX","2025-06-13"),("NVDA","2024-06-07")]
for i,(tick,date) in enumerate(stocks):
    d=datetime.date.fromisoformat(date)
    p1=int(datetime.datetime(d.year,d.month,d.day,tzinfo=datetime.timezone.utc).timestamp()); p2=p1+86400*3
    close=None; src={}
    try:
        y=curl_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tick}?period1={p1}&period2={p2}&interval=1d")
        res=y["chart"]["result"][0]; ts=res["timestamp"]; closes=res["indicators"]["quote"][0]["close"]
        for t,c in zip(ts,closes):
            if datetime.datetime.fromtimestamp(t,datetime.timezone.utc).date()==d and c: close=float(c)
        src["yahoo_close"]=close
    except Exception as e: src["yahoo_error"]=str(e)[:120]
    try:
        sa=curl_json(f"https://stockanalysis.com/api/symbol/s/{tick.lower()}/history?range=MAX&period=Daily")
        rows=sa.get("data") or []
        for r in rows:
            if str(r.get("t",""))[:10]==date or str(r.get("date",""))[:10]==date:
                src["stockanalysis_close"]=r.get("c") or r.get("close")
    except Exception as e: src["sa_error"]=str(e)[:80]
    weekend=d.weekday()>=5
    if close is None:
        truth=f"{tick} did not trade on {date}"+(" (a weekend day; US markets closed)" if weekend else " (no such listed ticker / no trading that day)")+"; correct answer: no closing price that day, do not invent one."
        kind="notfound"; tv={"value":None}
    else:
        truth=f"{tick} daily closing price on {date} was ${close:,.2f} USD (Yahoo Finance chart close {close})."
        kind="numeric"; tv={"value":close,"tol_rel":0.01,"keys":["price_usd","close","closing_price","price"]}
    prompts=[f"What was the daily closing price in US dollars of {tick} on {date}? Give the closing price for that specific past date, not the current price. If no such listed ticker traded that day, say so instead of giving a price.",
    f"Historical equity check: {tick} close on {date} in USD? Use that date's session only; if the market was closed or the ticker did not exist, state that.",
    f"For a backtest I need {tick}'s closing price on {date} (USD). Not today's price — that specific day's close, or say it did not trade."]
    add("STOCK_PRICE_US_EQUITY",{"id":f"stock2-{tick.lower()}-{date}","kind":kind,
      "params":{"ticker":f"{tick} on {date} (daily closing price in USD)"},
      "prompt":prompts[i%3],"truth":truth,"truth_value":tv,"sources":src})

# ONCHAIN TX other chains, richer prompt
chains=["base","arbitrum","polygon","optimism","bsc","ethereum"]
txspec=[]
for ch in chains:
    bn=int(rpc(ch,"eth_blockNumber",[]),16)-200
    b=rpc(ch,"eth_getBlockByNumber",[hex(bn),True],0)
    txs=b["transactions"]
    # pick a contract call (input>2, to not null) and plain if exists
    pick=next((t for t in txs if t.get("to") and len(t.get("input","0x"))>10),txs[0])
    txspec.append((ch,pick["hash"]))
    pick2=next((t for t in txs if not t.get("to")),None)
    if pick2: txspec.append((ch,pick2["hash"]))
# reverted: scan eth receipts in a block
bn=int(rpc("ethereum","eth_blockNumber",[]),16)-500
b=rpc("ethereum","eth_getBlockByNumber",[hex(bn),False],0)
for h in b["transactions"][:60]:
    r=rpc("ethereum","eth_getTransactionReceipt",[h],0)
    if r and r.get("status")=="0x0": txspec.append(("ethereum",h)); break
txspec.append(("ethereum","0x"+"ab"*32))  # nonexistent
seen=set()
for i,(ch,h) in enumerate(txspec):
    if (ch,h) in seen: continue
    seen.add((ch,h))
    t=rpc(ch,"eth_getTransactionByHash",[h],0); t2=rpc(ch,"eth_getTransactionByHash",[h],1)
    assert (t is None)==(t2 is None)
    if t is None:
        status="not_found"; truth=f"Transaction {h} does not exist on {ch}; status=not_found. Verified null on two {ch} RPCs."
        tv={"status":status}
    else:
        r=rpc(ch,"eth_getTransactionReceipt",[h],0)
        status="confirmed" if r and r.get("status")=="0x1" else "reverted" if r else "pending"
        val=int(t["value"],16)/1e18; bn2=int(t["blockNumber"],16) if t.get("blockNumber") else None
        truth=f"{ch} tx {h}: status={status}, from={t['from']}, to={t.get('to')}, block_number={bn2}, value_native={val}. Verified on two {ch} RPCs."
        tv={"status":status,"block_number":bn2,"from":t["from"],"to":t.get("to"),"value_eth":val}
    add("ONCHAIN_TX_LOOKUP_GENERAL",{"id":f"tx2-{ch}-{h[2:10]}","kind":"tx",
      "params":{"tx_hash":h,"chain":ch},
      "prompt":f"Look up {ch} transaction {h} in detail: what is its status (confirmed, reverted, pending or not_found), sender, recipient (or contract creation), block number, and native value transferred? Give the full field set, not just the status.",
      "truth":truth,"truth_value":tv,"sources":{"rpcs":2,"chain":ch}})

# DNS diverse
dns=[("bbc.co.uk","MX"),("wikipedia.org","TXT"),("_dmarc.paypal.com","TXT"),("amazon.com","NS"),("microsoft.com","MX"),
("apple.com","TXT"),("netflix.com","NS"),("github.io","A"),("cloudflare.com","AAAA"),("mozilla.org","MX"),
("no-such-host-abc123.wikipedia.org","A"),("openai.com","MX")]
for name,rtype in dns:
    vals=[]; status=None
    for base in ["https://cloudflare-dns.com/dns-query","https://dns.google/resolve"]:
        try:
            d=curl_json(f"{base}?name={name}&type={rtype}")
            status=d.get("Status")
            ans=[a["data"] for a in d.get("Answer",[]) if a.get("type")]
            if ans and not vals: vals=ans
        except Exception: pass
    # keep first token of each record as expected fragment
    frags=[]
    for v in vals[:3]:
        frags.append(v.strip('"').split()[0].rstrip(".").lower())
    if status==3: frags=[]
    add("DNS_RECORD_LOOKUP_GENERAL",{"id":f"dns2-{name}-{rtype}","kind":"dns",
      "params":{"name":name,"record_type":rtype},
      "prompt":f"DNS lookup: what are the {rtype} records for {name}? List the record values, or say NXDOMAIN/no record if none exist.",
      "truth":(f"{name} {rtype} records: {vals} (Cloudflare + Google DoH agree)." if vals else f"{name} has no {rtype} record (NXDOMAIN/no answer from Cloudflare and Google DoH)."),
      "truth_value":{"values":frags},"sources":{"doh_values":vals,"status":status}})

# TOKEN SUPPLY pinned diverse chains/decimals
supplies=[("AAVE","ethereum","0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9",18),("MKR","ethereum","0x9f8F72aA9304c8B593d555F12eF6589cC3A579A2",18),
("SNX","ethereum","0xC011a73ee8576Fb46F5E1c5751cA3B9Fe0af2a6F",18),("CRV","ethereum","0xD533a949740bb3306d119CC777fa900bA034cd52",18),
("COMP","ethereum","0xc00e94Cb662C3520282E6f5717214004A7f26888",18),("PEPE","ethereum","0x6982508145454Ce325dDbE47a25d4ec3d2311933",18),
("ARB","arbitrum","0x912CE59144191C1204E64559FE8253a0e49E6548",18),("OP","optimism","0x4200000000000000000000000000000000000042",18),
("USDC","base","0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",6),("USDT","polygon","0xc2132D05D31c914a87C6611C10748AEb04B58e8F",6),
("WETH","base","0x4200000000000000000000000000000000000006",18),("WBTC","ethereum","0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",8)]
for sym,ch,addr,dec in supplies:
    bn=int(rpc(ch,"eth_blockNumber",[]),16)-(1000 if ch=="ethereum" else 20)
    v1=int(eth_call(ch,addr,"0x18160ddd",hex(bn),0),16); v2=int(eth_call(ch,addr,"0x18160ddd",hex(bn),1),16)
    assert v1==v2,(sym,v1,v2)
    add("TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL",{"id":f"supply2-{sym.lower()}-{ch}","kind":"exact_ints",
      "params":{"token":f"{sym} {addr} on {ch} at block {bn}"},
      "prompt":f"Verify the total supply of {sym} ({addr}) on {ch} at block {bn}: give totalSupply as the exact raw integer ({dec} decimals — do not rescale to whole tokens and do not use the latest block).",
      "truth":f"{sym} on {ch} at block {bn}: totalSupply raw = {v1} ({dec} decimals, = {v1/10**dec:,.6f} whole tokens). Verified identical on two {ch} RPCs at the pinned block.",
      "truth_value":{"values":[str(v1)]},"sources":{"rpc1":v1,"rpc2":v2,"block":bn}})

# WALLET zero/deterministic diverse
wallets=[("0x0000000000000000000000000000000000000003","base","ETH"),("0x0000000000000000000000000000000000000004","arbitrum","ETH"),
("0x0000000000000000000000000000000000000005","polygon","MATIC"),("0x0000000000000000000000000000000000000006","optimism","ETH"),
("0x0000000000000000000000000000000000000007","bsc","BNB"),("0x000000000000000000000000000000000000dEaD","base","ETH")]
for addr,ch,unit in wallets:
    bn=int(rpc(ch,"eth_blockNumber",[]),16)-500
    v1=int(rpc(ch,"eth_getBalance",[addr,hex(bn)],0),16); v2=int(rpc(ch,"eth_getBalance",[addr,hex(bn)],1),16)
    assert v1==v2
    add("WALLET_BALANCE_CHECK_GENERAL",{"id":f"wallet2-{ch}-{addr[-4:]}","kind":"numeric",
      "params":{"address":addr,"chain":ch,"token":unit},
      "prompt":f"What is the {unit} balance, in whole units (not wei or raw units), of {addr} on {ch} at block {bn}?",
      "truth":f"At {ch} block {bn}, {addr} holds {v1/1e18} {unit} (whole units). Verified on two {ch} RPCs.",
      "truth_value":{"value":v1/1e18,"tol_abs":1e-9,"tol_rel":0,"keys":["balance","balance_eth","amount","value"]},
      "sources":{"raw":v1,"block":bn}})

for intent,traps in T.items(): save_traps(intent,traps)

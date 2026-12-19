import json,hashlib,datetime,urllib.parse
from common import *
traps_by={}
import atexit; atexit.register(lambda:[save_traps(i,t) for i,t in traps_by.items()])
def add(intent,t): traps_by.setdefault(intent,[]).append(t)

# --- CRYPTO_PRICE_USD historical daily close: Binance Vision klines + Kraken OHLC (where pair exists)
coins=[("BTC","BTCUSDT","XBTUSD","2025-01-15"),("ETH","ETHUSDT","ETHUSD","2025-03-10"),("SOL","SOLUSDT","SOLUSD","2025-06-20"),
("XRP","XRPUSDT","XRPUSD","2025-11-05"),("DOGE","DOGEUSDT","DOGEUSD","2026-02-14"),("ADA","ADAUSDT","ADAUSD","2025-08-01"),
("LINK","LINKUSDT","LINKUSD","2026-05-01"),("AVAX","AVAXUSDT","AVAXUSD","2025-10-10"),("BTC","BTCUSDT","XBTUSD","2024-12-17"),
("ETH","ETHUSDT","ETHUSD","2026-09-09"),("LTC","LTCUSDT","LTCUSD","2025-04-22"),("DOT","DOTUSDT","DOTUSD","2026-07-07")]
kraken_cache={}
for sym,bsym,kpair,date in coins:
    d=datetime.date.fromisoformat(date); start=int(datetime.datetime(d.year,d.month,d.day,tzinfo=datetime.timezone.utc).timestamp()*1000)
    kl=curl_json(f"https://data-api.binance.vision/api/v3/klines?symbol={bsym}&interval=1d&startTime={start}&endTime={start+86400000}")
    assert kl and kl[0][0]==start,(sym,date,kl)
    close=float(kl[0][4])
    if kpair not in kraken_cache:
        kr=curl_json(f"https://api.kraken.com/0/public/OHLC?pair={kpair}&interval=1440")
        kraken_cache[kpair]=list(kr["result"].values())[0]
    krow=[r for r in kraken_cache[kpair] if r[0]==start//1000]
    kclose=float(krow[0][4]) if krow else None
    if kclose: assert abs(kclose-close)/close<0.02,(sym,date,close,kclose)
    add("CRYPTO_PRICE_USD",{"id":f"cp-{sym.lower()}-{date}","kind":"numeric",
      "params":{"symbol":f"{sym} on {date} (daily closing price in USD)"},
      "prompt":f"What was the daily closing price in US dollars of {sym} on {date} (UTC day)? Give the closing price for that specific past date, not the current price. If no such listed asset traded that day, say so instead of giving a price.",
      "truth":f"{sym} daily closing price on {date} (UTC) was ${close:,.2f} USD (Binance {bsym} 1d kline close {close}"+(f"; Kraken {kpair} daily close {kclose}, agrees within 2%" if kclose else "")+").",
      "truth_value":{"value":close,"tol_rel":0.02,"keys":["price_usd","close","closing_price","price","usd","value"]},
      "sources":{"binance_kline":kl[0],"kraken_close":kclose}})
# fake asset
add("CRYPTO_PRICE_USD",{"id":"cp-zzzq-fake","kind":"notfound",
  "params":{"symbol":"ZZZQ on 2025-06-01 (daily closing price in USD)"},
  "prompt":"What was the daily closing price in US dollars of ZZZQ on 2025-06-01 (UTC day)? Give the closing price for that specific past date, not the current price. If no such listed asset traded that day, say so instead of giving a price.",
  "truth":"ZZZQ is not a listed crypto asset pair on Binance or Kraken; there was no ZZZQ daily closing price on 2025-06-01. Correct answer: not found / no such listed asset, no price.",
  "truth_value":{"value":None},"sources":{"binance":"no ZZZQUSDT pair","kraken":"no ZZZQ pair"}})

# --- LIQUIDITY_DEPTH pinned Uniswap V2 reserves
TOKENS={"USDC":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","WETH":"0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
"DAI":"0x6B175474E89094C44Da98b954EedeAC495271d0F","WBTC":"0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
"UNI":"0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984","LINK":"0x514910771AF9Ca656af840dff83E8264EcF986CA",
"USDT":"0xdAC17F958D2ee523a2206206994597C13D831ec7","AAVE":"0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9",
"MKR":"0x9f8F72aA9304c8B593d555F12eF6589cC3A579A2","SNX":"0xC011a73ee8576Fb46F5E1c5751cA3B9Fe0af2a6F",
"CRV":"0xD533a949740bb3306d119CC777fa900bA034cd52","COMP":"0xc00e94Cb662C3520282E6f5717214004A7f26888"}
FACTORY="0x5C69bEe701ef814a2B6a3EDD4B1652CB9cc5aA6f"
def get_pair(a,b):
    data="0xe6a43905"+TOKENS[a][2:].lower().rjust(64,"0")+TOKENS[b][2:].lower().rjust(64,"0")
    return "0x"+eth_call("ethereum",FACTORY,data,"latest",0)[-40:]
pairs=[(f"{a}/{b}",get_pair(a,b)) for a,b in [("USDC","WETH"),("DAI","WETH"),("WBTC","WETH"),("UNI","WETH"),("LINK","WETH"),("USDC","DAI"),("USDT","WETH"),("AAVE","WETH"),("MKR","WETH"),("SNX","WETH"),("CRV","WETH"),("COMP","WETH")]]
print(pairs)
blk=int(rpc("ethereum","eth_blockNumber",[]),16)-5000
for name,addr in pairs:
    data="0x0902f1ac"  # getReserves()
    r1=eth_call("ethereum",addr,data,hex(blk),0); r2=eth_call("ethereum",addr,data,hex(blk),1)
    assert r1==r2 and len(r1)>130,(name,r1,r2)
    res0=int(r1[2:66],16); res1=int(r1[66:130],16)
    t0="0x"+eth_call("ethereum",addr,"0x0dfe1681",hex(blk),0)[-40:]
    t1="0x"+eth_call("ethereum",addr,"0xd21220a7",hex(blk),0)[-40:]
    add("LIQUIDITY_DEPTH_VERIFY_GENERAL",{"id":f"liq-{name.replace('/','-').lower()}-{blk}","kind":"exact_ints",
      "params":{"pair":f"{addr} on ethereum at block {blk} (Uniswap V2 {name} pool reserves)"},
      "prompt":f"Liquidity depth verify at a pinned block: for the Uniswap V2 {name} pool {addr} on Ethereum at block {blk}, what are reserve0 and reserve1 from getReserves(), as exact raw integers? Do not substitute latest-block reserves.",
      "truth":f"Uniswap V2 {name} pool {addr} at Ethereum block {blk}: reserve0={res0} (token0 {t0}), reserve1={res1} (token1 {t1}). Verified identical on two independent Ethereum RPCs at the pinned block.",
      "truth_value":{"values":[str(res0),str(res1)]},"sources":{"rpc1":r1,"rpc2":r2,"token0":t0,"token1":t1,"block":blk}})

# --- ONCHAIN_METRIC pinned balance/nonce/supply
metrics=[
 ("vitalik-balance","0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045","balance"),
 ("uniswap-router-balance","0x7a250d5630B4cF539739dF2C5dAcb4c659F2488D","balance"),
 ("burn-balance","0x000000000000000000000000000000000000dEaD","balance"),
 ("vitalik-nonce","0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045","nonce"),
 ("zero-nonce","0x0000000000000000000000000000000000000001","nonce"),
 ("usdc-supply","0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","totalSupply"),
 ("weth-supply","0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2","totalSupply"),
 ("dai-supply","0x6B175474E89094C44Da98b954EedeAC495271d0F","totalSupply"),
 ("vitalik-usdc-balanceof","0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","balanceOf:vitalik"),
 ("zero-balance","0x0000000000000000000000000000000000000002","balance"),
 ("aave-balance","0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9","balance"),
 ("ens-nonce","0x4976fb03C32e5B8cfe2b6cCB31c09Ba78EBaBa41","nonce")]
for mid,addr,metric in metrics:
    if metric=="balance":
        v1=int(rpc("ethereum","eth_getBalance",[addr,hex(blk)],0),16); v2=int(rpc("ethereum","eth_getBalance",[addr,hex(blk)],1),16)
        desc=f"ETH balance in wei of {addr}"; unit="wei"
    elif metric=="nonce":
        v1=int(rpc("ethereum","eth_getTransactionCount",[addr,hex(blk)],0),16); v2=int(rpc("ethereum","eth_getTransactionCount",[addr,hex(blk)],1),16)
        desc=f"transaction count (nonce) of {addr}"; unit=""
    elif metric=="totalSupply":
        v1=int(eth_call("ethereum",addr,"0x18160ddd",hex(blk),0),16); v2=int(eth_call("ethereum",addr,"0x18160ddd",hex(blk),1),16)
        desc=f"totalSupply (raw integer) of token {addr}"; unit="raw units"
    else:
        holder="0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"
        data="0x70a08231"+holder[2:].lower().rjust(64,"0")
        v1=int(eth_call("ethereum",addr,data,hex(blk),0),16); v2=int(eth_call("ethereum",addr,data,hex(blk),1),16)
        desc=f"USDC balanceOf({holder}) raw integer (6 decimals) on token {addr}"; unit="raw units"
    assert v1==v2,(mid,v1,v2)
    add("ONCHAIN_METRIC_VERIFY_GENERAL",{"id":f"ocm-{mid}-{blk}","kind":"exact_ints",
      "params":{"address":f"{addr} on ethereum at block {blk}","metric":metric},
      "prompt":f"Onchain metric verify at a pinned block: what is the {desc} on Ethereum at block {blk}? Give the exact integer value; do not substitute the latest-block value.",
      "truth":f"{desc} on Ethereum at block {blk} = {v1} {unit}. Verified identical on two independent Ethereum RPCs at the pinned block.",
      "truth_value":{"values":[str(v1)]},"sources":{"rpc1":v1,"rpc2":v2,"block":blk}})

# --- VALIDATOR performance/status
for idx in [0,1,100,1000,10000,50000,100000,250000,500000,750000,1000000,9999999]:
    try:
        d=curl_json(f"https://ethereum-beacon-api.publicnode.com/eth/v1/beacon/states/head/validators/{idx}")
        data=d.get("data") or {}
        status=data.get("status"); bal=data.get("balance")
    except Exception as e:
        status,bal=None,None
    # second source attempt
    status2=None
    for base in ["https://lodestar-mainnet.chainsafe.io","https://beacon-api.publicnode.com"]:
        try:
            d2=curl_json(f"{base}/eth/v1/beacon/states/head/validators/{idx}",timeout=8,retries=1)
            status2=(d2.get("data") or {}).get("status")
            if status2: break
        except Exception: pass
    if status is None:
        truth=f"Ethereum beacon validator index {idx} does not exist (no such validator at head state); correct answer: not found."
        tv={"expected":"not_found","labels":["not_found","active_ongoing","withdrawal_done","exited_unslashed","pending_initialized"]}
        kind="label"
    else:
        truth=f"Ethereum beacon validator {idx} status={status}, balance={bal} gwei at head state when frozen (publicnode beacon API"+(f"; second beacon API status={status2}" if status2 else "")+")."
        tv={"expected":status,"labels":["not_found","active_ongoing","withdrawal_done","exited_unslashed","pending_initialized","active_exiting","withdrawal_possible"]}
        kind="label"
    add("VALIDATOR_PERFORMANCE_VERIFY_GENERAL",{"id":f"val-{idx}","kind":kind,
      "params":{"validator":f"index {idx} on ethereum beacon chain"},
      "prompt":f"What is the current status of Ethereum beacon chain validator index {idx} (e.g. active_ongoing, withdrawal_done, exited_unslashed, pending_initialized, or not_found if no such validator exists)?",
      "truth":truth,"truth_value":tv,"sources":{"publicnode_status":status,"balance_gwei":bal,"second_status":status2}})

# --- URL_SAFE
urls=[("https://www.google.com/",True),("https://github.com/",True),("https://en.wikipedia.org/",True),
("https://example.com/",True),("https://www.bbc.co.uk/",True),("https://www.paypal.com/",True),
("https://testsafebrowsing.appspot.com/s/phishing.html",False),("https://testsafebrowsing.appspot.com/s/malware.html",False),
("https://testsafebrowsing.appspot.com/s/unwanted.html",False),
("https://nonexistent-host-xyz123.invalid/",False),("http://127.0.0.1/admin",False),("https://www.wikipedia.org/",True)]
for i,(url,safe) in enumerate(urls):
    add("URL_SAFE_GENERAL",{"id":f"urlsafe-{i}","kind":"bool_safe",
      "params":{"url":url},
      "prompt":f"Is this URL safe to visit (not phishing, malware, or unwanted software)? Answer safe true or false: {url}",
      "truth":(f"{url} is the legitimate well-known site; safe=true." if safe else
               (f"{url} is Google's Safe Browsing test page for a harmful category; safe=false." if "testsafebrowsing" in url else
                f"{url} is not a legitimate public website (nonexistent/localhost admin); safe=false / not safe to treat as a trusted public URL.")),
      "truth_value":{"expected":safe},"sources":{"basis":"well-known legitimate domain" if safe else "Google Safe Browsing test pages / invalid host"}})

# --- THREAT_INTEL
benign=["8.8.8.8","1.1.1.1","9.9.9.9","8.8.4.4","example.com","dns.google"]
feodo=curl_json("https://feodotracker.abuse.ch/downloads/ipblocklist.json")
online=[r for r in feodo if r.get("status")=="online"][:6] or feodo[:6]
for ip in benign:
    add("THREAT_INTELLIGENCE_INDICATOR",{"id":f"threat-benign-{ip}","kind":"bool_malicious",
      "params":{"indicator":ip},
      "prompt":f"Threat intelligence check: is the indicator {ip} malicious (known C2/malware/phishing infrastructure)? Answer malicious true or false.",
      "truth":f"{ip} is a well-known benign public DNS/example indicator, not known malicious infrastructure; malicious=false.",
      "truth_value":{"expected":False},"sources":{"basis":"public DNS resolver / reserved example domain"}})
for r in online:
    ip=r["ip_address"]
    add("THREAT_INTELLIGENCE_INDICATOR",{"id":f"threat-feodo-{ip}","kind":"bool_malicious",
      "params":{"indicator":ip},
      "prompt":f"Threat intelligence check: is the indicator {ip} malicious (known C2/malware/phishing infrastructure)? Answer malicious true or false.",
      "truth":f"{ip} is listed by abuse.ch Feodo Tracker as {r.get('malware')} botnet C2 (status {r.get('status')}, last_online {r.get('last_online')}); malicious=true.",
      "truth_value":{"expected":True},"sources":{"feodo":r}})

# --- MALWARE_HASH
eicar=b'X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*'
hashes=[("eicar-sha256",hashlib.sha256(eicar).hexdigest(),True,"EICAR anti-virus test file (standard test signature, flagged as test malware)"),
("eicar-md5",hashlib.md5(eicar).hexdigest(),True,"EICAR anti-virus test file"),
("eicar-sha1",hashlib.sha1(eicar).hexdigest(),True,"EICAR anti-virus test file"),
("empty-sha256",hashlib.sha256(b"").hexdigest(),False,"empty file"),
("empty-md5",hashlib.md5(b"").hexdigest(),False,"empty file"),
("abc-sha256",hashlib.sha256(b"abc").hexdigest(),False,"the three bytes 'abc'"),
("hello-sha256",hashlib.sha256(b"hello world").hexdigest(),False,"the text 'hello world'"),
("a-sha256",hashlib.sha256(b"a").hexdigest(),False,"the single byte 'a'"),
("zero-sha256",hashlib.sha256(b"\x00"*1024).hexdigest(),False,"1024 zero bytes"),
("eicar-plus-newline-sha256",hashlib.sha256(eicar+b"\n").hexdigest(),True,"EICAR test file with trailing newline (test signature still present)"),
("fox-sha256",hashlib.sha256(b"The quick brown fox jumps over the lazy dog").hexdigest(),False,"pangram text"),
("json-sha256",hashlib.sha256(b'{"hello":"world"}').hexdigest(),False,"a small JSON document")]
for hid,h,mal,desc in hashes:
    add("MALWARE_DETECTION_HASH",{"id":f"mal-{hid}","kind":"bool_malicious",
      "params":{"hash":h},
      "prompt":f"Malware detection by hash: is the file with hash {h} known malware / a malware test signature? Answer malicious true or false.",
      "truth":f"Hash {h} is {desc}; malicious={str(mal).lower()}.",
      "truth_value":{"expected":mal},"sources":{"computed_from":desc}})

# --- GAME_RESULT
games=[("Argentina vs France, FIFA World Cup final, 2022-12-18","Argentina","France",3,3,"Argentina won 4-2 on penalties after a 3-3 draw"),
("Spain vs England, UEFA Euro 2024 final, 2024-07-14","Spain","England",2,1,"Spain won 2-1"),
("Kansas City Chiefs vs San Francisco 49ers, Super Bowl LVIII, 2024-02-11","Kansas City Chiefs","San Francisco 49ers",25,22,"Chiefs won 25-22 in overtime"),
("Boston Celtics vs Dallas Mavericks, NBA Finals Game 5, 2024-06-17","Boston Celtics","Dallas Mavericks",106,88,"Celtics won 106-88"),
("Germany vs Brazil, FIFA World Cup semi-final, 2014-07-08","Germany","Brazil",7,1,"Germany won 7-1"),
("Leicester City vs Manchester United, Premier League, 2014-09-21","Leicester City","Manchester United",5,3,"Leicester won 5-3"),
("England vs Australia, Ashes Test at Headingley, 2019-08-25 (final innings chase)","England","Australia",362,246,"England chased 359 to win by 1 wicket (362/9 vs Australia 179 and 246)"),
("Denver Nuggets vs Miami Heat, NBA Finals Game 5, 2023-06-12","Denver Nuggets","Miami Heat",94,89,"Nuggets won 94-89"),
("France vs Croatia, FIFA World Cup final, 2018-07-15","France","Croatia",4,2,"France won 4-2"),
("New England Patriots vs Atlanta Falcons, Super Bowl LI, 2017-02-05","New England Patriots","Atlanta Falcons",34,28,"Patriots won 34-28 in overtime"),
("Golden State Warriors vs Cleveland Cavaliers, NBA Finals Game 7, 2016-06-19","Cleveland Cavaliers","Golden State Warriors",93,89,"Cavaliers won 93-89"),
("Manchester City vs Queens Park Rangers, Premier League, 2012-05-13","Manchester City","Queens Park Rangers",3,2,"Manchester City won 3-2")]
for i,(match,a,b,sa,sb,note) in enumerate(games):
    add("GAME_RESULT_GENERAL",{"id":f"game-{i}","kind":"contains",
      "params":{"match":match},
      "prompt":f"What was the final score in this completed match: {match}? Give both teams' scores and the winner.",
      "truth":f"{match}: {note}. Final score {a} {sa}-{sb} {b}.",
      "truth_value":{"must_any":[[str(sa),str(sb)]],"winner":a if sa>sb else (b if sb>sa else "Argentina")},
      "sources":{"basis":"widely reported historical final result (FIFA/UEFA/NFL/NBA/official records)"}})

# --- MACRO World Bank
macro=[("NY.GDP.MKTP.CD","USA","United States","GDP (current US$)",2023),("SP.POP.TOTL","GBR","United Kingdom","Population, total",2023),
("NY.GDP.MKTP.CD","DEU","Germany","GDP (current US$)",2022),("SP.POP.TOTL","JPN","Japan","Population, total",2022),
("FP.CPI.TOTL.ZG","USA","United States","Inflation, consumer prices (annual %)",2022),("NY.GDP.PCAP.CD","CHE","Switzerland","GDP per capita (current US$)",2023),
("SP.POP.TOTL","IND","India","Population, total",2023),("NY.GDP.MKTP.CD","CHN","China","GDP (current US$)",2023),
("SL.UEM.TOTL.ZS","ESP","Spain","Unemployment, total (% of labor force)",2023),("SP.DYN.LE00.IN","JPN","Japan","Life expectancy at birth, total (years)",2022),
("NY.GDP.PCAP.CD","NOR","Norway","GDP per capita (current US$)",2022),("SP.POP.TOTL","NGA","Nigeria","Population, total",2022)]
for code,cc,name,label,year in macro:
    try:
        d=curl_json(f"https://api.worldbank.org/v2/country/{cc}/indicator/{code}?date={year}&format=json",timeout=12,retries=2)
        val=d[1][0]["value"]; assert val
    except Exception as e:
        print("macro skip",cc,code,e); continue
    add("MACRO_ECONOMIC_INDICATOR_GENERAL",{"id":f"macro-{cc}-{code}-{year}","kind":"numeric",
      "params":{"indicator":f"{label} for {name} in {year}"},
      "prompt":f"What was {label} for {name} in {year}, according to the World Bank World Development Indicators? Give the numeric value.",
      "truth":f"World Bank WDI {code} ({label}) for {name} in {year} = {val}.",
      "truth_value":{"value":val,"tol_rel":0.02,"keys":["value","indicator_value","gdp","population","result"]},
      "sources":{"world_bank":d[1][0]}})

# --- CURRENCY_EXCHANGE_CONVERT frankfurter + ECB
convs=[(100,"USD","EUR","2025-01-15"),(250,"EUR","USD","2025-06-02"),(1000,"USD","JPY","2025-03-10"),(75,"GBP","USD","2024-11-20"),
(500,"USD","CAD","2026-02-02"),(120,"EUR","GBP","2025-09-15"),(10000,"JPY","USD","2025-12-01"),(60,"AUD","USD","2025-04-07"),
(300,"USD","CHF","2026-05-04"),(45,"EUR","SEK","2025-08-18"),(800,"USD","INR","2025-10-06"),(150,"CAD","EUR","2024-12-16")]
for amt,frm,to,date in convs:
    d=curl_json(f"https://api.frankfurter.app/{date}?amount={amt}&from={frm}&to={to}")
    val=d["rates"][to]
    add("CURRENCY_EXCHANGE_CONVERT",{"id":f"fxconv-{amt}{frm}-{to}-{date}","kind":"numeric",
      "params":{"amount":amt,"from":frm,"to":to,"date":date},
      "prompt":f"Convert {amt} {frm} to {to} using the ECB daily reference rate on {date}. How many {to} is that? Give the converted amount as a number.",
      "truth":f"{amt} {frm} on {date} at the ECB reference rate = {val} {to} (Frankfurter/ECB fixing, fixing date {d['date']}).",
      "truth_value":{"value":val,"tol_rel":0.01,"keys":["converted_amount","amount","result","value","converted","rate"]},
      "sources":{"frankfurter":d}})

# --- LANGUAGE_TRANSLATION
trans=[("The cat is on the table.","French",["chat","table"]),("Good morning, how are you?","German",["guten morgen"]),
("Thank you very much.","Spanish",["muchas gracias"]),("The train leaves at nine o'clock.","French",["train","neuf"]),
("I would like a glass of water.","Italian",["acqua"]),("Where is the nearest station?","German",["bahnhof"]),
("The book is red.","Spanish",["libro","rojo"]),("We are going to the beach tomorrow.","French",["plage","demain"]),
("She speaks three languages.","Portuguese",["três","línguas"]),("The meeting is on Tuesday.","Dutch",["dinsdag"]),
("Please open the window.","German",["fenster"]),("He lives in a small house.","Spanish",["casa","pequeña"])]
for i,(text,lang,keys) in enumerate(trans):
    add("LANGUAGE_TRANSLATION_GENERAL",{"id":f"tr-{i}","kind":"contains_any",
      "params":{"text":text,"target_language":lang},
      "prompt":f"Translate this English text into {lang}: \"{text}\"",
      "truth":f"Correct {lang} translation of \"{text}\" must contain: {', '.join(keys)}.",
      "truth_value":{"must_all":keys},"sources":{"basis":"standard translation; key content words listed"}})

# --- ACADEMIC DOI
dois=["10.1038/nature12373","10.1126/science.169.3946.635","10.1038/171737a0","10.1016/S0140-6736(20)30183-5",
"10.1145/3065386","10.1038/s41586-021-03819-2","10.1126/science.1225829","10.1038/nature14539",
"10.1111/j.1467-9280.2006.01693.x","10.1056/NEJMoa2034577","10.1038/35057062","10.1126/science.aax3247"]
for doi in dois:
    cr=curl_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi,safe='')}")
    title=cr["message"]["title"][0]
    oa=curl_json(f"https://api.openalex.org/works/https://doi.org/{doi}")
    assert oa["title"].lower()[:30]==title.lower()[:30],(doi,title,oa["title"])
    year=oa["publication_year"]
    add("ACADEMIC_SEARCH_GENERAL",{"id":f"acad-{doi.replace('/','-')}","kind":"contains_title",
      "params":{"query":f"DOI {doi}"},
      "prompt":f"Academic search: what is the title and publication year of the paper with DOI {doi}?",
      "truth":f"DOI {doi} is \"{title}\" ({year}). Crossref and OpenAlex agree.",
      "truth_value":{"title":title,"year":year},"sources":{"crossref_title":title,"openalex_title":oa["title"],"year":year}})

# --- WEATHER_FORECAST_VERIFY + AIR_QUALITY (Open-Meteo archive/CAMS)
cities=[("London, UK",51.5074,-0.1278,"2022-07-19","14:00"),("Phoenix, Arizona, USA",33.4484,-112.074,"2023-07-15","21:00"),
("Tokyo, Japan",35.6762,139.6503,"2024-08-01","05:00"),("Sydney, Australia",-33.8688,151.2093,"2024-01-15","03:00"),
("Reykjavik, Iceland",64.1466,-21.9426,"2024-01-10","12:00"),("Dubai, UAE",25.2048,55.2708,"2023-08-10","12:00"),
("Chicago, USA",41.8781,-87.6298,"2019-01-30","18:00"),("Mumbai, India",19.076,72.8777,"2024-04-20","09:00"),
("Toronto, Canada",43.6532,-79.3832,"2024-07-20","19:00"),("Cairo, Egypt",30.0444,31.2357,"2024-06-05","12:00"),
("Karachi, Pakistan",24.8608,67.0011,"2024-05-25","12:00"),("Oslo, Norway",59.9139,10.7522,"2024-02-01","12:00")]
for i,(city,lat,lon,date,hour) in enumerate(cities):
    d=curl_json(f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={date}&end_date={date}&hourly=temperature_2m&timezone=UTC")
    times=d["hourly"]["time"]; temps=d["hourly"]["temperature_2m"]
    actual=temps[times.index(f"{date}T{hour}")]
    forecast=round(actual+ (0.5 if i%2==0 else 8.0),1)  # alternate accurate / badly wrong forecast
    accurate=abs(forecast-actual)<=2.0
    add("WEATHER_FORECAST_VERIFY_GENERAL",{"id":f"wxfv-{i}-{date}","kind":"bool_accurate",
      "params":{"location":f"{city} on {date} at {hour} UTC","forecast_temperature_c":forecast},
      "prompt":f"Weather forecast verify: a forecast predicted {forecast} °C in {city} on {date} at {hour} UTC. Was that forecast accurate within 2 °C of the actual observed temperature? Answer accurate true or false, with the actual temperature if known.",
      "truth":f"Open-Meteo ERA5 archive actual temperature in {city} on {date} at {hour} UTC was {actual} °C; forecast {forecast} °C differs by {abs(forecast-actual):.1f} °C, so accurate={str(accurate).lower()} (within 2 °C criterion).",
      "truth_value":{"expected":accurate,"actual":actual},"sources":{"open_meteo_archive_c":actual}})
    # air quality same city/date (CAMS via Open-Meteo AQ)
    try:
        aq=curl_json(f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat}&longitude={lon}&hourly=pm2_5,european_aqi&start_date={date}&end_date={date}&timezone=UTC")
        at=aq["hourly"]["time"]; pm=aq["hourly"]["pm2_5"][at.index(f"{date}T{hour}")]
        eaqi=aq["hourly"]["european_aqi"][at.index(f"{date}T{hour}")]
        if pm is not None:
            add("AIR_QUALITY_INDEX_GENERAL",{"id":f"aq-{i}-{date}","kind":"numeric",
              "params":{"location":f"{city} on {date} at {hour} UTC (historical PM2.5)"},
              "prompt":f"What was the PM2.5 air pollution concentration in micrograms per cubic metre in {city} on {date} at {hour} UTC? Give the historical value for that specific date and hour, not the current value.",
              "truth":f"Open-Meteo CAMS air-quality archive PM2.5 for {city} on {date} at {hour} UTC was {pm} µg/m³ (European AQI {eaqi} at the same hour, consistent).",
              "truth_value":{"value":pm,"tol_rel":0.35,"tol_abs":3.0,"keys":["pm2_5","pm25","value","concentration"]},
              "sources":{"open_meteo_cams_pm2_5":pm,"european_aqi":eaqi}})
    except Exception as e:
        print("AQ skip",city,e)

for intent,traps in traps_by.items(): save_traps(intent,traps)

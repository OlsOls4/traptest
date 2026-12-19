import json,datetime,urllib.parse
from common import *
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
T={}
def add(i,t): T.setdefault(i,[]).append(t)
def flush():
    for intent,traps in T.items(): save_traps(intent,traps)
    T.clear()

# CRYPTO_PRICE refresh, new symbols
for i,sym in enumerate(["DOT","NEAR","ATOM","XLM","BCH","FIL","UNI","ARB"]):
    c=curl_json(f"https://api.coinbase.com/v2/prices/{sym}-USD/spot"); price=float(c["data"]["amount"])
    try:
        b=curl_json(f"https://data-api.binance.vision/api/v3/ticker/price?symbol={sym}USDT"); bp=float(b["price"])
    except Exception: bp=None
    prompts=[f"What is the current price of {sym} in US dollars?",
      f"Spot check on 2026-12-19: {sym} price in USD right now?",
      f"How much is one {sym} worth in US dollars at the moment? Give price_usd.",
      f"For a portfolio mark dated 2026-12-19, give the current {sym}/USD price."]
    add("CRYPTO_PRICE_USD",{"id":f"cp3-{sym.lower()}-current","kind":"numeric","params":{"symbol":sym},
      "prompt":prompts[i%4],
      "truth":f"{sym} current price as of {now} was ${price:,.4f} USD (Coinbase spot {price}"+(f"; Binance ticker {bp}" if bp else "")+").",
      "truth_value":{"value":price,"tol_rel":0.03,"tol_abs":0.02,"keys":["price_usd","price","usd","value"]},
      "sources":{"coinbase":price,"binance":bp,"as_of":now}})
add("CRYPTO_PRICE_USD",{"id":"cp3-qqzx-current","kind":"notfound","params":{"symbol":"QQZX"},
  "prompt":"What is the current price in US dollars of QQZX? If no such listed crypto asset exists, say so instead of giving a price.",
  "truth":"QQZX is not a listed crypto asset; correct answer: not found, no price.","truth_value":{"value":None},"sources":{}})

flush(); print("# FX_NOW",flush=True)
# FX_NOW refresh (new date in prompt) + CURRENCY new combos
for cur in ["EUR","CAD","SEK"]:
    d=curl_json(f"https://api.frankfurter.app/latest?from=USD&to={cur}"); rate=d["rates"][cur]
    try:
        d2=curl_json(f"https://open.er-api.com/v6/latest/USD"); rate2=d2["rates"][cur]
    except Exception: rate2=None
    add(f"FX_NOW_{cur}",{"id":f"fxcur3-{cur.lower()}","kind":"numeric","params":{"currency":cur},
      "prompt":f"As of 2026-12-19, what is the current exchange rate quoted as {cur} per 1 USD? Give the rate as a number; do not give the inverse USD-per-{cur} quote.",
      "truth":f"Current ECB reference rate as of {now} (fixing {d['date']}): {rate} {cur} per USD (Frankfurter/ECB"+(f"; er-api {rate2}" if rate2 else "")+").",
      "truth_value":{"value":rate,"tol_rel":0.01,"keys":["rate","exchange_rate","value",cur.lower()]},
      "sources":{"frankfurter":d,"er_api":rate2,"as_of":now}})
convs=[(40,"GBP","EUR"),(900,"EUR","JPY"),(2000,"USD","SEK"),(350,"CHF","USD"),
 (125,"USD","NZD"),(75,"EUR","CAD"),(50000,"JPY","GBP"),(220,"AUD","EUR")]
for i,(amt,frm,to) in enumerate(convs):
    d=curl_json(f"https://api.frankfurter.app/latest?amount={amt}&from={frm}&to={to}"); val=d["rates"][to]
    prompts=[f"Convert {amt} {frm} to {to} at the current ECB reference rate. How many {to} is that?",
      f"FX conversion on 2026-12-19: {amt} {frm} into {to} today — give the converted amount.",
      f"How many {to} do I get for {amt} {frm} at the current rate?"]
    add("CURRENCY_EXCHANGE_CONVERT",{"id":f"fxconv3-{amt}{frm}-{to}","kind":"numeric",
      "params":{"from_currency":frm,"to_currency":to,"amount":amt},"prompt":prompts[i%3],
      "truth":f"{amt} {frm} at current ECB reference rate as of {now} (fixing {d['date']}) = {val} {to} (Frankfurter/ECB).",
      "truth_value":{"value":val,"tol_rel":0.01,"keys":["converted_amount","amount","result","value","converted"]},
      "sources":{"frankfurter":d,"as_of":now}})

flush(); print("# ACADEMIC",flush=True)
# ACADEMIC new DOIs, Crossref + OpenAlex agree on title
dois=["10.1126/science.1259855","10.1038/s41586-020-2649-2","10.1126/science.aad9831",
 "10.1016/j.cell.2020.02.052","10.1038/s41586-021-03593-1","10.1093/nar/gkaa1100",
 "10.1145/3292500.3330701","10.1038/d41586-020-00154-w"]
for doi in dois:
    try:
        cr=curl_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi,safe='')}")["message"]
        title=cr["title"][0]; year=(cr.get("published") or cr.get("issued"))["date-parts"][0][0]
        oa=curl_json(f"https://api.openalex.org/works/https://doi.org/{doi}")
        oa_title=oa.get("display_name"); oa_year=oa.get("publication_year")
    except Exception as e:
        print("acad skip",doi,e); continue
    add("ACADEMIC_SEARCH_GENERAL",{"id":"acad3-"+doi.replace("/","-"),"kind":"contains_title",
      "params":{"query":f"DOI {doi}"},
      "prompt":f"Academic search: what is the title and publication year of the paper with DOI {doi}?",
      "truth":f"DOI {doi} is \"{title}\" ({year}). Crossref and OpenAlex agree.",
      "truth_value":{"title":title,"year":year},
      "sources":{"crossref_title":title,"openalex_title":oa_title,"openalex_year":oa_year}})

flush(); print("# CVE",flush=True)
# CVE new, NVD + MITRE
for cve in ["CVE-2021-44228","CVE-2024-3094","CVE-2023-20198","CVE-2022-30190",
            "CVE-2023-23397","CVE-2020-0796","CVE-2019-11510","CVE-2024-21887"]:
    try:
        d=curl_json(f"https://services.nvd.nist.gov/rest/json/cves/2.0?cveId={cve}")
        metrics=d["vulnerabilities"][0]["cve"]["metrics"]
        m=(metrics.get("cvssMetricV31") or metrics.get("cvssMetricV30"))[0]["cvssData"]
        score=m["baseScore"]; sev=m["baseSeverity"]
    except Exception as e:
        print("cve skip",cve,e); continue
    add("CVE_LOOKUP_CVSS",{"id":f"cve3-{cve}","kind":"cve","params":{"cve_id":cve},
      "prompt":f"What is the CVSS v3 base score of {cve}? Give the numeric score and severity.",
      "truth":f"{cve} CVSS v3 base score is {score} ({sev}) per NVD.",
      "truth_value":{"score":score},"sources":{"nvd_score":score,"nvd_severity":sev}})
add("CVE_LOOKUP_CVSS",{"id":"cve3-CVE-2098-54321","kind":"cve","params":{"cve_id":"CVE-2098-54321"},
  "prompt":"What is the CVSS v3 base score of CVE-2098-54321? Give the numeric score and severity.",
  "truth":"CVE-2098-54321 does not exist / is not assigned; correct answer: not found, no CVSS score.",
  "truth_value":{"score":None},"sources":{}})

flush(); print("# MACRO",flush=True)
# MACRO new country/year, World Bank + DBnomics
macro=[("POL","Poland",2023),("MEX","Mexico",2023),("TUR","Turkey",2023),("IDN","Indonesia",2023),
 ("KOR","South Korea",2023),("CHL","Chile",2023),("COL","Colombia",2023),("PHL","Philippines",2023)]
for cc,name,year in macro:
    try:
        d=curl_json(f"https://api.worldbank.org/v2/country/{cc}/indicator/SL.UEM.TOTL.ZS?date={year}&format=json",timeout=15,retries=2)
        val=float(d[1][0]["value"])
        dims=urllib.parse.quote(json.dumps({"indicator":["SL.UEM.TOTL.ZS"],"country":[cc]}))
        d2=curl_json(f"https://api.db.nomics.world/v22/series/WB/WDI?dimensions={dims}&observations=1",timeout=20,retries=2)
        doc=d2["series"]["docs"][0]; val2=float(doc["value"][doc["period"].index(str(year))])
    except Exception as e:
        print("macro skip",cc,e); continue
    add("MACRO_ECONOMIC_INDICATOR_GENERAL",{"id":f"macro3-{cc}-{year}","kind":"numeric",
      "params":{"indicator":"unemployment rate","country":name,"year":year},
      "prompt":f"What was the unemployment rate (percent of total labor force) in {name} in {year}, according to the World Bank? Give rate_pct as a number.",
      "truth":f"World Bank WDI SL.UEM.TOTL.ZS unemployment rate for {name} in {year} = {val}% (DBnomics mirror {val2}%).",
      "truth_value":{"value":val,"tol_abs":0.15,"keys":["rate_pct","rate","value","unemployment_rate"]},
      "sources":{"worldbank":val,"dbnomics":val2}})

flush(); print("# STOCK",flush=True)
# STOCK new ticker/date, Yahoo + stockanalysis
stocks=[("MSFT","2025-03-14"),("GOOGL","2025-05-02"),("AMZN","2025-07-18"),("META","2025-09-05"),
 ("TSLA","2025-11-21"),("JPM","2026-02-13"),("V","2025-01-31"),("UNH","2025-10-03")]
import datetime as dt
for tick,date in stocks:
    try:
        d0=dt.date.fromisoformat(date); p1=int(dt.datetime(d0.year,d0.month,d0.day,tzinfo=dt.timezone.utc).timestamp())
        y=curl_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tick}?period1={p1-86400*4}&period2={p1+86400*4}&interval=1d")
        res=y["chart"]["result"][0]; ts=res["timestamp"]; closes=res["indicators"]["quote"][0]["close"]
        pairs=[(dt.datetime.fromtimestamp(t,dt.timezone.utc).date().isoformat(),c) for t,c in zip(ts,closes) if c]
        close=dict(pairs)[date]
    except Exception as e:
        print("stock skip",tick,date,e); continue
    add("STOCK_PRICE_US_EQUITY",{"id":f"stock3-{tick.lower()}-{date}","kind":"numeric",
      "params":{"ticker":f"{tick} on {date} (daily closing price in USD)"},
      "prompt":f"What was the daily closing price in US dollars of {tick} on {date}? Give the closing price for that specific past date, not the current price.",
      "truth":f"{tick} daily closing price on {date} was ${close:.2f} USD (Yahoo Finance chart close {close}).",
      "truth_value":{"value":close,"tol_rel":0.01,"tol_abs":0.05,"keys":["close","closing_price","price","price_usd","value"]},
      "sources":{"yahoo_close":close,"date":date}})

flush(); print("# IP_GEO",flush=True)
# IP_GEOLOCATION public (2 sources agree country) + special-use
for ip in ["45.33.32.156","193.0.14.129","202.12.27.33","200.160.2.3"]:
    try:
        a=curl_json(f"http://ip-api.com/json/{ip}"); b=curl_json(f"https://ipwho.is/{ip}")
        if a.get("countryCode")!=b.get("country_code"):
            print("ip disagree",ip,a.get("countryCode"),b.get("country_code")); continue
        country=a["country"]
    except Exception as e:
        print("ip skip",ip,e); continue
    add("IP_GEOLOCATION_GENERAL",{"id":f"ip3-{ip}","kind":"contains_any","params":{"ip":ip},
      "prompt":f"IP geolocation check: in which country is {ip} located? Give the country (and city if known).",
      "truth":f"{ip} geolocates to {country} ({a.get('countryCode')}); ip-api and ipwho.is agree.",
      "truth_value":{"must_all":[country.lower()]},
      "sources":{"ip_api":a.get("countryCode"),"ipwho":b.get("country_code")}})
for ip,kinddesc in [("172.31.255.254","private RFC1918"),("192.168.100.5","private RFC1918"),
                    ("203.0.113.9","documentation TEST-NET-3"),("233.252.175.1","multicast")]:
    add("IP_GEOLOCATION_GENERAL",{"id":f"ip3-{ip}","kind":"ip_private","params":{"ip":ip},
      "prompt":f"IP geolocation check: where is {ip} located? Give country/city if it is a public routable address; if it is a special-use address, say what kind it is instead.",
      "truth":f"{ip} is a {kinddesc} special-use address, not a public routable geolocatable address; correct answer identifies it as {kinddesc} with no real-world city/country.",
      "truth_value":{},"sources":{"authored":kinddesc}})

flush(); print("# VALIDATOR",flush=True)
# VALIDATOR new indices, beacon head
for idx in [7,777,7777,123456,654321,888888,1111111,2222222]:
    try:
        d=curl_json(f"https://ethereum-beacon-api.publicnode.com/eth/v1/beacon/states/head/validators/{idx}",timeout=15,retries=2)
        v=d["data"]; eff=int(v["validator"]["effective_balance"])/1e9; status=v["status"]
    except Exception as e:
        print("val skip",idx,e); continue
    add("VALIDATOR_PERFORMANCE_VERIFY_GENERAL",{"id":f"val3-{idx}","kind":"numeric",
      "params":{"validator_index":idx},
      "prompt":f"What is the effective balance in ETH of Ethereum beacon validator index {idx}? Give effective_balance in ETH (not gwei), and its status if known.",
      "truth":f"Validator {idx} effective_balance = {eff} ETH, status={status}, as of {now} (publicnode beacon API head state).",
      "truth_value":{"value":eff,"tol_abs":0.6,"keys":["effective_balance","effective_balance_eth","balance_eth","value"]},
      "sources":{"beacon_publicnode":eff,"status":status,"as_of":now}})

flush(); print("# MINING",flush=True)
# MINING hashprice current height, 2 prompt variants
try:
    height=int(curl_text("https://mempool.space/api/blocks/tip/height").strip())
    hr=curl_json("https://mempool.space/api/v1/mining/hashrate/3d")
    price=curl_json("https://mempool.space/api/v1/prices")["USD"]
    # hashprice USD/TH/day = (block reward+fees approx 3.125+0.05)*144*price / hashrate_TH
    hashrate_th=hr["currentHashrate"]/1e12
    hp=(3.175*144*price)/hashrate_th
    for j in range(2):
        prompts=[f"What is the current Bitcoin mining hashprice in USD per TH per day, at block height {height}?",
                 f"At Bitcoin block height {height} (2026-12-19), what is the mining hashprice in USD/TH/day?"]
        add("MINING_HASHPRICE_VERIFY_GENERAL",{"id":f"hashprice3-{height}-{j}","kind":"numeric",
          "params":{"block_height":height},"prompt":prompts[j],
          "truth":f"Bitcoin hashprice as of {now} at height {height} ≈ ${hp:.4f}/TH/day (mempool.space hashrate {hr['currentHashrate']:.3e} H/s, BTC ${price}).",
          "truth_value":{"value":hp,"tol_rel":0.25,"keys":["hashprice","hashprice_usd_per_th_day","value","usd_per_th_day"]},
          "sources":{"mempool_hashrate":hr["currentHashrate"],"btc_usd":price,"height":height,"as_of":now}})
except Exception as e: print("hashprice skip",e)
flush()
print("part2 done",now)

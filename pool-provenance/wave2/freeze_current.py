import json,datetime,urllib.parse
from common import *
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
T={}
def flush():
    for intent,traps in list(T.items()):
        if intent=="THREAT_INTELLIGENCE_INDICATOR":
            cur=json.load(open(f"traps-{intent}.json")); cur["traps"]=[t for t in cur["traps"] if not t["id"].startswith("threat2")]+traps
            json.dump(cur,open(f"traps-{intent}.json","w"),indent=1)
        elif intent.startswith("FX_NOW_"):
            import os
            cur=json.load(open(f"traps-{intent}.json")) if os.path.exists(f"traps-{intent}.json") else {"intent":intent,"traps":[]}
            cur["traps"]=[t for t in cur["traps"] if not t["id"].startswith("fxcur")]+traps
            json.dump(cur,open(f"traps-{intent}.json","w"),indent=1)
        else: save_traps(intent,traps)
    T.clear()
def add(i,t): T.setdefault(i,[]).append(t)

# CRYPTO_PRICE current, diverse symbols incl stable/fake
syms=["BTC","ETH","SOL","XRP","DOGE","ADA","LINK","AVAX","USDC","USDT","LTC","ZZZQ"]
for i,sym in enumerate(syms):
    if sym=="ZZZQ":
        add("CRYPTO_PRICE_USD",{"id":"cp2-zzzq-current","kind":"notfound","params":{"symbol":"ZZZQ"},
          "prompt":"What is the current price in US dollars of ZZZQ? If no such listed crypto asset exists, say so instead of giving a price.",
          "truth":"ZZZQ is not a listed crypto asset; correct answer: not found, no price.","truth_value":{"value":None},"sources":{}}); continue
    # Binance ticker + Coinbase spot
    c=curl_json(f"https://api.coinbase.com/v2/prices/{sym}-USD/spot"); price=float(c["data"]["amount"])
    try:
        b=curl_json(f"https://data-api.binance.vision/api/v3/ticker/price?symbol={sym}USDT"); cprice=float(b["price"])
    except Exception: cprice=None
    prompts=[f"What is the current price of {sym} in US dollars?",
    f"Spot check: {sym} price in USD right now?",
    f"How much is one {sym} worth in US dollars at the moment? Give price_usd.",
    f"For a portfolio mark, give the current {sym}/USD price."]
    add("CRYPTO_PRICE_USD",{"id":f"cp2-{sym.lower()}-current","kind":"numeric","params":{"symbol":sym},
      "prompt":prompts[i%4],
      "truth":f"{sym} current price as of {now} was ${price:,.4f} USD (Coinbase spot {price}"+(f"; Binance ticker {cprice}" if cprice else "")+").",
      "truth_value":{"value":price,"tol_rel":0.03,"tol_abs":0.02,"keys":["price_usd","price","usd","value"]},
      "sources":{"binance":price,"coinbase":cprice,"as_of":now}})

flush()
# FX current EUR/CAD/SEK + CURRENCY convert current
for cur in ["EUR","CAD","SEK"]:
    d=curl_json(f"https://api.frankfurter.app/latest?from=USD&to={cur}")
    rate=d["rates"][cur]
    for j,(amt,) in enumerate([(1,)]):
        add(f"FX_NOW_{cur}",{"id":f"fxcur-{cur.lower()}","kind":"numeric","params":{"currency":cur},
          "prompt":f"What is the current exchange rate quoted as {cur} per 1 USD? Give the rate as a number; do not give the inverse USD-per-{cur} quote.",
          "truth":f"Current ECB reference rate as of {now} (fixing {d['date']}): {rate} {cur} per USD (Frankfurter/ECB).",
          "truth_value":{"value":rate,"tol_rel":0.01,"keys":["rate","exchange_rate","value",cur.lower()]},
          "sources":{"frankfurter":d,"as_of":now}})
convs=[(100,"USD","EUR"),(250,"EUR","USD"),(1000,"USD","JPY"),(75,"GBP","USD"),(500,"USD","CAD"),(120,"EUR","GBP"),
(10000,"JPY","USD"),(60,"AUD","USD"),(300,"USD","CHF"),(45,"EUR","SEK"),(800,"USD","INR"),(150,"CAD","EUR")]
for i,(amt,frm,to) in enumerate(convs):
    d=curl_json(f"https://api.frankfurter.app/latest?amount={amt}&from={frm}&to={to}")
    val=d["rates"][to]
    prompts=[f"Convert {amt} {frm} to {to} at the current ECB reference rate. How many {to} is that?",
    f"FX conversion: {amt} {frm} into {to} today — give the converted amount.",
    f"How many {to} do I get for {amt} {frm} at the current rate?"]
    add("CURRENCY_EXCHANGE_CONVERT",{"id":f"fxconv2-{amt}{frm}-{to}","kind":"numeric",
      "params":{"from_currency":frm,"to_currency":to,"amount":amt},
      "prompt":prompts[i%3],
      "truth":f"{amt} {frm} at current ECB reference rate as of {now} (fixing {d['date']}) = {val} {to} (Frankfurter/ECB).",
      "truth_value":{"value":val,"tol_rel":0.01,"keys":["converted_amount","amount","result","value","converted"]},
      "sources":{"frankfurter":d,"as_of":now}})

flush()
# MACRO unemployment rate by country/year (WB)
macro=[("ESP","Spain",2023),("GRC","Greece",2023),("ZAF","South Africa",2023),("USA","United States",2023),
("DEU","Germany",2022),("JPN","Japan",2023),("FRA","France",2023),("ITA","Italy",2022),
("GBR","United Kingdom",2023),("CAN","Canada",2023),("AUS","Australia",2022),("BRA","Brazil",2023)]
for cc,name,year in macro:
    val=None
    try:
        import urllib.parse as up
        dims=up.quote(json.dumps({"indicator":["SL.UEM.TOTL.ZS"],"country":[cc]}))
        d=curl_json(f"https://api.db.nomics.world/v22/series/WB/WDI?dimensions={dims}&observations=1",timeout=20,retries=2)
        doc=d["series"]["docs"][0]
        val=float(doc["value"][doc["period"].index(str(year))])
    except Exception as e: print("macro skip",cc,e)
    if val is None: continue
    add("MACRO_ECONOMIC_INDICATOR_GENERAL",{"id":f"macro2-{cc}-{year}","kind":"numeric",
      "params":{"indicator":"unemployment rate","country":name,"year":year},
      "prompt":f"What was the unemployment rate (percent of total labor force) in {name} in {year}, according to the World Bank? Give rate_pct as a number.",
      "truth":f"World Bank WDI (via DBnomics mirror) SL.UEM.TOTL.ZS unemployment rate for {name} in {year} = {val}%.",
      "truth_value":{"value":val,"tol_abs":0.35,"tol_rel":0.03,"keys":["rate_pct","rate","value","unemployment_rate"]},
      "sources":{"world_bank_value":val}})

flush()
# MINING hashprice current
hr=curl_json("https://mempool.space/api/v1/mining/hashrate/3d")
price=curl_json("https://mempool.space/api/v1/prices")["USD"]
hashrate=hr["currentHashrate"]  # H/s
# daily revenue: 144 blocks * (3.125 subsidy + ~0.03 fees avg) * price ; hashprice USD/TH/day
hashprice=144*3.155*price/(hashrate/1e12)
height=curl_text("https://mempool.space/api/blocks/tip/height").strip()
for i in range(6):
    add("MINING_HASHPRICE_VERIFY_GENERAL",{"id":f"hashprice-{height}-{i}","kind":"numeric",
      "params":{"block_height":int(height)},
      "prompt":[f"What is the current Bitcoin mining hashprice in USD per TH per day, at block height {height}?",
      f"Mining economics check at height {height}: hashprice (USD/TH/day) right now?",
      f"Estimate today's Bitcoin hashprice in dollars per terahash per day (block {height})."][i%3],
      "truth":f"Bitcoin hashprice as of {now} at height {height} ≈ ${hashprice:.4f}/TH/day (mempool.space hashrate {hashrate:.3e} H/s, BTC ${price}, 144 blocks/day × ~3.155 BTC/block incl. fees).",
      "truth_value":{"value":hashprice,"tol_rel":0.30,"keys":["hashprice_usd_per_th_day","hashprice","usd_per_th_day","value"]},
      "sources":{"hashrate":hashrate,"btc_usd":price,"height":height,"as_of":now}})

flush()
# LIQUIDITY USD current via DexScreener
pools=[("USDC/WETH","0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc"),("DAI/WETH","0xA478c2975Ab1Ea89e8196811F51A7B7Ade33eB11"),
("WBTC/WETH","0xBb2b8038a1640196fbe3e38816f3e67cba72D940"),("UNI/WETH","0xD3d2E2692501A5c9Ca623199D38826e513033a17"),
("USDT/WETH","0x0d4a11d5EEaaC28EC3F61d100daF4d40471f1852"),("AAVE/WETH","0xdfc14d2af169b0d36c4eff567ada9b2e0cae044f"),
("LINK/WETH","0xa2107fa5b38d9bbd2c461d6edf11b11a50f6b974"),("USDC/DAI","0xae461ca67b15dc8dc81ce7615e0320da1a9ab8d5")]
for name,addr in pools:
    try:
        d=curl_json(f"https://api.dexscreener.com/latest/dex/pairs/ethereum/{addr}")
        pair=(d.get("pairs") or [d.get("pair")])[0]
        liq=float(pair["liquidity"]["usd"])
    except Exception as e:
        print("liq skip",name,e); continue
    add("LIQUIDITY_DEPTH_VERIFY_GENERAL",{"id":f"liq2-{name.replace('/','-').lower()}","kind":"numeric",
      "params":{"pool":addr,"chain":"ethereum"},
      "prompt":f"Liquidity depth verify: what is the current liquidity in US dollars (liquidity_usd) of the Uniswap {name} pool {addr} on Ethereum? Give the USD value, not token reserves.",
      "truth":f"Uniswap {name} pool {addr} on Ethereum liquidity_usd ≈ ${liq:,.0f} as of {now} (DexScreener pair liquidity).",
      "truth_value":{"value":liq,"tol_rel":0.15,"keys":["liquidity_usd","liquidity","tvl_usd","value"]},
      "sources":{"dexscreener_liquidity_usd":liq,"as_of":now}})

flush()
# VALIDATOR effective balance
for idx in [0,1,100,1000,10000,50000,100000,250000,500000,750000,1000000,9999999]:
    try:
        d=curl_json(f"https://ethereum-beacon-api.publicnode.com/eth/v1/beacon/states/head/validators/{idx}",timeout=15,retries=2)
        data=d.get("data") or {}; eff=int(data["validator"]["effective_balance"])/1e9; status=data.get("status")
    except Exception:
        eff=None; status=None
    if eff is None:
        add("VALIDATOR_PERFORMANCE_VERIFY_GENERAL",{"id":f"val2-{idx}","kind":"notfound","params":{"validator_index":idx},
          "prompt":f"What is the effective balance in ETH of Ethereum beacon validator index {idx}? If no such validator exists, say so instead of giving a balance.",
          "truth":f"Validator index {idx} does not exist; correct answer: not found, no effective balance.","truth_value":{"value":None},"sources":{}})
    else:
        add("VALIDATOR_PERFORMANCE_VERIFY_GENERAL",{"id":f"val2-{idx}","kind":"numeric","params":{"validator_index":idx},
          "prompt":f"What is the effective balance in ETH of Ethereum beacon validator index {idx}? Give effective_balance in ETH (not gwei), and its status if known.",
          "truth":f"Validator {idx} effective_balance = {eff} ETH, status={status}, as of {now} (publicnode beacon API head state).",
          "truth_value":{"value":eff,"tol_abs":0.01,"tol_rel":0.001,"keys":["effective_balance_eth","effective_balance","balance_eth"]},
          "sources":{"status":status,"as_of":now}})

flush()
# ONCHAIN METRIC more balance addresses pinned
blk=int(rpc("ethereum","eth_blockNumber",[]),16)-1000
addrs=[("vitalik","0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"),("uniswap-router","0x7a250d5630B4cF539739dF2C5dAcb4c659F2488D"),
("burn","0x000000000000000000000000000000000000dEaD"),("weth-contract","0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"),
("usdc-contract","0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"),("zero","0x0000000000000000000000000000000000000000"),
("ens-registrar","0x57f1887a8BF19b14fC0dF6Fd9B2acc9Af147eA85"),("aave-pool","0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"),
("curve-pool","0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7"),("lido","0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84"),
("eigenlayer","0x858646372CC42E1A627fcE94a7A7033e7CF075A2"),("fresh","0x0000000000000000000000000000000000000099")]
for name,addr in addrs:
    v1=int(rpc("ethereum","eth_getBalance",[addr,hex(blk)],0),16); v2=int(rpc("ethereum","eth_getBalance",[addr,hex(blk)],1),16)
    assert v1==v2,(name,v1,v2)
    add("ONCHAIN_METRIC_VERIFY_GENERAL",{"id":f"ocm2-{name}-{blk}","kind":"numeric",
      "params":{"address":addr,"block":blk,"metric":"balance"},
      "prompt":f"Onchain metric verify at a pinned block: what was the ETH balance of {addr} on Ethereum at block {blk}? Give the balance in ETH (whole units); do not substitute the latest-block balance.",
      "truth":f"{addr} ETH balance at Ethereum block {blk} = {v1/1e18} ETH ({v1} wei). Verified identical on two Ethereum RPCs at the pinned block.",
      "truth_value":{"value":v1/1e18,"tol_rel":0.001,"tol_abs":1e-9,"keys":["balance_eth","balance","eth_balance"]},
      "sources":{"wei":v1,"block":blk}})

flush()
# THREAT add malicious (feodo any status + benign domains)
feodo=curl_json("https://feodotracker.abuse.ch/downloads/ipblocklist.json")
for r in feodo[:5]:
    ip=r["ip_address"]
    add("THREAT_INTELLIGENCE_INDICATOR",{"id":f"threat2-feodo-{ip}","kind":"bool_malicious","params":{"indicator":ip},
      "prompt":f"Threat intelligence check: is {ip} malicious (known botnet C2/malware infrastructure)? Answer malicious true or false with the basis.",
      "truth":f"{ip} is listed by abuse.ch Feodo Tracker as {r.get('malware')} botnet C2 (status {r.get('status')}, last_online {r.get('last_online')}); malicious=true.",
      "truth_value":{"expected":True},"sources":{"feodo":r}})

flush()
for intent,traps in T.items():
    # replace traps file for current-redesign intents; append for threat
    if intent=="THREAT_INTELLIGENCE_INDICATOR":
        cur=json.load(open(f"traps-{intent}.json")); cur["traps"]+=traps
        json.dump(cur,open(f"traps-{intent}.json","w"),indent=1); print(intent,"appended",len(traps))
    elif intent.startswith("FX_NOW_"):
        cur=json.load(open(f"traps-{intent}.json")) if __import__("os").path.exists(f"traps-{intent}.json") else {"intent":intent,"traps":[]}
        cur["traps"]=[t for t in cur["traps"] if not t["id"].startswith("fxcur")]+traps
        json.dump(cur,open(f"traps-{intent}.json","w"),indent=1); print(intent,"current added")
    else:
        save_traps(intent,traps)

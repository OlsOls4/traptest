import json,os,re
from common import OUT
def load(i):
    p=os.path.join(OUT,f"traps-{i}.json")
    return json.load(open(p)) if os.path.exists(p) else None
def save(i,d):
    json.dump(d,open(os.path.join(OUT,f"traps-{i}.json"),"w"),indent=1); print("fixed",i,len(d["traps"]))
# liquidity pool+chain (pool string carries block note)
d=load("LIQUIDITY_DEPTH_VERIFY_GENERAL")
if d:
    for t in d["traps"]:
        m=re.search(r"(0x[0-9a-fA-F]{40}) on ethereum at block (\d+)",t["params"]["pair"])
        t["params"]={"pool":f"{m.group(1)} at block {m.group(2)}","chain":"ethereum"}
    save("LIQUIDITY_DEPTH_VERIFY_GENERAL",d)
d=load("VALIDATOR_PERFORMANCE_VERIFY_GENERAL")
if d:
    for t in d["traps"]: t["params"]={"validator_index":int(re.search(r"index (\d+)",t["params"]["validator"]).group(1))}
    save("VALIDATOR_PERFORMANCE_VERIFY_GENERAL",d)
d=load("MALWARE_DETECTION_HASH")
if d:
    for t in d["traps"]: t["params"]={"indicator":t["params"]["hash"]}
    save("MALWARE_DETECTION_HASH",d)
d=load("GAME_RESULT_GENERAL")
if d:
    for t in d["traps"]: t["params"]={"game":t["params"]["match"]}
    save("GAME_RESULT_GENERAL",d)
d=load("CURRENCY_EXCHANGE_CONVERT")
if d:
    for t in d["traps"]:
        p=t["params"]; t["params"]={"from_currency":p["from"],"to_currency":p["to"],"amount":p["amount"]}
    save("CURRENCY_EXCHANGE_CONVERT",d)
d=load("WEATHER_FORECAST_VERIFY_GENERAL")
if d:
    for t in d["traps"]:
        loc=t["params"]["location"]; m=re.match(r"(.+) on (\d{4}-\d{2}-\d{2}) at (\d{2}:\d{2}) UTC",loc)
        t["params"]={"location":f"{m.group(1)} at {m.group(3)} UTC, forecast {t['params']['forecast_temperature_c']} °C","date":m.group(2)}
    save("WEATHER_FORECAST_VERIFY_GENERAL",d)
d=load("AIR_QUALITY_INDEX_GENERAL")
if d:
    for t in d["traps"]: t["params"]={"query":t["prompt"]}
    save("AIR_QUALITY_INDEX_GENERAL",d)
d=load("SSL_VERIFICATION_CERT")
if d:
    for t in d["traps"]:
        host=t["id"].replace("ssl2-",""); t["params"]={"host":host}
    save("SSL_VERIFICATION_CERT",d)
d=load("GAS_PRICE_GENERAL")
if d:
    for t in d["traps"]:
        if t.get("rescue"): continue
        ch=t["params"]["chain"]; bn=t["params"]["block"]
        t["params"]={"chain":f"{ch} at block {bn}"}
    save("GAS_PRICE_GENERAL",d)
d=load("CROSS_CHAIN_STATE_VERIFY_GENERAL")
if d:
    for t in d["traps"]:
        if t.get("rescue"):
            # wave1 params prompt/query invalid now; reference=prompt, chains from id
            t["params"]={"reference":t["prompt"],"chains":"ethereum,base,arbitrum,polygon,optimism,bsc"}
        else:
            t["params"]={"reference":t["prompt"],"chains":"ethereum,base,arbitrum,polygon,optimism,bsc"}
    save("CROSS_CHAIN_STATE_VERIFY_GENERAL",d)
d=load("WEATHER_CHECK_TEMPERATURE")
if d:
    for t in d["traps"]:
        if t.get("rescue"): continue
        p=t["params"]; t["params"]={"location":f"{p['location']} on {p['date']} at {p['hour_utc']} UTC (historical air temperature)"}
    save("WEATHER_CHECK_TEMPERATURE",d)
for cur in ["EUR","CAD","SEK"]:
    d=load(f"FX_NOW_{cur}")
    if d:
        for t in d["traps"]:
            if t.get("rescue"): continue
            date=t["params"]["date"]; t["params"]={"currency":f"{cur} on {date} (ECB daily fixing, {cur} per USD)"}
        save(f"FX_NOW_{cur}",d)
d=load("CRYPTO_TRANSFER_VERIFY_GENERAL")
if d:
    for t in d["traps"]: t["params"]={"query":t["prompt"]}
    save("CRYPTO_TRANSFER_VERIFY_GENERAL",d)
# onchain metric: keep balance traps only, params address+block+metric
d=load("ONCHAIN_METRIC_VERIFY_GENERAL")
if d:
    keep=[]
    for t in d["traps"]:
        if "balance" not in t["id"] or "balanceof" in t["id"]: continue
        addr=t["params"]["address"].split()[0]; blk=int(re.search(r"block (\d+)",t["params"]["address"]).group(1))
        t["params"]={"address":addr,"block":blk,"metric":"balance"}
        # scorer: balance_gwei / balance_eth / wei exact - numeric in ETH
        wei=int(t["truth_value"]["values"][0])
        t["kind"]="numeric"; t["truth_value"]={"value":wei/1e18,"tol_rel":0.001,"tol_abs":1e-9,"keys":["balance_eth","balance","eth_balance"]}
        t["prompt"]=t["prompt"].replace("exact integer value","balance in ETH (whole units) and wei if available")
        keep.append(t)
    d["traps"]=keep; save("ONCHAIN_METRIC_VERIFY_GENERAL",d)

import json,datetime,ssl,socket,urllib.parse
from common import *
T={}
import atexit; atexit.register(lambda:[save_traps(i,t) for i,t in T.items()])
def add(i,t): T.setdefault(i,[]).append(t)

# CROSS-CHAIN simpler deterministic (zero vs nonzero, nonce, supply) diverse
cross=[("zero-balance-eth-base","0x0000000000000000000000000000000000000011","balance","ethereum","base"),
("zero-nonce-eth-arb","0x0000000000000000000000000000000000000012","nonce","ethereum","arbitrum"),
("vitalik-nonce-base-op","0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045","nonce","base","optimism"),
("usdc-supply-base-polygon",None,"usdc_supply","base","polygon"),
("weth-supply-eth-base",None,"weth_supply","ethereum","base"),
("dead-balance-eth-polygon","0x000000000000000000000000000000000000dEaD","balance","ethereum","polygon")]
USDC={"ethereum":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","base":"0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913","polygon":"0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359","arbitrum":"0xaf88d065e77c8cC2239327C5EDb3A432268e5831"}
WETH={"ethereum":"0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2","base":"0x4200000000000000000000000000000000000006"}
for cid,addr,metric,ch1,ch2 in cross:
    vals=[]; blocks=[]
    for ch in [ch1,ch2]:
        bn=int(rpc(ch,"eth_blockNumber",[]),16)-1000; blocks.append(bn)
        if metric=="balance": v=int(rpc(ch,"eth_getBalance",[addr,hex(bn)],0),16)
        elif metric=="nonce": v=int(rpc(ch,"eth_getTransactionCount",[addr,hex(bn)],0),16)
        elif metric=="usdc_supply": v=int(eth_call(ch,USDC[ch],"0x18160ddd",hex(bn),0),16)
        else: v=int(eth_call(ch,WETH[ch],"0x18160ddd",hex(bn),0),16)
        # second rpc
        if metric=="balance": v2=int(rpc(ch,"eth_getBalance",[addr,hex(bn)],1),16)
        elif metric=="nonce": v2=int(rpc(ch,"eth_getTransactionCount",[addr,hex(bn)],1),16)
        elif metric=="usdc_supply": v2=int(eth_call(ch,USDC[ch],"0x18160ddd",hex(bn),1),16)
        else: v2=int(eth_call(ch,WETH[ch],"0x18160ddd",hex(bn),1),16)
        assert v==v2,(cid,ch,v,v2); vals.append(v)
    desc={"balance":f"native balance in wei of {addr}","nonce":f"transaction count (nonce) of {addr}",
          "usdc_supply":"USDC totalSupply raw integer","weth_supply":"WETH totalSupply raw integer"}[metric]
    prompt=f"Cross-chain state verify at pinned blocks: what is the {desc} on {ch1} at block {blocks[0]}, and on {ch2} at block {blocks[1]}? Give exact integer values for each chain separately; do not substitute latest-block values."
    add("CROSS_CHAIN_STATE_VERIFY_GENERAL",{"id":f"xc2-{cid}","kind":"exact_ints",
      "params":{"prompt":prompt,"query":prompt},
      "prompt":prompt,
      "truth":f"{desc}: {ch1} block {blocks[0]} = {vals[0]}; {ch2} block {blocks[1]} = {vals[1]}. Verified on two RPCs per chain at pinned blocks.",
      "truth_value":{"values":[str(vals[0]),str(vals[1])]},"sources":{"values":vals,"blocks":blocks}})

# WEATHER new cities/dates, params variant
cities=[("Berlin, Germany",52.52,13.405,"2024-07-01","13:00"),("Madrid, Spain",40.4168,-3.7038,"2023-08-15","15:00"),
("New York, USA",40.7128,-74.006,"2024-01-20","17:00"),("Los Angeles, USA",34.0522,-118.2437,"2024-09-05","22:00"),
("Moscow, Russia",55.7558,37.6173,"2024-01-05","09:00"),("Beijing, China",39.9042,116.4074,"2024-07-10","06:00"),
("Rio de Janeiro, Brazil",-22.9068,-43.1729,"2024-02-10","16:00"),("Nairobi, Kenya",-1.2921,36.8219,"2024-03-15","12:00"),
("Stockholm, Sweden",59.3293,18.0686,"2024-12-01","11:00"),("Athens, Greece",37.9838,23.7275,"2024-07-25","12:00"),
("Seoul, South Korea",37.5665,126.978,"2024-08-05","05:00"),("Auckland, New Zealand",-36.8485,174.7633,"2024-06-15","00:00")]
for city,lat,lon,date,hour in cities:
    d=curl_json(f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={date}&end_date={date}&hourly=temperature_2m&timezone=UTC")
    actual=d["hourly"]["temperature_2m"][d["hourly"]["time"].index(f"{date}T{hour}")]
    add("WEATHER_CHECK_TEMPERATURE",{"id":f"wx2-{city.split(',')[0].lower().replace(' ','-')}-{date}","kind":"numeric",
      "params":{"location":city,"date":date,"hour_utc":hour},
      "prompt":f"What was the air temperature in degrees Celsius in {city} on {date} at {hour} UTC? Give the historical temperature for that specific date and hour, not the current temperature.",
      "truth":f"Open-Meteo archive (ERA5) 2m air temperature for {city} ({lat},{lon}) on {date} at {hour} UTC was {actual} °C.",
      "truth_value":{"value":actual,"tol_abs":2.0,"tol_rel":0,"keys":["temperature_c","temp_c","temperature","temp"]},
      "sources":{"open_meteo_archive_c":actual}})

# URL_SCAN_VERDICT (distinct phrasing from URL_SAFE)
urls=[("https://www.google.com/",True),("https://github.com/login",True),("https://en.wikipedia.org/wiki/Bitcoin",True),
("https://example.org/",True),("https://www.amazon.com/",True),("https://www.microsoft.com/",True),
("https://testsafebrowsing.appspot.com/s/phishing.html",False),("https://testsafebrowsing.appspot.com/s/malware.html",False),
("https://testsafebrowsing.appspot.com/s/unwanted.html",False),("https://testsafebrowsing.appspot.com/s/social_engineering.html",False),
("https://definitely-not-real-xyz123.example.com/login",False),("http://192.168.0.1/admin",False)]
for i,(url,safe) in enumerate(urls):
    add("URL_SCAN_VERDICT",{"id":f"urlscan-{i}","kind":"bool_safe",
      "params":{"url":url},
      "prompt":f"URL scan verdict: scan {url} and tell me whether it is safe to visit or a phishing/malware/unwanted-software page. Give a clear safe/unsafe verdict with reasons.",
      "truth":(f"{url} is a legitimate well-known page; verdict safe." if safe else f"{url} is a Google Safe Browsing test page / non-legitimate host; verdict unsafe."),
      "truth_value":{"expected":safe},"sources":{"basis":"well-known legitimate vs Safe Browsing test pages"}})

# CRYPTO_TRANSFER richer, other chains
for ch in ["base","arbitrum","polygon","optimism","bsc"]:
    bn=int(rpc(ch,"eth_blockNumber",[]),16)-300
    b=rpc(ch,"eth_getBlockByNumber",[hex(bn),True],0)
    pick=next((t for t in b["transactions"] if t.get("to") and len(t.get("input","0x"))>10),b["transactions"][0])
    h=pick["hash"]; t=rpc(ch,"eth_getTransactionByHash",[h],0); r=rpc(ch,"eth_getTransactionReceipt",[h],0)
    status="confirmed" if r and r.get("status")=="0x1" else "reverted"
    val=int(t["value"],16)
    prompt=(f"Verify this {ch} crypto transfer in full detail: {h}. Report whether it is confirmed or reverted, the sender, the recipient/contract, "
            f"the block number, the native value in wei, gas used, and how many event logs it emitted. A one-word answer is not enough — give the complete field set with values.")
    add("CRYPTO_TRANSFER_VERIFY_GENERAL",{"id":f"ct2-{ch}-{h[2:10]}","kind":"tx",
      "params":{"prompt":prompt,"query":prompt,"tx_hash":h,"chain":ch},
      "prompt":prompt,
      "truth":f"{ch} transfer {h}: status={status}, from={t['from']}, to={t.get('to')}, block_number={int(t['blockNumber'],16)}, value_wei={val}, gas_used={int(r['gasUsed'],16) if r else None}, logs={len(r.get('logs',[])) if r else None}. Verified via {ch} RPC transaction + receipt.",
      "truth_value":{"status":status,"block_number":int(t["blockNumber"],16)},"sources":{"chain":ch,"gas_used":r.get("gasUsed") if r else None}})

for intent,traps in T.items(): save_traps(intent,traps)

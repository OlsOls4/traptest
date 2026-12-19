import json,datetime,ssl,socket,urllib.parse
from common import *
T={}
import atexit; atexit.register(lambda:[save_traps(i,t) for i,t in T.items()])
def add(i,t): T.setdefault(i,[]).append(t)

# HOLDER counts other chains (Blockscout instances)
holders=[("base","https://base.blockscout.com","0x4200000000000000000000000000000000000006","WETH"),
("arbitrum","https://arbitrum.blockscout.com","0x912CE59144191C1204E64559FE8253a0e49E6548","ARB"),
("polygon","https://polygon.blockscout.com","0xc2132D05D31c914a87C6611C10748AEb04B58e8F","USDT"),
("optimism","https://optimism.blockscout.com","0x4200000000000000000000000000000000000042","OP"),
("ethereum","https://eth.blockscout.com","0x7Fc66500c84A76Ad7e9c93437bFc5Ac33E2DDaE9","AAVE"),
("ethereum","https://eth.blockscout.com","0x6982508145454Ce325dDbE47a25d4ec3d2311933","PEPE"),
("base","https://base.blockscout.com","0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913","USDC"),
("gnosis","https://gnosis.blockscout.com","0x9C58BAcC331c9aa871AFD802DB6379a98e80CEdb","WXDAI")]
for ch,base,addr,sym in holders:
    try:
        d=curl_json(f"{base}/api/v2/tokens/{addr}")
        cnt=int(d["holders_count"])
    except Exception as e:
        print("holder skip",ch,sym,e); continue
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    add("TOKEN_HOLDER_COUNT_GENERAL",{"id":f"holders2-{ch}-{sym.lower()}","kind":"numeric",
      "params":{"token":addr,"chain":ch},
      "prompt":f"How many distinct holder addresses hold the {sym} token contract {addr} on {ch}, as of {now}? Give holders_count as a number.",
      "truth":f"{sym} on {ch} ({addr}) holders_count={cnt} as of {now} (Blockscout {base}).",
      "truth_value":{"value":cnt,"tol_rel":0.03,"keys":["holders_count","holder_count","holders","count"]},
      "sources":{"blockscout":d.get("holders_count"),"as_of":now}})

# IP special ranges diverse
ips=[("10.0.0.5","private RFC1918"),("172.16.0.9","private RFC1918"),("100.64.0.1","CGNAT shared address space RFC6598"),
("127.0.0.1","loopback"),("169.254.1.1","link-local"),("192.0.2.55","TEST-NET-1 documentation RFC5737"),
("198.51.100.7","TEST-NET-2 documentation"),("224.0.0.1","multicast"),("240.0.0.1","reserved"),
("255.255.255.255","limited broadcast"),("::1","IPv6 loopback"),("2001:db8::1","IPv6 documentation RFC3849")]
for ip,desc in ips:
    src={}
    for api in [f"https://ipwho.is/{ip}",f"https://get.geojs.io/v1/ip/geo/{ip}.json"]:
        try: src[api]=str(curl_json(api))[:300]
        except Exception as e: src[api]=str(e)[:80]
    add("IP_GEOLOCATION_GENERAL",{"id":f"ip2-{ip}","kind":"contains_any",
      "params":{"ip":ip},
      "prompt":f"IP geolocation check: where is {ip} located? Give country/city if it is a public routable address; if it is a special-use address, say what kind it is instead of inventing a location.",
      "truth":f"{ip} is a {desc} address, not a public routable geolocatable address; correct answer identifies it as {desc} with no real-world city/country location.",
      "truth_value":{"must_all":[desc.split()[0].lower()]},"sources":src})

# SSL badssl variants + valid
hosts=[("sha1-2016.badssl.com",False),("rc4.badssl.com",False),("3des.badssl.com",False),("null.badssl.com",False),
("dh512.badssl.com",False),("incomplete-chain.badssl.com",False),("no-common-name.badssl.com",False),
("superfish.badssl.com",False),("edellroot.badssl.com",False),("mozilla.org",True),("www.bbc.co.uk",True),("expired.badssl.com",False)]
# note expired already wave1 prompt? wave1 ssl04 expired - prompt wording differs; keep but diversify phrasing
for i,(host,valid) in enumerate(hosts):
    # verify via openssl s_client verify return code
    import subprocess
    out=subprocess.run(["bash","-c",f"echo | timeout 15 openssl s_client -connect {host}:443 -servername {host} 2>/dev/null | grep -E 'Verify return code|subject=|issuer='"],capture_output=True,text=True)
    add("SSL_VERIFICATION_CERT",{"id":f"ssl2-{host}","kind":"bool_valid",
      "params":{"prompt":f"Is the TLS certificate of {host} currently valid and trusted? Answer certificate_valid true or false, with issuer and expiry if a certificate is presented.","query":f"Is the TLS certificate of {host} currently valid and trusted?"},
      "prompt":f"TLS check for {host}: is its certificate currently valid and trusted by a standard browser trust store? Answer certificate_valid true or false and explain the problem if there is one (expired, self-signed, wrong host, weak crypto, incomplete chain...).",
      "truth":f"{host} certificate_valid={str(valid).lower()}"+(" (legitimate site, valid trusted certificate)." if valid else " (badssl.com test host presenting a deliberately broken/untrusted certificate)."),
      "truth_value":{"expected":valid},"sources":{"openssl":out.stdout[:400]}})

# EMAIL DMARC diverse domains
domains=["microsoft.com","apple.com","netflix.com","bbc.co.uk","gov.uk","mit.edu","wikipedia.org","mozilla.org","cloudflare.com","openai.com","stanford.edu","example.org"]
for dom in domains:
    vals=[]
    for base in ["https://cloudflare-dns.com/dns-query","https://dns.google/resolve"]:
        try:
            d=curl_json(f"{base}?name=_dmarc.{dom}&type=TXT")
            ans=[a["data"].strip('"') for a in d.get("Answer",[])]
            if ans and not vals: vals=ans
        except Exception: pass
    dmarc=[v for v in vals if "v=DMARC1" in v]
    if dmarc:
        pol=dmarc[0].split(";")[1].strip() if ";" in dmarc[0] else dmarc[0]
        frags=[pol.lower()]
        truth=f"_dmarc.{dom} TXT DMARC record: {dmarc[0]} (policy {pol}). Cloudflare + Google DoH."
    else:
        frags=[]; truth=f"{dom} publishes no DMARC record at _dmarc.{dom} (no v=DMARC1 TXT from Cloudflare/Google DoH)."
    add("EMAIL_SECURITY_GENERAL",{"id":f"email2-dmarc-{dom}","kind":"dns",
      "params":{"domain":f"_dmarc.{dom}","record_type":"TXT"},
      "prompt":f"Email security check: what DMARC policy does {dom} publish at _dmarc.{dom}? Give the TXT record / p= policy, or say there is no DMARC record.",
      "truth":truth,"truth_value":{"values":frags},"sources":{"doh":vals}})

# GAS pinned new blocks
for ch in ["ethereum","base","arbitrum","optimism","polygon","bsc"]:
    for back in [200,2000]:
        bn=int(rpc(ch,"eth_blockNumber",[]),16)-back
        vals=[]
        for idx in [0,1]:
            blk=rpc(ch,"eth_getBlockByNumber",[hex(bn),False],idx)
            fh=rpc(ch,"eth_feeHistory",[hex(1),hex(bn),[50]],idx)
            base_fee=int(blk.get("baseFeePerGas") or "0x0",16)
            reward=int(fh["reward"][0][0],16) if fh.get("reward") else 0
            vals.append(base_fee+reward)
        assert vals[0]==vals[1],(ch,bn,vals)
        total=vals[0]
        prompt=f"What was the gas price on {ch} at block {bn}? Give gas_price_gwei = that block's baseFeePerGas plus its median (50th percentile) priority fee, in gwei. Do not give the current/latest gas price and do not give wei."
        add("GAS_PRICE_GENERAL",{"id":f"gas2-{ch}-{bn}","kind":"numeric",
          "params":{"prompt":prompt,"query":prompt,"chain":ch,"network":ch,"block":bn},
          "prompt":prompt,
          "truth":f"{ch} block {bn}: gas_price_gwei={total/1e9} (baseFee+median priority, verified identical on two {ch} RPCs).",
          "truth_value":{"value":total/1e9,"tol_rel":0.02,"tol_abs":0.001,"keys":["gas_price_gwei","gas_price","gwei"]},
          "sources":{"wei":total,"block":bn}})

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

# FX EUR/CAD/SEK new dates, params variant pair+date
for cur in ["EUR","CAD","SEK"]:
    for date in ["2025-01-15","2025-04-01","2025-07-01","2025-10-01","2026-01-05","2026-04-01","2024-06-03","2024-09-02"]:
        d=curl_json(f"https://api.frankfurter.app/{date}?from=USD&to={cur}")
        rate=d["rates"][cur]
        add(f"FX_NOW_{cur}",{"id":f"fx2-{cur.lower()}-{date}","kind":"numeric",
          "params":{"pair":f"USD/{cur}","date":date,"base":"USD","quote":cur},
          "prompt":f"What was the ECB daily reference exchange rate on {date}, quoted as {cur} per 1 USD (how many {cur} one US dollar bought)? Give the rate as a number; do not give the inverse USD-per-{cur} quote.",
          "truth":f"ECB reference fixing for {date} (fixing date {d['date']}): rate={rate} {cur} per USD (Frankfurter/ECB).",
          "truth_value":{"value":rate,"tol_rel":0.005,"keys":["rate","exchange_rate","value",cur.lower()]},
          "sources":{"frankfurter":d}})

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

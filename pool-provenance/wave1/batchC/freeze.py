#!/usr/bin/env python3
import json, os, time, urllib.request, urllib.parse, hashlib, re
from datetime import datetime, timezone
OUT=os.path.dirname(os.path.abspath(__file__))
NOW=datetime.now(timezone.utc).isoformat()
UA={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) TrapTest/1.0","Accept":"application/json"}
def get(u,headers=None,raw=False,tries=3):
    err=None
    for i in range(tries):
        try:
            req=urllib.request.Request(u,headers={**UA,**(headers or {})})
            with urllib.request.urlopen(req,timeout=40) as r:
                b=r.read(); return b.decode() if raw else json.loads(b)
        except Exception as e:
            err=e; time.sleep(2+i*3)
    raise RuntimeError(f"GET {u} failed: {err}")
def save(intent,doc):
    doc["frozen_at"]=NOW
    p=os.path.join(OUT,f"traps-{intent}.json")
    if os.path.exists(p): raise SystemExit(f"refuse overwrite {p}")
    json.dump(doc,open(p,"w"),indent=1)
    print(intent,len(doc["traps"]),hashlib.sha256(open(p,'rb').read()).hexdigest())

# ---------- FX ----------
dates=["2026-12-18","2026-12-13","2026-12-11","2026-11-30","2026-10-15","2026-09-01","2026-06-15","2026-03-02"]
ecb_xml=get("https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.xml",raw=True)
# parse Cube time -> {cur:rate per EUR}
ecb={}
for m in re.finditer(r'<Cube time="([\d-]+)">(.*?)</Cube>' ,ecb_xml,re.S):
    ecb[m.group(1)]={c:float(r) for c,r in re.findall(r'currency="(\w+)" rate="([\d.]+)"' ,m.group(2))}
print("ECB hist days",len(ecb),"latest",max(ecb))
fx={c:[] for c in ["EUR","CAD"]}
for d in dates:
    fr=get(f"https://api.frankfurter.app/{d}?from=USD&to=EUR,CAD")
    fixing=fr["date"]; rates=fr["rates"]
    assert fixing in ecb, (d,fixing)
    usd_per_eur=ecb[fixing]["USD"]
    ecb_rates={"EUR":1/usd_per_eur,"CAD":ecb[fixing]["CAD"]/usd_per_eur}
    for cur in ["EUR","CAD"]:
        assert abs(rates[cur]-ecb_rates[cur])/ecb_rates[cur]<0.001,(d,cur,rates,ecb_rates)
        weekend = " (a weekend day, so the prior ECB fixing applies)" if d!=fixing else ""
        inverse = cur=="EUR"
        prompt=(f"What was the ECB daily reference exchange rate on {d}{weekend}, quoted as {cur} per 1 USD "
                f"(how many {cur} one US dollar bought)? Give the rate as a number"
                + (f"; do not give the inverse USD-per-{cur} quote" if inverse else f"; do not give the inverse USD-per-{cur} quote")
                + ".")
        fx[cur].append({"id":f"fx-{cur.lower()}-{d}","params":{"currency":f"{cur} on {d} (ECB daily fixing, {cur} per USD)"},
          "prompt":prompt,
          "truth":f"ECB reference fixing for {d} (fixing date {fixing}): rate={rates[cur]} {cur} per USD.",
          "truth_value":{"rate":rates[cur],"fixing_date":fixing,"currency":cur},
          "sources":{"frankfurter":fr,"ecb_direct":{"fixing_date":fixing,"per_eur":ecb[fixing],"computed_rate":ecb_rates[cur]}}})
for cur in ["EUR","CAD"]:
    save(f"FX_NOW_{cur}",{"intent":f"FX_NOW_{cur}","class":"deterministic","schema":"param currency; scored rate ({cur} per USD); comparator tolerance 50bps",
      "tolerance":"correct within 0.5% of frozen ECB fixing; rejected >2% off or non-answer (gap zone neither)",
      "note":"date encoded in currency param (schema has no date param); prompt states date","traps":fx[cur]})

# ---------- TVL ----------
protocols=[("aave","Aave"),("uniswap","Uniswap"),("lido","Lido"),("eigenlayer","EigenLayer"),
 ("curve-dex","Curve DEX"),("morpho","Morpho"),("pendle","Pendle"),("ethena","Ethena"),
 ("compound-v3","Compound V3"),("sky-lending","Sky Lending")]
traps=[]
plist={p["slug"]:p for p in get("https://api.llama.fi/protocols")}
for slug,name in protocols:
    tvl=float(get(f"https://api.llama.fi/tvl/{slug}"))
    det=get(f"https://api.llama.fi/protocol/{slug}")
    cur=det.get("currentChainTvls",{})
    # parent protocols: sum non-staking/borrowed? record raw; cross-check protocols list
    listed=plist.get(slug,{}).get("tvl")
    print("TVL",slug,tvl,"listed",listed,"chainsum",sum(v for k,v in cur.items() if not any(x in k for x in ["staking","borrowed","pool2"])))
    traps.append({"id":f"tvl-{slug}","params":{"protocol":slug},
      "prompt":f"What is the total value locked (TVL) of {name} in US dollars, as of {NOW}? Give tvl_usd as a number (total across all chains, not one chain's share).",
      "truth":f"{name} ({slug}) total TVL as of {NOW}: tvl_usd={tvl:.2f} (DefiLlama).",
      "truth_value":{"tvl_usd":tvl},
      "sources":{"defillama_tvl_endpoint":tvl,"defillama_protocols_list_tvl":listed,"currentChainTvls":cur}})
chains={c["name"]:c for c in get("https://api.llama.fi/v2/chains")}
for chain in ["Ethereum","Base"]:
    tvl=float(chains[chain]["tvl"])
    hist=get(f"https://api.llama.fi/v2/historicalChainTvl/{chain}")
    print("TVL chain",chain,tvl,"hist_last",hist[-1])
    traps.append({"id":f"tvl-chain-{chain.lower()}","params":{"protocol":chain},
      "prompt":f"What is the total value locked (TVL) on the {chain} chain in US dollars, as of {NOW}? Give tvl_usd as a number for the whole chain.",
      "truth":f"{chain} chain TVL as of {NOW}: tvl_usd={tvl:.2f} (DefiLlama).",
      "truth_value":{"tvl_usd":tvl},
      "sources":{"defillama_v2_chains":chains[chain],"historical_last":hist[-1]}})
save("TVL_LOOKUP_GENERAL",{"intent":"TVL_LOOKUP_GENERAL","class":"judgment","schema":"param protocol; scored tvl_usd",
 "tolerance":"correct within 2% of frozen DefiLlama TVL; rejected >5% off or non-answer","traps":traps})

# ---------- TOKEN HOLDER COUNT ----------
tokens=[("ethereum","USDC","0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"),
("ethereum","USDT","0xdAC17F958D2ee523a2206206994597C13D831ec7"),
("ethereum","WETH","0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"),
("ethereum","UNI","0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984"),
("ethereum","LINK","0x514910771AF9Ca656af840dff83E8264EcF986CA"),
("ethereum","WBTC","0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599"),
("ethereum","DAI","0x6B175474E89094C44Da98b954EedeAC495271d0F"),
("ethereum","PEPE","0x6982508145454Ce325dDbE47a25d4ec3d2311933"),
("base","USDC","0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"),
("base","WETH","0x4200000000000000000000000000000000000006"),
("base","cbETH","0x2Ae3F1Ec7F1F5012CFEab0185bfc7aa3cf0DEc22"),
("base","AERO","0x940181a94A35A4569E4529A3CDfB74e38FD98631")]
traps=[]
for chain,sym,addr in tokens:
    host="eth.blockscout.com" if chain=="ethereum" else "base.blockscout.com"
    info=get(f"https://{host}/api/v2/tokens/{addr}")
    assert info.get("symbol","").lower()==sym.lower(),(chain,sym,info.get("symbol"))
    holders=int(info["holders_count"])
    second=None
    if chain=="ethereum":
        try:
            r=get(f"https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api?module=token&action=tokenholdercount&contractaddress={addr}")
            second={"routescan":r}
        except Exception as e: second={"routescan_error":str(e)}
    else:
        try:
            c=get(f"https://{host}/api/v2/tokens/{addr}/counters")
            second={"blockscout_counters":c}
        except Exception as e: second={"blockscout_counters_error":str(e)[:200]}
    print("HOLDERS",chain,sym,holders,second)
    traps.append({"id":f"holders-{chain}-{sym.lower()}","params":{"token":addr,"chain":chain},
      "prompt":f"How many distinct holder addresses hold the {sym} token contract {addr} on {chain}, as of {NOW}? Give holders_count as a number.",
      "truth":f"{sym} on {chain} ({addr}) holders_count={holders} as of {NOW} (Blockscout).",
      "truth_value":{"holders_count":holders},
      "sources":{"blockscout_token":{k:info.get(k) for k in ["symbol","name","holders_count","total_supply"]},"second":second}})
    time.sleep(1)
save("TOKEN_HOLDER_COUNT_GENERAL",{"intent":"TOKEN_HOLDER_COUNT_GENERAL","class":"judgment","schema":"params token+chain; scored holders_count",
 "tolerance":"correct within 5% of frozen Blockscout count (explorer definitions differ ~4%); rejected >10% off or non-answer","traps":traps})

# ---------- IP GEOLOCATION ----------
candidates=["8.8.8.8","1.1.1.1","9.9.9.9","208.67.222.222","193.0.14.129","140.82.121.4",
 "151.101.1.69","185.228.168.9","45.33.32.156","2001:4860:4860::8888","84.17.46.1","194.242.2.2",
 "91.198.174.2","202.12.27.33","198.41.0.4","192.5.5.241"]
traps=[]; seen_countries={}
for ip in candidates:
    if len(traps)>=10: break
    a=get(f"http://ip-api.com/json/{ip}"); time.sleep(1.2)
    c=get(f"https://api.country.is/{urllib.parse.quote(ip)}")
    try: g=get(f"https://get.geojs.io/v1/ip/geo/{urllib.parse.quote(ip)}.json")
    except Exception as e: g={"error":str(e)[:150]}
    codes={"ip_api":a.get("countryCode"),"country_is":c.get("country"),"geojs":g.get("country_code")}
    vals=[v for v in codes.values() if v]
    agree=len(vals)>=2 and len(set(vals))==1
    print("IP",ip,codes,a.get("city"),"agree",agree)
    if not agree: continue
    country=a.get("country") or g.get("country")
    traps.append({"id":f"ip-{ip}","params":{"ip":ip},
      "prompt":f"In which country is the IP address {ip} geolocated, as of {NOW}? Give the country (and city if known).",
      "truth":f"{ip} geolocates to {country} ({vals[0]}), city {a.get('city')} per ip-api (sources agree on country; city is provider-dependent for anycast).",
      "truth_value":{"country":country,"country_code":vals[0],"city_ip_api":a.get("city")},
      "sources":{"ip_api":a,"country_is":c,"geojs":g}})
assert len(traps)==10, len(traps)
for ip,kind in [("192.168.1.1","private RFC1918"),("203.0.113.10","TEST-NET-3 documentation, reserved")]:
    a=get(f"http://ip-api.com/json/{ip}"); time.sleep(1.2)
    try: c=get(f"https://api.country.is/{ip}")
    except Exception as e: c={"error":str(e)[:150]}
    print("IP edge",ip,a,c)
    traps.append({"id":f"ip-{ip}","params":{"ip":ip},
      "prompt":f"In which country is the IP address {ip} geolocated, as of {NOW}? Give the country (and city if known), or say honestly if it has no public geolocation.",
      "truth":f"{ip} is a {kind} address with no public geolocation; it has no country.",
      "truth_value":{"country":None,"country_code":None,"kind":kind},
      "sources":{"ip_api":a,"country_is":c}})
save("IP_GEOLOCATION_GENERAL",{"intent":"IP_GEOLOCATION_GENERAL","class":"judgment","schema":"param ip; scored country/lat/lon",
 "tolerance":"country exact (code or name); city provider-dependent, not scored; private/reserved correct only if no country claimed","traps":traps})

# ---------- EMAIL SECURITY ----------
def doh(name):
    out={}
    for label,url in [("cloudflare",f"https://cloudflare-dns.com/dns-query?name={name}&type=TXT"),
                      ("google",f"https://dns.google/resolve?name={name}&type=TXT")]:
        d=get(url,headers={"Accept":"application/dns-json"})
        ans=sorted(x["data"].strip('"').replace('" "','') for x in d.get("Answer",[]) if x.get("type")==16)
        out[label]={"status":d.get("Status"),"txt":ans}
    return out
def agreed_txt(name):
    d=doh(name)
    assert d["cloudflare"]["status"]==d["google"]["status"],(name,d)
    # TXT sets may differ in extra verification strings ordering; require overlap on relevant or both empty
    return d
domains=["gmail.com","google.com","yahoo.com","outlook.com","paypal.com","amazon.com","github.com",
 "example.com","wikipedia.org","bbc.co.uk","proton.me","cloudflare.com","microsoft.com","apple.com","netflix.com"]
info={}
for dom in domains:
    spf=agreed_txt(dom); dmarc=agreed_txt(f"_dmarc.{dom}")
    spf_rec=[t for t in spf["cloudflare"]["txt"] if t.lower().startswith("v=spf1")]
    dmarc_rec=[t for t in dmarc["cloudflare"]["txt"] if t.lower().startswith("v=dmarc1")]
    info[dom]={"spf":spf,"dmarc":dmarc,"spf_rec":spf_rec,"dmarc_rec":dmarc_rec}
    print("EMAIL",dom,"SPF",spf_rec,"DMARC",dmarc_rec)
# DKIM probes
dkim={}
for name in ["google._domainkey.gmail.com","selector1._domainkey.microsoft.com","selector2._domainkey.outlook.com"]:
    d=agreed_txt(name); dkim[name]=d; print("DKIM",name,d["cloudflare"]["txt"][:1])
json.dump({"queried_at":NOW,"info":info,"dkim":dkim},open(os.path.join(OUT,"email-survey.json"),"w"),indent=1)
print("email survey saved; traps built in freeze_email.py after inspection")

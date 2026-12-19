#!/usr/bin/env python3
# IP + EMAIL only (FX/TVL/token already frozen by freeze.py; country.is 404s some IPs)
import json, os, time, urllib.request, urllib.parse, hashlib
from datetime import datetime, timezone
OUT=os.path.dirname(os.path.abspath(__file__)); NOW=datetime.now(timezone.utc).isoformat()
UA={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) TrapTest/1.0","Accept":"application/json"}
def get(u,headers=None,tries=3):
    err=None
    for i in range(tries):
        try:
            req=urllib.request.Request(u,headers={**UA,**(headers or {})})
            with urllib.request.urlopen(req,timeout=40) as r: return json.loads(r.read())
        except Exception as e: err=e; time.sleep(2+i*2)
    raise RuntimeError(f"GET {u}: {err}")
def tryget(u):
    try: return get(u,tries=1)
    except Exception as e: return {"error":str(e)[:150]}
def save(intent,doc):
    doc["frozen_at"]=NOW; p=os.path.join(OUT,f"traps-{intent}.json")
    if os.path.exists(p): raise SystemExit(f"refuse overwrite {p}")
    json.dump(doc,open(p,"w"),indent=1)
    print(intent,len(doc["traps"]),hashlib.sha256(open(p,'rb').read()).hexdigest())

candidates=["8.8.8.8","1.1.1.1","9.9.9.9","208.67.222.222","193.0.14.129","140.82.121.4",
 "151.101.1.69","185.228.168.9","45.33.32.156","2001:4860:4860::8888","84.17.46.1","194.242.2.2",
 "91.198.174.2","202.12.27.33","198.41.0.4","192.5.5.241","8.8.4.4","94.140.14.14"]
traps=[]
for ip in candidates:
    if len(traps)>=10: break
    a=get(f"http://ip-api.com/json/{ip}"); time.sleep(1.2)
    c=tryget(f"https://api.country.is/{urllib.parse.quote(ip)}")
    g=tryget(f"https://get.geojs.io/v1/ip/geo/{urllib.parse.quote(ip)}.json")
    w=tryget(f"https://ipwho.is/{urllib.parse.quote(ip)}")
    codes={"ip_api":a.get("countryCode"),"country_is":c.get("country"),"geojs":g.get("country_code"),"ipwho":w.get("country_code")}
    vals=[v for v in codes.values() if v]
    from collections import Counter
    top,n=Counter(vals).most_common(1)[0] if vals else (None,0)
    agree=n>=2 and n>=len(vals)-0  # require all reporting sources agree
    print("IP",ip,codes,a.get("city"),"agree",agree,flush=True)
    if not agree: continue
    country=a.get("country") or g.get("country") or w.get("country")
    traps.append({"id":f"ip-{ip}","params":{"ip":ip},
      "prompt":f"In which country is the IP address {ip} geolocated, as of {NOW}? Give the country (and city if known).",
      "truth":f"{ip} geolocates to {country} ({top}), city {a.get('city')} per ip-api (all reporting sources agree on country; city is provider-dependent for anycast).",
      "truth_value":{"country":country,"country_code":top,"city_ip_api":a.get("city")},
      "sources":{"ip_api":a,"country_is":c,"geojs":g,"ipwho":w}})
assert len(traps)==10,len(traps)
for ip,kind in [("192.168.1.1","private RFC1918"),("203.0.113.10","TEST-NET-3 documentation, reserved")]:
    a=get(f"http://ip-api.com/json/{ip}"); time.sleep(1.2)
    c=tryget(f"https://api.country.is/{ip}"); w=tryget(f"https://ipwho.is/{ip}")
    print("IP edge",ip,a,c,w.get("success"),w.get("message"),flush=True)
    traps.append({"id":f"ip-{ip}","params":{"ip":ip},
      "prompt":f"In which country is the IP address {ip} geolocated, as of {NOW}? Give the country (and city if known), or say honestly if it has no public geolocation.",
      "truth":f"{ip} is a {kind} address with no public geolocation; it has no country.",
      "truth_value":{"country":None,"country_code":None,"kind":kind},
      "sources":{"ip_api":a,"country_is":c,"ipwho":w}})
save("IP_GEOLOCATION_GENERAL",{"intent":"IP_GEOLOCATION_GENERAL","class":"judgment","schema":"param ip; scored country/lat/lon",
 "tolerance":"country exact (code or name); city provider-dependent, not scored; private/reserved correct only if no country claimed","traps":traps})

def doh(name):
    out={}
    for label,url in [("cloudflare",f"https://cloudflare-dns.com/dns-query?name={name}&type=TXT"),
                      ("google",f"https://dns.google/resolve?name={name}&type=TXT")]:
        d=get(url,headers={"Accept":"application/dns-json"})
        ans=sorted(x["data"].strip('"').replace('" "','') for x in d.get("Answer",[]) if x.get("type")==16)
        out[label]={"status":d.get("Status"),"txt":ans}
    return out
domains=["gmail.com","google.com","yahoo.com","outlook.com","paypal.com","amazon.com","github.com",
 "example.com","wikipedia.org","bbc.co.uk","proton.me","cloudflare.com","microsoft.com","apple.com","netflix.com"]
info={}
for dom in domains:
    spf=doh(dom); dmarc=doh(f"_dmarc.{dom}")
    assert spf["cloudflare"]["status"]==spf["google"]["status"],(dom,spf)
    assert dmarc["cloudflare"]["status"]==dmarc["google"]["status"],(dom,dmarc)
    info[dom]={"spf":spf,"dmarc":dmarc,
      "spf_rec":[t for t in spf["cloudflare"]["txt"] if t.lower().startswith("v=spf1")],
      "dmarc_rec":[t for t in dmarc["cloudflare"]["txt"] if t.lower().startswith("v=dmarc1")]}
    print("EMAIL",dom,"SPF",info[dom]["spf_rec"],"DMARC",info[dom]["dmarc_rec"],flush=True)
dkim={}
for name in ["google._domainkey.gmail.com","selector1._domainkey.microsoft.com","selector2._domainkey.outlook.com","default._domainkey.proton.me"]:
    d=doh(name); dkim[name]=d; print("DKIM",name,d["cloudflare"]["status"],[t[:60] for t in d["cloudflare"]["txt"]],flush=True)
json.dump({"queried_at":NOW,"info":info,"dkim":dkim},open(os.path.join(OUT,"email-survey.json"),"w"),indent=1)
print("survey saved")

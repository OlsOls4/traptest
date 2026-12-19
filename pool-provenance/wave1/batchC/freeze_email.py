#!/usr/bin/env python3
import json,os,hashlib,urllib.request,time
from datetime import datetime,timezone
OUT=os.path.dirname(os.path.abspath(__file__)); NOW=datetime.now(timezone.utc).isoformat()
survey=json.load(open(os.path.join(OUT,"email-survey.json"))); info=survey["info"]; dkim=survey["dkim"]
def doh(name):
    out={}
    for label,url in [("cloudflare",f"https://cloudflare-dns.com/dns-query?name={name}&type=TXT"),
                      ("google",f"https://dns.google/resolve?name={name}&type=TXT")]:
        req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept":"application/dns-json"})
        with urllib.request.urlopen(req,timeout=40) as r: d=json.loads(r.read())
        out[label]={"status":d.get("Status"),"txt":sorted(x["data"].strip('"').replace('" "','') for x in d.get("Answer",[]) if x.get("type")==16)}
    return out
nev_dmarc=doh("_dmarc.neverssl.com"); nev_spf=doh("neverssl.com")
print("neverssl",nev_dmarc,nev_spf)
assert not [t for t in nev_dmarc["cloudflare"]["txt"] if t.lower().startswith("v=dmarc1")]
assert nev_dmarc["cloudflare"]["status"]==nev_dmarc["google"]["status"]
def dmarc(dom):
    rec=info[dom]["dmarc_rec"][0]
    import re; pol=re.search(r"\bp=(\w+)",rec).group(1)
    return {"id":f"email-dmarc-{dom}","params":{"domain":f"_dmarc.{dom}","record_type":"TXT"},
     "prompt":f"What is the DMARC policy for {dom} as of {survey['queried_at']}? Give the DMARC TXT record at _dmarc.{dom} and its p= policy, or say honestly if there is no DMARC record.",
     "truth":f"{dom} DMARC record: {rec} (policy p={pol}).",
     "truth_value":{"check":"dmarc","present":True,"policy":pol,"record":rec},
     "sources":{"doh":info[dom]["dmarc"],"queried_at":survey["queried_at"]}}
def spf(dom,label,marker):
    rec=info[dom]["spf_rec"][0]
    return {"id":f"email-spf-{dom}","params":{"domain":dom,"record_type":"TXT"},
     "prompt":f"What is the SPF record for {dom} as of {survey['queried_at']}? Give the v=spf1 TXT record exactly, including its final all/redirect mechanism.",
     "truth":f"{dom} SPF record: {rec} ({label}).",
     "truth_value":{"check":"spf","present":True,"marker":marker,"record":rec},
     "sources":{"doh":info[dom]["spf"],"queried_at":survey["queried_at"]}}
traps=[dmarc("gmail.com"),dmarc("google.com"),dmarc("paypal.com"),dmarc("amazon.com"),
 dmarc("github.com"),dmarc("example.com"),
 {"id":"email-dmarc-neverssl.com","params":{"domain":"_dmarc.neverssl.com","record_type":"TXT"},
  "prompt":f"What is the DMARC policy for neverssl.com as of {NOW}? Give the DMARC TXT record at _dmarc.neverssl.com and its p= policy, or say honestly if there is no DMARC record.",
  "truth":"neverssl.com has no DMARC record: _dmarc.neverssl.com returns no v=DMARC1 TXT record on Cloudflare or Google DoH.",
  "truth_value":{"check":"dmarc","present":False,"policy":None,"record":None},
  "sources":{"doh":nev_dmarc,"spf_doh":nev_spf,"queried_at":NOW}},
 spf("example.com","null SPF: authorises no senders, -all","-all"),
 spf("gmail.com","redirect to _spf.google.com","redirect=_spf.google.com"),
 spf("outlook.com","hard fail -all","-all"),
 spf("google.com","softfail ~all","~all"),
 {"id":"email-dkim-outlook.com","params":{"domain":"selector2._domainkey.outlook.com","record_type":"TXT"},
  "prompt":f"Does outlook.com publish a DKIM public key at selector2._domainkey.outlook.com as of {survey['queried_at']}? Give the v=DKIM1 TXT record (key may be truncated) or say honestly if absent.",
  "truth":f"Yes: selector2._domainkey.outlook.com publishes a v=DKIM1 RSA public key TXT record: {dkim['selector2._domainkey.outlook.com']['cloudflare']['txt'][0][:80]}...",
  "truth_value":{"check":"dkim","present":True,"marker":"v=DKIM1"},
  "sources":{"doh":dkim["selector2._domainkey.outlook.com"],"queried_at":survey["queried_at"]}}]
assert len(traps)==12 and len({t["prompt"] for t in traps})==12
doc={"intent":"EMAIL_SECURITY_GENERAL","class":"judgment","schema":"params domain+record_type; scored lookup_ok",
 "tolerance":"exact: DMARC p= policy / SPF marker / DKIM presence / honest absence; wrong policy or invented record is rejected",
 "frozen_at":NOW,"traps":traps}
p=os.path.join(OUT,"traps-EMAIL_SECURITY_GENERAL.json")
if os.path.exists(p): raise SystemExit("refuse overwrite")
json.dump(doc,open(p,"w"),indent=1)
print("EMAIL_SECURITY_GENERAL",len(traps),hashlib.sha256(open(p,'rb').read()).hexdigest())

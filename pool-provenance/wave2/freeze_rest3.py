import json,datetime,ssl,socket,urllib.parse
from common import *
T={}
import atexit; atexit.register(lambda:[save_traps(i,t) for i,t in T.items()])
def add(i,t): T.setdefault(i,[]).append(t)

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

import json,subprocess,time,os
OUT=os.path.dirname(os.path.abspath(__file__))
def curl_json(url,timeout=30,retries=6):
    for a in range(retries):
        out=subprocess.run(["curl","-sL","-m",str(timeout),"-A","TrapTest/1.0",url],capture_output=True,text=True)
        try: return json.loads(out.stdout)
        except Exception:
            if a==retries-1: raise RuntimeError(f"curl_json {url[:120]} -> {out.stdout[:200]} {out.stderr[:100]}")
            time.sleep(3)
def curl_text(url,timeout=30):
    out=subprocess.run(["curl","-sL","-m",str(timeout),"-A","TrapTest/1.0",url],capture_output=True,text=True)
    return out.stdout
RPCS={
 "ethereum":["https://eth.drpc.org","https://eth-mainnet.public.blastapi.io","https://mainnet.gateway.tenderly.co","https://ethereum-rpc.publicnode.com"],
 "base":["https://base.drpc.org","https://mainnet.base.org"],
 "arbitrum":["https://arbitrum.drpc.org","https://arb1.arbitrum.io/rpc"],
 "polygon":["https://polygon.drpc.org","https://polygon-bor-rpc.publicnode.com"],
 "optimism":["https://optimism.drpc.org","https://mainnet.optimism.io"],
 "bsc":["https://bsc.drpc.org","https://bsc-dataseed.binance.org"],
 "sepolia":["https://sepolia.drpc.org","https://ethereum-sepolia-rpc.publicnode.com"],
}
def rpc(chain,method,params,idx=0):
    payload=json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params})
    last=None
    for a in range(6):
        url=RPCS[chain][(idx+a)%len(RPCS[chain])]
        time.sleep(0.3)
        out=subprocess.run(["curl","-sL","-m","30","-A","TrapTest/1.0","-H","Content-Type: application/json","-d",payload,url],capture_output=True,text=True)
        try:
            d=json.loads(out.stdout)
        except Exception:
            last=out.stdout[:200]; time.sleep(3); continue
        if "error" in d:
            last=str(d["error"])[:300]
            if d["error"].get("code") in (429,-32005,15,-32603) or "rate" in last.lower() or "limit" in last.lower():
                time.sleep(4); continue
            raise RuntimeError(last)
        return d["result"]
    raise RuntimeError(f"rpc {chain} {method} failed: {last}")
def eth_call(chain,to,data,block="latest",idx=0):
    return rpc(chain,"eth_call",[{"to":to,"data":data},block],idx)
def save_traps(intent,traps):
    p=os.path.join(OUT,f"traps-{intent}.json")
    json.dump({"intent":intent,"traps":traps},open(p,"w"),indent=1)
    print(intent,len(traps),"->",p)
def load_traps(intent):
    return json.load(open(os.path.join(OUT,f"traps-{intent}.json")))["traps"]

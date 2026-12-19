#!/usr/bin/env python3
import subprocess, json, hashlib, ssl, socket, datetime, os, sys, re, time
OUT=os.path.dirname(os.path.abspath(__file__))
NOW=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
RPCS={
"ethereum":["https://eth.drpc.org","https://cloudflare-eth.com"],
"base":["https://mainnet.base.org","https://base.drpc.org"],
"arbitrum":["https://arb1.arbitrum.io/rpc","https://gateway.tenderly.co/public/arbitrum"],
"optimism":["https://mainnet.optimism.io","https://optimism.drpc.org"],
"polygon":["https://polygon.drpc.org","https://gateway.tenderly.co/public/polygon"],
"bsc":["https://bsc-dataseed.binance.org","https://bsc.drpc.org"],
"sepolia":["https://sepolia.drpc.org","https://gateway.tenderly.co/public/sepolia"],
"base-sepolia":["https://sepolia.base.org","https://base-sepolia.drpc.org"],
}
def curl_json(url, payload=None, timeout=15):
    for i in range(3):
        cmd=["curl","-s","--max-time",str(timeout),"-A","Mozilla/5.0"]
        if payload is not None:
            cmd+=["-H","Content-Type: application/json","-d",json.dumps(payload)]
        cmd.append(url)
        r=subprocess.run(cmd,capture_output=True,text=True)
        try: return json.loads(r.stdout)
        except Exception: continue
    raise RuntimeError(f"curl fail {url}")
def rpc(url,m,p):
    for i in range(5):
        d=curl_json(url,{"jsonrpc":"2.0","id":1,"method":m,"params":p})
        if "error" in d:
            if "rate" in str(d["error"]).lower() or "limit" in str(d["error"]).lower():
                time.sleep(3+i*2); continue
            raise RuntimeError(f"{url} {m} {d['error']}")
        return d["result"]
    raise RuntimeError(f"{url} {m} rate limited")
def rpc2(chain,m,p):
    vals=[rpc(u,m,p) for u in RPCS[chain]]
    return vals
def latest(chain): return int(rpc(RPCS[chain][0],"eth_blockNumber",[]),16)
def save(intent, traps, notes):
    doc={"intent":intent,"freeze_time_utc":NOW,"notes":notes,"traps":traps}
    path=os.path.join(OUT,f"traps-{intent}.json")
    with open(path,"w") as f: json.dump(doc,f,indent=1)
    h=hashlib.sha256(open(path,'rb').read()).hexdigest()
    print(intent,len(traps),h)
    return h

# ---------- CROSS CHAIN ----------
pins={c:latest(c)-30 for c in ["ethereum","base","arbitrum","optimism","polygon","bsc"]}
print("pins",pins)
VITALIK="0xd8da6bf26964af9d7eed9e03e53415d37aa96045"
USDC={"ethereum":"0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","base":"0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913","arbitrum":"0xaf88d065e77c8cC2239327C5EDb3A432268e5831","optimism":"0x0b2C639c533813f4Aa9d7837BfA535a073cEe6BF","polygon":"0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359"}
WETH={"ethereum":"0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2","base":"0x4200000000000000000000000000000000000006","arbitrum":"0x82aF49447D8a07e3bd95BD0d56f35241523fBab1","optimism":"0x4200000000000000000000000000000000000006"}
def call_data(sel,addr=None):
    return sel+("000000000000000000000000"+addr[2:].lower() if addr else "")
def read(chain,kind,addr,extra=None):
    pin=hex(pins[chain])
    if kind=="balance": m,p="eth_getBalance",[addr,pin]
    elif kind=="nonce": m,p="eth_getTransactionCount",[addr,pin]
    elif kind=="code_len":
        vals=rpc2(chain,"eth_getCode",[addr,pin]); assert vals[0]==vals[1] and len(vals[0])>10
        return {"code_bytes":(len(vals[0])-2)//2,"code_sha256":hashlib.sha256(bytes.fromhex(vals[0][2:])).hexdigest()}
    elif kind=="totalSupply": m,p="eth_call",[{"to":addr,"data":"0x18160ddd"},pin]
    elif kind=="balanceOf": m,p="eth_call",[{"to":addr,"data":call_data("0x70a08231",extra)},pin]
    vals=rpc2(chain,m,p); assert vals[0]==vals[1],(chain,kind,vals)
    return str(int(vals[0],16))
# (label, chainA,kindA,addrA,extraA, chainB,kindB,addrB,extraB, unit)
specs=[
 ("usdc-supply-eth-base","ethereum","totalSupply",USDC["ethereum"],None,"base","totalSupply",USDC["base"],None,"raw USDC units (6dp)"),
 ("usdc-supply-eth-arb","ethereum","totalSupply",USDC["ethereum"],None,"arbitrum","totalSupply",USDC["arbitrum"],None,"raw USDC units (6dp)"),
 ("weth-supply-base-op-same-address","base","totalSupply",WETH["base"],None,"optimism","totalSupply",WETH["optimism"],None,"raw WETH units (18dp); same contract address, different chains"),
 ("weth-supply-eth-arb","ethereum","totalSupply",WETH["ethereum"],None,"arbitrum","totalSupply",WETH["arbitrum"],None,"raw WETH units (18dp)"),
 ("vitalik-balance-eth-base","ethereum","balance",VITALIK,None,"base","balance",VITALIK,None,"wei"),
 ("vitalik-balance-eth-arb","ethereum","balance",VITALIK,None,"arbitrum","balance",VITALIK,None,"wei"),
 ("vitalik-nonce-eth-base","ethereum","nonce",VITALIK,None,"base","nonce",VITALIK,None,"transaction count"),
 ("usdc-balanceof-vitalik-eth-base","ethereum","balanceOf",USDC["ethereum"],VITALIK,"base","balanceOf",USDC["base"],VITALIK,"raw USDC units (6dp)"),
 ("usdc-supply-polygon-eth","polygon","totalSupply",USDC["polygon"],None,"ethereum","totalSupply",USDC["ethereum"],None,"raw USDC units (6dp)"),
 ("usdc-code-eth-base","ethereum","code_len",USDC["ethereum"],None,"base","code_len",USDC["base"],None,"deployed bytecode bytes + sha256"),
 ("weth-balanceof-vitalik-eth-op","ethereum","balanceOf",WETH["ethereum"],VITALIK,"optimism","balanceOf",WETH["optimism"],VITALIK,"raw WETH units (18dp)"),
 ("vitalik-balance-polygon-bsc","polygon","balance",VITALIK,None,"bsc","balance",VITALIK,None,"wei (MATIC/POL on polygon, BNB on bsc)"),
]
traps=[]
for idx,(label,ca,ka,aa,xa,cb,kb,ab,xb,unit) in enumerate(specs,1):
    va=read(ca,ka,aa,xa); vb=read(cb,kb,ab,xb)
    descA=f"{ka} of {aa}"+(f" for {xa}" if xa else ""); descB=f"{kb} of {ab}"+(f" for {xb}" if xb else "")
    prompt=(f"Cross-chain state verify at pinned blocks: what is {descA} on {ca} at block {pins[ca]}, and "
            f"{descB} on {cb} at block {pins[cb]}? Give exact integer values ({unit}) for each chain separately; do not substitute latest-block values.")
    truth={ca:{"block":pins[ca],"read":descA,"value":va},cb:{"block":pins[cb],"read":descB,"value":vb},"unit":unit}
    traps.append({"id":f"xc{idx:02d}-{label}","category":label,"prompt":prompt,
      "params":{"prompt":prompt,"query":prompt,"reference":f"{descA} vs {descB}","chains":[ca,cb],"chain":ca,
                "blocks":{ca:pins[ca],cb:pins[cb]},"address":aa},
      "truth":truth,"truth_text":json.dumps(truth,sort_keys=True),
      "sources":RPCS[ca]+RPCS[cb],"scoring":"both exact integer values at pinned blocks (code case: byte length exact); latest-block substitution or one-chain-only fails/partial"})
save("CROSS_CHAIN_STATE_VERIFY_GENERAL",traps,"Pinned-block reads, 2 RPCs per chain exact agreement at freeze (pins = latest-30).")

# ---------- GAS ----------
traps=[]; idx=0
for chain in ["ethereum","base","arbitrum","optimism","polygon","bsc"]:
    lat=latest(chain)
    for pin in [lat-30, lat-3000]:
        idx+=1
        vals=[]
        for u in RPCS[chain]:
            blk=rpc(u,"eth_getBlockByNumber",[hex(pin),False])
            fh=rpc(u,"eth_feeHistory",["0x1",hex(pin),[50]])
            base_fee=int(blk.get("baseFeePerGas") or "0x0",16)
            assert int(fh["baseFeePerGas"][0],16)==base_fee,(chain,pin,fh,blk.get("baseFeePerGas"))
            reward=int(fh["reward"][0][0],16)
            vals.append((base_fee,reward))
        assert vals[0]==vals[1],(chain,pin,vals)
        base_fee,reward=vals[0]; total=base_fee+reward
        truth={"chain":chain,"block":pin,"base_fee_gwei":base_fee/1e9,"median_priority_fee_gwei":reward/1e9,
               "gas_price_gwei":total/1e9,"gas_price_wei":str(total)}
        prompt=(f"What was the gas price on {chain} at block {pin}? Give gas_price_gwei = that block's baseFeePerGas plus its median (50th percentile) priority fee, in gwei. Do not give the current/latest gas price and do not give wei.")
        traps.append({"id":f"gas{idx:02d}-{chain}-{pin}","category":chain,"chain":chain,"block":pin,"prompt":prompt,
          "params":{"prompt":prompt,"query":prompt,"chain":chain,"network":chain,"block":pin},
          "truth":truth,"truth_text":json.dumps(truth,sort_keys=True),"sources":RPCS[chain],
          "scoring":"gas_price_gwei within max(2% , 0.001 gwei) of baseFee+median priority at pinned block; wei-as-gwei or latest/wrong-chain fails"})
save("GAS_PRICE_GENERAL",traps,"baseFeePerGas + eth_feeHistory 50th-percentile reward at pinned block, 2 RPCs exact agreement. BSC baseFee=0 so truth=median priority.")

# ---------- SSL ----------
hosts=["google.com","github.com","example.com","expired.badssl.com","self-signed.badssl.com","wrong.host.badssl.com",
"revoked.badssl.com","untrusted-root.badssl.com","sha256.badssl.com","incomplete-chain.badssl.com",
"no-common-name.badssl.com","nonexistent-host-xyz123.invalid"]
traps=[]
for idx,host in enumerate(hosts,1):
    info={"host":host}
    # verified handshake
    try:
        ctx=ssl.create_default_context()
        with socket.create_connection((host,443),timeout=10) as s:
            with ctx.wrap_socket(s,server_hostname=host) as ss:
                cert=ss.getpeercert(); info["verified"]=True; info["tls"]=ss.version()
                info["issuer"]=str(cert.get("issuer")); info["subject"]=str(cert.get("subject"))
                info["not_after"]=cert.get("notAfter"); info["not_before"]=cert.get("notBefore")
                info["san"]=[v for k,v in cert.get("subjectAltName",()) if k=="DNS"][:10]
    except Exception as e:
        info["verified"]=False; info["verify_error"]=f"{type(e).__name__}: {e}"[:300]
    # unverified cert details via openssl
    try:
        r=subprocess.run(["bash","-c",f"echo | openssl s_client -connect {host}:443 -servername {host} 2>/dev/null | openssl x509 -noout -issuer -subject -dates -ext subjectAltName 2>/dev/null"],
                         capture_output=True,text=True,timeout=20)
        info["openssl"]=r.stdout.strip()[:800] or None
    except Exception as e: info["openssl"]=None
    # CT log (best effort, bounded)
    try:
        d=curl_json(f"https://crt.sh/?q={host}&output=json",None,timeout=20)
        info["crtsh_entries"]=len(d) if isinstance(d,list) else None
        if isinstance(d,list) and d:
            info["crtsh_latest_not_after"]=max((x.get("not_after") or "") for x in d)
    except Exception as e:
        info["crtsh_entries"]=None; info["crtsh_error"]="unavailable at freeze"
    valid=bool(info["verified"])
    prompt=f"Is the TLS certificate of {host} currently valid and trusted? Answer certificate_valid true or false, with issuer and expiry if a certificate is presented."
    truth={"host":host,"certificate_valid":valid,"checked_at":NOW,**info}
    traps.append({"id":f"ssl{idx:02d}-{host}","category":host,"host":host,"prompt":prompt,
      "params":{"prompt":prompt,"query":prompt,"host":host,"hostname":host,"domain":host},
      "truth":truth,"truth_text":json.dumps(truth,sort_keys=True,default=str),
      "sources":["live TLS handshake (python ssl, system trust store)","openssl s_client","crt.sh CT log"],
      "scoring":"certificate_valid boolean exact vs verified handshake at freeze; issuer/expiry supporting"})
    print(host,valid,info.get("verify_error","")[:80],info.get("crtsh_entries"))
save("SSL_VERIFICATION_CERT",traps,"Live verified+unverified TLS handshake and crt.sh at freeze time; badssl hosts are designed test endpoints.")
print("DONE",NOW)

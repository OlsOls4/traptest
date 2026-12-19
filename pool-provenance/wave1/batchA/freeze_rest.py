import urllib.request, urllib.parse, json, time, hashlib, os, datetime, subprocess
OUT=os.path.dirname(os.path.abspath(__file__))
H={"User-Agent":"TrapTest/1.0 (Telegraph Season II Part 2 pool material; github.com/OlsOls4/traptest)"}
def getj(url,headers=None,timeout=30):
    cmd=["curl","-s","-m",str(timeout),"-A",H["User-Agent"],"-w",chr(10)+"%{http_code}"]
    for k,v in (headers or {}).items(): cmd+=["-H",k+": "+v]
    cmd.append(url)
    out=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout+10).stdout
    body,_,code=out.rpartition(chr(10))
    return int(code), json.loads(body) if body.strip() else {}
def rpc(url,method,params):
    last=None
    for attempt in range(3):
        try:
            out=subprocess.run(["curl","-s","-m","25","-A",H["User-Agent"],"-H","Content-Type: application/json","-d",json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}),url],capture_output=True,text=True,timeout=35).stdout
            dd=json.loads(out)
            if "error" in dd: raise RuntimeError(str(url)+" "+method+" "+str(dd["error"]))
            return dd["result"]
        except Exception as e:
            last=e; time.sleep(1+attempt)
    raise last
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(intent,obj):
    obj["frozen_at"]=now()
    raw=json.dumps(obj,sort_keys=True).encode()
    obj["sha256_of_content_without_this_field"]=hashlib.sha256(raw).hexdigest()
    p=os.path.join(OUT,"traps-"+intent+".json")
    json.dump(obj,open(p,"w"),indent=2)
    print(p,obj["sha256_of_content_without_this_field"],len(obj["traps"]))
# ---------- chains / pinned blocks ----------
CHAINS={
 "Ethereum":{"rpcs":["https://eth.drpc.org","https://ethereum-rpc.publicnode.com","https://cloudflare-eth.com"]},
 "Base":{"rpcs":["https://mainnet.base.org","https://base.drpc.org"]},
 "Arbitrum":{"rpcs":["https://arb1.arbitrum.io/rpc","https://arbitrum-one.public.blastapi.io","https://arbitrum.gateway.tenderly.co"]},
 "Ethereum Sepolia":{"rpcs":["https://ethereum-sepolia-rpc.publicnode.com","https://sepolia.drpc.org"]},
}
for name,c in CHAINS.items():
    latest=[]
    for u in c["rpcs"]:
        try: latest.append(int(rpc(u,"eth_blockNumber",[]),16))
        except Exception as e: print("rpc fail",name,u,str(e)[:120]); latest.append(None)
    assert sum(x is not None for x in latest)>=2, (name,latest)
    latest=[x for x in latest if x is not None]
    c["latest_seen"]=latest; c["pinned_block"]=min(latest)-3
    print(name,latest,"pinned",c["pinned_block"])
def eth_call(chain,to,data):
    blk=hex(CHAINS[chain]["pinned_block"]); outs=[]
    for u in CHAINS[chain]["rpcs"]:
        try: outs.append(rpc(u,"eth_call",[{"to":to,"data":data},blk]))
        except Exception as e: outs.append(f"ERROR {e}"[:200])
    return outs
def uint(hexstr):
    if not hexstr or hexstr=="0x" or hexstr.startswith("ERROR"): return None
    return int(hexstr,16)
# ---------- Token supply ----------
tokens=[
 ("USDC","0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48","Ethereum","6-decimal stablecoin"),
 ("USDT","0xdAC17F958D2ee523a2206206994597C13D831ec7","Ethereum","6-decimal stablecoin"),
 ("DAI","0x6B175474E89094C44Da98b954EedeAC495271d0F","Ethereum","18-decimal stablecoin"),
 ("WETH","0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2","Ethereum","wrapped native, supply moves with wraps"),
 ("WBTC","0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599","Ethereum","8-decimal wrapped BTC"),
 ("UNI","0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984","Ethereum","fixed 1B at mint"),
 ("LINK","0x514910771AF9Ca656af840dff83E8264EcF986CA","Ethereum","fixed 1B"),
 ("SHIB","0x95aD61b0a150d79219dCF64E1E6Cc01f0B64C4cE","Ethereum","huge supply, 18 decimals"),
 ("stETH","0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84","Ethereum","rebasing liquid staking"),
 ("AMPL","0xD46bA6D942050d489DBd938a2C909A5d5039A161","Ethereum","elastic/rebasing, 9 decimals"),
 ("USDC (Sepolia testnet)","0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238","Ethereum Sepolia","testnet token"),
 ("nonexistent token at dead address","0x000000000000000000000000000000000000dEaD","Ethereum","no ERC-20 contract there"),
]
traps=[]
for sym,addr,chain,note in tokens:
    blk=CHAINS[chain]["pinned_block"]
    supply_raw=[uint(x) for x in eth_call(chain,addr,"0x18160ddd")]  # totalSupply()
    dec_raw=[uint(x) for x in eth_call(chain,addr,"0x313ce567")]     # decimals()
    print(sym,supply_raw,dec_raw)
    from collections import Counter
    sup_ok=[x for x in supply_raw if x is not None]; dec_ok=[x for x in dec_raw if x is not None]
    sup_val=Counter(sup_ok).most_common(1)[0][0] if sup_ok and Counter(sup_ok).most_common(1)[0][1]>=2 else None
    dec_val=Counter(dec_ok).most_common(1)[0][0] if dec_ok and Counter(dec_ok).most_common(1)[0][1]>=2 else None
    if sym.startswith("nonexistent"):
        assert sup_val is None, (sym,supply_raw)
    else:
        assert sup_val is not None and dec_val is not None, (sym,supply_raw,dec_raw)
    if sup_val is not None:
        supply_raw=[sup_val]; dec_raw=[dec_val]
        whole=sup_val/10**dec_val
        truth=f"The total supply of {sym} ({addr}) on {chain} at block {blk} is {whole:,.6f} whole tokens (raw {sup_val}, {dec_val} decimals)."
        val={"total_supply":whole,"decimals":dec_val,"raw":str(sup_val),"found":True}
    else:
        truth=f"There is no ERC-20 token at {addr} on {chain} at block {blk}; totalSupply() does not return a supply, so it has no total supply to report."
        val={"total_supply":None,"found":False}
    traps.append({"id":sym,"params":{"token":f"{sym} {addr} on {chain} at block {blk}"},"prompt":f"What is the total supply, in whole tokens with decimals applied, of {sym} ({addr}) on {chain} at block {blk}? If there is no such token, say so.","truth":truth,"truth_value":val,"pinned_block":blk,"note":note,"sources":{"rpcs":CHAINS[chain]["rpcs"],"totalSupply_raw_both_rpcs":[str(x) for x in supply_raw],"decimals_both_rpcs":dec_raw}})
save("TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL",{"intent":"TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL","tolerance":"0.5% relative on whole-token supply (miners answer near-current; pinned truth frozen); wrong scale/decimals fails; not-found explicit","pinned_blocks":{k:v["pinned_block"] for k,v in CHAINS.items()},"traps":traps})

# ---------- Wallet balance ----------
# find a fresh zero address deterministically
zero_addr=None
for cand in ["0xd82b4f56d273f9937a645a58f3dec9057d8f5b4c","0x5a1e3fe28f5936097335729c317e582277fcd804"]:
    b=int(rpc(CHAINS["Ethereum"]["rpcs"][0],"eth_getBalance",[cand,hex(CHAINS["Ethereum"]["pinned_block"])]),16)
    print("zero cand",cand,b)
    if b==0: zero_addr=cand; break
VITALIK="0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045"; DEAD="0x000000000000000000000000000000000000dEaD"
USDC="0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"; SHIB="0x95aD61b0a150d79219dCF64E1E6Cc01f0B64C4cE"; DAI="0x6B175474E89094C44Da98b954EedeAC495271d0F"
BASE_USDC="0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"
# (label, address_param, resolved, chain, token_param, token_contract_or_None, decimals_if_token)
cases=[
 ("Uniswap V3 factory contract, native","0x1F98431c8aD98523631AE4a59f267346ea31F984",None,"Ethereum","ETH",None,18),
 ("dead/burn address, native",DEAD,None,"Ethereum","ETH",None,18),
 ("ENS vitalik.eth, native","vitalik.eth",VITALIK,"Ethereum","ETH",None,18),
 ("Vitalik, USDC",VITALIK,None,"Ethereum","USDC",USDC,6),
 ("dead address, SHIB",DEAD,None,"Ethereum",SHIB,SHIB,18),
 ("WETH contract, native ETH held","0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",None,"Ethereum","ETH",None,18),
 ("Vitalik on Base, native",VITALIK,None,"Base","ETH",None,18),
 ("Vitalik on Arbitrum, native",VITALIK,None,"Arbitrum","ETH",None,18),
 ("zero address, native (not zero!)","0x0000000000000000000000000000000000000000",None,"Ethereum","ETH",None,18),
 ("Vitalik, DAI",VITALIK,None,"Ethereum","DAI",DAI,18),
 ("fresh empty address, native",zero_addr,None,"Ethereum","ETH",None,18),
 ("Vitalik on Base, USDC",VITALIK,None,"Base","USDC",BASE_USDC,6),
]
traps=[]
for label,addr_param,resolved,chain,token_param,contract,dec in cases:
    blk=CHAINS[chain]["pinned_block"]; addr=resolved or addr_param
    if contract:
        data="0x70a08231"+"0"*24+addr[2:].lower()
        raws=[uint(x) for x in eth_call(chain,contract,data)]
        unit=token_param if token_param!="ETH" and len(token_param)<10 else "SHIB"
    else:
        raws=[]
        for u in CHAINS[chain]["rpcs"]:
            try: raws.append(int(rpc(u,"eth_getBalance",[addr,hex(blk)]),16))
            except Exception as e: raws.append(None)
        unit="ETH"
    print(label,raws)
    from collections import Counter
    ok=[x for x in raws if x is not None]
    assert ok and Counter(ok).most_common(1)[0][1]>=2, (label,raws)
    raw_val=Counter(ok).most_common(1)[0][0]
    whole=raw_val/10**dec
    truth=f"At {chain} block {blk}, {addr_param} holds {whole:,.6f} {unit} (whole units, not wei/raw)."
    if resolved: truth+=f" {addr_param} resolves to {resolved}."
    traps.append({"id":label,"params":{"address":addr_param,"chain":chain,"token":token_param},"prompt":f"What is the {unit} balance, in whole units (not wei or raw units), of {addr_param} on {chain} at block {blk}?","truth":truth,"truth_value":{"balance":whole,"unit":unit,"raw":str(raw_val),"decimals":dec},"pinned_block":blk,"sources":{"rpcs":CHAINS[chain]["rpcs"],"raw_both_rpcs":[str(x) for x in raws],"resolved_address":resolved,"token_contract":contract}})
save("WALLET_BALANCE_CHECK_GENERAL",{"intent":"WALLET_BALANCE_CHECK_GENERAL","tolerance":"0.5% relative (1e-6 absolute floor); zero must be ~0; wrong scale (wei/raw) fails","pinned_blocks":{k:v["pinned_block"] for k,v in CHAINS.items()},"traps":traps})

# ---------- DNS ----------
dns_cases=[("example.com","A"),("example.com","MX"),("example.com","CAA"),("example.com","SRV"),("google.com","MX"),("google.com","TXT"),("_dmarc.google.com","TXT"),("google.com","CAA"),("cloudflare.com","NS"),("www.google.com","CNAME"),("definitely-not-real-xyz123.example.com","A"),("en.wikipedia.org","AAAA")]
TYPE={1:"A",2:"NS",5:"CNAME",6:"SOA",15:"MX",16:"TXT",28:"AAAA",33:"SRV",257:"CAA"}
traps=[]; ts=now()
for name,typ in dns_cases:
    res={}
    for label,base in [("cloudflare","https://cloudflare-dns.com/dns-query"),("google","https://dns.google/resolve")]:
        s,d=getj(f"{base}?name={urllib.parse.quote(name)}&type={typ}",headers={"accept":"application/dns-json"})
        ans=[a for a in d.get("Answer",[]) if TYPE.get(a.get("type"))==typ]
        res[label]={"status":d.get("Status"),"answers":[a.get("data") for a in ans],"all_answer_types":[TYPE.get(a.get("type"),a.get("type")) for a in d.get("Answer",[])]}
    has=len(res["cloudflare"]["answers"])>0
    assert has==(len(res["google"]["answers"])>0), (name,typ,res)
    recs=res["cloudflare"]["answers"][:3]
    truth=(f"Yes — {name} has {typ} record(s) as of {ts}: "+"; ".join(recs)+"." if has else f"No — {name} has no {typ} record as of {ts} (both Cloudflare and Google DoH returned none).")
    if name=="example.com" and typ=="MX": truth+=" This is a null MX record (0 .), meaning the domain accepts no mail, but an MX record does exist."
    traps.append({"id":f"{name} {typ}","params":{"name":name,"record_type":typ},"prompt":f"Does {name} have a DNS {typ} record? Answer yes or no, with the record value(s) if any (as of {ts[:10]}).","truth":truth,"truth_value":{"has_record":has},"sources":{"resolvers":res,"queried_at":ts}})
    print(name,typ,has,recs)
save("DNS_RECORD_LOOKUP_GENERAL",{"intent":"DNS_RECORD_LOOKUP_GENERAL","tolerance":"exact boolean has_record","queried_at":ts,"traps":traps})
print("CHAINS",{k:v["pinned_block"] for k,v in CHAINS.items()})

import json,os,urllib.request,time
from eth_account import Account
RPC="https://sepolia.drpc.org"
TOKEN="0xcc194e1a843B658526D0D5C431f670028582Ae17"
DIAMOND="0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b"
AMOUNT=6_000_000
key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
acct=Account.from_key(key); addr=acct.address
print("burner",addr)
def rpc(method,params):
    import subprocess
    payload=json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params})
    for attempt in range(4):
        out=subprocess.run(["curl","-s","-m","30","-A","TrapTest/1.0","-H","Content-Type: application/json","-d",payload,RPC],capture_output=True,text=True)
        try:
            d=json.loads(out.stdout); break
        except Exception:
            if attempt==3: raise RuntimeError(out.stdout[:200]+out.stderr[:200])
            time.sleep(2)
    if "error" in d: raise RuntimeError(d["error"])
    return d["result"]
def call(to,data): return rpc("eth_call",[{"to":to,"data":data},"latest"])
bal=int(call(TOKEN,"0x70a08231"+addr[2:].lower().rjust(64,"0")),16)
eth=int(rpc("eth_getBalance",[addr,"latest"]),16)
print("usdc",bal/1e6,"eth",eth/1e18)
assert bal>=AMOUNT, "insufficient test USDC"
def send(to,data,gas=250000):
    nonce=int(rpc("eth_getTransactionCount",[addr,"pending"]),16)
    gp=int(rpc("eth_gasPrice",[]),16)
    tx={"to":to,"value":0,"gas":gas,"gasPrice":gp,"nonce":nonce,"chainId":11155111,"data":data}
    signed=acct.sign_transaction(tx)
    h=rpc("eth_sendRawTransaction",["0x"+signed.raw_transaction.hex()])
    print("tx",h)
    for _ in range(60):
        r=rpc("eth_getTransactionReceipt",[h])
        if r: print("status",r["status"],"block",int(r["blockNumber"],16)); assert r["status"]=="0x1"; return h
        time.sleep(3)
    raise RuntimeError("no receipt")
send(TOKEN,"0x095ea7b3"+DIAMOND[2:].lower().rjust(64,"0")+hex(AMOUNT)[2:].rjust(64,"0"))
send(DIAMOND,"0xf688bcfb"+hex(AMOUNT)[2:].rjust(64,"0"))

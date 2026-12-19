import json,os,sys
sys.path.insert(0,os.path.expanduser("~/workspace/telegraph-traptest"))
from traptest.providers import DirectAskClient
from traptest.x402 import make_escrow_provider
key=open(os.path.expanduser("~/workspace/telegraph-traptest/.burner3.key")).read().strip()
client=DirectAskClient(payment_provider=make_escrow_provider(key),payment_mode="escrow",max_call_usd=0.02,spend_guard=lambda a:a<=0.02)
tests=[
 ("CURRENCY_EXCHANGE_CONVERT",{"from_currency":"USD","to_currency":"EUR","amount":100,"date":"2025-01-15"}),
 ("ONCHAIN_METRIC_VERIFY_GENERAL",{"address":"0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045","block":26660000,"metric":"balance"}),
 ("GAS_PRICE_GENERAL",{"chain":"ethereum","block":26660000}),
 ("FX_NOW_SEK",{"currency":"SEK","date":"2025-01-15"}),
 ("WEATHER_CHECK_TEMPERATURE",{"location":"London, UK","date":"2022-07-19"}),
 ("CRYPTO_PRICE_USD",{"symbol":"BTC","date":"2025-01-15"}),
 ("LIQUIDITY_DEPTH_VERIFY_GENERAL",{"pool":"0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc","chain":"ethereum","block":26660000}),
 ("MACRO_ECONOMIC_INDICATOR_GENERAL",{"indicator":"unemployment rate","country":"Spain","year":2023}),
 ("WALLET_BALANCE_CHECK_GENERAL",{"address":"0x0000000000000000000000000000000000000003","chain":"base","token":"ETH"}),
 ("CROSS_CHAIN_STATE_VERIFY_GENERAL",{"reference":"0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045","chains":"ethereum,base"}),
 ("MINING_HASHPRICE_VERIFY_GENERAL",{"block_height":980000,"unit":"USD/TH/day"}),
 ("VALIDATOR_PERFORMANCE_VERIFY_GENERAL",{"validator_index":1000,"epoch":300000}),
 ("WEATHER_FORECAST_VERIFY_GENERAL",{"location":"London, UK","date":"2022-07-19","forecast_temperature_c":37.5}),
 ("STOCK_PRICE_US_EQUITY",{"ticker":"AAPL","date":"2025-06-13"}),
]
for intent,params in tests:
    try:
        cat=client.miners(intent); e=next((m for m in cat if m.get("slug")=="a1-preflight"),cat[0])
        r=client.buy(intent,e["id"],params,miner_entry=e)
        print(intent,"OK",str(r.get("answer"))[:300],flush=True)
    except Exception as ex:
        print(intent,"ERR",str(ex)[:400],flush=True)

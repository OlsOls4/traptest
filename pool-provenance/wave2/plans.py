import json
# miners per intent: [likely correct..., likely wrong/hard negative...]
MINERS={
"CRYPTO_PRICE_USD":["a1-preflight","cp-coingecko","crypto-coinbase","nightshift-crypto","cp-binance"],
"LIQUIDITY_DEPTH_VERIFY_GENERAL":["a1-preflight","txlens","truvian-onchain-truth","liq-dex-pair","verifywire-liquidity-depth"],
"ONCHAIN_METRIC_VERIFY_GENERAL":["a1-preflight","ocm-eth-balance-drpc","txlens","verireceipt","ocm-drpc-rpc"],
"VALIDATOR_PERFORMANCE_VERIFY_GENERAL":["a1-preflight","val-beacon-publicnode","truth-validator-publicnode","sadio-beacon-validator","nightshift-validator"],
"URL_SAFE_GENERAL":["a1-preflight","guardwire-url-safe","nightshift-domain","zk-url-guard","fakewatch-url-safe"],
"THREAT_INTELLIGENCE_INDICATOR":["a1-preflight","tif-feodo","nightshift-threat","datawire-threat-intelligence","zk-threat-verdict"],
"MALWARE_DETECTION_HASH":["a1-preflight","guardwire-malware-detection","mal-circl","mal-otx","picket"],
"GAME_RESULT_GENERAL":["a1-preflight","sportwire-game-result","nightshift-sports","scorewire-oracle","game-tsdb-event"],
"MACRO_ECONOMIC_INDICATOR_GENERAL":["a1-preflight","macro-wb-gdp-us","datawire-macro-economic-indicator","metricwire-macro-economic-indicator","truvian-macro"],
"CURRENCY_EXCHANGE_CONVERT":["a1-preflight","fxex-frankfurter","fxex-frankfurter-hist","finwire-currency-exchange","nightshift-fx-convert"],
"LANGUAGE_TRANSLATION_GENERAL":["a1-preflight","tr-google","langwire-translation","tr-mymemory","tr-apertium"],
"ACADEMIC_SEARCH_GENERAL":["a1-preflight","acad-crossref-doi","scholarwire-academic-search","nightshift-academic","acad-openalex-works"],
"WEATHER_FORECAST_VERIFY_GENERAL":["a1-preflight","wxfv-om-archive","pinpoint-weather","weather-verify-openmeteo","wnd-era5"],
"AIR_QUALITY_INDEX_GENERAL":["a1-preflight","aqi-openmeteo","aq-om-hourly","metricwire-air-quality-index","zk-aqi-observed"],
"CVE_LOOKUP_CVSS":["a1-preflight","verireceipt","cve-nvd","cve-osv"],
"FACT_CHECK_GENERAL":["wikipedia-fact-check","factwire-fact-check","fact-ddg","a1-preflight"],
"SENTIMENT_ANALYSIS_GENERAL":["a1-preflight","aiwire-sentiment-analysis","langwire-sentiment-analysis","sadio-text-analytics"],
"STOCK_PRICE_US_EQUITY":["a1-preflight","nightshift-stock","twelve-data","stock-yahoo"],
"ONCHAIN_TX_LOOKUP_GENERAL":["a1-preflight","verity-onchain-lookup","otx-bs-eth-blocks","txlens"],
"DNS_RECORD_LOOKUP_GENERAL":["a1-preflight","guardwire-dns-record-lookup","dns-cf-a","nightshift-dns"],
"TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL":["a1-preflight","verireceipt","supply-coingecko","webin-erc20-supply","txlens"],
"WALLET_BALANCE_CHECK_GENERAL":["a1-preflight","verireceipt","trustgate-wallet-balance","txlens"],
"TOKEN_HOLDER_COUNT_GENERAL":["a1-preflight","breadwinner-price","chainwire-holder-count","zk-holders-pro"],
"IP_GEOLOCATION_GENERAL":["webin-ip-rdap","sadio-ip-geolocation","ipgeo-ipapi","a1-preflight"],
"SSL_VERIFICATION_CERT":["nightshift-ssl","livecert","ssl-crtsh","a1-preflight","sadio-ssl-cert-check"],
"EMAIL_SECURITY_GENERAL":["guardwire-email-security","aegis-signal-miner","vulnrank-triage","a1-preflight"],
"GAS_PRICE_GENERAL":["a1-preflight","gas-bs-eth","webin-evm-gas","sadio-multichain-gas","zk-gasfees","truvian-onchain-truth"],
"CROSS_CHAIN_STATE_VERIFY_GENERAL":["a1-preflight","txlens","zk-xstate-general","verifywire-cross-chain-state","livecert"],
"WEATHER_CHECK_TEMPERATURE":["pinpoint-weather","wx-openmeteo","agbe-weather-openmeteo","wxk-openmeteo","skywire-weather-check","a1-preflight"],
"FX_NOW_EUR":["fx-frankfurter","fx-now-frankfurter","verifywire-fx-now","praman-compliance-miner","agbe-fx-ecb","a1-preflight"],
"FX_NOW_CAD":["fx-frankfurter","fx-now-frankfurter","verifywire-fx-now","zk-cadref","agbe-fx-ecb","a1-preflight"],
"FX_NOW_SEK":["fx-frankfurter","fx-riksbank","verifywire-fx-now","zk-sek-verified","agbe-fx-ecb","a1-preflight"],
"URL_SCAN_VERDICT":["a1-preflight","netwire-url-scan","counterproof-url-scan","url-sentinel","nightshift-domain"],
"CRYPTO_TRANSFER_VERIFY_GENERAL":["txlens","livecert","ctx-cg","a1-preflight"],
"MINING_HASHPRICE_VERIFY_GENERAL":["a1-preflight","mine-mempool-hashprice","hash-whattomine","metricwire-mining-hashprice-verify","zk-hashprice"],
}
if __name__=="__main__":
    import sys,os
    mode=sys.argv[1]
    if mode=="pilot":
        plan={i:{"miners":m[:4]} for i,m in MINERS.items() if i in sys.argv[2:]}
        # trap_ids first 3 filled by caller script below
        for i in plan:
            traps=json.load(open(os.path.join(os.path.dirname(__file__),f"traps-{i}.json")))["traps"]
            plan[i]["trap_ids"]=[t["id"] for t in traps[:3]]
    else:
        plan={i:{"miners":MINERS[i]} for i in sys.argv[2:]}
    json.dump(plan,open(os.path.join(os.path.dirname(__file__),f"plan-{mode}.json"),"w"),indent=1)
    print(plan.keys())

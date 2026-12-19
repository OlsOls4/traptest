import json,os
# lean miner picks: [likely correct, likely hard-negative/wrong, backup]
MINERS={
"SPORTS_SCORE_GENERAL":["a1-preflight","nightshift-sports","scorewire-oracle"],
"EVENT_OUTCOME_RESOLUTION_GENERAL":["a1-preflight","tradewire-event-outcome-resolution","event-manifold"],
"TEXT_CLASSIFICATION_GENERAL":["a1-preflight","aiwire-text-classification","langwire-text-classification"],
"QUESTION_ANSWERING_GENERAL":["a1-preflight","wikipedia-question-answering","textwire-question-answering"],
"SANCTIONS_SCREENING_MATCH_GENERAL":["touchstone-checked","cachet-sanctions","san-un-list"],
"THREAT_IP_REPUTATION_GENERAL":["a1-preflight","tip-feodo","tip-abuseipdb"],
"GAME_RESULT_GENERAL":["sportwire-game-result","game-tsdb-event","a1-preflight"],
"SENTIMENT_ANALYSIS_GENERAL":["a1-preflight","aiwire-sentiment-analysis","sadio-text-analytics"],
"FACT_CHECK_GENERAL":["wikipedia-fact-check","factwire-fact-check","a1-preflight"],
"LANGUAGE_TRANSLATION_GENERAL":["a1-preflight","langwire-translation","tr-google"],
"URL_SAFE_GENERAL":["a1-preflight","zk-url-guard","nightshift-domain"],
"CRYPTO_PRICE_USD":["crypto-coinbase","cp-binance","nightshift-crypto"],
"FX_NOW_EUR":["fx-frankfurter","verifywire-fx-now","fx-now-frankfurter"],
"FX_NOW_CAD":["fx-frankfurter","verifywire-fx-now","fx-now-frankfurter"],
"FX_NOW_SEK":["fx-frankfurter","verifywire-fx-now","fx-now-frankfurter"],
"CURRENCY_EXCHANGE_CONVERT":["finwire-currency-exchange","fxex-frankfurter","nightshift-fx-convert"],
"ACADEMIC_SEARCH_GENERAL":["scholarwire-academic-search","acad-openalex-works","a1-preflight"],
"CVE_LOOKUP_CVSS":["verireceipt","cve-nvd","a1-preflight"],
"MACRO_ECONOMIC_INDICATOR_GENERAL":["a1-preflight","macro-wb-gdp-us","truvian-macro"],
"STOCK_PRICE_US_EQUITY":["a1-preflight","nightshift-stock","stock-yahoo"],
"IP_GEOLOCATION_GENERAL":["webin-ip-rdap","ipgeo-ipapi","a1-preflight"],
"VALIDATOR_PERFORMANCE_VERIFY_GENERAL":["nightshift-validator","val-beacon-publicnode"],
"MINING_HASHPRICE_VERIFY_GENERAL":["a1-preflight","metricwire-mining-hashprice-verify"],
"TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL":["a1-preflight","supply-coingecko","txlens"],
"ONCHAIN_METRIC_VERIFY_GENERAL":["verireceipt","ocm-eth-balance-drpc","a1-preflight"],
"ONCHAIN_TX_LOOKUP_GENERAL":["a1-preflight","verity-onchain-lookup","txlens"],
"CRYPTO_TRANSFER_VERIFY_GENERAL":["livecert","ctx-cg","a1-preflight"],
}
if __name__=="__main__":
    import sys
    mode=sys.argv[1]; intents=sys.argv[2:]
    plan={}
    for i in intents:
        cfg={"miners":MINERS[i]}
        if mode=="pilot":
            traps=json.load(open(os.path.join(os.path.dirname(__file__),f"traps-{i}.json")))["traps"]
            cfg["trap_ids"]=[t["id"] for t in traps[:3]]
        plan[i]=cfg
    json.dump(plan,open(os.path.join(os.path.dirname(__file__),f"plan-{mode}.json"),"w"),indent=1)
    print(mode,list(plan))

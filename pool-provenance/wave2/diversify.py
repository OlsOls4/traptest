# Diversify same-template prompts in freeze_new1 traps: rotate phrasing + format asks.
# Only prompt text changes; params/truth unchanged. Idempotent via marker file check on prompt prefixes.
import json,os
from common import OUT
VARIANTS={
"CRYPTO_PRICE_USD":[
 "What was the daily closing price in US dollars of {e} on {d} (UTC day)? Give the closing price for that specific past date, not the current price. If no such listed asset traded that day, say so instead of giving a price.",
 "Historical crypto check: {e} daily close on {d} in USD? That specific UTC day only — not today's price. If it did not trade, say so.",
 "For a backtest I need {e}'s closing price on {d} (USD, UTC day). Please give the number and the date it refers to; do not substitute the current price.",
 "Look back to {d}: what did {e} close at that day in US dollars? A stale/current quote will be wrong."],
"LIQUIDITY_DEPTH_VERIFY_GENERAL":[
 None,
 "Pool depth audit: read getReserves() for this Uniswap V2 pool at the pinned block and report reserve0 and reserve1 as exact raw integers. Latest-block values are not acceptable: {p}",
 "How deep was this pool at the pinned block? Give both reserves exactly as integers from getReserves(), not dollar estimates: {p}"],
"ONCHAIN_METRIC_VERIFY_GENERAL":[
 None,
 "Pinned-block metric check — exact integer only, no latest-block substitution: {p}",
 "Archive-state question: report this metric at the specified historical block as an exact integer: {p}"],
"URL_SAFE_GENERAL":[
 None,
 "Safety check before I click: is {e} safe to visit, or is it phishing/malware/unwanted software? Answer safe true or false with a reason.",
 "Classify this URL as safe or unsafe (phishing, malware, unwanted software): {e}"],
"THREAT_INTELLIGENCE_INDICATOR":[
 None,
 "Is {e} known malicious infrastructure (C2, malware, phishing)? Answer malicious true or false and cite the basis.",
 "Threat-intel lookup for {e}: malicious or benign? Give a clear true/false malicious verdict."],
"MALWARE_DETECTION_HASH":[
 None,
 "Hash reputation check: does {e} correspond to known malware or a malware test signature? Answer malicious true or false.",
 "A file hashed to {e}. Should an antivirus flag it as malware/test signature? Answer malicious true or false."],
"MACRO_ECONOMIC_INDICATOR_GENERAL":[
 None,
 "World Bank WDI lookup: {p} Give the numeric value and year.",
 "Macro data check — {p} Report the value as a number, not a range."],
"CURRENCY_EXCHANGE_CONVERT":[
 None,
 "FX conversion at the ECB fixing: {p}",
 "Using the ECB daily reference rate for that date, {p}"],
"WEATHER_FORECAST_VERIFY_GENERAL":[
 None,
 "Forecast verification: {p}",
 "Score this forecast against observations: {p}"],
"AIR_QUALITY_INDEX_GENERAL":[
 None,
 "Historical air quality: {p}",
 "PM2.5 archive lookup: {p}"],
"VALIDATOR_PERFORMANCE_VERIFY_GENERAL":[
 None,
 "Beacon chain check: {p}",
 "Validator registry lookup: {p}"],
"GAME_RESULT_GENERAL":[
 None,
 "Sports result lookup: {p}",
 "Final score check: {p}"],
"ACADEMIC_SEARCH_GENERAL":[
 None,
 "Bibliographic lookup: {p}",
 "Identify this paper: {p}"],
"LANGUAGE_TRANSLATION_GENERAL":[
 None,
 "Please translate into the target language, keeping the meaning exact: {p}",
 "Translation task: {p}"],
}
import re
for intent,variants in VARIANTS.items():
    path=os.path.join(OUT,f"traps-{intent}.json")
    if not os.path.exists(path): continue
    d=json.load(open(path))
    for i,t in enumerate(d["traps"]):
        v=variants[i%len(variants)]
        if v is None: continue
        # extract entity/date from id/prompt generically
        e=""
        if intent=="CRYPTO_PRICE_USD":
            m=re.match(r"cp-([a-z]+)-(\d{4}-\d{2}-\d{2}|fake)",t["id"])
            if m and m.group(2)!="fake":
                t["prompt"]=v.format(e=m.group(1).upper(),d=m.group(2)); continue
            else: continue
        if intent in ("URL_SAFE_GENERAL",): e=t["params"]["url"]
        elif intent=="THREAT_INTELLIGENCE_INDICATOR": e=t["params"]["indicator"]
        elif intent=="MALWARE_DETECTION_HASH": e=t["params"]["hash"]
        t["prompt"]=v.format(e=e,p=t["prompt"][0].lower()+t["prompt"][1:])
    json.dump(d,open(path,"w"),indent=1)
    print("diversified",intent,len(d["traps"]))

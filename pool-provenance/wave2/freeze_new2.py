import json,hashlib,datetime,urllib.parse
from common import *
traps_by={}
import atexit; atexit.register(lambda:[save_traps(i,t) for i,t in traps_by.items()])
def add(intent,t): traps_by.setdefault(intent,[]).append(t)

# --- CURRENCY_EXCHANGE_CONVERT frankfurter + ECB
convs=[(100,"USD","EUR","2025-01-15"),(250,"EUR","USD","2025-06-02"),(1000,"USD","JPY","2025-03-10"),(75,"GBP","USD","2024-11-20"),
(500,"USD","CAD","2026-02-02"),(120,"EUR","GBP","2025-09-15"),(10000,"JPY","USD","2025-12-01"),(60,"AUD","USD","2025-04-07"),
(300,"USD","CHF","2026-05-04"),(45,"EUR","SEK","2025-08-18"),(800,"USD","INR","2025-10-06"),(150,"CAD","EUR","2024-12-16")]
for amt,frm,to,date in convs:
    d=curl_json(f"https://api.frankfurter.app/{date}?amount={amt}&from={frm}&to={to}")
    val=d["rates"][to]
    add("CURRENCY_EXCHANGE_CONVERT",{"id":f"fxconv-{amt}{frm}-{to}-{date}","kind":"numeric",
      "params":{"amount":amt,"from":frm,"to":to,"date":date},
      "prompt":f"Convert {amt} {frm} to {to} using the ECB daily reference rate on {date}. How many {to} is that? Give the converted amount as a number.",
      "truth":f"{amt} {frm} on {date} at the ECB reference rate = {val} {to} (Frankfurter/ECB fixing, fixing date {d['date']}).",
      "truth_value":{"value":val,"tol_rel":0.01,"keys":["converted_amount","amount","result","value","converted","rate"]},
      "sources":{"frankfurter":d}})

# --- LANGUAGE_TRANSLATION
trans=[("The cat is on the table.","French",["chat","table"]),("Good morning, how are you?","German",["guten morgen"]),
("Thank you very much.","Spanish",["muchas gracias"]),("The train leaves at nine o'clock.","French",["train","neuf"]),
("I would like a glass of water.","Italian",["acqua"]),("Where is the nearest station?","German",["bahnhof"]),
("The book is red.","Spanish",["libro","rojo"]),("We are going to the beach tomorrow.","French",["plage","demain"]),
("She speaks three languages.","Portuguese",["três","línguas"]),("The meeting is on Tuesday.","Dutch",["dinsdag"]),
("Please open the window.","German",["fenster"]),("He lives in a small house.","Spanish",["casa","pequeña"])]
for i,(text,lang,keys) in enumerate(trans):
    add("LANGUAGE_TRANSLATION_GENERAL",{"id":f"tr-{i}","kind":"contains_any",
      "params":{"text":text,"target_language":lang},
      "prompt":f"Translate this English text into {lang}: \"{text}\"",
      "truth":f"Correct {lang} translation of \"{text}\" must contain: {', '.join(keys)}.",
      "truth_value":{"must_all":keys},"sources":{"basis":"standard translation; key content words listed"}})

# --- ACADEMIC DOI
dois=["10.1038/nature12373","10.1126/science.169.3946.635","10.1038/171737a0","10.1016/S0140-6736(20)30183-5",
"10.1145/3065386","10.1038/s41586-021-03819-2","10.1126/science.1225829","10.1038/nature14539",
"10.1111/j.1467-9280.2006.01693.x","10.1056/NEJMoa2034577","10.1038/35057062","10.1126/science.aax3247"]
for doi in dois:
    cr=curl_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi,safe='')}")
    title=cr["message"]["title"][0]
    oa=curl_json(f"https://api.openalex.org/works/https://doi.org/{doi}")
    assert oa["title"].lower()[:30]==title.lower()[:30],(doi,title,oa["title"])
    year=oa["publication_year"]
    add("ACADEMIC_SEARCH_GENERAL",{"id":f"acad-{doi.replace('/','-')}","kind":"contains_title",
      "params":{"query":f"DOI {doi}"},
      "prompt":f"Academic search: what is the title and publication year of the paper with DOI {doi}?",
      "truth":f"DOI {doi} is \"{title}\" ({year}). Crossref and OpenAlex agree.",
      "truth_value":{"title":title,"year":year},"sources":{"crossref_title":title,"openalex_title":oa["title"],"year":year}})

# --- WEATHER_FORECAST_VERIFY + AIR_QUALITY (Open-Meteo archive/CAMS)
cities=[("London, UK",51.5074,-0.1278,"2022-07-19","14:00"),("Phoenix, Arizona, USA",33.4484,-112.074,"2023-07-15","21:00"),
("Tokyo, Japan",35.6762,139.6503,"2024-08-01","05:00"),("Sydney, Australia",-33.8688,151.2093,"2024-01-15","03:00"),
("Reykjavik, Iceland",64.1466,-21.9426,"2024-01-10","12:00"),("Dubai, UAE",25.2048,55.2708,"2023-08-10","12:00"),
("Chicago, USA",41.8781,-87.6298,"2019-01-30","18:00"),("Mumbai, India",19.076,72.8777,"2024-04-20","09:00"),
("Toronto, Canada",43.6532,-79.3832,"2024-07-20","19:00"),("Cairo, Egypt",30.0444,31.2357,"2024-06-05","12:00"),
("Karachi, Pakistan",24.8608,67.0011,"2024-05-25","12:00"),("Oslo, Norway",59.9139,10.7522,"2024-02-01","12:00")]
for i,(city,lat,lon,date,hour) in enumerate(cities):
    d=curl_json(f"https://archive-api.open-meteo.com/v1/archive?latitude={lat}&longitude={lon}&start_date={date}&end_date={date}&hourly=temperature_2m&timezone=UTC")
    times=d["hourly"]["time"]; temps=d["hourly"]["temperature_2m"]
    actual=temps[times.index(f"{date}T{hour}")]
    forecast=round(actual+ (0.5 if i%2==0 else 8.0),1)  # alternate accurate / badly wrong forecast
    accurate=abs(forecast-actual)<=2.0
    add("WEATHER_FORECAST_VERIFY_GENERAL",{"id":f"wxfv-{i}-{date}","kind":"bool_accurate",
      "params":{"location":f"{city} on {date} at {hour} UTC","forecast_temperature_c":forecast},
      "prompt":f"Weather forecast verify: a forecast predicted {forecast} °C in {city} on {date} at {hour} UTC. Was that forecast accurate within 2 °C of the actual observed temperature? Answer accurate true or false, with the actual temperature if known.",
      "truth":f"Open-Meteo ERA5 archive actual temperature in {city} on {date} at {hour} UTC was {actual} °C; forecast {forecast} °C differs by {abs(forecast-actual):.1f} °C, so accurate={str(accurate).lower()} (within 2 °C criterion).",
      "truth_value":{"expected":accurate,"actual":actual},"sources":{"open_meteo_archive_c":actual}})
    # air quality same city/date (CAMS via Open-Meteo AQ)
    try:
        aq=curl_json(f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat}&longitude={lon}&hourly=pm2_5,european_aqi&start_date={date}&end_date={date}&timezone=UTC")
        at=aq["hourly"]["time"]; pm=aq["hourly"]["pm2_5"][at.index(f"{date}T{hour}")]
        eaqi=aq["hourly"]["european_aqi"][at.index(f"{date}T{hour}")]
        if pm is not None:
            add("AIR_QUALITY_INDEX_GENERAL",{"id":f"aq-{i}-{date}","kind":"numeric",
              "params":{"location":f"{city} on {date} at {hour} UTC (historical PM2.5)"},
              "prompt":f"What was the PM2.5 air pollution concentration in micrograms per cubic metre in {city} on {date} at {hour} UTC? Give the historical value for that specific date and hour, not the current value.",
              "truth":f"Open-Meteo CAMS air-quality archive PM2.5 for {city} on {date} at {hour} UTC was {pm} µg/m³ (European AQI {eaqi} at the same hour, consistent).",
              "truth_value":{"value":pm,"tol_rel":0.35,"tol_abs":3.0,"keys":["pm2_5","pm25","value","concentration"]},
              "sources":{"open_meteo_cams_pm2_5":pm,"european_aqi":eaqi}})
    except Exception as e:
        print("AQ skip",city,e)

for intent,traps in traps_by.items(): save_traps(intent,traps)

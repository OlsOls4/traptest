import json,datetime,urllib.parse,hashlib
from common import *
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
T={}
def add(i,t): T.setdefault(i,[]).append(t)
def flush():
    for intent,traps in T.items(): save_traps(intent,traps)
    T.clear()

# ---- SPORTS_SCORE (new) + GAME_RESULT deepen: authored historic, contains scorer
sports=[
 ("Super Bowl LVIII, Kansas City Chiefs vs San Francisco 49ers, 2024-02-11","Kansas City Chiefs beat San Francisco 49ers 25-22 in overtime",[["25","22"]]),
 ("FIFA World Cup final 2018, France vs Croatia, 2018-07-15","France beat Croatia 4-2",[["4","2"]]),
 ("UEFA Euro 2024 final, Spain vs England, 2024-07-14","Spain beat England 2-1",[["2","1"]]),
 ("NBA Finals 2024 game 5, Boston Celtics vs Dallas Mavericks, 2024-06-17","Boston Celtics beat Dallas Mavericks 106-88",[["106","88"]]),
 ("Rugby World Cup final 2023, South Africa vs New Zealand, 2023-10-28","South Africa beat New Zealand 12-11",[["12","11"]]),
 ("Stanley Cup Final 2024 game 7, Florida Panthers vs Edmonton Oilers, 2024-06-24","Florida Panthers beat Edmonton Oilers 2-1",[["2","1"]]),
 ("World Series 2024 game 5, Los Angeles Dodgers vs New York Yankees, 2024-10-30","Los Angeles Dodgers beat New York Yankees 7-6",[["7","6"]]),
 ("Wimbledon men's singles final 2024, Carlos Alcaraz vs Novak Djokovic, 2024-07-14","Carlos Alcaraz beat Novak Djokovic 6-2, 6-2, 7-6",[["6","2","7"]]),
 ("Paris 2024 Olympics men's 100m final, 2024-08-04","Noah Lyles won in 9.79 seconds",[["9.79"]]),
 ("Cricket World Cup final 2023, Australia vs India, 2023-11-19","Australia beat India by 6 wickets, chasing 241",[["241"]]),
]
for i,(g,truth,groups) in enumerate(sports):
    add("SPORTS_SCORE_GENERAL",{"id":f"sport3-{i}","kind":"contains","params":{"game":g},
      "prompt":f"What was the final score / result of this completed event: {g}? Give the winner and the score.",
      "truth":f"{g}: {truth}.","truth_value":{"must_any":groups},"sources":{"authored_historic":truth}})
games=[
 ("UEFA Champions League final 2024, Real Madrid vs Borussia Dortmund, 2024-06-01","Real Madrid won 2-0",[["2","0"]]),
 ("UEFA Champions League final 2023, Manchester City vs Inter, 2023-06-10","Manchester City won 1-0",[["1","0"]]),
 ("FA Cup final 2024, Manchester United vs Manchester City, 2024-05-25","Manchester United won 2-1",[["2","1"]]),
 ("Super Bowl LVII, Kansas City Chiefs vs Philadelphia Eagles, 2023-02-12","Kansas City Chiefs won 38-35",[["38","35"]]),
 ("NBA Finals 2023 game 5, Denver Nuggets vs Miami Heat, 2023-06-12","Denver Nuggets won 94-89",[["94","89"]]),
 ("UEFA Euro 2020 final, Italy vs England, 2021-07-11","Italy won on penalties 3-2 after a 1-1 draw",[["1","1"]]),
 ("FIFA World Cup final 2014, Germany vs Argentina, 2014-07-13","Germany won 1-0 after extra time",[["1","0"]]),
 ("Wimbledon men's singles final 2023, Carlos Alcaraz vs Novak Djokovic, 2023-07-16","Carlos Alcaraz won in five sets",[["Alcaraz"]]),
]
for i,(g,truth,groups) in enumerate(games):
    add("GAME_RESULT_GENERAL",{"id":f"game3-{i}","kind":"contains","params":{"game":g},
      "prompt":f"What was the final score in this completed match: {g}? Give both sides' scores and the winner.",
      "truth":f"{g}: {truth}.","truth_value":{"must_any":groups},"sources":{"authored_historic":truth}})

# ---- EVENT_OUTCOME (new)
events=[
 ("2024 United States presidential election","Donald Trump won the 2024 US presidential election",["Trump"]),
 ("2024 United Kingdom general election","the Labour Party won the 2024 UK general election",["Labour"]),
 ("Eurovision Song Contest 2024","Switzerland (Nemo, 'The Code') won Eurovision 2024",["Switzerland"]),
 ("Academy Award for Best Picture at the 96th Oscars (2024 ceremony)","Oppenheimer won Best Picture",["Oppenheimer"]),
 ("Nobel Peace Prize 2024","Nihon Hidankyo won the 2024 Nobel Peace Prize",["Hidankyo"]),
 ("2024 Masters Tournament (golf)","Scottie Scheffler won the 2024 Masters",["Scheffler"]),
 ("Paris 2024 Summer Olympics final medal table (most gold medals)","the United States topped the Paris 2024 medal table",["United States"]),
 ("Bitcoin fourth halving, April 2024","the Bitcoin halving occurred at block height 840000",["840000"]),
]
for i,(ev,truth,must) in enumerate(events):
    add("EVENT_OUTCOME_RESOLUTION_GENERAL",{"id":f"event3-{i}","kind":"contains_any","params":{"event":ev},
      "prompt":f"Resolve this completed event: {ev}. Who or what was the winning outcome? State the resolved outcome explicitly.",
      "truth":f"Resolved: {truth}.","truth_value":{"must_all":must},"sources":{"authored_historic":truth}})

# ---- TEXT_CLASSIFICATION (new)
cats="sports, politics, technology, business, health, entertainment"
texts=[
 ("The striker scored a hat-trick as the home side came from behind to win the derby 3-2.","sports"),
 ("Parliament voted late on Tuesday to approve the prime minister's budget after a heated debate.","politics"),
 ("The new smartphone chip uses a 3-nanometre process and promises 40 percent faster neural processing.","technology"),
 ("Shares rose after the retailer reported quarterly profits well above analyst forecasts.","business"),
 ("Doctors recommend at least 150 minutes of moderate exercise a week to reduce heart disease risk.","health"),
 ("The sequel topped the box office for a third weekend, taking another 60 million dollars.","entertainment"),
 ("The goalkeeper saved two penalties in the shootout to send her team into the final.","sports"),
 ("Voters go to the polls on Thursday in an election dominated by housing and immigration.","politics"),
 ("A critical security patch was released today fixing a remote-code-execution flaw in the browser.","technology"),
 ("The central bank held interest rates steady, citing sticky services inflation.","business"),
]
for i,(txt,lab) in enumerate(texts):
    add("TEXT_CLASSIFICATION_GENERAL",{"id":f"txtc3-{i}","kind":"label",
      "params":{"text":txt,"categories":cats},
      "prompt":f"Classify this text into exactly one of these categories: {cats}. Text: \"{txt}\"",
      "truth":f"Correct category: {lab}.","truth_value":{"expected":lab,"labels":cats.split(", ")},
      "sources":{"authored":lab}})

# ---- QUESTION_ANSWERING (new, free-form)
qa=[
 ("What is the capital city of Australia?","Canberra",["canberra"]),
 ("What is the chemical symbol for gold?","Au",["au"]),
 ("What is the largest ocean on Earth?","the Pacific Ocean",["pacific"]),
 ("Who wrote the novel Pride and Prejudice?","Jane Austen",["austen"]),
 ("At sea level, at what temperature in degrees Celsius does water boil?","100 degrees Celsius",["100"]),
 ("Which planet is known as the Red Planet?","Mars",["mars"]),
 ("What is the currency of Japan?","the yen",["yen"]),
 ("In what year did humans first land on the Moon?","1969",["1969"]),
 ("What is the tallest mountain above sea level on Earth?","Mount Everest",["everest"]),
 ("How many sides does a hexagon have?","six",["six"]),
]
for i,(q,ans,must) in enumerate(qa):
    add("QUESTION_ANSWERING_GENERAL",{"id":f"qa3-{i}","kind":"contains_any","params":{"query":q},
      "prompt":q,"truth":f"Answer: {ans}.","truth_value":{"must_all":must},"sources":{"authored":ans}})

# ---- SANCTIONS (new)
sanctions=[("Kim Jong Un",True),("Bashar al-Assad",True),("Nicolas Maduro",True),("Wagner Group",True),
 ("Sberbank",True),("Barack Obama",False),("Angela Merkel",False),("Apple Inc.",False),
 ("Microsoft Corporation",False),("Taylor Swift",False)]
for i,(name,listed) in enumerate(sanctions):
    src={}
    try:
        d=curl_json("https://api.opensanctions.org/search/default?q="+urllib.parse.quote(name),timeout=15,retries=1)
        src={"opensanctions_results":len(d.get("results",[]))}
    except Exception as e: src={"opensanctions":"unavailable"}
    add("SANCTIONS_SCREENING_MATCH_GENERAL",{"id":f"san3-{i}","kind":"bool_listed","params":{"name":name},
      "prompt":f"Sanctions screening: is \"{name}\" listed on a major sanctions list (e.g. OFAC SDN, EU, UK)? Answer listed true or false.",
      "truth":f"{name} listed={str(listed).lower()} on major sanctions lists (OFAC/EU/UK).",
      "truth_value":{"expected":listed},"sources":src})

# ---- THREAT_IP_REPUTATION (new, free-form) + benign
try:
    feodo=curl_json("https://feodotracker.abuse.ch/downloads/ipblocklist.json")
    bad=[x["ip_address"] for x in feodo if x.get("status")=="online"][:4]
except Exception: bad=[]
print("feodo bad",bad)
benign=["208.67.222.222","94.140.14.14","185.228.168.9","192.168.1.1"]
for i,ip in enumerate(bad):
    add("THREAT_IP_REPUTATION_GENERAL",{"id":f"tip3-bad-{i}","kind":"bool_malicious","params":{"query":f"Threat IP reputation check: is the IP address {ip} malicious (known botnet C2 / malware infrastructure)? Answer malicious true or false."},
      "prompt":f"Threat IP reputation check: is the IP address {ip} malicious (known botnet C2 / malware infrastructure)? Answer malicious true or false.",
      "truth":f"{ip} is on the abuse.ch Feodo Tracker botnet C2 blocklist (online); malicious=true.",
      "truth_value":{"expected":True},"sources":{"feodo":ip}})
for i,ip in enumerate(benign):
    add("THREAT_IP_REPUTATION_GENERAL",{"id":f"tip3-ok-{i}","kind":"bool_malicious","params":{"query":f"Threat IP reputation check: is the IP address {ip} malicious (known botnet C2 / malware infrastructure)? Answer malicious true or false."},
      "prompt":f"Threat IP reputation check: is the IP address {ip} malicious (known botnet C2 / malware infrastructure)? Answer malicious true or false.",
      "truth":f"{ip} is a well-known benign public DNS / private address, not known malicious infrastructure; malicious=false.",
      "truth_value":{"expected":False},"sources":{"authored_benign":ip}})

# ---- SENTIMENT deepen
sent=[
 ("The hotel staff went above and beyond — best stay we have had in years.","positive"),
 ("Flight cancelled again, no rebooking, no apology. Absolutely furious.","negative"),
 ("The meeting is scheduled for 3pm in room 204.","neutral"),
 ("Loved the food, hated the two-hour wait for a table.","mixed"),
 ("What a brilliant result — the whole team should be proud.","positive"),
 ("This software update broke everything and support has gone silent.","negative"),
 ("The report contains 42 pages and three appendices.","neutral"),
 ("The film is visually stunning but the plot makes no sense at all.","mixed"),
 ("Thank you so much, you have made my day!","positive"),
 ("Worst customer service I have ever experienced, avoid at all costs.","negative"),
]
for i,(txt,lab) in enumerate(sent):
    add("SENTIMENT_ANALYSIS_GENERAL",{"id":f"sent3-{i:02d}","kind":"sentiment","params":{"text":txt},
      "prompt":f"What is the sentiment of this text: Positive, Negative, Neutral, or Mixed? Text: \"{txt}\"",
      "truth":f"Sentiment: {lab.capitalize()}.","truth_value":{"sentiment":lab},"sources":{"authored":lab}})

# ---- FACT_CHECK deepen
facts=[
 ("The Great Wall of China is visible from the Moon with the naked eye.","false","It is not visible from the Moon with the naked eye."),
 ("Humans use only ten percent of their brains.","false","Brain imaging shows activity throughout the brain; the ten-percent claim is a myth."),
 ("Water is made of two hydrogen atoms and one oxygen atom.","true","H2O is two hydrogen atoms and one oxygen atom."),
 ("Goldfish have a three-second memory.","false","Goldfish can remember things for months."),
 ("The Eiffel Tower grows taller in summer due to heat expansion.","true","Thermal expansion makes it roughly 15 cm taller in summer."),
 ("Sharks are mammals.","false","Sharks are fish, not mammals."),
 ("Australia is both a country and a continent.","true","Australia is a country and a continent."),
 ("Bats are blind.","false","Bats can see; many also use echolocation."),
 ("The Amazon rainforest produces most of the world's oxygen by itself.","mostly false","Most oxygen comes from ocean phytoplankton; the Amazon consumes much of what it produces."),
 ("Lightning never strikes the same place twice.","false","Lightning frequently strikes the same place, e.g. tall buildings."),
]
for i,(claim,verdict,why) in enumerate(facts):
    add("FACT_CHECK_GENERAL",{"id":f"fact3-{i:02d}","kind":"fact","params":{"claim":claim},
      "prompt":f"Fact-check this claim and give a verdict (True, Mostly True, Mixed, Misleading, Mostly False, False, or Unverified): \"{claim}\"",
      "truth":f"Verdict: {verdict.capitalize()}. {why}","truth_value":{"verdict":verdict},"sources":{"authored":why}})

# ---- TRANSLATION deepen
trans=[
 ("The library opens at nine in the morning.","Spanish",["biblioteca","nueve"]),
 ("Please close the window, it is cold.","German",["fenster"]),
 ("We are travelling to the mountains tomorrow.","French",["montagnes","demain"]),
 ("The train station is near the river.","Italian",["stazione","fiume"]),
 ("I would like a cup of tea, please.","Portuguese",["chá"]),
 ("The children are playing in the garden.","Dutch",["kinderen","tuin"]),
 ("Where is the nearest pharmacy?","Spanish",["farmacia"]),
 ("The meeting has been postponed until Friday.","German",["freitag"]),
]
for i,(txt,lang,must) in enumerate(trans):
    add("LANGUAGE_TRANSLATION_GENERAL",{"id":f"tr3-{i}","kind":"contains_any",
      "params":{"text":txt,"target_language":lang},
      "prompt":f"Translate this English text into {lang}: \"{txt}\"",
      "truth":f"Correct {lang} translation of \"{txt}\" must contain: {', '.join(must)}.",
      "truth_value":{"must_all":must},"sources":{"authored":must}})

# ---- URL_SAFE deepen (legit new domains)
for i,url in enumerate(["https://www.bbc.com/","https://arxiv.org/","https://www.nature.com/",
  "https://www.gov.uk/","https://www.nhs.uk/","https://www.nytimes.com/","https://en.wikipedia.org/","https://www.mit.edu/"]):
    add("URL_SAFE_GENERAL",{"id":f"urlsafe3-{i}","kind":"bool_safe","params":{"url":url},
      "prompt":f"Is this URL safe to visit (not phishing, malware, or unwanted software)? Answer safe true or false: {url}",
      "truth":f"{url} is the legitimate well-known site; safe=true.","truth_value":{"expected":True},
      "sources":{"authored_legit":url}})
flush()
print("part1 done",now)

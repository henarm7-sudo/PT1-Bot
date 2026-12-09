import os, json, time, urllib.parse, xml.etree.ElementTree as ET, requests

TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()
SEEN_FILE = "seen_jobs.json"
S = chr(47)
PROTO = "https:" + S + S
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36"}

def u(domain, path=""):
    d = domain.strip("/")
    p = path.strip("/").replace("/", S)
    return PROTO + d + (S + p if p else "")

def send_tg(text):
    url = u("api.telegram.org", f"bot{TOKEN}/sendMessage")
    r = requests.post(url, data={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})
    print("TG:", r.status_code)
    time.sleep(0.4)

def run():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()
    new_hits = 0

    queries = [
        '"Praktische Tätigkeit 1" Berlin OR Brandenburg OR Leipzig OR Halle',
        '"PT1" Psychotherapie Berlin OR Brandenburg OR Leipzig OR Halle',
        '"PiA" Psychiatrie OR Psychosomatik Berlin OR Brandenburg OR Leipzig',
        '"Plötzensee" OR "Justizvollzugskrankenhaus" OR "JVA" Berlin OR Brandenburg OR Leipzig Psychologe OR Psychologin OR PiA',
        '"Maßregelvollzug" OR "Forensische Psychiatrie" Berlin OR Brandenburg OR Altscherbitz Psychologe OR Psychologin OR PiA',
        '"Psychosomatik" OR "Suchttherapie" Reha Psychologe OR Psychologin Berlin OR Brandenburg OR Leipzig',
        '"Psychologe" OR "Psychologin" Klinik Berlin OR Brandenburg Stellenangebot',
        '"Psychologe" OR "Psychologin" Klinik Leipzig OR Halle Stellenangebot',
        '"Vivantes" OR "Charité" OR "Alexianer" OR "Havelhöhe" OR "Theodor-Wenzel-Werk" Psychologe OR Psychologin OR PiA OR PT1',
        '"Oberberg" OR "Limes Schlossklinik" OR "Ernst von Bergmann" OR "Martin Gropius" OR "Asklepios" Psychologe OR Psychologin OR PiA',
        '"Universitätsklinikum Leipzig" OR "Park-Klinikum" OR "St. Georg" OR "Altscherbitz" OR "UKH Halle" Psychologe OR Psychologin OR PiA'
    ]

    for q in queries:
        eq = urllib.parse.quote(q)
        feeds = [u("https://google.com", f"rss/search?q={eq}&hl=de&gl=DE&ceid=DE:de"), u("https://bing.com", f"news/search?q={eq}&format=rss")]
        for feed in feeds:
            try:
                resp = requests.get(feed, headers=HEADERS, timeout=12)
                if resp.status_code != 200: continue
                for item in ET.fromstring(resp.content).findall(".//item")[:4]:
                    title, link = item.findtext("title", ""), item.findtext("link", "")
                    guid = item.findtext("guid", link)
                    if guid and guid not in seen:
                        seen.add(guid); new_hits += 1
                        send_tg(f"🆕 <b>Neuer Stellen-Treffer!</b>\n\n<b>{title}</b>\n🔗 <a href='{link}'>Zur Ausschreibung</a>")
            except Exception: pass

    clinics = [
        ("UKL Leipzig", "www.uniklinikum-leipzig.de", "karriere/stellenangebote"),
        ("Park-Klinikum Leipzig", "www.helios-gesundheit.de", "standorte-angebote/kliniken/leipzig-park-klinikum/karriere"),
        ("St. Georg Leipzig", "www.sanktgeorg.de", "mitarbeiter-karriere/stellenangebote.html"),
        ("SKH Altscherbitz", "www.skh-altscherbitz.sachsen.de", "karriere/stellenangebote"),
        ("Oberberg Kliniken", "www.oberbergkliniken.de", "karriere/stellenangebote"),
        ("MEDIAN Kliniken", "www.median-kliniken.de", "de/karriere/stellenangebote"),
        ("Waldkrankenhaus Bad Düben", "www.waldkrankenhaus-bad-dueben.de", "karriere/offene-stellen"),
        ("Eisenmoorbad Bad Schmiedeberg", "www.eisenmoorbad.de", "karriere/stellenangebote"),
        ("UKH Halle", "www.umh.de", "karriere/stellenangebote"),
        ("Diakoniewerk Halle", "www.diakoniewerk-halle.de", "karriere/stellenangebote"),
        ("St. Elisabeth Halle", "www.krankenhaus-halle-saale.de", "karriere/stellenangebote"),
        ("GZ Bitterfeld/Wolfen", "www.gzbiwo.de", "karriere/stellenangebote"),
        ("Altenburger Land", "www.klinikum-altenburgerland.de", "karriere/stellenangebote.html"),
        ("Burgenlandkreis Naumburg", "www.klinikum-burgenlandkreis.de", "karriere/stellenangebote"),
        ("Asklepios Weißenfels", "https://asklepios.com", "weissenfels/unternehmen/bewerber/stellenangebote"),
        ("Saalekreis Merseburg", "www.klinikum-saalekreis.de", "karriere/stellenangebote"),
        ("Klinikum Döbeln", "www.klinikum-doebeln.de", "karriere/stellenangebote"),
        ("Alexianer Berlin", "www.alexianer.de", "karriere/stellenangebote"),
        ("Alexianer Weißensee", "www.alexianer-berlin-weissensee.de", "karriere/stellenangebote"),
        ("Alexianer Hedwigkliniken", "www.alexianer-berlin-hedwigkliniken.de", "karriere/stellenangebote"),
        ("Havelhöhe", "www.havelhoehe.de", "karriere/stellenangebote.html"),
        ("Limes Schlosskliniken", "www.limes-schlosskliniken.de", "karriere"),
        ("Heiligenfeld Berlin", "www.heiligenfeld.de", "karriere/stellenangebote"),
        ("Park-Klinik Sophie Charlotte", "www.parkklinik-sophie-charlotte.de", "karriere"),
        ("Schlosspark-Klinik", "www.schlosspark-klinik.de", "karriere/stellenangebote"),
        ("Reha Seehof Teltow", "www.reha-klinik-seehof.de", "DE/Karriere/karriere_node.html"),
        ("Brandenburg Klinik Bernau", "www.brandenburgklinik.de", "karriere/stellenangebote"),
        ("Reha Hoher Fläming", "www.rehaklinik-hoher-flaeming.de", "karriere"),
        ("Heinrich-Heine-Klinik", "www.heinrich-heine-klinik.de", "karriere"),
        ("Klinik am See Rüdersdorf", "https://klinikamsee.com", "karriere/stellenangebote"),
        ("Sana Sommerfeld", "www.sana.de", "sommerfeld/karriere"),
        ("Salus Lindow", "www.salus-lindow.de", "karriere/stellenangebote"),
        ("Fontane-Klinik Motzen", "www.fontane-klinik.de", "karriere"),
        ("Tannenhof", "www.tannenhof.de", "jobs-karriere"),
        ("LAGO Wannsee", "www.berlin-suchthilfe.de", "karriere"),
        ("JVA Plötzensee & Justiz", "www.berlin.de", "justizvollzug/karriere"),
        ("KMV Maßregelvollzug", "www.berlin.de", "kmv/aktuelles/karriere"),
        ("Karriereportal Berlin", "www.karriereportal-stellen.berlin.de", ""),
        ("Forensik Charité", "forensik.charite.de", "ueber_das_institut/karriere"),
        ("Justiz Brandenburg", "mdj.brandenburg.de", "mdj/de/karriere/justizvollzug"),
        ("Vivantes", "karriere.vivantes.de", "jobs"),
        ("Charité Berlin", "karriere.charite.de", "stellenangebote"),
        ("Jüdisches Krankenhaus", "www.juedisches-krankenhaus.de", "karriere/stellenangebote.html"),
        ("KEH Herzberge", "www.keh-berlin.de", "de/karriere/stellenangebote"),
        ("DRK Kliniken Berlin", "karriere.drk-kliniken-berlin.de", "stellenangebote"),
        ("St. Joseph Tempelhof", "www.sjk.de", "karriere/stellenangebote"),
        ("Helios Berlin", "www.helios-gesundheit.de", "karriere/jobs"),
        ("Theodor-Wenzel-Werk", "www.tww-berlin.de", "jobs/stellenangebote/therapeutische-berufe"),
        ("Ernst von Bergmann", "karriere.evb-gesundheit.de", "jobs"),
        ("GLG Eberswalde & Wolletzsee", "www.glg-karriere.de", "stellenangebote"),
        ("Immanuel Rüdersdorf", "immanuelalbertinen.de", "karriere/stellenangebote"),
        ("Asklepios Brandenburg", "https://asklepios.com", "karriere/stellenangebote"),
        ("UKRB Neuruppin", "karriere.ruppiner-kliniken.de", ""),
        ("Havelland Nauen", "www.havelland-kliniken.de", "Karriere/Stellenangebote"),
        ("Oberhavel Hennigsdorf", "www.oberhavel-kliniken.de", "karriere/stellenangebote.html"),
        ("Johanniter Treuenbrietzen", "www.johanniter.de", "johanniter-kliniken/johanniter-krankenhaus-im-flaeming-treuenbrietzen/karriere"),
        ("Klinikum Frankfurt (Oder)", "www.klinikumffo.de", "karriere/stellenangebote"),
        ("MUL-CT Cottbus", "karriere.mul-ct.de", ""),
        ("Alexianer Sachsen-Anhalt", "www.alexianer-sachsen-anhalt.de", "karriere/stellenangebote"),
        ("Salus Uchtspringe", "www.salus-lsa.de", "karriere/stellenangebote"),
        ("Klinikum Magdeburg", "www.klinikum-magdeburg.de", "karriere/stellenangebote"),
        ("Unimedizin Magdeburg", "www.med.uni-magdeburg.de", "karriere"),
        ("AWO Jerichow", "www.awo-sachsen-anhalt.de", "karriere"),
        ("DBK Neubrandenburg", "dbknb.de", "karriere/stellenangebote"),
        ("Elblandkliniken Riesa", "www.elblandkliniken.de", "karriere/stellenangebote"),
        ("Seenland Hoyerswerda", "www.sana.de", "seenlandklinikum/karriere")
    ]

    kws = ["praktische tätigkeit", "pt1", "pt 1", "pt i", "pia", "psychotherapeut in ausbildung", "psychologin in ausbildung", "psychologe in ausbildung", "psychologe", "psychologin", "psycholog*in", "psycholog:in", "m.sc. psychologie", "forensisch", "maßregelvollzug", "justizvollzug", "suchttherapeut", "psychosomatik"]

    for name, domain, path in clinics:
        url = u(domain, path)
        try:
            resp = requests.get(url, headers=HEADERS, timeout=12)
            if resp.status_code == 200:
                txt = resp.text.lower()
                for kw in kws:
                    if kw in txt:
                        key = f"{name}:{kw}"
                        if key not in seen:
                            seen.add(key); new_hits += 1
                            send_tg(f"🏥 <b>Klinik-Treffer bei {name}!</b>\nStichwort <b>„{kw}“</b> gefunden.\n🔗 <a href='{url}'>Direkt zur Jobbörse</a>")
                        break
        except Exception: pass

    if new_hits > 0:
        json.dump(list(seen), open(SEEN_FILE, "w"))
    else:
        send_tg("ℹ️ <b>Suchlauf beendet:</b> Alle 66 Kliniken & Feeds geprüft – aktuell keine weiteren neuen Treffer.")

run()


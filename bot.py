import os, json, re, time, urllib.parse, xml.etree.ElementTree as ET, requests

TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()
SEEN_FILE = "seen_jobs.json"
S = chr(47)
PROTO = "https:" + S + S
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"}

def u(domain, path=""):
    d = domain.replace("https:", "").replace("http:", "").strip("/")
    p = path.strip("/").replace("/", S)
    return PROTO + d + (S + p if p else "")

def send_tg(text):
    url = u("api.telegram.org", f"bot{TOKEN}/sendMessage")
    requests.post(url, data={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})
    time.sleep(0.4)

BAD_WORDS = [
    "institutsambulanz", "ambulanz", "sprechstunde", "patienten", "behandlung",
    "beratung", "team", "über uns", "kontakt", "impressum", "datenschutz",
    "pflege", "arzt", "ärztin", "chefarzt", "oberarzt", "ergotherap", "physiotherap",
    "sozialarbeit", "sekretariat", "reinigung", "küche", "technik", "it-"
]

def is_valid_job(text, link=""):
    combined = (text + " " + link).lower()
    if any(b in combined for b in BAD_WORDS):
        return False
    if re.search(r'\bpia\b', combined):
        if not any(ok in combined for ok in ["ausbildung", "praktisch", "pt1", "pt 1", "psychotherap", "psycholog", "m/w/d", "stelle", "job"]):
            return False
    return True

def run():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()
    new_hits = 0

    job_queries = [
        '"Praktische Tätigkeit 1" (Berlin OR Brandenburg OR Leipzig OR Halle)',
        '"PT1" (Psychotherapie OR Psychiatrie) (Berlin OR Brandenburg OR Leipzig OR Halle)',
        '("Psychotherapeut in Ausbildung" OR "Psychotherapeut*in in Ausbildung" OR "Psychologin in Ausbildung") (Berlin OR Brandenburg OR Leipzig)',
        '("Psychologe" OR "Psychologin" OR "Psycholog*in") "(m/w/d)" (Klinik OR Psychiatrie OR Forensik OR Sucht OR Reha) (Berlin OR Brandenburg)',
        '("Psychologe" OR "Psychologin" OR "Psycholog*in") "(m/w/d)" (Klinik OR Psychiatrie OR Forensik OR Sucht OR Reha) (Leipzig OR Halle)',
        '("Vivantes" OR "Martin Gropius" OR "GLG" OR "Charité" OR "Alexianer") ("Psychologe" OR "Psychologin" OR "Psychotherapeut" OR "Ausbildung")',
        '("Maßregelvollzug" OR "Justizvollzug" OR "Plötzensee") ("Psychologe" OR "Psychologin" OR "Ausbildung" OR "PT1") (Berlin OR Brandenburg)'
    ]

    for q in job_queries:
        eq = urllib.parse.quote(q)
        feeds = [
            u("google.com", f"rss/search?q={eq}&hl=de&gl=DE&ceid=DE:de"),
            u("bing.com", f"news/search?q={eq}&format=rss")
        ]
        for feed in feeds:
            try:
                resp = requests.get(feed, headers=HEADERS, timeout=12)
                if resp.status_code != 200: continue
                for item in ET.fromstring(resp.content).findall(".//item")[:5]:
                    title = item.findtext("title", "")
                    link = item.findtext("link", "")
                    guid = item.findtext("guid", link)
                    t_low = title.lower()
                    if any(w in t_low for w in ["pt1", "pt 1", "praktische tätigkeit", "pia", "psycholog", "psychotherap", "m/w/d"]):
                        if is_valid_job(title, link) and guid and guid not in seen:
                            seen.add(guid); new_hits += 1
                            send_tg(f"💼 <b>Stellenanzeige (Web):</b>\n\n<b>{title}</b>\n🔗 <a href='{link}'>Direkt zur Anzeige</a>")
            except Exception: pass

    clinics = [
        ("Vivantes (Suche Psychotherapeut)", "karriere.vivantes.de", "jobs?q=Psychotherapeut"),
        ("Vivantes (Suche Psycholog)", "karriere.vivantes.de", "jobs?q=Psycholog"),
        ("GLG / Martin Gropius Krankenhaus", "www.glg-karriere.de", "stellenangebote"),
        ("Charité Berlin", "karriere.charite.de", "stellenangebote"),
        ("Alexianer Berlin", "www.alexianer.de", "karriere/stellenangebote"),
        ("Alexianer Weißensee", "www.alexianer-berlin-weissensee.de", "karriere/stellenangebote"),
        ("Alexianer Hedwigkliniken", "www.alexianer-berlin-hedwigkliniken.de", "karriere/stellenangebote"),
        ("Havelhöhe", "www.havelhoehe.de", "karriere/stellenangebote.html"),
        ("Theodor-Wenzel-Werk", "www.tww-berlin.de", "jobs/stellenangebote/therapeutische-berufe"),
        ("Jüdisches Krankenhaus", "www.juedisches-krankenhaus.de", "karriere/stellenangebote.html"),
        ("KEH Herzberge", "www.keh-berlin.de", "de/karriere/stellenangebote"),
        ("DRK Kliniken Berlin", "karriere.drk-kliniken-berlin.de", "stellenangebote"),
        ("St. Joseph Tempelhof", "www.sjk.de", "karriere/stellenangebote"),
        ("Helios Berlin", "www.helios-gesundheit.de", "karriere/jobs"),
        ("Oberberg Kliniken", "www.oberbergkliniken.de", "karriere/stellenangebote"),
        ("Limes Schlosskliniken", "www.limes-schlosskliniken.de", "karriere"),
        ("Heiligenfeld Berlin", "www.heiligenfeld.de", "karriere/stellenangebote"),
        ("Park-Klinik Sophie Charlotte", "www.parkklinik-sophie-charlotte.de", "karriere"),
        ("Schlosspark-Klinik", "www.schlosspark-klinik.de", "karriere/stellenangebote"),
        ("Ernst von Bergmann Potsdam", "karriere.evb-gesundheit.de", "jobs"),
        ("Immanuel Rüdersdorf", "immanuelalbertinen.de", "karriere/stellenangebote"),
        ("Asklepios Brandenburg", "https://asklepios.com", "karriere/stellenangebote"),
        ("UKRB Neuruppin", "karriere.ruppiner-kliniken.de", ""),
        ("Havelland Nauen", "www.havelland-kliniken.de", "Karriere/Stellenangebote"),
        ("Oberhavel Hennigsdorf", "www.oberhavel-kliniken.de", "karriere/stellenangebote.html"),
        ("Johanniter Treuenbrietzen", "www.johanniter.de", "johanniter-kliniken/johanniter-krankenhaus-im-flaeming-treuenbrietzen/karriere"),
        ("Klinikum Frankfurt (Oder)", "www.klinikumffo.de", "karriere/stellenangebote"),
        ("MUL-CT Cottbus", "karriere.mul-ct.de", ""),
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
        ("Forensik Charité", "forensik.charite.de", "ueber_das_institut/karriere"),
        ("UKL Leipzig", "www.uniklinikum-leipzig.de", "karriere/stellenangebote"),
        ("Helios Park-Klinikum Leipzig", "www.helios-gesundheit.de", "standorte-angebote/kliniken/leipzig-park-klinikum/karriere"),
        ("St. Georg Leipzig", "www.sanktgeorg.de", "mitarbeiter-karriere/stellenangebote.html"),
        ("SKH Altscherbitz", "www.skh-altscherbitz.sachsen.de", "karriere/stellenangebote"),
        ("MEDIAN Kliniken", "www.median-kliniken.de", "de/karriere/stellenangebote"),
        ("Waldkrankenhaus Bad Düben", "www.waldkrankenhaus-bad-dueben.de", "karriere/offene-stellen"),
        ("UKH Halle", "www.umh.de", "karriere/stellenangebote"),
        ("Diakoniewerk Halle", "www.diakoniewerk-halle.de", "karriere/stellenangebote"),
        ("St. Elisabeth Halle", "www.krankenhaus-halle-saale.de", "karriere/stellenangebote"),
        ("GZ Bitterfeld/Wolfen", "www.gzbiwo.de", "karriere/stellenangebote"),
        ("Altenburger Land", "www.klinikum-altenburgerland.de", "karriere/stellenangebote.html"),
        ("Burgenlandkreis Naumburg", "www.klinikum-burgenlandkreis.de", "karriere/stellenangebote"),
        ("Asklepios Weißenfels", "https://asklepios.com", "weissenfels/unternehmen/bewerber/stellenangebote"),
        ("Saalekreis Merseburg", "www.klinikum-saalekreis.de", "karriere/stellenangebote"),
        ("Klinikum Döbeln", "www.klinikum-doebeln.de", "karriere/stellenangebote"),
        ("Alexianer Sachsen-Anhalt", "www.alexianer-sachsen-anhalt.de", "karriere/stellenangebote"),
        ("Salus Uchtspringe", "www.salus-lsa.de", "karriere/stellenangebote"),
        ("Klinikum Magdeburg", "www.klinikum-magdeburg.de", "karriere/stellenangebote"),
        ("Unimedizin Magdeburg", "www.med.uni-magdeburg.de", "karriere"),
        ("AWO Jerichow", "www.awo-sachsen-anhalt.de", "karriere"),
        ("DBK Neubrandenburg", "dbknb.de", "karriere/stellenangebote"),
        ("Elblandkliniken Riesa", "www.elblandkliniken.de", "karriere/stellenangebote"),
        ("Seenland Hoyerswerda", "www.sana.de", "seenlandklinikum/karriere")
    ]

    # Erkennt alle Gender-Formen: Psychologe, Psychologin, Psycholog*in, Psycholog:in, Psychotherapeut*in, PT1, PiA
    job_kws = ["praktische tätigkeit", "pt1", "pt 1", "pt i", "pia", "psycholog", "psychotherapeut"]

    for name, domain, path in clinics:
        base_url = u(domain, path)
        try:
            resp = requests.get(base_url, headers=HEADERS, timeout=12)
            if resp.status_code != 200: continue
            links = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', resp.text, re.IGNORECASE | re.DOTALL)
            for href, raw_title in links:
                clean_title = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', raw_title)).strip()
                t_low = clean_title.lower()
                if len(clean_title) < 8 or len(clean_title) > 180: continue



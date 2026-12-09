import os, json, re, time, urllib.parse, xml.etree.ElementTree as ET, requests

TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()
SEEN_FILE = "seen_jobs.json"
S = chr(47)
PROTO = "https:" + S + S
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36"}

BAD_WORDS = ["institutsambulanz", "ambulanz", "sprechstunde", "patienten", "behandlung", "beratung", "team", "über uns", "kontakt", "impressum", "datenschutz", "pflege", "arzt", "ärztin", "chefarzt", "oberarzt", "ergotherap", "physiotherap", "sozialarbeit", "sekretariat"]
JOB_KWS = ["praktische tätigkeit", "pt1", "pt 1", "pt i", "pia", "psycholog", "psychotherapeut"]

def u(domain, path=""):
    d = domain.strip("/")
    p = path.strip("/").replace("/", S)
    return PROTO + d + (S + p if p else "")

def send_tg(text):
    requests.post(u("api.telegram.org", f"bot{TOKEN}/sendMessage"), data={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})
    time.sleep(0.4)

def is_valid(text, link=""):
    c = (text + " " + link).lower()
    if any(b in c for b in BAD_WORDS):
        return False
    if re.search(r'\bpia\b', c) and not any(ok in c for ok in ["ausbildung", "praktisch", "pt1", "pt 1", "psychotherap", "psycholog", "m/w/d", "stelle", "job"]):
        return False
    return True

def run():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()
    hits = 0

    queries = [
        '"Praktische Tätigkeit 1" (Berlin OR Brandenburg OR Leipzig OR Halle)',
        '"PT1" (Psychotherapie OR Psychiatrie) (Berlin OR Brandenburg OR Leipzig OR Halle)',
        '("Psychotherapeut in Ausbildung" OR "Psychotherapeut*in in Ausbildung" OR "Psychologin in Ausbildung") (Berlin OR Brandenburg OR Leipzig)',
        '("Psychologe" OR "Psychologin" OR "Psycholog*in") "(m/w/d)" (Klinik OR Psychiatrie OR Forensik OR Sucht OR Reha) (Berlin OR Brandenburg)',
        '("Psychologe" OR "Psychologin" OR "Psycholog*in") "(m/w/d)" (Klinik OR Psychiatrie OR Forensik OR Sucht OR Reha) (Leipzig OR Halle)',
        '("Vivantes" OR "Martin Gropius" OR "GLG" OR "Charité" OR "Alexianer") ("Psychologe" OR "Psychologin" OR "Psychotherapeut" OR "Ausbildung")',
        '("Maßregelvollzug" OR "Justizvollzug" OR "Plötzensee") ("Psychologe" OR "Psychologin" OR "Ausbildung" OR "PT1") (Berlin OR Brandenburg)'
    ]

    for q in queries:
        eq = urllib.parse.quote(q)
        for feed in [u("https://google.com", f"rss/search?q={eq}&hl=de&gl=DE&ceid=DE:de"), u("https://bing.com", f"news/search?q={eq}&format=rss")]:
            try:
                r = requests.get(feed, headers=HEADERS, timeout=12)
                if r.status_code != 200: continue
                for it in ET.fromstring(r.content).findall(".//item")[:5]:
                    t, l = it.findtext("title", ""), it.findtext("link", "")
                    g = it.findtext("guid", l)
                    if any(w in t.lower() for w in JOB_KWS + ["m/w/d"]) and is_valid(t, l) and g and g not in seen:
                        seen.add(g); hits += 1
                        send_tg(f"💼 <b>Stellenanzeige (Web):</b>\n\n<b>{t}</b>\n🔗 <a href='{l}'>Direkt zur Anzeige</a>")
            except Exception: pass

    if os.path.exists("clinics.txt"):
        for line in open("clinics.txt", encoding="utf-8"):
            parts = line.strip().split("|")
            if len(parts) < 2: continue
            name, domain, path = parts[0], parts[1], parts[2] if len(parts) > 2 else ""
            try:
                r = requests.get(u(domain, path), headers=HEADERS, timeout=12)
                if r.status_code != 200: continue
                for href, raw_t in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r.text, re.I | re.S):
                    ct = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', raw_t)).strip()
                    if 8 <= len(ct) <= 180 and any(kw in ct.lower() for kw in JOB_KWS):
                        fl = href if href.startswith("http") else (PROTO + domain.strip("/") + (href if href.startswith("/") else S + href))
                        if is_valid(ct, fl) and fl not in seen:
                            seen.add(fl); hits += 1
                            send_tg(f"🏥 <b>{name}:</b>\n\n<b>{ct}</b>\n🔗 <a href='{fl}'>Direkt zur Stellenanzeige</a>")
            except Exception: pass

    if hits > 0:
        json.dump(list(seen), open(SEEN_FILE, "w"))

run()




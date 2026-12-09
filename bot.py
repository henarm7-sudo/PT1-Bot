import os, json, re, time, requests

TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()
SEEN_FILE = "seen_jobs.json"
S = chr(47)
PROTO = "https:" + S + S
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0.0.0 Safari/537.36"}

BAD_WORDS = [
    "institutsambulanz", "ambulanz", "sprechstunde", "patienten", "behandlung",
    "beratung", "team", "über uns", "kontakt", "impressum", "datenschutz",
    "pflege", "arzt", "ärztin", "chefarzt", "oberarzt", "ergotherap",
    "physiotherap", "sozialarbeit", "sekretariat", "fachbereich", "abteilung",
    "klinik für", "zentrum für", "weiterbildung", "studium", "veranstaltung"
]

JOB_KWS = ["praktische tätigkeit", "pt1", "pt 1", "pt i", "pia", "psycholog", "psychotherapeut"]
JOB_SIGNALS = ["m/w/d", "w/m/d", "d/m/w", "m/w/x", "in ausbildung", "pt1", "pt 1", "pt i", "praktische tätigkeit", "vollzeit", "teilzeit", "stellenangebot", "ausschreibung", "unbefristet", "befristet"]
URL_SIGNALS = ["/job", "/stelle", "/vacanc", "jobid", "stellenausschreibung", ".pdf"]

def u(domain, path=""):
    d = domain.replace("https:", "").replace("http:", "").strip("/")
    p = path.strip("/").replace("/", S)
    return PROTO + d + (S + p if p else "")

def send_tg(text):
    requests.post(u("api.telegram.org", f"bot{TOKEN}/sendMessage"), data={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})
    time.sleep(0.4)

def is_valid(text, link=""):
    t_low = text.lower()
    l_low = link.lower()
    c = t_low + " " + l_low

    if any(b in c for b in BAD_WORDS):
        return False

    if re.search(r'\bpia\b', c) and not any(ok in c for ok in ["ausbildung", "praktisch", "pt1", "pt 1", "m/w/d", "w/m/d"]):
        return False

    has_title_signal = any(sig in t_low for sig in JOB_SIGNALS)
    has_url_signal = any(usig in l_low for usig in URL_SIGNALS)
    return has_title_signal or has_url_signal

def run():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()
    hits = 0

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
                    if 10 <= len(ct) <= 180 and any(kw in ct.lower() for kw in JOB_KWS):
                        fl = href if href.startswith("http") else (PROTO + domain.strip("/") + (href if href.startswith("/") else S + href))
                        if is_valid(ct, fl) and fl not in seen:
                            seen.add(fl); hits += 1
                            send_tg(f"🏥 <b>{name}:</b>\n\n<b>{ct}</b>\n🔗 <a href='{fl}'>Direkt zur Stellenanzeige</a>")
            except Exception: pass

    if hits > 0:
        json.dump(list(seen), open(SEEN_FILE, "w"))

run()





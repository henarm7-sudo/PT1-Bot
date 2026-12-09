import os, json, re, time, requests
from playwright.sync_api import sync_playwright

TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()
SEEN_FILE = "seen_jobs.json"
S = chr(47)
PROTO = "https:" + S + S

BAD_WORDS = ["institutsambulanz", "ambulanz", "sprechstunde", "patienten", "behandlung", "beratung", "team", "über uns", "kontakt", "impressum", "datenschutz", "pflege", "arzt", "ärztin", "chefarzt", "oberarzt", "ergotherap", "physiotherap", "sozialarbeit", "sekretariat", "fachbereich", "abteilung", "klinik für", "zentrum für", "weiterbildung", "studium", "veranstaltung"]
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
    t_low, l_low = text.lower(), link.lower()
    c = t_low + " " + l_low
    if any(b in c for b in BAD_WORDS): return False
    if re.search(r'\bpia\b', c) and not any(ok in c for ok in ["ausbildung", "praktisch", "pt1", "pt 1", "m/w/d", "w/m/d"]): return False
    return any(sig in t_low for sig in JOB_SIGNALS) or any(usig in l_low for usig in URL_SIGNALS)

def run():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()
    hits = 0

    if os.path.exists("clinics.txt"):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            for line in open("clinics.txt", encoding="utf-8"):
                parts = line.strip().split("|")
                if len(parts) < 2: continue
                name, domain, path = parts[0], parts[1], parts[2] if len(parts) > 2 else ""
                base_url = u(domain, path)
                try:
                    page.goto(base_url, timeout=15000, wait_until="domcontentloaded")
                    page.wait_for_timeout(2500)
                    links = page.eval_on_selector_all("a", "els => els.map(e => ({href: e.href, text: e.innerText}))")
                    for item in links:
                        ct = re.sub(r'\s+', ' ', item.get("text", "")).strip()
                        fl = item.get("href", "")
                        if 10 <= len(ct) <= 180 and any(kw in ct.lower() for kw in JOB_KWS):
                            if fl.startswith("http") and is_valid(ct, fl) and fl not in seen:
                                seen.add(fl); hits += 1
                                send_tg(f"🏥 <b>{name}:</b>\n\n<b>{ct}</b>\n🔗 <a href='{fl}'>Direkt zur Stellenanzeige</a>")
                except Exception: continue
            browser.close()

    if hits > 0:
        json.dump(list(seen), open(SEEN_FILE, "w"))

run()






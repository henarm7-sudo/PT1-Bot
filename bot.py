import os, json, re, time, requests
from playwright.sync_api import sync_playwright

TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()
SEEN_FILE = "seen_jobs.json"
S = chr(47)
PROTO = "https:" + S + S

BAD_WORDS = [
    "institutsambulanz", "ambulanz", "sprechstunde", "patienten", "behandlung",
    "beratung", "team", "über uns", "kontakt", "impressum", "datenschutz",
    "pflege", "arzt", "ärztin", "chefarzt", "oberarzt", "ergotherap",
    "physiotherap", "sozialarbeit", "sekretariat", "fachbereich", "abteilung",
    "klinik für", "zentrum für", "weiterbildung", "studium", "veranstaltung",
    "alle stellen", "zurück", "mehr erfahren", "weiterlesen", "übersicht", "initiativ"
]

ROLE_KWS = ["praktische tätigkeit", "pt1", "pt 1", "pt i", "pia", "psycholog", "psychotherapeut"]
TITLE_SIGNALS = ["m/w/d", "w/m/d", "d/m/w", "m/w/x", "in ausbildung", "pt1", "pt 1", "pt i", "praktische tätigkeit", "vollzeit", "teilzeit", "unbefristet", "befristet"]

def u(domain, path=""):
    d = domain.replace("https:", "").replace("http:", "").strip("/")
    p = path.strip("/").replace("/", S)
    return PROTO + d + (S + p if p else "")

def send_tg(text):
    requests.post(u("api.telegram.org", f"bot{TOKEN}/sendMessage"), data={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})
    time.sleep(0.4)

def is_real_job(title, link=""):
    t_low = title.lower()
    l_low = link.lower()
    c = t_low + " " + l_low

    if any(b in c for b in BAD_WORDS):
        return False
    if re.search(r'\bpia\b', t_low) and not any(ok in t_low for ok in ["ausbildung", "praktisch", "pt1", "pt 1", "m/w/d", "w/m/d"]):
        return False
    if l_low.endswith("/stellenangebote") or l_low.endswith("/stellenangebote/") or l_low.endswith("/jobs") or l_low.endswith("/jobs/"):
        return False

    return any(rk in t_low for rk in ROLE_KWS) and any(sig in t_low for sig in TITLE_SIGNALS)

def run():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()
    hits = 0
    checked = 0

    if os.path.exists("clinics.txt"):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
            page = context.new_page()

            for line in open("clinics.txt", encoding="utf-8"):
                parts = line.strip().split("|")
                if len(parts) < 2: continue
                name, domain, path = parts[0], parts[1], parts[2] if len(parts) > 2 else ""
                base_url = u(domain, path)
                try:
                    page.goto(base_url, timeout=15000, wait_until="domcontentloaded")
                    page.wait_for_timeout(3000)
                    checked += 1

                    # Liest alle Links inkl. verschachtelter Überschriften aus
                    items = page.eval_on_selector_all(
                        "a",
                        "els => els.map(e => ({href: e.href, text: e.innerText || e.getAttribute('title') || e.getAttribute('aria-label') || ''}))"
                    )
                    for item in items:
                        ct = re.sub(r'\s+', ' ', item.get("text", "")).strip()
                        fl = item.get("href", "")
                        if 10 <= len(ct) <= 220 and fl.startswith("http"):
                            uid = fl + "|" + ct[:40]
                            if is_real_job(ct, fl) and uid not in seen:
                                seen.add(uid); hits += 1
                                send_tg(f"🏥 <b>{name}:</b>\n\n<b>{ct}</b>\n🔗 <a href='{fl}'>Direkt zur Stellenanzeige</a>")
                except Exception as e:
                    print(f"Skip {name}: {e}")
                    continue
            browser.close()

    if hits > 0:
        json.dump(list(seen), open(SEEN_FILE, "w"))
    else:
        send_tg(f"ℹ️ Suchlauf fertig: {checked} Klinikseiten geprüft, 0 neue passende Stellen.")

run()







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
    t_low, l_low = title.lower(), link.lower()
    c = t_low + " " + l_low
    if any(b in c for b in BAD_WORDS): return False
    if re.search(r'\bpia\b', t_low) and not any(ok in t_low for ok in ["ausbildung", "praktisch", "pt1", "pt 1", "m/w/d", "w/m/d"]): return False
    if l_low.endswith("/stellenangebote") or l_low.endswith("/stellenangebote/") or l_low.endswith("/jobs") or l_low.endswith("/jobs/"): return False
    return any(rk in t_low for rk in ROLE_KWS) and any(sig in t_low for sig in TITLE_SIGNALS)

def interact_with_page(page):
    # 1. Cookie-Banner wegklicken
    for label in ["Alle akzeptieren", "Akzeptieren", "Zustimmen", "Einverstanden", "Accept all", "Alle auswählen"]:
        try:
            btn = page.locator(f"button:has-text('{label}'), a:has-text('{label}')").first
            if btn.is_visible(timeout=300):
                btn.click()
                page.wait_for_timeout(800)
                break
        except Exception:
            pass

    # 2. Falls ein leeres Suchfeld existiert, gezielt nach "Psycholog" suchen
    try:
        search_input = page.locator("input[type='search'], input[placeholder*='Such' i], input[placeholder*='Job' i], input[placeholder*='Stelle' i], input[name*='q' i], input[name*='search' i]").first
        if search_input.is_visible(timeout=400) and not search_input.input_value():
            search_input.fill("Psycholog")
            search_input.press("Enter")
            page.wait_for_timeout(1500)
    except Exception:
        pass

    # 3. Runterscrollen & "Mehr anzeigen"-Buttons klicken
    for _ in range(2):
        try:
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(800)
            more_btn = page.locator("button:has-text('Mehr'), button:has-text('Weitere'), a:has-text('Mehr Stellen'), a:has-text('Weitere Stellen')").first
            if more_btn.is_visible(timeout=300):
                more_btn.click()
                page.wait_for_timeout(1200)
        except Exception:
            pass

def extract_from_frame(frame, fallback_url):
    found = []
    try:
        links = frame.eval_on_selector_all("a", "els => els.map(e => ({href: e.href || '', text: e.innerText || e.getAttribute('title') || e.getAttribute('aria-label') || ''}))")
        for item in links:
            found.append((item.get("text", ""), item.get("href", "") or fallback_url))
        cards = frame.eval_on_selector_all("h2, h3, h4, [class*='job'], [class*='title'], [class*='position'], tr", "els => els.map(e => { const a = e.closest('a') || e.querySelector('a'); return {href: a ? a.href : '', text: e.innerText || ''}; })")
        for item in cards:
            found.append((item.get("text", ""), item.get("href", "") or fallback_url))
    except Exception:
        pass
    return found

def run():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()
    hits, checked = 0, 0

    if os.path.exists("clinics.txt"):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1280, "height": 1800}, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
            page = context.new_page()

            for line in open("clinics.txt", encoding="utf-8"):
                parts = line.strip().split("|")
                if len(parts) < 2: continue
                name, domain, path = parts[0], parts[1], parts[2] if len(parts) > 2 else ""
                base_url = u(domain, path)
                try:
                    page.goto(base_url, timeout=18000, wait_until="domcontentloaded")
                    page.wait_for_timeout(1500)
                    interact_with_page(page)
                    checked += 1

                    all_items = []
                    for frame in page.frames:
                        all_items.extend(extract_from_frame(frame, base_url))

                    for raw_text, fl in all_items:
                        lines = [l.strip() for l in raw_text.splitlines() if len(l.strip()) >= 8]
                        ct = re.sub(r'\s+', ' ', lines[0] if lines else raw_text).strip()
                        if 10 <= len(ct) <= 200 and fl.startswith("http"):
                            uid = fl + "|" + ct[:45]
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









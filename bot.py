import os, json, re, time, requests
from playwright.sync_api import sync_playwright

TOKEN = os.environ["TELEGRAM_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()
SEEN_FILE = "seen_jobs.json"
S = chr(47)
PROTO = "https:" + S + S

BAD_WORDS = ["institutsambulanz", "ambulanz", "sprechstunde", "patienten", "behandlung", "beratung", "team", "über uns", "kontakt", "impressum", "datenschutz", "pflege", "arzt", "ärztin", "chefarzt", "oberarzt", "ergotherap", "physiotherap", "sozialarbeit", "sekretariat", "fachbereich", "abteilung", "klinik für", "zentrum für", "weiterbildung", "studium", "veranstaltung", "alle stellen", "zurück", "mehr erfahren", "weiterlesen", "übersicht", "initiativ", "cookie", "einstellungen", "suche nach", "suchbegriff", "filter", "wir suchen", "wir bieten", "ihre bewerbung", "unsere mitarbeiter", "freuen uns"]
ROLE_KWS = ["praktische tätigkeit", "pt1", "pt 1", "pt i", "pia", "psycholog", "psychotherapeut"]
TITLE_SIGNALS = ["m/w/d", "w/m/d", "d/m/w", "m/w/x", "*in", ":in", "/in", "in ausbildung", "pt1", "pt 1", "pt i", "praktische tätigkeit", "vollzeit", "teilzeit", "unbefristet", "befristet"]

def u(domain, path=""):
    d = domain.replace("https:", "").replace("http:", "").strip("/")
    p = path.strip("/").replace("/", S)
    return PROTO + d + (S + p if p else "")

def send_tg(text):
    requests.post(u("api.telegram.org", f"bot{TOKEN}/sendMessage"), data={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})
    time.sleep(0.4)

def is_real_job(line_text):
    t_low = line_text.lower()
    if line_text.endswith(".") or line_text.endswith("!") or line_text.endswith("?"): return False
    if any(b in t_low for b in BAD_WORDS): return False
    if re.search(r'\bpia\b', t_low) and not any(ok in t_low for ok in ["ausbildung", "praktisch", "pt1", "pt 1", "m/w/d", "w/m/d"]): return False
    return any(rk in t_low for rk in ROLE_KWS) and any(sig in t_low for sig in TITLE_SIGNALS)

def run():
    seen = set(json.load(open(SEEN_FILE))) if os.path.exists(SEEN_FILE) else set()
    hits = 0

    if os.path.exists("clinics.txt"):
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1280, "height": 2000},
                ignore_https_errors=True,
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            )

            for line in open("clinics.txt", encoding="utf-8"):
                parts = line.strip().split("|")
                if len(parts) < 2: continue
                name, domain, path = parts[0], parts[1], parts[2] if len(parts) > 2 else ""
                base_url = u(domain, path)
                # Eigener sauberer Tab pro Klinik (verhindert Weiterleitungs-Staus!)
                page = context.new_page()
                try:
                    page.goto(base_url, timeout=18000, wait_until="domcontentloaded")
                    page.wait_for_timeout(2000)

                    # 1. Cookie-Banner wegklicken
                    for label in ["Alle akzeptieren", "Akzeptieren", "Zustimmen", "Accept all"]:
                        try:
                            btn = page.locator(f"button:has-text('{label}'), a:has-text('{label}')").first
                            if btn.is_visible(timeout=300): btn.click(); page.wait_for_timeout(800); break
                        except Exception: pass

                    # 2. Falls ein Filter "Psychologen" oder "Therapeuten" existiert (wie bei GLG!), anklicken
                    for filter_lbl in ["Psychologen", "Psychologie", "Therapeuten"]:
                        try:
                            flt = page.locator(f"label:has-text('{filter_lbl}'), option:has-text('{filter_lbl}'), button:has-text('{filter_lbl}'), li:has-text('{filter_lbl}')").first
                            if flt.is_visible(timeout=300):
                                flt.click()
                                page.wait_for_timeout(1200)
                                break
                        except Exception: pass

                    # 3. Runterscrollen & "Weitere Stellen" klicken
                    for _ in range(2):
                        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        page.wait_for_timeout(700)
                        try:
                            more = page.locator("button:has-text('Weitere'), button:has-text('Mehr'), a:has-text('Weitere Stellen')").first
                            if more.is_visible(timeout=300): more.click(); page.wait_for_timeout(1000)
                        except Exception: pass

                    for frame in page.frames:
                        try:
                            link_map = {item["text"].lower(): item["href"] for item in frame.eval_on_selector_all("a", "els => els.map(e => ({href: e.href || '', text: (e.innerText || '').trim()}))") if item["href"].startswith("http") and len(item["text"]) > 5}
                            body_text = frame.evaluate("() => document.body ? document.body.innerText : ''")
                            for raw_line in body_text.splitlines():
                                clean_line = re.sub(r'\s+', ' ', raw_line).strip()
                                if 10 <= len(clean_line) <= 150 and is_real_job(clean_line):
                                    matched_url = next((h for t, h in link_map.items() if clean_line.lower() in t or t in clean_line.lower()), base_url)
                                    uid = f"{name}|{clean_line.lower()}"
                                    if uid not in seen:
                                        seen.add(uid); hits += 1
                                        send_tg(f"🏥 <b>{name}:</b>\n\n<b>{clean_line}</b>\n🔗 <a href='{matched_url}'>Zur Stellenanzeige / Jobbörse</a>")
                        except Exception: continue
                except Exception as e:
                    print(f"Skip {name}: {e}")
                finally:
                    page.close()
            browser.close()

    if hits > 0:
        json.dump(list(seen), open(SEEN_FILE, "w"))

run()






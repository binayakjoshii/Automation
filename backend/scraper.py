"""Data sources. Add one: write fn(keyword, location, urls) -> list of URLs and register it in SOURCES."""
import ipaddress, os, re, socket, time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup

UA = os.getenv("SCRAPER_USER_AGENT", "LogisticsPrototypeBot/0.1")
DELAY = float(os.getenv("SCRAPER_DELAY_SECONDS", "3"))
PLACES = {"Guwahati":"Assam","Silchar":"Assam","Dibrugarh":"Assam","Jorhat":"Assam","Tinsukia":"Assam",
  "Tezpur":"Assam","Shillong":"Meghalaya","Imphal":"Manipur","Dimapur":"Nagaland","Kohima":"Nagaland",
  "Agartala":"Tripura","Aizawl":"Mizoram","Itanagar":"Arunachal Pradesh","Gangtok":"Sikkim"}
_last: dict[str, float] = {}
_robots: dict[str, RobotFileParser] = {}

def manual_urls(keyword, location, urls): return urls

def brave_search(keyword, location, urls):
    key = os.getenv("BRAVE_API_KEY")
    if not key: raise ValueError("Set BRAVE_API_KEY to use search, or paste website URLs instead.")
    r = requests.get("https://api.search.brave.com/res/v1/web/search", timeout=15,
                     params={"q": f"{keyword} {location}", "count": 10}, headers={"X-Subscription-Token": key})
    r.raise_for_status()
    return [x["url"] for x in r.json().get("web", {}).get("results", [])]

SOURCES = {"urls": manual_urls, "search": brave_search}

def check_public(url):
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname: raise ValueError("Only http(s) URLs are allowed")
    for info in socket.getaddrinfo(p.hostname, None):
        if not ipaddress.ip_address(info[4][0]).is_global: raise ValueError("Private network address blocked")

def get(url):
    check_public(url)
    host = urlparse(url).netloc
    time.sleep(max(0, DELAY - (time.time() - _last.get(host, 0))))
    r = requests.get(url, headers={"User-Agent": UA}, timeout=15, allow_redirects=False)
    _last[host] = time.time()
    return r

def allowed(url):
    root = "{0.scheme}://{0.netloc}".format(urlparse(url))
    if root not in _robots:
        rp = RobotFileParser()
        r = get(root + "/robots.txt")
        if r.status_code == 200: rp.parse(r.text.splitlines())
        elif r.status_code in (404, 410): rp.parse([])
        else: rp.disallow_all = True  # unclear answer: do not crawl
        _robots[root] = rp
    return _robots[root].can_fetch(UA, url)

def fetch(url):
    for _ in range(4):
        check_public(url)
        if not allowed(url): raise ValueError("Blocked by robots.txt")
        r = get(url)
        if r.is_redirect:
            url = urljoin(url, r.headers["location"]); continue
        r.raise_for_status()
        if re.search(r"captcha|cf-challenge", r.text, re.I) and len(r.text) < 20000:
            raise ValueError("CAPTCHA or bot check found; skipped")
        html = r.text
        if len(BeautifulSoup(html, "html.parser").get_text(strip=True)) < 200 and os.getenv("USE_PLAYWRIGHT") == "1":
            html = render(url)
        return url, html
    raise ValueError("Too many redirects")

def render(url):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(user_agent=UA)
        # Keep to the robots-checked host
        host = urlparse(url).netloc
        page.route("**/*", lambda route: route.continue_() if urlparse(route.request.url).netloc == host else route.abort())
        page.goto(url, timeout=20000)
        html = page.content()
        browser.close()
    return html

def extract(url, html, category, location):
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    links = [a.get("href", "") for a in soup.find_all("a")]
    tel = next((h[4:] for h in links if h.startswith("tel:")), "")
    found = re.search(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)", text)
    mail = next((h[7:].split("?")[0] for h in links if h.startswith("mailto:")), "")
    og = soup.find("meta", property="og:site_name")
    title = soup.title.get_text() if soup.title else ""
    company = (og.get("content") if og else "") or re.split(r"[|–-]", title)[0]
    # City must appear on the page; the search location is never assumed
    city = next((c for c in sorted(PLACES, key=lambda c: c.lower() not in location.lower())
                 if re.search(rf"\b{c}\b", text, re.I)), "")
    kinds = (["Container Truck","Trailer","Heavy Vehicle","Truck"] if category == "truck"
             else ["Rail Freight","Container Transportation","Cargo Handling","Freight Forwarding"])
    kind = next((k for k in kinds if k.lower() in text.lower()), "")
    return {"company": company.strip()[:200], "category": category, "phone": tel or (found.group() if found else ""),
            "email": mail, "city": city, "state": PLACES.get(city, ""), "website": "{0.scheme}://{0.netloc}".format(urlparse(url)),
            "source_url": url, "vehicle_type" if category == "truck" else "service_type": kind}

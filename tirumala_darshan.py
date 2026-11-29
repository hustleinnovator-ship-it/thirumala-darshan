"""
Scrape TTD's daily darshan posts from news.tirumala.org into darshan.csv.

Each post gives the day's pilgrims and, depending on the year, tonsures, hundi
collection, laddus sold, Annaprasadam meals, Aswini hospital patients, and the
next morning's waiting compartments and approximate Sarvadarshanam wait.

By default only new days are fetched: it stops once it reaches pages it already
has. If darshan.csv is missing the newer columns, the whole history (back to
July 2020, ~240 pages) is read once.

    python tirumala_darshan.py            # add new days
    python tirumala_darshan.py --full     # re-read the whole history
"""
import argparse, csv, datetime as dt, os, re, time
import requests
from bs4 import BeautifulSoup

BASE = "https://news.tirumala.org/category/darshan/"
HEADERS = {"User-Agent": "Mozilla/5.0 (personal research script)"}
METRICS = ["tonsures", "hundi_cr", "laddu_lakh", "annaprasadam_lakh",
           "aswini_patients", "compartments_next_day", "wait_hours_next_day"]
FIELDS = ["date", "pilgrims", "weekday", "month", "year"] + METRICS
WD = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
EARLIEST = "2020-07-01"   # older posts give no year and often count only 3am-6pm
MAX_PLAUSIBLE = 150000    # drops typos such as 874,346
EST_PAGES = 240           # pages back to July 2020, for progress messages

TITLE_RE = re.compile(r"darshan\s+on\s*:?\s*(\d{1,2})[.\-/](\d{1,2})[.\-/](\d{2,4})\D*?([\d,]{4,})", re.I)


def _num(s):
    try:
        return float(s.replace(",", "").rstrip("."))
    except (AttributeError, ValueError):
        return None


def parse_title(title):
    """'Total pilgrims who had darshan on 25.11.2026: 74,873' -> (date(2026,11,25), 74873)."""
    m = TITLE_RE.search(title)
    if not m:
        return None
    d, mo, y, count = m.groups()
    y = int(y) + 2000 if len(y) == 2 else int(y)
    try:
        date = dt.date(y, int(mo), int(d))
    except ValueError:
        return None
    p = int(count.replace(",", ""))
    if not 0 < p < MAX_PLAUSIBLE or date.isoformat() < EARLIEST:
        return None
    return date, p


def parse_body(text):
    """Pull the other daily figures out of a post's text. Missing ones are None."""
    t = re.sub(r"\s+", " ", text)
    out = dict.fromkeys(METRICS)

    # Tonsures: "Tonsures : 22,810"; in 2020 "Tonsures Male : 2157 Female : 95 Total : 2252"
    m = re.search(r"Tonsures\s*Male.*?Total\s*[:\-.…–]*\s*(\d[\d,]*)", t, re.I) or \
        re.search(r"Tonsures\s*[:\-.…–]*\s*(\d[\d,]*)", t, re.I)
    if m:
        out["tonsures"] = _num(m.group(1))

    # Hundi: "Hundi kanukalu : 3.38 CR", "Hundi kanukalu – Rs.4.46 Cr", "Parakamani – Rs.52 Lacs"
    m = re.search(r"(?:Hundi|Parakamani)[^\d]{0,40}?(\d[\d.,]*)\s*(cr|crore|l|lac|lakh|akh)", t, re.I)
    if m:
        v = _num(m.group(1))
        if v is not None:
            out["hundi_cr"] = v if m.group(2).lower().startswith("cr") else round(v / 100, 3)

    m = re.search(r"Laddu[^\d]{0,30}?(\d[\d.,]*)\s*(?:Lac|Lakh|L\b)", t, re.I)
    if m:
        out["laddu_lakh"] = _num(m.group(1))
    m = re.search(r"Annaprasad\w*[^\d]{0,30}?(\d[\d.,]*)\s*(?:Lac|Lakh|L\b)", t, re.I)
    if m:
        out["annaprasadam_lakh"] = _num(m.group(1))
    m = re.search(r"(?:Aswini|Medical treatment)[^\d]{0,30}?(\d[\d,]*)", t, re.I)
    if m:
        out["aswini_patients"] = _num(m.group(1))

    # Next-morning situation: "Waiting Compartments..12", "Approx. Darsan Time ... 12 – 15 H"
    m = re.search(r"Compartments[\s.…:\-]*(\d{1,2})(?!\d)", t, re.I)
    if m:
        out["compartments_next_day"] = _num(m.group(1))
    m = re.search(r"(?:Sarva\s*darshan\w*|Dar?s?h?an\s*Time)[^\d]{0,80}?(\d{1,2})(?:\s*(?:-|–|to)\s*(\d{1,2}))?\s*(?:H|hr|hour)", t, re.I)
    if m:
        out["wait_hours_next_day"] = _num(m.group(2) or m.group(1))

    # sanity limits against typos
    limits = {"tonsures": 100000, "hundi_cr": 20, "laddu_lakh": 20, "annaprasadam_lakh": 10,
              "aswini_patients": 20000, "compartments_next_day": 40, "wait_hours_next_day": 72}
    for k, lim in limits.items():
        if out[k] is not None and not 0 <= out[k] <= lim:
            out[k] = None
    return out


def load(path):
    """Returns (rows by date, whether the file has the newer metric columns)."""
    rows, has_metrics = {}, False
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            has_metrics = all(m in (reader.fieldnames or []) for m in METRICS)
            for r in reader:
                rows[r["date"]] = {"pilgrims": int(float(r["pilgrims"])),
                                   **{m: _num(r.get(m) or "") for m in METRICS}}
    return rows, has_metrics


def save(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for k in sorted(rows):
            d = dt.date.fromisoformat(k)
            r = rows[k]
            w.writerow([k, r["pilgrims"], WD[d.weekday()], k[:7], d.year] +
                       ["" if r.get(m) is None else (int(r[m]) if float(r[m]).is_integer() else r[m]) for m in METRICS])
    os.replace(tmp, path)


def fetch_page(n, session):
    """List of (date, pilgrims, metrics) on listing page n, or None past the last page."""
    url = BASE if n == 1 else f"{BASE}page/{n}/"
    for attempt in range(3):
        try:
            r = session.get(url, headers=HEADERS, timeout=30)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            out = []
            for a in soup.find_all("article") or soup.select(".post"):
                h = a.find(["h1", "h2", "h3"])
                parsed = parse_title(h.get_text(" ", strip=True) if h else "")
                if parsed:
                    out.append((*parsed, parse_body(a.get_text(" "))))
            return out
        except requests.RequestException:
            time.sleep(3)
    raise RuntimeError(f"Could not load {url} - check your internet connection")


def update(path="darshan.csv", full=False, delay=0.5, log=print):
    """Add new days to the CSV. Returns (days added, whether the whole history was read)."""
    rows, has_metrics = load(path)
    if not has_metrics:
        full = True
    before = len(rows)
    if full:
        log(f"Reading the whole history once (about {EST_PAGES} pages, a few minutes)...")
    session = requests.Session()
    n, known_pages, empty_run = 1, 0, 0
    while True:
        items = fetch_page(n, session)
        if items is None:
            break
        new = 0
        for date, p, metrics in items:
            k = date.isoformat()
            if k not in rows:
                new += 1
            rows[k] = {"pilgrims": p, **metrics}
        if full:
            log(f"Reading page {n} of about {EST_PAGES}...")
        else:
            log(f"Checking page {n}: {new} new day{'s' if new != 1 else ''}")
        known_pages = known_pages + 1 if (items and new == 0) else 0
        if not full and known_pages >= 2:
            break
        empty_run = empty_run + 1 if not items else 0
        if empty_run >= 5 or n > 800:
            break
        n += 1
        time.sleep(delay)
    save(path, rows)
    return len(rows) - before, full


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="darshan.csv")
    ap.add_argument("--full", action="store_true", help="re-read the whole history")
    a = ap.parse_args()
    added, _ = update(a.csv, a.full)
    print(f"Done: {added} new days")

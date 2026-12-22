"""Generate crawlable league pages, the leagues index, the sitemap and the footer links on the home page.
Run after build_fixtures.py. Reads docs/data/fixtures.json and config/leagues.json."""
import json, re, html
from datetime import datetime, timezone, date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SITE = "https://localkickoff.co.uk/"   # change when the real domain is set
NAME = "Local Kick Off"
CONTACT_EMAIL = ""   # add a contact address here and it appears on the privacy page
e = html.escape

leagues = json.loads((ROOT / "config" / "leagues.json").read_text())
data = json.loads((DOCS / "data" / "fixtures.json").read_text())
today = date.today().isoformat()
matches = [m for m in data["matches"] if m["status"] != "postponed" and m["date"] >= today]

# each club's next match; a match is listed if it is next for at least one of its clubs
nxt = {}
for m in sorted(matches, key=lambda m: (m["date"], m["time"] or "99:99")):
    for club in (m["home"], m["away"]):
        nxt.setdefault((m["gender"], club), id(m))  # across league and cup
by_id = {id(m): m for m in matches}


def fmt_date(d):
    return datetime.strptime(d, "%Y-%m-%d").strftime("%A %-d %B %Y")


def fmt_ko(t):
    """15:00 -> 3pm, 19:45 -> 7.45pm, the same style as the map page."""
    if not t:
        return "KO TBC"
    h, m = t.split(":")[:2]
    return f"{int(h) % 12 or 12}{'' if m == '00' else '.' + m}{'pm' if int(h) >= 12 else 'am'}"


CSS = """:root{--bg:#fff;--ink:#101512;--muted:#59635d;--line:#dfe3df;--accent:#0a7a3d;--accent-ink:#fff;--display:"Bebas Neue","Arial Narrow",Impact,sans-serif}
@media(prefers-color-scheme:dark){:root{--bg:#0f1411;--ink:#f0f3f0;--muted:#a3ada6;--line:#2a342d;--accent:#3fc07a;--accent-ink:#07130b}}
*{box-sizing:border-box;border-radius:0}body{margin:0;font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--ink)}
.bar{background:#0d1a12;padding:22px 24px 18px}.bar a{color:#fff;text-decoration:none;font:400 2.2rem/1 var(--display);letter-spacing:.04em}
main,footer{max-width:820px;padding-left:24px;padding-right:24px}main{padding-top:40px;padding-bottom:64px}
h1{font:400 2.8rem/1 var(--display);letter-spacing:.03em;margin:0 0 12px}h2{font:400 1.625rem/1 var(--display);letter-spacing:.03em;margin:44px 0 0;padding-bottom:10px}
p{max-width:68ch}h2+p{margin-top:0}p.lead{color:var(--muted);margin:0 0 24px}a{color:var(--ink);text-underline-offset:3px}
.cta{display:inline-block;background:var(--accent);color:var(--accent-ink);font-weight:700;padding:14px 24px;text-decoration:none}
ul{list-style:none;margin:0;padding:0}ul.day{border-top:2px solid var(--ink)}
li.m{display:grid;grid-template-columns:72px minmax(0,1fr);gap:14px;padding:16px 0 18px;border-bottom:1px solid var(--line)}
.ko{font:400 1.25rem/1.2 var(--display);letter-spacing:.03em}.t{font-weight:700}.s a{display:inline-block;padding:6px 0;font-size:.875rem;color:var(--muted)}
.cols{columns:2 260px;column-gap:40px}.cols li{break-inside:avoid}.cols a{display:inline-block;padding:7px 0}
a:focus-visible{outline:3px solid var(--accent);outline-offset:2px}footer{padding-top:24px;padding-bottom:40px;color:var(--muted);font-size:.875rem}footer a{color:inherit}"""
ADS = '''<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-6057981338040118"
     crossorigin="anonymous"></script>'''
CF = '''<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "18cfdcfc359e45f99a6db6b899d9d852"}'></script><!-- End Cloudflare Web Analytics -->'''
FONT = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bebas+Neue&display=swap">'


def page(title, desc, path, body, ld=None):
    url = SITE + path
    ldj = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{NAME}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:locale" content="en_GB">
<meta name="theme-color" content="#0d1a12">{FONT}{ADS}{CF}<style>{CSS}</style>{ldj}</head><body>
<div class="bar"><a href="{SITE}">Local Kick Off</a></div>
<main>{body}</main>
<footer><a href="{SITE}leagues/">All leagues</a> · <a href="{SITE}privacy.html">Privacy</a> · Dates and kick-off times can change, so check with the club before travelling.</footer>
</body></html>
"""


def section(lg):
    """Heading a league sits under in the league lists."""
    if lg.get("cup"):
        return "Cups"
    if lg["gender"] == "women":
        return "Women's leagues"
    return lg["level"] if lg["level"].startswith("Step") else "Premier League and EFL"


urls, groups = [""], {}
for lg in leagues:
    ms = [m for m in by_id.values() if m["league"] == lg["name"] and m["gender"] == lg["gender"]
          and (nxt[(m["gender"], m["home"])] == id(m) or nxt[(m["gender"], m["away"])] == id(m))]
    ms.sort(key=lambda m: (m["date"], m["time"] or "99:99", m["home"]))
    pretty = lg["name"] + (" (women's)" if lg["gender"] == "women" and "women" not in lg["name"].lower() else "")
    groups.setdefault(section(lg), []).append((lg, pretty, len(ms)))
    parts, last = [], None
    for m in ms:
        if m["date"] != last:
            if last is not None:
                parts.append("</ul>")
            parts.append(f"<h2>{fmt_date(m['date'])}</h2><ul class=\"day\">")
            last = m["date"]
        site = f'<div class="s"><a href="{e(m["home_site"])}" rel="noopener">{e(m["home"])} website</a></div>' if m.get("home_site", "").startswith("http") else ""
        where = ", ".join(x for x in (m.get("ground"), m.get("town"), (m.get("postcode") or "").replace(" ", "\u00a0")) if x)
        parts.append(f'<li class="m"><div class="ko">{fmt_ko(m["time"])}</div><div><div class="t">{e(m["home"])} v {e(m["away"])}</div>'
                     f'{f"<div>{e(where)}</div>" if where else ""}{site}</div></li>')
    if ms:
        parts.append("</ul>")
    listing = "".join(parts) or "<p>No upcoming fixtures are listed right now. Check back soon.</p>"
    body = (f"<h1>{e(pretty)} fixtures</h1><p class=\"lead\">The next {'cup ties' if lg.get('cup') else 'match for each club'} in the {e(pretty)}, "
            f"with kick-off times and ground addresses. Updated daily.</p>"
            f'<a class="cta" href="{SITE}">See these on the map</a>{listing}'
            f'<p><a href="{SITE}leagues/">Other leagues</a></p>')
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": f"{pretty} fixtures",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {
              "@type": "SportsEvent", "name": f"{m['home']} v {m['away']}",
              "startDate": m["date"] + (f"T{m['time']}" if m["time"] else ""),
              "location": {"@type": "Place", "name": m.get("ground") or m["home"],
                           "address": ", ".join(x for x in (m.get("town"), m.get("postcode")) if x) or "England"},
              "homeTeam": {"@type": "SportsTeam", "name": m["home"]}, "awayTeam": {"@type": "SportsTeam", "name": m["away"]}}}
              for i, m in enumerate(ms[:25])]}
    out = DOCS / "leagues" / f"{lg['id']}.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(page(f"{pretty} fixtures – next matches, kick-off times | {NAME}",
                        f"Next {pretty} fixtures with kick-off times, dates and ground addresses. Find your nearest match on the map.",
                        f"leagues/{lg['id']}.html", body, ld), encoding="utf-8")
    urls.append(f"leagues/{lg['id']}.html")

idx = "<h1>Football fixtures by league</h1><p class=\"lead\">Pick a league to see the next match for every club, from the Premier League to Step 6 and the women's game.</p>"
for level, items in groups.items():
    idx += f"<h2>{e(level)}</h2><ul class=\"cols\">" + "".join(
        f'<li><a href="{SITE}leagues/{lg["id"]}.html">{e(p)}</a></li>' for lg, p, n in items) + "</ul>"
(DOCS / "leagues" / "index.html").write_text(page(f"Football fixtures by league – Premier League to non-league | {NAME}",
    "Fixtures for every league from the Premier League to Step 6 of non-league football, plus the women's game.", "leagues/", idx), encoding="utf-8")
urls.insert(1, "leagues/")

# privacy policy page
contact = (f'<p>Questions about this policy: <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.</p>' if CONTACT_EMAIL else "")
priv_body = f"""<h1>Privacy policy</h1><p class="lead">Last updated {datetime.strptime(today, "%Y-%m-%d").strftime("%-d %B %Y")}.</p>
<h2>The short version</h2>
<p>{NAME} shows upcoming football matches on a map. You don't need an account, and we don't ask for your name or email. We don't store personal information about you ourselves. A few services we use do collect some data, explained below.</p>
<h2>Your location and postcode</h2>
<p>If you tap "Use my location", your browser asks for permission and works out where you are on your device. That location is used in your browser to find nearby matches and isn't sent to us or saved. If you type a postcode, it is sent to the free postcodes.io service so it can be turned into a map position. Place names are looked up the same way.</p>
<h2>Visit statistics</h2>
<p>We use Cloudflare Web Analytics to count visits and see which pages are popular. It doesn't use cookies and doesn't track you across other websites. <a href="https://www.cloudflare.com/privacypolicy/" rel="noopener">Cloudflare's privacy policy</a>.</p>
<h2>Advertising and cookies</h2>
<p>We use Google AdSense to show adverts, which helps pay for the site. Google and its partners may use cookies or similar technologies to show and measure ads, and to personalise them if you agree. Where the law requires it, you are asked for your choice in a message from Google when you first visit, and you can change it later through the same message. See <a href="https://policies.google.com/technologies/partner-sites" rel="noopener">how Google uses information from sites that use its services</a> and <a href="https://adssettings.google.com" rel="noopener">your Google ad settings</a>. You can also block cookies in your browser settings.</p>
<h2>Other services that see your IP address</h2>
<p>To load the page, your browser fetches things from other providers, which receive your IP address and browser details as part of any web request: GitHub Pages (hosting), OpenStreetMap (map tiles), Cloudflare (map software), and Google Fonts (typefaces). Each has its own privacy policy.</p>
<h2>Links to other sites</h2>
<p>Match listings link to club websites, and the map offers directions in Google Maps. Those sites have their own privacy policies and we don't control them.</p>
<h2>Where the match information comes from</h2>
<p>Fixtures, dates and kick-off times are collected from public sources and can change. Always check with the club before travelling. The data describes clubs and matches, not people.</p>
<h2>Your rights</h2>
<p>Under UK data protection law you can ask what personal data an organisation holds about you, and ask for it to be corrected or deleted. Since we don't hold personal data ourselves, requests about advertising data are best made to Google through the links above. If you're unhappy with how your data is handled, you can complain to the <a href="https://ico.org.uk" rel="noopener">Information Commissioner's Office</a>.</p>
<h2>Changes</h2>
<p>If this policy changes, the date at the top will change too.</p>{contact}"""
(DOCS / "privacy.html").write_text(page(f"Privacy policy | {NAME}", "How Local Kick Off handles your data, cookies and advertising.", "privacy.html", priv_body), encoding="utf-8")
urls.append("privacy.html")

(DOCS / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    "".join(f"  <url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq></url>\n" for u in urls) + "</urlset>\n")

# footer links on the home page (crawlable)
links = "".join(f"<div><dt>{e(level)}</dt><dd>" + " ".join(f'<a href="leagues/{lg["id"]}.html">{e(p)}</a>' for lg, p, n in items) + "</dd></div>"
                for level, items in groups.items())
ix = DOCS / "index.html"
s = ix.read_text(encoding="utf-8")
block = f'<!--LEAGUES--><nav class="leaguelinks"><h2>Fixtures by league</h2><dl>{links}</dl></nav><!--/LEAGUES-->'
s = re.sub(r"<!--LEAGUES-->.*?<!--/LEAGUES-->", lambda _: block, s, flags=re.S)
ix.write_text(s, encoding="utf-8")
print(f"{len(urls)} pages written")

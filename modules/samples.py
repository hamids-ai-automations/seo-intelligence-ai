"""Bundled sample sites so every feature is demonstrable offline.

These pages are hand-written fixtures, not captured from the web. They are named
with the reserved ``.example`` TLD and are always surfaced with a "sample" badge
so nobody mistakes them for real client data. The weak/strong pair exists to make
the scoring model legible: the same checks run on both, the scores diverge.
"""

from __future__ import annotations

from typing import TypedDict


class SampleSite(TypedDict):
    key: str
    label: str
    url: str
    description: str
    html: str
    robots_txt: str
    sitemap_xml: str


_WEAK_HTML = """<!DOCTYPE html>
<html>
<head>
  <title>Nova Store | Buy premium coffee beans online, espresso machines, grinders,
  filters, subscriptions and accessories for home baristas everywhere</title>
  <meta name="robots" content="index, follow">
  <script src="https://cdn.example-analytics.test/tracker.js"></script>
  <link rel="stylesheet" href="/static/styles.css">
</head>
<body>
  <div class="nav"><a href="/">Home</a> <a href="/shop">Shop</a> <a href="/about">About</a></div>
  <h1>Premium coffee beans</h1>
  <h1>Nova Store</h1>
  <img src="/img/hero.jpg">
  <img src="/img/beans-1.jpg" alt="">
  <img src="/img/beans-2.jpg">
  <p>Coffee is a drink made from roasted beans. We sell coffee. Our coffee is good. Buy our
  coffee today. Coffee lovers enjoy coffee. We have coffee for every budget and every taste,
  and our coffee is shipped quickly to your door with coffee-friendly packaging.</p>
  <p>Espresso machines are also available. Espresso is coffee made under pressure. Our
  espresso machines make espresso. Choose an espresso machine and enjoy espresso at home.</p>
  <p>Grinders matter for coffee. A good grinder makes better coffee. We stock grinders.
  Read more <a href="/blog/grinders">here</a>. For shipping details <a href="/shipping">click here</a>.
  For returns <a href="/returns">click here</a>. For contact <a href="/contact">click here</a>.</p>
  <form action="/subscribe" method="post">
    <input type="text" name="email">
    <input type="text" name="name">
    <button type="submit">Subscribe</button>
  </form>
  <iframe src="https://player.example-embed.test/v/123"></iframe>
  <img src="/img/footer-badge.png">
  <div class="footer">Nova Store. All rights reserved.</div>
</body>
</html>
"""

_STRONG_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>CloudDesk Help Desk Software for Small Support Teams</title>
  <meta name="description" content="CloudDesk is help desk software for small support teams: shared inbox,
  SLA timers, canned replies and reporting. Start a 14-day trial, no card required.">
  <link rel="canonical" href="https://clouddesk.example/help-desk-software/">
  <meta property="og:title" content="CloudDesk Help Desk Software for Small Support Teams">
  <meta property="og:description" content="Shared inbox, SLA timers and reporting for small support teams.">
  <script type="application/ld+json">
  {"@context":"https://schema.org","@type":"SoftwareApplication","name":"CloudDesk",
   "applicationCategory":"BusinessApplication","operatingSystem":"Web"}
  </script>
</head>
<body>
  <header><nav aria-label="Main"><a href="/">CloudDesk</a> <a href="/pricing">Pricing</a>
    <a href="/docs">Documentation</a></nav></header>
  <main>
    <h1>Help desk software for small support teams</h1>
    <p>CloudDesk is help desk software built for support teams of two to fifteen people. It
    combines a shared inbox, SLA timers, canned replies and reporting in one workspace, so a
    small team can answer customer email without buying an enterprise platform. Teams switch
    to CloudDesk to stop forwarding messages between personal inboxes and to see, in one place,
    which conversations are about to breach an SLA.</p>
    <h2>What the shared inbox does</h2>
    <p>Every incoming message lands in one queue that the whole team can see. Assignment rules
    route by tag, keyword or customer domain, and collisions are prevented by a soft lock while
    someone is typing. Conversations keep their full history, including internal notes, so a
    colleague can pick up a thread mid-conversation without asking for context.</p>
    <h2>How SLA timers work</h2>
    <p>Each priority level carries a first-response and a resolution target. Timers pause outside
    business hours and resume automatically, and a conversation that is close to breaching is
    highlighted in the queue. Weekly reports show the percentage of conversations answered within
    target, broken down by priority and by teammate, which is usually the first metric a support
    lead needs when deciding whether to hire.</p>
    <h2>Reporting without a data team</h2>
    <p>The reporting view answers four questions: how many conversations arrived, how quickly the
    team replied, how many issues were resolved on first contact, and where customers get stuck.
    Reports export to CSV, and the same numbers are available through a read-only API for teams
    that already keep a data warehouse.</p>
    <h2>Pricing and migration</h2>
    <p>Pricing is per support seat with unlimited end customers. Migration takes about an hour:
    import mailboxes over IMAP, map old tags to new rules, then run both systems in parallel for a
    week. Documentation covers the migration checklist, and the trial includes a guided setup
    call for teams moving from a shared Gmail inbox.</p>
    <h2>Frequently asked questions</h2>
    <h3>Does CloudDesk replace our email provider?</h3>
    <p>No. CloudDesk connects to the mailbox you already use and adds routing, timers and
    reporting on top of it.</p>
    <h3>Can we export our data?</h3>
    <p>Yes, conversations and attachments export as CSV and JSON at any time.</p>
  </main>
  <footer><a href="/security">Security</a> <a href="/privacy">Privacy</a></footer>
</body>
</html>
"""

_MEDIUM_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Two Weeks in Lisbon: A Practical Travel Guide</title>
  <meta name="description" content="A two-week Lisbon itinerary with neighbourhoods, transport
  passes, day trips and what to book ahead.">
  <link rel="canonical" href="https://atlas-travel.example/lisbon-two-weeks/">
</head>
<body>
  <h1>Two weeks in Lisbon: a practical guide</h1>
  <h2>Where to stay</h2>
  <p>Lisbon rewards travellers who pick a neighbourhood and stay in it. Baixa is central and
  flat, Alfama is steep and atmospheric, and Príncipe Real is quieter with better coffee. For a
  two-week stay, split the time between a central base and one riverside week in Belém.</p>
  <h3>Transport</h3>
  <p>A rechargeable Viva Viagem card covers metro, tram and bus. Buy it at any metro station and
  top up as you go; single paper tickets cost more and cannot be reused.</p>
  <h2>What to book ahead</h2>
  <p>Book the Jerónimos Monastery, the Tile Museum workshops and any Sintra train day in advance
  during summer. Restaurants in Alfama fill up by 20:00, and the good ones do not hold tables.</p>
  <img src="/img/alfama.jpg">
  <h4>Day trips</h4>
  <p>Sintra, Cascais and Setúbal are all reachable by train. Sintra needs a full day; Cascais is a
  half day and pairs well with an evening in Estoril.</p>
  <p>For more itineraries see <a href="/guides">our guides</a>.</p>
</body>
</html>
"""

_ROBOTS_OPEN = "User-agent: *\nAllow: /\nSitemap: {sitemap}\n"
_ROBOTS_WEAK = "User-agent: *\nDisallow: /search\n"
_EMPTY_SITEMAP = ""


SAMPLE_SITES: dict[str, SampleSite] = {
    "novastore": {
        "key": "novastore",
        "label": "Nova Store (weak baseline)",
        "url": "https://novastore.example/",
        "description": "E-commerce demo page with deliberate technical and accessibility gaps.",
        "html": _WEAK_HTML,
        "robots_txt": _ROBOTS_WEAK,
        "sitemap_xml": _EMPTY_SITEMAP,
    },
    "clouddesk": {
        "key": "clouddesk",
        "label": "CloudDesk (strong baseline)",
        "url": "https://clouddesk.example/help-desk-software/",
        "description": "SaaS demo page that passes almost every check — use it to calibrate.",
        "html": _STRONG_HTML,
        "robots_txt": _ROBOTS_OPEN.format(sitemap="https://clouddesk.example/sitemap.xml"),
        "sitemap_xml": "https://clouddesk.example/sitemap.xml",
    },
    "atlas": {
        "key": "atlas",
        "label": "Atlas Travel (mid baseline)",
        "url": "https://atlas-travel.example/lisbon-two-weeks/",
        "description": "Editorial demo page: solid on-page work, weaker technical setup.",
        "html": _MEDIUM_HTML,
        "robots_txt": _ROBOTS_OPEN.format(sitemap="https://atlas-travel.example/sitemap.xml"),
        "sitemap_xml": "https://atlas-travel.example/sitemap.xml",
    },
}

SAMPLE_LABELS: dict[str, str] = {key: site["label"] for key, site in SAMPLE_SITES.items()}


def get_sample(key: str) -> SampleSite:
    """Return one bundled sample site or raise a readable error."""
    try:
        return SAMPLE_SITES[key]
    except KeyError as exc:
        available = ", ".join(sorted(SAMPLE_SITES))
        raise KeyError(f"Unknown sample '{key}'. Available: {available}") from exc


def sample_urls() -> dict[str, str]:
    return {key: site["url"] for key, site in SAMPLE_SITES.items()}

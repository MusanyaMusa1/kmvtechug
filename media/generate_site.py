#!/usr/bin/env python3
"""
King Musah Media — static site generator.

Run this any time articles.json changes (i.e. whenever a new story is added).
It regenerates:
  - index.html                (homepage: breaking ticker + hero + latest stories)
  - stories/<slug>.html       (one permanent page per story)
  - stories/index.html        (full archive of every story, filterable)
  - category/<slug>.html      (one page per category)
  - sitemap.xml
  - robots.txt

Usage:
    python3 generate_site.py
"""
import hashlib
import json
import os
import re
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(ROOT, "data", "articles.json")

# ---- CONFIG: update BASE_URL to your real published URL before going live ----
BASE_URL = "https://kmvtechug.app/media"
SITE_NAME = "King Musah Media"
CONTACT_EMAIL = "kingmusahmedia@gmail.com"

# Reader story submissions (Google Form). To change the form, change these two lines.
SUBMIT_FORM_URL = "https://forms.gle/5XstWDPwWvv6i1bb9"

# Reader comments live in Supabase. The "anon" key below is the PUBLIC key meant for websites:
# it can only call the two safe comment functions (read approved / submit for review).
SUPABASE_URL = "https://imvrrrpkjsixfdutcbbj.supabase.co"

# Newsletter. The two consent sentences are saved with every sign-up as proof of what the person
# agreed to, so they must match the "newsletter-subscribe" Edge Function word for word.
NEWSLETTER_FN_URL = SUPABASE_URL + "/functions/v1/newsletter-subscribe"
NEWSLETTER_CONSENT_TEXT = "I agree to receive the King Musah Media newsletter by email, and I understand I can unsubscribe at any time."
NEWSLETTER_MARKETING_TEXT = "I would also like to receive offers and announcements from King Musah Media."
NEWSLETTER_FREE_UNTIL = "31 December 2026"

# Channels. Put a link between the quotes to show that channel's card on the homepage; leave "" to hide it.
TELEGRAM_CHANNEL_URL = ""          # e.g. "https://t.me/yourchannel"
WHATSAPP_CHANNEL_URL = ""          # e.g. "https://whatsapp.com/channel/XXXXXXXX"
WHATSAPP_TIP_URL = "https://wa.me/256759405181?text=Hello%20King%20Musah%20Media%2C%20I%20have%20a%20news%20tip%3A%20"

# A story marked "breaking" only stays in the ticker this many days after its date.
BREAKING_MAX_AGE_DAYS = 2
# Analytics and ads load a moment AFTER the page has appeared (or at once on the first tap or scroll), so they
# never slow down the first view. Set to False to load them immediately again, as before.
DELAY_THIRD_PARTY = True
# A topic page is only created when at least this many stories share the tag (avoids thin pages).
TOPIC_MIN_STORIES = 3
SUPABASE_ANON_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImltdnJycnBranNpeGZkdXRjYmJqIiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODQ3MTczODgsImV4cCI6MjEwMDI5MzM4OH0.gVJAhZcjWanxkdwmWnLrTNErVB7WF4Qn7u3TQtgdDQc"
SUBMIT_FORM_EMBED_URL = "https://docs.google.com/forms/d/e/1FAIpQLSdfGVQ84w2RtUGjikrDwmHOOWpK3F4BEEX2YHM0e5F_hrn-Eg/viewform?embedded=true"

CATEGORIES = {
    "news": "News",
    "politics": "Politics",
    "entertainment": "Entertainment",
    "sports": "Sports",
    "business": "Business",
    "international": "International",
}

# A short honest note shown at the top of a category page.
CATEGORY_NOTES = {
    "international": "Our international coverage summarises reporting by leading outlets such as BBC News. Every story names its source and links to the original report. For our own reporting from Uganda, see News and Politics.",
}

LANG_LABEL = {"en": "English", "lg": "Luganda"}

# Cache-busting: changes every time the site is rebuilt, so browsers and
# GitHub Pages' CDN pick up the new CSS/JS immediately instead of serving a
# stale cached copy for hours.
ASSET_VERSION = datetime.now().strftime("%Y%m%d%H%M%S")

# ---- Google Analytics: paste your Measurement ID (looks like "G-XXXXXXXXXX")
# here once you've created a property at analytics.google.com. Leave as None
# to skip analytics entirely.
GA_MEASUREMENT_ID = "G-GEN75BG21K"

# ---- Google AdSense: paste your Publisher ID here once approved (looks like
# "ca-pub-1234567890123456"). Leave as None until then — ads won't render.
ADSENSE_PUBLISHER_ID = "ca-pub-2106771751457148"
ADSENSE_AD_SLOT = "5530530408"


def ad_unit():
    """A single manual ad placement, baked into the templates so it appears
    on every generated page automatically — no per-page copy-pasting needed."""
    if not ADSENSE_PUBLISHER_ID or not ADSENSE_AD_SLOT:
        return ""
    return f'''<div style="margin:2rem 0">
<ins class="adsbygoogle" style="display:block" data-ad-client="{ADSENSE_PUBLISHER_ID}" data-ad-slot="{ADSENSE_AD_SLOT}" data-ad-format="auto" data-full-width-responsive="true"></ins>
<script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>
</div>'''


def load_articles():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        articles = json.load(f)
    articles.sort(key=lambda a: a["date"], reverse=True)
    return articles


def fmt_date(iso_date):
    d = datetime.strptime(iso_date, "%Y-%m-%d")
    return d.strftime("%d %B %Y")


def initials(name):
    parts = name.split()
    return "".join(p[0] for p in parts[:2]).upper()


def nav_html(depth="", active=""):
    def link(href, label, key):
        cls = ' class="active"' if key == active else ""
        aria = ' aria-current="page"' if key == active else ""
        return f'<li><a href="{depth}{href}"{cls}{aria}>{label}</a></li>'

    links = [
        link("index.html", "Home", "home"),
        link("stories/index.html", "All Stories", "stories"),
        link("category/news.html", "News", "news"),
        link("category/politics.html", "Politics", "politics"),
        link("category/entertainment.html", "Entertainment", "entertainment"),
        link("category/sports.html", "Sports", "sports"),
        link("category/business.html", "Business", "business"),
        link("category/international.html", "International", "international"),
    ]
    links.append(f'<li><a href="{depth}support.html" class="nav-cta">Support Us</a></li>')
    return "".join(links)


def mobile_nav_html(depth=""):
    items = [
        ("index.html", "Home"),
        ("stories/index.html", "All Stories"),
        ("category/news.html", "News"),
        ("category/politics.html", "Politics"),
        ("category/entertainment.html", "Entertainment"),
        ("category/sports.html", "Sports"),
        ("category/business.html", "Business"),
        ("category/international.html", "International"),
        ("about.html", "About"),
        ("topics.html", "Topics"),
        ("newsletter.html", "Newsletter"),
        ("submit.html", "Send Us a Story"),
    ]
    return "".join(
        f'<a href="{depth}{href}" onclick="document.getElementById(\'mob\').classList.remove(\'open\')">{label}</a>'
        for href, label in items
    ) + f'<a href="{depth}support.html" style="color:var(--red);font-weight:700" onclick="document.getElementById(\'mob\').classList.remove(\'open\')">Support Us</a>'


def adsense_snippet():
    if not ADSENSE_PUBLISHER_ID:
        return ""
    return f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_PUBLISHER_ID}" crossorigin="anonymous"></script>'


def ga_snippet():
    if not GA_MEASUREMENT_ID:
        return ""
    return f'''<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{GA_MEASUREMENT_ID}');
  </script>'''


def header_block(depth="", active=""):
    theme_icon = "&#9728;"
    logo_base = f"{depth}assets/logo-kmm"
    return f'''<a href="#main" class="skip-link">Skip to main content</a>
<nav>
  <a class="nav-logo" href="{depth}index.html">
    <img src="{logo_base}.jpg" data-base="{logo_base}" data-ext-idx="0" alt="King Musah Media" onerror="handleImgError(this)"/>
    <span class="nav-logo-text">King Musah Media</span>
  </a>
  <ul class="nav-links">
    {nav_html(depth, active)}
  </ul>
  <div class="theme-toggle">
    <a class="theme-btn search-btn" href="{depth}search.html" aria-label="Search stories">&#128269;</a>
      <button class="theme-btn" id="themeBtn" onclick="toggleTheme()" aria-label="Toggle dark and light mode">{theme_icon}</button>
    <button class="hamburger" id="hamburgerBtn" aria-label="Menu" aria-expanded="false" aria-controls="mob">
      <span></span><span></span><span></span>
    </button>
  </div>
</nav>
<div class="mobile-menu" id="mob">
  {mobile_nav_html(depth)}
</div>'''


def is_breaking_now(a):
    """A story flagged "breaking" stops counting as breaking after BREAKING_MAX_AGE_DAYS, so a forgotten
    flag can never leave an old story in the ticker."""
    if not a.get("breaking"):
        return False
    try:
        age = (datetime.now().date() - datetime.strptime(a["date"], "%Y-%m-%d").date()).days
    except Exception:
        return True
    return age <= BREAKING_MAX_AGE_DAYS


def ticker_block(articles, depth=""):
    breaking = [a for a in articles if is_breaking_now(a)]
    if not breaking:
        return ""
    items = "".join(
        f'<a href="{depth}stories/{a["slug"]}.html">{a["title"]}</a>' for a in breaking
    )
    return f'''<div class="ticker-wrap" role="marquee" aria-label="Breaking news">
  <span class="ticker-label">Breaking</span>
  <div class="ticker-track">{items}{items}</div>
</div>'''
def footer_block(depth=""):
    def col(title, links):
        items = "".join(f'<a href="{href if ":" in href else depth + href}">{label}</a>' for label, href in links)
        return f'<div class="ft-col"><h3>{title}</h3>{items}</div>'
    columns = (
        col("About", [("About us", "about.html"), ("Our authors", "authors.html"), ("Editorial standards", "standards.html"),
                      ("Corrections", "corrections.html"), ("Privacy Policy", "privacy.html"), ("Terms of Service", "terms.html")])
        + col("Connect", [("Contact us", "mailto:" + CONTACT_EMAIL), ("Send us a story", "submit.html"), ("Newsletter", "newsletter.html"),
                          ("Editions", "editions.html"), ("Support us", "support.html"), ("Search", "search.html")])
        + col("Sections", [("News", "category/news.html"), ("Politics", "category/politics.html"), ("Business", "category/business.html"),
                           ("Entertainment", "category/entertainment.html"), ("Sports", "category/sports.html"),
                           ("International", "category/international.html"), ("Topics", "topics.html")])
        + col("Our network", [("KMVTECHUG", "https://kmvtechug.app"), ("King Musah Technologies", "https://kmvtechug.app/tech/"),
                              ("King Musah Education", "https://kmvtechug.app/education/"), ("Musanya Musa", "https://kmvtechug.app/musa/")])
    )
    social = "".join(
        f'<a href="{url}" target="_blank" rel="noopener" aria-label="{name}"><i class="fa-brands fa-{icon}"></i></a>'
        for name, icon, url in [
            ("Facebook", "facebook", "https://www.facebook.com/profile.php?id=100082996675651"),
            ("X", "x-twitter", "https://x.com/KingMusahMedia"),
            ("YouTube", "youtube", "https://www.youtube.com/@kingmusahmedia"),
            ("Instagram", "instagram", "https://www.instagram.com/king_musah_media"),
            ("LinkedIn", "linkedin", "https://www.linkedin.com/company/king-musah-media"),
            ("WhatsApp", "whatsapp", "https://wa.me/message/XMUHKTZJ6633I1"),
        ])
    return f'''<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css"/>
<footer>
  <div class="ft-grid">
    {columns}
    <div class="ft-brand">
      <strong>Follow King Musah Media:</strong>
      <div class="ft-social">{social}</div>
      <img src="{depth}assets/logo-kmm.jpg" alt="King Musah Media" width="110" loading="lazy"/>
      <span>&copy; {datetime.now().year} King Musah Media</span>
    </div>
  </div>
</footer>
<script src="{depth}assets/js/main.js?v={ASSET_VERSION}"></script>'''
# Every photo is also saved at smaller sizes (as WebP) in assets/img-resized/, so a phone downloads a
# picture that fits its screen instead of the full-size original. This needs the "Pillow" library; if it
# is not installed the site still works, it just uses the original photos.
PHOTO_EXTS = ("jfif", "jpg", "jpeg", "png", "webp")
RESIZE_WIDTHS = (480, 800, 1200)
RESIZED = {}   # story slug -> {"width": original width, "variants": [(width, "assets/img-resized/...webp"), ...]}

# How wide each kind of photo is drawn (so the browser can choose the right size).
SIZES_CARD = "(max-width: 640px) 50vw, 340px"
SIZES_HERO = "(max-width: 800px) 100vw, 600px"
SIZES_ARTICLE = "(max-width: 800px) 90vw, 700px"


DIMS = {}   # story slug -> (width, height) of the photo as it is shown (camera rotation applied)


def _display_size(im):
    w, h = im.size
    try:
        if im.getexif().get(0x0112) in (5, 6, 7, 8):   # camera held sideways: width and height swap
            w, h = h, w
    except Exception:
        pass
    return w, h


def build_resized_images():
    RESIZED.clear()
    DIMS.clear()
    try:
        from PIL import Image, ImageOps
    except Exception:
        print("Pillow is not installed: photos are used at full size (nothing is broken).")
        return
    src_dir = os.path.join(ROOT, "assets", "images")
    out_dir = os.path.join(ROOT, "assets", "img-resized")
    if not os.path.isdir(src_dir):
        return
    os.makedirs(out_dir, exist_ok=True)
    manifest_path = os.path.join(out_dir, "manifest.json")
    try:
        with open(manifest_path, encoding="utf-8") as f:
            old = json.load(f)
    except Exception:
        old = {}
    manifest, keep = {}, {"manifest.json"}

    for name in sorted(os.listdir(src_dir)):
        stem, ext = os.path.splitext(name)
        ext = ext.lower().lstrip(".")
        if ext not in PHOTO_EXTS or resolve_image_ext(stem) != ext:
            continue   # not a photo, or a second file with the same name (the first one wins)
        path = os.path.join(src_dir, name)
        try:
            with open(path, "rb") as f:
                digest = hashlib.sha1(f.read()).hexdigest()
            entry = old.get(stem)
            same_photo = bool(entry) and entry.get("sha1") == digest and all(
                os.path.isfile(os.path.join(ROOT, rel)) for rel in entry.get("files", []))
            if same_photo and entry.get("height"):
                width, height, rels = entry["width"], entry["height"], entry["files"]   # nothing to do
            else:
                with Image.open(path) as im0:
                    width, height = _display_size(im0)
                    if same_photo:
                        rels = entry["files"]     # the smaller copies are fine; only the height was not recorded yet
                    else:
                        im = ImageOps.exif_transpose(im0)       # respect the way the camera was held
                        rels = []
                        for w in RESIZE_WIDTHS:
                            if width < w * 1.15:
                                continue                         # never enlarge a small photo
                            rel = f"assets/img-resized/{stem}-{w}.webp"
                            alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
                            small = im.convert("RGBA" if alpha else "RGB").resize((w, round(height * w / width)), Image.LANCZOS)
                            small.save(os.path.join(ROOT, rel), "WEBP", quality=78, method=4)
                            rels.append(rel)
            DIMS[stem] = (width, height)
            manifest[stem] = {"sha1": digest, "width": width, "height": height, "files": rels}
            keep.update(os.path.basename(r) for r in rels)
            if rels:
                RESIZED[stem] = {"width": width, "variants": [(int(re.search(r"-(\d+)\.webp$", r).group(1)), r) for r in rels]}
        except Exception as err:
            print(f"  could not resize {name}: {err}")

    # tidy: remove resized files whose photo is gone or was replaced
    for leftover in os.listdir(out_dir):
        if leftover not in keep:
            os.remove(os.path.join(out_dir, leftover))
    if manifest != old:
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=1, sort_keys=True)
    print(f"Resized photos: {len(RESIZED)} stories have smaller versions; {len(DIMS)} photo sizes recorded.")


def image_tag(a, depth="", css_class="", priority=False, sizes=""):
    """The story photo. It points at the file that really exists (found on disk when the page is built),
    so the browser asks for it straight away instead of guessing .jfif first. If a smaller WebP copy
    exists it is offered too. `priority=True` is for the big photo at the top of a page: it loads first
    and is drawn at once. The photo's real width and height are given so the page never jumps."""
    slug = a["slug"]
    base = f"{depth}assets/images/{slug}"
    alt = a.get("image_alt", a["title"])
    cls = f' class="{css_class}"' if css_class else ""
    ext = resolve_image_ext(slug)
    idx = PHOTO_EXTS.index(ext) if ext else 0
    srcset = ""
    info = RESIZED.get(slug)
    if info and sizes:
        candidates = [f"{depth}{rel} {w}w" for w, rel in info["variants"]]
        if info["width"] <= 1600:
            candidates.append(f"{base}.{ext} {info['width']}w")   # a modest original is a candidate too
        srcset = f' srcset="{", ".join(candidates)}" sizes="{sizes}"'
    dims = DIMS.get(slug)
    size_attr = f' width="{dims[0]}" height="{dims[1]}"' if dims else ""
    if priority and ext:
        load = 'loading="eager" fetchpriority="high" data-lcp="1"'      # no async decoding: draw it as soon as it arrives
    else:
        load = 'loading="lazy" decoding="async"'
    return (f'<img{cls} src="{base}.{ext or "jfif"}" data-base="{base}" data-ext-idx="{idx}"{srcset}{size_attr} '
            f'alt="{alt}" {load} onerror="handleImgError(this)"/>')


def youtube_embed_html(a):
    """Returns a responsive YouTube embed if this story has a video_url,
    otherwise returns None so the caller falls back to the photo instead."""
    url = a.get("video_url")
    if not url:
        return None

    video_id = None
    match = re.search(r"(?:v=|youtu\.be/|embed/|shorts/)([A-Za-z0-9_-]{11})", url)
    if match:
        video_id = match.group(1)

    if not video_id:
        return None

    return (
        f'<div class="video-embed-wrap">'
        f'<iframe src="https://www.youtube.com/embed/{video_id}" '
        f'title="{a.get("title", "Video")}" loading="lazy" '
        f'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" '
        f'allowfullscreen></iframe>'
        f'</div>'
    )


def resolve_image_ext(slug):
    """Checks the real filesystem (not just guessing .jfif) to find which
    image extension actually exists for this story. Used for og:image /
    twitter:image, since social media crawlers don't run the JS fallback
    that regular <img> tags use — they need one real, working absolute URL."""
    for ext in ("jfif", "jpg", "jpeg", "png", "webp"):
        path = os.path.join(ROOT, "assets", "images", f"{slug}.{ext}")
        if os.path.isfile(path):
            return ext
    return None


def og_image_url(a):
    """Absolute URL for social previews. Falls back to the site logo if the
    story has no image on disk at all, so a preview still shows something."""
    ext = resolve_image_ext(a["slug"])
    if ext:
        return f'{BASE_URL}/assets/images/{a["slug"]}.{ext}'
    return f'{BASE_URL}/assets/logo-kmm.jpg'


def story_card(a, depth=""):
    breaking_flag = ' <span class="breaking-flag">&bull; Breaking</span>' if is_breaking_now(a) else ""
    return f'''<a class="story-card" href="{depth}stories/{a["slug"]}.html">
  <div class="story-media" aria-hidden="true">
    {image_tag(a, depth, sizes=SIZES_CARD)}
    <span class="story-cat-tag">{CATEGORIES.get(a["category"], a["category"])}</span>
    <span class="story-lang-tag">{LANG_LABEL.get(a["language"], a["language"])}</span>
    &#128240;
  </div>
  <div class="story-body">
    <h3>{a["title"]}</h3>
    <p>{a["excerpt"]}</p>
    <div class="story-meta">
      <span class="card-author">{avatar_html(a, depth, tag="span", cls="author-avatar card-avatar")}<span>{esc(a["author"])}</span></span><span class="dot">&middot;</span>
      <time datetime="{a["date"]}">{fmt_date(a["date"])}</time>{breaking_flag}
    </div>
  </div>
</a>'''


def build_index(articles):
    featured = [a for a in articles if a.get("featured")]
    hero = featured[0] if featured else articles[0]
    rest = [a for a in articles if a["slug"] != hero["slug"]][:8]
    cards = "\n".join(story_card(a) for a in rest)
    top_pad = "150px" if any(is_breaking_now(a) for a in articles) else "130px"

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{SITE_NAME} — Ugandan News, Current Affairs &amp; Entertainment</title>
  <meta name="description" content="King Musah Media delivers up-to-date Ugandan news, politics, sports, business and entertainment coverage in English and Luganda."/>
  <link rel="canonical" href="{BASE_URL}/index.html"/>
  <meta property="og:type" content="website"/>
  <meta property="og:title" content="{SITE_NAME} — Ugandan News, Current Affairs &amp; Entertainment"/>
  <meta property="og:description" content="Breaking news and stories from Uganda and beyond — politics, sports, business and entertainment, in English and Luganda."/>
  <meta property="og:url" content="{BASE_URL}/index.html"/>
  <meta name="twitter:card" content="summary_large_image"/>
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,400;0,700;0,900;1,400&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="assets/css/style.css?v={ASSET_VERSION}"/>
  {ga_snippet()}
  {adsense_snippet()}
  <script type="application/ld+json">
  {org_jsonld()}
  </script>
</head>
<body>
{header_block(active="home")}
{ticker_block(articles)}

<section class="sec" id="top-story" aria-label="Top story" style="padding-top:{top_pad}">
  <div class="sec-header"><div class="sec-header-text"><span class="sec-tag">Top Story</span><h2 class="sec-title">{CATEGORIES.get(hero["category"], hero["category"])} Spotlight</h2></div></div>
  <a class="hero-story" href="stories/{hero["slug"]}.html">
    <div class="hero-story-media" aria-hidden="true">{image_tag(hero, priority=True, sizes=SIZES_HERO)}&#128240;</div>
    <div class="hero-story-body">
      <span class="story-cat-tag" style="position:static;display:inline-block">{CATEGORIES.get(hero["category"], hero["category"])}</span>
      <h2>{hero["title"]}</h2>
      <p>{hero["excerpt"]}</p>
      <div class="story-meta">
        <span class="card-author">{avatar_html(hero, "", tag="span", cls="author-avatar card-avatar")}<span>{esc(hero["author"])}</span></span><span class="dot">&middot;</span>
        <time datetime="{hero["date"]}">{fmt_date(hero["date"])}</time>
      </div>
    </div>
  </a>
</section>

<main id="main">
<section class="sec" id="latest" aria-label="Latest stories">
  <div class="sec-header">
    <div class="sec-header-text"><span class="sec-tag">Just In</span><h2 class="sec-title">Latest Stories</h2><p class="sec-sub">Fresh reporting from across Uganda, updated as it happens &mdash; older stories stay right where you left them.</p></div>
    <a class="view-all" href="stories/index.html">View all stories &rarr;</a>
  </div>
  <div class="cat-pills">
    <a class="cat-pill" href="category/news.html">News</a>
    <a class="cat-pill" href="category/politics.html">Politics</a>
    <a class="cat-pill" href="category/entertainment.html">Entertainment</a>
    <a class="cat-pill" href="category/sports.html">Sports</a>
    <a class="cat-pill" href="category/business.html">Business</a>
    <a class="cat-pill" href="category/international.html">International</a>
  </div>
  <div class="story-grid">
{cards}
  </div>
</section>

<section class="sec" style="padding-top:0;padding-bottom:0">{ad_unit()}</section>

<section class="sec" id="content">
  <div class="sec-header"><div class="sec-header-text"><span class="sec-tag">What We Cover</span><h2 class="sec-title">Content That Matters</h2><p class="sec-sub">Relevant, accessible, and engaging digital content built for today's online audience.</p></div></div>
  <div class="content-grid">
    <div class="content-card"><div class="content-card-icon">&#128240;</div><h3>News &amp; Current Affairs</h3><p>Timely reporting on local, national, and international news. Keeping audiences informed on what matters most.</p></div>
    <div class="content-card"><div class="content-card-icon">&#128172;</div><h3>Social Commentary</h3><p>Thoughtful analysis of social issues, policies, and trends shaping Uganda and Africa today.</p></div>
    <div class="content-card"><div class="content-card-icon">&#127917;</div><h3>Entertainment</h3><p>Engaging entertainment content that connects with youth, students, and the general online community.</p></div>
    <div class="content-card"><div class="content-card-icon">&#128214;</div><h3>Digital Storytelling</h3><p>Compelling narratives and stories told through video, social media, and written content.</p></div>
  </div>
</section>

<section class="perf-section" id="performance">
  <span class="sec-tag">Our Numbers</span>
  <h2 class="sec-title">Growing Every Day</h2>
  <div class="perf-grid">
    <div class="perf-card"><h2>1.3<span>K</span></h2><p>YouTube Subscribers</p></div>
    <div class="perf-card"><h2>152<span>K</span></h2><p>Total Views</p></div>
    <div class="perf-card"><h2>2020</h2><p>Year Founded</p></div>
    <div class="perf-card"><h2>4<span>+</span></h2><p>Platforms Active</p></div>
  </div>
</section>

<section class="submit-strip" aria-label="Newsletter">
  <div>
    <h3>Get the news in your inbox</h3>
    <p>Choose our weekly or monthly edition, or both. It is free until 31 December 2026.</p>
  </div>
  <a class="submit-btn" href="newsletter.html">Subscribe free</a>
</section>

<section class="submit-strip" aria-label="Submit a story">
  <div>
    <h3>Have a story to tell?</h3>
    <p>Saw something that matters in your community? Send it to our newsroom. Our editors read every submission, and published pieces carry the credit you choose.</p>
  </div>
  <a class="submit-btn" href="submit.html">Send us a story</a>
</section>

<section class="sec" id="platforms">
  <div class="sec-header"><div class="sec-header-text"><span class="sec-tag">Find Us Online</span><h2 class="sec-title">Our Platforms</h2><p class="sec-sub">Follow King Musah Media on all major platforms for daily updates.</p></div></div>
  <div class="platform-grid">
    <a href="https://www.youtube.com/@kingmusahmedia" target="_blank" rel="noopener" class="platform"><div class="platform-icon" style="background:#FF0000">&#9654;</div><div><h4>YouTube</h4><p>@kingmusahmedia &middot; 1.3K subscribers</p></div></a>
    <a href="https://x.com/KingMusahMedia" target="_blank" rel="noopener" class="platform"><div class="platform-icon" style="background:#000;border:1px solid #333">&#120143;</div><div><h4>X / Twitter</h4><p>@KingMusahMedia</p></div></a>
    <a href="https://www.facebook.com/profile.php?id=100082996675651" target="_blank" rel="noopener" class="platform"><div class="platform-icon" style="background:#1877F2">f</div><div><h4>Facebook</h4><p>King Musah Media</p></div></a>
    <a href="https://www.instagram.com/king_musah_media" target="_blank" rel="noopener" class="platform"><div class="platform-icon" style="background:linear-gradient(45deg,#f09433,#e6683c,#dc2743,#cc2366,#bc1888)">&#128247;</div><div><h4>Instagram</h4><p>@king_musah_media</p></div></a>
    <a href="https://linkedin.com/company/king-musah-media" target="_blank" rel="noopener" class="platform"><div class="platform-icon" style="background:#0A66C2">in</div><div><h4>LinkedIn</h4><p>King Musah Media</p></div></a>
    <a href="https://wa.me/message/XMUHKTZJ6633I1" target="_blank" rel="noopener" class="platform"><div class="platform-icon" style="background:#25D366">&#128172;</div><div><h4>WhatsApp</h4><p>Message King Musah Media</p></div></a>
    {extra_platform_cards()}
  </div>
</section>

<section class="contact-sec" id="contact">
  <h2>Let's Work Together</h2>
  <p>For media partnerships, news tips, advertising, or collaborations &mdash; reach out directly. We're always open to good stories and great partners.</p>
  <div class="contact-links">
    <a href="mailto:{CONTACT_EMAIL}" class="contact-link">&#128231; Email us</a>
    <a href="tel:+256759405181" class="contact-link">&#128241; +256 759 405 181</a>
    <a href="https://wa.me/256759405181" target="_blank" rel="noopener" class="contact-link">&#128172; WhatsApp</a>
  </div>
</section>
</main>

{footer_block()}
</body>
</html>'''
    write(os.path.join(ROOT, "index.html"), html)


def list_items_html(a):
    """The items of a top-10 or picture story, shown after the introduction."""
    from html import escape
    parts = []
    for item in a.get("list_items") or []:
        heading, image, credit = escape(item.get("heading", "")), item.get("image", ""), escape(item.get("credit", ""))
        block = f"<h2>{heading}</h2>" if heading else ""
        if image:
            block += f'<img src="../{escape(image)}" alt="{heading}" loading="lazy" style="width:100%;height:auto;border-radius:8px"/>'
            if credit:
                block += f"<small>Photo: {credit}</small>"
        block += youtube_embed_html({"video_url": item.get("video_url"), "title": heading}) or ""
        block += "".join(f"<p>{escape(line)}</p>" for line in item.get("text", "").splitlines() if line.strip())
        parts.append(f'<section style="margin:2rem 0">{block}</section>')
    return "\n".join(parts)


def build_article(a, articles):
    related = [x for x in articles if x["category"] == a["category"] and x["slug"] != a["slug"]][:3]
    related_html = "\n".join(story_card(r, depth="../") for r in related) or '<p class="empty-state" style="color:var(--text-faint)">More stories coming soon.</p>'

    tags_html = "".join(
        (f'<a class="article-tag" href="../topic/{topic_slug(t)}.html">{t}</a>' if topic_slug(t) in TOPICS
         else f'<span class="article-tag">{t}</span>')
        for t in a.get("tags", [])
    )
    body_html = "\n".join(f"<p>{p}</p>" for p in a["content"])
    body_html += list_items_html(a)

    lang_note = ""
    if a["language"] == "lg":
        lang_note = '<div class="lang-note">&#127760; This story is published in <strong>Luganda</strong>.</div>'

    share_url = f'{BASE_URL}/stories/{a["slug"]}.html'
    json_ld = (
        '{"@context": "https://schema.org", "@type": "NewsArticle", '
        f'"headline": {json.dumps(a["title"])}, '
        f'"datePublished": "{a["date"]}", "dateModified": "{a["date"]}", '
        f'"author": {author_jsonld(a)}, '
        f'"publisher": {{"@type": "Organization", "name": "{SITE_NAME}"}}, '
        f'"articleSection": {json.dumps(CATEGORIES.get(a["category"], a["category"]))}, '
        f'"inLanguage": "{a["language"]}", '
        f'"description": {json.dumps(a["excerpt"])}, '
        f'"mainEntityOfPage": {json.dumps(share_url)}}}'
    )

    html = f'''<!DOCTYPE html>
<html lang="{a["language"]}">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{a["title"]} — {SITE_NAME}</title>
  <meta name="description" content="{a["excerpt"]}"/>
  <link rel="canonical" href="{share_url}"/>
  <meta property="og:type" content="article"/>
  <meta property="og:title" content="{a["title"]}"/>
  <meta property="og:description" content="{a["excerpt"]}"/>
  <meta property="og:url" content="{share_url}"/>
  <meta property="article:published_time" content="{a["date"]}"/>
  <meta property="article:author" content="{a["author"]}"/>
  <meta property="article:section" content="{CATEGORIES.get(a["category"], a["category"])}"/>
  <meta property="og:image" content="{og_image_url(a)}"/>
  <meta name="twitter:image" content="{og_image_url(a)}"/>
  <meta name="twitter:card" content="summary_large_image"/>
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,400;0,700;0,900;1,400&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="../assets/css/style.css?v={ASSET_VERSION}"/>
  {ga_snippet()}
  {adsense_snippet()}
  <script type="application/ld+json">
  {json_ld}
  </script>
</head>
<body>
{header_block(depth="../", active=a["category"])}

<main id="main">
<article class="article-wrap">
  <span class="article-cat">{CATEGORIES.get(a["category"], a["category"])}</span>
  <h1 class="article-title">{a["title"]}</h1>
  <div class="article-byline">
    {avatar_html(a, "../")}
    <div>
      {byline_name_html(a, "../")}
      <div>Published <time datetime="{a["date"]}">{fmt_date(a["date"])}</time> &middot; {LANG_LABEL.get(a["language"], a["language"])}</div>
    </div>
  </div>
  {corrections_html(a)}
  {lang_note}
  <div class="article-media" aria-hidden="true">{image_tag(a, depth="../", priority=True, sizes=SIZES_ARTICLE)}&#128247; {a.get("image_alt", "")}</div>
  {photo_credit_html(a)}
  {youtube_embed_html(a) or ""}
  <div class="article-body">
{body_html}
  </div>
  <div class="article-tags">{tags_html}</div>
  {ad_unit()}
  <div class="share-row">
    <span>Share this story</span>
    <a class="share-btn" target="_blank" rel="noopener" aria-label="Share on WhatsApp" href="https://wa.me/?text={a["title"].replace(' ', '%20')}%20{share_url}">&#128172;</a>
    <a class="share-btn" target="_blank" rel="noopener" aria-label="Share on X" href="https://twitter.com/intent/tweet?url={share_url}&text={a["title"].replace(' ', '%20')}">&#120143;</a>
    <a class="share-btn" target="_blank" rel="noopener" aria-label="Share on Facebook" href="https://www.facebook.com/sharer/sharer.php?u={share_url}">f</a>
  </div>

  <p class="nl-inline"><strong>Enjoyed this story?</strong> Get our weekly edition free by email. <a href="../newsletter.html">Subscribe</a></p>

{comments_section(a["slug"], "../")}
  <h2 class="related-heading">More in {CATEGORIES.get(a["category"], a["category"])}</h2>
  <div class="story-grid">
{related_html}
  </div>
</article>
</main>

{footer_block(depth="../")}
</body>
</html>'''
    write(os.path.join(ROOT, "stories", f'{a["slug"]}.html'), html)


def build_category(cat_key, cat_label, articles):
    items = [a for a in articles if a["category"] == cat_key or cat_key in (a.get("extra_categories") or [])]
    cards = "\n".join(story_card(a, depth="../") for a in items) or '<p class="empty-state" style="color:var(--text-faint)">No stories in this category yet — check back soon.</p>'
    pills = "".join(
        f'<a class="cat-pill{" active" if k == cat_key else ""}" href="{k}.html">{v}</a>'
        for k, v in CATEGORIES.items()
    )
    note = CATEGORY_NOTES.get(cat_key, "")
    note_html = f'<p class="cat-note">{note}</p>' if note else ""
    top_pad = "150px" if any(is_breaking_now(a) for a in articles) else "130px"
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{cat_label} — {SITE_NAME}</title>
  <meta name="description" content="{cat_label} news and stories from {SITE_NAME}, covering Uganda and beyond."/>
  <link rel="canonical" href="{BASE_URL}/category/{cat_key}.html"/>
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,400;0,700;0,900;1,400&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="../assets/css/style.css?v={ASSET_VERSION}"/>
  {ga_snippet()}
  {adsense_snippet()}
</head>
<body>
{header_block(depth="../", active=cat_key)}
{ticker_block(articles, depth="../")}

<main id="main">
<section class="sec" style="padding-top:{top_pad}">
  <div class="sec-header"><div class="sec-header-text"><span class="sec-tag">Category</span><h2 class="sec-title">{cat_label}</h2><p class="sec-sub">All {cat_label.lower()} stories from {SITE_NAME}, newest first.</p></div></div>
  {note_html}
  <div class="cat-pills">{pills}</div>
  <div class="story-grid">
{cards}
  </div>
</section>
</main>

{footer_block(depth="../")}
</body>
</html>'''
    write(os.path.join(ROOT, "category", f"{cat_key}.html"), html)


def build_archive(articles):
    cards = "\n".join(story_card(a, depth="../") for a in articles)
    pills = "".join(f'<a class="cat-pill" href="../category/{k}.html">{v}</a>' for k, v in CATEGORIES.items())
    top_pad = "150px" if any(is_breaking_now(a) for a in articles) else "130px"
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>All Stories — {SITE_NAME}</title>
  <meta name="description" content="Browse every story published by {SITE_NAME}, from breaking news to archived reporting."/>
  <link rel="canonical" href="{BASE_URL}/stories/index.html"/>
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,400;0,700;0,900;1,400&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="../assets/css/style.css?v={ASSET_VERSION}"/>
  {ga_snippet()}
  {adsense_snippet()}
</head>
<body>
{header_block(depth="../", active="stories")}
{ticker_block(articles, depth="../")}

<main id="main">
<section class="sec" style="padding-top:{top_pad}">
  <div class="sec-header"><div class="sec-header-text"><span class="sec-tag">Archive</span><h2 class="sec-title">All Stories</h2><p class="sec-sub">Every story we've published, newest first. Nothing gets deleted when the homepage updates.</p></div></div>
  <div class="cat-pills">{pills}</div>
  <div class="story-grid">
{cards}
  </div>
</section>
</main>

{footer_block(depth="../")}
</body>
</html>'''
    write(os.path.join(ROOT, "stories", "index.html"), html)


def build_sitemap(articles):
    urls = [f"{BASE_URL}/index.html", f"{BASE_URL}/stories/index.html"]
    urls += [f"{BASE_URL}/category/{k}.html" for k in CATEGORIES]
    urls.append(f"{BASE_URL}/submit.html")
    urls.append(f"{BASE_URL}/newsletter.html")
    urls.append(f"{BASE_URL}/editions.html")
    urls += [f"{BASE_URL}/about.html", f"{BASE_URL}/standards.html", f"{BASE_URL}/corrections.html", f"{BASE_URL}/authors.html"]
    urls += [f"{BASE_URL}/author/{slug}.html" for slug in AUTHOR_STORIES]
    if TOPICS:
        urls.append(f"{BASE_URL}/topics.html")
        urls += [f"{BASE_URL}/topic/{slug}.html" for slug in TOPICS]
    urls += [f"{BASE_URL}/stories/{a['slug']}.html" for a in articles]
    body = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'
    write(os.path.join(ROOT, "sitemap.xml"), clean_absolute_urls(xml))


def build_ads_txt():
    if not ADSENSE_PUBLISHER_ID:
        return
    pub_id = ADSENSE_PUBLISHER_ID.replace("ca-", "")
    txt = f"google.com, {pub_id}, DIRECT, f08c47fec0942fa0\n"
    write(os.path.join(ROOT, "ads.txt"), txt)


def build_robots():
    txt = f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n"
    write(os.path.join(ROOT, "robots.txt"), txt)


# ---- Clean URLs: show /support instead of /support.html -------------------------
# GitHub Pages serves every page both ways, so this only changes which address the
# site LINKS to and announces (menus, canonical tags, sharing, sitemap). Old .html
# addresses keep working, so nothing already shared or bookmarked breaks.
_SKIP_PREFIXES = ("http://", "https://", "//", "mailto:", "tel:", "#", "javascript:", "data:")
_OWN_HTML_URL = re.compile(re.escape(BASE_URL) + r"/([^\"'\s<>?#&]*?)\.html")


def _clean_path(path):
    """support.html -> support   |   stories/index.html -> stories/   |   index.html -> ./"""
    if path.endswith("index.html"):
        path = path[: -len("index.html")]
        return path or "./"
    if path.endswith(".html"):
        return path[:-5]
    return path


def _clean_relative_href(match):
    value = match.group(1)
    if value.startswith(_SKIP_PREFIXES) or ".html" not in value:
        return match.group(0)
    path, hash_mark, fragment = value.partition("#")
    return f'href="{_clean_path(path)}{hash_mark}{fragment}"'


def _clean_own_url(match):
    path = match.group(1)
    if path == "index":
        return BASE_URL + "/"
    if path.endswith("/index"):
        return BASE_URL + "/" + path[: -len("index")]
    return BASE_URL + "/" + path


def clean_absolute_urls(text):
    """Our own full web addresses: canonical tags, og:url, structured data, share buttons, sitemap."""
    return _OWN_HTML_URL.sub(_clean_own_url, text)


def clean_page_links(html):
    html = clean_absolute_urls(html)
    return re.sub(r'href="([^"]*)"', _clean_relative_href, html)


# ---- Tab icon (favicon) on every page --------------------------------------------
# The icon files live in assets/. Pages sit at different depths (/, /stories/, /category/), so the
# link is worked out per page here, in one place, instead of in every template.
FAVICON_LINKS = (
    '<link rel="icon" type="image/png" sizes="48x48" href="{a}/favicon-48.png"/>\n'
    '  <link rel="icon" type="image/png" sizes="32x32" href="{a}/favicon-32.png"/>\n'
    '  <link rel="shortcut icon" href="{a}/favicon.ico"/>\n'
    '  <link rel="apple-touch-icon" href="{a}/apple-touch-icon.png"/>\n'
)


def add_favicon(path, html):
    if 'rel="icon"' in html or "</head>" not in html:
        return html
    assets = os.path.relpath(os.path.join(ROOT, "assets"), os.path.dirname(path)).replace(os.sep, "/")
    return html.replace("</head>", "  " + FAVICON_LINKS.format(a=assets) + "</head>", 1)


# ---- Speed: fonts from this site, and the main photo told to load first ------------------------------
GOOGLE_FONTS_LINK = re.compile(r"[ \t]*<link[^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>[ \t]*\n?", re.I)
# Only the small body font is preloaded. The big headline font (95 KB) would compete with the main photo for a slow
# connection, so it loads normally.
FONT_PRELOADS = ("dm-sans-latin-400-normal.woff2",)
GA_SRC_TAG = re.compile(r'[ \t]*<script async src="(https://www\.googletagmanager\.com/gtag/js\?id=[^"]+)"></script>[ \t]*\n?')
ADS_SRC_TAG = re.compile(r'[ \t]*<script async src="(https://pagead2\.googlesyndication\.com/pagead/js/adsbygoogle\.js\?client=([^"&]+))"[^>]*></script>[ \t]*\n?')
THIRD_PARTY_LOADER = (
    "<script>(function(){var u=%s,done=false;function go(){if(done){return}done=true;u.forEach(function(x){var s=document.createElement('script');"
    "s.async=true;s.src=x;if(x.indexOf('adsbygoogle')>-1){s.crossOrigin='anonymous'}document.head.appendChild(s)})}"
    "function soon(){if('requestIdleCallback' in window){requestIdleCallback(go,{timeout:4000})}else{setTimeout(go,2500)}}"
    "if(document.readyState==='complete'){soon()}else{window.addEventListener('load',function(){setTimeout(soon,800)})}"
    "['pointerdown','keydown','scroll','touchstart'].forEach(function(e){window.addEventListener(e,go,{once:true,passive:true})})})();</script>"
)
LCP_IMG = re.compile(r'<img\b[^>]*\bdata-lcp="1"[^>]*>')


def _attr(tag, name):
    m = re.search(r'\b' + name + r'="([^"]*)"', tag)
    return m.group(1) if m else ""


def speed_up_head(path, html):
    if "</head>" not in html:
        return html
    assets = os.path.relpath(os.path.join(ROOT, "assets"), os.path.dirname(path)).replace(os.sep, "/")
    html = GOOGLE_FONTS_LINK.sub("", html)          # fonts now come from this site (see assets/fonts/)
    late_urls, publisher = [], None
    if DELAY_THIRD_PARTY:                           # analytics and ads are started by a tiny loader instead
        m = GA_SRC_TAG.search(html)
        if m:
            late_urls.append(m.group(1))
            html = GA_SRC_TAG.sub("", html, 1)
        m = ADS_SRC_TAG.search(html)
        if m:
            late_urls.append(m.group(1))
            publisher = m.group(2)
            html = ADS_SRC_TAG.sub("", html, 1)
    extra = "".join(
        f'  <link rel="preload" href="{assets}/fonts/{f}" as="font" type="font/woff2" crossorigin/>\n' for f in FONT_PRELOADS
    )
    if publisher:   # lets AdSense recognise the site even though its script is started a moment later
        extra += f'  <meta name="google-adsense-account" content="{publisher}"/>\n'
    m = LCP_IMG.search(html)
    if m:
        tag = m.group(0)
        src, srcset, sizes = _attr(tag, "src"), _attr(tag, "srcset"), _attr(tag, "sizes")
        if src:
            extra += f'  <link rel="preload" as="image" href="{src}"'
            if srcset:
                extra += f' imagesrcset="{srcset}" imagesizes="{sizes}"'
            extra += ' fetchpriority="high"/>\n'
        html = html.replace(tag, tag.replace(' data-lcp="1"', ""), 1)
    pos = html.find('<link rel="stylesheet"')
    if pos == -1:
        pos = html.find("</head>")
    else:
        pos = html.rfind("\n", 0, pos) + 1
    out = html[:pos] + extra + html[pos:]
    if late_urls:
        out = out.replace("</head>", "  " + THIRD_PARTY_LOADER % json.dumps(late_urls) + "\n</head>", 1)
    return out


def write(path, content):
    if path.endswith(".html"):
        content = speed_up_head(path, add_favicon(path, clean_page_links(content)))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("wrote", os.path.relpath(path, ROOT))


def build_privacy_policy():
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Privacy Policy — {SITE_NAME}</title>
  <meta name="description" content="How King Musah Media collects, uses, and protects information from visitors to this website."/>
  <link rel="canonical" href="{BASE_URL}/privacy.html"/>
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,400;0,700;0,900;1,400&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="assets/css/style.css?v={ASSET_VERSION}"/>
  {ga_snippet()}
  {adsense_snippet()}
</head>
<body>
{header_block()}

<main id="main">
<article class="article-wrap" style="max-width:820px">
  <span class="article-cat">Legal</span>
  <h1 class="article-title">Privacy Policy</h1>
  <div class="article-byline"><div>Last updated: {datetime.now().strftime("%d %B %Y")}</div></div>
  <div class="article-body">
    <p>King Musah Media ("we", "us", "our") operates this website to publish news and current affairs coverage in Uganda. This policy explains what information we collect from visitors and how it is used.</p>

    <p><strong>Information we collect.</strong> We do not require you to create an account or provide personal information to read our content. If you choose to contact us by email, WhatsApp, or phone, we receive whatever information you share with us directly. If you send a donation via Mobile Money, we may see your name and phone number as provided by the mobile money network, but we do not store payment card details ourselves.</p>

    <p><strong>Comments and story submissions.</strong> If you post a comment, we store the name you enter, your comment and the time. To slow down spam we also store a scrambled (hashed) fingerprint of your network address, not the address itself. Comments are reviewed before they appear and are shown publicly with the name you entered, so please do not include personal details you want to keep private. Stories sent through our submission form are handled through Google Forms and used only by our editors to review and verify your story. To have a comment or submission removed, contact us at the address below.</p>

    <p><strong>Newsletter.</strong> If you subscribe to our newsletter we store the name and email address you give us, your phone number if you choose to give one, which editions you chose, whether you also agreed to receive offers and announcements from us, and the wording you agreed to and the time you agreed. We use this only to send you the editions you asked for and to manage your subscription, including payment when paid subscriptions begin. We send a confirmation email first and never add anyone who does not confirm. Every email has an unsubscribe link, and you can ask us to erase your details at any time by writing to the address below. To slow down abuse we also keep a scrambled (hashed) fingerprint of the network address used to sign up, for a short time only. Your details are stored with our database provider (Supabase) and emails are delivered by our email provider (Resend); both may process data outside Uganda. We do not sell your details or share them with advertisers.</p>

    <p><strong>Newsletter editions.</strong> When you open an edition from the link in your newsletter email, we record that your link was opened (once per edition), so we can see how many people read each one. We do this with your personal link, not with cookies. We do not track what you do afterwards inside the email.</p>

    <p><strong>Analytics.</strong> We use Google Analytics to understand how visitors use this site &mdash; for example, which stories are most read and which countries our audience comes from. Google Analytics uses cookies and collects information such as your approximate location, device type, and browsing behaviour on this site. This data is aggregated and does not identify you personally. You can opt out of Google Analytics tracking using browser extensions such as Google's own Analytics Opt-out Browser Add-on.</p>

    <p><strong>Advertising.</strong> This site may display advertisements served by Google AdSense. Google and its partners may use cookies to serve ads based on your prior visits to this or other websites. You can learn more about how Google uses this information and manage your ad preferences at <a href="https://policies.google.com/technologies/ads" style="color:var(--red)">policies.google.com/technologies/ads</a>. You may opt out of personalised advertising by visiting <a href="https://adssettings.google.com" style="color:var(--red)">Google Ads Settings</a>.</p>

    <p><strong>Cookies.</strong> Cookies are small text files stored on your device. Aside from the analytics and advertising cookies described above, this site uses your browser's local storage only to remember your light/dark theme preference &mdash; this is not shared with anyone and stays on your own device.</p>

    <p><strong>Third-party links.</strong> Our stories and pages may link to external websites, including government sources, social media, and other news outlets. We are not responsible for the privacy practices of those external sites.</p>

    <p><strong>Children's privacy.</strong> This site is a general news publication not directed at children, and we do not knowingly collect personal information from children.</p>

    <p><strong>Changes to this policy.</strong> We may update this policy from time to time as our services evolve. Continued use of the site after changes are posted constitutes acceptance of the revised policy.</p>

    <p><strong>Contact us.</strong> If you have questions about this policy, reach us at <a href="mailto:{CONTACT_EMAIL}" style="color:var(--red)">{CONTACT_EMAIL}</a>.</p>
  </div>
</article>
</main>

{footer_block()}
</body>
</html>'''
    write(os.path.join(ROOT, "privacy.html"), html)


def build_terms_of_service():
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Terms of Service — {SITE_NAME}</title>
  <meta name="description" content="The terms governing use of the King Musah Media website and its content."/>
  <link rel="canonical" href="{BASE_URL}/terms.html"/>
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,400;0,700;0,900;1,400&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="assets/css/style.css?v={ASSET_VERSION}"/>
  {ga_snippet()}
  {adsense_snippet()}
</head>
<body>
{header_block()}

<main id="main">
<article class="article-wrap" style="max-width:820px">
  <span class="article-cat">Legal</span>
  <h1 class="article-title">Terms of Service</h1>
  <div class="article-byline"><div>Last updated: {datetime.now().strftime("%d %B %Y")}</div></div>
  <div class="article-body">
    <p>By accessing or using the King Musah Media website ("the Site"), you agree to these Terms of Service. If you do not agree, please do not use the Site.</p>

    <p><strong>Our content.</strong> Articles, images, and other material published on this Site are provided for general informational purposes. While we make reasonable efforts to verify facts before publishing, news is often developing and details may be revised or corrected as more information becomes available. We are an independent Ugandan media outlet and our reporting reflects our own editorial judgment.</p>

    <p><strong>No professional advice.</strong> Nothing on this Site constitutes legal, financial, medical, or other professional advice. Readers should consult qualified professionals for advice specific to their circumstances.</p>

    <p><strong>Intellectual property.</strong> Unless otherwise stated, content on this Site is the property of King Musah Media. You may share links to our articles and quote brief excerpts with attribution, but you may not republish, redistribute, or reproduce substantial portions of our content without our prior written permission.</p>

    <p><strong>Reader comments and submissions.</strong> Comments are reviewed by our editors before they appear, and we may edit, decline or remove any comment or submission at our discretion, including anything defamatory, hateful, obscene, abusive, unlawful, containing web links, or that infringes the rights of others. You are responsible for what you post. By posting a comment or submitting a story you confirm it is your own work and give King Musah Media permission to publish it on this Site and our related channels. Comments express the views of their authors, not of King Musah Media.</p>

    <p><strong>External links.</strong> This Site may link to third-party websites for reference or source material. We do not control and are not responsible for the content or practices of those sites.</p>

    <p><strong>Donations.</strong> Contributions made through the Mobile Money numbers or payment methods listed on our Support page are voluntary and go toward supporting our journalism and operations. Donations are not refundable except where required by law or at our discretion in cases of clear error.</p>

    <p><strong>Advertising.</strong> This Site may display third-party advertisements, including through Google AdSense. We are not responsible for the content of advertisements or the products/services they promote.</p>

    <p><strong>Disclaimer of warranties.</strong> The Site is provided "as is" without warranties of any kind, express or implied. We do not guarantee the Site will be uninterrupted, error-free, or free of viruses or other harmful components.</p>

    <p><strong>Limitation of liability.</strong> To the fullest extent permitted by law, King Musah Media shall not be liable for any indirect, incidental, or consequential damages arising from your use of the Site.</p>

    <p><strong>Governing law.</strong> These Terms are governed by the laws of the Republic of Uganda.</p>

    <p><strong>Changes to these terms.</strong> We may update these Terms from time to time. Continued use of the Site after changes are posted constitutes acceptance of the revised Terms.</p>

    <p><strong>Contact us.</strong> Questions about these Terms can be sent to <a href="mailto:{CONTACT_EMAIL}" style="color:var(--red)">{CONTACT_EMAIL}</a>.</p>
  </div>
</article>
</main>

{footer_block()}
</body>
</html>'''
    write(os.path.join(ROOT, "terms.html"), html)


def build_support():
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Support Independent Media — {SITE_NAME}</title>
  <meta name="description" content="Support King Musah Media's independent journalism in Uganda. Every contribution helps us keep reporting the stories that matter."/>
  <link rel="canonical" href="{BASE_URL}/support.html"/>
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,400;0,700;0,900;1,400&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="assets/css/style.css?v={ASSET_VERSION}"/>
  {ga_snippet()}
  {adsense_snippet()}
</head>
<body>
{header_block(active="support")}

<main id="main">
<section class="support-hero">
  <span class="sec-tag">Independent Media Needs You</span>
  <h1>Support King Musah Media</h1>
  <p>We report Uganda's news as it happens &mdash; without fear or favour. Independent journalism takes real resources: reporters on the ground, fact-checking, and the time it takes to get a story right. If our coverage has informed or moved you, consider supporting the newsroom directly. Every contribution, big or small, helps.</p>
</section>

<div class="pay-grid">
  <div class="pay-card">
    <div class="pay-icon" style="background:#ED1C24">&#128241;</div>
    <h3>Airtel Money</h3>
    <div class="pay-number">+256 759 405 181</div>
    <p class="pay-note">Send directly via Airtel Money to this number. Please add "KMM Support" as the reason for reference.</p>
  </div>
  <div class="pay-card">
    <div class="pay-icon" style="background:#FFCB05;color:#000">&#128241;</div>
    <h3>MTN Mobile Money</h3>
    <div class="pay-number">+256 760 108 150</div>
    <p class="pay-note">Send directly via MTN MoMo to this number. Please add "KMM Support" as the reason for reference.</p>
  </div>
</div>

<p class="support-note">King Musah Media is an independent Ugandan media outlet. Contributions support reporting costs and are not tax-deductible. For partnership or advertising enquiries instead, visit our <a href="index.html#contact" style="color:var(--red)">contact section</a>.</p>
</main>

{footer_block()}
</body>
</html>'''
    write(os.path.join(ROOT, "support.html"), html)


COMMENTS_TEMPLATE = """
  <section class="comments" id="comments" aria-labelledby="comments-heading">
    <h2 class="comments-heading" id="comments-heading">Comments <span id="comment-count"></span></h2>
    <p class="comments-note">Comments are reviewed before they appear. Please keep it respectful: no abuse, hate speech or web links. See our <a href="__DEPTH__terms">Terms of Service</a>.</p>
    <div class="comment-list" id="comment-list" aria-live="polite"><p class="comment-empty">Loading comments&hellip;</p></div>

    <form class="comment-form" id="comment-form" novalidate>
      <h3>Join the conversation</h3>
      <label for="c-name">Your name</label>
      <input id="c-name" type="text" maxlength="50" autocomplete="name" required />
      <label for="c-body">Your comment</label>
      <textarea id="c-body" rows="4" maxlength="1000" required></textarea>
      <div class="c-count"><span id="c-chars">0</span> / 1000</div>
      <div class="hp-field" aria-hidden="true"><label>Leave this field empty<input id="c-website" type="text" tabindex="-1" autocomplete="off" /></label></div>
      <button type="submit" class="submit-btn" id="c-submit">Post comment</button>
      <p class="c-status" id="c-status" role="status"></p>
    </form>
  </section>
  <script>
  (function () {
    var SB = __SB__, KEY = __KEY__, SLUG = __SLUG__;
    var list = document.getElementById('comment-list');
    var countEl = document.getElementById('comment-count');
    var form = document.getElementById('comment-form');
    var nameEl = document.getElementById('c-name');
    var bodyEl = document.getElementById('c-body');
    var trapEl = document.getElementById('c-website');
    var charsEl = document.getElementById('c-chars');
    var btn = document.getElementById('c-submit');
    var statusEl = document.getElementById('c-status');

    function api(fn, payload) {
      return fetch(SB + '/rest/v1/rpc/' + fn, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'apikey': KEY, 'Authorization': 'Bearer ' + KEY },
        body: JSON.stringify(payload)
      }).then(function (r) {
        if (!r.ok) { throw new Error('http ' + r.status); }
        return r.json();
      });
    }

    function say(text, kind) {
      statusEl.textContent = text;
      statusEl.className = 'c-status' + (kind ? ' ' + kind : '');
    }

    function message(text) {
      list.textContent = '';
      var p = document.createElement('p');
      p.className = 'comment-empty';
      p.textContent = text;
      list.appendChild(p);
    }

    function formatDate(iso) {
      try { return new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }); }
      catch (e) { return ''; }
    }

    // Everything below uses textContent, never innerHTML, so a comment can never run code.
    function render(items) {
      if (!items || !items.length) { countEl.textContent = ''; message('No comments yet. Be the first to share your thoughts.'); return; }
      countEl.textContent = '(' + items.length + ')';
      list.textContent = '';
      items.forEach(function (c) {
        var box = document.createElement('article');
        box.className = 'comment';
        var head = document.createElement('div');
        head.className = 'comment-head';
        var who = document.createElement('strong');
        who.textContent = c.author_name;
        var when = document.createElement('time');
        when.setAttribute('datetime', c.created_at);
        when.textContent = formatDate(c.created_at);
        head.appendChild(who);
        head.appendChild(when);
        var body = document.createElement('p');
        body.className = 'comment-body';
        body.textContent = c.body;
        box.appendChild(head);
        box.appendChild(body);
        list.appendChild(box);
      });
    }

    api('get_comments', { p_slug: SLUG }).then(render).catch(function () {
      message('Comments could not be loaded right now.');
    });

    bodyEl.addEventListener('input', function () { charsEl.textContent = bodyEl.value.length; });

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var name = nameEl.value.trim();
      var text = bodyEl.value.trim();
      if (name.length < 2) { say('Please enter your name.', 'error'); nameEl.focus(); return; }
      if (text.length < 3) { say('Please write your comment.', 'error'); bodyEl.focus(); return; }
      btn.disabled = true;
      say('Sending\u2026', '');
      api('submit_comment', { p_slug: SLUG, p_name: name, p_body: text, p_website: trapEl.value })
        .then(function (res) {
          if (res && res.ok) {
            bodyEl.value = ''; charsEl.textContent = '0';
            say(res.message, 'success');
          } else {
            say((res && res.message) || 'Something went wrong. Please try again.', 'error');
          }
        })
        .catch(function () { say('Could not send your comment. Please check your connection and try again.', 'error'); })
        .then(function () { btn.disabled = false; });
    });
  })();
  </script>
"""


def comments_section(slug, depth=""):
    return (COMMENTS_TEMPLATE
            .replace("__DEPTH__", depth)
            .replace("__SB__", json.dumps(SUPABASE_URL))
            .replace("__KEY__", json.dumps(SUPABASE_ANON_KEY))
            .replace("__SLUG__", json.dumps(slug)))


NEWSLETTER_PAGE_BODY = r"""
<section class="support-hero">
  <span class="sec-tag">Newsletter</span>
  <h1>The King Musah Media Newsletter</h1>
  <p>Uganda's news, explained and delivered to your inbox. Choose the weekly edition, the monthly edition, or both. It is free until __FREE_UNTIL__.</p>
</section>

<div class="submit-wrap">
  <div class="nl-editions">
    <div class="submit-card">
      <h2>The Weekly Edition</h2>
      <p class="nl-when">Every Saturday morning</p>
      <ul>
        <li>The front page and the week's biggest stories</li>
        <li>Uganda, politics, business, world, sports and entertainment</li>
        <li>Editor's analysis and explainers</li>
        <li>A Luganda section and opportunities</li>
      </ul>
    </div>
    <div class="submit-card">
      <h2>The Monthly Edition</h2>
      <p class="nl-when">The last day of every month</p>
      <ul>
        <li>The month in review, and what it all means</li>
        <li>Longer analysis of the stories that mattered</li>
        <li>A Luganda section and opportunities</li>
        <li>Access to past editions</li>
      </ul>
    </div>
  </div>

  <div class="submit-card nl-note">
    <h2>Free until __FREE_UNTIL__</h2>
    <p>Our first editions are on the way. Sign up now and you will be among the first to receive them. From January 2027 the full editions become a paid subscription, and everyone keeps receiving a free headlines email. We will announce prices before then.</p>
  </div>

  <form class="nl-form" id="nl-form" novalidate>
    <h3>Subscribe</h3>

    <label for="nl-name">Full name</label>
    <input id="nl-name" type="text" maxlength="80" autocomplete="name" required />

    <label for="nl-email">Email address</label>
    <input id="nl-email" type="email" maxlength="254" autocomplete="email" required />

    <label for="nl-phone">Phone number <span class="nl-opt">(optional)</span></label>
    <input id="nl-phone" type="tel" maxlength="30" autocomplete="tel" placeholder="e.g. +256 7XX XXX XXX" />
    <p class="nl-hint">Optional. It will help if you would like to pay by mobile money when subscriptions begin.</p>

    <fieldset class="nl-editions-pick">
      <legend>Which editions would you like?</legend>
      <label class="nl-check"><input type="checkbox" id="nl-weekly" /> The Weekly Edition (Saturdays)</label>
      <label class="nl-check"><input type="checkbox" id="nl-monthly" /> The Monthly Edition (last day of the month)</label>
    </fieldset>

    <label class="nl-check nl-consent"><input type="checkbox" id="nl-consent" /> <span>__CONSENT__ See our <a href="privacy">Privacy Policy</a>.</span></label>
    <label class="nl-check"><input type="checkbox" id="nl-marketing" /> <span>__MARKETING__ <span class="nl-opt">(optional)</span></span></label>

    <div class="hp-field" aria-hidden="true"><label>Leave this field empty<input id="nl-website" type="text" tabindex="-1" autocomplete="off" /></label></div>

    <button type="submit" class="submit-btn" id="nl-submit">Subscribe free</button>
    <p class="c-status" id="nl-status" role="status"></p>
  </form>

  <div class="submit-card nl-done" id="nl-done" hidden>
    <h2>Check your inbox</h2>
    <p id="nl-done-text"></p>
  </div>
  <noscript><p class="nl-hint">Please turn on JavaScript to subscribe.</p></noscript>
</div>

<script>
(function () {
  var FN = __FN__, KEY = __KEY__;
  var form = document.getElementById('nl-form');
  var nameEl = document.getElementById('nl-name');
  var emailEl = document.getElementById('nl-email');
  var phoneEl = document.getElementById('nl-phone');
  var weeklyEl = document.getElementById('nl-weekly');
  var monthlyEl = document.getElementById('nl-monthly');
  var consentEl = document.getElementById('nl-consent');
  var marketingEl = document.getElementById('nl-marketing');
  var trapEl = document.getElementById('nl-website');
  var btn = document.getElementById('nl-submit');
  var statusEl = document.getElementById('nl-status');
  var doneBox = document.getElementById('nl-done');
  var doneText = document.getElementById('nl-done-text');

  function say(text, kind) { statusEl.textContent = text; statusEl.className = 'c-status' + (kind ? ' ' + kind : ''); }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var name = nameEl.value.trim();
    var email = emailEl.value.trim();
    if (name.length < 2) { say('Please enter your full name.', 'error'); nameEl.focus(); return; }
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { say('Please enter a valid email address.', 'error'); emailEl.focus(); return; }
    if (!weeklyEl.checked && !monthlyEl.checked) { say('Please choose the weekly edition, the monthly edition, or both.', 'error'); return; }
    if (!consentEl.checked) { say('Please tick the box to agree to receive the newsletter.', 'error'); return; }

    btn.disabled = true;
    say('Sending\u2026', '');
    fetch(FN, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'apikey': KEY, 'Authorization': 'Bearer ' + KEY },
      body: JSON.stringify({
        name: name, email: email, phone: phoneEl.value.trim(),
        weekly: weeklyEl.checked, monthly: monthlyEl.checked, marketing: marketingEl.checked,
        source: 'newsletter-page', website: trapEl.value
      })
    })
      .then(function (r) { return r.json().catch(function () { return null; }); })
      .then(function (body) {
        if (body && body.ok) {
          form.hidden = true;
          doneText.textContent = body.message;
          doneBox.hidden = false;
          doneBox.scrollIntoView({ behavior: 'smooth', block: 'center' });
        } else {
          say((body && body.message) || 'Something went wrong. Please try again.', 'error');
        }
      })
      .catch(function () { say('Could not send your details. Please check your connection and try again.', 'error'); })
      .then(function () { btn.disabled = false; });
  });
})();
</script>
"""

NEWSLETTER_CONFIRM_BODY = r"""
<section class="support-hero">
  <span class="sec-tag">Newsletter</span>
  <h1 id="nc-title">Confirming your subscription&hellip;</h1>
  <p id="nc-text">One moment, please.</p>
</section>
<div class="submit-wrap"><p class="nl-hint" id="nc-extra"></p><noscript><p class="nl-hint">Please turn on JavaScript to confirm your subscription.</p></noscript></div>
<script>
(function () {
  var SB = __SB__, KEY = __KEY__;
  var titleEl = document.getElementById('nc-title');
  var textEl = document.getElementById('nc-text');
  var extraEl = document.getElementById('nc-extra');
  function show(title, text, extra) { titleEl.textContent = title; textEl.textContent = text; extraEl.textContent = extra || ''; }
  var token = new URLSearchParams(window.location.search).get('t') || '';
  if (!/^[a-f0-9]{64}$/.test(token)) {
    show("This link isn't valid", 'It may be incomplete. Please use the button in your confirmation email, or sign up again on our newsletter page.');
    return;
  }
  fetch(SB + '/rest/v1/rpc/confirm_newsletter', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'apikey': KEY, 'Authorization': 'Bearer ' + KEY },
    body: JSON.stringify({ p_token: token })
  })
    .then(function (r) { if (!r.ok) { throw new Error('http'); } return r.json(); })
    .then(function (res) {
      if (res && res.ok) {
        var first = String(res.name || '').split(' ')[0];
        var editions = [];
        if (res.weekly) { editions.push('the Weekly Edition'); }
        if (res.monthly) { editions.push('the Monthly Edition'); }
        show(res.already ? 'You are already subscribed' : 'You are subscribed' + (first ? ', ' + first : '') + '!',
             'You will receive ' + editions.join(' and ') + '. It is free until __FREE_UNTIL__.',
             'You can unsubscribe at any time using the link at the bottom of every email.');
      } else if (res && res.code === 'cancelled') {
        show('This subscription was cancelled', 'If you would like to subscribe again, please sign up on our newsletter page.');
      } else {
        show("This link isn't valid", 'It may have expired. Please sign up again on our newsletter page.');
      }
    })
    .catch(function () { show('We could not confirm right now', 'Please check your connection and try the link again in a moment.'); });
})();
</script>
"""

NEWSLETTER_UNSUBSCRIBE_BODY = r"""
<section class="support-hero">
  <span class="sec-tag">Newsletter</span>
  <h1 id="nu-title">Unsubscribe</h1>
  <p id="nu-text">We are sorry to see you go. Click the button below to stop receiving the King Musah Media newsletter.</p>
</section>
<div class="submit-wrap">
  <div class="submit-cta"><button class="submit-btn" id="nu-btn" type="button" style="border:0;cursor:pointer;font:inherit;font-weight:600">Unsubscribe me</button></div>
  <p class="nl-hint" id="nu-extra"></p>
  <noscript><p class="nl-hint">Please turn on JavaScript to unsubscribe, or write to us and we will remove you.</p></noscript>
</div>
<script>
(function () {
  var SB = __SB__, KEY = __KEY__;
  var titleEl = document.getElementById('nu-title');
  var textEl = document.getElementById('nu-text');
  var extraEl = document.getElementById('nu-extra');
  var btn = document.getElementById('nu-btn');
  var token = new URLSearchParams(window.location.search).get('t') || '';
  if (!/^[a-f0-9]{64}$/.test(token)) {
    titleEl.textContent = "This link isn't valid";
    textEl.textContent = 'It may be incomplete. Please use the unsubscribe link in one of our emails, or write to us and we will remove you.';
    btn.hidden = true;
    return;
  }
  btn.addEventListener('click', function () {
    btn.disabled = true;
    fetch(SB + '/rest/v1/rpc/unsubscribe_newsletter', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'apikey': KEY, 'Authorization': 'Bearer ' + KEY },
      body: JSON.stringify({ p_token: token })
    })
      .then(function (r) { if (!r.ok) { throw new Error('http'); } return r.json(); })
      .then(function (res) {
        if (res && res.ok) {
          titleEl.textContent = 'You have been unsubscribed';
          textEl.textContent = 'You will not receive any more newsletters from us. Changed your mind? You can sign up again at any time on our newsletter page.';
          btn.hidden = true;
        } else {
          titleEl.textContent = "This link isn't valid";
          textEl.textContent = 'It may have expired. Please use the link in a recent email, or write to us and we will remove you.';
          btn.hidden = true;
        }
      })
      .catch(function () { extraEl.textContent = 'Something went wrong. Please check your connection and click the button again.'; btn.disabled = false; });
  });
})();
</script>
"""


def _newsletter_fill(body):
    return (body
            .replace("__FREE_UNTIL__", NEWSLETTER_FREE_UNTIL)
            .replace("__CONSENT__", NEWSLETTER_CONSENT_TEXT)
            .replace("__MARKETING__", NEWSLETTER_MARKETING_TEXT)
            .replace("__FN__", json.dumps(NEWSLETTER_FN_URL))
            .replace("__SB__", json.dumps(SUPABASE_URL))
            .replace("__KEY__", json.dumps(SUPABASE_ANON_KEY)))


def _newsletter_shell(title, description, canonical_path, body, private=False):
    # The confirm/unsubscribe pages carry a secret code in their address. They must NOT load Google
    # Analytics (it would record that address), must not be indexed, and must not leak it in a Referer header.
    if private:
        head_extra = '<meta name="robots" content="noindex, nofollow"/>\n  <meta name="referrer" content="no-referrer"/>'
    else:
        head_extra = f'<link rel="canonical" href="{BASE_URL}/{canonical_path}"/>\n  {ga_snippet()}'
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{title} — {SITE_NAME}</title>
  <meta name="description" content="{description}"/>
  {head_extra}
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,400;0,700;0,900;1,400&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="assets/css/style.css?v={ASSET_VERSION}"/>
</head>
<body>
{header_block(active="newsletter")}

<main id="main">
{_newsletter_fill(body)}
</main>

{footer_block()}
</body>
</html>'''


def build_newsletter():
    write(os.path.join(ROOT, "newsletter.html"), _newsletter_shell(
        "Newsletter",
        "Get the King Musah Media weekly or monthly newsletter by email. Free until " + NEWSLETTER_FREE_UNTIL + ".",
        "newsletter", NEWSLETTER_PAGE_BODY))


def build_newsletter_confirm():
    write(os.path.join(ROOT, "newsletter-confirm.html"), _newsletter_shell(
        "Confirm your subscription", "Confirm your King Musah Media newsletter subscription.",
        "newsletter-confirm", NEWSLETTER_CONFIRM_BODY, private=True))


def build_newsletter_unsubscribe():
    write(os.path.join(ROOT, "newsletter-unsubscribe.html"), _newsletter_shell(
        "Unsubscribe", "Unsubscribe from the King Musah Media newsletter.",
        "newsletter-unsubscribe", NEWSLETTER_UNSUBSCRIBE_BODY, private=True))


# ---------------------------------------------------------------- topics (pages for subjects that keep recurring)
TOPICS = {}   # filled by compute_topics(); maps a topic's web name to {"label": ..., "stories": [...]}


def topic_slug(tag):
    return re.sub(r"[^a-z0-9]+", "-", str(tag).lower()).strip("-")


def compute_topics(articles):
    """A topic page is only made when at least TOPIC_MIN_STORIES stories share the tag, so we never
    publish thin, near-empty pages."""
    found = {}
    for a in articles:
        for tag in a.get("tags", []) or []:
            slug = topic_slug(tag)
            if not slug:
                continue
            entry = found.setdefault(slug, {"label": str(tag).strip(), "stories": []})
            if a not in entry["stories"]:
                entry["stories"].append(a)
    return {k: v for k, v in found.items() if len(v["stories"]) >= TOPIC_MIN_STORIES}


def _simple_page(title, description, canonical, body, articles, depth="", active="", noindex=False, ads=True):
    if noindex:
        head_extra = '<meta name="robots" content="noindex, follow"/>'
    else:
        head_extra = f'<link rel="canonical" href="{BASE_URL}/{canonical}"/>'
    ticker = ticker_block(articles, depth=depth)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{title} — {SITE_NAME}</title>
  <meta name="description" content="{description}"/>
  {head_extra}
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,400;0,700;0,900;1,400&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="{depth}assets/css/style.css?v={ASSET_VERSION}"/>
  {ga_snippet()}
  {adsense_snippet() if ads else ""}
</head>
<body>
{header_block(depth=depth, active=active)}
{ticker}

<main id="main">
{body}
</main>

{footer_block(depth=depth)}
</body>
</html>'''


def build_topics(articles):
    top_pad = "150px" if any(is_breaking_now(a) for a in articles) else "130px"
    for slug, t in TOPICS.items():
        label = t["label"]
        cards = "\n".join(story_card(a, depth="../") for a in t["stories"])
        body = f'''<section class="sec" style="padding-top:{top_pad}">
  <div class="sec-header"><div class="sec-header-text"><span class="sec-tag">Topic</span><h2 class="sec-title">{label}</h2><p class="sec-sub">{len(t["stories"])} stories on {label}, newest first. <a href="../topics.html">Browse all topics</a></p></div></div>
  <div class="story-grid">
{cards}
  </div>
</section>'''
        write(os.path.join(ROOT, "topic", f"{slug}.html"), _simple_page(
            f"{label} — Topic", f"Stories about {label} from {SITE_NAME}.", f"topic/{slug}.html",
            body, articles, depth="../"))

    ordered = sorted(TOPICS.items(), key=lambda kv: (-len(kv[1]["stories"]), kv[1]["label"].lower()))
    pills = "".join(
        f'<a class="cat-pill" href="topic/{slug}.html">{t["label"]} <span class="topic-count">{len(t["stories"])}</span></a>'
        for slug, t in ordered
    ) or '<p class="empty-state" style="color:var(--text-faint)">Topics will appear here as we cover subjects in depth.</p>'
    body = f'''<section class="sec" style="padding-top:{top_pad}">
  <div class="sec-header"><div class="sec-header-text"><span class="sec-tag">Browse</span><h2 class="sec-title">Topics</h2><p class="sec-sub">The subjects we keep following. Choose one to see every story on it.</p></div></div>
  <div class="cat-pills">{pills}</div>
</section>'''
    write(os.path.join(ROOT, "topics.html"), _simple_page(
        "Topics", f"Browse {SITE_NAME} stories by topic.", "topics.html", body, articles))


# ---------------------------------------------------------------- search
SEARCH_BODY = r"""
<section class="sec" style="padding-top:__PAD__">
  <div class="sec-header"><div class="sec-header-text"><span class="sec-tag">Search</span><h2 class="sec-title">Search our stories</h2><p class="sec-sub">Type a name, place or subject. Press Enter or tap Search.</p></div></div>
  <form class="search-form" id="s-form" role="search" novalidate>
    <input id="s-input" type="search" placeholder="e.g. Karamoja, parliament, Cranes" autocomplete="off" aria-label="Search stories" />
    <button type="submit" class="submit-btn" style="border:0;cursor:pointer;font:inherit;font-weight:600">Search</button>
  </form>
  <p class="search-info" id="s-info" aria-live="polite"></p>
  <div class="search-results" id="s-results"></div>
  <p class="nl-hint"><a href="topics">Browse by topic</a> &middot; <a href="stories/">All stories</a></p>
</section>
<script>
(function () {
  var input = document.getElementById('s-input');
  var form = document.getElementById('s-form');
  var info = document.getElementById('s-info');
  var out = document.getElementById('s-results');
  var data = null, timer = null, failed = false;

  function norm(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  }
  function fmtDate(iso) {
    try { return new Date(iso + 'T00:00:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }); }
    catch (e) { return ''; }
  }
  function clear() { while (out.firstChild) { out.removeChild(out.firstChild); } }

  function run(query) {
    clear();
    var words = norm(query).split(/\s+/).filter(Boolean);
    if (!words.length) { info.textContent = ''; return; }
    if (failed) { info.textContent = 'Search is not available right now. Please try again later.'; return; }
    if (!data) { info.textContent = 'Loading\u2026'; return; }
    var hits = [];
    data.forEach(function (item) {
      var title = norm(item.t), tags = norm((item.g || []).join(' ')), ex = norm(item.e), cat = norm(item.c);
      var score = 0;
      for (var i = 0; i < words.length; i++) {
        var w = words[i];
        if (title.indexOf(w) !== -1) { score += 3; }
        else if (tags.indexOf(w) !== -1) { score += 2; }
        else if (ex.indexOf(w) !== -1 || cat.indexOf(w) !== -1) { score += 1; }
        else { return; }                       // every word must match somewhere
      }
      hits.push({ item: item, score: score });
    });
    hits.sort(function (a, b) { return b.score - a.score || (a.item.d < b.item.d ? 1 : -1); });
    info.textContent = hits.length
      ? hits.length + (hits.length === 1 ? ' story found' : ' stories found') + (hits.length > 40 ? ' (showing the best 40)' : '')
      : 'No stories found. Try fewer or different words.';
    hits.slice(0, 40).forEach(function (h) {
      var it = h.item;
      var box = document.createElement('article'); box.className = 'search-item';
      var a = document.createElement('a'); a.href = it.u; a.textContent = it.t;
      var meta = document.createElement('div'); meta.className = 'search-meta'; meta.textContent = it.c + ' \u00b7 ' + fmtDate(it.d);
      var p = document.createElement('p'); p.textContent = it.e;
      box.appendChild(a); box.appendChild(meta); box.appendChild(p); out.appendChild(box);
    });
  }

  fetch('search-index.json?v=__V__')
    .then(function (r) { if (!r.ok) { throw new Error('http'); } return r.json(); })
    .then(function (j) { data = j; run(input.value); })
    .catch(function () { failed = true; info.textContent = 'Search is not available right now. Please try again later.'; });

  input.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(function () { run(input.value); }, 150); });
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    run(input.value);
    try { history.replaceState(null, '', input.value.trim() ? '?q=' + encodeURIComponent(input.value.trim()) : window.location.pathname); } catch (x) {}
  });

  var start = new URLSearchParams(window.location.search).get('q');
  if (start) { input.value = start; }
})();
</script>
"""


def build_search(articles):
    index = [
        {
            "t": a["title"],
            "u": f"stories/{a['slug']}",
            "c": CATEGORIES.get(a["category"], a["category"]),
            "d": a["date"],
            "e": a.get("excerpt", ""),
            "g": a.get("tags", []) or [],
        }
        for a in sorted(articles, key=lambda x: x["date"], reverse=True)
    ]
    write(os.path.join(ROOT, "search-index.json"), json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    top_pad = "150px" if any(is_breaking_now(a) for a in articles) else "130px"
    body = SEARCH_BODY.replace("__PAD__", top_pad).replace("__V__", ASSET_VERSION)
    write(os.path.join(ROOT, "search.html"), _simple_page(
        "Search", f"Search all {SITE_NAME} stories.", "search.html", body, articles, noindex=True, ads=False))


# ---------------------------------------------------------------- channel cards (only shown once a link is filled in above)
def extra_platform_cards():
    cards = []
    if TELEGRAM_CHANNEL_URL:
        cards.append(
            f'<a href="{TELEGRAM_CHANNEL_URL}" target="_blank" rel="noopener" class="platform"><div class="platform-icon" style="background:#229ED9">&#9992;</div><div><h4>Telegram</h4><p>Our news channel</p></div></a>')
    if WHATSAPP_CHANNEL_URL:
        cards.append(
            f'<a href="{WHATSAPP_CHANNEL_URL}" target="_blank" rel="noopener" class="platform"><div class="platform-icon" style="background:#25D366">&#128226;</div><div><h4>WhatsApp Channel</h4><p>Follow for daily headlines</p></div></a>')
    return "\n    ".join(cards)


# ---------------------------------------------------------------- authors, trust pages, corrections
import html as _html

SOCIAL_PROFILES = [
    "https://www.youtube.com/@kingmusahmedia",
    "https://x.com/KingMusahMedia",
    "https://www.facebook.com/profile.php?id=100082996675651",
    "https://www.instagram.com/king_musah_media",
    "https://linkedin.com/company/king-musah-media",
]
STANDARDS_UPDATED = "November 2026"
AUTHORS = {}         # web name -> {"name", "slug", "role", "bio", "photo", "links"}   (from data/authors.json)
AUTHOR_STORIES = {}  # web name -> that author's stories, newest first (only authors who have a profile)


def esc(text):
    return _html.escape(str(text), quote=True)


def photo_credit_html(a):
    """The credit line under a story's main picture: who took it, where it came from, its licence, and whether it
    is only an illustration. Nothing is shown unless the story has a credit. Links are only used for secure web
    addresses, and every piece of text is escaped."""
    credit = str(a.get("image_credit") or "").strip()
    if not credit:
        return ""

    def link(url, text):
        url = str(url or "").strip()
        if url.startswith("https://") and " " not in url and '"' not in url and "<" not in url:
            return f'<a href="{esc(url)}" target="_blank" rel="noopener nofollow">{esc(text)}</a>'
        return esc(text)

    parts = []
    if a.get("image_illustrative"):
        parts.append("Illustrative image.")
    parts.append(f"Photo: {link(a.get('image_credit_url'), credit)}")
    licence = str(a.get("image_license") or "").strip()
    if licence:
        parts.append(f"&middot; {link(a.get('image_license_url'), licence)}")
    return '<p class="photo-credit">' + " ".join(parts) + "</p>"


def safe_json(obj):
    """JSON for a <script type="application/ld+json"> block (cannot be closed early by the data)."""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def load_authors():
    AUTHORS.clear()
    try:
        with open(os.path.join(ROOT, "data", "authors.json"), encoding="utf-8") as f:
            raw = json.load(f)
    except Exception:
        return
    if not isinstance(raw, list):
        return
    for r in raw:
        if not isinstance(r, dict) or not str(r.get("name", "")).strip():
            continue
        name = str(r["name"]).strip()
        slug = topic_slug(r.get("slug") or name)
        if not slug:
            continue
        photo = str(r.get("photo", "")).strip()
        if not (photo and re.fullmatch(r"[\w.-]+", photo) and os.path.isfile(os.path.join(ROOT, "assets", "authors", photo))):
            photo = ""
        links = r.get("links") if isinstance(r.get("links"), dict) else {}
        AUTHORS[slug] = {
            "name": name, "slug": slug, "role": str(r.get("role", "")).strip(), "bio": str(r.get("bio", "")).strip(),
            "photo": photo, "links": {k: v for k, v in links.items() if isinstance(v, str) and v.startswith("https://")},
        }


def author_of(a):
    return AUTHORS.get(topic_slug(a.get("author", "")))


def compute_author_pages(articles):
    AUTHOR_STORIES.clear()
    for a in sorted(articles, key=lambda x: x["date"], reverse=True):
        au = author_of(a)
        if au:
            AUTHOR_STORIES.setdefault(au["slug"], []).append(a)


def avatar_html(a, depth="", tag="div", cls="author-avatar"):
    """The author's photo if they have one, otherwise their initials in a coloured circle."""
    au = author_of(a)
    if au and au["photo"]:
        return f'<img class="{cls} avatar-img" src="{depth}assets/authors/{au["photo"]}" alt="" width="38" height="38" loading="lazy" decoding="async"/>'
    return f'<{tag} class="{cls}" aria-hidden="true">{initials(a["author"])}</{tag}>'


def byline_name_html(a, depth="../"):
    au = author_of(a)
    if au and au["slug"] in AUTHOR_STORIES:
        return f'<a class="byline-name" href="{depth}author/{au["slug"]}.html">{esc(a["author"])}</a>'
    return f'<div class="byline-name">{esc(a["author"])}</div>'


def author_jsonld(a):
    au = author_of(a)
    person = {"@type": "Person", "name": a["author"]}
    if au and au["slug"] in AUTHOR_STORIES:
        person["url"] = f"{BASE_URL}/author/{au['slug']}.html"
    return safe_json(person)


def org_jsonld():
    return safe_json({
        "@context": "https://schema.org", "@type": "NewsMediaOrganization", "name": SITE_NAME, "url": f"{BASE_URL}/index.html",
        "logo": f"{BASE_URL}/assets/favicon-192.png", "foundingDate": "2020", "email": CONTACT_EMAIL, "sameAs": SOCIAL_PROFILES,
        "publishingPrinciples": f"{BASE_URL}/standards.html", "ethicsPolicy": f"{BASE_URL}/standards.html",
        "correctionsPolicy": f"{BASE_URL}/corrections.html", "actionableFeedbackPolicy": f"{BASE_URL}/standards.html",
    })


# ---- corrections shown at the top of a story
def corrections_for(a):
    out = []
    for c in a.get("corrections", []) or []:
        if isinstance(c, dict) and str(c.get("note", "")).strip():
            out.append({"date": str(c.get("date", ""))[:10], "note": str(c["note"]).strip()})
    return out


def _nice_date(iso):
    try:
        return fmt_date(iso)
    except Exception:
        return esc(iso)


def corrections_html(a):
    items = corrections_for(a)
    if not items:
        return ""
    rows = "".join(f'<p><strong>Correction, {_nice_date(c["date"])}:</strong> {esc(c["note"])}</p>' for c in items)
    return f'<aside class="correction-box" role="note">{rows}</aside>'


# ---- the pages
def _prose_page(title, tag, sub, inner, canonical, articles, description):
    pad = "150px" if any(is_breaking_now(a) for a in articles) else "130px"
    body = f'''<section class="sec" style="padding-top:{pad}">
  <div class="sec-header"><div class="sec-header-text"><span class="sec-tag">{tag}</span><h1 class="sec-title">{title}</h1><p class="sec-sub">{sub}</p></div></div>
  <div class="prose">
{inner}
  </div>
</section>'''
    write(os.path.join(ROOT, canonical), _simple_page(title, description, canonical, body, articles))


def _team_cards(depth=""):
    cards = []
    for slug, au in sorted(AUTHORS.items(), key=lambda kv: kv[1]["name"].lower()):
        if slug not in AUTHOR_STORIES:
            continue
        pic = (f'<img class="author-avatar avatar-img big-avatar" src="{depth}assets/authors/{au["photo"]}" alt="" loading="lazy" decoding="async"/>'
               if au["photo"] else f'<div class="author-avatar big-avatar" aria-hidden="true">{initials(au["name"])}</div>')
        n = len(AUTHOR_STORIES[slug])
        cards.append(f'<a class="author-card" href="{depth}author/{slug}.html">{pic}<h3>{esc(au["name"])}</h3>'
                     f'<p class="author-role">{esc(au["role"]) or "Contributor"}</p><p class="author-count">{n} {"story" if n == 1 else "stories"}</p></a>')
    return "\n".join(cards)


def build_trust_pages(articles):
    team = _team_cards()
    team_block = f'<h3>Our newsroom</h3>\n<div class="author-grid">\n{team}\n</div>\n<p><a href="authors.html">See everyone who writes for us</a></p>' if team else ""
    socials = " &middot; ".join(f'<a href="{u}" target="_blank" rel="noopener">{n}</a>' for n, u in
                                (("YouTube", SOCIAL_PROFILES[0]), ("X", SOCIAL_PROFILES[1]), ("Facebook", SOCIAL_PROFILES[2]), ("Instagram", SOCIAL_PROFILES[3]), ("LinkedIn", SOCIAL_PROFILES[4])))
    cats = ", ".join(f'<a href="category/{k}.html">{v}</a>' for k, v in CATEGORIES.items())

    _prose_page("About King Musah Media", "About", "Ugandan news, told in English and Luganda.", f'''
<p>King Musah Media is a Ugandan news outlet, founded in 2020. We report news, politics, entertainment, sports and business from Uganda, and bring you the world's biggest stories in our International section.</p>
<h3>What we cover</h3>
<p>{cats}. Many of our stories are in both English and Luganda.</p>
<h3>How we work</h3>
<p>An editor reviews every story before it is published. We name our sources, we correct our mistakes in public, and we are open about how we use technology, including AI. Please read our <a href="standards.html">editorial standards</a> and our <a href="corrections.html">corrections policy</a>.</p>
{team_block}
<h3>How we are funded</h3>
<p>We are funded by advertising, and we plan to add paid newsletter subscriptions and sponsorship from businesses. Sponsored content will always be clearly labelled, and no advertiser or sponsor decides what we report.</p>
<h3>Contact us</h3>
<ul>
  <li>Email: <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a></li>
  <li>Have a story? <a href="submit.html">Send it to us</a>, or <a href="{WHATSAPP_TIP_URL}" target="_blank" rel="noopener">message us on WhatsApp</a>.</li>
  <li>Find us on {socials}.</li>
</ul>''', "about.html", articles, f"About {SITE_NAME}: who we are, what we cover, how we work and how we are funded.")

    _prose_page("Editorial standards", "Our principles", f"How we decide what to publish, and how we put things right. Last updated {STANDARDS_UPDATED}.", f'''
<h3>Accuracy and verification</h3>
<p>We aim to be accurate before we are first. We check facts against reliable sources, and an editor reviews every story before it is published. When we are not sure of something, we say so or leave it out.</p>
<h3>Sources and attribution</h3>
<p>We name our sources wherever we can. When a story is based on another outlet's reporting, we say so and link to the original report. We may protect the identity of a source who could be harmed by being named, and we will say when we have done so.</p>
<h3>How we use AI</h3>
<p>We use AI tools to help draft some stories, especially short summaries of international news from outlets such as BBC News, and to suggest headlines. A person always reads and approves an AI-assisted draft before it is published, and stories based on another outlet's reporting say so. We do not use AI to invent quotes, people or events.</p>
<h3>Independence, advertising and sponsorship</h3>
<p>Advertisers and sponsors do not decide what we report or how we report it. Paid or sponsored content will always be clearly labelled so you can tell it apart from our reporting.</p>
<h3>Fairness and right of reply</h3>
<p>We try to give people and organisations we report on a fair chance to respond. If you think we have treated you unfairly, please tell us.</p>
<h3>Reader comments and submissions</h3>
<p>Comments are reviewed before they appear, and we may reject or remove comments that are abusive, unlawful or spam. Stories sent in by readers are checked before we use them.</p>
<h3>Corrections and complaints</h3>
<p>If we get something wrong we correct it quickly and say so. Read our <a href="corrections.html">corrections policy</a>. To report an error or make a complaint, email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a> with the link to the story and what you think is wrong. We will look into it and reply.</p>''',
                "standards.html", articles, f"The editorial standards of {SITE_NAME}: accuracy, sources, our use of AI, independence, fairness, comments and corrections.")

    log = sorted(((c, a) for a in articles for c in corrections_for(a)), key=lambda x: x[0]["date"], reverse=True)
    items = "\n".join(f'<li><a href="stories/{a["slug"]}.html">{a["title"]}</a><br/><strong>{_nice_date(c["date"])}:</strong> {esc(c["note"])}</li>' for c, a in log)
    log_html = f'<ul class="corrections-log">\n{items}\n</ul>' if items else "<p>We have not had to publish any corrections yet. When we do, they will be listed here, newest first.</p>"
    _prose_page("Corrections", "Our principles", "When we get something wrong, we say so.", f'''
<h3>Our policy</h3>
<p>If we publish something that is wrong, we correct it as soon as we can. We add a note at the top of the story that says what was wrong and when it was corrected, and we list it on this page. We do not quietly change a published story to hide a mistake. Small typing mistakes may be fixed without a note.</p>
<h3>Report an error</h3>
<p>Email <a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a> with the link to the story and what you think is wrong. Please see our <a href="standards.html">editorial standards</a> too.</p>
<h3>Corrections log</h3>
{log_html}''', "corrections.html", articles, f"Corrections published by {SITE_NAME}, newest first, and how to report an error.")

    _prose_page("Our writers", "People", "The people behind the stories.", f'<div class="author-grid">\n{team}\n</div>' if team else "<p>Profiles of our writers will appear here soon.</p>",
                "authors.html", articles, f"The writers and editors of {SITE_NAME}.")

    top_pad = "150px" if any(is_breaking_now(a) for a in articles) else "130px"
    for slug, stories in AUTHOR_STORIES.items():
        au = AUTHORS[slug]
        pic = (f'<img class="author-avatar avatar-img big-avatar" src="../assets/authors/{au["photo"]}" alt="{esc(au["name"])}" decoding="async"/>'
               if au["photo"] else f'<div class="author-avatar big-avatar" aria-hidden="true">{initials(au["name"])}</div>')
        names = {"x": "X", "facebook": "Facebook", "linkedin": "LinkedIn", "instagram": "Instagram", "website": "Website"}
        links = " &middot; ".join(f'<a href="{esc(u)}" target="_blank" rel="noopener nofollow">{names.get(k, esc(k.title()))}</a>' for k, u in au["links"].items())
        cards = "\n".join(story_card(a, depth="../") for a in stories)
        person = {"@context": "https://schema.org", "@type": "Person", "name": au["name"], "url": f"{BASE_URL}/author/{slug}.html",
                  "worksFor": {"@type": "NewsMediaOrganization", "name": SITE_NAME, "url": f"{BASE_URL}/index.html"}}
        if au["role"]:
            person["jobTitle"] = au["role"]
        if au["bio"]:
            person["description"] = au["bio"]
        if au["photo"]:
            person["image"] = f"{BASE_URL}/assets/authors/{au['photo']}"
        if au["links"]:
            person["sameAs"] = list(au["links"].values())
        body = f'''<section class="sec" style="padding-top:{top_pad}">
  <div class="author-hero">
    {pic}
    <div>
      <span class="sec-tag">Author</span>
      <h1 class="sec-title">{esc(au["name"])}</h1>
      {f'<p class="author-role">{esc(au["role"])}</p>' if au["role"] else ""}
      {f'<p class="author-bio">{esc(au["bio"])}</p>' if au["bio"] else ""}
      {f'<p class="author-links">{links}</p>' if links else ""}
    </div>
  </div>
  <div class="sec-header"><div class="sec-header-text"><h2 class="sec-title" style="font-size:1.3rem">{len(stories)} {"story" if len(stories) == 1 else "stories"} by {esc(au["name"])}</h2></div></div>
  <div class="story-grid">
{cards}
  </div>
</section>
<script type="application/ld+json">{safe_json(person)}</script>'''
        write(os.path.join(ROOT, "author", f"{slug}.html"), _simple_page(
            f"{au['name']}, author", f"Stories by {au['name']} at {SITE_NAME}.", f"author/{slug}.html", body, articles, depth="../"))


# ---------------------------------------------------------------- newsletter editions: story feed, edition page, archive
def build_edition_feed(articles):
    """A small public list of stories that the edition builder reads (newest first). It carries the right photo
    file for each story, so newsletters never guess a photo address."""
    items = []
    for a in sorted(articles, key=lambda x: x["date"], reverse=True)[:500]:
        slug = a["slug"]
        info, ext, img = RESIZED.get(slug), resolve_image_ext(slug), ""
        if info:
            best = {w: rel for w, rel in info["variants"]}
            img = best.get(800) or best.get(480) or best.get(1200) or (f"assets/images/{slug}.{ext}" if ext else "")
        elif ext:
            img = f"assets/images/{slug}.{ext}"
        items.append({"s": slug, "t": a["title"], "c": a["category"], "l": a.get("language", "en"), "a": a.get("author", ""),
                      "d": a["date"], "e": a.get("excerpt", ""), "i": img, "f": 1 if a.get("featured") else 0})
    write(os.path.join(ROOT, "edition-feed.json"), json.dumps(items, ensure_ascii=False, separators=(",", ":")))


EDITION_PAGE_BODY = r"""
<section class="ed-wrap">
  <header class="ed-masthead">
    <img class="ed-logo" src="assets/email-logo.png" alt="King Musah Media" width="120" height="104"/>
    <div class="ed-kind" id="ed-kind">The Newsletter</div>
    <h1 class="ed-title" id="ed-title">Loading&hellip;</h1>
    <div class="ed-date" id="ed-date"></div>
  </header>
  <p class="ed-status" id="ed-status" role="status"></p>
  <div id="ed-root" hidden></div>
  <noscript><p class="nl-hint">Please turn on JavaScript to read the edition.</p></noscript>
</section>
<script>
(function () {
  var SB = __SB__, KEY = __KEY__, SITE = 'https://kmvtechug.app/media/';
  var params = new URLSearchParams(window.location.search);
  var slug = params.get('i') || '', token = params.get('t') || '';
  var statusEl = document.getElementById('ed-status'), root = document.getElementById('ed-root');

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) { e.className = cls; } if (text !== undefined) { e.textContent = text; } return e; }
  function safeSite(u) { return (typeof u === 'string' && u.indexOf(SITE) === 0) ? u : ''; }
  function say(text) { statusEl.textContent = text; }
  function rpc(name, args) {
    return fetch(SB + '/rest/v1/rpc/' + name, { method: 'POST', headers: { 'Content-Type': 'application/json', 'apikey': KEY, 'Authorization': 'Bearer ' + KEY }, body: JSON.stringify(args) })
      .then(function (r) { if (!r.ok) { throw new Error('http'); } return r.json(); });
  }
  function link(it, medium) {
    return SITE + 'stories/' + encodeURIComponent(String(it.slug || '')) + '?utm_source=newsletter&utm_medium=' + medium + '&utm_campaign=' + encodeURIComponent(slug);
  }
  function paragraphs(text, cls) {
    var box = el('div', cls || 'ed-text');
    String(text || '').split(/\n\s*\n/).forEach(function (p) { if (p.trim()) { box.appendChild(el('p', '', p.trim())); } });
    return box;
  }
  function item(it, full, big) {
    var a = el('article', 'ed-item' + (big ? ' ed-lead' : ''));
    var img = full ? safeSite(it.image) : '';
    if (img) { var im = el('img', 'ed-photo'); im.src = img; im.alt = ''; im.loading = big ? 'eager' : 'lazy'; a.appendChild(im); }
    var h = el('h3', 'ed-headline'); var l = el('a', '', String(it.title || '')); l.href = link(it, 'web-edition'); h.appendChild(l); a.appendChild(h);
    if (full && (it.author || it.date)) { a.appendChild(el('div', 'ed-meta', [it.author, it.date].filter(Boolean).join(' \u00b7 '))); }
    if (full && it.excerpt) { a.appendChild(el('p', 'ed-ex', String(it.excerpt))); }
    return a;
  }
  function section(title, items, full) {
    var s = el('section', 'ed-section'); s.appendChild(el('h2', 'ed-section-title', title));
    var list = el('div', 'ed-list'); items.forEach(function (it) { list.appendChild(item(it, full, false)); }); s.appendChild(list); return s;
  }
  function when(iso) {
    try { return new Date(iso).toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Africa/Kampala' }); } catch (e) { return ''; }
  }

  function render(res) {
    if (!res || !res.ok) {
      document.getElementById('ed-title').textContent = res && res.code === 'invalid' ? "This link isn't valid" : "We can't find this edition";
      say(res && res.code === 'invalid'
        ? 'Please use the button in your newsletter email, or subscribe on our newsletter page.'
        : 'It may not have been published yet. See all editions on our archive page.');
      return;
    }
    var c = res.content || {}, full = res.access === 'full';
    document.title = String(res.title || 'Edition') + ' \u2014 King Musah Media';
    var kindName = res.kind === 'monthly' ? 'The Monthly Edition' : 'The Weekly Edition', kindEl = document.getElementById('ed-kind');
    kindEl.textContent = kindName;
    kindEl.hidden = String(res.title || '').toLowerCase().indexOf(kindName.toLowerCase()) === 0;   // the title already says it
    document.getElementById('ed-title').textContent = String(res.title || '');
    document.getElementById('ed-date').textContent = when(res.sentAt);
    say(res.name ? 'Hello, ' + res.name + '.' : '');
    root.textContent = '';

    if (!full) {
      var b = el('div', 'ed-banner');
      b.appendChild(el('strong', '', res.name ? 'You are reading the headlines. ' : 'This is the public preview. '));
      b.appendChild(document.createTextNode(res.name ? 'The full edition is for paying subscribers. ' : 'Subscribers read the full edition from the link in their email. '));
      var s = el('a', '', 'See how to subscribe'); s.href = 'newsletter'; b.appendChild(s); root.appendChild(b);
    }
    if (full && c.editorsNote) { var n = el('aside', 'ed-note'); n.appendChild(el('div', 'ed-note-label', "Editor's note")); n.appendChild(paragraphs(c.editorsNote)); root.appendChild(n); }
    if (c.lead && c.lead.title) { root.appendChild(item(c.lead, full, true)); }
    var cols = el('div', 'ed-columns');
    (c.sections || []).forEach(function (sec) { if (sec && sec.items && sec.items.length) { cols.appendChild(section(String(sec.title || ''), sec.items, full)); } });
    root.appendChild(cols);
    if (full && c.analysis && c.analysis.body) { var an = el('section', 'ed-analysis'); an.appendChild(el('h2', 'ed-section-title', String(c.analysis.title || 'Analysis'))); an.appendChild(paragraphs(c.analysis.body)); root.appendChild(an); }
    if (c.luganda && c.luganda.length) { root.appendChild(section('Luganda', c.luganda, full)); }
    var f = el('p', 'ed-foot'); var arch = el('a', '', 'All editions'); arch.href = 'editions'; f.appendChild(arch); root.appendChild(f);
    root.hidden = false;
  }

  if (!/^[a-z0-9-]{3,60}$/.test(slug)) { render({ ok: false, code: 'not_found' }); return; }
  var call = /^[a-f0-9]{64}$/.test(token) ? rpc('get_edition', { p_slug: slug, p_token: token }) : rpc('get_edition_teaser', { p_slug: slug });
  call.then(render).catch(function () { document.getElementById('ed-title').textContent = 'We could not load this edition'; say('Please check your connection and try again in a moment.'); });
})();
</script>
"""

EDITIONS_PAGE_BODY = r"""
<section class="support-hero">
  <span class="sec-tag">Newsletter</span>
  <h1>Past editions</h1>
  <p>Every weekly and monthly edition we have sent. Subscribers read the full edition from the link in their email. Here you can see the headlines.</p>
</section>
<div class="submit-wrap">
  <p class="nl-hint" id="eds-status" role="status">Loading&hellip;</p>
  <ul class="eds-list" id="eds-list"></ul>
  <p class="nl-hint"><a href="newsletter">Subscribe to the newsletter</a></p>
</div>
<script>
(function () {
  var SB = __SB__, KEY = __KEY__;
  var status = document.getElementById('eds-status'), list = document.getElementById('eds-list');
  fetch(SB + '/rest/v1/rpc/list_editions', { method: 'POST', headers: { 'Content-Type': 'application/json', 'apikey': KEY, 'Authorization': 'Bearer ' + KEY }, body: '{}' })
    .then(function (r) { if (!r.ok) { throw new Error('http'); } return r.json(); })
    .then(function (rows) {
      if (!Array.isArray(rows) || !rows.length) { status.textContent = 'No editions have been sent yet. The first ones are on the way.'; return; }
      status.textContent = '';
      rows.forEach(function (r) {
        if (!/^[a-z0-9-]{3,60}$/.test(String(r.slug || ''))) { return; }
        var li = document.createElement('li'), a = document.createElement('a'), m = document.createElement('div');
        a.href = 'edition?i=' + encodeURIComponent(r.slug); a.textContent = String(r.title || r.slug);
        var d = ''; try { d = new Date(r.sentAt).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Africa/Kampala' }); } catch (e) { d = ''; }
        m.className = 'eds-meta'; m.textContent = (r.kind === 'monthly' ? 'Monthly Edition' : 'Weekly Edition') + (d ? ' \u00b7 ' + d : '');
        li.appendChild(a); li.appendChild(m); list.appendChild(li);
      });
    })
    .catch(function () { status.textContent = 'The list of editions is not available right now. Please try again later.'; });
})();
</script>
"""


def build_edition_pages():
    write(os.path.join(ROOT, "edition.html"), _newsletter_shell(
        "Newsletter edition", "Read a King Musah Media newsletter edition.", "edition", EDITION_PAGE_BODY, private=True))
    write(os.path.join(ROOT, "editions.html"), _newsletter_shell(
        "Past editions", "The weekly and monthly King Musah Media newsletter editions.", "editions", EDITIONS_PAGE_BODY))


def build_submit():
    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Send Us a Story — {SITE_NAME}</title>
  <meta name="description" content="Have a story from your community? Send it to the King Musah Media newsroom. Our editors review every submission."/>
  <link rel="canonical" href="{BASE_URL}/submit.html"/>
  <link href="https://fonts.googleapis.com/css2?family=Merriweather:ital,wght@0,400;0,700;0,900;1,400&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,300&display=swap" rel="stylesheet"/>
  <link rel="stylesheet" href="assets/css/style.css?v={ASSET_VERSION}"/>
  {ga_snippet()}
</head>
<body>
{header_block(active="submit")}

<main id="main">
<section class="support-hero">
  <span class="sec-tag">Reader Contributions</span>
  <h1>Send Us a Story</h1>
  <p>You are often the first to know what is happening in your community. If you have witnessed something that matters, tell us. Our editors read every submission, and the strongest stories are published with the credit you choose.</p>
</section>

<div class="submit-wrap">
  <div class="submit-card">
    <h2>Before you send</h2>
    <ul>
      <li>Tell us what happened, where, and when. Stick to facts we can check.</li>
      <li>Give us a phone number or WhatsApp. An editor will contact you to verify the story before anything is published. Your contact details are only used by our editors and are never published.</li>
      <li>Only send photos and videos you took yourself, or have permission to share.</li>
      <li>We may edit stories for length, clarity and accuracy, and we may decline stories we cannot verify.</li>
    </ul>
  </div>

  <div class="submit-card">
    <h2>What happens next</h2>
    <ol>
      <li>An editor reads your story.</li>
      <li>We contact you to confirm the details.</li>
      <li>If it is published, it is marked as a reader contribution, credited the way you asked: your full name, your first name and district, or anonymous.</li>
    </ol>
  </div>

  <div class="submit-cta">
    <a class="submit-btn" href="{SUBMIT_FORM_URL}" target="_blank" rel="noopener">Open the submission form</a>
  </div>
  <p class="submit-alt">Prefer WhatsApp? <a href="{WHATSAPP_TIP_URL}" target="_blank" rel="noopener">Send us your tip</a>. Photos and voice notes are welcome.</p>

  <details class="submit-frame-wrap">
    <summary>Or fill it in right here on this page</summary>
    <iframe class="submit-frame" src="{SUBMIT_FORM_EMBED_URL}" title="Story submission form" loading="lazy">Loading&hellip;</iframe>
  </details>
</div>
</main>

{footer_block()}
</body>
</html>'''
    write(os.path.join(ROOT, "submit.html"), html)


def main():
    articles = load_articles()
    build_resized_images()
    load_authors()
    TOPICS.clear()
    TOPICS.update(compute_topics(articles))
    compute_author_pages(articles)
    build_index(articles)
    build_archive(articles)
    for cat_key, cat_label in CATEGORIES.items():
        build_category(cat_key, cat_label, articles)
    for a in articles:
        build_article(a, articles)
    build_support()
    build_topics(articles)
    build_trust_pages(articles)
    build_search(articles)
    build_edition_feed(articles)
    build_submit()
    build_newsletter()
    build_newsletter_confirm()
    build_newsletter_unsubscribe()
    build_edition_pages()
    build_privacy_policy()
    build_terms_of_service()
    build_sitemap(articles)
    build_ads_txt()
    build_robots()
    print(f"\nDone. {len(articles)} articles built.")

    # Warn about story pages that exist on disk but are no longer in
    # articles.json — these are orphans left over from a removed/renamed
    # story and won't be linked from anywhere, but stay live if uploaded.
    current_slugs = {a["slug"] for a in articles}
    stories_dir = os.path.join(ROOT, "stories")
    if os.path.isdir(stories_dir):
        on_disk = {f[:-5] for f in os.listdir(stories_dir) if f.endswith(".html") and f != "index.html"}
        orphans = on_disk - current_slugs
        if orphans:
            print("\n\u26a0\ufe0f  ORPHANED STORY FILES (delete these from GitHub too):")
            for o in sorted(orphans):
                print(f"   stories/{o}.html")


if __name__ == "__main__":
    main()

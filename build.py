#!/usr/bin/env python3
"""
build.py — turns content/ into the static pages GitHub Pages serves.

    content/home.html        bio + project list on the home page
    content/posts/*.md       one file per post; the file name is the URL
                             (content/posts/career-faq.md -> tamvada.me/career-faq)
    content/projects.json    research projects -> tamvada.me/projects/<id>

Run:  python3 build.py        (needs: pip3 install markdown)

Everything it writes is generated — edit content/ and css/, not the output.
Hand-made sections (mementomori/, family-tree/) are left alone.
"""

import hashlib
import html
import json
import os
import re
import struct
import sys
from datetime import date, datetime, timezone
from email.utils import format_datetime

try:
    import markdown
except ImportError:
    sys.exit("build.py needs the markdown package:  pip3 install markdown")

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = "https://tamvada.me"
NAME = "Suhas Tamvada"
LOCATION = "San Jose, California"
DESCRIPTION = ("Suhas Tamvada, MTS on the platform team at Etched in San Jose, CA. Background in "
               "thermal and fluid sciences, from interfaces to energy transport to shipping products.")
DEK = ('Thermal and hardware engineer. Member of Technical Staff on the platform team at '
       '<a href="https://www.etched.com">Etched</a>, working on the hardware platform that '
       "Etched's AI chips run on.")
GA_ID = "G-0B0FKP0KQW"

GROUPS = [("thermals", "Thermals"), ("fluids", "Fluids"), ("misc", "Misc")]

# Top-level paths that a post slug must never take over.
RESERVED = {"assets", "content", "css", "projects", "mementomori", "family-tree",
            "feed.xml", "sitemap.xml", "index.html", "404.html"}

# Files/folders this script owns; cleaned and rewritten on every build.
MANIFEST = os.path.join(ROOT, ".build-manifest")

esc = html.escape


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


written = []


def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    written.append(path)


# ── Helpers ─────────────────────────────────────────────────────────────

def image_size(path):
    """(width, height) of a local JPEG/PNG, stdlib only. None if unknown."""
    full = os.path.join(ROOT, path.lstrip("/"))
    try:
        with open(full, "rb") as f:
            head = f.read(26)
            if head[:8] == b"\x89PNG\r\n\x1a\n":
                return struct.unpack(">II", head[16:24])
            if head[:2] != b"\xff\xd8":
                return None
            f.seek(2)
            while True:
                marker = f.read(2)
                if len(marker) < 2 or marker[0] != 0xFF:
                    return None
                length = struct.unpack(">H", f.read(2))[0]
                if marker[1] in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                                 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    h, w = struct.unpack(">xHH", f.read(5))
                    return w, h
                f.seek(length - 2, 1)
    except OSError:
        return None


def parse_post(filename):
    text = read(os.path.join("content", "posts", filename))
    meta = {}
    m = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        text = text[m.end():]
    text = re.sub(r"\A\s*#\s+.+\n", "", text)  # drop a leading H1; the title comes from meta
    slug = filename[:-3]
    if slug != slug.lower() or not re.fullmatch(r"[a-z0-9-]+", slug):
        sys.exit(f"Post file name must be lowercase-with-dashes: content/posts/{filename}")
    if slug in RESERVED:
        sys.exit(f"Post name '{slug}' clashes with an existing section of the site.")
    for key in ("title", "date"):
        if key not in meta:
            sys.exit(f"content/posts/{filename} is missing '{key}:' at the top.")
    body = markdown.markdown(text, extensions=["extra", "smarty", "sane_lists"],
                             output_format="html")
    return {
        "slug": slug,
        "title": meta["title"],
        "date": date.fromisoformat(meta["date"]),
        "description": meta.get("description", ""),
        "blurb": meta.get("blurb") or meta.get("description", ""),
        "old": meta.get("old", filename),
        "body": body,
    }


def long_date(d):
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def short_date(d):
    return d.strftime("%b %Y")


def pad(n):
    return f"{n:02d}"


# ── Page shell ──────────────────────────────────────────────────────────

def page(*, title, body, path, description=DESCRIPTION, og_type="website",
         css_version="", body_class=""):
    url = SITE + path
    full_title = title if title == NAME else f"{title} — {NAME}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="{og_type}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/img/prof_pic.jpg">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#faf9f6">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="/feed.xml">
<link rel="preload" href="/assets/fonts/newsreader-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/inter-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/ibm-plex-mono-400-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/css/style.css?v={css_version}">
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{GA_ID}');</script>
</head>
<body{f' class="{body_class}"' if body_class else ''}>
{body}
</body>
</html>
"""


def site_header(*, home=False):
    prefix = "" if home else "/"
    return f"""<header class="bar">
    <a class="brand" href="/">{NAME}</a>
    <nav aria-label="Sections">
      <a href="{prefix}#about">About</a>
      <a href="{prefix}#projects">Projects</a>
      <a href="{prefix}#writing">Writing</a>
      <a href="{prefix}#contact">Contact</a>
    </nav>
  </header>"""


def crumbs(items=()):
    if len(items) < 2:
        return ""
    parts = [
        f'<span class="crumb"><a href="{href}">{esc(label)}</a></span>'
        for label, href in items
    ]
    return '<nav class="crumbs mono" aria-label="Breadcrumb">' + "".join(parts) + "</nav>"


FOOTER = f"""<footer class="colophon mono">
    <span>© {NAME} · {LOCATION}</span>
    <span class="fl"><a href="mailto:suhas@tamvada.me">Email</a><a href="/feed.xml">RSS</a></span>
  </footer>"""


def index_row(*, href, num, title, blurb, meta, arrow="↗", external=False):
    extra = ' rel="noopener noreferrer"' if external else ""
    return (
        f'      <li><a class="row" href="{esc(href)}"{extra}>'
        f'<span class="num">{esc(num)}</span>'
        f'<span class="t">{esc(title)}</span>'
        f'<span class="d">{esc(blurb)}</span>'
        f'<span class="yr">{esc(meta)}</span>'
        f'<span class="ar">{arrow}</span>'
        f"</a></li>"
    )


# ── Pages ───────────────────────────────────────────────────────────────

def home(posts, v):
    rows = "\n".join(
        index_row(
            href=f"/{p['slug']}/",
            num=pad(i),
            title=p["title"],
            blurb=p["blurb"],
            meta=short_date(p["date"]),
            arrow="→",
        )
        for i, p in enumerate(posts, 1)
    )
    content = re.sub(r"<!--.*?-->\s*", "", read("content/home.html"), count=1, flags=re.S)
    body = f"""<div class="page">
  {site_header(home=True)}

  <div class="hero">
    <div>
      <span class="kicker mono">Personal site · tamvada.me</span>
      <h1>Suhas<br>Tamvada</h1>
      <p class="dek">{DEK}</p>
    </div>
    <figure class="portrait">
      <img src="/assets/img/prof_pic.jpg" width="300" height="400" alt="Portrait of Suhas Tamvada">
      <figcaption class="mono"><span>Portrait</span><span>San Jose</span></figcaption>
    </figure>
  </div>

  <div class="strip">
    <div><span class="mono">Now</span><p>MTS, Platform · Etched</p></div>
    <div><span class="mono">Previously</span><p>Tesla · Power electronics</p></div>
    <div><span class="mono">Education</span><p>PhD ME · Univ. of Florida</p></div>
    <div><span class="mono">Based in</span><p>San Jose, California</p></div>
  </div>

  <nav class="contact" id="contact" aria-label="Contact and social links">
    <span class="mono">Get in touch</span>
    <a class="primary" href="mailto:suhas@tamvada.me">suhas@tamvada.me <span class="ar">↗</span></a>
    <a href="https://github.com/suhastamvada" rel="me">GitHub <span class="ar">↗</span></a>
    <a href="https://x.com/SuhasTamvada" rel="me">X <span class="ar">↗</span></a>
    <a href="https://www.linkedin.com/in/suhastamvada/" rel="me">LinkedIn <span class="ar">↗</span></a>
    <a href="/feed.xml">RSS <span class="ar">↗</span></a>
  </nav>

{content.strip()}

  <section id="writing">
    <div class="sec-head"><h2>Writing</h2><span class="mono">03</span></div>
    <ul class="index writing">
{rows}
    </ul>
  </section>

  {FOOTER}
</div>"""
    write("index.html", page(title=NAME, body=body, path="/", css_version=v, body_class="home"))


def post_page(p, v):
    body = f"""<div class="page">
  {site_header()}
  {crumbs([("Writing", "/#writing"), (p["title"], f"/{p['slug']}/")])}
  <main class="sheet">
    <article class="essay">
      <header>
        <h1>{esc(p["title"])}</h1>
        <time datetime="{p["date"].isoformat()}">{long_date(p["date"])}</time>
      </header>
      <div class="prose">
{p["body"]}
      </div>
    </article>
  </main>
  {FOOTER}
</div>"""
    write(f"{p['slug']}/index.html",
          page(title=p["title"], body=body, path=f"/{p['slug']}/",
               description=p["description"] or DESCRIPTION, og_type="article", css_version=v))


def figure_html(src, alt):
    size = image_size(src)
    dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
    return (f'<figure class="plate"><a href="{src}">'
            f'<img src="{src}"{dims} alt="{esc(alt)}" loading="lazy" decoding="async"></a></figure>')


def project_page(p, v):
    tags = ", ".join(esc(t) for t in p.get("tech", []))
    links = [(x["label"], x["url"]) for x in p.get("papers", [])]
    if p.get("github"):
        links.append(("Code on GitHub", p["github"]))
    links_html = ""
    if links:
        links_html = ('<ul class="references">'
                      + "".join(f'<li><a href="{esc(u)}">{esc(l)}</a></li>' for l, u in links)
                      + "</ul>")
    imgs = p.get("images", [])
    first = figure_html(imgs[0], f'{p["name"]}, figure 1') if imgs else ""
    rest = "".join(figure_html(s, f'{p["name"]}, figure {i}') for i, s in enumerate(imgs[1:], 2))
    group_label = dict(GROUPS).get(p.get("group"), "")
    trail = [("Projects", "/projects/")]
    if group_label:
        trail.append((group_label, f"/projects/{p['group']}/"))
    trail.append((p["name"], f"/projects/{p['id']}/"))
    body = f"""<div class="page">
  {site_header()}
  {crumbs(trail)}
  <main class="sheet">
    <article class="project">
      <header>
        <h1>{esc(p["name"])}</h1>
        <p class="meta"><span>{esc(p.get("year", ""))}</span>{f"<span>{tags}</span>" if tags else ""}</p>
      </header>
      {first}
      <p class="lede">{esc(p.get("summary", ""))}</p>
      {links_html}
      {rest}
    </article>
  </main>
  {FOOTER}
</div>"""
    write(f"projects/{p['id']}/index.html",
          page(title=p["name"], body=body, path=f"/projects/{p['id']}/",
               description=p.get("blurb") or DESCRIPTION, css_version=v))


def project_rows(items):
    return "\n".join(
        index_row(
            href=f"/projects/{p['id']}/",
            num=pad(i),
            title=p["name"],
            blurb=p.get("blurb", ""),
            meta=p.get("year", ""),
        )
        for i, p in enumerate(items, 1)
    )


def project_index(projects, v):
    sections = []
    for n, (key, label) in enumerate(GROUPS, 1):
        items = [p for p in projects if p.get("group") == key]
        if items:
            sections.append(f"""<section>
    <div class="sec-head"><h2><a href="/projects/{key}/">{label}</a></h2><span class="mono">{pad(n)}</span></div>
    <ul class="index">
{project_rows(items)}
    </ul>
  </section>""")
    body = f"""<div class="page">
  {site_header()}
  <main class="sheet">
    <h1 class="page-title">Projects</h1>
    <p class="intro">Research from my undergrad, Master's, PhD and postdoc, plus a few side projects.</p>
    {chr(10).join(sections)}
  </main>
  {FOOTER}
</div>"""
    write("projects/index.html", page(title="Projects", body=body, path="/projects/", css_version=v))

    for key, label in GROUPS:
        items = [p for p in projects if p.get("group") == key]
        if not items:
            continue
        body = f"""<div class="page">
  {site_header()}
  {crumbs([("Projects", "/projects/"), (label, f"/projects/{key}/")])}
  <main class="sheet">
    <h1 class="page-title">{label}</h1>
    <section>
      <ul class="index">
{project_rows(items)}
      </ul>
    </section>
  </main>
  {FOOTER}
</div>"""
        write(f"projects/{key}/index.html",
              page(title=label, body=body, path=f"/projects/{key}/", css_version=v))


def not_found(v):
    body = f"""<div class="page">
  {site_header()}
  <main class="sheet">
    <h1 class="page-title">Nothing here</h1>
    <p class="intro">This page doesn't exist, or it moved. Everything is linked from the <a href="/">home page</a>.</p>
  </main>
  {FOOTER}
</div>"""
    write("404.html", page(title="Not found", body=body, path="/404.html", css_version=v))


# Old URLs (article.html?file=…, project.html?id=…, projects.html?group=…) keep working.
def redirect_page(target_expr, fallback="/"):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Moved — {NAME}</title>
<meta name="robots" content="noindex">
<script>
var q = new URLSearchParams(location.search);
var to = ({target_expr}) || '{fallback}';
location.replace(to + location.hash);
</script>
<noscript><meta http-equiv="refresh" content="0; url={fallback}"></noscript>
</head>
<body><p>This page moved. <a href="{fallback}">Continue to {NAME}</a>.</p></body>
</html>
"""


def redirects(posts):
    old_map = json.dumps({p["old"]: "/" + p["slug"] + "/" for p in posts})
    write("article.html", redirect_page(f"{old_map}[q.get('file')]"))
    write("project.html", redirect_page("q.get('id') && '/projects/' + encodeURIComponent(q.get('id')) + '/'", "/projects/"))
    write("projects.html", redirect_page("'/projects/' + (q.get('group') && q.get('group') !== 'all' ? encodeURIComponent(q.get('group')) + '/' : '')", "/projects/"))
    write("portfolio.html", redirect_page("'/'"))


def feed(posts):
    items = "\n".join(f"""    <item>
      <title>{esc(p["title"])}</title>
      <link>{SITE}/{p["slug"]}/</link>
      <guid>{SITE}/{p["slug"]}/</guid>
      <pubDate>{format_datetime(datetime(p["date"].year, p["date"].month, p["date"].day, tzinfo=timezone.utc))}</pubDate>
      <description>{esc(p["description"])}</description>
    </item>""" for p in posts)
    write("feed.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{NAME}</title>
    <link>{SITE}/</link>
    <description>Writing by {NAME} on engineering, science and everything in between.</description>
    <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>
{items}
  </channel>
</rss>
""")


def sitemap(posts, projects):
    paths = (["/"] + [f"/{p['slug']}/" for p in posts] + ["/projects/"]
             + [f"/projects/{k}/" for k, _ in GROUPS if any(p.get("group") == k for p in projects)]
             + [f"/projects/{p['id']}/" for p in projects] + ["/mementomori/"])
    urls = "\n".join(f"  <url><loc>{SITE}{p}</loc></url>" for p in paths)
    write("sitemap.xml", f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{urls}
</urlset>
""")


# ── Main ────────────────────────────────────────────────────────────────

def clean_previous():
    """Remove pages from the last build (e.g. a post that was renamed or deleted)."""
    if not os.path.exists(MANIFEST):
        return
    with open(MANIFEST) as f:
        for rel in f.read().split():
            full = os.path.join(ROOT, rel)
            if os.path.isfile(full):
                os.remove(full)
                d = os.path.dirname(full)
                while d != ROOT and os.path.isdir(d) and not os.listdir(d):
                    os.rmdir(d)
                    d = os.path.dirname(d)


def main():
    clean_previous()
    css_version = hashlib.sha1(open(os.path.join(ROOT, "css/style.css"), "rb").read()).hexdigest()[:8]

    posts = [parse_post(f) for f in os.listdir(os.path.join(ROOT, "content/posts")) if f.endswith(".md")]
    posts.sort(key=lambda p: p["date"], reverse=True)
    projects = json.loads(read("content/projects.json"))

    home(posts, css_version)
    for p in posts:
        post_page(p, css_version)
    project_index(projects, css_version)
    for p in projects:
        project_page(p, css_version)
    not_found(css_version)
    redirects(posts)
    feed(posts)
    sitemap(posts, projects)

    with open(MANIFEST, "w") as f:
        f.write("\n".join(sorted(written)) + "\n")
    print(f"Built {len(written)} files: {len(posts)} posts, {len(projects)} projects.")


if __name__ == "__main__":
    main()

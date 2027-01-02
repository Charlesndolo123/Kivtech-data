#!/usr/bin/env python3
"""Generate one reviewed KivTech article and prepare a pull request; never publish directly."""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.kivtechdatasolutions.co.ke"
REPO = "Charlesndolo123/Kivtech-data"
API_KEY = os.environ["OPENAI_API_KEY"]
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
CATEGORIES = {
    "data-bundles": ("Data Bundles & Offers", "blog/category/data-bundles/index.html"),
    "mobile-guides": ("Mobile Guides & Explainers", "blog/category/mobile-guides/index.html"),
    "technology": ("Technology & Digital Life", "blog/category/technology/index.html"),
    "kenya-guides": ("Kenya Digital & Local Guides", "blog/category/kenya-guides/index.html"),
}

def request_json(url, payload, headers):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=180) as response:
        return json.loads(response.read().decode())

def generate(existing, existing_slugs):
    prompt = f"""
Create ONE original, substantial, practical editorial article for KivTech Data Solutions' Kenyan audience.
Focus only on Bingwa Sokoni, mobile data bundles, mobile services, mobile internet use and practical Kenyan technology.
Avoid generic filler, promotional copy, unsupported current prices, invented USSD codes, fabricated policies or unverified claims.
Prefer evergreen explainers and actionable troubleshooting. If the topic depends on current facts you cannot verify, choose another evergreen topic.
Do not attribute routine procedural instructions to a company. Do not claim every offer is available to every line.
Do not invent KivTech product details. Mention KivTech only in a brief optional relevant service paragraph; never force a sales pitch.
Editorial style: independent, confident, clear, original, helpful, Kenyan context, no copied passages, no publication date in visible content.
Create a useful article of at least 900 words, with concrete examples and 5-8 substantive sections.
Avoid duplicating or closely overlapping these existing titles:
{json.dumps(existing, ensure_ascii=False)}
Return ONLY valid JSON with keys:
title (string), slug (lowercase hyphen slug), description (max 155 chars), category (one of {list(CATEGORIES)}),
intro (string), sections (array of objects with heading, paragraphs array, bullets array optional),
faqs (array of objects question, answer), related_slugs (array of 2-3 existing slugs from list where relevant),
editorial_notes (array of short notes explaining claims that need human attention).
No markdown fences. The HTML will be escaped and rendered by our template.
"""
    result = request_json(
        "https://api.openai.com/v1/chat/completions",
        {"model": MODEL, "temperature": 0.65, "response_format": {"type": "json_object"},
         "messages": [{"role": "system", "content": "You are a careful senior Kenyan technology editor. Never fabricate facts."},
                      {"role": "user", "content": prompt}]},
        {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    )
    return json.loads(result["choices"][0]["message"]["content"])

def esc(value):
    return html.escape(str(value), quote=True)

def make_article(a, today):
    title, slug = a["title"].strip(), a["slug"].strip()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError("Generated slug is not safe.")
    if len(a.get("description", "")) > 160 or len(a.get("description", "")) < 60:
        raise ValueError("Meta description length is outside the editorial range.")
    if a["category"] not in CATEGORIES:
        raise ValueError("Unknown category.")
    sections_html = []
    for section in a["sections"]:
        paragraphs = "".join(f"<p>{esc(p)}</p>" for p in section.get("paragraphs", []))
        bullets = section.get("bullets", [])
        if bullets:
            paragraphs += "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in bullets) + "</ul>"
        sections_html.append(f"<section><h2>{esc(section['heading'])}</h2>{paragraphs}</section>")
    faq_html = "".join(f"<div class=\"faq\"><h3>{esc(f['question'])}</h3><p>{esc(f['answer'])}</p></div>" for f in a["faqs"])
    faq_schema = [{"@type":"Question","name":f["question"],"acceptedAnswer":{"@type":"Answer","text":f["answer"]}} for f in a["faqs"]]
    url = f"{BASE}/blog/{slug}/"
    related = "".join(f'<a href="/blog/{esc(s)}/">{esc(s.replace("-", " ").title())}</a>' for s in a.get("related_slugs", [])[:3])
    category_name = CATEGORIES[a["category"]][0]
    article = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} | KivTech</title><meta name="description" content="{esc(a['description'])}"><meta name="robots" content="index,follow">
<link rel="canonical" href="{url}"><meta property="og:type" content="article"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(a['description'])}"><meta property="og:url" content="{url}">
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"Article","headline":title,"description":a["description"],"datePublished":today,"dateModified":today,"author":{"@type":"Organization","name":"KivTech Data Solutions"},"publisher":{"@type":"Organization","name":"KivTech Data Solutions"},"mainEntityOfPage":url}, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@type":"FAQPage","mainEntity":faq_schema}, ensure_ascii=False)}</script>
<link rel="stylesheet" href="/blog/blog.css"></head><body>
<div class="top"><div class="top-inner"><a class="brand" href="/">KivTech <span>Data Solutions</span></a><nav class="topnav" aria-label="Main navigation"><a href="/">Home</a><a href="/blog/">Blog</a><a href="/about.html">About</a><a href="/#offer-catalogue">Browse Offers</a></nav></div></div>
<main class="wrap"><div class="article-layout"><article class="article"><h1>{esc(title)}</h1><div class="meta">KivTech Data Solutions · {max(1, round(sum(len(p.split()) for s in a['sections'] for p in s.get('paragraphs', []))/200))} min read</div>
<p class="lead">{esc(a['intro'])}</p>{''.join(sections_html)}
<h2>Frequently asked questions</h2>{faq_html}
<div class="cta"><h2>Explore more practical guides</h2><p>Read more useful guides from KivTech Data Solutions.</p><a href="/blog/">Visit the KivTech Blog</a></div>
</article><aside class="sidebar"><div class="sidebox"><h3>Browse categories</h3>{''.join(f'<a href="/{path.rsplit("/",1)[0]}/">{esc(name)}</a>' for name,path in CATEGORIES.values())}</div><div class="sidebox"><h3>Related articles</h3>{related or '<a href="/blog/">Browse the latest articles</a>'}</div><div class="sidebox"><h3>About KivTech</h3><p>Practical guides on mobile connectivity and everyday technology in Kenya.</p><a href="/about.html">Learn about KivTech →</a><a href="/contact.html">Contact support</a></div></aside></div></main>
<footer class="footer"><div class="top-inner"><span>© {today[:4]} KivTech Data Solutions</span><span><a href="/">Home</a> · <a href="/blog/">Blog</a> · <a href="/privacy.html">Privacy</a> · <a href="/terms.html">Terms</a> · <a href="/contact.html">Contact</a></span></div></footer></body></html>"""
    return article

def card(a):
    category = CATEGORIES[a["category"]][0]
    slug = a["slug"]
    minutes = max(1, round(sum(len(p.split()) for s in a["sections"] for p in s.get("paragraphs", []))/200))
    return f'<article class="post"><span class="tag">{esc(category)}</span><h2><a href="/blog/{esc(slug)}/">{esc(a["title"])}</a></h2><p>{esc(a["description"])}</p><div class="meta">{minutes} min read</div><a class="read" href="/blog/{esc(slug)}/">Read article →</a></article>'

def main():
    blog_path = ROOT / "blog/index.html"
    sitemap_path = ROOT / "sitemap.xml"
    blog = blog_path.read_text()
    sitemap = sitemap_path.read_text()
    existing = re.findall(r'<h2><a href="/blog/[^"]+/">([^<]+)</a></h2>', blog)
    a = generate(existing)
    if a["title"].casefold() in {x.casefold() for x in existing}:
        raise ValueError("Duplicate title detected; refusing to prepare a PR.")
    slug = a["slug"]
    article_dir = ROOT / "blog" / slug
    if article_dir.exists():
        raise ValueError("Slug already exists; refusing duplicate article.")
    article_dir.mkdir(parents=True)
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    (article_dir / "index.html").write_text(make_article(a, today))
    marker = "</div></main>"
    if marker not in blog:
        raise ValueError("Could not locate blog listing insertion point.")
    blog = blog.replace(marker, card(a) + marker, 1)
    blog_path.write_text(blog)
    cat_path = ROOT / CATEGORIES[a["category"]][1]
    if cat_path.exists():
        category_html = cat_path.read_text()
        if marker not in category_html:
            raise ValueError("Could not locate category listing insertion point.")
        category_html = category_html.replace(marker, card(a) + marker, 1)
        cat_path.write_text(category_html)
    loc = f"  <url><loc>{BASE}/blog/{slug}/</loc><lastmod>{today}</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>\n"
    if f"{BASE}/blog/{slug}/" in sitemap:
        raise ValueError("URL already exists in sitemap.")
    sitemap_path.write_text(sitemap.replace("</urlset>", loc + "</urlset>"))
    notes = "\n".join(f"- {x}" for x in a.get("editorial_notes", [])) or "- No special editorial flags supplied; human fact-check remains required."
    Path(os.environ["GITHUB_OUTPUT"]).write_text(
        f"title={a['title']}\nslug={slug}\ncategory={CATEGORIES[a['category']][0]}\nnotes<<EOF\n{notes}\nEOF\n"
    )
    print(f"Prepared draft PR content for: {a['title']} ({slug})")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate one quality-gated KivTech article and open a review PR. Never publishes to main."""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TOPICS_FILE = ROOT / "automation" / "topics.json"
BLOG_INDEX = ROOT / "blog" / "index.html"
SITEMAP = ROOT / "sitemap.xml"
SITE = "https://www.kivtechdatasolutions.co.ke"

def run(args, check=True):
    return subprocess.run(args, cwd=ROOT, text=True, capture_output=True, check=check)

def slug_exists(slug, index_text):
    return f"/blog/{slug}/" in index_text or (ROOT / "blog" / slug / "index.html").exists()

def open_pr_titles():
    p = run(["gh", "pr", "list", "--state", "open", "--json", "title,headRefName"], check=False)
    if p.returncode:
        return []
    try:
        return json.loads(p.stdout)
    except Exception:
        return []

def generate(topic, coverage):
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("Missing OPENAI_API_KEY repository secret. Add it in GitHub Actions secrets.")
    prompt = f"""
You are the senior editorial writer for KivTech Data Solutions, a Kenyan mobile connectivity and practical technology publication.
Write one original, genuinely useful article from this brief:
Title: {topic['title']}
Angle: {topic['angle']}
Category: {topic['category']}
Coverage: {coverage}

Return ONLY a JSON object with keys: title, slug, description, category, reading_minutes, body_html, faqs.
body_html must be valid article-body HTML using h2, h3, p, ul, ol, li, strong, em, and aside only. Do not include h1, scripts, images, styles, citations, markdown fences, external links, or publication dates.
faqs must be an array of 3 to 5 objects with question and answer strings.
Requirements:
- Write 900–1,300 useful words, not filler. Include a concise introduction, clear sections, practical steps/examples, common mistakes and a useful conclusion.
- Use Kenyan English and Kenyan context where relevant. Be accurate, measured and direct.
- Do not invent current prices, offer availability, USSD codes, network policies, conversion rates, technical specifications, statistics or legal claims.
- If a fact is time-sensitive or cannot be established from this brief, explain what readers should verify rather than guessing.
- Do not scrape, paraphrase or imitate another publisher. Avoid generic SEO padding and repetitive keyword use.
- No claims that every customer or phone number qualifies for an offer.
- Mention KivTech only when relevant. If explaining a KivTech purchase, say its dispensing is automated 24/7 subject to successful payment and offer availability, and use official M-PESA Till 5797885. Never ask for an M-PESA PIN or OTP.
- Tone: independent, authoritative editorial guide, not an advertisement and not a first-person company promotion.
- Avoid "According to Safaricom" and unnecessary attribution. Give direct instructions when reliable.
- Make the article stand on its own and materially help the reader.
"""
    payload = {
        "model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        "messages": [
            {"role": "system", "content": "You are a careful editorial writer. Follow the output schema and never invent facts."},
            {"role": "user", "content": prompt}
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.5
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=180) as response:
        result = json.loads(response.read().decode())
    return json.loads(result["choices"][0]["message"]["content"])

def validate(article, topic):
    required = ["title", "slug", "description", "category", "reading_minutes", "body_html", "faqs"]
    missing = [k for k in required if k not in article]
    if missing:
        raise ValueError("Article response is missing: " + ", ".join(missing))
    if article["slug"] != topic["slug"]:
        raise ValueError("Generated slug does not match the reserved topic slug.")
    body = article["body_html"]
    words = len(re.findall(r"\b[\w’'-]+\b", re.sub("<[^>]+>", " ", body)))
    if words < 700:
        raise ValueError(f"Article is too short ({words} words); draft rejected.")
    if words > 1800:
        raise ValueError(f"Article is too long ({words} words); draft rejected.")
    if re.search(r"<\s*(script|iframe|form|style)\b", body, re.I):
        raise ValueError("Unsafe HTML element found.")
    if not isinstance(article["faqs"], list) or not 3 <= len(article["faqs"]) <= 5:
        raise ValueError("FAQ quality check failed.")
    if len(article["description"]) < 90 or len(article["description"]) > 170:
        raise ValueError("Meta description must be 90–170 characters.")
    if re.search(r"\b(?:Ksh|KES)\s*[\d,]+", body, re.I) and "5797885" not in body:
        # Price-like claims need explicit review; never allow unsupported offer pricing through.
        raise ValueError("Draft contains a price claim; review manually before generation can proceed.")
    return words

def render_article(a, date):
    slug = a["slug"]
    url = f"{SITE}/blog/{slug}/"
    faq_json = [{"@type":"Question","name":x["question"],"acceptedAnswer":{"@type":"Answer","text":x["answer"]}} for x in a["faqs"]]
    article_schema = {
        "@context":"https://schema.org","@type":"Article","headline":a["title"],
        "description":a["description"],"datePublished":date,"dateModified":date,
        "author":{"@type":"Organization","name":"KivTech Data Solutions"},
        "publisher":{"@type":"Organization","name":"KivTech Data Solutions"},
        "mainEntityOfPage":url
    }
    faq_schema = {"@context":"https://schema.org","@type":"FAQPage","mainEntity":faq_json}
    faq_html = "\n".join(f'<div class="faq"><h3>{x["question"]}</h3><p>{x["answer"]}</p></div>' for x in a["faqs"])
    # Escape only metadata; article body is generated as restricted HTML and validated above.
    import html
    title, desc = html.escape(a["title"]), html.escape(a["description"], quote=True)
    schema1, schema2 = json.dumps(article_schema, ensure_ascii=False), json.dumps(faq_schema, ensure_ascii=False)
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | KivTech</title><meta name="description" content="{desc}">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article"><meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}"><meta property="og:url" content="{url}">
<link rel="stylesheet" href="/blog/blog.css">
<script type="application/ld+json">{schema1}</script>
<script type="application/ld+json">{schema2}</script>
</head><body>
<div class="top"><div class="top-inner"><a class="brand" href="/">KivTech <span>Data Solutions</span></a>
<nav class="topnav" aria-label="Main navigation"><a href="/">Home</a><a href="/blog/">Blog</a><a href="/about.html">About</a><a href="/#offer-catalogue">Browse Offers</a>
<div class="cat-menu"><button class="cat-toggle" type="button" aria-expanded="false">Categories <span aria-hidden="true">▾</span></button><div class="cat-dropdown"><a href="/blog/category/data-bundles/">Data Bundles &amp; Offers</a><a href="/blog/category/technology/">Technology &amp; Digital Life</a><a href="/blog/category/mobile-guides/">Mobile Guides &amp; Explainers</a></div></div></nav></div></div>
<main class="wrap"><div class="article-layout"><article class="article">
<h1>{title}</h1><div class="meta">KivTech Data Solutions · {int(a["reading_minutes"])} min read</div>
{a["body_html"]}
<h2>Frequently asked questions</h2>{faq_html}
<div class="cta"><h2>Explore current offers</h2><p>Review the available packages and their conditions before choosing an offer.</p><a href="/#offer-catalogue">Browse KivTech offers</a></div>
</article><aside class="sidebar"><div class="sidebox"><h3>Browse categories</h3><a href="/blog/category/data-bundles/">Data Bundles &amp; Offers</a><a href="/blog/category/technology/">Technology &amp; Digital Life</a><a href="/blog/category/mobile-guides/">Mobile Guides &amp; Explainers</a></div>
<div class="sidebox"><h3>About KivTech</h3><p>KivTech Data Solutions shares practical guides on mobile connectivity and everyday technology in Kenya.</p><a href="/about.html">Learn about KivTech</a><a href="/contact.html">Contact support</a></div></aside></div></main>
<footer class="footer"><div class="top-inner"><span>© {date[:4]} KivTech Data Solutions</span><span><a href="/">Home</a> · <a href="/blog/">Blog</a> · <a href="/about.html">About</a> · <a href="/privacy.html">Privacy</a> · <a href="/terms.html">Terms</a> · <a href="/refund-policy.html">Refunds</a> · <a href="/contact.html">Contact</a></span></div></footer>
<script>document.querySelectorAll('.cat-toggle').forEach(function(button){{button.addEventListener('click',function(){{var menu=button.closest('.cat-menu');var open=menu.classList.toggle('open');button.setAttribute('aria-expanded',String(open));}});}});</script>
</body></html>'''

def main():
    index = BLOG_INDEX.read_text(encoding="utf-8")
    sitemap = SITEMAP.read_text(encoding="utf-8")
    topics_data = json.loads(TOPICS_FILE.read_text(encoding="utf-8"))
    existing_prs = open_pr_titles()
    pending_titles = [x.get("title", "") for x in existing_prs]
    available = [t for t in topics_data["topics"] if not slug_exists(t["slug"], index)
                 and not any(t["title"].lower() in p.lower() for p in pending_titles)]
    if not available:
        print("No unused topic remains in the current queue. No PR created.")
        return
    topic = available[0]
    article = generate(topic, topics_data["coverage"])
    words = validate(article, topic)
    eat = dt.datetime.now(ZoneInfo("Africa/Nairobi"))
    date = eat.strftime("%Y-%m-%d")
    html = render_article(article, date)
    slug = topic["slug"]
    article_dir = ROOT / "blog" / slug
    article_dir.mkdir(parents=True, exist_ok=True)
    (article_dir / "index.html").write_text(html, encoding="utf-8")

    # Insert one card at the top of the existing listing without changing existing cards.
    card = f'''<article class="post"><span class="tag">{article["category"]}</span><h2><a href="/blog/{slug}/">{article["title"]}</a></h2><p>{article["description"]}</p><div class="meta">{int(article["reading_minutes"])} min read</div><a class="read" href="/blog/{slug}/">Read article →</a></article>'''
    marker = '<div class="posts">'
    if marker not in index:
        raise ValueError("Could not locate the existing blog-card container; refusing to alter the listing.")
    index = index.replace(marker, marker + card, 1)
    BLOG_INDEX.write_text(index, encoding="utf-8")

    loc = f"<url><loc>{SITE}/blog/{slug}/</loc><lastmod>{date}</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>"
    if f"{SITE}/blog/{slug}/" in sitemap:
        raise ValueError("Sitemap already contains this URL; refusing duplicate publication.")
    SITEMAP.write_text(sitemap.replace("</urlset>", "  " + loc + "\n</urlset>"), encoding="utf-8")

    branch = f"blog-draft/{slug}-{eat.strftime('%Y%m%d-%H%M')}"
    run(["git", "checkout", "-b", branch])
    run(["git", "config", "user.name", "github-actions[bot]"])
    run(["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"])
    run(["git", "add", f"blog/{slug}/index.html", "blog/index.html", "sitemap.xml"])
    run(["git", "commit", "-m", f"Prepare editorial review: {article['title']}"])
    run(["git", "push", "-u", "origin", branch])
    body = f"""## Editorial review required

A new KivTech article has been generated and passed the automated structural checks.

- **Title:** {article['title']}
- **Category:** {article['category']}
- **Estimated length:** {words} words
- **Generated:** {eat.strftime('%d %B %Y, %H:%M')} EAT
- **Files:** article page, latest-articles listing and sitemap

### Before merging
Please review factual accuracy, originality, usefulness, internal links and any time-sensitive claims. Automated checks cannot guarantee factual correctness or AdSense approval. This pull request does **not** publish to the live website until you approve and merge it.

If any claim cannot be verified, edit or reject the draft rather than publishing it.
"""
    run(["gh", "pr", "create", "--title", f"Review article: {article['title']}", "--body", body, "--base", "main", "--head", branch])
    print(f"Review PR created for: {article['title']}")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Draft generation stopped safely: {exc}", file=sys.stderr)
        raise

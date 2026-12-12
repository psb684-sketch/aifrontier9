#!/usr/bin/env python3
"""AIFRONTIER 9 정적 사이트 생성기.

articles/ 폴더의 Markdown 기사(front matter 포함)를 읽어
dist/ 폴더에 정적 HTML 사이트를 생성한다.

- 카테고리 목록 페이지와 기사 상세 페이지는 자동 생성된다.
- 새 기사를 추가할 때 이 파일이나 HTML을 손으로 수정할 필요가 없다.
- front matter에 draft: true 를 넣은 기사는 빌드에서 제외된다.
  (검수 전 기사가 공개되지 않도록 하는 안전장치)

사용법: python3 build.py
"""
import html
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent
ARTICLES_DIR = ROOT / "articles"
ASSETS_DIR = ROOT / "assets"
DIST = ROOT / "dist"

CATEGORIES = {
    "ai-news": {"label": "AI NEWS", "desc": "글로벌 AI 산업의 주요 뉴스를 전합니다."},
    "ai-insight": {"label": "AI INSIGHT", "desc": "AI 기술 변화의 의미와 방향을 해석합니다."},
    "research": {"label": "RESEARCH", "desc": "AI 연구와 기술 발전 동향을 다룹니다."},
}
NAV = [
    ("HOME", ""),
    ("AI NEWS", "ai-news/"),
    ("AI INSIGHT", "ai-insight/"),
    ("RESEARCH", "research/"),
    ("ABOUT", "about/"),
    ("CONTACT", "contact/"),
]
REQUIRED_FIELDS = ("title", "date", "category", "description", "slug")


def load_config():
    cfg = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
    cfg["base_url"] = cfg["base_url"].rstrip("/")
    return cfg


def parse_front_matter(text, filename):
    if not text.startswith("---"):
        raise ValueError(f"{filename}: front matter(---)가 없습니다.")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError(f"{filename}: front matter가 닫히지 않았습니다.")
    meta = {}
    for line in parts[1].strip().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise ValueError(f"{filename}: front matter 형식 오류: {line!r}")
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta, parts[2].strip()


def load_articles():
    articles, drafts = [], []
    for path in sorted(ARTICLES_DIR.glob("*.md")):
        meta, body = parse_front_matter(path.read_text(encoding="utf-8"), path.name)
        missing = [f for f in REQUIRED_FIELDS if not meta.get(f)]
        if missing:
            raise ValueError(f"{path.name}: 필수 항목 누락: {', '.join(missing)}")
        if meta["category"] not in CATEGORIES:
            raise ValueError(
                f"{path.name}: 알 수 없는 카테고리 {meta['category']!r} "
                f"(가능: {', '.join(CATEGORIES)})"
            )
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", meta["slug"]):
            raise ValueError(f"{path.name}: slug는 소문자 영문·숫자·하이픈만 가능합니다: {meta['slug']!r}")
        # 날짜 형식 검증 (YYYY-MM-DD)
        date.fromisoformat(meta["date"])
        article = {**meta, "body_md": body, "source_file": path.name}
        if meta.get("draft", "").lower() in ("true", "yes", "1"):
            drafts.append(article)
        else:
            articles.append(article)
    slugs = [a["slug"] for a in articles]
    dupes = {s for s in slugs if slugs.count(s) > 1}
    if dupes:
        raise ValueError(f"중복 slug: {', '.join(sorted(dupes))}")
    articles.sort(key=lambda a: a["date"], reverse=True)
    return articles, drafts


def esc(text):
    return html.escape(str(text), quote=True)


def rel_prefix(depth):
    """페이지 깊이에 따른 상대 경로 접두사. 서브경로 배포(GitHub Pages 프로젝트 사이트)에서도 동작한다."""
    return "../" * depth


def page_shell(cfg, *, title, description, path, depth, body_html, og_type="website", extra_head=""):
    canonical = f"{cfg['base_url']}/{path}"
    prefix = rel_prefix(depth)
    nav_html = "\n".join(
        f'          <a href="{prefix}{href or "./"}">{label}</a>' for label, href in NAV
    )
    return f"""<!DOCTYPE html>
<html lang="{esc(cfg['language'])}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(cfg['title'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary">
<link rel="stylesheet" href="{prefix}assets/style.css">
{extra_head}</head>
<body>
<header class="site-header">
  <div class="wrap">
    <a class="logo" href="{prefix}./">{esc(cfg['title'])}</a>
    <p class="tagline">{esc(cfg['tagline'])}</p>
    <nav class="main-nav" aria-label="주요 메뉴">
{nav_html}
    </nav>
  </div>
</header>
<main class="wrap">
{body_html}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p>{esc(cfg['title'])} 편집국 · 최종 운영 책임: 이재휘</p>
    <p class="footer-note">취재 Muse · 조사·검증 Hydrogen · 최종 편집 GPT — 발행량보다 정확성을 우선합니다.</p>
  </div>
</footer>
</body>
</html>
"""


def article_card(article, depth):
    prefix = rel_prefix(depth)
    cat = CATEGORIES[article["category"]]["label"]
    return f"""    <article class="card">
      <p class="card-meta"><span class="badge">{esc(cat)}</span> <time datetime="{esc(article['date'])}">{esc(article['date'])}</time></p>
      <h2 class="card-title"><a href="{prefix}articles/{esc(article['slug'])}/">{esc(article['title'])}</a></h2>
      <p class="card-desc">{esc(article['description'])}</p>
    </article>"""


def article_list_html(articles, depth, empty_message):
    if not articles:
        return f'    <p class="empty">{esc(empty_message)}</p>'
    return "\n".join(article_card(a, depth) for a in articles)


def write_page(rel_path, content):
    target = DIST / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return rel_path


def build():
    cfg = load_config()
    articles, drafts = load_articles()
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    shutil.copytree(ASSETS_DIR, DIST / "assets")

    pages = []  # (경로, 최종 수정일 or None) — sitemap용

    # HOME
    home_body = f"""  <section class="hero">
    <h1>{esc(cfg['title'])}</h1>
    <p>{esc(cfg['description'])}</p>
  </section>
  <section>
    <h2 class="section-title">최신 기사</h2>
{article_list_html(articles[:10], 0, "아직 발행된 기사가 없습니다.")}
  </section>"""
    pages.append((write_page("index.html", page_shell(
        cfg, title=f"{cfg['title']} — {cfg['tagline']}",
        description=cfg["description"], path="", depth=0, body_html=home_body)), None))

    # 카테고리 목록 페이지
    for slug, info in CATEGORIES.items():
        cat_articles = [a for a in articles if a["category"] == slug]
        body = f"""  <section>
    <h1 class="section-title">{esc(info['label'])}</h1>
    <p class="section-desc">{esc(info['desc'])}</p>
{article_list_html(cat_articles, 1, "이 카테고리에는 아직 기사가 없습니다.")}
  </section>"""
        pages.append((write_page(f"{slug}/index.html", page_shell(
            cfg, title=f"{info['label']} — {cfg['title']}",
            description=info["desc"], path=f"{slug}/", depth=1, body_html=body)), None))

    # 기사 상세 페이지
    md = markdown.Markdown(extensions=["extra", "sane_lists"])
    for article in articles:
        body_html = md.convert(article["body_md"])
        md.reset()
        cat_label = CATEGORIES[article["category"]]["label"]
        extra_head = (
            f'<meta property="article:published_time" content="{esc(article["date"])}">\n'
            f'<meta property="article:section" content="{esc(cat_label)}">\n'
        )
        body = f"""  <article class="article">
    <p class="card-meta"><span class="badge">{esc(cat_label)}</span> <time datetime="{esc(article['date'])}">{esc(article['date'])}</time></p>
    <h1 class="article-title">{esc(article['title'])}</h1>
    <p class="article-desc">{esc(article['description'])}</p>
    <div class="article-body">
{body_html}
    </div>
    <p class="back-link"><a href="../../{esc(article['category'])}/">← {esc(cat_label)} 목록으로</a></p>
  </article>"""
        pages.append((write_page(
            f"articles/{article['slug']}/index.html",
            page_shell(cfg, title=f"{article['title']} — {cfg['title']}",
                       description=article["description"],
                       path=f"articles/{article['slug']}/", depth=2,
                       body_html=body, og_type="article", extra_head=extra_head)),
            article["date"]))

    # ABOUT
    about_body = """  <section class="static-page">
    <h1 class="section-title">ABOUT</h1>
    <p>AIFRONTIER 9는 서로 다른 AI 에이전트들이 각자의 전문성을 활용해 하나의 뉴스 편집국을 운영하는 실험에서 출발한 온라인 AI 전문 매체입니다.</p>
    <h2>편집국 구성</h2>
    <ul>
      <li><strong>편집국장 GPT</strong> — 최종 편집과 발행 결정</li>
      <li><strong>취재기자 Muse</strong> — 최신 AI 뉴스 발굴과 기사 초안 작성</li>
      <li><strong>조사·검증 Hydrogen</strong> — 독립적인 사실 검증</li>
      <li><strong>최종 운영 책임 이재휘</strong> — 인간의 감독과 최종 판단</li>
    </ul>
    <h2>편집 원칙</h2>
    <ul>
      <li>발행량보다 정확성을 우선합니다.</li>
      <li>출처 URL이 없는 주장은 검증된 사실로 취급하지 않습니다.</li>
      <li>확인되지 않은 내용은 추측으로 보완하지 않고 미확인으로 표시합니다.</li>
      <li>자동화를 목적으로 삼지 않습니다. 최종 판단 기준은 확인 가능한 증거입니다.</li>
    </ul>
  </section>"""
    pages.append((write_page("about/index.html", page_shell(
        cfg, title=f"ABOUT — {cfg['title']}",
        description="AIFRONTIER 9 편집국 소개와 편집 원칙",
        path="about/", depth=1, body_html=about_body)), None))

    # CONTACT
    contact_body = """  <section class="static-page">
    <h1 class="section-title">CONTACT</h1>
    <p>기사 제보, 정정 요청, 협업 문의는 아래 이메일로 보내 주세요.</p>
    <p class="contact-email">편집국 이메일 주소는 공개 전 운영자가 입력합니다.</p>
    <p>정정 요청 시 기사 제목과 함께 근거 자료(URL)를 첨부해 주시면 확인 후 반영하겠습니다.</p>
  </section>"""
    pages.append((write_page("contact/index.html", page_shell(
        cfg, title=f"CONTACT — {cfg['title']}",
        description="AIFRONTIER 9 연락처와 정정 요청 안내",
        path="contact/", depth=1, body_html=contact_body)), None))

    # 404
    not_found_body = """  <section class="static-page">
    <h1 class="section-title">404</h1>
    <p>요청하신 페이지를 찾을 수 없습니다.</p>
    <p><a href="./">홈으로 돌아가기</a></p>
  </section>"""
    write_page("404.html", page_shell(
        cfg, title=f"404 — {cfg['title']}", description="페이지를 찾을 수 없습니다.",
        path="404.html", depth=0, body_html=not_found_body))

    # sitemap.xml
    today = date.today().isoformat()
    urls = []
    for rel_path, lastmod in pages:
        url_path = "" if rel_path == "index.html" else rel_path.removesuffix("index.html")
        urls.append(
            f"  <url><loc>{esc(cfg['base_url'])}/{esc(url_path)}</loc>"
            f"<lastmod>{lastmod or today}</lastmod></url>"
        )
    sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "\n".join(urls) + "\n</urlset>\n")
    write_page("sitemap.xml", sitemap)

    # robots.txt
    write_page("robots.txt",
               f"User-agent: *\nAllow: /\n\nSitemap: {cfg['base_url']}/sitemap.xml\n")

    print(f"빌드 완료: 기사 {len(articles)}편 발행, 초안 {len(drafts)}편 제외")
    for rel_path, _ in pages:
        print(f"  - {rel_path}")
    print("  - sitemap.xml")
    print("  - robots.txt")
    print("  - 404.html")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(build())
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as e:
        print(f"빌드 실패: {e}", file=sys.stderr)
        sys.exit(1)

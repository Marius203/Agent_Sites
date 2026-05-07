"""
Competitor site fetcher.

Two operations:
  - fetch_site: Get HTML + extract structured signals (sections, headings, CTAs)
  - screenshot_site: Save a full-page PNG for visual analysis later

Designed so the agent gets compact, useful data instead of 200KB of raw HTML.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from claude_agent_sdk import tool
from scrapling.fetchers import DynamicFetcher, Fetcher


def _domain_of(url: str) -> str:
    return urlparse(url).netloc.replace("www.", "").replace(".", "-")


@tool(
    "fetch_site",
    "Fetch a competitor website and return structured analysis: title, meta "
    "description, H1/H2/H3 hierarchy, CTAs (buttons + their text), nav links, "
    "and a content summary. Saves raw HTML to clients/<slug>/competitors/<domain>.html. "
    "Inputs: url, slug (the client folder name).",
    {"url": str, "slug": str},
)
async def fetch_site(args: dict[str, Any]) -> dict[str, Any]:
    url = args["url"]
    slug = args["slug"]

    try:
        # DynamicFetcher renders JS — most modern sites need it
        page = DynamicFetcher.fetch(url, headless=True, network_idle=True)
    except Exception as e:
        # Fall back to plain HTTP for stubborn sites
        try:
            page = Fetcher.get(url, impersonate="chrome", stealthy_headers=True)
        except Exception as e2:
            return {
                "content": [{"type": "text", "text": f"Both fetchers failed: {e} | {e2}"}],
                "is_error": True,
            }

    if page.status != 200:
        return {
            "content": [{"type": "text", "text": f"HTTP {page.status} for {url}"}],
            "is_error": True,
        }

    domain = _domain_of(url)
    out_dir = Path("clients") / slug / "competitors"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{domain}.html").write_text(page.html_content, encoding="utf-8")

    analysis = {
        "url": url,
        "domain": domain,
        "title": page.css_first("title::text").clean() if page.css_first("title::text") else None,
        "meta_description": page.css_first('meta[name="description"]::attr(content)') or None,
        "h1": [h.clean() for h in page.css("h1::text").getall()],
        "h2": [h.clean() for h in page.css("h2::text").getall()][:15],
        "h3": [h.clean() for h in page.css("h3::text").getall()][:20],
        "ctas": [
            {
                "text": btn.text.clean() if btn.text else "",
                "tag": btn.tag,
            }
            for btn in (page.css("a.btn, a.button, button, .cta, [class*='button']")[:15])
            if btn.text and btn.text.clean()
        ],
        "nav_links": [
            {"text": a.text.clean(), "href": a.attrib.get("href", "")}
            for a in page.css("nav a, header a")[:20]
            if a.text and a.text.clean()
        ],
        "section_count": len(page.css("section").getall()),
        "image_count": len(page.css("img").getall()),
        "has_form": bool(page.css("form").getall()),
        "lang": page.css_first("html::attr(lang)") or None,
    }

    (out_dir / f"{domain}.analysis.json").write_text(
        json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    return {"content": [{"type": "text", "text": json.dumps(analysis, ensure_ascii=False, indent=2)}]}


@tool(
    "screenshot_site",
    "Take a full-page screenshot of a competitor website and save it to "
    "clients/<slug>/competitors/<domain>.png. Use after fetch_site when "
    "visual design analysis matters. Inputs: url, slug.",
    {"url": str, "slug": str},
)
async def screenshot_site(args: dict[str, Any]) -> dict[str, Any]:
    url = args["url"]
    slug = args["slug"]
    domain = _domain_of(url)
    out_path = Path("clients") / slug / "competitors" / f"{domain}.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        # Scrapling's DynamicFetcher exposes the underlying page; for a simple
        # full-page screenshot we use Playwright directly through it.
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(viewport={"width": 1440, "height": 900})
            page = await context.new_page()
            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.screenshot(path=str(out_path), full_page=True)
            await browser.close()
    except Exception as e:
        return {
            "content": [{"type": "text", "text": f"Screenshot failed: {e}"}],
            "is_error": True,
        }

    return {"content": [{"type": "text", "text": f"Saved {out_path}"}]}

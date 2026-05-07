"""
Google Maps intake via Scrapling StealthyFetcher.

Returns raw structured data for the agent to interpret.
If Google's DOM shifts and selectors miss, the agent gets `_warnings` in the
output and decides whether to ask the user or continue with partial data.
"""
from __future__ import annotations

import re
from typing import Any

from claude_agent_sdk import tool
from scrapling.fetchers import StealthyFetcher


@tool(
    "fetch_google_business",
    "Scrape a Google Maps business listing. Input: a Google Maps URL "
    "(maps.google.com, goo.gl/maps, or g.co). Returns name, address, phone, "
    "website, categories, rating, review_count, hours, and up to 20 recent "
    "reviews with text + rating + reviewer language.",
    {"url": str},
)
async def fetch_google_business(args: dict[str, Any]) -> dict[str, Any]:
    url = args["url"]

    page = StealthyFetcher.fetch(
        url,
        headless=True,
        network_idle=True,
        solve_cloudflare=False,
        wait=2000,
    )

    if page.status != 200:
        return {
            "content": [
                {"type": "text", "text": f"Failed: HTTP {page.status} for {url}"}
            ],
            "is_error": True,
        }

    data: dict[str, Any] = {"source_url": url, "_warnings": []}

    # Name — Google's main heading
    name = page.css_first("h1::text") or page.css_first('[role="main"] h1::text')
    data["name"] = name.clean() if name else None
    if not data["name"]:
        data["_warnings"].append("name_not_found")

    # Aggregate rating + review count from the header block
    rating = page.css_first('[role="img"][aria-label*="stars"]::attr(aria-label)')
    if rating:
        m = re.search(r"([\d.,]+)\s*stars?", rating, re.I)
        data["rating"] = float(m.group(1).replace(",", ".")) if m else None

    review_count_el = page.css_first('button[aria-label*="reviews" i]::text')
    if review_count_el:
        m = re.search(r"([\d,]+)", review_count_el)
        data["review_count"] = int(m.group(1).replace(",", "")) if m else None

    # Categories — usually buttons next to the name
    cats = page.css('button[jsaction*="category"]::text').getall()
    data["categories"] = [c.strip() for c in cats if c.strip()]

    # Address, phone, website — found in the info buttons via aria-label
    for btn in page.css('button[data-item-id]'):
        item_id = btn.attrib.get("data-item-id", "")
        label = btn.attrib.get("aria-label", "").strip()
        if item_id == "address" and label:
            data["address"] = label.replace("Address: ", "")
        elif item_id.startswith("phone") and label:
            data["phone"] = label.replace("Phone: ", "")
        elif item_id == "authority" and label:
            data["website"] = label.replace("Website: ", "")

    # Hours — opening hours table if present
    hours: dict[str, str] = {}
    for row in page.css('table[aria-label*="hours" i] tr'):
        day = row.css_first("td:nth-child(1)::text")
        time = row.css_first("td:nth-child(2)::text")
        if day and time:
            hours[day.clean()] = time.clean()
    data["hours"] = hours or None

    # Reviews — Google lazy-loads, so we get whatever's in the initial DOM
    reviews: list[dict[str, Any]] = []
    for review_el in page.css('div[data-review-id]')[:20]:
        text_el = review_el.css_first('span[class*="review-full-text"]::text') or \
                  review_el.css_first('span[jsname]::text')
        rating_el = review_el.css_first('span[role="img"]::attr(aria-label)')
        author_el = review_el.css_first('button[class*="reviewer"] div::text')

        if not text_el:
            continue

        review_rating = None
        if rating_el:
            m = re.search(r"(\d)", rating_el)
            review_rating = int(m.group(1)) if m else None

        reviews.append({
            "text": text_el.clean(),
            "rating": review_rating,
            "author": author_el.clean() if author_el else None,
        })

    data["reviews"] = reviews
    if len(reviews) < 5:
        data["_warnings"].append(f"only_{len(reviews)}_reviews_extracted")

    return {
        "content": [
            {"type": "text", "text": _format_for_agent(data)}
        ]
    }


def _format_for_agent(data: dict[str, Any]) -> str:
    """Compact text representation; the agent will write this to business.json."""
    import json
    return json.dumps(data, ensure_ascii=False, indent=2)

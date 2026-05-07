"""
CLI entry point for the website-creation agent pipeline.

Usage:
  python run.py intake "<google-maps-url>"
  python run.py profile <slug>
  python run.py shortlist <slug>
  python run.py analyze <slug>
  python run.py all "<google-maps-url>"      # runs intake → profile → shortlist
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    create_sdk_mcp_server,
    query,
)
from dotenv import load_dotenv
from slugify import slugify

from tools.intake import fetch_google_business
from tools.scrape import fetch_site, screenshot_site

load_dotenv()

ROOT = Path(__file__).parent
PROMPTS = ROOT / "prompts"
CLIENTS = ROOT / "clients"
MODEL = "claude-sonnet-4-6"

# Single in-process MCP server bundling all our custom tools.
# We allow specific tools per phase via `allowed_tools` below.
_server = create_sdk_mcp_server(
    name="website-agent-tools",
    version="1.0.0",
    tools=[fetch_google_business, fetch_site, screenshot_site],
)


def _slug_from_business_json(slug: str) -> str:
    """Sanity check: raise if business.json doesn't exist for given slug."""
    p = CLIENTS / slug / "business.json"
    if not p.exists():
        sys.exit(f"No business.json found at {p}. Run intake first.")
    return slug


def _slug_from_url(url: str) -> str:
    """Provisional slug; intake replaces it with one based on the actual name."""
    return slugify(url)[:60] or "unknown"


def _final_slug(provisional: str) -> str:
    """After intake writes business.json, derive the real slug from the name."""
    biz_path = CLIENTS / provisional / "business.json"
    if not biz_path.exists():
        return provisional
    name = json.loads(biz_path.read_text(encoding="utf-8")).get("name")
    if not name:
        return provisional
    real = slugify(name)[:60]
    if real == provisional:
        return provisional
    # Rename folder
    (CLIENTS / provisional).rename(CLIENTS / real)
    return real


async def _run_phase(prompt_path: Path, replacements: dict[str, str], allowed_tools: list[str]) -> None:
    prompt = prompt_path.read_text(encoding="utf-8")
    for k, v in replacements.items():
        prompt = prompt.replace(f"{{{k}}}", v)

    options = ClaudeAgentOptions(
        model=MODEL,
        mcp_servers={"website-agent-tools": _server},
        allowed_tools=allowed_tools,
        cwd=str(ROOT),
        permission_mode="acceptEdits",  # auto-accept file writes inside cwd
    )

    async for msg in query(prompt=prompt, options=options):
        if isinstance(msg, AssistantMessage):
            for block in msg.content:
                if hasattr(block, "text") and block.text:
                    print(block.text)
        elif isinstance(msg, ResultMessage):
            if msg.is_error:
                sys.exit(f"Phase failed: {msg.result}")


# --- Phase wrappers ---

async def cmd_intake(url: str) -> str:
    provisional = _slug_from_url(url)
    (CLIENTS / provisional).mkdir(parents=True, exist_ok=True)

    await _run_phase(
        PROMPTS / "phase1_intake.md",
        {"SLUG": provisional, "URL": url},
        allowed_tools=[
            "mcp__website-agent-tools__fetch_google_business",
            "Write",
            "Read",
        ],
    )
    return _final_slug(provisional)


async def cmd_profile(slug: str) -> None:
    _slug_from_business_json(slug)
    await _run_phase(
        PROMPTS / "phase2_profile.md",
        {"SLUG": slug},
        allowed_tools=["Read", "Write"],
    )


async def cmd_shortlist(slug: str) -> None:
    _slug_from_business_json(slug)
    if not (CLIENTS / slug / "profile.json").exists():
        sys.exit("Run profile before shortlist.")
    await _run_phase(
        PROMPTS / "phase3a_shortlist.md",
        {"SLUG": slug},
        allowed_tools=["Read", "Write", "WebSearch"],
    )


async def cmd_analyze(slug: str) -> None:
    shortlist = CLIENTS / slug / "competitors" / "shortlist.json"
    if not shortlist.exists():
        sys.exit("No shortlist.json. Run shortlist first.")
    await _run_phase(
        PROMPTS / "phase3b_analyze.md",
        {"SLUG": slug},
        allowed_tools=[
            "mcp__website-agent-tools__fetch_site",
            "mcp__website-agent-tools__screenshot_site",
            "Read",
            "Write",
            "Edit",
        ],
    )


async def cmd_all(url: str) -> None:
    print("=== Phase 1: Intake ===")
    slug = await cmd_intake(url)
    print(f"\n=== Phase 2: Profile ({slug}) ===")
    await cmd_profile(slug)
    print(f"\n=== Phase 3a: Shortlist ({slug}) ===")
    await cmd_shortlist(slug)
    print(
        f"\nDone. Edit clients/{slug}/competitors/shortlist.json, "
        f"then run: python run.py analyze {slug}"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_intake = sub.add_parser("intake"); p_intake.add_argument("url")
    p_profile = sub.add_parser("profile"); p_profile.add_argument("slug")
    p_short = sub.add_parser("shortlist"); p_short.add_argument("slug")
    p_an = sub.add_parser("analyze"); p_an.add_argument("slug")
    p_all = sub.add_parser("all"); p_all.add_argument("url")
    args = parser.parse_args()

    if args.cmd == "intake":
        asyncio.run(cmd_intake(args.url))
    elif args.cmd == "profile":
        asyncio.run(cmd_profile(args.slug))
    elif args.cmd == "shortlist":
        asyncio.run(cmd_shortlist(args.slug))
    elif args.cmd == "analyze":
        asyncio.run(cmd_analyze(args.slug))
    elif args.cmd == "all":
        asyncio.run(cmd_all(args.url))


if __name__ == "__main__":
    main()

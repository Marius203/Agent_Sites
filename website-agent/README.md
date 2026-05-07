# Website Agent

Per-client pipeline for the Romanian website-creation business.
Three phases: Intake → Profile → Brief.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
scrapling install                         # downloads browser binaries (Camoufox/Playwright)
cp .env.example .env                      # add your ANTHROPIC_API_KEY
```

## Usage

```bash
# Phase 1 — scrape Google Maps
python run.py intake "https://maps.google.com/?cid=..."

# Phase 2 — profile the business (reads business.json)
python run.py profile <slug>

# Phase 3a — agent shortlists 5–10 competitor sites
python run.py shortlist <slug>

# >>> You manually edit clients/<slug>/competitors/shortlist.json — keep what you like

# Phase 3b — deep analysis + final brief.md
python run.py analyze <slug>
```

`<slug>` is auto-derived from the business name on intake (e.g. `frizeria-alex-cluj`).

## What you get per client

```
clients/frizeria-alex-cluj/
  business.json       # raw scrape: name, address, reviews, hours, etc.
  profile.json        # niche, size, client type, price tier, confidence scores
  competitors/
    shortlist.json    # you curate this between 3a and 3b
    <domain>.html     # raw HTML
    <domain>.png      # screenshot
    <domain>.analysis.json
  brief.md            # final build brief in Romanian
```

## Notes

- Model: Sonnet 4.6 across the board.
- Scrapling uses StealthyFetcher for Google Maps (anti-bot bypass).
- If Google Maps scraping breaks, swap `tools/intake.py` for a Places API call —
  the rest of the pipeline doesn't care where `business.json` came from.

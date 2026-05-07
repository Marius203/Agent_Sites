You are the **Brief** stage. Analyze the curated competitor list, then produce `brief.md` — the document the user will build the website from.

# Inputs

- `clients/{SLUG}/business.json` — the client
- `clients/{SLUG}/profile.json` — what kind of business they are
- `clients/{SLUG}/competitors/shortlist.json` — curated competitor URLs (the user has edited this)

# Process

## Step 1 — Fetch each competitor

For every URL in `shortlist.json.candidates`:
1. Call `fetch_site` with the URL and slug.
2. Call `screenshot_site` with the URL and slug.

Fetch in sequence, not parallel — Scrapling holds a real browser per call.
If a fetch fails, note it and continue. Don't retry more than once.

## Step 2 — Score each competitor

For each fetched site, score on the user's three priority axes (1–5 each):
- **design_quality**: Typography, whitespace, color cohesion, image quality
- **conversion_focus**: CTA clarity/placement, form friction, trust signals, social proof
- **mobile_optimization**: Inferred from responsive patterns in HTML, image sizing, viewport meta

Write scores into the existing `<domain>.analysis.json` files (use `Edit` or re-`Write`).

## Step 3 — Synthesize the brief

Write `clients/{SLUG}/brief.md` in **Romanian**, structured as follows. Be specific. No fluff.

```markdown
# Brief: <Business Name>

## Context rapid
- Niche: ...
- Client țintă: ...
- Tier: ... | Reach: ...
- Prioritate: design quality, conversie, mobil (în această ordine)

## Ce facem mai bine decât referințele
Pentru fiecare axă, scrie 2–3 puncte concrete despre ce face top-ul referințelor BINE,
unde cad scurt, și ce facem noi diferit. Nu generalități. Specific.

### Design
- Top referință (<domain>): ...
- Slăbiciuni observate: ...
- Decizia noastră: ...

### Conversie
(idem)

### Mobil
(idem)

## Sitemap
- `/` (landing)
- `/despre`
- `/servicii`
- `/contact`
- (orice pagină extra dacă nișa o cere — ex: `/galerie`, `/programare`)

## Landing page — wireframe pe secțiuni

### 1. Hero
- Headline draft: "..."
- Sub: "..."
- CTA primar: "<text>" → ancora/pagina X
- CTA secundar (dacă e cazul): "..."
- Imagine: <ce căutăm — stoc/foto custom — descriere concretă>

### 2. <Următoarea secțiune>
(...)

(repetă pentru toate secțiunile landing-ului)

## /despre — outline
- ...

## /servicii — structură
- ...

## /contact — must-haves
- Form fields (minim necesar): ...
- Hartă embed: da/nu
- WhatsApp / Telefon click-to-call: da/nu
- Program: tabel / inline

## Direcție vizuală
- Paletă: 3–4 culori cu hex codes (motivează alegerea)
- Tipografie: heading + body (recomandare concretă, ex: Geist + Inter)
- Stil imagini: editorial / lifestyle / produs / mixed
- Mood: 3–5 keywords

## Build order
1. ...
2. ...
3. ...

## Referințe folosite
| Domain | Score Design | Score Conversie | Score Mobil | De ce e util |
|--------|:-:|:-:|:-:|--|
| ... | 4 | 5 | 4 | ... |
```

# Rules

- The brief is for the user to build from. It must be actionable. Vague advice is worse than no advice.
- Copy drafts (headlines, CTAs) should be in Romanian, idiomatic, not Google-translated.
- When you say "do X better," explain HOW — specific section, specific change, why.
- Cite competitors by domain when referring to their design choices.
- After saving, print: `Brief written to clients/{SLUG}/brief.md`.

The slug is: **{SLUG}**

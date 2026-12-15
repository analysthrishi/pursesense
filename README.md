# PurseSense

Live YouTube fan consensus on IPL 2027 auction targets. The product rules are in `CLAUDE.md`.

## Parts
| Folder | What it is |
|---|---|
| `backend/` | Python 3.12 Lambdas: `ingest` (every 3 min), `aggregate`, `api` |
| `template.yaml` | AWS SAM stack `pursesense` in eu-west-2 |
| `frontend/` | Next.js static site, hosted on AWS Amplify Gen 3 (`frontend/amplify.jsonc`; a push to `main` deploys) |
| `data/` | Seed players and franchises. Retained and traded squads, their prices (`squad_price`, in crore) and each team's remaining purse come from the official IPL auction teams page, as of 15 Dec 2026 |
| `scripts/` | `seed.py`, `import_old_comments.py`, `phase.py`, `outcome.py`, `eval_labels.py` |

## Commands
```bash
python -m pytest tests                 # unit tests
sam build && sam deploy                # backend (see parameters below)
python scripts/seed.py                 # load players and franchises
python scripts/import_old_comments.py  # rehearsal data from the earlier collector
python scripts/phase.py Marquee        # record that an auction phase has started
python scripts/outcome.py sold "Cameron Green" KKR 25.2   # record a sale (price in crore); updates purse and squad
python scripts/outcome.py unsold "Bevon Jacobs"           # record an unsold player (a later sold call overrides it)
cd frontend && npm ci && npm run build # static site in frontend/out
```

## Stack parameters
| Parameter | Auction day | Rehearsal |
|---|---|---|
| `WindowFrom` / `WindowUntil` | defaults (09:00 to 24:00 IST, 16 Dec) | `2026-12-01T00:00:00Z` / `2026-12-16T00:00:00Z` |
| `IngestState` | `ENABLED` | `DISABLED` |
| `DashboardOrigin` | `https://pursesense.amplify.app` | the same (`http://localhost:3000` for local work) |

A deploy that omits a parameter keeps the value the stack already has, so set
`WindowFrom` and `WindowUntil` back explicitly before auction day.

## YouTube API key
Ingest reads it from the Secrets Manager secret named by the `YouTubeSecretName`
parameter (default `pursesenseyoutubekey`), as a bare string or one-field JSON.

## Not done yet
- Switching off the earlier collector (`collector_enabled = false` in the old Terraform)
  once PurseSense ingest is verified.

## Known limits
- Tone is judged by keywords. On 56 hand-marked comments it agreed 59% of the time,
  below the 66% you get by labelling everything Positive.
- Value % is the Positive share of Positive and Negative comments, so it inherits the tone
  accuracy above and leans high. A player with one comment can sit at 0% or 100%.
- One comment's tone is copied to every player it names, so list comments (squad
  predictions, "must buy" lists) move several players at once.
- The Squad page is a pre-auction snapshot and shows no sales.

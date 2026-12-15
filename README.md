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

## Auction day (16 Dec 2026, 11:00 IST)
Turn ingest on and move the dashboard window to the auction day. Every parameter is stated, because
a deploy that leaves one out keeps the stack's old value. Run from PowerShell (`sam` is not on the
Bash path):
```powershell
sam build
sam deploy --parameter-overrides IngestState=ENABLED WindowFrom=2026-12-15T18:30:00Z WindowUntil=2026-12-16T18:30:00Z DashboardOrigin=https://pursesense.amplify.app YouTubeSecretName=pursesenseyoutubekey
```
`ChannelIds` is kept from the stack (the 19 channels). Add `--no-execute-changeset` to preview first.
The window is a display filter on when a comment was posted (00:00 to 24:00 IST on 16 Dec), so the
page fills with the first ingest run and can be deployed any time before the auction. Everything
before 11:00 IST shows as "Pre-auction".
During the auction:
```bash
python scripts/phase.py Capped                        # when a phase really starts
python scripts/outcome.py sold "Cameron Green" KKR 25.2
python scripts/outcome.py unsold "Bevon Jacobs"
```

## Stack parameters
| Parameter | Auction day | Rehearsal |
|---|---|---|
| `WindowFrom` / `WindowUntil` | `2026-12-15T18:30:00Z` / `2026-12-16T18:30:00Z` (00:00 to 24:00 IST, 16 Dec) | `2026-12-01T00:00:00Z` / `2026-12-16T00:00:00Z` |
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

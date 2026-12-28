# Undertag

**Find out if a secondhand item has been recalled before you sell it.**

**Try it: https://undertag.vercel.app** (best on a phone)

Undertag checks an item against 10,144 US consumer product recalls (CPSC, 1973 to today). When the evidence is
not enough, it asks for the detail that would settle it, usually a photo of the label underneath.

> Status: the matcher, web app and photo reader work. Receipts can be shared by link. Early warnings and alerts are not built yet.

## How it works
1. **Photograph the item.** Two vision models on **Chutes (Bittensor subnet 64)** transcribe it separately.
2. **Confirm the reading.** Anything the two models disagree on is highlighted for the person to check.
3. **Match.** Plain, testable Python compares the details with every recall. The AI never decides the answer.
4. **Ask.** If evidence is missing, Undertag asks for the one detail that matters and quotes where the recall says to find it.

5. **Keep proof.** On request, the server repeats the check and stores a dated receipt on **Hippius (Bittensor subnet 75)**.
   The link contains the receipt's SHA-256 fingerprint, so a changed receipt no longer matches its link.

## Why it is hard
CPSC leaves the structured model field empty in every record since 2015 that we checked (0 of 3,807), and only
6% list a barcode. What decides a match (models, manufacture dates, lot codes) is buried in sentences.

## Try it
Python 3.10+, no dependencies.

    export CHUTES_API_KEY=...             # optional: without it, details are typed in
    python -m undertag.server             # then open http://127.0.0.1:8000

Or from the command line:

    python -m undertag --brand Vevor --product "baby swing" --model BB501K
    python -m undertag --brand Graco --product "travel lite swing"
    python -m undertag --refresh          # download the latest recalls

The first run takes about 10 seconds to parse every recall; the result is cached.

## Answers
| Answer | Meaning |
|---|---|
| Do not sell | Identity matches and every condition we could read is met |
| Needs a check | A recall may apply; it asks for the deciding evidence |
| No recall found | No candidate survived. **This does not mean the item is safe** |

## Accuracy
Hand-labelled cases, scored on recalls the matcher had not been designed on, with the code committed first.
Each row is the **first** run, before the fixes it led to. Raw output is in `eval/`.

| Unseen sample | Missed recalls | Wrongly blocked | Keyword search missed | Keyword search wrongly blocked |
|---|---|---|---|---|
| 1 (58 cases) | 5 of 42 | 0 of 16 | 17 of 42 | 9 of 16 |
| 2 (42 cases) | 2 of 32 | 1 of 10 | 20 of 32 | 6 of 10 |

Limits: the samples are small, item descriptions were written by the developer's AI assistant rather than collected from
shops, and typed text is easier than a real photo. These counts score the final answer only: in two cases the
answer was right but the target recall itself had been ruled out by mistake (since fixed).

### Real photos
CPSC notices include photos of recalled items and their labels. We read an item photo and a label photo for randomly chosen
children's product recalls, with nobody correcting the readings.

| Round | Recalls | Do not sell | Needs a check | Wrongly cleared |
|---|---|---|---|---|
| 1: one model | 12 | 0 | 11 | 1 |
| 2: two models, new recalls | 14 | 9 | 5 | 0 |

Round 1 showed a single model inventing brands and dates, which is why two now read each photo. Every item here was recalled, so
this does not measure wrong blocks. The photos are often clearer than a shop's, and both rounds were run through OpenRouter,
locked to Chutes as the provider.

    python -m unittest
    python eval/run.py eval/heldout-2.json

## Front end
Plain HTML, CSS and JavaScript in `web/`, with no build step. `scene.js` draws the 3D items, the rack and the answer tag;
`app.js` runs the check. Three.js and the Barlow fonts are bundled, so the page loads nothing from other sites except recall photos.
Checked items stay in the browser; a receipt leaves it only when someone asks for a link to share.

If `/api/check` returns `reports: [{title, url, source, date}]`, they appear as "Unconfirmed reports" and never change the answer.

## Settings
| Variable | Default |
|---|---|
| `CHUTES_API_KEY` | none; photo reading is off without it |
| `CHUTES_MODELS` | the two confidential-compute vision models that read each photo |
| `CHUTES_BASE_URL` | `https://llm.chutes.ai/v1`; an OpenRouter address also works and is locked to Chutes |
| `HIPPIUS_ACCESS_KEY`, `HIPPIUS_SECRET_KEY`, `HIPPIUS_BUCKET` | none; receipts stay on the device without them. Use a sub token limited to one private bucket |
| `RECEIPTS_PER_HOUR` | 60 stored receipts per address |
| `READS_PER_HOUR` | 40 photo reads per address |
| `HOST`, `PORT` | `127.0.0.1`, `8000` |

## Privacy
Photos are shrunk in the browser, which also removes location data, then sent to Chutes to be read. Undertag does not
save photos or log item details. Item details are stored only when someone asks for a link to share, and anyone with that link can
see them.

## Not covered
Food, medicine, child car seats (see nhtsa.gov/recalls), vehicles, and recalls outside the US.

## Data
A daily GitHub Actions job downloads the official list, refuses it if it looks incomplete, runs the tests and publishes
only when something changed (`.github/workflows/update-recalls.yml`).

Recall data: US Consumer Product Safety Commission public recall API. Undertag is not affiliated with CPSC.

## Licence
MIT

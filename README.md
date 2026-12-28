# Undertag

**Find out if a secondhand item has been recalled before you sell it.**

Undertag checks an item against 10,144 US consumer product recalls (CPSC, 1973 to today). When the evidence is
not enough, it asks for the detail that would settle it, usually a photo of the label underneath.

> Status: the matcher, web app and photo reader are built. The photo reader has been tested only against a stand-in
> for Chutes, not yet with real photos. Evidence receipts and alerts are not built yet.

## How it works
1. **Photograph the item.** A vision model on **Chutes (Bittensor subnet 64)** transcribes the brand, model and codes.
2. **Confirm the reading.** The person checks each code, and doubtful ones are highlighted.
3. **Match.** Plain, testable Python compares the details with every recall. The AI never decides the answer.
4. **Ask.** If evidence is missing, Undertag asks for the one detail that matters and quotes where the recall says to find it.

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

    python -m unittest
    python eval/run.py eval/heldout-2.json

## Settings
| Variable | Default |
|---|---|
| `CHUTES_API_KEY` | none; photo reading is off without it |
| `CHUTES_MODELS` | two confidential-compute vision models, tried in order |
| `READS_PER_HOUR` | 40 photo reads per address |
| `HOST`, `PORT` | `127.0.0.1`, `8000` |

## Privacy
Photos are shrunk in the browser, which also removes location data, then sent to Chutes to be read. Undertag does not
save photos or log item details.

## Not covered
Food, medicine, child car seats (see nhtsa.gov/recalls), vehicles, and recalls outside the US.

## Data
Recall data: US Consumer Product Safety Commission public recall API. Undertag is not affiliated with CPSC.

## Licence
MIT

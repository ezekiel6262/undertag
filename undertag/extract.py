"""Turn a recall's prose into conditions that can be checked against a label.

CPSC leaves the structured Model field empty, so the scope of a recall lives in
sentences. Extraction is deliberately cautious: `models_closed` is only True
when the text reads like a complete list, because only a complete list may be
used to rule an item OUT.
"""
import calendar
import re
from datetime import date

from .text import fold, norm_code

MONTHS = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
MONTHS.update({m.lower(): i for i, m in enumerate(calendar.month_abbr) if m})
MONTHS["sept"] = 9
_MON = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
_DATE = rf"(?:{_MON}\s+\d{{1,2}},?\s+(?:19|20)\d\d|{_MON},?\s+(?:of\s+)?(?:19|20)\d\d|\d{{1,2}}/\d{{1,2}}/(?:19|20)?\d\d|{_MON}|(?:19|20)\d\d)"

_MADE = r"(?:manufactur\w*|made|produced|production|built|date of manufacture)"
_RANGE = re.compile(rf"\b{_MADE}\b[^.;]{{0,60}}?\b(?:between|from)?\s*({_DATE})\s*(?:,\s*)?(?:and|to|through|thru|until|-|\u2013)\s*({_DATE})", re.I)
_BEFORE = re.compile(rf"\b{_MADE}\b[^.;]{{0,40}}?\b(?:before|prior to)\s+({_DATE})", re.I)
_AFTER = re.compile(rf"\b{_MADE}\b[^.;]{{0,40}}?\b(?:after|since)\s+({_DATE})", re.I)
_IN = re.compile(rf"\b{_MADE}\b[^.;]{{0,25}}?\b(?:in|on|of)\s+({_DATE})", re.I)

_CODE = re.compile(r"(?<![\w$.])#?([A-Za-z0-9]+(?:[-/.][A-Za-z0-9]+)*)")
_MODEL_CUE = re.compile(
    r"\b(?:models?|items?|products?|styles?|parts?|catalog|sku|article|reference)\s*(?:numbers?|nos?\b\.?|#s?|codes?|skus?)"
    r"|\bmodels?\b|\bskus?\b|\bstyles?\s*#", re.I)
_LOT_CUE = re.compile(
    r"\b(?:lots?|batch(?:es)?|date|production|tracking|manufactur\w*|run)\s*(?:numbers?|nos?\b\.?|#|codes?)"
    r"|\bdate codes?\b|\blot\b|\bbatch\b", re.I)
_SERIAL_CUE = re.compile(r"\bserial\s*(?:numbers?|nos?\b\.?|#)?", re.I)
_UPC = re.compile(r"\b(\d{12,13})\b")
_OPEN = re.compile(
    r"(begin(?:s|ning)?|start(?:s|ing)?|end(?:s|ing))\s+(?:with|in)|\ball models\b|various models|more than \d+ (?:different )?models"
    r"|models? (?:such as|like)|other models|among the models|any model|first (?:\w+ ){0,3}digits|last (?:\w+ ){0,3}digits|\bx{2,}\b"
    r"|see (?:the )?(?:chart|table|list|website|full list)|for a (?:complete|full) list|\.\.\.", re.I)
_UNIT = re.compile(
    r"^\s*(?:-|\s)?(?:inch|in\.|feet|foot|ft|pounds?|lbs?|ounces?|oz|months?|years?|days?|hours?|percent|%|mm|cm|mAh|volts?|watts?|degrees|"
    r"pieces?|pack|count|different|units?|million|thousand|colors?|cents|cc\b|types?|of the)", re.I)
_NOTCODE = re.compile(
    r"^(?:(?:19|20)\d\d(?:-(?:19|20)?\d\d)?|\d{1,2}(?:st|nd|rd|th)|\d+(?:in|ft|lb|lbs|oz|mm|cm|mah|cc|v|w|pc|pcs)|\d+-(?:inch|piece|pack|in|year|month|foot|count|pound|volt|speed)s?.*"
    r"|\d{1,2}/\d{1,2}/\d{2,4}|\d+-in-\d+|\d+/\d+|\d|800-.*|\d{3}-\d{3}-\d{4}|\d{3}-\d{4}|\d{1,3}(?:\.\d+)?)$", re.I)


def _is_code(tok, after):
    return (any(c.isdigit() for c in tok) and len(norm_code(tok)) >= 2
            and not _NOTCODE.match(tok) and not _UNIT.match(after)
            and not tok.lower().startswith(("www", "http")))


def _codes_after(text, cue, stops, limit=700, gap=70):
    """Codes that follow a cue, stopping at another cue or a long run of prose."""
    out = []
    for m in cue.finditer(text):
        pos, end = m.end(), min(len(text), m.end() + limit)
        for s in stops:
            sm = s.search(text, m.end(), end)
            if sm:
                end = min(end, sm.start())
        last = pos
        for c in _CODE.finditer(text, pos, end):
            if c.start() - last > gap:
                break
            tok = c.group(1)
            after = text[c.end():c.end() + 14]
            direct = len(out) == 0 or c.start() - last <= 12
            short_ok = direct and re.fullmatch(r"\d{2,3}", tok) and not _UNIT.match(after)
            if _is_code(tok, after) or short_ok:
                out.append(tok)
                last = c.end()
    return list(dict.fromkeys(out))


def _parse(s, end, year=None):
    t = fold(s).replace(".", "").replace(",", " ").strip()
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", t)
    try:
        if m:
            y = int(m[3])
            y += (1900 if y > 60 else 2000) if y < 100 else 0
            return date(y, int(m[1]), int(m[2]))
        y = re.search(r"(?:19|20)\d\d", t)
        year = int(y.group()) if y else year
        if not year:
            return None
        mon = next((MONTHS[w] for w in t.split() if w in MONTHS), None)
        day = re.search(r"\b(\d{1,2})\b", t)
        if not mon:
            return date(year, 12, 31) if end else date(year, 1, 1)
        d = int(day.group()) if day else (calendar.monthrange(year, mon)[1] if end else 1)
        return date(year, mon, d)
    except ValueError:
        return None


def made_ranges(text):
    out, used = [], []
    for m in _RANGE.finditer(text):
        hi = _parse(m[2], True)
        lo = _parse(m[1], False, hi.year if hi else None)
        if lo and hi and lo <= hi:
            out.append((lo, hi))
            used.append(m.span())
    free = lambda m: not any(a <= m.start() < b for a, b in used)
    for m in _BEFORE.finditer(text):
        d = _parse(m[1], False)
        if d and free(m):
            out.append((date.min, d))
    for m in _AFTER.finditer(text):
        d = _parse(m[1], True)
        if d and free(m):
            out.append((d, date.max))
    if not out:
        for m in _IN.finditer(text):
            lo, hi = _parse(m[1], False), _parse(m[1], True)
            tail = text[m.end():m.end() + 30]
            if re.match(r"\s*,?\s*(?:or|and)\s+(?:earlier|before|prior)", tail, re.I):
                lo = date.min
            elif re.match(r"\s*,?\s*(?:or|and)\s+(?:later|after|newer)", tail, re.I):
                hi = date.max
            if lo and hi:
                out.append((lo, hi))
    return out


_NUM_RANGE = re.compile(
    r"(?:between|from|range[sd]?(?: of| from)?|numbers?|codes?|nos?\.?|and|,|;|:)?\s*#?(\d{4,14})\s*(?:-|\u2013|to|through|thru|and)\s*#?(\d{4,14})\b", re.I)


def num_ranges(text, cue):
    """Digit ranges stated within a serial or lot passage: 'serial numbers between 050503 and 121103'."""
    out = []
    for m in cue.finditer(text):
        for r in _NUM_RANGE.finditer(text, m.end(), min(len(text), m.end() + 400)):
            a, b = r.groups()
            joined_by_and = re.search(r"\band\b", r.group()[len(a):], re.I)
            if joined_by_and and not re.search(r"between|from", text[max(0, r.start() - 12):r.end()], re.I):
                continue              # "codes 1234 and 5678" is a list, not a range
            if len(a) == len(b) and in_range(a, a, b) and [a, b] not in out:
                out.append([a, b])
    return out


def _as_date(s):
    """MMDDYY or MMDDYYYY codes do not sort numerically, so read them as dates."""
    if len(s) not in (6, 8):
        return None
    y = int(s[4:])
    if len(s) == 6:
        y += 1900 if y > 60 else 2000
    elif not 1960 <= y <= 2040:
        return None
    try:
        return date(y, int(s[:2]), int(s[2:4]))
    except ValueError:
        return None


def in_range(x, lo, hi):
    """True/False, or None when x is not comparable with the range."""
    if not x.isdigit() or len(x) != len(lo):
        return None
    dates = [_as_date(v) for v in (x, lo, hi)]
    if dates[1] and dates[2] and dates[1] <= dates[2]:
        return dates[1] <= dates[0] <= dates[2] if dates[0] else None
    return int(lo) <= int(x) <= int(hi)


_WHERE = re.compile(
    r"\b(?:printed|located|found|stamped|engraved|embossed|molded|imprinted|sewn|affixed|label(?:ed)?|sticker|tag)\b", re.I)


def where_hint(text, kind):
    cue = {"model": r"model|item number|style|sku|product number", "made": r"manufactur|date|production",
           "lot": r"lot|batch|date code|production code|tracking", "serial": r"serial"}[kind]
    for s in re.split(r"(?<=[a-z0-9)\"\u201d])[.;]\s+", re.sub(r"\s+", " ", text)):
        s = s.strip()
        if 20 < len(s) < 320 and _WHERE.search(s) and re.search(cue, s, re.I):
            return s.rstrip(".") + "."
    return None


# The recall is limited by a lot or date code even if we failed to read which ones.
_LOT_SCOPE = re.compile(r"\b(?:only|with|following|bearing|have|has)\b[^.]{0,60}\b(?:lots?|batch|date|production)\s*(?:numbers?|codes?)", re.I)


def conditions(text):
    text = re.sub(r"\s+", " ", text)
    models = _codes_after(text, _MODEL_CUE, [_LOT_CUE, _SERIAL_CUE, re.compile(r"\bupc\b", re.I)])
    lots = _codes_after(text, _LOT_CUE, [_MODEL_CUE, _SERIAL_CUE])
    slash = re.findall(r"\b(?:lots?|batch|date codes?)\s*(?:numbers?|codes?)?\s*((?:\d{2}/\d{2,4}(?:\s*(?:,|and|or)\s*)*)+)", text, re.I)
    lots += [x for g in slash for x in re.findall(r"\d{2}/\d{2,4}", g)]
    lot_ranges = num_ranges(text, _LOT_CUE)
    serial = bool(re.search(r"serial\s*(?:numbers?|nos?\.?)?[^.]{0,80}\d{3,}", text, re.I))
    every = [c.group(1) for c in _CODE.finditer(text) if _is_code(c.group(1), text[c.end():c.end() + 14])]
    return {
        "models": models,
        "models_closed": bool(models) and not _OPEN.search(text),
        "lots": lots,
        "lot_ranges": lot_ranges,
        "lot_scoped": bool(lots or lot_ranges or _LOT_SCOPE.search(text)),
        "serial_ranges": num_ranges(text, _SERIAL_CUE),
        "serial": serial,
        "made": [(a.isoformat(), b.isoformat()) for a, b in made_ranges(text)],
        "codes": sorted({norm_code(c) for c in every + models + lots if len(norm_code(c)) >= 2}),
        "upcs": sorted(set(_UPC.findall(text))),
    }

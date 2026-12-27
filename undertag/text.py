"""Text helpers: tokens, product-type groups, code normalisation."""
import re
import unicodedata

STOP = set("""a an and are as at by for from in into is it its of on or the to with this that these those was were be
recall recalls recalled recalling involves includes include product products sold cpsc inc llc ltd co corp company
due risk hazard hazards brand branded model models number numbers new children childrens child kids kid baby babies infant
infants toddler toddlers""".split())

# Words that mean the same kind of item on a shop floor.
TYPE_GROUPS = [
    "stroller strollers carriage pram buggy pushchair jogger",
    "crib cribs cot cots",
    "playpen playpens playard playards playyard playyards",
    "bassinet bassinets cradle cradles",
    "highchair highchairs",
    "carseat carseats",
    "carrier carriers sling slings",
    "swing swings",
    "walker walkers",
    "bouncer bouncers rocker rockers",
    "lounger loungers",
    "dresser dressers chest chests drawers",
    "bed beds bunk bunkbed",
    "helmet helmets",
    "bicycle bicycles bike bikes tricycle tricycles trike",
    "scooter scooters",
    "gate gates",
    "monitor monitors",
    "rattle rattles teether teethers",
    "mattress mattresses",
    "pajama pajamas pyjamas sleepwear nightgown nightgowns robe robes bathrobe bathrobes",
    "atv atvs",
    "truck trucks car cars vehicle vehicles",
    "hoodie hoodies sweatshirt sweatshirts",
    "stool stools",
    "chair chairs seat seats",
    "rail rails",
    "block blocks",
    "doll dolls",
]
_GROUP = {w: g.split()[0] for g in TYPE_GROUPS for w in g.split()}
_PHRASES = [
    (re.compile(r"\bhigh[ -]chair(s?)\b"), "highchair"),
    (re.compile(r"\bcar[ -]seat(s?)\b"), "carseat"),
    (re.compile(r"\b(play[ -]?yard|playard|play[ -]pen|pack[ -](n|and|'n'?)[ -]play)(s?)\b"), "playpen"),
    (re.compile(r"\ball[ -]terrain vehicle(s?)\b"), "atv"),
]


def fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.replace("\u2019", "'").replace("\u2018", "'").lower()


def words(s):
    s = fold(s)
    for rx, rep in _PHRASES:
        s = rx.sub(rep, s)
    s = re.sub(r"'s\b", "", s).replace("'", "")
    return re.findall(r"[a-z0-9]+", s)


def stem(w):
    if w in _GROUP:
        return _GROUP[w]
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def terms(s):
    return [stem(w) for w in words(s) if w not in STOP]


def squash(s):
    """'Graco Inc.' -> 'graco inc' -> 'gracoinc'; survives spacing differences."""
    return re.sub(r"[^a-z0-9]", "", fold(s))


def norm_code(s):
    return re.sub(r"[^A-Z0-9]", "", fold(s).upper())


_OCR = str.maketrans("OQDILSBZG", "000115826")


def ocr_code(s):
    """Collapse characters that cameras and worn labels confuse."""
    return norm_code(s).translate(_OCR)


def within_one_edit(a, b):
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i + (len(a) == len(b)):] == b[i + 1:]

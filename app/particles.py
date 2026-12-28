"""Solutions compared by the particles they hold: 0.2 M CaBr₂ gives 0.6, 0.3 M CH₃COOH a little over 0.3, 0.3 M sugar 0.3. Which one boils highest, freezes lowest or has the greatest osmotic pressure
then follows by counting. Anything that cannot be read or compared for certain is refused."""
import re
from math import gcd
from exact import molar

ONE = "lithium Li|sodium Na|potassium K|rubidium Rb|cesium Cs|caesium Cs|ammonium NH4|silver Ag|magnesium Mg|calcium Ca|strontium Sr|barium Ba|zinc Zn|cadmium Cd|nickel Ni|cobalt Co|manganese Mn|copper Cu|iron Fe|lead Pb|aluminum Al|aluminium Al|chromium Cr"
TWO = "fluoride F|chloride Cl|bromide Br|iodide I|hydroxide OH|nitrate NO3|nitrite NO2|perchlorate ClO4|chlorate ClO3|permanganate MnO4|cyanide CN|bicarbonate HCO3|hydrogen carbonate HCO3|acetate CH3COO|ethanoate CH3COO|sulfate SO4|sulphate SO4|sulfite SO3|thiosulfate S2O3|carbonate CO3|chromate CrO4|dichromate Cr2O7|oxalate C2O4|sulfide S|phosphate PO4"
CATION, ANION = ({k.rsplit(" ", 1)[0]: k.rsplit(" ", 1)[1] for k in x.split("|")} for x in (ONE, TWO))
PLUS = {**dict.fromkeys("Li Na K Rb Cs NH4 Ag".split(), (1,)), **dict.fromkeys("Mg Ca Sr Ba Zn Cd Ni Co Mn Cu Pb".split(), (2,)), "Al": (3,), "Cr": (3,), "Fe": (2, 3)}
MINUS = {**dict.fromkeys("F Cl Br I OH NO3 NO2 ClO4 ClO3 MnO4 CN SCN HCO3 CH3COO C2H3O2 CH3CO2 HCOO".split(), 1), **dict.fromkeys("SO4 SO3 S2O3 CO3 CrO4 Cr2O7 C2O4 S".split(), 2), "PO4": 3}
SUGAR = r"glucose|fructose|sucrose|dextrose|table sugar|sugar|urea|ethylene glycol|glycerol|glycerin|methanol|ethanol|acetone"
MOLECULE = set("C6H12O6 C12H22O11 CO(NH2)2 (NH2)2CO NH2CONH2 CH4N2O C2H6O2 C2H4(OH)2 HOCH2CH2OH C3H8O3 C3H5(OH)3 CH3OH C2H5OH CH3CH2OH C2H6O CH4O".split()); VOLATILE = r"methanol|\bethanol|acetone|CH3OH|C2H5OH|CH3CH2OH|C2H6O$|CH4O$"
STRONG = set("HCl HBr HI HNO3 HClO4 HClO3".split()); WEAK = set("CH3COOH HC2H3O2 C2H4O2 HF HCN HNO2 H2CO3 HCOOH H2S HClO HOCl H2SO3 H3PO4 NH3 C6H5COOH HC7H5O2".split())
NAMED = {"acetic acid": "CH3COOH", "ethanoic acid": "CH3COOH", "hydrofluoric acid": "HF", "nitrous acid": "HNO2", "phosphoric acid": "H3PO4", "ammonia": "NH3", "hydrochloric acid": "HCl", "nitric acid": "HNO3"}
AN = "|".join(sorted(map(re.escape, MINUS), key=len, reverse=True)); CT = "|".join(sorted(PLUS, key=len, reverse=True))
WORD = re.compile(rf"\b(?:({'|'.join(CATION)})(?:\s?\((I{{1,3}}|IV|V|VI)\))?\s+({'|'.join(sorted(ANION, key=len, reverse=True))})|({'|'.join(NAMED)})|({SUGAR})|(pure water|distilled water))\b", re.I)
FORM = re.compile(r"(?<![A-Za-z\d(])(?:[A-Z][a-z]?\d*|\((?:[A-Z][a-z]?\d*)+\)\d*){1,9}(?:·\d*H2O)?(?![a-z\d])")
UNIT = r"(?:mol(?:es?)?\s?(?:/|per)\s?(?:L|dm3|kg|liter|litre)|mol\s?(?:L|dm|kg)\s?-[13]|molal|molar|M|m)(?![A-Za-z/])"
CONC = re.compile(rf"(?<![\d.])(\d*\.?\d+)\s?-?\s?({UNIT}|g(?:rams?)?(?![A-Za-z/]))")


def soluble(c, a):
    if c in ("Li", "Na", "K", "Rb", "Cs", "NH4") or a in ("NO3", "NO2", "ClO4", "ClO3", "CH3COO", "C2H3O2", "CH3CO2", "MnO4", "HCO3"): return True
    if a in ("Cl", "Br", "I"): return c not in ("Ag", "Pb")
    if a == "SO4": return c not in ("Ba", "Sr", "Pb", "Ca", "Ag")
    return a == "OH" and c in ("Ba", "Sr")


def salt(f):
    """Ions of one formula unit of a soluble salt or strong base, or None."""
    f = re.sub(r"·\d*H2O$", "", f); m = re.fullmatch(rf"(CH3COO|HCOO|CH3CO2)(Li|Na|K)", f)
    if m: return 2
    m = re.fullmatch(rf"(?:\((NH4)\)(\d+)|({CT})(\d*))(?:\(({AN})\)(\d+)|({AN})(\d*))", f)
    if not m: return None
    c, n, a, k = m.group(1) or m.group(3), int(m.group(2) or m.group(4) or 1), m.group(5) or m.group(7), int(m.group(6) or m.group(8) or 1)
    if m.group(8) and a not in ("F", "Cl", "Br", "I", "S"): return None
    return n + k if any(n * q == k * MINUS[a] for q in PLUS[c]) and soluble(c, a) else None


def ions(m, word):
    """-> (fewest, most) particles from one formula unit; a weak acid or base gives a little over 1."""
    if not word:
        f = m.group(0); s = salt(f); return (s, s) if s else (1, 1) if f in MOLECULE else (2, 2) if f in STRONG else (1, 1.3) if f in WEAK else None
    if m.group(6): return 0, 0
    if m.group(5): return 1, 1
    if m.group(4): return (2, 2) if NAMED[m.group(4).lower()] in STRONG else (1, 1.3)
    c, a, r = CATION[m.group(1).lower()], ANION[m.group(3).lower()], m.group(2); q = PLUS[c]
    if r: q = ({"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6}[r.upper()],)
    if len(q) != 1 or not soluble(c, a): return None
    g = gcd(q[0], MINUS[a]); return ((q[0] + MINUS[a]) // g,) * 2


def clean(t): return re.sub(r"[−–]", "-", re.sub(r"[*•∙⋅]", "·", re.sub(r"[$_{}]|\\text|\\mathrm|\\,", "", t.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉³¹⁻", "012345678931-")))))


def read(t, shared=None):
    """Every solution named in the text -> [(name, fewest particles, most, volatile)], or None when one cannot be read."""
    found = [(m.start(), m.end(), m, True) for m in WORD.finditer(t)]
    for m in FORM.finditer(t):
        if not any(a <= m.start() < b for a, b, _, w in found if w) and (ions(m, False) or len(re.findall(r"[A-Z]", m.group(0))) > 1 and re.search(r"\d", m.group(0))): found.append((m.start(), m.end(), m, False))
    out, last, used = [], None, set()
    for a, b, m, w in sorted(found, key=lambda x: x[0]):
        i = ions(m, w)
        if i is None: return None
        c = [x for x in CONC.finditer(t) if x.end() <= a and re.fullmatch(r"\s*(?:aqueous\s*|aq\.?\s*|anhydrous\s*|solutions?\s*|of\s*|an?\s*|the\s*)*", t[x.end():a])]; gram = bool(c) and c[-1].group(2)[0] == "g"
        if not c and last and re.fullmatch(r"\s*[,(=:]?\s*(?:which is |or )?\s*", t[last:a]) and out and out[-1][1] == out[-1][4] * i[0]: last = b; continue     # "0.2 M KBr, potassium bromide": the same thing twice
        k = float(c[-1].group(1)) if c else 1.0 if i == (0, 0) else shared; last = b
        if k is None: return None
        if gram:
            part = m.group(0).split("·"); mass = None if w else [molar(x) if j == 0 else int(re.match(r"\d*", x).group(0) or 1) * 18 for j, x in enumerate(part)]
            if not mass or None in mass: return None
            k = round(k / sum(mass), 4)
        if c: used.add("g" if gram else "m" if re.search(r"^m$|molal|kg", c[-1].group(2)) else "M")
        n = (c[-1].group(0).strip() + " " if c else "") + m.group(0); out.append((n, k * i[0], k * i[1], bool(re.search(VOLATILE, m.group(0))), k))
    return out if len(used) < 2 else None


def more(a, b): return a[1] > b[2] + 1e-9 or abs(a[1] - b[2]) < 1e-9 and a[2] > a[1] and b[2] == b[1]                    # a weak acid holds a little more than sugar of the same concentration
def equal(a, b): return a[1] == a[2] and b[1] == b[2] and abs(a[1] - b[1]) < 1e-9


HOT = [(r"(?:freezing|melting)[- ]points? (?:depression|lowering)|(?:depression|lowering|decrease|drop) (?:of|in) (?:the )?freezing", 1, "freezing point depression"), (r"boiling[- ]points? elevation|(?:elevation|rise|increase) (?:of|in) (?:the )?boiling", 1, "boiling point elevation"),
       (r"vapou?r[- ]pressure lowering|(?:lowering|decrease|drop) (?:of|in) (?:the )?vapou?r", 1, "vapor pressure lowering"), (r"boiling|\bb\.?p\b", 1, "boiling point"), (r"freezing|melting", -1, "freezing point"), (r"osmotic", 1, "osmotic pressure"), (r"vapou?r[- ]pressure", -1, "vapor pressure")]


def best(items, sup, name):
    """The one solution with the highest or lowest value of a property, or None when that is not certain."""
    d = next(s for _, s, n in HOT if n == name) * (1 if UP.fullmatch(sup) else -1); x = [x for x in items if all(x is y or (more(x, y) if d > 0 else more(y, x)) for y in items)]
    return x[0] if len(x) == 1 and not (any(y[3] for y in items) and (x[0][3] or d < 0)) else None


UP = re.compile(r"highest|greatest|largest|most|maximum|higher|greater|biggest", re.I); SUP = r"\b(highest|greatest|largest|most|maximum|higher|greater|biggest|lowest|smallest|least|minimum|lower)\b"
PROP = "|".join(f"(?P<p{i}>{r})" for i, (r, _, _) in enumerate(HOT)); PAIR = re.compile(rf"{SUP}\s+(?:\w+\s+){{0,2}}?(?:{PROP})", re.I)
def pair(m): return m.group(1).lower(), next(HOT[i][2] for i in range(len(HOT)) if m.group(f"p{i}"))
def tail(n): return n.split(" ", 2)[2] if re.match(r"[\d.]+ ", n) else n                                               # "0.2 M KBr" -> "KBr"


def claims(x, items):
    """'NaCl has the highest boiling point & the lowest vapor pressure' -> True or False, None when it says something else."""
    at = sorted((x.find(tail(i[0])), n) for n, i in enumerate(items) if tail(i[0]) in x); ps = list(PAIR.finditer(x)); out = []
    for m in ps:
        who = [n for a, n in at if a < m.start()]; b = best(items, *pair(m))
        if not who or b is None: return None
        out.append(items[who[-1]] is b)
    return all(out) if out else None


def facts(stem, options=None):
    t = clean(stem); o = {L: clean(x) for L, x in (options or {}).items()}; whole = t + " " + " ".join(o.values())
    if not re.search(r"boiling|freezing|melting|osmotic|vapou?r[- ]pressure", whole, re.I) or len(t) > 700 or re.search(r"calculate|molar mass|density|unknown", whole, re.I): return ""
    if re.search(r"\bg(?:rams?)?\b", whole) and not re.search(r"(?:in|with|to|per) (?:\d+ ?k?g|the same|equal|\d+ ?mL)", t): return ""
    same = re.search(rf"(?<![\d.])(\d*\.?\d+)\s?-?\s?{UNIT}\s+(?:aqueous )?solutions\b", t); shared = float(same.group(1)) if same else 1.0 if re.search(r"equimolar|equimolal|(?:equal|same|identical) (?:molar |molal )?(?:concentration|molalit|molarit)|equally concentrated", t, re.I) else None
    each = {L: read(x, shared) for L, x in o.items()}; single = len(o) > 2 and all(v and len(v) == 1 for v in each.values())
    items = [v[0] for v in each.values()] if single else read(t, shared)
    if not items or len(items) < 2 or len({x[0] for x in items}) != len(items): return ""
    def line(x):
        k, n = x[4], x[0]
        return f"{n}: 0" if not x[2] else f"{n} (weak, ionizes only a little): a little over {k:g}" if x[2] > x[1] else f"{n}: {k:g} × {x[1] / k:g} = {round(x[1], 4):g}"
    out = "particles = " + ("moles (mass ÷ molar mass)" if re.search(r"\d g", items[0][0]) else "concentration") + " × particles from each formula unit: " + "; ".join(map(line, items)) + ". More particles: higher boiling point, lower freezing point, lower vapor pressure, higher osmotic pressure"
    if re.search(r"\bnot\b|except|incorrect|false", t, re.I): return out
    rank = re.search(r"\b(increasing|decreasing|ascending|descending)\b|(highest|greatest|largest) to (?:the )?(?:lowest|smallest|least)|(lowest|smallest|least) to (?:the )?(?:highest|greatest|largest)", t, re.I); ps = [pair(m) for m in PAIR.finditer(t)]
    if rank:
        props = [(s, n) for r, s, n in HOT if re.search(r, t, re.I)]; props = [p for p in props if not any(p[1] != q[1] and p[1].split()[0] == q[1].split()[0] and len(q[1]) > len(p[1]) for q in props)]
        if len(props) != 1: return out
        s, name = props[0]; first = -1 if re.match(r"incr|asc", rank.group(1) or "", re.I) or rank.group(3) else 1; hit = []
        for L, x in o.items():
            seq = [items[i] for _, i in sorted((x.find(tail(y[0])), i) for i, y in enumerate(items) if tail(y[0]) in x)]; d = 1 if ">" in x and "<" not in x else -1 if "<" in x and ">" not in x else first if not re.search("[<>]", x) else 0
            if len(seq) == len(items) and d and all(more(a, b) if d * s > 0 else more(b, a) for a, b in zip(seq, seq[1:])): hit.append(L)
        return out + (f". Sorted by {name} this gives {o[hit[0]].strip(' .')}, which is option {hit[0]}" if len(hit) == 1 else "")
    if not ps:
        say = {L: claims(x, items) for L, x in o.items()}; hit = [L for L, v in say.items() if v]
        return out + (f". True for these solutions: {o[hit[0]].strip(' .')}, which is option {hit[0]}" if len(hit) == 1 and None not in say.values() else "")
    top = [best(items, *p) for p in ps]
    if None in top or len(ps) > 3: return out
    if len(ps) == 1: hit = [L for L, v in each.items() if v and v[0][0] == top[0][0]] if single else [L for L, v in each.items() if v and len(v) == 1 and tail(v[0][0]) == tail(top[0][0])]
    else: hit = [L for L, x in o.items() if (r := read(x, shared)) is not None and [tail(y[0]) for y in r] == [tail(y[0]) for y in top]]
    return out + "".join(f". The {a} {n}: {b[0]}" for (a, n), b in zip(ps, top)) + (f", which is option {hit[0]}" if len(hit) == 1 else "")

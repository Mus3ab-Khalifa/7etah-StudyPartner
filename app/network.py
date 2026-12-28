"""Circuits with parts in series and parts in parallel, described in words. Works them out exactly and says which joins lead there."""
import re

NUM = r"\d+(?:\.\d+)?(?:\s?[x*]\s?10\s?\^?\s?\(?[+-]?\d+\)?)?"
UNIT = r"(?:([kMmunp])?(?:(Ω|ohms?\b)|(F\b|farads?\b))|(microfarads?\b))"
MANY = dict(two=2, three=3, four=4, five=5, six=6)
SCALE = {"": 1, "k": 1e3, "M": 1e6, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12}
STOP = re.compile(r"impedance|reactance|\bRLC\b|\bLCR\b|\bR[LC]\b|\bX_?\s?[CL]\b|phasor|alternating|\bAC\b|switch|galvanometer|ammeter|voltmeter|bridge|shunt|unknown|remove|disconnect|reconnect|isolated|dielectric|instead|\bratio\b|must|should|needed|to (?:produce|get|give|obtain)|inductor|\bmH\b|\bHz\b|\bcube\b|infinite|\d, ?000|fully charged|\bRC\b|time constant|\bpoint [A-Z]\b", re.I)
SUB = "₀₁₂₃₄₅₆₇₈₉"


def number(s):
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(?:[x*]10\^?\(?([+-]?\d+)\)?)?", s.replace(" ", "")); return float(m.group(1)) * 10 ** int(m.group(2) or 0)


def show(v, n=3):
    s = f"{v:.{n}g}"
    if "e" in s:
        if 1e-3 <= abs(v) < 1e5: return f"{v:.0f}" if abs(v) >= 1 else f"{float(s)}"
        a, e = s.split("e"); return f"{a}×10" + str(int(e)).translate(str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻"))
    return s


class Part:
    def __init__(self, value, name=""): self.value, self.name, self.n = value, name, 0


def _tokens(t):
    """The words that matter, in order: parts, joins (S or P, with or without a second side), references to what was just joined, stops."""
    names = {}
    def given(m): names[m.group(1) + m.group(2)] = number(m.group(3)) * SCALE[m.group(4) or ("u" if m.group(7) else "")]; kinds.add("R" if m.group(5) else "C"); return f" «{m.group(1)}{m.group(2)}» "
    kinds = set()
    sign = rf"\b([RC])\s?_?(\d)\s*(?:=|is|of)\s*({NUM})\s*{UNIT}"; told = re.sub(sign, " ", t); marked = re.sub(sign, given, t)
    t = told if names and all(re.search(rf"\b{k[0]}\s?_?{k[1]}\b", told) for k in names) else marked      # the values may stand apart from the sentence that joins them
    if names: t = re.sub(r"(?<!«)\b([RC])\s?_?(\d)\b(?!»)", lambda m: f" «{m.group(1)}{m.group(2)}» " if m.group(1) + m.group(2) in names else m.group(0), t)
    lead = rf"((?:{NUM}\s*,\s*)*{NUM}\s*,?\s*and\s*)(?={NUM}\s*-?\s*{UNIT})"                         # "4.0, 6.0 and 10.0 Ω": every number has the unit of the last
    def spread(m): u = re.match(rf"{NUM}\s*-?\s*({UNIT})", t[m.end():]).group(1); return re.sub(NUM, lambda k: k.group(0) + " " + u, m.group(1))
    t = re.sub(lead, spread, t)
    out, used = [], {}
    join = r"(?:in|into)?\s*{}(?:ly)?"
    pat = re.compile("|".join([
        rf"(?P<each>\b(two|three|four|five|six)\s+(?:identical |equal |similar )?(?:resistors|capacitors|resistances|capacitances),?\s*(?:each )?(?:of |with |having )?(?:a )?(?:resistance |capacitance |value )?(?:of )?({NUM})\s*-?\s*{UNIT}\s*(?:each))",
        rf"(?P<many>\b(two|three|four|five|six)\s+(?:identical |equal |similar )?({NUM})\s*-?\s*{UNIT})",
        rf"(?P<one>(?P<the>\bthe (?:same )?)?(?P<v>{NUM})\s*-?\s*{UNIT.replace('([kMmunp])', '(?P<pre>[kMmunp])').replace('(Ω', '(?P<ohm>Ω').replace('(F', '(?P<far>F').replace('(micro', '(?P<mic>micro')})",
        r"(?P<named>«([RC]\d)»)",
        r"(?P<group>\b(?P<gk>series|parallel)\s+(?:combination|arrangement|pair|group|connection|network|set|branch(?:es)?)\s+(?:of|with|containing|made (?:of|from|up of))\b)",
        r"(?P<withs>\b(?P<wk>series|parallel)\s+(?:with|to)\b)",
        r"(?P<post>\b(?P<pk>series|parallel)\b(?!\s+(?:circuit|combination|arrangement|pair|group|connection|network|plate)))",
        r"(?P<ref>\b(?:(?:this|that|the|their|whole|entire|resulting|equivalent)\s+)+(?:(?:series|parallel)\s+)?(?:combination|pair|group|arrangement|set|network|branch|whole|result|connection|two|three|both)\b|\bwhich\b|\bthem\b|\bthey\b|\bthese\b|\ball(?: of (?:it|this|that|them))?\b|\bthe whole\b|\bthis\b(?=\s+(?:is|in)\b)|\bboth\b)",
        r"(?P<ask>(?:^|(?<=[.;?!]\s)|(?<=,\s))(?:what|find|calculate|determine|how|which|compute|evaluate)\b)",
        r"(?P<stop>[.;?!](?:\s|$)|\n)"]), re.I)
    for m in pat.finditer(t):
        k = m.lastgroup if m.lastgroup in ("each", "many", "one", "named", "group", "withs", "post", "ref", "ask", "stop") else next(x for x in ("each", "many", "one", "named", "group", "withs", "post", "ref", "ask", "stop") if m.group(x))
        if k in ("each", "many"):
            g = [x for x in m.groups() if x is not None]; w = re.match(r"(\w+)", m.group(0)).group(1).lower(); u = re.search(rf"({NUM})\s*-?\s*{UNIT}", m.group(0)); kinds.add("R" if u.group(3) else "C")
            v = number(u.group(1)) * SCALE[u.group(2) or ("u" if u.group(5) else "")]; out.append(("parts", [Part(v) for _ in range(MANY[w])])); used[v] = 1
        elif k == "one":
            kinds.add("R" if m.group("ohm") else "C"); v = number(m.group("v")) * SCALE[m.group("pre") or ("u" if m.group("mic") else "")]
            if m.group("the") and v in used: continue                                      # "the 6 Ω resistor" is one we already have
            used[v] = 1; inner = re.search(r"internal resistance[^.;]{0,16}$", t[:m.start()], re.I) or re.match(r"[\s-]*internal", t[m.end():], re.I)
            out.append(("inner", Part(v, "r")) if inner else ("parts", [Part(v)]))
        elif k == "named":
            nm = re.search(r"[RC]\d", m.group(0)).group(0)
            if nm not in used: out.append(("parts", [Part(names[nm], nm)])); used[nm] = 1
            else: out.append(("again", nm))
        elif k in ("group", "withs", "post"): out.append((k, m.group(dict(group="gk", withs="wk", post="pk")[k]).lower()[0]))
        else: out.append((k, None))
    return out, kinds, names


def _join(kind, sides):
    flat = []
    for s in sides: flat += s[1] if isinstance(s, tuple) and s[0] == kind else [s]
    return kind, flat


def _tree(tokens):
    """-> the nested joins, or None when the words do not settle them completely."""
    last, items, op, first, inner = None, [], None, None, None
    def close():
        nonlocal last, items, op, first
        if first and len(items) > 1: items = [_join(first, items)]
        first = None
        if op:
            if not items: return False
            last, items, op = _join(op[0], op[1] + items), [], None
        elif len(items) == 1 and isinstance(items[0], tuple): last, items = items[0], []
        return True
    for i, (k, x) in enumerate(tokens):
        if k == "parts": items += x
        elif k == "inner":
            if inner: return None
            inner = x
        elif k == "group": 
            if items and not op: return None
            if first: return None
            if items: return None
            first = x
        elif k == "post":
            if not items and last is None: first = x; continue
            if not items: return None                                                     # a second join with nothing new
            if len(items) < 2: return None
            if first: return None
            g = _join(x, items); items = [g]
            if op: last, items, op = _join(op[0], op[1] + [g]), [], None
            else: last, items = g, []
        elif k == "withs":
            if op:
                if not close(): return None
            elif first and items: items = [_join(first, items)] if len(items) > 1 else items; first = None
            left = items or ([last] if last is not None else [])
            if not left: return None
            if items and last is not None and not any(j == "ref" for j, _ in tokens[i + 1:i + 3]): return None      # two separate circuits
            if not items: last = None
            op, items = (x, left), []
        elif k == "ref":
            if op and not items:
                if last is None: return None
                items = [last]; last = None; continue
            if op or first:
                if not close(): return None
            if last is not None and not items: items = [last]; last = None
        elif k == "stop":
            if op and not items: continue
            if op or first and items:
                if not close(): return None
        elif k == "ask":
            if not items and not op and last is not None: break                           # the circuit is complete: the rest only asks about it
    if not close() or items or op or last is None or not isinstance(last, tuple): return None
    return _join("s", [last, inner]) if inner else last


def parts(node): return [node] if isinstance(node, Part) else [p for x in node[1] for p in parts(x)]
def mixed(node): return any(isinstance(x, tuple) for x in node[1])


def total(node, kind):
    if isinstance(node, Part): return node.value
    v = [total(x, kind) for x in node[1]]; return sum(v) if (node[0] == "s") == (kind == "R") else 1 / sum(1 / x for x in v)


def share(node, kind, volts):
    """The voltage over every part."""
    if isinstance(node, Part): node.volts = volts; return
    T = total(node, kind)
    for x in node[1]: share(x, kind, volts if node[0] == "p" else volts * (total(x, kind) / T if kind == "R" else T / total(x, kind)))


def read(stem):
    """-> dict(kind, tree, volts) or None. stem: plain text with uF and Ω as units."""
    if STOP.search(stem) or not (re.search(r"\bseries\b", stem, re.I) and re.search(r"\bparallel\b", stem, re.I)): return None
    V = {number(x) for x in re.findall(rf"({NUM})\s*-?\s*(?:V\b|volts?\b)", stem)}
    if len(V) > 1: return None
    bat = rf"(?:a|an|the)?\s*{NUM}\s*-?\s*(?:V\b|volts?\b)[\s-]*(?:emf device|(?:ideal )?(?:battery|source|supply|cell|emf))"
    stem = re.sub(rf"((?:series|parallel) (?:with|to)) {bat}\s*(?:and|,)", r"\1", stem, flags=re.I)
    t = re.sub(rf"(?:(?:,|and|with|to|across|by|over|from)\s+)?(?:a|an|the)?\s*(?:(?:battery|source|cell|supply|e\.?m\.?f\.?)\s*(?:of|with|=)?\s*(?:e\.?m\.?f\.?|voltage)?\s*(?:of|=)?\s*)?{NUM}\s*-?\s*(?:V\b|volts?\b)[\s-]*(?:emf device|(?:ideal )?(?:battery|source|supply|cell|power supply|emf)|potential difference)?", " ", stem)
    try: toks, kinds, names = _tokens(t)
    except (AttributeError, KeyError, ValueError): return None
    if len(kinds) != 1: return None
    tree = _tree(toks)
    if not tree or not mixed(tree): return None
    ps = parts(tree); n = sum(len(x) for k, x in toks if k == "parts") + sum(k == "inner" for k, _ in toks)
    if len(ps) != n or not 3 <= n <= 7 or (names and {p.name for p in ps if p.name != "r"} != set(names)): return None
    return dict(kind=kinds.pop(), tree=tree, volts=V.pop() if V else None)


ELEM = rf"(?:({NUM})\s*-?\s*{UNIT}|([RC]\s?_?\d))"
OF = r"\b[^.?;]{0,46}?\b(?:in|through|by|across|of|on|over|between the (?:ends|terminals) of)\s+(?:the |each |a )?(?:\w+ )?"
ASK = [("I", rf"\bcurrents?{OF}{ELEM}"), ("V", rf"\b(?:potential differences?|potential drop|voltages?|p\.d\.){OF}{ELEM}"), ("P", rf"\bpower{OF}{ELEM}"), ("Q", rf"\bcharges?{OF}{ELEM}"),
       ("T", r"\b(?:equivalent|total|overall|effective|net|combined)\s+(?:resistance|capacitance)"), ("It", r"\b(?:total|main|battery)\s+current|\bcurrent\s+(?:drawn|supplied|delivered|provided|from|(?:in|through|of|leaving) the (?:battery|circuit|cell|source))"), ("Qt", r"\btotal charge"), ("Pt", r"\btotal power|\bpower\s+(?:delivered|supplied|drawn)")]


def _match(v, options):
    """The one option that shows this value (in base units), rounded the way it is written."""
    hit = []
    for L, o in options.items():
        m = re.match(rf"\s*({NUM})\s*(?:([kMmunp])?(?:Ω|ohms?\b|A\b|V\b|W\b|C\b|F\b))?", o)
        if not m: continue
        raw = m.group(1).replace(" ", ""); k = SCALE[m.group(2) or ""]; x = number(raw); d = len(raw.split(".")[1]) if re.fullmatch(r"\d+\.\d+", raw) else 0
        step = .5 * 10 ** -d if re.fullmatch(r"\d+(?:\.\d+)?", raw) and (d or x < 10) else .01 * x
        if abs(x * k - v) <= max(step * k, .006 * abs(v)) and abs(x * k - v) < .12 * abs(v): hit.append(L)
    return hit[0] if len(hit) == 1 else ""


def solve(stem, options=None):
    """Everything about the circuit: numbered parts, joins one after the other, currents, voltages, and what was asked."""
    r = read(stem)
    if not r: return None
    kind, tree, V = r["kind"], r["tree"], r["volts"]; ps = parts(tree); T = total(tree, kind); pre = "" if kind == "R" else "u"
    if kind == "R" and all(p.value >= 1000 for p in ps if p.name != "r"): pre = "k"
    if kind == "C" and max(p.value for p in ps) < 1e-7: pre = "n" if max(p.value for p in ps) >= 1e-9 else "p"
    val = lambda v, n=4: f"{show(v / SCALE[pre], n)} {pre.replace('u', 'µ')}{'Ω' if kind == 'R' else 'F'}"
    k = 0
    for p in ps:
        if p.name != "r": k += 1
        p.n = k if p.name != "r" else len(ps); p.name = p.name or f"{kind}{k}"; p.sign = p.name.translate(str.maketrans("0123456789", SUB))
    joins = []
    def walk(x):
        if isinstance(x, Part): return val(x.value)
        names = [walk(y) for y in x[1]]; s = val(total(x, kind)); joins.append((", ".join(names[:-1]) + " and " + names[-1], "series" if x[0] == "s" else "parallel", s)); return s
    walk(tree); out = dict(kind=kind, tree=tree, volts=V, total=T, joins=joins, val=val, parts=ps, asked=[])
    amp = lambda v: f"{show(v)} A" if abs(v) >= .1 else f"{show(v * 1000)} mA" if abs(v) >= 1e-4 else f"{show(v * 1e6)} µA"
    col = lambda v: f"{show(v * 1e6)} µC" if abs(v) >= 1e-7 else f"{show(v * 1e9)} nC"
    if V:
        share(tree, kind, V); out["whole"] = V / T if kind == "R" else V * T
        for p in ps: p.flow = p.volts / p.value if kind == "R" else p.volts * p.value
        out["flow"] = amp if kind == "R" else col
    found = {}
    for what, pat in ASK:
        for m in re.finditer(pat, stem, re.I):
            if what in ("I", "V", "P", "Q"):
                if not V or (what in "IP" and kind == "C") or (what == "Q" and kind == "R"): continue
                g = m.groups(); on = [p for p in ps if p.name == re.sub(r"[\s_]", "", g[-1]).upper()] if g[-1] else [p for p in ps if abs(p.value - number(g[0]) * SCALE[g[1] or ("u" if g[-2] else "")]) < 1e-9 * p.value]
                vs = {round(x, 12) for x in (p.volts if what == "V" else p.flow if what in "IQ" else p.volts * p.flow for p in on)}
                if on and max(vs) - min(vs) < 1e-9 * max(vs): x = max(vs); found[f"{dict(I='current in', V='voltage across', P='power in', Q='charge on')[what]} the {val(on[0].value)} part"] = (x, f"{show(x)} V" if what == "V" else amp(x) if what == "I" else col(x) if what == "Q" else f"{show(x)} W")
            elif what == "T": found[f"equivalent {'resistance' if kind == 'R' else 'capacitance'}"] = (T, val(T))
            elif V and what == "It" and kind == "R": found["total current"] = (V / T, amp(V / T))
            elif V and what == "Qt" and kind == "C": found["total charge"] = (V * T, col(V * T))
            elif V and what == "Pt" and kind == "R": found["total power"] = (V * V / T, f"{show(V * V / T)} W")
    for name, (v, s) in found.items(): out["asked"].append((name, v, s, _match(v, options or {}) if len(found) == 1 else ""))
    return out


def words(r):
    """The result as a short text the AI can rely on."""
    s = "; ".join(f"{a} in {j}: {b}" for a, j, b in r["joins"])
    if r["volts"]:
        s += f"; whole circuit: " + (f"I = {show(r['volts'])} V ÷ {r['val'](r['total'])} = {r['flow'](r['whole'])}" if r["kind"] == "R" else f"Q = {r['val'](r['total'])} × {show(r['volts'])} V = {r['flow'](r['whole'])}")
        s += "; " + ", ".join(f"{p.sign} = {r['val'](p.value)} has {r['flow'](p.flow)} and {show(p.volts)} V" for p in r["parts"])
    for name, _, v, L in r["asked"]: s += f"; {name} = {v}" + (f", which is option {L}" if L else "")
    return s

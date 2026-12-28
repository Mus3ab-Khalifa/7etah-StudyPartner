"""Vector algebra and molar masses worked out by code. The AI gets the results as facts, so it cannot slip on the signs or the sums."""
import math, re, unicodedata

N = r"-?\d+(?:\.\d+)?"
MASS = dict(H=1, He=4, Li=7, Be=9, B=11, C=12, N=14, O=16, F=19, Ne=20, Na=23, Mg=24.3, Al=27, Si=28, P=31, S=32, Cl=35.5, Ar=40, K=39, Ca=40, Sc=45, Ti=47.9, V=51, Cr=52, Mn=55, Fe=55.8, Co=59, Ni=58.7, Cu=63.5, Zn=65.4,
            Br=80, Kr=84, Rb=85.5, Sr=87.6, Ag=108, Cd=112.4, Sn=118.7, I=127, Xe=131, Cs=133, Ba=137, Pt=195, Au=197, Hg=200.6, Pb=207, U=238)
NOT = {"III", "VII", "VIII", "HIV", "VIP", "CV", "PV", "PVC", "NO", "ON", "OF", "IF", "IN", "IS", "SO", "HO", "OH", "II", "VI", "IV", "COP", "SI", "UV", "PC", "CP", "SF", "CPU", "USB", "OK", "BC", "CNS", "PNS"}


def plain(t):
    t = "".join(unicodedata.normalize("NFKC", c) if 0x1D400 <= ord(c) <= 0x1D7FF else c for c in t)
    t = re.sub(r"\u20d7+(?=[A-Za-z])", " ", t)                                              # the PDF prints some arrows before their letter
    t = "".join(c for c in unicodedata.normalize("NFD", t) if c not in "\u20d7\u0302\u0305\u0304\u20d1")
    return re.sub(r"[−–—]", "-", t).replace("⋅", "·").replace("∙", "·").replace("•", "·")


def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def mul(k, a): return tuple(k * x for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def size(a): return math.sqrt(dot(a, a))


def show(v):
    if isinstance(v, tuple): return "(" + ", ".join(show(x) for x in v) + ")"
    r = round(v, 3); return str(int(r) if r == int(r) else r).replace("-", "−")


def root(v):
    """√45 = 3√5 = 6.708, the way answer keys write lengths."""
    q = round(v * v, 6)
    if q != int(q) or v == int(v): return show(v)
    q = int(q); k = max(i for i in range(1, int(math.sqrt(q)) + 1) if q % (i * i) == 0); return f"{k if k > 1 else ''}√{q // (k * k)} = {show(v)}"


def read(t):
    """-> named vectors and named points, both as (x, y, z)."""
    vs, pts = {}, {}
    for m in re.finditer(r"(?<![A-Za-z])([A-Za-z])\s?([₀-₉0-9]?)\s*=\s*\(?((?:\s*[+-]?\s*\d*(?:\.\d+)?\s?[ijk](?![A-Za-z])){1,3})", t):
        v = [0.0, 0.0, 0.0]
        for s, n, a in re.findall(r"([+-]?)\s*(\d*(?:\.\d+)?)\s?([ijk])(?![A-Za-z])", m.group(3)): v["ijk".index(a)] += (-1 if s == "-" else 1) * float(n or 1)
        vs[m.group(1) + m.group(2)] = tuple(v)
    for m in re.finditer(rf"(?<![A-Za-z])([A-Za-z])\s?([₀-₉0-9]?)\s*=\s*[(<〈\[]\s*({N})\s*,\s*({N})(?:\s*,\s*({N}))?\s*[)>〉\]]", t): vs[m.group(1) + m.group(2)] = (float(m.group(3)), float(m.group(4)), float(m.group(5) or 0))
    where = re.search(r"\b(?:points?|distance|vectors?|triangle|line|coordinates?|vertices|displace\w+|parallelogram)\b", t, re.I)
    for m in re.finditer(rf"(?<![A-Za-z=])([A-Z])\s?\(\s*({N})\s*,\s*({N})(?:\s*,\s*({N}))?\s*\)", t):
        if m.group(4) or where: pts[m.group(1)] = (float(m.group(2)), float(m.group(3)), float(m.group(4) or 0))
    return vs, pts


class _Reader:
    """Reads expressions such as (a + b) × (a - 2b) or |AB|."""
    def __init__(self, s, names):
        self.t = re.findall(r"\d+(?:\.\d+)?|" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r"|[-+×·()|]|\S", s); self.i, self.names = 0, names

    def peek(self): return self.t[self.i] if self.i < len(self.t) else None
    def take(self): self.i += 1; return self.t[self.i - 1]

    def all(self):
        v = self.sum()
        if self.peek() is not None: raise ValueError
        return v

    def sum(self):
        s = -1 if self.peek() == "-" else 1
        if self.peek() in ("-", "+"): self.take()
        v = self.term(); v = mul(s, v) if isinstance(v, tuple) else s * v
        while self.peek() in ("+", "-"):
            s = -1 if self.take() == "-" else 1; w = self.term()
            if isinstance(v, tuple) != isinstance(w, tuple): raise ValueError
            v = add(v, mul(s, w)) if isinstance(v, tuple) else v + s * w
        return v

    def term(self):
        v = self.atom()
        while self.peek() is not None and self.peek() not in "+-)|":
            op = self.take() if self.peek() in ("×", "·") else ""; w = self.atom(); a, b = isinstance(v, tuple), isinstance(w, tuple)
            if a and b:
                if not op: raise ValueError
                v = cross(v, w) if op == "×" else dot(v, w)
            else: v = mul(v, w) if b else mul(w, v) if a else v * w
        return v

    def atom(self):
        x = self.peek()
        if x is None: raise ValueError
        self.take()
        if x in self.names: return self.names[x]
        if re.fullmatch(r"\d+(?:\.\d+)?", x): return float(x)
        if x in "(|":
            v = self.sum()
            if self.peek() != (")" if x == "(" else "|"): raise ValueError
            self.take(); return v if x == "(" else size(v) if isinstance(v, tuple) else abs(v)
        raise ValueError


def work_out(expr, names):
    try: return _Reader(expr, names).all()
    except (ValueError, IndexError, TypeError): return None


def same(a, b):
    if isinstance(a, tuple) != isinstance(b, tuple): return False
    return all(abs(x - y) < 6e-3 * max(1, abs(x)) for x, y in zip(a if isinstance(a, tuple) else (a,), b if isinstance(b, tuple) else (b,)))


def reads(s, names):
    """The value of an answer option: a vector, a number, or an expression in the question's own vectors."""
    s = plain(s).strip().rstrip("."); m = re.fullmatch(rf"[(<〈\[]\s*({N})\s*,\s*({N})(?:\s*,\s*({N}))?\s*[)>〉\]]", s)
    if m: return float(m.group(1)), float(m.group(2)), float(m.group(3) or 0)
    v = read("w = " + s)[0].get("w")
    if v and re.fullmatch(r"[\s\d.()ijk+-]+", s): return v
    m = re.match(rf"({N})?\s*√\s*\(?(\d+(?:\.\d+)?)\)?", s)
    if m and m.group(0): return float(m.group(1) or 1) * math.sqrt(float(m.group(2)))
    m = re.match(rf"({N})\s*(?:°|[a-zA-Z²³/·]*\s*$)", s)
    return float(m.group(1)) if m else work_out(s, names)


def vectors(stem, options):
    t = plain(stem); vs, pts = read(t); names = dict(vs); out, asked = [], []
    for a in pts:
        for b in pts:
            if a != b and re.search(rf"(?<![A-Za-z]){a}{b}(?![A-Za-z])", t): names[a + b] = sub(pts[b], pts[a]); out.append(f"{a}{b} = {show(names[a + b])}")
    if len(names) + len(pts) < 2: return ""
    low = t.lower()
    if m := re.search(r"distance (?:from|between) (?:the )?(?:point )?([A-Z])\b.{0,24}\bline ([A-Z])([A-Z])\b", t):
        a, b, c = m.groups()
        if a in pts and b in pts and c in pts: u, w = sub(pts[a], pts[b]), sub(pts[c], pts[b]); d = size(cross(u, w)) / size(w); asked.append((f"distance from {a} to line {b}{c} = |{b}{a}×{b}{c}| / |{b}{c}|", d))
    if m := next((v for k, v in vs.items() if k[0] == "F"), None):
        r = [k for k in vs if k[0] in "rsd"]
        if len(r) == 2 and "work" in low: w = sub(vs[r[1]], vs[r[0]]); out.append(f"displacement {r[1]} − {r[0]} = {show(w)}"); asked.append(("work = F·displacement", dot(m, w)))
        elif len(r) == 1 and "work" in low: asked.append((f"work = F·{r[0]}", dot(m, vs[r[0]])))
        elif len(r) == 1 and re.search(r"torque|moment", low): asked.append((f"{r[0]}×F", cross(vs[r[0]], m)))
    pair = [k for k in names if k[0] != "F" or len(names) == 2][:2]
    exprs = [e.strip() for e in re.findall(r"(?:[-+×·()|\s\d.]|" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r"){3,60}", t)] if names else []
    for e in exprs:
        e = e.strip(" .·+-×"); e = e + ")" * (e.count("(") - e.count(")"))
        if sum(e.count(k) for k in names) and re.search(r"[+×·|-]", e) and (v := work_out(e, names)) is not None: asked.append((re.sub(r"(?<=[|(·×]) +| +(?=[|)·×])", "", e).replace("-", "−"), v))
    if len(pair) == 2 and not asked:
        a, b = names[pair[0]], names[pair[1]]; A, B = pair; la, lb = size(a), size(b); c = cross(a, b)
        if la and lb:
            if re.search(r"\bbisect", low): asked.append((f"bisector direction |{B}|{A} + |{A}|{B}", add(mul(lb, a), mul(la, b))))
            elif re.search(r"parallelogram", low): asked.append((f"area = |{A}×{B}|", size(c)))
            elif re.search(r"\bareas?\b.*triangle|triangle.*\bareas?\b", low): asked.append((f"triangle area = ½|{A}×{B}|", size(c) / 2))
            elif "angle" in low: out.append(f"{A}·{B} = {show(dot(a, b))}, |{A}| = {root(la)}, |{B}| = {root(lb)}"); asked.append((f"angle between {A} and {B} in degrees", round(math.degrees(math.acos(max(-1, min(1, dot(a, b) / la / lb)))), 1)))
            elif re.search(r"projection|component of .* (?:along|in the direction)", low): out.append(f"{A}·{B} = {show(dot(a, b))}, |{A}| = {root(la)}, |{B}| = {root(lb)}")
            else: out.append(f"{A}×{B} = {show(c)}, |{A}×{B}| = {root(size(c))}, {A}·{B} = {show(dot(a, b))}, |{A}| = {root(la)}, |{B}| = {root(lb)}")
    seen = set()
    for what, v in asked[:4]:
        if what in seen: continue
        seen.add(what); hit = [L for L, o in (options or {}).items() if (r := reads(o, names)) is not None and (same(v, r) or (what.startswith("bisector") and isinstance(r, tuple) and size(r) and same(mul(1 / size(v), v), mul(1 / size(r), r))))]
        out.append(f"{what} = {root(v) if not isinstance(v, tuple) and v > 0 and 'degrees' not in what else show(v)}" + (f", which is option {hit[0]}" if len(hit) == 1 else ""))
    return "; ".join(out[:6])


def molar(f):
    """Molar mass of a formula, or None if it is not one."""
    f = f.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")); stack, n = [0.0], 0
    for el, k, op, cl in re.findall(r"([A-Z][a-z]?)(\d*)|(\()|(\)\d*)", f):
        if el:
            if el not in MASS: return None
            stack[-1] += MASS[el] * int(k or 1); n += 1
        elif op: stack.append(0.0)
        elif len(stack) < 2: return None
        else: v = stack.pop(); stack[-1] += v * int(cl[1:] or 1)
    return stack[0] if len(stack) == 1 and n else None


def masses(t):
    if not re.search(r"\d\s?(?:k|m)?g\b(?!/)|\bgrams?\b|\bmass\b", t) or re.search(r"g/mol|g\s?mol|molar mass(?:es)? (?:is|of|are|=)|atomic (?:mass|weight)|\b[A-Z][a-z]?\s?=\s?\d", t): return ""
    out = {}
    for f in re.findall(r"(?<![A-Za-z\d₀-₉])(?:[A-Z][a-z]?[\d₀-₉]*|\((?:[A-Z][a-z]?[\d₀-₉]*)+\)[\d₀-₉]*){1,9}(?![a-z\d₀-₉⁺⁻²³+–])", t):
        if f in NOT or "(I" in f or f.count("(") != f.count(")") or f.startswith("(") or not (re.search(r"[\d₀-₉]", f) or len(re.findall(r"[A-Z]", f)) > 1): continue
        if (m := molar(f)) and m > 1.5: out[f] = m
    return "molar masses in g/mol: " + ", ".join(f"{k} {show(round(v, 1))}" for k, v in list(out.items())[:5]) if out else ""


def facts(stem, options=None, subject=None):
    out = vectors(stem, options) if len(stem) < 1500 else ""
    return out or (masses(stem) if subject in (None, "Chemistry") else "")

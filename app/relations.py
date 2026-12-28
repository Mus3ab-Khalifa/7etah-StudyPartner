"""Vectors known only by their lengths and products, such as |a| = 3, |b| = 2, a·b = 4, find |a − b|.
Every given is a linear equation in the products a·a, a·b, b·b ..., so code solves it exactly or says nothing."""
import math, re
from exact import plain, root, show

TOKEN = re.compile(r"\d+(?:\.\d+)?|[A-Za-z]\d?(?![A-Za-z])|[-+·×()|√/=²λμ^]|\s+|[A-Za-z]{2,}|.", re.S)
SCALAR = "λμ"


class No(ValueError): pass


# numbers may hold one unknown factor λ: they are polynomials [c0, c1, c2 ...]
def pa(p, q): n = max(len(p), len(q)); return [(p[i] if i < len(p) else 0) + (q[i] if i < len(q) else 0) for i in range(n)]
def pm(p, q):
    r = [0.0] * (len(p) + len(q) - 1)
    for i, x in enumerate(p):
        for j, y in enumerate(q): r[i + j] += x * y
    return r
def add(u, v, s=1.0):
    r = dict(u)
    for k, p in v.items(): r[k] = pa(r.get(k, [0.0]), pm([s], p))
    return r
def times(p, u): return {k: pm(p, q) for k, q in u.items()}
def dot(u, v):
    r = {}
    for a, p in u.items():
        for b, q in v.items(): k = tuple(sorted((a, b))); r[k] = pa(r.get(k, [0.0]), pm(p, q))
    return r


class Reader:
    """-> (kind, value). n: number, v: vector {name: factor}, f: sum of products {(a, b): factor, (): constant}, r: the root of such a sum (a length), x: a cross product."""
    def __init__(self, tokens, names): self.t, self.i, self.names = tokens, 0, names
    def peek(self): return self.t[self.i] if self.i < len(self.t) else None
    def take(self): self.i += 1; return self.t[self.i - 1]

    def all(self):
        v = self.sum()
        if self.peek() is not None: raise No
        return v

    def sum(self):
        s = 1.0
        if self.peek() in ("+", "-"): s = -1.0 if self.take() == "-" else 1.0
        v = self.mul(("n", [s]), self.term()) if s < 0 else self.term()
        while self.peek() in ("+", "-"):
            s = -1.0 if self.take() == "-" else 1.0; w = self.term(); v = self.plus(v, w, s)
        return v

    @staticmethod
    def plus(v, w, s):
        if v[0] == w[0] == "n": return "n", pa(v[1], pm([s], w[1]))
        if v[0] == w[0] == "v": return "v", add(v[1], w[1], s)
        a, b = Reader.form(v), Reader.form(w); return "f", add(a, b, s)

    @staticmethod
    def form(v):
        if v[0] == "n": return {(): v[1]}
        if v[0] == "f": return v[1]
        raise No

    @staticmethod
    def mul(v, w, op=""):
        if v[0] != "n" and w[0] == "n": v, w = w, v
        if v[0] == "n":
            if w[0] == "n": return "n", pm(v[1], w[1])
            if w[0] in "vf": return w[0], times(v[1], w[1])
            if w[0] == "r" and len(v[1]) == 1 and v[1][0] >= 0: return "r", times([v[1][0] ** 2], w[1])
            raise No
        if v[0] == w[0] == "v" and op == "·": return "f", dot(v[1], w[1])
        if v[0] == w[0] == "v" and op == "×": return "x", (v[1], w[1])
        if v[0] == w[0] == "r" and v[1] == w[1]: return "f", v[1]
        raise No

    def term(self):
        v = self.atom()
        while self.peek() is not None and self.peek() not in ("+", "-", ")", "|"):
            if self.peek() == "/":
                self.take(); d = self.atom()
                if d[0] != "n" or len(d[1]) > 1 or not d[1][0]: raise No
                v = self.mul(("n", [1 / d[1][0]]), v); continue
            op = self.take() if self.peek() in ("·", "×") else ""; v = self.mul(v, self.atom(), op)
        return v

    def atom(self):
        if self.peek() is None: raise No
        x = self.take()
        if x in self.names: v = "v", {x: [1.0]}
        elif x in SCALAR: v = "n", [0.0, 1.0]
        elif re.fullmatch(r"\d+(?:\.\d+)?", x): v = "n", [float(x)]
        elif x == "√":
            d = self.atom()
            if d[0] != "n" or len(d[1]) > 1 or d[1][0] < 0: raise No
            v = "n", [math.sqrt(d[1][0])]
        elif x == "(":
            v = self.sum()
            if self.peek() != ")": raise No
            self.take()
        elif x == "|":
            v = self.sum()
            if self.peek() != "|": raise No
            self.take()
            if v[0] == "v": v = "r", dot(v[1], v[1])
            elif v[0] == "x": v = "c", v[1]
            else: raise No
        else: raise No
        sq = self.peek() == "²" or self.t[self.i:self.i + 2] == ["^", "2"]
        if sq:
            self.i += 1 if self.peek() == "²" else 2
            v = ("n", pm(v[1], v[1])) if v[0] == "n" else ("f", dot(v[1], v[1])) if v[0] == "v" else ("f", v[1]) if v[0] == "r" else No
            if v is No: raise No
        return v


def equation(l, r):
    """Two equal sides -> sums that are zero."""
    k = l[0] + r[0]
    if "v" in k:
        d = l[1] if r[0] == "n" and not any(r[1]) else r[1] if l[0] == "n" and not any(l[1]) else add(l[1], r[1], -1.0) if k == "vv" else None
        if d is None: raise No
        return [dot(d, {n: [1.0]}) for n in d]
    if k == "rr": return [add(l[1], r[1], -1.0)]
    if "r" in k:
        f, n = (l[1], r) if l[0] == "r" else (r[1], l)
        if n[0] != "n" or len(n[1]) > 1 or n[1][0] < 0: raise No
        return [add(f, {(): [n[1][0] ** 2]}, -1.0)]
    return [add(Reader.form(l), Reader.form(r), -1.0)]


def solve(rows):
    """Linear equations in the products -> function that gives the value of another sum of products, if the equations settle it."""
    keys = sorted({k for r in rows for k in r if k}); M = [[r.get(k, [0.0])[0] for k in keys] + [-r.get((), [0.0])[0]] for r in rows]; piv = []; h = 0
    for c in range(len(keys)):
        p = max(range(h, len(M)), key=lambda i: abs(M[i][c]), default=None)
        if p is None or abs(M[p][c]) < 1e-9: continue
        M[h], M[p] = M[p], M[h]; M[h] = [x / M[h][c] for x in M[h]]
        for i in range(len(M)):
            if i != h and M[i][c]: M[i] = [x - M[i][c] * y for x, y in zip(M[i], M[h])]
        piv.append(c); h += 1
    if any(abs(r[-1]) > 1e-6 and all(abs(x) < 1e-9 for x in r[:-1]) for r in M): return None          # the givens contradict each other: misread
    def value(form):
        v, left = 0.0, dict(form); v += left.pop((), [0.0])[0]
        for k, (c, r) in {keys[c]: (c, M[i]) for i, c in enumerate(piv)}.items():
            f = left.pop(k, [0.0])[0]
            if f:
                v += f * r[-1]
                for j, x in enumerate(r[:-1]):
                    if j != c and abs(x) > 1e-9: left[keys[j]] = [left.get(keys[j], [0.0])[0] - f * x]
        return v if all(abs(p[0]) < 1e-9 for p in left.values()) else None
    return value


def option(o):
    s = plain(o).strip().rstrip("."); s = re.sub(r"\s*(?:°|degrees?)$", "", s)
    m = re.fullmatch(r"([+-]?)\s*(\d+(?:\.\d+)?)?\s*(?:/\s*(\d+))?\s*(?:√\s*\(?(\d+(?:\.\d+)?)\)?)?\s*(?:/\s*(\d+(?:\.\d+)?))?", s)
    if not m or not (m.group(2) or m.group(4)): return None
    return (-1 if m.group(1) == "-" else 1) * float(m.group(2) or 1) / float(m.group(3) or 1) * math.sqrt(float(m.group(4) or 1)) / float(m.group(5) or 1)


def decimals(options):
    """Options such as 10√3 or 11/√2 km/s or 0.5π as plain numbers, so that nobody has to guess whether 17.32 fits one of them."""
    out = []
    for o in (options or {}).values():
        m = re.match(r"\s*(-?)\s*(\d+(?:\.\d+)?)?\s*(/)?\s*(?:√\s*\(?(\d+(?:\.\d+)?)\)?|(π))\s*(?:/\s*(\d+(?:\.\d+)?))?\s*(?=$|(?:rad|k?m|cm|mm|m/s|km/s|k?N|k?J|k?W|V|A|T|C|s|Hz|kg|g|Pa|units?|joules?|newtons?)\b[\w/²³·. ]*$)", plain(o).rstrip(". "))
        if not m: continue
        k = float(m.group(2) or 1); r = math.sqrt(float(m.group(4))) if m.group(4) else math.pi; v = (k / r if m.group(3) else k * r) / float(m.group(6) or 1) * (-1 if m.group(1) else 1)
        if (m.group(4) or m.group(2) or m.group(6)) and not (m.group(3) and not m.group(2)): out.append(f"{re.sub(r'√ ', '√', plain(o)[:m.end()].strip()).replace('-', '−')} = {float(f'{v:.4g}'):g}".replace("-", "−"))
    return ", ".join(out[:5])


LIST = r"((?:«\d+»(?:\s*,\s*and\s+|\s*,\s*|\s+and\s+)?)+)"


def facts(stem, options=None):
    t = plain(stem).replace("‖", "|").replace("||", "|").replace("⟂", " ⊥ ").replace("*", "·"); low = t.lower()
    if len(t) > 700 or re.search(r"(?<![A-Za-z])\d*\s?[ij]\s?[+-]\s?\d*\s?[jk](?![A-Za-z])|\(\s*-?\d+\s*,\s*-?\d+", t): return ""                      # components are given: exact.py does those
    names = set(re.findall(r"\|\s*([A-Za-z])\s*\|", t)) | {x for m in re.finditer(r"(?<![A-Za-z])([A-Za-z])\s*[·×]\s*([A-Za-z])(?![A-Za-z])", t) for x in m.groups()}
    for m in re.finditer(r"\bvectors?\s+((?:[A-Za-z](?![A-Za-z'’])(?:\s*,\s*and\s+|\s*,\s*|\s+and\s+)?)+)|(?<![A-Za-z])((?:[A-Za-z](?![A-Za-z'’])(?:\s*,\s*and\s+|\s*,\s*|\s+and\s+)?)+)\s*(?:is|are|be)\s+(?:an? |any |the |two |three |non-?zero |mutually |perpendicular |orthogonal )*(?:unit )?vectors?\b", t): names |= set(re.findall(r"(?<![A-Za-z])[A-Za-z](?![A-Za-z])", m.group(1) or m.group(2)))
    for m in re.finditer(r"\(([^()]*)\)\s*[·×]\s*\(([^()]*)\)", t): names |= set(re.findall(r"(?<![A-Za-z])[A-Za-z](?![A-Za-z])", m.group(1) + " " + m.group(2)))
    if not 1 <= len(names) <= 4 or names & set("ijkI"): return ""
    t = re.sub(r"(?<![A-Za-z|(+·×-])\ba(?=\s+(?!and\b|is\b|are\b|be\b|has\b|have\b|then\b|such\b|with\b|makes?\b|or\b|to\b)[A-Za-z]{3,})", "one", t)                    # the article, not the vector a
    runs, text, cur = [], "", []
    def close():
        nonlocal cur, text
        if any(x in names for x in cur) or (runs and cur and "=" in cur): runs.append(cur); text += f"«{len(runs) - 1}»"
        else: text += "".join(cur)
        cur = []
    for m in TOKEN.finditer(t):
        x = m.group(0)
        if x in names or x in SCALAR or re.fullmatch(r"\d+(?:\.\d+)?|[-+·×()|√/=²^]", x): cur.append(x)
        elif x.isspace() and cur: cur.append(" ")
        else: close(); text += x
    close(); text = re.sub(r"«(\d+)»", r"«\1» ", text); text = re.sub(r"\s+", " ", text)
    rows, wanted, unknown, sin = [], [], [], None
    vec = lambda i: Reader([x for x in runs[int(i)] if x != " "], names).all()
    rd = lambda s: Reader(s, names).all()
    try:
        for i, r in enumerate(runs):
            r = [x for x in r if x != " "]; sides, s = [], []
            while r and r[0] in "·×/)": r = r[1:]
            for x in r + ["="]:
                if x == "=": sides.append(s); s = []
                else: s.append(x)
            if len(sides) > 1:
                full = [rd(s) for s in sides if s]
                if len(sides) == 2 and not sides[1]: wanted.append((r[:-1], full[0])); continue
                for l, q in zip(full, full[1:]):
                    if "x" in l[0] + q[0] or "c" in l[0] + q[0]:
                        c, n = (l, q) if l[0] in "xc" else (q, l)
                        if n[0] != "n" or len(n[1]) > 1: raise No
                        sin = (c[1], abs(n[1][0])); continue
                    for e in equation(l, q): (unknown if any(len(p) > 1 and any(p[1:]) for p in e.values()) else rows).append(e)
        for m in re.finditer(r"«(\d+)» (?:is |are |be )?(?:⊥|perpendicular to|orthogonal to|normal to|at right angles to) (?:the )?(?:vector )?«(\d+)»|«(\d+)» and «(\d+)» (?:are |be )?(?:both |mutually |two )*(?:perpendicular|orthogonal|at right angles)", text):
            a, b = (vec(x) for x in m.groups() if x)
            if a[0] != "v" or b[0] != "v": raise No
            e = dot(a[1], b[1]); (unknown if any(len(p) > 1 and any(p[1:]) for p in e.values()) else rows).append(e)
        for m in re.finditer(LIST + r"\s*(?:is|are|be)\s+(?:one |any |the |two |three |non-?zero |mutually |perpendicular |orthogonal |and )*unit vectors?\b|\bunit vectors?\s+" + LIST, text):
            ns = []
            for x in re.findall(r"\d+", m.group(1) or m.group(2)):
                r = [y for y in runs[int(x)] if y != " "]
                if len(r) != 1: break
                ns.append(r[0])
            rows += [{(n, n): [1.0], (): [-1.0]} for n in ns]
            if re.search(r"mutually (?:perpendicular|orthogonal)|(?:perpendicular|orthogonal) unit", m.group(0)): rows += [{tuple(sorted((a, b))): [1.0]} for a in ns for b in ns if a < b]
        value = solve(rows) if rows else None
        two = sorted(names) if len(names) == 2 else None
        for m in re.finditer(r"\bangles? between (?:the )?(?:two )?(?:vectors? )?(?:«(\d+)» and «(\d+)»|them|these vectors|the two)[^.;,?«]{0,14}?(?:is|=|of|be|equals)\s*(\d+(?:\.\d+)?)\s*(?:°|degrees)", text):
            p = [vec(x) for x in m.groups()[:2] if x] or ([("v", {n: [1.0]}) for n in two] if two else [])
            if len(p) != 2 or any(x[0] != "v" for x in p) or not value: raise No
            la, lb = (value(dot(x[1], x[1])) for x in p)
            if la is None or lb is None: raise No
            rows.append(add(dot(p[0][1], p[1][1]), {(): [math.sqrt(la * lb) * math.cos(math.radians(float(m.group(3))))]}, -1.0)); value = solve(rows)
        if value is None: return ""
        out = []; near = lambda a, b: a is not None and abs(a - b) < 6e-3 * max(1, abs(b)); opts = {L: option(o) for L, o in (options or {}).items()}
        def say(what, vals, txt, words=None):
            hit = [L for L, v in opts.items() if v is not None and any(near(v, x) for x in vals)] or ([L for L, o in (options or {}).items() if words and re.search(words, plain(o), re.I)])
            out.append(f"{what} = {txt}" + (f", which is option {hit[0]}" if len(hit) == 1 else ""))
        for e in unknown:                                                                                  # an equation for λ
            p = [0.0]
            for k, q in e.items():
                if not any(abs(x) > 1e-12 for x in q): continue
                g = 1.0 if k == () else value({k: [1.0]})
                if g is None: raise No
                p = pa(p, pm([g], q))
            p = (p + [0.0, 0.0])[:3]; name = next(x for r in runs for x in r if x in SCALAR)
            if abs(p[2]) > 1e-9: d = p[1] ** 2 - 4 * p[2] * p[0]; xs = sorted({round((-p[1] + s * math.sqrt(d)) / 2 / p[2], 9) for s in (1, -1)}) if d >= 0 else []
            else: xs = [-p[0] / p[1]] if abs(p[1]) > 1e-9 else []
            if xs: say(name, xs, " or ".join(show(x) for x in xs))
        used = {int(x) for m in re.finditer(r"«(\d+)» (?:is |are |be )?(?:⊥|perpendicular|orthogonal|normal to|at right)|(?:⊥|perpendicular to|orthogonal to) (?:the )?(?:vector )?«(\d+)»|«(\d+)» and «(\d+)» (?:are |be )?(?:both |mutually )*(?:perpendicular|orthogonal|at right)", text) for x in m.groups() if x}
        for i, r in enumerate(runs):
            if "=" in r or i in used or any(x in SCALAR for x in r): continue
            r = [x for x in r if x != " "]
            while r and r[0] in "·×/)": r = r[1:]
            if len(r) > 1:
                try: wanted.append((r, rd(r)))
                except No: pass
        for r, w in wanted:
            v = value(w[1]) if w[0] in "fr" else None
            if w[0] == "c" and (g := [value(dot(w[1][x], w[1][y])) for x, y in ((0, 0), (1, 1), (0, 1))]) and None not in g: v = max(0.0, g[0] * g[1] - g[2] ** 2)
            if v is None or (w[0] in "rc" and v < -1e-9): continue
            v = math.sqrt(max(0.0, v)) if w[0] in "rc" else v; what = re.sub(r"(?<=[+-])(?=\S)|(?<=\S)(?=[+-])", " ", "".join(r)).replace("-", "−"); say(what, [v], root(v) if v > 1e-2 else show(v))
        m = re.search(r"\bangles? between (?:the )?(?:two )?(?:vectors? )?(?:«(\d+)» and «(\d+)»|them|these|the two)(?! (?:is|=|of|be|equals)\s*\d)|\b(?:relation|relationship) between (?:the )?(?:two )?vectors|\bthe (?:two )?vectors (?:are|must be)\b", text)
        if m and not out:
            p = [vec(x) for x in m.groups() if x] or ([("v", {n: [1.0]}) for n in two] if two else [])
            if len(p) == 2 and all(x[0] == "v" for x in p):
                ab = value(dot(p[0][1], p[1][1])); la, lb = (value(dot(x[1], x[1])) for x in p)
                if ab is not None and abs(ab) < 1e-9: say("angle between them", [90.0], "90°, so they are perpendicular", r"⊥|perpendicular|orthogonal|right angle|π\s*/\s*2")
                elif None not in (ab, la, lb) and la * lb > 0 and abs(ab) <= math.sqrt(la * lb) * (1 + 1e-9): a = math.degrees(math.acos(max(-1.0, min(1.0, ab / math.sqrt(la * lb))))); say("angle between them", [a], show(round(a, 1)) + "°")
                elif sin and None not in (la, lb) and la * lb > 0 and sin[1] <= math.sqrt(la * lb): a = math.degrees(math.asin(sin[1] / math.sqrt(la * lb))); out.append(f"angle between them = {show(round(a, 1))}° or {show(round(180 - a, 1))}°")
        return "; ".join(dict.fromkeys(out)) if len(out) <= 4 else ""
    except (No, IndexError, ZeroDivisionError): return ""

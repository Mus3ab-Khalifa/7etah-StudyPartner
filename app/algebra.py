"""Expansions and polynomial division worked out exactly: (a+2b)⁵, the term without x, the middle term, coefficients, remainders."""
import re, math
from fractions import Fraction as F

UP = str.maketrans("0123456789-/", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻ᐟ")
CAP = 4000                                                         # more terms than this are not multiplied out


class Poly(dict):
    """{((letter, power), …): coefficient}"""
    def __add__(a, b):
        r = Poly(a)
        for k, v in b.items():
            r[k] = r.get(k, 0) + v
            if not r[k]: del r[k]
        return r

    def __mul__(a, b):
        r = Poly()
        if len(a) * len(b) > 40 * CAP: raise ValueError("too long")
        for k, v in a.items():
            for m, w in b.items():
                e = dict(k)
                for x, p in m: e[x] = e.get(x, 0) + p
                t = tuple(sorted((x, p) for x, p in e.items() if p)); r[t] = r.get(t, 0) + v * w
                if not r[t]: del r[t]
        return r

    def __pow__(a, n):
        r, base = num(1), a
        while n:
            if n & 1: r = r * base
            n >>= 1
            if n: base = base * base
            if len(r) > CAP or len(base) > CAP: raise ValueError("too long")
        return r


def num(v): return Poly({(): F(v)}) if v else Poly()
def letters(p): return sorted({x for k in p for x, _ in k})
def at_one(p): return sum(p.values(), F(0))


def show_n(v):
    v = F(v); return str(v.numerator).replace("-", "−") if v.denominator == 1 else f"{str(v.numerator).replace('-', '−')}/{v.denominator}"


def show_m(k):
    out = ""
    for x, p in k:
        if p.denominator == 2 and p > 0: whole = p - F(1, 2); out += (x + (str(whole).translate(UP) if whole > 1 else "") if whole else "") + "√" + x
        else: out += x + ("" if p == 1 else str(p).translate(UP))
    return out


def show(p, order=None):
    ks = order or sorted(p, key=lambda k: [-dict(k).get(x, 0) for x in letters(p)]); s = ""
    for k in ks:
        v = p[k]; m = show_m(k); a = abs(v); c = "" if a == 1 and m else show_n(a); c = f"({c})" if "/" in c and m else c; s += (" − " if v < 0 else " + " if s else "") + c + m if s else ("−" if v < 0 else "") + c + m
    return s or "0"


class Reader:
    def __init__(self, s): self.t = re.findall(r"\d+(?:\.\d+)?|[A-Za-z]|[-+*/^()√]", s); self.i = 0; self.powers = []
    def peek(self): return self.t[self.i] if self.i < len(self.t) else None
    def take(self): self.i += 1; return self.t[self.i - 1]

    def all(self):
        v = self.sum()
        if self.peek() is not None: raise ValueError
        return v

    def sum(self):
        s = -1 if self.peek() == "-" else 1
        if self.peek() in ("-", "+"): self.take()
        v = num(s) * self.term()
        while self.peek() in ("+", "-"): s = -1 if self.take() == "-" else 1; v = v + num(s) * self.term()
        return v

    def term(self):
        v = self.factor()
        while self.peek() is not None and self.peek() not in "+-)":
            if self.t[self.i - 1] == ")" and self.peek()[0].isdigit(): raise ValueError      # (x + 3)7 is most likely a power that got lost
            op = self.take() if self.peek() in "*/" else "*"; w = self.factor()
            if op == "/":
                if len(w) != 1: raise ValueError                   # only a single term can be divided by here
                (k, c), = w.items(); w = Poly({tuple((x, -p) for x, p in k): 1 / c})
            v = v * w
        return v

    def factor(self):
        x = self.peek()
        if x is None: raise ValueError
        self.take(); inner = None
        if x == "(":
            v = self.sum()
            if self.peek() != ")": raise ValueError
            self.take(); inner = v
        elif x == "√":
            w = self.factor()
            if len(w) != 1: raise ValueError
            (k, c), = w.items(); r = F(math.isqrt(c.numerator), math.isqrt(c.denominator)) if c > 0 else F(0)
            if r * r != c: raise ValueError                        # √3 stays out: only exact numbers here
            v = Poly({tuple((a, p / 2) for a, p in k): r})
        elif re.fullmatch(r"\d+(?:\.\d+)?", x): v = num(F(x))
        elif x.isalpha(): v = Poly({((x, F(1)),): F(1)})
        else: raise ValueError
        if self.peek() == "^":
            self.take(); neg = self.peek() == "-"
            if neg: self.take()
            par = self.peek() == "("
            if par: self.take()
            e = self.take()
            if not e.isdigit() or par and self.take() != ")": raise ValueError
            n = int(e)
            if inner is not None and len(inner) > 1 and not neg: self.powers.append((inner, n))
            if neg:
                if len(v) != 1: raise ValueError
                (k, c), = v.items(); v = Poly({tuple((a, -p * n) for a, p in k): 1 / c ** n})
            elif len(v) == 2 and n > 200 or len(v) > 2 and n > 25: self.powers[-1:] = [(inner, n)]; raise OverflowError
            else: v = v ** n
        return v


def read(s):
    try: r = Reader(s); return r.all(), r.powers
    except (ValueError, IndexError, ZeroDivisionError, TypeError): return None


def pieces(t):
    """The longest runs of algebra in a text: numbers, signs and letters that stand alone, touch a number or a power (80ab, xy^2) or stand between signs (1 + ax + 2), never words."""
    for m in re.finditer(r"(?:(?<![A-Za-z])[A-Za-z](?![A-Za-z'])|(?<=[\d)*/√])[a-z]{2,3}(?![A-Za-z])|(?<![A-Za-z])[a-z]{2,3}(?=\^)|(?:(?<=[-+(*/])|(?<=[-+(*/]\s))[a-z]{2}(?=\s?[-+)*/^])|\d+(?:\.\d+)?|[-+*/^()√=]|\s)+", t):
        s = m.group(0).strip(" *+-/=")
        if s: yield s


def expansions(t):
    """Every expression in the text with a power of a bracket -> (text, polynomial, the bracket and its power, the other side of the equation)."""
    for run in pieces(t):
        if not re.search(r"\)\s*\^", run): continue
        side = [x.strip() for x in run.split("=")]
        for i, s in enumerate(side):
            m = re.search(r"\([^()]*(?:\([^()]*\)[^()]*)*\)\s*\^", s)
            if not m: continue
            for cut in range(0, 3):                                # a stray letter in front of the expression ("If a (x+1)^5")
                w = re.sub(rf"^(?:[A-Za-z]\s+){{{cut}}}", "", s) if cut else s
                w = w + ")" * max(0, w.count("(") - w.count(")"))
                r = Reader(w)
                try: p = r.all(); yield w, p, r.powers, next((x for j, x in enumerate(side) if j != i), ""); break
                except OverflowError: yield w, None, r.powers, ""; break
                except (ValueError, IndexError, ZeroDivisionError, TypeError): continue


def value(o):
    """An answer option as a polynomial or number."""
    o = re.sub(r"^\s*|\s*$|\.$", "", o); r = read(o) if re.fullmatch(r"[\w\s.+*/^()√-]+", o) and not re.search(r"[A-Za-z]{4,}", o) else None
    return r[0] if r else None


def choose(p, options):
    hit = [L for L, o in (options or {}).items() if (v := value(o)) is not None and v == p]
    return f", which is option {hit[0]}" if len(hit) == 1 else ""


def choose_t(r, options, t):
    """Options that name the place of a term: T₇, or only 7 when the question asks for its order."""
    hit = [L for L, o in (options or {}).items() if (m := re.fullmatch(r"\s*(T_?)?\s*\(?(\d+)\)?(?:st|nd|rd|th)?(?: term)?\s*\.?", o)) and int(m.group(2)) == r + 1 and (m.group(1) or re.search(r"\border\b|which term|position|number of the term", t))]
    return f", which is option {hit[0]}" if len(hit) == 1 else ""


def term(A, B, n, r): return num(math.comb(n, r)) * A ** (n - r) * B ** r


def split2(inner):
    ks = list(inner); return (Poly({ks[0]: inner[ks[0]]}), Poly({ks[1]: inner[ks[1]]})) if len(ks) == 2 else None


def pretty(w):
    w = re.sub(r"\s+", "", w).replace("*", ""); w = re.sub(r"\^\((\d+)\)|\^(\d+)", lambda m: (m.group(1) or m.group(2)).translate(UP), w); return re.sub(r"(?<=[\w)⁰¹²³⁴-⁹])([+-])", lambda m: " " + m.group(1).replace("-", "−") + " ", w).replace("-", "−")


def expansion(t, options):
    out = []
    if not re.search(r"expan|binomial|\bterms?\b|coefficient|simplif|\bfind\b.*\b[a-z]\b|value of|middle", t, re.I) or re.search(r"[-+*·]\s*(?:…|\.\.\.|⋯)|(?:…|\.\.\.|⋯)\s*[-+*·]|integral powers|rational terms|\|", t): return ""
    for w, p, powers, other in expansions(t):
        if not powers: continue
        name = pretty(w); inner, n = powers[0]; two = split2(inner) if len(powers) == 1 and re.fullmatch(r"\([^()]*(?:\([^()]*\)[^()]*)*\)\s*\^\s*\(?\d+\)?", w.strip()) else None; done = False
        if re.search(r"sum of (?:all )?(?:the )?(?:numerical )?coefficients", t, re.I) and not re.search(r"integral powers|odd|even|binomial coefficients", t, re.I):
            if len(powers) == 1 and two is not None or p is None and len(powers) == 1: s = at_one(inner); v = s ** n if abs(s) <= 1 or n <= 60 else None; out.append(f"sum of the coefficients of {name}: put every letter = 1: ({show_n(s)}){str(n).translate(UP)}" + (f" = {show_n(v)}{choose(num(v), options)}" if v is not None else "")); done = True
            elif p is not None: out.append(f"sum of the coefficients of {name} (every letter = 1) = {show_n(at_one(p))}{choose(num(at_one(p)), options)}"); done = True
        if p is None: continue
        if re.search(r"number of (?:the )?(?:different |distinct )?terms", t, re.I): out.append(f"{name} has {len(p)} terms after simplifying{choose(num(len(p)), options)}"); done = True
        if two:
            A, B = two; T = lambda r: term(A, B, n, r); sub = lambda r: "T" + str(r + 1).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉"))
            if re.search(r"middle terms?", t, re.I):
                for r in ([n // 2] if n % 2 == 0 else [n // 2, n // 2 + 1]): v = T(r); out.append(f"middle term {sub(r)} = C({n},{r})·({show(A)}){str(n - r).translate(UP)}·({show(B)}){str(r).translate(UP)} = {show(v)}{choose(v, options)}"); done = True
            for m in re.finditer(r"\b(\d+)\s*(?:st|nd|rd|th)\s+term|\bT_?(\d+)\b", re.sub(r"[A-E]\).*", "", t)):
                k = int(m.group(1) or m.group(2))
                if 1 <= k <= n + 1: v = T(k - 1); out.append(f"{sub(k - 1)} = {show(v)}{choose(v, options)}"); done = True
            if re.search(r"greatest (?:numerical )?coefficient|largest coefficient", t, re.I): r = max(range(n + 1), key=lambda i: at_one(T(i))); out.append(f"greatest coefficient: {sub(r)} = {show(T(r))}{choose_t(r, options, t) or choose(T(r), options)}"); done = True
        xs = letters(p)
        if m := re.search(r"(?:independent|free) (?:term )?(?:of|from|in) ([a-z])\b|constant term|term (?:without|not containing) ([a-z])\b|absolute term", t):
            x = m.group(1) or m.group(2) or (xs[0] if len(xs) == 1 else ""); left = Poly({k: v for k, v in p.items() if not dict(k).get(x)})
            r = next((r for r in range(n + 1) if two and not any(dict(k).get(x) for k in term(*two, n, r))), None); out.append(f"term of {name} without {x}: " + (f"{show(left)}" + (f", it is {sub(r)} (r = {r})" + choose_t(r, options, t) if r is not None else "") + ("" if r is not None and choose_t(r, options, t) else choose(left, options)) if left else "there is none")); done = True
        for m in re.finditer(r"coefficients? of (?![a-z]{3})((?:[a-z](?:\^\(?\d+\)?)?)+(?:\s*(?:,|and)\s*(?:[a-z](?:\^\(?\d+\)?)?)+)*)(?![A-Za-z])", t):
            for q in re.split(r"\s*(?:,|and)\s*", m.group(1)):
                r = read(q)
                if r and len(r[0]) == 1:
                    want, = r[0]; ls = {x for x, _ in want}; got = Poly({tuple(z for z in k if z[0] not in ls): v for k, v in p.items() if {z for z in k if z[0] in ls} == set(want)}); out.append(f"coefficient of {show_m(want)} in {name} = {show(got)}{choose(got, options)}"); done = True
        if other and (o := read(other)):
            for k, v in o[0].items():
                new = [x for x, q in k if x not in xs and q == 1]
                if len(new) == 1: rest = tuple(z for z in k if z[0] != new[0]); out.append(f"comparing {show_m(rest) or 'the constants'}: {new[0]} = {show_n(p.get(rest, F(0)) / v)}")
            done = False
        if not done and len(p) <= 9: out.insert(0, f"{name} = {show(p)}{choose(p, options)}")
        elif done and len(p) <= 7: out.insert(0, f"{name} = {show(p)}")
        break
    return "; ".join(out[:6])


def divide(p, d, x):
    """Long division in one letter -> quotient, remainder."""
    deg = lambda q: max((dict(k).get(x, 0) for k in q), default=-1); lead = lambda q: q[((x, deg(q)),) if deg(q) else ()]; quo = Poly()
    while p and deg(p) >= deg(d): e = deg(p) - deg(d); s = Poly({((x, F(e)),) if e else (): lead(p) / lead(d)}); quo = quo + s; p = p + num(-1) * (s * d)
    return quo, p


def division(t, options):
    m = re.search(r"(?:divided by|division by|divisible by|dividing (?:it )?by|a factor of|is divided by)\s*\(?\s*([-+*/^\da-z\s]{1,24})\)?", t); xs = "x"
    if not re.search(r"remainder|quotient|divisible|factor", t, re.I): return ""
    f = max((s for run in pieces(t) for s in run.split("=") if re.search(r"[a-z]\s*\^\s*\d", s)), key=len, default=""); f = f.strip()
    while f and not read(f): f = f.rsplit(" ", 1)[0].rstrip(" +-*/") if " " in f else ""
    if not f: return ""
    p = read(f)[0]; ls = letters(p)
    if len(ls) != 1 or any(q.denominator != 1 or q < 0 for k in p for _, q in k): return ""
    c = re.search(r"\(\s*(\d*[a-z](?:\^2(?:\s*[-+]\s*\d*[a-z])?)?\s*[-+]\s*\d+(?:/\d+)?)\s*\)", t.replace(f, "")) or re.search(r"(?:by|factor of|is)\s+(\d*[a-z]\s*[-+]\s*\d+|[a-z]\^2\s*[-+]\s*\d*[a-z]?(?:\s*[-+]\s*\d+)?)", t.replace(f, "")); d = read(c.group(1)) if c else None
    if not d or letters(d[0]) != ls: return ""
    q, r = divide(p, d[0], ls[0]); s = f"({pretty(f)}) ÷ ({pretty(c.group(1))}): quotient {show(q)}, remainder {show(r)}"
    if re.search(r"remainder", t, re.I): s += choose(r, options)
    elif re.search(r"quotient", t, re.I) and not re.search(r"q\s*\(", t): s += choose(q, options)
    if (m := re.search(r"\bq\s*\(\s*(-?\d+)\s*\)", t)) and re.search(r"quotient", t): v = sum((c * F(int(m.group(1))) ** int(dict(k).get(ls[0], 0)) for k, c in q.items()), F(0)); s += f"; q({m.group(1).replace('-', '−')}) = {show_n(v)}{choose(num(v), options)}"
    return s


def facts(stem, options=None):
    """stem and options as plain text with ^ for powers."""
    stem = re.sub(r"\s(?:is|equals|=)$", "", stem.rstrip(" .…_:"))                                             # the blank at the end of "… is ……"
    try: return expansion(stem, options) or division(stem, options)
    except (ValueError, OverflowError, ZeroDivisionError, KeyError, RecursionError): return ""

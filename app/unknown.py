"""Whole-number unknowns in counting and binomial questions: C(2n+1, n+3) × C(n+1, n−2) = 1, ²ⁿC₃ : ⁿC₂ = 44 : 3, (n+2)! = 20·n!, the rational terms of (√3 + ∛2)¹², (1 + ax)ⁿ = 1 + 12x + 60x².
Solved by trying every value, so nothing is guessed. Whatever cannot be read completely is refused."""
import itertools, math, re
from fractions import Fraction as F

SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁽⁾ⁿʳᵐᵏˣ", "0123456789+-()nrmkx"); SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉₊₋₍₎ᵣₙₘₖₓ", "0123456789+-()rnmkx"); UP, LOW = "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁽⁾ⁿʳᵐᵏˣ", "₀₁₂₃₄₅₆₇₈₉₊₋₍₎ᵣₙₘₖₓ"
TOK = re.compile(r"\d+(?:\.\d+)?|(?<![A-Za-z])[a-z]?[CP][a-z]?(?![A-Za-z])|(?<![A-Za-z])[a-z](?![A-Za-z])|[A-Za-z]+|[-+*/^(),!:=?.]|\S")


def norm(t):
    t = re.sub(r"\\d?binom\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"C(\1, \2)", t); t = re.sub(r"\\(?:times|cdot)", "*", re.sub(r"[$]|\\left|\\right|\\,", "", t)).replace("{", "(").replace("}", ")")
    t = re.sub(f"[{UP}]+(?=\\s*[CP](?![A-Za-z]))", lambda m: f"({m.group(0).translate(SUP)})", t); t = re.sub(f"([CP])\\s*([{LOW}]+)", lambda m: f"{m.group(1)}({m.group(2).translate(SUB)})", t); t = re.sub(r"(?<=[CP])_", "", t)
    t = re.sub(f"[{UP}]+", lambda m: f"^({m.group(0).translate(SUP)})", t); return re.sub(r"[−–]", "-", re.sub(r"[×·⋅]", "*", t)).replace("÷", "/")


class Reader:
    """One side of an equation -> a function of the unknowns. `ways` counts readings: 2nC3 may mean (2n)C3 or 2·(nC3)."""
    def __init__(self, toks, whole): self.t, self.i, self.whole, self.names, self.comb, self.unsure = toks, 0, whole, set(), False, False
    def peek(self): return self.t[self.i] if self.i < len(self.t) else ""
    def eat(self, s=None):
        x = self.peek()
        if not x or s and x != s: raise ValueError(x)
        self.i += 1; return x
    def read(self):
        f = self.ratio()
        if self.i < len(self.t): raise ValueError(self.peek())
        return f
    def ratio(self):
        a = self.add()
        while self.peek() == ":": self.eat(); b = self.add(); a = (lambda p, q: lambda v: F(p(v)) / q(v))(a, b)
        return a
    def add(self):
        s = self.peek() == "-" and bool(self.eat()); a = self.mul(); a = (lambda p: lambda v: -p(v))(a) if s else a
        while self.peek() in ("+", "-"): o = self.eat(); b = self.mul(); a = (lambda p, q, k: lambda v: p(v) + k * q(v))(a, b, 1 if o == "+" else -1)
        return a
    def mul(self):
        a = self.power()
        while (x := self.peek()) and (x in "*/" or re.match(r"[\da-z(CP]", x)):
            if x in "*/": self.eat()
            b = self.power(); a = (lambda p, q, d: lambda v: F(p(v)) / q(v) if d else p(v) * q(v))(a, b, x == "/")
        return a
    def power(self):
        a = self.atom()
        while self.peek() == "!": self.eat(); self.comb = True; a = (lambda p: lambda v: fact(p(v)))(a)
        if self.peek() == "^":
            self.eat(); b = self.atom(); return (lambda p, q: lambda v: F(p(v)) ** small(q(v)))(a, b)
        return a
    def single(self):
        x = self.eat()
        if x == "(": f = self.ratio(); self.eat(")"); return f
        if re.fullmatch(r"\d+(?:\.\d+)?", x): return lambda v, k=F(x): k
        if re.fullmatch(r"[a-z]", x): self.names.add(x); return lambda v: F(v[x])
        raise ValueError(x)
    def atom(self):
        if self.peek() in ("C", "P"):
            k = self.eat(); self.eat("("); a = self.add(); self.eat(","); b = self.add(); self.eat(")"); self.comb = True; return (lambda p, q: lambda v: choose(k, p(v), q(v)))(a, b)
        n = self.i; a = self.single()
        if self.whole and re.fullmatch(r"\d+", self.t[n]) and self.i + 1 < len(self.t) and re.fullmatch(r"[a-z]", self.peek()) and self.t[self.i + 1] in ("C", "P"): self.unsure = True; b = self.single(); a = (lambda p, q: lambda v: p(v) * q(v))(a, b)
        if self.peek() in ("C", "P") and self.i + 1 < len(self.t) and (self.t[self.i + 1] != "(" or not self.pair(self.i + 1)):
            k = self.eat(); b = self.single(); self.comb = True; return (lambda p, q: lambda v: choose(k, p(v), q(v)))(a, b)
        return a
    def pair(self, i):
        """Is this bracket the (n, r) of C(n, r)?"""
        d = 0
        for x in self.t[i:]:
            d += (x == "(") - (x == ")")
            if x == "," and d == 1: return True
            if not d: return False
        return False


class Undefined(Exception): pass


def whole(x):
    if F(x).denominator != 1 or not 0 <= x <= 500: raise Undefined
    return int(x)
def fact(x): return math.factorial(whole(x))
def choose(k, n, r):
    n, r = whole(n), whole(r)
    if r > n: raise Undefined
    return math.comb(n, r) if k == "C" else math.perm(n, r)
def small(x):
    if F(x).denominator != 1 or abs(x) > 60: raise Undefined
    return int(x)


def side(toks, i, step):
    """The longest piece of mathematics that ends (or starts) at place i."""
    d, j = 0, i
    while 0 <= j < len(toks):
        x = toks[j]
        if x == ("(" if step > 0 else ")"): d += 1
        elif x == (")" if step > 0 else "("):
            if not d: break
            d -= 1
        elif x == "," and not d or not re.fullmatch(r"\d+(?:\.\d+)?|[a-z]|[CP]|[-+*/^,!:]", x): break
        j += step
    return toks[i:j] if step > 0 else toks[j + 1:i + 1]


def value(o):
    m = re.fullmatch(r"\s*(?:\(?[a-z](?:\s*[-+]\s*[a-z])?\)?\s*=\s*)?(-?\d+)(?:\s*/\s*(\d+))?\s*\.?\s*", norm(o)); return F(int(m.group(1)), int(m.group(2) or 1)) if m and m.group(2) != "0" and int(m.group(2) or 1) else None


def show(v): return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def solve(stem, options, whole_):
    toks = [y for x in TOK.findall(norm(stem)) for y in (list(x) if re.fullmatch(r"[a-z]?[CP][a-z]?", x) else [x])]; eqs, want, unsure = [], None, False
    def read(q):
        nonlocal unsure
        r = Reader(q, whole_); f = r.read(); unsure |= r.unsure; return f, r.names, r.comb
    for i, x in enumerate(toks):
        if x != "=": continue
        a, b = side(toks, i - 1, -1), side(toks, i + 1, 1)
        if not a: return None
        L = read(a)
        if b: R = read(b); eqs.append((L[0], R[0], L[1] | R[1], L[2] or R[2]))
        elif L[2] or L[1]: want = (L, a)                                                     # "then ⁿC₂ = ?"
    names = sorted(set().union(*[e[2] for e in eqs])) if eqs else []
    if not any(e[3] for e in eqs) or not 1 <= len(names) <= 2: return None
    ask = [m for m in re.finditer(r"\b(?:find|determine|calculate|what is|value of|values of|then|is)\s+(?:the )?(?:value of |values of )?(?=[\da-z(CP^])", norm(stem)) if not re.match(r"(?:for|which|what|the)\b", norm(stem)[m.end():])]
    for m in ask:
        if want: break
        t = [y for x in TOK.findall(norm(stem)[m.end():]) for y in (list(x) if re.fullmatch(r"[a-z]?[CP][a-z]?", x) else [x])]; q = side(t, 0, 1)
        if q and not (len(q) < len(t) and t[len(q)] == "="):
            try: L = read(q)
            except ValueError: continue
            if L[1] and L[1] <= set(names): want = (L, q)
    if not want:
        if len(names) != 1: return None
        want = (read([names[0]]), [names[0]])
    if not want[0][1] <= set(names): return None
    found = []
    for v in itertools.product(range(201 if len(names) == 1 else 61), repeat=len(names)):
        v = dict(zip(names, v))
        try:
            if all(e[0](v) == e[1](v) for e in eqs): found.append((v, F(want[0][0](v))))
        except (Undefined, ZeroDivisionError): pass
        if len(found) > 12: return None
    return (names, want[1], found, unsure) if found else None


def equation(stem, options):
    out = []
    for w in (True, False):
        try: r = solve(stem, options, w)
        except (ValueError, IndexError, RecursionError): r = None
        if r and r not in out: out.append(r)
        if not r or not r[3]: break
    val = {L: value(o) for L, o in options.items()}; fits = [(r, sorted({x for _, x in r[2]})) for r in out]
    if len(fits) == 2:                                                                   # two readings: only one of them may lead to an option
        fits = [f for f in fits if any(v in f[1] for v in val.values())]
    if len(fits) != 1: return ""
    (names, ask, found, _), vals = fits[0]; hit = [L for L, v in val.items() if v in vals]; name = re.sub(r"\((\w)\)(?=[CP])|(?<=[CP])\((\w)\)", lambda m: m.group(1) or m.group(2), "".join(ask)).replace("*", "·").replace("-", " − ").replace("+", " + ")
    if len(vals) > 3 and len(hit) != 1: return ""
    first = " or ".join(dict.fromkeys(", ".join(f"{k} = {v[k]}" for k in names) for v, _ in found)); say = f"trying every whole number in the equation leaves only {first}"
    if len(ask) > 1: say += f", so {name} = " + " or ".join(map(show, vals))
    return say + (f", which is option {hit[0]}" if len(hit) == 1 and len(vals) == 1 else f"; only option {hit[0]} is one of them, which is option {hit[0]}" if len(hit) == 1 else "")


def primes(n):
    d, p = {}, 2
    while n > 1:
        while n % p == 0: d[p] = d.get(p, 0) + 1; n //= p
        p += 1 if p * p <= n else max(1, n - p)
    return d


ROOT = r"(?:(\d+)\s*\^\s*\(?\s*\(?(\d+)\s*/\s*(\d+)\)?\s*\)?|(√|∛|∜)\s*\(?(\d+)\)?|(\d+))"


def rational(stem, options):
    t = re.sub(r"\\sqrt\s*\[(\d+)\]\s*\{(\d+)\}", r"\2^(1/\1)", stem); t = re.sub(r"\\d?frac\s*\{(\d+)\}\s*\{(\d+)\}", r"\1/\2", re.sub(r"\\sqrt\s*\{(\d+)\}", r"√\1", t)); t = norm(t)
    m = re.search(r"number of (rational|integral|integer|irrational) terms[^()]*\(\s*" + ROOT + r"\s*[-+]\s*" + ROOT + r"\s*\)\s*\^\s*\(?(\d+)\)?", t, re.I)
    if not m: return ""
    def one(g): b = int(g[0] or g[4] or g[5]); e = F(int(g[1]), int(g[2])) if g[0] else F(1, {"√": 2, "∛": 3, "∜": 4}[g[3]]) if g[3] else F(1); return {p: k * e for p, k in primes(b).items()}
    A, B, N = one(m.groups()[1:7]), one(m.groups()[7:13]), int(m.group(14))
    if not 0 < N <= 5000: return ""
    ks = [k for k in range(N + 1) if all(((N - k) * A.get(p, F(0)) + k * B.get(p, F(0))).denominator == 1 for p in {*A, *B})]; bad = m.group(1).lower() == "irrational"; v = N + 1 - len(ks) if bad else len(ks)
    say = ", ".join(map(str, ks)) if len(ks) < 5 else f"{ks[0]}, {ks[1]}, {ks[2]}, …, {ks[-1]}"; hit = [L for L, o in options.items() if value(o) == v]
    pw = lambda d, e: " · ".join(f"{p}^({'' if x.numerator == 1 else x.numerator}{e if len(e) < 2 or x.numerator == x.denominator == 1 else f'({e})'}{f'/{x.denominator}' if x.denominator > 1 else ''})" for p, x in sorted(d.items()))
    return f"term k holds {pw(A, f'{N} − k')} · {pw(B, 'k')}; every exponent is whole only for k = {say}: {len(ks)} rational term{'s' * (len(ks) != 1)}" + (f", so {v} of the {N + 1} are irrational" if bad else "") + (f", which is option {hit[0]}" if len(hit) == 1 else "")


def series(stem, options):
    """(1 + ax)ⁿ = 1 + 12x + 60x² + …"""
    t = norm(stem); m = re.search(r"\(\s*1\s*([-+])\s*([a-z])\s*x\s*\)\s*\^\s*\(?([a-z])\)?\s*=\s*1\s*([-+])\s*(\d+)\s*x\s*([-+])\s*(\d+)\s*x\s*\^\s*\(?2\)?", t)
    if not m or m.group(2) == m.group(3): return ""
    c, d = int(m.group(5)) * (-1 if m.group(4) == "-" else 1), int(m.group(7)) * (-1 if m.group(6) == "-" else 1)
    if c * c == 2 * d: return ""
    n = F(c * c, c * c - 2 * d); a = c / n * (-1 if m.group(1) == "-" else 1)
    if n.denominator != 1 or n < 2: return ""
    order = re.search(rf"\b([{m.group(2)}{m.group(3)}])\s*(?:and|,|&)\s*([{m.group(2)}{m.group(3)}])\b", t[m.end():]); d = {m.group(2): a, m.group(3): n}; want = [d[x] for x in order.groups()] if order and order.group(1) != order.group(2) else None
    hit = [L for L, o in options.items() if want and [F(x) for x in re.findall(r"-?\d+(?:/\d+)?", norm(o))] == want]
    return f"comparing coefficients: {m.group(3)}·{m.group(2)} = {c if m.group(1) == '+' else -c} and {m.group(3)}({m.group(3)} − 1)/2·{m.group(2)}² = {m.group(7) if m.group(6) == '+' else '−' + m.group(7)}, so {m.group(2)} = {show(a)} and {m.group(3)} = {n}" + (f", which is option {hit[0]}" if len(hit) == 1 else "")


def twins(stem, options):
    """(x + a)ⁿ ± (x − a)ⁿ keeps only every second term."""
    t = norm(stem); m = re.search(r"\(\s*([a-z\d]+)\s*\+\s*([a-z\d]+)\s*\)\s*\^\s*\(?(\d+|[a-z])\)?\s*([-+])\s*\(\s*\1\s*-\s*\2\s*\)\s*\^\s*\(?\3\)?", t)
    if not m or not re.search(r"\bterms\b", t): return ""
    minus = m.group(4) == "-"; count = lambda n: (n + 1) // 2 if minus else n // 2 + 1; rule = "only the terms with odd powers of the second letter stay" if minus else "only the terms with even powers of the second letter stay"
    if m.group(3).isdigit(): v = count(int(m.group(3))); hit = [L for L, o in options.items() if value(o) == v]; return f"{rule}: {v} terms" + (f", which is option {hit[0]}" if len(hit) == 1 else "") if re.search(r"(?:number of|how many) terms", t) else ""
    k = re.search(r"\b(\d+) terms", t)
    if not k: return ""
    ns = [n for n in range(1, 400) if count(n) == int(k.group(1))]; hit = [L for L, o in options.items() if sorted(map(int, re.findall(r"\d+", o))) == ns]
    return f"{rule}, so the number of terms is {'(n + 1)/2' if minus else 'n/2 + 1'} rounded down; {k.group(1)} terms need n = {' or '.join(map(str, ns))}" + (f", which is option {hit[0]}" if len(hit) == 1 else "") if ns else ""


def facts(stem, options=None):
    if len(stem) > 700: return ""
    for f in (rational, series, twins, equation):
        r = f(stem, options or {})
        if r: return r
    return ""

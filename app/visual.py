"""Reads a question, works out what it describes, and returns the numbers for a picture. Plain code: instant and exact.
Rule: when anything is unclear, return nothing. A missing picture is fine, a wrong one is not.
`result` is a value the picture shows that can be compared with the answer key (used by the tests)."""
import math, re, ideas
import network
from fractions import Fraction
from calc import compile_expr
from kb import split_options

SUP, SUB = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ˣⁿ", "0123456789-+xn"), str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
WORD = dict(one=1, two=2, three=3, four=4, five=5, six=6, seven=7, eight=8, nine=9, ten=10)


_MOD = {ord(a): "^" + b for a, b in zip("ᴬᴮᴰᴱᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾᴿᵀᵁⱽᵂᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐᵒᵖʳˢᵗᵘᵛʷʸᶻ", "ABDEGHIJKLMNOPRTUVWabcdefghijklmoprstuvwyz")}


def plain(t):
    t = re.sub("([⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ˣⁿ]+)", lambda m: "^" + m.group(1).translate(SUP), (t or "").translate(_MOD)).translate(SUB)
    for a, b in (("−", "-"), ("–", "-"), ("µ", "u"), ("μ", "u"), ("×", "x"), ("·", "*"), ("⋅", "*"), ("’", "'"), ("º", "°"), ("\u2126", "\u03a9"), ("\u00b5", "u"), ("\u03bc", "u")): t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip()


N = r"([+-]?\s?\d+(?:\.\d+)?(?:\s?[x*]\s?10\s?\^?\s?\(?[+-]?\d+\)?)?)"
def num(s):
    m = re.fullmatch(r"([+-]?\d+(?:\.\d+)?)(?:[x*]10\^?\(?([+-]?\d+)\)?)?", s.replace(" ", "")); return float(m.group(1)) * 10 ** int(m.group(2) or 0)
PRE = {"": 1, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "k": 1e3, "c": 1e-2}


def nice(v, d=3):
    """2.0 -> 2, 0.333… -> 1/3, 1.414… -> √2"""
    if abs(v) < 1e-9: return "0"
    if abs(v - round(v)) < 1e-6: return f"{round(v)}".replace("-", "−")
    f = Fraction(v).limit_denominator(12)
    if abs(float(f) - v) < 1e-7: return f"{f.numerator}/{f.denominator}".replace("-", "−")
    s = v * v
    if abs(s - round(s)) < 1e-6 and s < 200: return ("−" if v < 0 else "") + f"√{round(s)}"
    return f"{v:.{d}g}".replace("-", "−")
def sig(v, n=3):
    if abs(v) < 1e-13: return "0"                       # only what is left over from rounding
    s = f"{v:.{n}g}"
    if "e" in s and 1e-3 <= abs(v) < 1e5: s = f"{float(s):.0f}" if abs(v) >= 1 else f"{float(s)}"
    if "e" in s: a, e = s.split("e"); return f"{a}×10{str(int(e)).translate(str.maketrans('0123456789-', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻'))}".replace("-", "−")
    return s.replace("-", "−")


def sig4(v, *_): return sig(v, 4)


# ------------------------------------------------------------------ functions
END = re.compile(r"(?:[,;?]|\.(?!\d)|\s(?:is|are|and|then|find|for|where|when|has|have|on|in|at|with|if|which|what|from|to|as|intersects?|equals?|N|if)\b|\s\(?[A-E][).:-]\s|…|\.\.)", re.I)


def to_calc(e):
    e = e.replace("√", "sqrt").replace("∛", "cbrt").replace("[", "(").replace("]", ")").replace("{", "(").replace("}", ")").replace("^", "**").strip(" .:")
    if e.count("|") % 2: return None
    k = [0]; e = re.sub(r"\|", lambda m: (k.__setitem__(0, k[0] + 1) or ("abs(" if k[0] % 2 else ")")), e)
    e = re.sub(r"\b(sqrt|cbrt|ln|log|sin|cos|tan)\s*(\d*x|\d+)\b", r"\1(\2)", e)
    e = re.sub(r"(?<![a-z\d.])(\d+(?:\.\d+)?)\s*(?=(?:x|e\*\*|abs|sqrt|cbrt|ln|log|sin|cos|tan|\())", r"\1*", e); e = re.sub(r"\)\s*(?=[\dx(]|abs|sqrt|e\*\*)", ")*", e); e = re.sub(r"(?<![a-z])x\s*(?=\(|x|abs|sqrt|e\*\*)", "x*", e)
    e = re.sub(r"\*\*\s*(-?\d*)x", r"**(\1*x)", e).replace("(*x)", "(x)").replace("(-*x)", "(-x)")
    return e


def functions(t):
    out = []
    for m in re.finditer(r"(?<![A-Za-z'])([fghyFp])\s*(?:\(\s*x\s*\))?\s*=\s*", t):
        if re.search(r"(?:asymptotes?|lines?|axis|slope|tangent)(?:\s+(?:is|at|has|are))?\s*$", t[max(0, m.start() - 26):m.start()], re.I): continue
        rest = t[m.end():m.end() + 90]; e = END.search(rest); src = rest[:e.start()] if e else rest
        if "x" not in src or re.search(r"[<>≤≥{]|\bif\b", rest[:len(src) + 8]) or re.search(r"[a-df-wyzA-Z]", re.sub(r"sqrt|cbrt|ln|log|sin|cos|tan|abs", "", src.replace("√", ""))): return []
        x = to_calc(src)
        try: f = compile_expr(x, "x"); [f(v) for v in (.37, 1.91)]
        except (ValueError, ZeroDivisionError, OverflowError, TypeError): return []
        out.append((m.group(1), src.strip(" .:"), f))
    return out


def safe(f):
    def g(x):
        try: y = f(x)
        except (ZeroDivisionError, ValueError, OverflowError, TypeError): return None
        return y if isinstance(y, (int, float)) and math.isfinite(y) else None
    return g


def study(f):
    """Zeros, poles, holes and end behaviour of a function, found numerically."""
    g = safe(f); R = 20; grid = [i / 24 for i in range(-R * 24, R * 24 + 1)]; zeros, poles, holes = [], [], []; add = lambda L, v: L.append(v) if all(abs(v - w) > 1e-4 for w in L) else None
    def tidy(v): r = round(v * 60) / 60; return r if abs(r - v) < 1e-6 else v
    for x in grid:
        if g(x) is None and g(x - 1e-4) is not None and g(x + 1e-4) is not None:
            a, b = g(x - 1e-5), g(x + 1e-5)
            if a is not None and b is not None and abs(a - b) < 1e-2 * (1 + abs(a)) and abs(a) < 1e3: holes.append((x, (a + b) / 2))
            else: add(poles, x)
    for a, b in zip(grid, grid[1:]):
        u, v = g(a), g(b)
        if u is None or v is None: continue
        if abs(u) < 1e-12: add(zeros, a)
        elif u * v < 0:
            lo, hi, s = a, b, u
            for _ in range(80):
                m = (lo + hi) / 2; w = g(m)
                if w is None: break
                if w * s > 0: lo = m
                else: hi = m
            m = (lo + hi) / 2; w = g(m)
            if w is not None and abs(w) < 1e-6 * (1 + abs(u) + abs(v)): add(zeros, tidy(m))
            elif w is None or abs(w) > 1e3: add(poles, tidy(m))
    for a, b, c in zip(grid, grid[1:], grid[2:]):                               # a zero that only touches the axis
        u, v, w = g(a), g(b), g(c)
        if None not in (u, v, w) and u * w > 0 and abs(v) <= abs(u) and abs(v) <= abs(w) and abs(v) < .5:
            lo, hi = a, c
            for _ in range(70):
                p, q = lo + (hi - lo) / 3, hi - (hi - lo) / 3
                if abs(g(p) or 0) < abs(g(q) or 0): hi = q
                else: lo = p
            m = tidy((lo + hi) / 2)
            if g(m) is not None and abs(g(m)) < 1e-9: add(zeros, m)
    zeros = sorted(z for z in zeros if all(abs(z - h[0]) > 1e-4 for h in holes) and all(abs(z - p) > 1e-6 for p in poles))
    flat = slant = None; a, b, c, d = g(1e5), g(2e5), g(-1e5), g(-2e5)
    if None not in (a, b, c, d):
        m = (b - a) / 1e5; n = (d - c) / -1e5
        if abs(m) < 1e-7 and abs(n) < 1e-7 and abs(b - d) < 1e-2: flat = round((b + d) / 2, 3)
        elif abs(m - n) < 1e-7 and abs((b - m * 2e5) - (d + m * 2e5)) < 1e-2 and poles: slant = (round(m, 4), round(((b - m * 2e5) + (d + m * 2e5)) / 2, 2))
    return dict(zeros=zeros, poles=sorted(poles), holes=holes, flat=flat if poles or holes or (a is not None and abs((g(3) or 0) - (flat or 0)) > 1e-9) else None, slant=slant)


def plot(t, stem):
    fs = functions(stem)
    if not fs or len(fs) > 2: return None
    work = re.search(r"\bforce\b", stem, re.I)
    if fs[0][0] == "F" or work:
        r = re.search(r"from\s*x\s*=\s*" + N + r"\s*(?:m\b)?\s*(?:to|and)\s*(?:x\s*=\s*)?" + N, stem)
        if not work or not r or len(fs) > 1: return None
        a, b = num(r.group(1)), num(r.group(2)); f = safe(fs[0][2]); n = 2000
        if not a < b or b - a > 200 or None in [f(a + (b - a) * i / 50) for i in range(51)]: return None
        W = sum((f(a + (b - a) * i / n) + 4 * f(a + (b - a) * (i + .5) / n) + f(a + (b - a) * (i + 1) / n)) for i in range(n)) * (b - a) / n / 6; pad = (b - a) * .25; x0, x1 = min(a - pad, 0), b + pad
        pts = [[round(x, 4), y] for x in [x0 + (x1 - x0) * i / 160 for i in range(161)] if (y := f(x)) is not None]
        return dict(type="plot", curves=[dict(name=f"F = {fs[0][1]}", pts=pts, n=1)], x=[x0, x1], y=span([p[1] for p in pts] + [0]), shade=[a, b], xlab="x (m)", ylab="F (N)", note=f"Area = work = {sig(W, 4)} J", caption="Work is the area under the force graph.", result=[W])
    if re.search(r"divided by|quotient|remainder|synthetic", stem, re.I): return None
    if len(fs) == 1 and fs[0][0] != "y" and re.search(r"\^\(?-1\)?|inverse", stem, re.I):
        f = safe(fs[0][2]); pos = re.search(r"R\s?\^?\+\s*(?:→|->|to)", stem); A = 6; pts = [[round(x, 3), y] for x in [(0 if pos else -A) + (A if pos else 2 * A) * i / 300 for i in range(301)] if (y := f(x)) is not None and abs(y) <= 40]
        if len(pts) < 60: return None
        if max(p[1] for p in pts) - min(p[1] for p in pts) < 1: return None
        one = all(b[1] > a[1] for a, b in zip(pts, pts[1:])) or all(b[1] < a[1] for a, b in zip(pts, pts[1:]))
        return dict(type="plot", inverse=True, curves=[dict(name=f"{fs[0][0]}(x) = {fs[0][1]}", pts=pts, n=1), dict(name=f"{fs[0][0]}⁻¹", pts=[[y, x] for x, y in pts], n=2)], x=[-A, A], y=[-A, A], caption="The inverse is the mirror image of the function in the line y = x" + ("" if one else ". A curve that turns back fails the horizontal line test, so its mirror image is not a function"), result=[])
    if work or re.search(r"derivative|∫|integral|velocity|displacement|position", stem, re.I): return None
    S = [study(f) for _, _, f in fs]; keys = [v for s in S for v in s["zeros"][:8] + s["poles"] + [h[0] for h in s["holes"]]]; g0 = safe(fs[0][2])
    lo, hi = (min(keys), max(keys)) if keys else (0, 0); w = max(hi - lo, 4); x0, x1 = min(lo - .45 * w, -1), max(hi + .45 * w, 1)
    if x1 - x0 < 6: c = (x0 + x1) / 2; x0, x1 = c - 3.5, c + 3.5
    if x1 - x0 > 44: return None
    curves, ys, marks, vl, hl, far, tops = [], [0], [], [], [], "", []
    for k, ((nm, src, f), s) in enumerate(zip(fs, S)):
        g = safe(f); pts, last = [], None
        for i in range(421):
            x = x0 + (x1 - x0) * i / 420; y = g(x)
            if any(abs(x - p) < (x1 - x0) / 840 for p in s["poles"]): y = None
            if last is not None and any(last < p < x for p in s["poles"]): pts.append(None)
            pts.append([round(x, 4), y] if y is not None else None); last = x
        inner = sorted(p[1] for p in pts if p); 
        if len(inner) < 40: return None
        curves.append(dict(name=f"{nm if nm != 'y' or len(fs) > 1 else 'y'}{'(x)' if nm != 'y' else ''} = {src}", pts=pts, n=k + 1)); ys += [inner[int(len(inner) * q)] for q in ((.1, .9) if s["poles"] else (.06, .94))] + [y for _, y in s["holes"]]
        if len(fs) == 1:
            for z in s["zeros"][:6]: marks.append(dict(x=z, y=0, label=nice(z)))
            y = g(0)
            if y is not None and abs(y) > 1e-9 and abs(y) < 1e4: marks.append(dict(x=0, y=y, label=nice(y), side=1)); ys.append(y)
        z = s["zeros"]; tops.append(max([abs(p[1]) for p in pts if p and z[0] < p[0] < z[-1]], default=0) if len(z) > 1 and not s["poles"] else 0)
        vl += [dict(x=p, label=f"x = {nice(p)}") for p in s["poles"][:4]]
        if len(fs) == 1 and s["flat"] is not None: hl.append(dict(y=s["flat"], label=f"y = {nice(s['flat'])}")); ys.append(s["flat"])
    top, y = max(tops), g0(0) if len(fs) == 1 else None
    if all(tops) and max(map(abs, ys)) > 12 * top:                                              # the hills between the zeros are the point: the steep ends may leave the picture
        ys = [-2.2 * top, 2.2 * top]
        if y is not None and abs(y) > 12 * top: marks = [v for v in marks if not v.get("side")]; far = f"f(0) = {nice(y)} lies far {'above' if y > 0 else 'below'} this picture"
        elif y is not None: ys.append(1.1 * y)
    s = S[0]; bits = []
    if len(fs) == 1:
        if s["zeros"]: bits.append(("Zero" if len(s["zeros"]) == 1 else "Zeros") + " at x = " + ", ".join(nice(z) for z in s["zeros"][:6]))
        elif not s["poles"] and re.search(r"zero|root|solution", stem, re.I): bits.append("No real zeros")
        if far: bits.append(far)
        if s["poles"]: bits.append("vertical asymptote" + ("s" if len(s["poles"]) > 1 else "") + " x = " + ", ".join(nice(p) for p in s["poles"][:4]))
        if s["flat"] is not None: bits.append(f"horizontal asymptote y = {nice(s['flat'])}")
        if s["holes"]: bits.append("hole at " + ", ".join(f"({nice(a)}, {nice(b)})" for a, b in s["holes"][:2]))
        if s["slant"]: m, b = s["slant"]; bits.append(f"slant asymptote y = {'' if m == 1 else '−' if m == -1 else nice(m)}x{' + ' + nice(b) if b > 0 else ' − ' + nice(-b) if b < 0 else ''}")
    elif re.search(r"zero|root|x-intercept", stem, re.I): bits = [f"{f[0] + '(x)' if f[0] != 'y' else ('first', 'second')[k] + ' curve'}: {len(x['zeros'])} zero{'s' if len(x['zeros']) != 1 else ''}" + (" at x = " + ", ".join(nice(z) for z in x["zeros"][:6]) if x["zeros"] else "") for k, (f, x) in enumerate(zip(fs, S))]
    cap = "; ".join(bits); cap = cap[:1].upper() + cap[1:]
    return dict(type="plot", curves=curves, x=[x0, x1], y=span(ys), marks=marks, vlines=vl, hlines=hl, slant=S[0]["slant"] if len(fs) == 1 else None, holes=[dict(x=a, y=b) for s in S for a, b in s["holes"]], caption=cap, result=[*s["zeros"], *s["poles"], *([s["flat"]] if s["flat"] is not None else [])])


def span(ys):
    a, b = min(ys), max(ys)
    if b - a < 2: m = (a + b) / 2; a, b = min(a, m - 1.6), max(b, m + 1.6)
    p = (b - a) * .16; return [a - p, b + p]


# ------------------------------------------------------------------ probability and counting
def venn(t, stem):
    s = re.sub(r"\b(one|two|three|four|five|six|seven|eight|nine|ten)\b(?= (?:students?|people|persons?|takes?|likes?|neither|of them|does|do))", lambda m: str(WORD[m.group(1).lower()]), stem, flags=re.I)
    p = {k: re.search(rf"P\s*\(\s*{r}\s*\)\s*=\s*(\d+/\d+|\d*\.?\d+)", s) for k, r in dict(a="A", b="B", i=r"A\s*∩\s*B", u=r"A\s*∪\s*B", d=r"A\s*-\s*B").items()}; val = lambda m: float(Fraction(m.group(1))) if m else None
    if sum(m is not None for m in p.values()) >= 2:
        a, b, i, u, d = (val(p[k]) for k in "abiud"); ind, ex = re.search(r"independent", s, re.I), re.search(r"mutually exclusive|disjoint", s, re.I)
        if ex: i = 0
        for _ in range(3):
            if i is None and a is not None and d is not None: i = a - d
            if i is None and None not in (a, b, u): i = a + b - u
            if i is None and ind and None not in (a, b): i = a * b
            if b is None and ind and None not in (a, u) and a < 1: b = (u - a) / (1 - a)
            if b is None and None not in (a, u, i): b = u - a + i
            if a is None and None not in (b, u, i): a = u - b + i
        if None in (a, b, i): return None
        r = [a - i, i, b - i, 1 - a - b + i]
        if min(r) < -1e-9 or max(r) > 1 + 1e-9: return None
        r = [abs(round(x, 6)) for x in r]; return dict(type="venn", A="A", B="B", v=[nice(x) for x in r], caption=f"All four regions add up to 1. P(A ∪ B) = {nice(sum(r[:3]))}", result=r)
    tot = re.search(r"(?:group|class|survey|sample|total|school|set) of (\d+)|(?:Of|Out of|Among) (\d+) (?:students|people)|(\d+) (?:students|people) (?:were|are) (?:surveyed|asked)", s, re.I); T = int(next(x for x in tot.groups() if x)) if tot else None
    cats = re.findall(r"(\d+) (?:of them |students |people )?(?:take|takes|like|likes|study|studies|play|plays|read|reads|drink|speak|speaks|own|owns|prefer|chose|have|has|passed)(?: only)? (?:the |an? )?(\w+)", s, re.I)
    if re.search(r"\bonly\b|\bthree (?:subjects|sports)", s): return None
    both = re.search(r"(\d+)[^.\d]{0,28}\bboth\b", s); none = re.search(r"(\d+)[^.\d]{0,28}\b(?:neither|none of|no )", s); C = [(int(n), w) for n, w in cats if w.lower() not in ("both", "neither", "none", "part", "at", "exactly")]
    if T is None or len(C) != 2 or C[0][1].lower() == C[1][1].lower(): return None
    (a, A), (b, B) = C; i = int(both.group(1)) if both else None; n = int(none.group(1)) if none else None
    if i is None and n is not None: i = a + b + n - T
    elif i is not None and n is None: n = T - (a + b - i)
    elif i is None: return None
    r = [a - i, i, b - i, n]
    if min(r) < 0 or sum(r) != T: return None
    return dict(type="venn", A=f"{A} {a}", B=f"{B} {b}", v=[str(x) for x in r], caption=f"{r[0]} + {r[1]} + {r[2]} + {r[3]} = {T} in total", result=r)


def dice(t, stem):
    if not re.search(r"\b(?:two|2|pair of)\s+(?:\w+\s+)?dice\b", stem, re.I): return None
    m = re.search(r"\b(?:sum|total)\b[^.?]{0,45}?(divisible by|a multiple of|multiple of|greater than|more than|less than|at least|at most|equals?(?: to)?|is|of|=)\s*(\d+)", stem, re.I)
    if m:
        op, k = m.group(1).lower(), int(m.group(2)); f = {"divisible by": lambda s: s % k == 0, "a multiple of": lambda s: s % k == 0, "multiple of": lambda s: s % k == 0, "greater than": lambda s: s > k, "more than": lambda s: s > k, "less than": lambda s: s < k, "at least": lambda s: s >= k, "at most": lambda s: s <= k}.get(op, lambda s: s == k)
        hit = [(a, b) for a in range(1, 7) for b in range(1, 7) if f(a + b)]; name = f"sum {'= ' + str(k) if op not in ('divisible by', 'a multiple of', 'multiple of', 'greater than', 'more than', 'less than', 'at least', 'at most') else op + ' ' + str(k)}"
    elif re.search(r"same number|doubles?\b|equal numbers", stem, re.I): hit = [(a, a) for a in range(1, 7)]; name = "both dice the same"
    else: return None
    if not hit or re.search(r"difference|product|or (?:a )?(?:sum|total)|not\b", stem, re.I): return None
    if m and re.search(r"\b(?:given|knowing|if)\b[^.?]{0,40}$", stem[:m.start()], re.I): return dict(type="dice", hit=hit, caption=f"Given that condition ({name}), only these {len(hit)} of the 36 outcomes are left to choose from", result=[len(hit)])
    return dict(type="dice", hit=hit, caption=f"{len(hit)} of the 36 equally likely outcomes have {name}: {len(hit)}/36" + (f" = {Fraction(len(hit), 36)}" if Fraction(len(hit), 36).denominator != 36 else ""), result=[len(hit) / 36, len(hit)])


def letters(t, stem):
    m = re.search(r"letters?\s+(?:of|in|from)\s+(?:the\s+)?word\s*[“\"'(]?\s*([A-Z]{3,12})\b", stem) or re.search(r"\bword\s*[“\"'(]?\s*([A-Z]{4,12})\b", stem)
    if not m or not re.search(r"arrang|permut|how many|number of|different", stem, re.I): return None
    w = m.group(1); cnt = {c: w.count(c) for c in w}; k = re.search(r"\b(\w+)[- ]letter\b", stem, re.I); k = (WORD.get(k.group(1).lower()) or (int(k.group(1)) if k.group(1).isdigit() else None)) if k else None
    a = re.search(r"(?:begins?|starts?)(?:ning|ing)? with (?:the )?(?:letters? )?[“\"']?([A-Z])\b", stem); z = re.search(r"ends?(?:ing)? with (?:the )?(?:letters? )?[“\"']?([A-Z])\b", stem)
    if re.search(r"together|vowel|consonant|not |never|next to|adjacent|separat|altern|at least|order|repeat|repetition", stem, re.I) or ((a or z or k) and max(cnt.values()) > 1): return dict(type="letters", word=w, cnt=cnt, caption=f"{w} has {len(w)} letters" + "".join(f", {c} appears {n} times" for c, n in cnt.items() if n > 1))
    if a or z or k:
        k = k or len(w); fixed = {x.group(1) for x in (a, z) if x}
        if not fixed <= set(w) or len(fixed) != sum(bool(x) for x in (a, z)) or k > len(w): return None
        left = len(w) - len(fixed); cells, n = [], 1
        for i in range(k):
            if i == 0 and a: cells.append(dict(ch=a.group(1)))
            elif i == k - 1 and z: cells.append(dict(ch=z.group(1)))
            else: cells.append(dict(n=left)); n *= left; left -= 1
        return dict(type="slots", cells=cells, caption=" × ".join(str(c["n"]) for c in cells if "n" in c) + f" = {n:,} ways", result=[n])
    n = math.factorial(len(w)); d = [math.factorial(c) for c in cnt.values() if c > 1]
    for x in d: n //= x
    return dict(type="letters", word=w, cnt=cnt, caption=f"{len(w)}!" + (" ÷ (" + " × ".join(f"{c}!" for c in cnt.values() if c > 1) + ")" if d else "") + f" = {n:,} arrangements", result=[n])


def choose(t, stem):
    if re.search(r"probab|at least|at most|exactly|or more|always|particular|never|order|president|must|refuse|not\b|different (?:positions|roles)|captain|round table|circle|geno|species", stem, re.I): return None
    m = re.search(r"(\d+)\s+(\w+)(?: \w+)?\s+and\s+(\d+)\s+(\w+).{0,140}?\b(\d+)\s+(\w+)(?: \w+)?\s+and\s+(\d+)\s+(\w+)", stem)
    st = lambda w: re.sub(r"(?:men)$", "man", w.lower()).rstrip("s")
    if m and re.search(r"select|choos|draw|committee|team|pick|form", stem, re.I):
        g = m.groups()
        if st(g[1]) == st(g[5]) and st(g[3]) == st(g[7]) and int(g[4]) <= int(g[0]) <= 14 and int(g[6]) <= int(g[2]) <= 14:
            G = [(int(g[0]), int(g[4]), g[1]), (int(g[2]), int(g[6]), g[3])]; v = [math.comb(n, k) for n, k, _ in G]; return dict(type="choose", groups=[dict(n=n, k=k, label=w) for n, k, w in G], caption=f"C({G[0][0]},{G[0][1]}) × C({G[1][0]},{G[1][1]}) = {v[0]} × {v[1]} = {v[0] * v[1]:,}", result=[v[0] * v[1]])
    m = re.search(r"(?:committee|team|group|set|selection) of (\d+|\w+) (?:\w+ ){0,3}?(?:from|out of|among)(?: \w+){0,3}? (\d+)\b", stem, re.I) or re.search(r"(?:choose|select|pick)(?:ing|ed)? (\d+|\w+) (?:\w+ ){0,3}?(?:from|out of|among)(?: \w+){0,3}? (\d+)\b", stem, re.I)
    if not m or len(re.findall(r"\d+", stem)) > 2: return None
    k = int(m.group(1)) if m.group(1).isdigit() else WORD.get(m.group(1).lower()); n = int(m.group(2))
    if not k or not 0 < k <= n <= 24: return None
    return dict(type="choose", groups=[dict(n=n, k=k, label="")], caption=f"C({n},{k}) = {math.comb(n, k):,} ways, order does not matter", result=[math.comb(n, k)])


TERM = re.compile(r"\s*([+-]?)\s*(\d*\.?\d*)\s*(?:(?:\*|)\s*([a-z])(?:\^\(?(-?\d+)\)?)?)?(?:\s*/\s*(\d*)([a-z])?(?:\^\(?(\d+)\)?)?)?\s*")
def pascal(t, stem):
    ms = re.findall(r"\(([^()]{3,16})\)\s*\^\(?(\d{1,2})\)?", stem)
    if len(ms) != 1 or not re.search(r"expan|term|coefficient|binomial|pascal", stem, re.I): return None
    n = int(ms[0][1]); parts = re.fullmatch(r"(\s*[^+-]+?)\s*([+-].+)", ms[0][0].strip())
    if not parts or not 2 <= n <= 16: return None
    T = []
    for p in parts.groups():
        m = TERM.fullmatch(p)
        if not m: return None
        c = Fraction(m.group(2) or 1) * (-1 if m.group(1) == "-" else 1) / Fraction(m.group(5) or 1); T.append((c, m.group(3), int(m.group(4) or 1) if m.group(3) else 0, m.group(6), int(m.group(7) or 1) if m.group(6) else 0))
    row = [math.comb(n, i) for i in range(n + 1)]; hi, r = [], None; q = re.search(r"\b(\d{1,2})(?:st|nd|rd|th) term", stem) or re.search(r"\b(third|fourth|fifth|sixth|seventh|second) term", stem, re.I); cap = f"Row {n} of Pascal’s triangle gives the {n + 1} coefficients C({n}, r)"
    if re.search(r"from the end|constant|independent of|free of", stem, re.I) and not re.search(r"constant term|independent of x|free of x", stem, re.I): return None
    v = {x[1] for x in T if x[1]} | {x[3] for x in T if x[3]}; want = re.search(r"(?:coefficient of|term (?:containing|in|of|with|involving)|containing)\s*(?:the )?([a-z])(?:\^\(?(-?\d+)\)?)?(?![\w/(*])", stem)
    if re.search(r"middle term", stem, re.I): hi = [n // 2] if n % 2 == 0 else [n // 2, n // 2 + 1]
    elif q and "from" not in stem[q.end():q.end() + 6]: r = int(q.group(1)) - 1 if q.group(1).isdigit() else dict(second=1, third=2, fourth=3, fifth=4, sixth=5, seventh=6)[q.group(1).lower()]; hi = [r]
    elif len(v) == 1 and (want or re.search(r"constant term|independent of x|free of x", stem, re.I)):
        e = int(want.group(2) or 1) if want else 0; ex = lambda x: x[2] - x[4]
        r = next((r for r in range(n + 1) if ex(T[0]) * (n - r) + ex(T[1]) * r == e), None)
        if r is None: return None
        hi = [r]
    if any(h > n for h in hi): return None
    res = []
    if len(hi) == 1:
        r = hi[0]; c = row[r] * T[0][0] ** (n - r) * T[1][0] ** r; res = [float(c)]; pw = lambda x: f"({nice(float(x))})" if x < 0 or x.denominator > 1 else nice(float(x))
        cap = f"Term {r + 1}: C({n},{r}) = {row[r]}" + (f", coefficient {row[r]} × {pw(T[0][0])}{sup(n - r)} × {pw(T[1][0])}{sup(r)} = {nice(float(c)) if abs(c) < 1e7 else sig(float(c), 4)}" if (T[0][0], T[1][0]) != (1, 1) else "")
    return dict(type="pascal", n=n, row=row, hi=hi, caption=cap, result=res)
def sup(n): return "" if n == 1 else str(n).translate(str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻"))


# ------------------------------------------------------------------ physics
def charges(t, stem):
    if re.search(r"triangle|square|three charges|four charges|sphere|dipole|plates|q3|third|perpendicular|corner", stem, re.I): return None
    q = {i: re.search(rf"[qQ]\s?_?{i}\s*=\s*{N}\s*(u|n|m|p)?C\b", stem) for i in (1, 2)}
    if all(q.values()): v = [num(q[i].group(1)) * PRE[q[i].group(2) or ""] for i in (1, 2)]
    else:
        m = re.search(rf"charges? (?:of )?{N}\s*(u|n|m|p)?C?\s*and\s*{N}\s*(u|n|m|p)?C\b", stem)
        if not m: return None
        v = [num(m.group(1)) * PRE[m.group(2) or m.group(4) or ""], num(m.group(3)) * PRE[m.group(4) or ""]]
    if re.search(r"two negative", stem, re.I): v = [-abs(x) for x in v]
    if not all(v) or re.search(r"opposite|unlike", stem, re.I) and v[0] * v[1] > 0: return None
    ds = re.findall(rf"(?:apart|separated by|separation(?: of| is)?|distance(?: of| between them(?: is| of)?| is)?)\s*(?:a distance (?:of )?)?{N}\s*(cm|mm|m|km)\b|{N}\s*(cm|mm|m|km)\s*(?:apart|from each other|away)", stem)
    ds = {(a or c, b or e) for a, b, c, e in ds}
    if len(ds) != 1: return None
    s, unit = ds.pop(); d = num(s); lab = lambda x: ("+" if x > 0 else "−") + (sig(abs(x) * 1e6, 3) + " μC" if 1e-7 <= abs(x) < 1e-2 else sig(abs(x) * 1e9, 3) + " nC" if abs(x) < 1e-7 else sig(abs(x), 3) + " C")
    r = dict(type="charges", q=[dict(v=v[0], label=lab(v[0]), n=1), dict(v=v[1], label=lab(v[1]), n=2)], d=f"{sig4(d)} {unit}", dist=d, force="repel" if v[0] * v[1] > 0 else "attract", marks=[mk("q", "1", 1), mk("q", "2", 2)], caption="Like charges push each other apart" if v[0] * v[1] > 0 else "Opposite charges pull each other together", result=[])
    m = d * {"cm": 1e-2, "mm": 1e-3, "km": 1e3}.get(unit, 1); k = 8.99e9 if re.search(r"8\.99", stem) else 9e9
    if re.search(r"mid-?way|mid-?point|halfway", stem, re.I) and re.search(r"field", stem, re.I) and "potential" not in stem.lower():
        E = k * (v[0] - v[1]) / (m / 2) ** 2; r.update(mid=True, caption=f"At the midpoint the two fields {'add up' if v[0] * v[1] < 0 else 'point against each other'}: E = {sig(abs(E))} N/C" + ("" if not E else f", towards q{'₂' if E > 0 else '₁'}"), result=[abs(E)]); return r
    if re.search(r"\bforces?\b", stem, re.I) and not re.search(r"field|zero|equilibrium|moved|doubled|halved|new force|medium|oil|touch|contact", stem, re.I): F = k * abs(v[0] * v[1]) / m ** 2; r.update(caption=f"They {'repel' if v[0] * v[1] > 0 else 'attract'} each other with F = k·q₁·q₂ ÷ r² = {sig(F)} N", result=[F])
    if re.search(r"(?:field|intensity|force)[^.?]{0,60}(?:zero|null|vanish)|(?:null|neutral) point|equilibrium|(?:zero|no)[^.?]{0,20}(?:field|force)", stem, re.I) and "potential" not in stem.lower():
        a, b = abs(v[0]), abs(v[1])
        if v[0] * v[1] > 0: x = d / (1 + math.sqrt(b / a))
        elif abs(a - b) < 1e-15: return r
        else: x = -d / (math.sqrt(b / a) - 1) if a < b else d + d / (math.sqrt(a / b) - 1)
        near = 1 if abs(x) < abs(d - x) else 2; y = abs(x) if near == 1 else abs(d - x)
        if abs(x) > 6 * d: return r
        r.update(null=x, nulltext=f"{sig4(y)} {unit} from q{'₁₂'[near - 1]}", caption=f"The two fields cancel {sig4(y)} {unit} from q{'₁₂'[near - 1]}, {'between the charges' if 0 < x < d else 'outside, on the side of the smaller charge'}", result=[abs(x), abs(d - x)])
    return r


def mk(base, sub, n): return dict(base=base, sub=sub, n=n)


DIRS = {r"vertically (?:up\w*)|(?<!page )upwards?|vertical(?:ly)? up\w*": "up", r"vertically down\w*|(?<!page )downwards?": "down", r"(?:in)?to the (?:page|paper|plane of the (?:page|paper))|inwards?": "in", r"out of the (?:page|paper|plane of the (?:page|paper))|outwards?": "out", r"north(?:wards?)?": "N", r"south(?:wards?)?": "S", r"east(?:wards?)?": "E", r"west(?:wards?)?": "W", r"(?:to(?:wards?)? the )?right": "R", r"(?:to(?:wards?)? the )?left": "L"}
DIR = "|".join(f"(?:{k})" for k in DIRS)
VEC = dict(N=(0, 1, 0), S=(0, -1, 0), E=(1, 0, 0), W=(-1, 0, 0), R=(1, 0, 0), L=(-1, 0, 0)); VEC["in"], VEC["out"] = (0, 0, -1), (0, 0, 1)
NAME = {(0, 1, 0): ("north", "up the page"), (0, -1, 0): ("south", "down the page"), (1, 0, 0): ("east", "right"), (-1, 0, 0): ("west", "left"), (0, 0, 1): ("up", "out of the page"), (0, 0, -1): ("down", "into the page")}
def which(w): return next(v for k, v in DIRS.items() if re.fullmatch(k, w, re.I))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def rule(t, stem):
    """Right-hand rule: directions in words -> the exact cross product."""
    if not re.search(r"magnetic|\bfield\b", stem, re.I) or re.search(r"torque|loop|coil|solenoid|induced|angle of|electric field|two wires|parallel wires|deflected|circular path to", stem, re.I): return None
    s = re.sub(r"[Ww]hat is the direction.*|[Ff]ind the direction.*|[Dd]etermine the direction.*|[Tt]he direction of the (?:magnetic )?force.*", "", stem); compass = re.search(r"\b(?:north|south|east|west)", s, re.I); page = re.search(r"\bpage|\bpaper", s, re.I)
    def vec(w):
        k = which(w)
        if k in ("up", "down"): z = (0, 1, 0) if page and not compass else (0, 0, 1); return z if k == "up" else tuple(-c for c in z)
        return VEC[k]
    at = re.search(rf"(?:point|located|lies|placed)[^.]{{0,30}}?\b(north|south|east|west|right|left)(?: of| side)", s, re.I)
    I = re.search(rf"current[^.]{{0,40}}?\b({DIR})", s, re.I)
    if at and I and re.search(r"\bwire\b", s, re.I) and re.search(r"field", stem, re.I):
        i, r = vec(I.group(1)), vec(at.group(1))
        if any(cross(i, r)): b = cross(i, r); return _rule(i, r, b, ("I", "to P", "B"), compass, "Point your right thumb along the current: the curled fingers show the field B at P.", page)
        return None
    B = re.search(rf"field(?:(?!mov|charge|electron|proton|current|force)[^.]){{0,45}}?\b({DIR})", s, re.I); V = re.search(rf"(?:mov\w+|travel\w*|velocity|enter\w*|project\w*|fired|shot|current|directed|flow\w*)(?:(?!field)[^.]){{0,40}}?\b({DIR})", s, re.I)
    if not B or not V or len({w.lower() for w in re.findall(DIR, s, re.I)}) > 2: return None
    v, b = vec(V.group(1)), vec(B.group(1)); f = cross(v, b); wire = re.search(r"\bwire|conductor|current", s, re.I) and not re.search(r"electron|proton|charge|particle", s, re.I)
    if not any(f): return None
    neg = bool(re.search(r"electron|negative(?:ly)?(?: charged?| charge)", s, re.I)); f = tuple(-c for c in f) if neg else f
    return _rule(v, b, f, ("I" if wire else "v", "B", "F"), compass, ("Right hand: fingers along " + ("I" if wire else "v") + ", curl towards B, thumb gives F" + (". The charge is negative, so F is reversed." if neg else ".")), page)


def _rule(a, b, c, names, compass, cap, page=False):
    j = 0 if compass else 1; say = lambda d: NAME[d][1 if page and d[2] else j]; return dict(type="rule", v=[dict(name=n, d=d, say=say(d), n=k) for k, (n, d) in enumerate(zip(names, (a, b, c)), 1)], compass=bool(compass), marks=[mk(n, "", k) for k, n in enumerate(names, 1) if len(n) == 1], caption=cap, say=NAME[c][j], result=[])


def circuit(t, stem):
    if re.search(r"impedance|reactance|\bRLC\b|\bLCR\b|\bR[LC]\b|\bX_?\s?[CL]\b|phasor|galvanometer|ammeter|voltmeter|shunt|bridge|switch|\bac\b|alternating|inducti|coil|solenoid|wire|dielectric|disconnect|reconnect|then|unknown|third|each other|bulb|branch|figure|shown|diagram|graph|combin\w+ of|first|removed|shape|ring|cube", stem, re.I): return None
    stem = re.sub(rf"\b[Tt]he\s+(?:same\s+)?{N}\s*-?\s*(?:uF|Ω|ohms?)[\s-]*(?:capacitor|resistor|resistance|one)\b", "that part", stem)      # "the 2-µF capacitor" is one we already have
    ser, par = re.search(r"\bseries\b", stem, re.I), re.search(r"\bparallel\b(?!-| plate)", stem, re.I); R = [num(x) for x in re.findall(N + r"\s*-?\s*(?:Ω|ohms?\b)", stem)]; V = {num(x) for x in re.findall(N + r"\s*-?\s*V\b", stem)}; C = [num(x) for x in re.findall(N + r"\s*-?\s*uF\b", stem)]
    m = re.search(rf"\b(two|three|four|five|2|3|4|5)\s+(?:identical |equal |similar )?(?:\w+ )?(?:resistors?|resistances|capacitors?)?,?\s*(?:each )?(?:of |with )?(?:resistance |capacitance )?{N}\s*(?:Ω|uF)\s*(?:each|resistors|capacitors|are)?", stem, re.I); n = WORD.get(m.group(1).lower(), 0) or int(m.group(1) if m.group(1).isdigit() else 0) if m else 0
    e = re.search(rf"(?:emf|e\.m\.f\.?|electromotive force)[^.]{{0,22}}?{N}\s*V", stem, re.I); r = re.search(rf"internal resistance[^.\d]{{0,14}}{N}\s*Ω", stem, re.I)
    if e and r and not ser and not par and len(R) == 2 and len(V) == 1:
        E, ri = num(e.group(1)), num(r.group(1)); ext = [x for x in R if x != ri] or [ri]; I = E / (ri + ext[0]); return dict(type="circuit", kind="R", mode="cell", parts=[dict(label=f"R = {sig4(ext[0])} Ω", n=1)], source=f"{sig4(E)} V", r=f"r = {sig4(ri)} Ω", marks=[mk("R", "", 1), mk("r", "", 2), mk("I", "", 3)], caption=f"I = {sig4(E)} ÷ ({sig4(ext[0])} + {sig4(ri)}) = {sig(I)} A, terminal voltage = {sig(E - I * ri)} V", result=[I, E - I * ri])
    if bool(ser) == bool(par) or r: return None
    vals, u, kind = (R, "Ω", "R") if len(R) and not C else (C, "μF", "C") if len(C) and not R else ([], "", "")
    if n and len(set(vals)) == 1: vals = [vals[0]] * n
    elif n and n != len(vals): return None
    if not 2 <= len(vals) <= 4 or min(vals) <= 0 or len(V) > 1 or re.search(r"\bpower\b.{0,30}ratio|n resistors|equivalent[^.?]{0,40}(?:is|of|=)\s*\d", stem, re.I): return None
    v = V.pop() if V else None; add = (ser is not None) == (kind == "R"); T = sum(vals) if add else 1 / sum(1 / x for x in vals); parts, res, sub = [], [T], "₁₂₃₄"
    for k, x in enumerate(vals):
        p = dict(label=f"{kind}{sub[k]} = {sig4(x)} {u}", n=k + 1)
        if v:
            if kind == "R": p["flow"] = f"{sig(v / x)} A" if par else f"{sig(v * x / T)} V"; res.append(v / x if par else v * x / T)
            else: p["flow"] = f"{sig(v * x)} μC" if par else f"{sig(v * T / x)} V"; res.append(v * x if par else v * T / x)
        parts.append(p)
    tot = f"Together: {kind} = {sig(T, 4)} {u}"
    if v: tot += f", I = {sig(v / T)} A" if kind == "R" else f", Q = {sig(v * T)} μC"; res.append(v / T if kind == "R" else v * T)
    return dict(type="circuit", kind=kind, mode="series" if ser else "parallel", parts=parts, source=f"{sig4(v)} V" if v else "", marks=[mk(kind, str(k + 1), k + 1) for k in range(len(vals))], caption=tot, result=res)


def mixed(t, stem):
    """Parts in series and parts in parallel in one circuit."""
    r = network.solve(stem, split_options(t)[1])
    if not r: return None
    def tree(x): return dict(k=x[0], c=[tree(y) for y in x[1]]) if isinstance(x, tuple) else dict(n=x.n, label=("r = " if x.name == "r" else "") + r["val"](x.value), flow=f"{r['flow'](x.flow)}, {network.show(x.volts)} V" if r["volts"] else "")
    def size(x):
        if "c" not in x: return 1, 1
        a = [size(y) for y in x["c"]]; return (sum(w for w, _ in a), max(h for _, h in a)) if x["k"] == "s" else (max(w for w, _ in a) + .4, sum(h for _, h in a))
    top = tree(r["tree"]); w, h = size(top); joins = "; ".join(f"{a} in {j}: {b}" for a, j, b in r["joins"]); V = r["volts"]
    if V: joins += ". " + (f"I = {network.show(V)} V ÷ {r['val'](r['total'])} = {r['flow'](r['whole'])}" if r["kind"] == "R" else f"Q = {r['val'](r['total'])} × {network.show(V)} V = {r['flow'](r['whole'])}")
    if w > 5.4 or h > 4: return None
    joins = re.sub(r"(?<=\d) (?=[kµnp]?(?:Ω|F|V|A|C)\b|mA|µA|[kµnp]?Ω)|(?<=÷) |(?<=×) ", "\u00a0", joins)
    return dict(type="network", kind=r["kind"], tree=top, source=f"{network.show(V)} V" if V else "", marks=[mk(p.name[0], p.name[1:], p.n) for p in r["parts"]], caption=joins, words=network.words(r), result=[r["total"] / (1e-6 if r["kind"] == "C" else 1)] + [a[1] for a in r["asked"]])


def orbit(t, stem):
    if not re.search(r"satellite|orbit|planet", stem, re.I) or re.search(r"electron|atom|nucle|bohr|charge|\bions?\b|cyclotron|magnetic|proton|escape|weightless", stem, re.I): return None
    if re.search(r"ellip|perihelion|aphelion|perigee|apogee|semi-?major|eccentric|closest approach|nearest", stem, re.I): return dict(type="orbit", ellipse=True, rings=[], marks=[mk("v", "", 3), mk("F", "", 2)], caption="On an ellipse the body is fastest at the nearest point and slowest at the farthest one")
    R = [float(x or 1) for x in re.findall(r"(?<![\d.])(\d+(?:\.\d+)?)?\s?R(?:_?[eE])?\b(?!\s*=)", stem)]; R = [x for x in dict.fromkeys(R) if x >= 1.5]
    if len(R) == 2 and re.search(r"radi|distance", stem, re.I) and not re.search(r"height|altitude|above", stem, re.I) and max(R) / min(R) <= 9:
        k = (max(R) / min(R)) ** 1.5; return dict(type="orbit", rings=[dict(r=x, label=f"{sig4(x)}R", n=i + 1) for i, x in enumerate(sorted(R))], caption=f"Kepler: T² grows with r³, so the outer orbit takes ({sig4(max(R) / min(R))})^(3/2) = {sig4(k)} times as long", result=[k])
    h = re.search(rf"(?:height|altitude)(?: of)?\s*{N}\s*(km|m)\b|{N}\s*(km|m) above", stem)
    if h and re.search(r"earth", stem, re.I): x = num(h.group(1) or h.group(3)); u = h.group(2) or h.group(4); km = x / 1000 if u == "m" else x; return dict(type="orbit", rings=[dict(r=(6371 + km) / 6371, label=f"h = {sig(km, 4)} km", n=1)], h=True, marks=[mk("h", "", 1), mk("r", "", 1)], caption=f"Measure r from Earth’s centre: r = R + h = 6371 + {sig(km, 4)} = {sig(6371 + km, 5)} km", result=[]) if 100 <= km <= 60000 else None
    return dict(type="orbit", rings=[dict(r=2, label="r", n=1)], generic=True, marks=[mk("r", "", 1), mk("v", "", 3), mk("F", "", 2)], caption="Gravity F points to the centre and bends the path; the speed v is along the orbit") if re.search(r"orbit", stem, re.I) and re.search(r"speed|velocity|period|radius", stem, re.I) else None


def decay(t, stem):
    h = re.search(rf"half-?\s?life[^.\d]{{0,45}}?{N}\s*(seconds?|s|minutes?|min|hours?|h|days?|years?|yr|ms)\b", stem, re.I)
    if h and not re.search(r"second[- ]order|zero[- ]order|two half|different|first half-life|termolecular|\][ ^]?\^?[23]\b|k\[|other product|activity|\bBq\b|\bCi\b|biological", stem, re.I):
        T, u = num(h.group(1)), h.group(2); after = re.search(rf"after {N}\s*{re.escape(u.rstrip('s'))}s?\b", stem, re.I); tt = num(after.group(1)) if after else None
        if not 0 < T or tt and (tt / T > 8 or tt <= 0): return None
        end = max(4, (tt or 0) / T + .6); f = .5 ** (tt / T) if tt else None
        return dict(type="plot", curves=[dict(name="amount left", pts=[[round(T * i / 40, 6), 100 * .5 ** (i / 40)] for i in range(int(end * 40) + 1)], n=1)], x=[0, T * end], y=[0, 108], drops=[dict(x=T * k, y=100 * .5 ** k, label=f"{sig4(100 * .5 ** k, 4)}%") for k in range(1, 4)], marks=[dict(x=tt, y=100 * f, label=f"{sig(100 * f)}%", big=1)] if tt else [], xlab=f"time ({u})", ylab="% left", caption=f"Every {sig4(T)} {u} the amount halves" + (f"; after {sig4(tt)} {u} ({sig4(tt / T)} half-lives) {sig(100 * f)}% is left" if tt else ""), result=[f, 100 * f, 1 - f] if tt else [])
    r, c = re.search(rf"{N}\s*(k|M)?\s*(?:Ω|ohm)", stem), re.search(rf"{N}\s*(u|m|n|p)?F\b", stem)
    if r and c and re.search(r"time constant|charg", stem, re.I) and not re.search(r"induct|\bmH\b|sinusoid|alternating|\bAC\b|\bHz\b|frequency|impedance|reactance", stem, re.I) and re.search(r"\bRC\b|series|through|resistor", stem, re.I) and len(re.findall(r"Ω|ohm", stem)) == 1 and len(re.findall(r"[um n p]F\b", stem)) == 1:
        tau = num(r.group(1)) * {"k": 1e3, "M": 1e6}.get(r.group(2), 1) * num(c.group(1)) * PRE[c.group(2) or ""]; dis = re.search(r"discharg", stem, re.I); k, u = (1e3, "ms") if tau < .1 else (1, "s")
        if not 1e-7 < tau < 1e5: return None
        if tau < 1e-4: k, u = 1e6, "μs"
        T = tau * k; g = (lambda z: 100 * math.exp(-z)) if dis else (lambda z: 100 * (1 - math.exp(-z)))
        return dict(type="plot", curves=[dict(name="charge on C", pts=[[T * i / 40, g(i / 40)] for i in range(201)], n=1)], x=[0, 5 * T], y=[0, 108], drops=[dict(x=T, y=g(1), label=f"{g(1):.0f}% at t = τ")], marks=[], xlab=f"time ({u})", ylab="% of Q", caption=f"Time constant τ = RC = {sig(T)} {u}. After 5τ it is practically {'empty' if dis else 'full'}.", result=[tau, T])
    return None


# ------------------------------------------------------------------ mechanics
def g_of(stem): m = re.search(r"\bg\s*=\s*(9\.8\d?|10|32)\b", stem); return float(m.group(1)) if m else 9.8


def block(t, stem):
    if re.search(r"\broll|sphere|cylinder|hoop|marble|\bball\b|pulley|connected|hang|two (?:blocks|bodies|masses)|ladder|spring|circular|curve|collid|loop|pendulum|rope over|minutes?|power|kW|\bhp\b", stem, re.I): return None
    inc = re.search(r"\binclined (?:\w+ ){0,2}(?:plane|surface|road|board)|(?:plane|surface|road|board|track|hill)\s+(?:(?:is|that is|which is) )?(?:\w+ )?inclined|\bincline\b(?! (?:to|at))|\bramp\b|\bslope\b|\bchute\b|(?:plane|surface|road)[^.]{0,20}(?:making|makes) an angle", stem, re.I); ang = re.findall(r"(\d+(?:\.\d+)?)\s*(?:°|degrees?|deg\b)", stem)
    m = re.search(rf"{N}\s*[-–]?\s*kg\b(?!\s*[.*]?\s*wt|f|\s*[.*]?\s*m(?:\b|[/^]))", stem); w = re.search(rf"{N}\s*(kg[ .*]*wt|kgf|N|newtons?)\b", stem); mu = re.search(rf"(?:coefficient of [^.]{{0,40}}?friction[^.\d]{{0,20}}|(?<![A-Za-z])u ?_?\{{?[ksKSₖₛ]?\}}?\s*=\s*){N}", stem); weight = re.search(rf"(?:weigh(?:s|ing|t)(?: of| is)?|weight =)\s*{N}\s*(kg[ .*]*wt|kgf|N|newtons?)\b|{N}\s*-\s*(N|kgf)\s+(?:sled|block|box|crate|body|object|child|car|weight)", stem, re.I); wg = [x for x in weight.groups() if x] if weight else None
    if len(re.findall(r"\d\s*[-–]?\s*kg\b(?!\s*[.*]?\s*wt|f)", stem)) > 1 or not re.search(r"\b(?:block|body|box|crate|object|mass|weight|particle|car|sled|child|brick)\b", stem, re.I): return None
    g = g_of(stem); W, u = (num(wg[0]), "N" if wg[1][0] in "Nn" else "kg·wt") if wg else (num(m.group(1)) * g, "N") if m else (None, "")
    smooth = re.search(r"smooth|frictionless|no friction|without friction", stem, re.I); f = num(mu.group(1)) if mu else None
    if f is not None and not 0 < f < 1.8: f = None
    if inc:
        if len(set(ang)) != 1 or not 3 <= float(ang[0]) <= 75 or re.search(r"horizontal(?:ly)? (?:force|push)|force[^.]{0,30}horizontal|angle[^.]{0,30}with the (?:incline|plane)", stem, re.I): return None
        th = float(ang[0]); up = re.search(r"(?:mov\w+|push\w*|pull\w*|project\w*|slid\w+|drag\w*|about to move|motion|velocity)[^.]{0,30}\bup\b|up (?:the|a) (?:\w+ )?(?:incline|plane|slope|ramp)", stem, re.I); down = re.search(r"slid\w*(?: freely)? down|(?:mov\w+|acceler\w+)[^.]{0,25}\bdown\b|released|slides\b|at rest|verge of sliding|just (?:begins|starts)|on the point of", stem, re.I)
        if up and down: up = down = None
        F = [dict(k="W", label=f"W = {sig(W)} {u}" if W else "W = mg", n=2), dict(k="N", label=f"N = W cos {sig4(th)}°" + (f" = {sig(W * math.cos(math.radians(th)))} {u}" if W else ""), n=1), dict(k="along", label=f"W sin {sig4(th)}°" + (f" = {sig(W * math.sin(math.radians(th)))} {u}" if W else ""), n=4)]
        if not smooth and (up or down): F.append(dict(k="f", up=bool(down), label="f" + (f" = μN = {sig(f * W * math.cos(math.radians(th)))} {u}" if f and W and re.search(r"kinetic|slid|limiting|moving|about to|verge", stem, re.I) else " (friction)"), n=3))
        s, c = math.sin(math.radians(th)), math.cos(math.radians(th)); say = ""
        if not re.search(r"(?<!friction )(?<!frictional )(?<!normal )\bforces?\b(?! of (?:kinetic |static )?friction)|\b(?:push|pull|drag|tow|tied|rope|string|held|project|thrown)", stem, re.I) and (f or smooth):          # nothing acts but weight, N and friction
            if re.search(r"\b(?:rests?|resting|at rest|stationary|equilibrium)\b", stem, re.I) and not re.search(r"slid|released|from rest|accelerat", stem, re.I) and f and W: say = f"tan {sig4(th)}° = {sig(s / c)} is below μ = {sig(f)}, so it stays at rest and f = W sin {sig4(th)}° = {sig(W * s)} {u}" if s / c <= f else f"tan {sig4(th)}° = {sig(s / c)} is above μ = {sig(f)}, so it slides"
            elif re.search(r"slid\w*|accelerat|released", stem, re.I) and down and (f or 0) < s / c: say = f"acceleration down the slope = g(sin {sig4(th)}° − {sig(f)} cos {sig4(th)}°) = {sig(g * (s - f * c))} m/s²" if f else f"acceleration down the slope without friction = g sin {sig4(th)}° = {sig(g * s)} m/s²"
        return dict(type="incline", say=say, angle=th, forces=F, smooth=bool(smooth), marks=[mk("N", "", 1), mk("W", "", 2), mk("f", "", 3), mk("f", "k", 3), mk("f", "s", 3)], caption="Split the weight: W sin θ pulls along the slope, W cos θ presses into it" + ("" if smooth or not (up or down) else ". Friction acts against the motion."), result=[W * s, W * c] + ([f * W * c, g * (s - f * c), g * (s + f * c)] if f else [g * s]) if W else ([g * (s - f * c)] if f else [g * s]))
    if not re.search(r"horizontal (?:rough |smooth |frictionless |level )?(?:plane|surface|floor|table|ground|road)|(?:level|rough|smooth) (?:horizontal )?(?:floor|surface|table|ground|plane)", stem, re.I) or W is None: return None
    P = [x for x in re.findall(rf"{N}\s*(?:-\s*)?(kg[ .*]*wt|kgf|N|newtons?)\b", stem) if not (weight and num(x[0]) == W)]; P = [num(a) for a, b in P if (b[0] in "Nn") == (u == "N")]
    a = float(ang[0]) if len(set(ang)) == 1 else 0; below = re.search(r"below the horizontal|downward", stem, re.I)
    if len(P) != 1 or len(set(ang)) > 1 or (not ang and not re.search(r"horizontal(?:ly)?\s+(?:force|push|pull)|force[^.]{0,30}horizontal|horizontal [\d.]+ ?N|(?:push|pull)\w* horizontally", stem, re.I)): return None
    p = P[0]; n = W + (1 if below else -1) * p * math.sin(math.radians(a)); px = p * math.cos(math.radians(a)); say = f"horizontal part of P = {sig(px)} {u}" if a else ""
    if abs(n) < 1e-6 * W and not smooth: return dict(type="flat", smooth=False, forces=[dict(k="W", label=f"W = {sig(W)} {u}", v=W, n=2), dict(k="P", label=f"P = {sig(p)} {u}", v=p, ang=a, n=4)], marks=[mk("W", "", 2), mk("P", "", 4), mk("F", "", 4)], say=f"N = W − P sin {sig4(a)}° = 0, so the floor does not press on the body and the friction is 0",
                                                    caption=f"P sin {sig4(a)}° already carries the whole weight: N = 0, so there is no friction", result=[0.0])
    if n <= 0: return None
    if not smooth and not re.search(rf"friction(?:al)?(?: force)?[^.\d]{{0,12}}{N}\s*(?:N|kg)", stem, re.I) and not re.search(r"\bslid(?:es|ing)\b|skid|accelerat|kinetic|\bmoving\b|\bspeed\b|velocity", stem, re.I):
        if f: more = f"that is below the limit μN = {sig(f * n)} {u}, so the body stays at rest and f = {sig(px)} {u}" if px < f * n * .999 else f"that is above the limit μN = {sig(f * n)} {u}, so the body slides" + (f" and f = μₖN = {sig(num(k[0]) * n)} {u}" if len(k := re.findall(rf"(?<![A-Za-z])u ?_?\{{?[kKₖ]\}}?\s*=\s*{N}|kinetic friction[^.\d]{{0,20}}{N}", stem)) == 1 and (k := [x for x in k[0] if x]) and num(k[0]) <= f else "") if px > f * n * 1.001 else f"that equals the limit μN, so the body is about to slide and f = {sig(px)} {u}"
        elif re.search(r"limiting|about to (?:move|slide)|on the (?:point|verge) of", stem, re.I): more = f"the body is about to move, so f = {sig(px)} {u}; resultant of N and f = √(N² + f²) = {sig4(math.hypot(n, px))} {u}"
        elif re.search(r"\bat rest\b|\brests\b|equilibrium|does not move|doesn.t move", stem, re.I): more = f"the body stays at rest, so f = {sig(px)} {u}"
        else: more = ""
        say = "; ".join(x for x in (say or (f"the push is {sig(px)} {u}" if f else ""), more) if x)
    F = [dict(k="W", label=f"W = {sig(W)} {u}", v=W, n=2), dict(k="N", label=f"N = {sig(n)} {u}", v=n, n=1), dict(k="P", label=f"P = {sig(p)} {u}", v=p, ang=(-a if below else a), n=4)]
    if not smooth: F.append(dict(k="f", label="f" + (f", at most μN = {sig(f * n)} {u}" if f else " (friction)"), v=min(f * n, px) if f else px * .7, n=3))
    return dict(type="flat", say=say, forces=F, smooth=bool(smooth), marks=[mk("N", "", 1), mk("W", "", 2), mk("f", "", 3), mk("P", "", 4), mk("F", "", 4)], caption="Vertical forces balance: N = W" + ("" if not a else (" + " if below else " − ") + f"P sin {sig4(a)}°"), result=[n] + ([f * n] if f else []))


VX = re.compile(r"([+-]?\s*\d*(?:\.\d+)?)\s*\*?\s*(?:\u0302)?([ijk])\u0302?(?![a-z])")
def vectors(t, stem):
    s = stem.replace("î", "i").replace("ĵ", "j").replace("\u20d7", ""); runs = re.finditer(r"(?<![a-zA-Z])((?:\(?\s*[+-]?\s*\d*(?:\.\d+)?\s*[ijk]\u0302?\s*\)?\s*){2,3})(?![a-z])", s); out = []
    for m in runs:
        c = dict(i=0, j=0, k=0); seen = []
        for a, b in VX.findall(m.group(1)): a = a.replace(" ", ""); c[b] += float({"": 1, "+": 1, "-": -1}.get(a, a)); seen.append(b)
        if len(seen) != len(set(seen)): return None
        if len(seen) < 2 or not re.search(r"[ijk]\u0302?\s*\)?\s*[+-]", m.group(1)): continue
        nm = re.search(r"([A-Za-z])\s*=\s*\(?\s*$", s[:m.start() + len(m.group(1)) - len(m.group(1).lstrip())]); out.append((nm.group(1) if nm else "AB"[len(out)] if len(out) < 2 else "", (c["i"], c["j"], c["k"])))
    if len(out) != 2 or len({o[0] for o in out}) < 2 or re.search(r"\br\s?1|perpendicular if|value of [a-z]|parallel if", s): return None
    a, b = out[0][1], out[1][1]; la, lb = math.hypot(*a), math.hypot(*b)
    if not la or not lb or max(la, lb) / min(la, lb) > 12: return None
    d = sum(x * y for x, y in zip(a, b)); an = math.degrees(math.acos(max(-1, min(1, d / la / lb)))); three = bool(a[2] or b[2]); c = cross(a, b)
    return dict(type="vectors", three=three, v=[dict(name=out[0][0], d=a, n=1), dict(name=out[1][0], d=b, n=2)], marks=[mk(out[0][0], "", 1), mk(out[1][0], "", 2)], angle=f"{sig(an)}°", caption=f"{out[0][0]} · {out[1][0]} = {nice(d)}, so the angle between them is {sig(an)}°" + (" (perpendicular)" if abs(d) < 1e-9 else ""), result=[d, an, *c, math.hypot(*c), la, lb])


# ------------------------------------------------------------------ chemistry
STRONG = {"HCl": 1, "HNO3": 1, "HBr": 1, "HI": 1, "HClO4": 1, "NaOH": -1, "KOH": -1, "LiOH": -1, "Ca(OH)2": -2, "Ba(OH)2": -2, "Sr(OH)2": -2}
IONS = {"NaCl": 2, "KCl": 2, "KI": 2, "KBr": 2, "NaBr": 2, "NaNO3": 2, "KNO3": 2, "NaOH": 2, "HCl": 2, "LiCl": 2, "MgSO4": 2, "CuSO4": 2, "CaCl2": 3, "MgCl2": 3, "BaCl2": 3, "Na2SO4": 3, "K2SO4": 3, "Na2CO3": 3, "K2CO3": 3, "Ca(NO3)2": 3, "Mg(NO3)2": 3, "Ba(NO3)2": 3, "(NH4)2SO4": 3, "AlCl3": 4, "FeCl3": 4, "Na3PO4": 4, "K3PO4": 4, "Al(NO3)3": 4, "Al2(SO4)3": 5,
        "glucose": 1, "sucrose": 1, "fructose": 1, "urea": 1, "C6H12O6": 1, "C12H22O11": 1, "ethanol": 1, "sugar": 1, "glycerol": 1, "ethylene glycol": 1, "CH3OH": 1, "potassium iodide": 2, "sodium chloride": 2, "calcium chloride": 3, "potassium chloride": 2, "magnesium chloride": 3, "sodium sulfate": 3, "potassium sulfate": 3, "aluminum chloride": 4}


def ph(t, stem):
    if not re.search(r"\bpH\b|\bpOH\b", stem) or re.search(r"titrat|\badd|mix|buffer|NaA|dilut|salt|changes?|indicator|graph|same pH|how many more|times (?:more|as|greater)", stem, re.I) or len(set(re.findall(r"\bpH\s*(?:=|is|of)\s*(\d+(?:\.\d+)?)", stem))) > 1: return None
    v = None; h = re.search(rf"\[\s*H(?:3O)?\^?\+?\s*\]\s*(?:=|is|of)\s*{N}", stem); oh = re.search(rf"\[\s*OH\^?-?\s*\]\s*(?:=|is|of)\s*{N}", stem); names = "|".join(re.escape(k) for k in STRONG); c = re.findall(rf"{N}\s*(?:M|mol/L|mol/l|molar)\b\s*(?:solution of |aqueous )?({names})\b", stem); d = re.search(rf"\bpH\s*(?:=|is|of)\s*{N}(?!\d|\.\d|\s*(?:M|mol|molar|mL|g)\b|\s*%)", stem) or re.search(rf"\bpH of [^.;?=]*(?:\d\.\d+[^.;?=]*)?\b(?:is|=)\s*{N}(?!\d|\.\d|\s*(?:M|mol|molar|mL|g)\b|\s*%)", stem)
    ka = re.search(rf"K\s?_?a\s*(?:\(?\w*\)?\s*)?(?:=|is|of)\s*{N}", stem); C = re.findall(rf"{N}\s*(?:M|mol/L|molar)\b", stem); cap = ""
    if h and not oh: x = num(h.group(1)); v = -math.log10(x) if x > 0 else None; cap = f"pH = −log {sig(x)} = {v:.2f}" if v else ""
    elif oh and not h: x = num(oh.group(1)); v = 14 + math.log10(x) if x > 0 else None; cap = f"pOH = {14 - v:.2f}, so pH = 14 − {14 - v:.2f} = {v:.2f}" if v else ""
    elif len(c) == 1 and len(C) == 1 and not ka: x, n = num(c[0][0]), STRONG[c[0][1]]; v = -math.log10(x) if n > 0 else 14 + math.log10(x * -n); cap = f"{c[0][1]} is strong, so it splits completely: pH = {v:.2f}"
    elif ka and len(C) == 1 and re.search(r"acid", stem, re.I) and not re.search(r"K\s?_?b|Ka1|Ka2|percent|base", stem): K, x = num(ka.group(1)), num(C[0]); y = (-K + math.sqrt(K * K + 4 * K * x)) / 2; v = -math.log10(y); cap = f"Weak acid: only {sig(100 * y / x)}% splits, so pH = {v:.2f}"
    elif d and not h and not oh: v = num(d.group(1)); cap = f"[H⁺] = 10⁻ᵖᴴ = {sig(10 ** -v)} M"; return dict(type="ph", v=v, caption=cap, result=[10 ** -v, 14 - v, 10 ** (v - 14)]) if 0 <= v <= 14 else None
    if v is None or not -.5 <= v <= 14.5: return None
    return dict(type="ph", v=round(v, 2), caption=cap, result=[v, 14 - v])


def colligative(t, stem):
    if not re.search(r"boiling point|freezing point|vapou?r pressure|osmotic|melting point|conduct", stem, re.I) or not re.search(r"highest|lowest|greatest|largest|smallest|most|least|best", t, re.I): return None
    o = split_options(t)[1]; names = sorted(IONS, key=len, reverse=True); got = []
    if len(o) < 3: m = re.search(r"\((A:.+)\)", t); o = dict(re.findall(r"([A-E]):\s*([^,)]+)", m.group(1))) if m else {}
    for L, x in o.items():
        c = re.search(rf"{N}\s*(M|m|molal|molar|mol\w*)\b", plain(x)); f = next((k for k in names if re.search(rf"(?<![A-Za-z]){re.escape(k)}(?![a-z0-9])", plain(x), re.I if k.islower() else 0)), None)
        if not c or not f or "%" in x: return None
        got.append((L, num(c.group(1)), f"{sig4(num(c.group(1)))} {c.group(2)} " + re.sub(r"(?<=[A-Za-z)])\d+", lambda k: k.group(0).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")), f), IONS[f]))
    if len(got) < 3: return None
    v = [c * i for _, c, _, i in got]; k = v.index(max(v))
    if sorted(v)[-1] == sorted(v)[-2]: return None
    return dict(type="bars", items=[dict(label=f"{L}) {f}", sub=f"{sig4(c)} × {i}", v=round(c * i, 4), hi=j == k) for j, (L, c, f, i) in enumerate(got)], unit="particles (concentration × i)", caption="More dissolved particles: higher boiling point, lower freezing point, lower vapour pressure, higher osmotic pressure", result=[])


def profile(t, stem):
    ea = re.search(rf"(?:activation energy|E\s?_?a)\b[^.\d+-]{{0,40}}{N}\s*kJ", stem); dh = re.search(rf"(?:ΔH|enthalpy|energy change|heat of reaction|ΔE)[^.\d+-]{{0,40}}{N}\s*kJ", stem); cat = re.search(r"catalys", stem, re.I)
    if ea and dh and not re.search(r"letter|label|figure", stem, re.I):
        a, h = num(ea.group(1)), num(dh.group(1)); h = -abs(h) if re.search(r"exothermic", stem, re.I) else h
        if re.search(r"reverse", stem[:ea.start()], re.I) or a <= max(0, h): return None
        return dict(type="profile", ea=a, dh=h, cat=bool(cat), caption=f"Forward Ea = {sig4(a)} kJ, reverse Ea = {sig4(a)} {'+' if h < 0 else '−'} {sig4(abs(h))} = {sig4(a - h)} kJ. {'Exothermic: products lie lower.' if h < 0 else 'Endothermic: products lie higher.'}", result=[a - h])
    if cat and re.search(r"activation|energy|rate|speed|fast", stem, re.I) and not re.search(r"equilibrium|enzyme lock|haber|ammonia|letter|diagram|graph|label|curve|shown|figure", stem, re.I): return dict(type="profile", ea=60, dh=-25, cat=True, plain=True, caption="A catalyst opens a path with a lower activation energy. The start, the end and ΔH stay the same.")
    return None


def atoms(side):
    """Atoms of each element on one side of an equation."""
    tot = {}
    for k, f in re.findall(r"(\d*)\s*([A-Z][A-Za-z0-9()]*?)\s*\((?:g|s|l|aq)\)", side):
        stack = [{}]
        for el, n, br, bn in re.findall(r"([A-Z][a-z]?)(\d*)|([()])(\d*)", f):
            if br == "(": stack.append({})
            elif br == ")":
                if len(stack) < 2: return None
                g = stack.pop()
                for e, c in g.items(): stack[-1][e] = stack[-1].get(e, 0) + c * int(bn or 1)
            else: stack[-1][el] = stack[-1].get(el, 0) + int(n or 1)
        for e, c in stack[0].items(): tot[e] = tot.get(e, 0) + c * int(k or 1)
    return tot


def gas_balance(t, stem):
    if not re.search(r"pressure|volume|compress|expand", t, re.I): return None
    m = re.search(r"((?:\d*\s*[A-Z][A-Za-z0-9()]*\s*\((?:g|s|l|aq)\)\s*\+?\s*)+)(?:⇌|⇄|<->|<=>)\s*((?:\+?\s*\d*\s*[A-Z][A-Za-z0-9()]*\s*\((?:g|s|l|aq)\)\s*)+)", stem)
    if not m or len(re.findall("⇌|⇄|<->|<=>", stem)) != 1: return None
    side = lambda s: [(int(a or 1), b) for a, b, st in re.findall(r"(\d*)\s*([A-Z][A-Za-z0-9()]*?)\s*\((g|s|l|aq)\)", s) if st == "g"]; L, R = side(m.group(1)), side(m.group(2)); a, b = sum(x[0] for x in L), sum(x[0] for x in R)
    if not a + b or a > 12 or b > 12 or re.search(r"graph|figure", stem, re.I) or atoms(m.group(1)) != atoms(m.group(2)): return None
    pretty = lambda S: " + ".join((str(n) if n > 1 else "") + re.sub(r"(?<=[A-Za-z)])(\d+)", lambda k: k.group(1).translate(str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")), f) for n, f in S) or "no gas"
    return dict(type="balance", left=dict(n=a, label=pretty(L)), right=dict(n=b, label=pretty(R)), caption=f"{a} mol of gas on the left, {b} on the right: " + ("pressure does not shift it" if a == b else f"higher pressure (smaller volume) shifts it to the {'right' if b < a else 'left'}, the side with less gas"), result=[])


# ------------------------------------------------------------------ biology
CODON = dict(zip((a + b + c for a in "UCAG" for b in "UCAG" for c in "UCAG"), "Phe Phe Leu Leu Ser Ser Ser Ser Tyr Tyr Stop Stop Cys Cys Stop Trp Leu Leu Leu Leu Pro Pro Pro Pro His His Gln Gln Arg Arg Arg Arg Ile Ile Ile Met Thr Thr Thr Thr Asn Asn Lys Lys Ser Ser Arg Arg Val Val Val Val Ala Ala Ala Ala Asp Asp Glu Glu Gly Gly Gly Gly".split()))


def punnett(t, stem):
    if re.search(r"cross-section|matrix", t, re.I): return None
    X = re.search(r"X\^?([A-Za-z])\s?X\^?([A-Za-z])\s*[x*]\s*X\^?([A-Za-z])\s?Y", t)
    if X and len({c.lower() for c in X.groups()}) == 1:
        a, b, c = X.groups(); up = lambda s: s.translate(str.maketrans("ABDEGHIJKLMNOPRTUVWabcdefghijklmnoprstuvwxyz", "ᴬᴮᴰᴱᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾᴿᵀᵁⱽᵂᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ"))
        cells = [[(m, f) for m in (a, b)] for f in (c, "Y")]; cls = [[1 if any(z.isupper() and z != "Y" for z in cell) else 2 for cell in row] for row in cells]
        rec = sum(x == 2 for r in cls for x in r); return dict(type="punnett", top=["X" + up(a), "X" + up(b)], side=["X" + up(c), "Y"], cells=[["X" + up(m) + ("X" + up(f) if f != "Y" else "Y") for m, f in row] for row in cells], cls=cls, legend=[[f"shows {a.upper()}", 4 - rec, 1], [f"shows {a.lower()}", rec, 2]], caption=f"Sons get their only X from the mother: {sum(x == 2 for x in cls[1])} of 2 sons show the recessive trait", result=[rec / 4])
    ok = lambda g: 2 <= len(g) <= 4 and len(g) % 2 == 0 and all(g[i].lower() == g[i + 1].lower() for i in range(0, len(g), 2)) and len({g[i].lower() for i in range(0, len(g), 2)}) == len(g) // 2
    found = {(a, b) for a, b in re.findall(r"(?<![A-Za-z])([A-Za-z]{2,4})\s*[x*X]\s*([A-Za-z]{2,4})(?![A-Za-z])", stem if re.search(r"(?<![A-Za-z])[A-Za-z]{2,4}\s*[x*]\s*[A-Za-z]{2,4}(?![A-Za-z])", stem) else "") if ok(a) and ok(b) and [c.lower() for c in a[::2]] == [c.lower() for c in b[::2]]}
    if len(found) != 1: return None
    a, b = found.pop(); gam = lambda g: [g[0], g[1]] if len(g) == 2 else [x + y for x in g[:2] for y in g[2:]]
    mix = lambda p, q: "".join("".join(sorted((x, y), key=lambda c: (c.islower(),))) for x, y in zip(p, q)); T, S = gam(a), gam(b); cells = [[mix(p, q) for p in T] for q in S]; inc = re.search(r"incomplete|codominan|pink|roan|intermediate", stem, re.I)
    if inc and len(a) == 2: kinds = [a[0].upper() * 2, a[0].upper() + a[0].lower(), a[0].lower() * 2]; key = lambda g: kinds.index(g); name = kinds
    else:
        L = [c.upper() for c in a[::2]]; key = lambda g: sum((0 if g[2 * i].isupper() else 1) << (len(L) - 1 - i) for i in range(len(L))); name = ["".join((c if not k >> (len(L) - 1 - i) & 1 else c.lower()) + ("_" if not k >> (len(L) - 1 - i) & 1 else c.lower()) for i, c in enumerate(L)) for k in range(2 ** len(L))]
    cls = [[key(c) + 1 for c in r] for r in cells]; cnt = [sum(x == k + 1 for r in cls for x in r) for k in range(len(name))]; tot = len(T) * len(S); rat = [c for c in cnt if c]; d = math.gcd(*rat)
    return dict(type="punnett", top=T, side=S, cells=cells, cls=cls, legend=[[n, c, k + 1] for k, (n, c) in enumerate(zip(name, cnt)) if c], caption=("Genotypes " if inc else "Phenotypes ") + " : ".join(f"{c // d} {n}" for n, c in zip(name, cnt) if c) + f" (out of {tot})", result=[c / tot for c in cnt])


def dna(t, stem):
    m = re.findall(r"(?<![A-Za-z])((?:[ACGTU][ -]?){8,})(?![A-Za-z])", stem); seqs = {re.sub(r"[^ACGTU]", "", x) for x in m}
    if len(seqs) != 1: return None
    s = seqs.pop()
    if re.search(r"\btRNA|transfer RNA|anticodon", stem) and re.search(r"[ACGTU]{3} [ACGTU]{3} ", " ".join(m) + " "): return None      # a table of anticodons, not a strand
    if len(s) > 24 or "T" in s and "U" in s or not ("T" in s or "U" in s): return None
    comp = lambda x, r: x.translate(str.maketrans("ACGTU", "UGCAA" if r else "TGCAA")); tr = lambda r: [CODON[r[i:i + 3]] for i in range(0, len(r) - 2, 3)]
    if "U" in s: rows = [("mRNA", s)] + ([("amino acids", tr(s))] if len(s) % 3 == 0 and not re.search(r"tRNA|anticodon", stem) else [])
    elif re.search(r"mRNA|transcri|amino|protein|codon", stem) and re.search(r"template|antisense|3'\s*(?:-\s*)?[ACGT]", stem, re.I) and not re.search(r"non-?template|coding strand", stem, re.I): r = comp(s, True); rows = [("DNA template", s), ("mRNA", r)] + ([("amino acids", tr(r))] if len(s) % 3 == 0 and re.search(r"amino|protein|translat", stem) else [])
    elif re.search(r"complement", stem, re.I) and not re.search(r"RNA", stem): rows = [("DNA strand", s), ("its partner", comp(s, False))]
    else: return None
    return dict(type="dna", rows=[dict(name=a, seq=list(b) if isinstance(b, str) else b, aa=not isinstance(b, str)) for a, b in rows], caption="A pairs with T (with U in RNA), G pairs with C" + (". Every 3 bases of mRNA are one codon." if any(not isinstance(b, str) for _, b in rows) else ""), result=[], text=rows[-1][1] if isinstance(rows[-1][1], str) else "-".join(rows[-1][1]))


SOIL = [("clay", [(0, 100), (45, 55), (45, 40), (20, 40), (0, 60)], (22, 58)), ("silty clay", [(0, 60), (20, 40), (0, 40)], (6.5, 46.5)), ("silty clay loam", [(0, 40), (20, 40), (20, 27), (0, 27)], (10, 33.5)), ("clay loam", [(20, 40), (45, 40), (45, 27), (20, 27)], (32.5, 33.5)),
        ("sandy clay", [(45, 55), (65, 35), (45, 35)], (51.5, 41)), ("sandy clay loam", [(45, 35), (65, 35), (80, 20), (52, 20), (45, 27)], (60, 27)), ("loam", [(45, 27), (52, 20), (52, 7), (43, 7), (23, 27)], (41, 18)), ("silt loam", [(0, 27), (23, 27), (50, 0), (20, 0), (8, 12), (0, 12)], (19, 15)),
        ("silt", [(0, 12), (8, 12), (20, 0), (0, 0)], (6, 5)), ("sandy loam", [(52, 20), (80, 20), (85, 15), (70, 0), (50, 0), (43, 7), (52, 7)], (65, 11)), ("loamy sand", [(70, 0), (85, 15), (90, 10), (85, 0)], (82.7, 6.6)), ("sand", [(85, 0), (90, 10), (100, 0)], (92.3, 3))]      # corners as (% sand, % clay)


def soil_class(sa, si, cl):
    """The twelve classes of the USDA soil-texture triangle by their written limits."""
    if si + 1.5 * cl < 15: return "sand"
    if si + 2 * cl < 30: return "loamy sand"
    if cl >= 40: return "sandy clay" if sa > 45 else "silty clay" if si >= 40 else "clay"
    if cl >= 35 and sa > 45: return "sandy clay"
    if cl >= 27: return "silty clay loam" if sa <= 20 else "clay loam" if sa <= 45 else "sandy clay loam"
    if cl >= 20 and si < 28: return "sandy clay loam"
    if si >= 50: return "silt" if si >= 80 and cl < 12 else "silt loam"
    return "loam" if cl >= 7 and si >= 28 and sa <= 52 else "sandy loam"


def soil_mix(s):
    """'30% clay, 60% silt, 10% sand' or 'clay 30%, sand 10%' -> (sand, silt, clay)."""
    q = [(a, b.lower()) for a, b in re.findall(r"(\d+(?:\.\d+)?) ?%|\b(sand|silt|clay)\b(?! ?loam)", s, re.I)]
    while q and q[-1][0] and q[0][0]: q.pop()                                  # a number left over at the end
    if len(q) not in (4, 6) or any(bool(a[0]) == bool(b[0]) for a, b in zip(q, q[1:])): return None
    d = {(b[1] or a[1]): float(a[0] or b[0]) for a, b in zip(q[::2], q[1::2])}
    if len(d) == 2: d[({"sand", "silt", "clay"} - set(d)).pop()] = 100 - sum(d.values())
    return (d["sand"], d["silt"], d["clay"]) if len(d) == 3 and min(d.values()) >= 0 and abs(sum(d.values()) - 100) <= 1 else None


def soiltri(t, stem):
    if not re.search(r"\bsoil|textur", stem, re.I) or not re.search(r"\b(?:sand|silt|clay|loam)", stem, re.I): return None
    pc = lambda v: f"{v:g}%"; m = soil_mix(stem); area = [[n, q, at] for n, q, at in SOIL]
    if m: c = soil_class(*m); return dict(type="soiltri", cls=c, at=m, area=area, rows=[["clay", pc(m[2])], ["silt", pc(m[1])], ["sand", pc(m[0])]], caption=f"{pc(m[2])} clay, {pc(m[1])} silt and {pc(m[0])} sand meet in the class {c}.")
    names = {re.sub(r"^silt clay", "silty clay", re.sub(r"^silty loam", "silt loam", x.lower())) for x in re.findall(r"\b(?:silty? clay loam|sandy clay loam|silty? loam|sandy loam|loamy sand|clay loam|silty clay|sandy clay|loam)\b", stem, re.I)}
    if len(names) != 1 or not re.search(r"triangle|ratio|percent|proportion|composition|how much|%", stem, re.I): return None
    c = names.pop(); q = next(q for n, q, _ in SOIL if n == c); lo = lambda f: (min(map(f, q)), max(map(f, q))); r = [["clay", lo(lambda v: v[1])], ["silt", lo(lambda v: 100 - v[0] - v[1])], ["sand", lo(lambda v: v[0])]]
    o = [(k, soil_mix(x)) for k, x in split_options(t)[1].items()]; hit = [(k, x) for k, x in o if x and soil_class(*x) == c]; one = hit[0] if len(hit) == 1 and sum(bool(x) for _, x in o) >= 3 else None
    return dict(type="soiltri", cls=c, at=one and one[1], area=area, rows=[[n, f"{a:g} to {b:g}%"] for n, (a, b) in r], caption=f"{c.capitalize()} lies between {r[2][1][0]:g} and {r[2][1][1]:g}% sand, with {r[0][1][0]:g} to {r[0][1][1]:g}% clay." + (f" Only option {one[0]} lies inside: {pc(one[1][0])} sand, {pc(one[1][1])} silt, {pc(one[1][2])} clay." if one else ""))


ORDER = [punnett, dna, venn, dice, letters, choose, pascal, charges, rule, vectors, mixed, circuit, decay, block, orbit, ph, colligative, profile, gas_balance, soiltri, plot]


def make(text, subject=None):
    t = plain(text)
    if len(t) < 12 or len(t) > 1500: return None
    stem = plain(split_options(text)[0]) or t
    for f in ORDER:
        r = f(t, stem)
        if r: r["by"] = f.__name__; return r
    r = ideas.find(t, stem, subject)
    if r: r["by"] = "idea"
    return r


def fact(p):
    """What the picture worked out, in words. It is exact, so the AI may rely on it."""
    if not p or p["type"] in ("idea", "profile") and not p.get("ea") or p.get("plain") or p.get("generic") or p.get("ellipse") or p.get("inverse"): return ""
    if p["type"] == "rule": a, b, c = p["v"]; return f"{a['name']} points {a['say']} and {b['name']} points {b['say']}, so by the right-hand rule {c['name']} points {c['say']}"
    if p["type"] in ("incline", "flat"): return "; ".join([f["label"] for f in p["forces"]] + ([p["say"]] if p.get("say") else []))
    if p["type"] == "venn": a, i, b, n = p["v"]; return f"only {p['A']}: {a}, both: {i}, only {p['B']}: {b}, neither: {n}"
    if p["type"] == "network": return p["words"]
    if p["type"] == "circuit": return "; ".join(x["label"] + (f" ({x['flow']})" if x.get("flow") else "") for x in p["parts"]) + ". " + p["caption"]
    if p["type"] == "dna": return "; ".join(f"{r['name']}: {'-'.join(r['seq']) if r['aa'] else ''.join(r['seq'])}" for r in p["rows"])
    return p["caption"] + (f". {p['note']}" if p.get("note") else "")

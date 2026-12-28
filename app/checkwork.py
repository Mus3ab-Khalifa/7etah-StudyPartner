"""Re-computes the arithmetic written inside a solution. Conservative: anything it cannot read with certainty is skipped, never flagged."""
import re, math
from calc import value

SPAN = re.compile(r"\$\$(.+?)\$\$|\$([^$\n]+?)\$|\\\[(.+?)\\\]|\\\((.+?)\\\)", re.S)
UNIT = r"\\(?:text|mathrm|textrm|mathbf|operatorname|rm)\s*\{([^{}]*)\}"
PLAIN = re.compile(r"(?<![\w$\\^_{}|])((?:[-−]?\(?\d[\d.,]*+[^\w\n$=≈]{0,4}+(?:(?:sqrt|sin|cos|tan|log|ln|pi|x(?=\s*[\d(]))[^\w\n$=≈]{0,3}+)?+)++(?:[=≈]\s*+[-−]?[\d(][\d.,×x*/+\-−^()⁰¹²³⁴⁵⁶⁷⁸⁹⁻ ]*+)+)")      # the + after a count means "never give back": without it a long number could take minutes


SI = set("N J V A W T C F H Pa m s K mol Ω Omega ohm kg Hz Wb rad".split())
CHEM = set("mol L M atm K g".split())
PREFIXED = re.compile(r"(?<![A-Za-z])(?:[kcmunpµμGMd](?:m|g|s|A|V|F|C|J|N|Pa|L|W|Hz|T|H|Ω|eV|mol|M|cal)|eV|min|h|hr|cal|mmHg|torr|bar|deg|rev|rpm|ms|ly|yr|y|days?|years?)(?![A-Za-z])")


def family(u):
    """Which consistent set of units this text belongs to, or '' (prefixes, minutes, degrees: a conversion may be hiding there)."""
    t = re.findall(r"[A-Za-zΩµμ]+", u or "")
    if not t: return ""
    return "SI" if all(x in SI for x in t) else "CHEM" if all(x in CHEM for x in t) else ""


def computed(e):
    """True for 5*9.8 but not for a plain number or 2.0*10**7."""
    return bool(re.search(r"[*/+]|(?<=[\d)])\s*-|sqrt|sin|cos|tan|log|ln|exp|\)\s*\(", re.sub(r"\*\s*10\s*\*\*\s*\(?\s*-?\s*\d+\s*\)?", "", e)))


def _braces(s, i):
    """s[i] == '{' -> index just past the matching '}'"""
    d = 0
    for j in range(i, len(s)):
        d += (s[j] == "{") - (s[j] == "}")
        if d == 0: return j + 1
    raise ValueError("unbalanced")


def _frac(s):
    while (m := re.search(r"\\[dt]?frac\s*", s)):
        i = m.end()
        def arg(i):
            if i < len(s) and s[i] == "{": j = _braces(s, i); return s[i + 1:j - 1], j
            return s[i:i + 1], i + 1
        a, i = arg(i); b, i = arg(i)
        s = f"{s[:m.start()]}(({a})/({b})){s[i:]}"
    while (m := re.search(r"\\sqrt\s*(?:\[(\d)\])?\s*\{", s)):
        j = _braces(s, m.end() - 1); r = s[m.end():j - 1]
        s = f"{s[:m.start()]}(({r})**(1/{m.group(1) or 2})){s[j:]}"
    return s


def to_expr(s):
    """LaTeX or plain text -> (expression, unit text)."""
    units = []
    def u(m): units.append(m.group(1).strip()); return " "
    s = re.sub(UNIT + r"(?:\s*\^\s*(?:\{[^{}]*\}|[-−]?\w))?", u, s)
    s = re.sub(r"\\(?:left|right|big|Big|bigg|Bigg|displaystyle|,|;|:|!|quad|qquad)(?![a-zA-Z])|\\ |~", " ", s)
    s = s.replace("\\%", "%").replace("{,}", "").replace("\\!", "")
    deg = bool(re.search(r"\^\s*\{?\s*\\circ\s*\}?|°", s))
    s = re.sub(r"\^\s*\{?\s*\\circ\s*\}?|°", "@", s)
    s = _frac(s)
    s = re.sub(r"\\(sin|cos|tan)\s*(?:\(|\{)?\s*(-?[\d.]+)\s*@\s*(?:\)|\})?", r"(\1d(\2))", s)
    s = re.sub(r"(?<![\w\\])(sin|cos|tan)\s*(?:\(|\{)?\s*(-?[\d.]+)\s*@\s*(?:\)|\})?", r"(\1d(\2))", s)
    if "@" in s:                                             # a bare angle such as 30° is a value with a unit
        s = s.replace("@", " "); units.append("deg")
    s = re.sub(r"\\(times|cdot|ast)|[×⋅·]", "*", s); s = re.sub(r"\\div|÷", "/", s)
    s = re.sub(r"\\(pi)\b|π", " pi ", s); s = re.sub(r"\\(ln|log|exp)\b", r"\1", s)
    s = re.sub(r"(\d)\s*%", r"(\1/100)", s) if False else re.sub(r"([\d.]+)\s*%", r"(\1/100)", s)
    s = re.sub(r"\^\s*\{([^{}]*)\}", r"**(\1)", s).replace("^", "**").replace("{", "(").replace("}", ")")
    s = s.replace("−", "-").replace("–", "-")
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
    s = re.sub(r"(?<=\d)\s*x\s*(?=[\d(])", "*", s)
    m = re.search(r"(?<=[\d)])\s*((?:[a-zA-ZΩµμ]+(?:[/·.*][a-zA-ZΩµμ]+)*)(?:\*\*\(?-?\d\)?)?(?:\s*/\s*[a-zA-Z]+(?:\*\*\(?-?\d\)?)?)?)\s*$", s)
    if m and not re.fullmatch(r"\s*(?:pi|e)\s*", m.group(1)):
        if not family(m.group(1)) and not PREFIXED.search(m.group(1)): return "?", ""       # 3x is not "3 with unit x"
        units.append("~" + m.group(1)); s = s[:m.start()]
    if units: s = re.sub(r"(?<=[\d)\s])(?:\s*[*/])+\s*(?=\)|$)", " ", s)      # the slash or dot that stood between two units
    s = re.sub(r"/\s*(\d[\d.]*)\s*\*\s*10\s*\*\*\s*\(?\s*(-?\s*\d+)\s*\)?", r"/(\1*10**(\2))", s)     # "0.27 / 4.0 × 10⁻⁴": the power of ten belongs to the 4.0
    return s.strip(" .,;"), " ".join(x for x in units if x)


OK = re.compile(r"^[\d.+\-*/() ]*$")


def _value(piece):
    if len(piece) > 600: return None                          # no real line of working is that long
    try: e, unit = to_expr(piece)
    except ValueError: return None                           # a formula that is not finished or has a bracket missing
    if not re.search(r"\d", e): return None
    bare = re.sub(r"\b(?:sind|cosd|tand|sqrt|sin|cos|tan|log|ln|exp|pi)\b", "", e)
    if not OK.match(bare) or re.search(r"\d\s+\d|\*\*\s*$|[*/+(]\s*$|^\s*[*/)]", e): return None
    e2 = re.sub(r"\)\s*\(", ")*(", e); e2 = re.sub(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?=(?!e[-+]?\d)[a-zA-Z(])", r"\1*", e2); e2 = re.sub(r"(?<![\w.])0+(?=\d)", "", e2)      # 3(4) -> 3*(4)
    try: v = value(e2)
    except (ValueError, ZeroDivisionError, OverflowError, TypeError): return None
    return None if math.isnan(v) or math.isinf(v) else (v, unit, e)


def _tol(e):
    """Rounding allowance from the last digit actually written, e.g. 2.87 -> 0.006"""
    m = re.fullmatch(r"\(?-?(\d+)(?:\.(\d+))?\)?(?:\s*\*\s*10\*\*\(?(-?\d+)\)?)?", e.replace(" ", ""))
    if not m: return 0
    p = -len(m.group(2)) if m.group(2) else (len(m.group(1)) - len(m.group(1).rstrip("0")) if m.group(1).strip("0") else 0)
    return 0.6 * 10 ** (p + int(m.group(3) or 0))


LEAD = re.compile(r"(?:^|[.:;]|\n|\b(?:so|is|gives|get|have|then|thus|therefore|means|and|or|that|compute|calculate|total|by|into))\s*$", re.I)


def _plain(text):
    """Sums written outside $...$. Only taken when the whole sum is certainly there: it starts after a word or a full stop,
    holds a real calculation, and is not cut off by another operator."""
    for m in PLAIN.finditer(text):
        t = re.split(r"[.,;]\s", m.group(1))[0]; after = text[m.end():m.end() + 3].lstrip() if t == m.group(1) else ""
        if not LEAD.search(text[:m.start()]) or after[:1] and after[0] in "%!^*/×+-−=(⋅·$[{|√": continue
        try: sum_ = computed(to_expr(re.split(r"[=≈]", t)[0])[0])
        except ValueError: continue
        if not sum_: continue
        yield t.rstrip(" .,;:")


def _comparable(ux, uy, ex):
    """Can a mismatch between the two sides only be a mistake (and not a hidden unit conversion)?"""
    bare = "~" in ux or "~" in uy; ux, uy = ux.replace("~", "").strip(), uy.replace("~", "").strip()
    if ux.replace(" ", "") == uy.replace(" ", ""): return True
    if not computed(ex): return False
    if ux and uy: fx, fy = family(ux), family(uy); return bool(fx) and fx == fy
    if bare and ux: return False
    return bool(family(ux or uy))


def check(text):
    """-> (number of equalities confirmed, [ {line, wrote, exact} ])"""
    good, bad, seen = 0, [], set()
    spans = [next(g for g in m.groups() if g) for m in SPAN.finditer(text)]
    spans += list(_plain(SPAN.sub(" $ ", text)))
    for sp_ in spans:
        for line in re.split(r"\\\\|\n|\\implies|\\Rightarrow|\\quad|\\qquad|⇒|→|,\s(?=[A-Za-z])", sp_):
            line = line.replace("&", "").strip()
            if not line or line in seen or re.search(r"\\(?:int|sum|lim|vec|hat|binom|pm|neq|le|ge|lt|gt|in|propto|equiv)\b|[±≠≤≥<>]", line): continue
            seen.add(line)
            bits = re.split(r"(\\approx|\\simeq|\\cong|≈|≃|(?<![<>!:])=(?!=))", line); parts, ops = bits[::2], bits[1::2]
            vals = [_value(p) for p in parts]
            for a, b, pb, op in zip(vals, vals[1:], parts[1:], ops):
                if not a or not b: continue
                (x, ux, ex), (y, uy, ey) = a, b
                if x == y:
                    if ex.replace(" ", "") != ey.replace(" ", ""): good += 1
                    continue
                whole = op == "=" and x == int(x) and not re.search(r"[./]|\*\*|[a-z]", ex) and "." not in ey      # 12 + 7 = 20 is wrong, not rounded
                if abs(x - y) <= (max(_tol(ey), _tol(ex), 0.015 * max(abs(x), abs(y))) if not whole else 0 if abs(x) < 1000 else _tol(ey) if re.fullmatch(r"-?\d+", ey.replace(" ", "")) else 0.015 * abs(x)): good += 1; continue      # 3432 × 21 = 72,172 is a slip, 4186 × 60 = 251,000 is rounded
                if not _comparable(ux, uy, ex): continue
                two = re.sub(r"/\s*([\d.]+(?:\s*\*{1,2}\s*\(?-?[\d.]+\)?)+)", r"/(\1)", ex)            # "12 / 4 × 3" is read both ways by different people: not a mistake
                if two != ex and (o := _value(two)) and abs(o[0] - y) <= max(_tol(ey), 0.015 * max(abs(o[0]), abs(y))): continue
                neg = x and abs(x + y) < 1e-9 * abs(x) + _tol(ey)
                bad.append(dict(line=line, wrote=pb.strip(), exact=str(int(x)) if x == int(x) and abs(x) < 1e9 else f"{x:.6g}", kind="sign" if neg else "value"))
    return good, bad

"""Probability worked out exactly: balls from a bag, repeated trials, one die. A question with a condition that is not understood is refused."""
import re
from fractions import Fraction
from math import comb
from counting import Text, WORDS

N = r"(?<![\w./])(\d{1,3}|" + "|".join(list(WORDS)[1:]) + r")(?![\w./]*\d)(?!%)"
LEFT = re.compile(r"\b(?:given|if|know\w*|unless|except|but|not|neither|either|or|then|until|before|after|alternat\w*|dependent|biased|unfair|loaded|twice|three times|sum|difference|product|same|different|at least|at most|exactly|none|no|all|both|each|first|second|third|replace\w*|replacement|back|more|less|fewer|greater|conditional|independent)\b")
def n_(s): return int(s) if s.isdigit() else WORDS[s]
def show(f): return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"
def one(w): return {"women": "woman", "men": "man"}.get(w) or (w[:-1] if w.endswith("s") and not w.endswith("ss") else w)
HOW = r"(at least|at most|exactly|only|no|none of (?:them|the [a-z]+)|not? any|all|both|neither)"


def wanted(how, r, k):
    """Which numbers of successes count."""
    return dict(at_least=range(r, k + 1), at_most=range(0, r + 1), exactly=[r])[how]


def bag(T):
    t = T.t
    if not re.search(r"\b(?:draw\w*|drawn|select\w*|chosen|choos\w*|picks?|picked|sample|taken?|takes)\b", t): return
    m = re.search(r"\b(?:contains?|containing|has|holds|with|have|there are|of)\s+((?:" + N + r"\s+[a-z]+(?:\s+(?:balls?|marbles?|cards?|pens?|discs?|beads?|counters?|chips?|bulbs?|apples?|socks?|students?|sweets|candies))?\s*(?:,|and|&|\([^)]*\))*\s*(?:and\s+)?){2,4})", t); have = {}
    if m:
        for a, c in re.findall(N + r"\s+([a-z]+)", re.sub(r"\([^)]*\)", " ", m.group(1))): have[one(c)] = have.get(one(c), 0) + n_(a)
        T.t = t = t.replace(m.group(1), " ¤ ", 1)
    elif m := re.search(N + r" ([a-z]+(?: [a-z]+)?)(?:,| of which| of them| including| where| in which| and)+ (?:there are |only )?" + N + r" (?:of them |are |is |of which are )*(defective|broken|rotten|damaged|faulty|spoiled|spoilt)", t): have = {m.group(4): n_(m.group(3)), "good": n_(m.group(1)) - n_(m.group(3))}; T.t = t = t.replace(m.group(0), " ¤ ", 1)
    if len(have) < 2 or min(have.values()) < 1 or any(w in ("ball", "marble", "card", "of", "to") for w in have): return
    total = sum(have.values()); back = None
    if T.take(r"(?:one after (?:the other|another),? )?(?:consecutively |successively |in succession,? )?(?:and )?(?:with ?out|not) (?:replac\w+(?: (?:it|them|the first))?|putting (?:it|them) back)"): back = False
    elif T.take(r"(?:one after (?:the other|another),? )?(?:consecutively |successively |in succession,? )?(?:and )?with replac\w+|(?:and |is |then |it |she |he )*(?:is )?(?:replaced|put back|returned)(?: (?:in|to|into) (?:the )?[a-z]+)?(?: (?:before|after) [^,.?]{0,40})?"): back = True
    T.take(r"\(?\b\d+ (?:in )?total\)?"); size = T.take(r"(?:a )?sample of " + N) or T.take(N + r" (?:balls?|marbles?|cards?|pens?|discs?|beads?|counters?|chips?|bulbs?|apples?|socks?|students?|bikes?|items?|sweets|candies)? ?(?:are |is |were |was |have been |has been )?(?:then )?(?:drawn|selected|chosen|picked|taken)") or T.take(r"(?:draws?|selects?|chooses?|picks?|takes?|drawing|selecting|choosing|picking) (?:out )?" + N)
    if not size: return
    k = n_(size.group(1)); names = "|".join(re.escape(w) + "s?" for w in have); P = lambda w, r: Fraction(comb(k, r) * have[w] ** r * (total - have[w]) ** (k - r), total ** k) if back else Fraction(comb(have[w], r) * comb(total - have[w], k - r), comb(total, k)); T.take(r"\bat random\b"); T.take(r"\bif\b(?=\s*(?:a|¤|the|we))"); T.take(r",? then\b")
    if k > total: return
    if m := T.take(rf"(?:the )?(?:first|1st) (?:[a-z]+ )?(?:is |one is |was |being )*({names}) and (?:the )?(?:second|2nd) (?:[a-z]+ )?(?:is |one is |was |being )*({names})|({names}) (?:[a-z]+ )?(?:first )?(?:and )?then (?:a )?({names})"):
        a, b = one(m.group(1) or m.group(3)), one(m.group(2) or m.group(4))
        if k != 2 or back is None and "¤" not in T.t or LEFT.search(T.t): return
        x, y = Fraction(have[a], total), Fraction(have[b] - (a == b and not back), total - (not back)); return x * y, f"{have[a]}/{total} × {have[b] - (a == b and not back)}/{total - (not back)} = {show(x * y)}"
    if m := T.take(rf"(?:at least|at most|exactly|only) {N} (?:of (?:them|the [a-z]+) (?:is |are )?)?({names})|(?:at least|at most|exactly|only) {N}(?: [a-z]+)? (?:is |are |being )?({names})"):
        how = re.match(r"at least|at most|exactly|only", m.group(0)).group(0).replace("only", "exactly").replace(" ", "_"); r, w = n_(m.group(1) or m.group(3)), one(m.group(2) or m.group(4)); rs = wanted(how, r, k)
        if LEFT.search(T.t): return
        v = sum((P(w, x) for x in rs if back or x <= have[w] and k - x <= total - have[w]), Fraction(0))
        if how == "at_least" and r == 1: return v, f"1 − P(no {w}) = 1 − {show(1 - v)} = {show(v)}"
        if how == "at_most" and r == k - 1: return v, f"1 − P(all {k} are {w}) = 1 − {show(1 - v)} = {show(v)}"
        return v, (" + ".join(f"C({k},{x})·({have[w]}/{total})^{x}·({total - have[w]}/{total})^{k - x}" for x in rs) if back else "[" + " + ".join(f"C({have[w]},{x})·C({total - have[w]},{k - x})" for x in rs if x <= have[w] and k - x <= total - have[w]) + f"] / C({total},{k})") + f" = {show(v)}"
    if m := T.take(rf"(?:all|both|the (?:{N} )?drawn|the two|the three)(?: of them| of the [a-z]+| {N})?(?: drawn| selected| chosen)?(?: [a-z]+)? ?(?:are |is |being |to be |will be )*({names})\b|(?:no|not any|none (?:of them |of the [a-z]+ )?(?:is |are )?) ?({names})\b"):
        none = m.group(4); w = one(none or m.group(3)); r = 0 if none else k
        if LEFT.search(T.t) or not back and (r > have[w] or k - r > total - have[w]): return
        v = P(w, r); c = total - have[w] if none else have[w]; return v, " × ".join(f"{c - (0 if back else i)}/{total - (0 if back else i)}" for i in range(k)) + f" = {show(v)}"


FACE = {w: i for i, w in enumerate("one two three four five six".split(), 1)}
def die_set(s):
    """odd or greater than 4 -> {1, 3, 5, 6}"""
    parts, out = re.split(r"\s+(or|and)\s+", s.strip()), None
    for i in range(0, len(parts), 2):
        p = re.sub(r"^(?:an?|the|is|be|number|either|of|that|it|are|appears?|appearing|equals?|to|shows?|getting|digit|'s)\s+", "", re.sub(r"\s+(?:number|digit)$", "", parts[i].strip())); p = re.sub(r"^(?:an?|the|is|number|either|of)\s+", "", p)
        if p in ("odd", "even", "prime"): x = dict(odd={1, 3, 5}, even={2, 4, 6}, prime={2, 3, 5})[p]
        elif m := re.fullmatch(r"(greater|more|larger|less|smaller|fewer) than (\d)", p): q = int(m.group(2)); x = {i for i in range(1, 7) if (i > q if m.group(1) in ("greater", "more", "larger") else i < q)}
        elif m := re.fullmatch(r"(?:divisible by|(?:a )?multiples? of) (\d)", p): x = {i for i in range(1, 7) if i % int(m.group(1)) == 0}
        elif m := re.fullmatch(r"([1-6])(?:['’]?s)?|(one|two|three|four|five|six)(?:s|es)?", p): x = {int(m.group(1)) if m.group(1) else FACE[m.group(2)]}
        else: return None
        out = x if out is None else out | x if parts[i - 1] == "or" else out & x
    return out


def trials(T):
    t = T.t; m = re.search(r"\b(?:a |one |the )?(?:fair |regular |standard |balanced |ordinary |unbiased )?(die|dice|coin) (?:is |was |has been )?(?:rolled|tossed|thrown|flipped) " + N + r"(?: consecutive| successive)? times|(?:rolls?|toss(?:es)?|throws?|flips?|rolling|tossing|throwing|flipping) (?:a |one |the )?(?:fair |regular |standard )?(die|dice|coin) " + N + " times", t) or re.search(N + r" (?:fair )?(coin)s? (?:are |were )?(?:tossed|flipped|thrown)", t)
    p = None
    if m:
        g = [x for x in m.groups() if x]; kind = next(x for x in g if x in ("die", "dice", "coin")); n = n_(next(x for x in g if x not in ("die", "dice", "coin"))); T.t = t.replace(m.group(0), " ¤ ", 1); T.take(r"\bsimultaneously\b"); T.take(r"\bif\b(?=\s*¤)"); T.take(r"\bat (?:the same time|once)\b")
        what = r"heads?|tails?" if kind == "coin" else r"(?:[1-6](?:['’]?s)?|(?:one|two|three|four|five|six)(?:s|es)?|odd|even|prime)(?: numbers?)?"
        e = T.take(rf"(at least|at most|exactly|only) {N} ({what})\b") or T.take(rf"(no|all|none) ()({what})\b"); 
        if not e or n > 30: return
        w = re.sub(r" numbers?$", "", e.group(3)); s = None if kind == "coin" else die_set(w); p = Fraction(1, 2) if kind == "coin" else Fraction(len(s), 6) if s else None; how, r = e.group(1), e.group(2)
    else:
        m = re.search(r"probability (?:of success|that (?:a |an |the )?[a-z ]{3,40}?|of (?:a |an )?[a-z ]{3,30}?) (?:is|=|equals) (0?\.\d+|\d+/\d+|\d+%)", t); q = re.search(N + r" (?:independent )?(?:trials|times|shots|attempts|throws|questions|experiments)", t); e = re.search(rf"(at least|at most|exactly) {N} (?:successes|times|of them|shots|trials|hits|goals|of the shots)|probability (?:of|that)[^.?]*?(at least|at most|exactly) {N}\b", t)
        if not m or not q or not e: return
        n = n_(q.group(1)); s = m.group(1); p = Fraction(s[:-1]) / 100 if s.endswith("%") else Fraction(s); how, r, w = e.group(1) or e.group(3), e.group(2) or e.group(4), "success"; T.t = T.t.replace(e.group(0), " ").replace(m.group(0), " ")
        if n > 30: return
    if p is None or LEFT.search(T.t): return
    r = 0 if how in ("no", "none") else n if how == "all" else n_(r); how = "exactly" if how in ("no", "none", "all", "only") else how
    if r > n: return
    P = lambda x: comb(n, x) * p ** x * (1 - p) ** (n - x); rs = wanted(how.replace(" ", "_"), r, n); v = sum(map(P, rs), Fraction(0)); a, b = show(p), show(1 - p)
    if how == "at least" and r == 1: return v, f"1 − P(no {w}) = 1 − ({b})^{n} = {show(v)}"
    return v, " + ".join(f"C({n},{x})·({a})^{x}·({b})^{n - x}" for x in rs) + f" = {show(v)}" if len(rs) < 5 else f"sum of C({n},k)·({a})^k·({b})^({n}−k) for k = {rs[0]} to {rs[-1]} = {show(v)}"


def die(T):
    m = re.search(r"\b(?:a |one |the )?(?:fair |regular |standard |balanced )?(?:die|dice) (?:is |was )?(?:rolled|tossed|thrown)(?: once| one time)?|(?:tossing|rolling|throwing) (?:a |one )(?:fair |regular |standard )?(?:die|dice)(?: once)?", T.t)
    if not m or re.search(r"times|twice|two dice|pair|again|dice are|coin|given", T.t): return
    T.t = T.t.replace(m.group(0), " ¤ "); e = re.search(r"probability (?:that |of |for )(?:getting |obtaining |rolling |the |a |an |number |appearing |appears? |on |upper |face |top |which |it |outcome |result |is |shows? |to |be |being )*([a-z0-9 ]+?)(?: is| equals| =)?\s*(?:…|\.\.|\?|\.|$|:|_)", T.t); s = die_set(e.group(1)) if e else None
    if not s: return
    v = Fraction(len(s), 6); return v, f"the outcomes {', '.join(map(str, sorted(s)))} count, {len(s)} of 6: {show(v)}"


def same(o, v):
    o = o.strip().rstrip(".").replace("−", "-"); m = re.fullmatch(r"(\d+)\s*/\s*(\d+)", o)
    if m: return int(m.group(2)) and Fraction(int(m.group(1)), int(m.group(2))) == v
    m = re.fullmatch(r"(\d*\.\d+|\d+)\s*(%?)", o)
    if not m: return False
    x = float(m.group(1)); d = len(m.group(1).split(".")[1]) if "." in m.group(1) else 0; w = float(v) * (100 if m.group(2) else 1); return abs(x - w) <= .5000001 * 10 ** -d and (d > 0 or m.group(2) or abs(x - w) < 1e-9)


def facts(stem, options=None):
    t = re.sub(r"\s+", " ", stem).lower()
    if not re.search(r"probab|chance|likel", t) or len(t) > 420: return ""
    for f in (trials, bag, die):
        try: r = f(Text(t))
        except (ValueError, KeyError, IndexError, StopIteration, ZeroDivisionError): r = None
        if r:
            v, how = r; hit = [L for L, o in (options or {}).items() if same(o, v)]; return how + (f" ≈ {float(v):.4g}" if v.denominator > 1 else "") + (f", which is option {hit[0]}" if len(hit) == 1 else "")
    return ""

"""Counting worked out exactly: seats, shelves, words, committees, numbers, codes and grid paths. A question with a condition that is not understood is refused."""
import itertools, math, re
from math import comb, factorial as F, perm

WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}
N = r"(?<![\w.×-])(\d{1,2}|" + "|".join(list(WORDS)[2:]) + r")(?![\w.]*\d)"
COND = re.compile(r"\b(?:together|besides?|next to|adjacent|apart|separated?|separately|alternat\w*|no two|never|always|must|cannot|can't|not|without|at least|at most|exactly|only|except|unless|if|but|different|distinct|repeat\w*|repetitions?|identical|alike|same|even|odd|divisible|multiples?|greater|less|more|begin\w*|start\w*|end|ends|ending|middle|ascending|descending|increasing|decreasing|round|circular|circle|captain|president|probab\w*|particular|either|or|vowels?|consonants?|include\w*|exclude\w*|refuse\w*|both|neither|each|every|consecutive)\b")
ASK = re.compile(r"how many|number of|in what number|ways", re.I)
TOGETHER = r"(?:(?:must|should|are|is|have|has|to|be|being|always|stay|remain|kept|keep|sit|sits|sitting|seated|stand|placed|all|will|may|can|need|needs)\s+)*(?:together|beside each other|next to (?:each other|one another)|adjacent(?: to each other)?|beside one another|side by side)"


def n_(s): return int(s) if s.isdigit() else WORDS[s]
def one(w): w = w.lower(); return {"women": "woman", "men": "man", "people": "person", "children": "child"}.get(w) or (w[:-3] + "y" if w.endswith("ies") else w[:-1] if w.endswith("s") and not w.endswith("ss") else w)


class Text:
    """The question; every part that has been understood is crossed out, and nothing with a condition may be left at the end."""
    def __init__(self, t): self.t = t
    def take(self, pattern, flags=0):
        m = re.search(pattern, self.t, flags)
        if m: self.t = self.t[:m.start()] + " ¤ " + self.t[m.end():]
        return m
    def clean(self, *fine):
        t = self.t
        for f in fine: t = re.sub(f, " ", t)
        return not COND.search(t)


def groups(t):
    """four men and four women -> [(4, 'man'), (4, 'woman')]; 2 professors of physics -> (2, 'physics')"""
    out = []
    for m in re.finditer(N + r"\s+(?:(?:different|distinct)\s+)?([a-z]+)(?:\s+of\s+([a-z]+)|\s+(books?|balls?|students?|discs?|cards?|marbles?|flags?|flowers?|people|players?|teachers?|boys|girls|cars?|toys?))?", t):
        a, b, c = m.group(2), m.group(3), m.group(4)
        if a in ("seat", "seats", "chairs", "chair", "row", "rows", "digit", "digits", "letters", "letter", "places", "ways", "empty", "different", "consecutive", "of", "to", "or", "and", "questions", "choices", "blocks", "on", "in", "for", "at", "is", "are", "from", "such", "if", "with", "without"): continue
        if t[:m.start()].endswith("no "): continue                             # "no two girls" is a condition
        out.append((n_(m.group(1)), one(b if b else a), m.group(0)))
    if len(out) > 2 and (s := next((x for x in out if x[0] == sum(y[0] for y in out if y is not x)), None)): out.remove(s)        # "these 6 professors" is the sum of the others
    return out


def seats(T):
    t = T.t
    if not re.search(r"\bseat|\bsit|arrang|\bstand|shel(?:f|ves)|\bline\b|queue|\brow\b", t) or re.search(r"\bletters?\b|\bdigits?\b|\bword\b|numbers?\b(?! of ways)(?! of arr)", t.replace("number of", "")): return
    ring = T.take(r"(?:a |at a |around a |round a )*(?:round|circular)(?: table)?|(?:around|at) (?:a|the) table|in a circle"); g = groups(T.t); fac = lambda n: f"{n}!"
    T.t = re.sub(r"\b(?:different|distinct) (?=(?:[a-z]+ )?books)", "", T.t); T.take(r"\bdifferent ways"); T.take(r"\bdifferent (?:arrangements|seating)")
    if m := T.take(rf"(?:such that |so that |if |where )?\bno two (?:of the )?([a-z]+)\s*(?:are |may |can |should |must |to |be |sit |seated |stand )*(?:together|next to each other|beside each other|adjacent|side by side)"):
        k = [x for x in g if x[1] == one(m.group(1))]; o = [x for x in g if x[1] != one(m.group(1))]
        if len(k) != 1 or len(o) != 1 or not T.clean(): return
        k, (o_, name, _) = k[0][0], o[0]; free = o_ if ring else o_ + 1
        if k > free: return 0, f"{k} {m.group(1)} need {k} separate gaps but the {o_} others leave only {free}, so it is impossible: number of ways = 0"
        v = (F(o_ - 1) if ring else F(o_)) * perm(free, k); return v, f"seat the {o_} others first in {fac(o_ - 1) if ring else fac(o_)} ways, then put the {k} {m.group(1)} into the {free} gaps in {free}P{k} ways: {F(o_ - 1) if ring else F(o_)} × {perm(free, k)} = {v}"
    if T.take(r"(?:such that |so that |if )?(?:men and women |boys and girls |they |the (?:men|boys|genders|sexes) |sit |are |must |in |an )*\balternat\w*(?: (?:seats|positions|places|order|manner|by (?:gender|sex)))?|every (?:man|boy) is between two (?:women|girls)"):
        if len(g) != 2 or not T.clean(): return
        a, b = g[0][0], g[1][0]
        if ring: return (F(a - 1) * F(b), f"round table, taking turns: {a - 1}! × {b}! = {F(a - 1) * F(b)}") if a == b else None
        if a == b: return 2 * F(a) * F(b), f"two patterns (either group can start), then {a}! ways for one group and {b}! for the other: 2 × {a}! × {b}! = {2 * F(a) * F(b)}"
        return (F(a) * F(b), f"the larger group must start and end: {a}! × {b}! = {F(a) * F(b)}") if abs(a - b) == 1 else None
    same = T.take(rf"(?:so that |such that |if |and |where )?(?:all )?(?:the )?(?:people|persons|books|students|professors|players|members|those|flags|balls|teachers|ones)? ?(?:of|with|from) (?:the )?same [a-z]+ {TOGETHER}"); each = []
    if not same:
        for n, name, raw in g:
            if T.take(rf"(?:so that |such that |if |and |, )?(?:all )?(?:the )?(?:{n} )?{name[:4]}[a-z]*(?: books?| students?| players?| balls?| teachers?)? {TOGETHER}"): each.append((n, name))
    if same or each:
        if len(g) < 2 or not T.clean(): return
        if same or len(each) == len(g):
            k = len(g); v = F(k - 1 if ring else k)
            for n, *_ in g: v *= F(n)
            return v, f"treat each group as one block: {fac(k - 1 if ring else k)} orders of the {k} blocks, times " + " × ".join(fac(n) for n, *_ in g) + f" inside the blocks: {fac(k - 1 if ring else k)} × " + " × ".join(fac(n) for n, *_ in g) + f" = {v}"
        if len(each) == 1:
            k = each[0][0]; rest = sum(n for n, *_ in g) - k; m = rest + 1; v = F(m - 1 if ring else m) * F(k); return v, f"the {k} count as one block: {fac(m - 1 if ring else m)} × {k}! = {v}"
        return
    total = None
    if m := re.search(N + r" (?:different |distinct )?((?:[a-z]+ )?(?:students|people|persons|friends|children|boys|girls|men|women|players|books|cars|flags|guests|members))", T.t): total = n_(m.group(1))
    if m := T.take(rf"(?:such that |so that |if |where )?\b([A-Z]|ahmed|two (?:particular|certain|specific|of them)[a-z ]*?) (?:and ([A-Z]) )?((?:must |should |can |do |may |will |are |to |always |refuse to |wish to |want to )*)(not |never |cannot |can't |refuse to )?((?:be |sit |seated |stand |always )*)(?:together|beside each other|next to (?:each other|one another)|adjacent|side by side)", re.S):
        if not total or not (m.group(2) or m.group(1).startswith("two")) or not T.clean() or len(g) > 1: return
        no = bool(m.group(4)) or "refuse" in (m.group(3) or ""); n = total; al = F(n - 1) if ring else F(n); tog = 2 * (F(n - 2) if ring else F(n - 1))
        return (al - tog, f"all arrangements {al} minus those with the two side by side 2 × {n - 2 if ring else n - 1}! = {tog}: {al} − {tog} = {al - tog}") if no else (tog, f"the two are one block that can be turned round: 2 × {n - 2 if ring else n - 1}! = {tog}")
    if len(g) == 2 and not re.search(r"chairs|places|seats", T.t) and T.clean(): total = g[0][0] + g[1][0]; return (F(total - 1), f"round table: ({total} − 1)! = {F(total - 1)}") if ring else (F(total), f"no condition, so {g[0][0]} + {g[1][0]} = {total} people: {total}! = {F(total)}")
    if len(g) == 1 and total and T.clean():
        k = re.search(N + r" (?:empty |available )?(?:seats|chairs|places)", T.t); k = n_(k.group(1)) if k else total
        if ring: return (F(total - 1), f"round table: ({total} − 1)! = {F(total - 1)}") if k == total else None
        return (perm(total, k), f"{total}P{k} = {perm(total, k)}" if k != total else f"{total}! = {F(total)}") if k <= total else None


def word(T):
    m = re.search(r"\b([A-Z]{4,14})\b", T.raw)
    if not m or not re.search(r"letters?|word|arrang", T.t) or not re.search(r"arrang|permut|how many|number of", T.t): return
    w = m.group(1); v = [c for c in w if c in "AEIOU"]; con = [c for c in w if c not in "AEIOU"]; rep = lambda s: math.prod(F(s.count(c)) for c in set(s)); d = lambda s: "".join(f"/{s.count(c)}!" for c in sorted(set(s)) if s.count(c) > 1)
    T.take(r"\(\s*vowels are[^)]*\)"); T.take(r"different (?:arrangements|words|permutations|ways)"); T.take(r"distinct (?:arrangements|words|permutations|ways)"); al = F(len(w)) // rep(w)
    if x := T.take(rf"(?:if |such that |so that |in which |where |with )?(?:all )?(?:the )?vowels {TOGETHER.replace('(?:together', '(not |never )?(?:be |come |occur |sit )?(?:together')}|(?:if |such that |so that |in which |where |with )?(?:all )?(?:the )?vowels (?:must |should |are |do |can )*(not|never) (?:be |come |occur |sit )*together"):
        if len(v) < 2 or not T.clean(): return
        tog = F(len(con) + 1) // rep(con) * (F(len(v)) // rep(v)); text = f"the {len(v)} vowels are one block: {len(con) + 1}!{d(con)} × {len(v)}!{d(v)} = {tog}"
        return (al - tog, f"all arrangements {al}, minus {text}: {al - tog}") if re.search(r"\b(?:not|never)\b", x.group(0)) else (tog, text)
    if T.clean() and not re.search(r"-letter|letters? (?:at a time|words)|\bchosen|select", T.t): return al, f"{len(w)}!{d(w)} = {al}"


def roles(T):
    t = T.t; R = r"\b(?:vice[- ]president|president|secretary|treasurer|vice[- ]captain|captain|chair(?:man|person)?|manager|leader|cashier|monitor)\b"
    k = len(set(re.findall(R, t))); m = re.search(r"(?:class|group|club|team|committee|council|party|company|board|set) (?:of|with|has|having) " + N, t) or re.search(r"(?:from|among|out of) (?:a class of |a group of |a club of )?" + N, t) or re.search(N + r" (?:students|people|members|candidates|persons|employees|players)", t)
    if k >= 2 and m:
        T.t = re.sub(R, " ", t); T.take(r"different (?:ways|positions|offices)")
        if T.clean() and k <= n_(m.group(1)): n = n_(m.group(1)); return perm(n, k), f"the {k} jobs are different, so order counts: {n}P{k} = " + " × ".join(str(n - i) for i in range(k)) + f" = {perm(n, k)}"
        return
    p = re.findall(r"\b(?:1st|2nd|3rd|4th|first|second|third|fourth|gold|silver|bronze)\b", t); m = re.search(N + r" (?:horses|runners|swimmers|athletes|students|cars|teams|people|racers|players|competitors|contestants|sprinters)", t)
    if len(p) >= 2 and m and re.search(r"race|place|medal|prize|finish|win", t):
        T.take(r"\(?\s*(?:if there are |assuming |with )?no ties\s*\)?"); T.take(r"different ways"); n = n_(m.group(1)); k = len(set(p))
        if T.clean(): return perm(n, k), f"order counts: {n}P{k} = " + " × ".join(str(n - i) for i in range(k)) + f" = {perm(n, k)}"


def teams(T):
    t = T.t
    if not re.search(r"committee|team|party|group|select|choos|chosen|pick|form|drawn?\b|delegation|panel", t) or re.search(r"probab|\brow\b|\bline\b|seat|arrang", t): return
    if m := re.search(N + r" (?:[a-z]+ ){0,2}?(?:players|students|people|members|persons|men|women|employees|candidates|boys|girls)\b.{0,90}?\b(?:team|committee|group|squad|party) of " + N, t) or re.search(r"(?:team|committee|group|squad|party) of " + N + r".{0,40}?\b(?:from|among|out of) (?:a (?:class|group|squad|total) of )?" + N, t):
        a, b = n_(m.group(1)), n_(m.group(2)); n, k = max(a, b), min(a, b); par = r"(?:the |a |one )?(?:captain|particular (?:player|student|person|member|man|woman|boy|girl)|certain (?:player|student|person|member))"
        if x := T.take(rf"(?:if |such that |so that |in which )?{par}[^.?]*?(always|must be|never|excluded|cannot be|not be)[^.?]*?(?:\([^)]*\))?(?=[,.?]| in how| how|$)"):
            T.take(r"\([^)]*\)"); T.take(r"out of which|remains the same")
            if not T.clean(): return
            return (comb(n - 1, k), f"one person is left out, so choose {k} from the other {n - 1}: C({n - 1},{k}) = {comb(n - 1, k)}") if re.search(r"never|exclu|not", x.group(1)) else (comb(n - 1, k - 1), f"one place is already taken, so choose {k - 1} from the other {n - 1}: C({n - 1},{k - 1}) = {comb(n - 1, k - 1)}")
    g = re.findall(N + r" ([a-z]+)", t); size = re.search(r"(?:team|committee|group|squad|party|delegation|panel|sample) of " + N, t) or re.search(r"(?:select|choose|chosen|pick|draw)[a-z]* " + N + r"(?! [a-z]+ (?:and|&|,))", t); have = {}
    for n, w in g:
        if (w := one(w)) in ("man", "woman", "boy", "girl", "teacher", "student", "black", "white", "red", "blue", "green", "yellow", "doctor", "nurse", "engineer", "lawyer", "physicist", "chemist", "mathematician", "male", "female"): have.setdefault(w, []).append(n_(n))
    two = [w for w, v in have.items() if len(v) == 2 and v[0] >= v[1]]
    if len(have) == 2 and len(two) == 2:
        T.take(r"\bexactly\b"); T.take(r"different ways")
        if size and n_(size.group(1)) != sum(have[w][1] for w in two) and not size.group(0).startswith(("draw", "pick", "chos", "sele", "choo")): return
        if T.clean(): v = math.prod(comb(*have[w]) for w in two); return v, "order does not matter: " + " × ".join(f"C({have[w][0]},{have[w][1]})" for w in two) + " = " + " × ".join(str(comb(*have[w])) for w in two) + f" = {v}"
        return
    if size and len(have) == 2 and (m := T.take(rf"(?:with |such that |so that |containing |consisting of |including |if |that has |which has |there (?:is|are) |must (?:have|contain|include) |has |have |contains? |includes? )*\b(at least|at most|exactly) (?:{N}|(one|no|a|an)) ([a-z]+)")):
        s = n_(size.group(1)); r = n_(m.group(2)) if m.group(2) else 0 if m.group(3) == "no" else 1; w = one(m.group(4)); first = {x: v[0] for x, v in have.items()}
        if w not in first or not T.clean() or any(len(v) != 1 for x, v in have.items() if x != w): return
        A = first.pop(w); B = next(iter(first.values())); ks = [k for k in range(0, min(A, s) + 1) if s - k <= B and (k >= r if m.group(1) == "at least" else k <= r if m.group(1) == "at most" else k == r)]
        v = sum(comb(A, k) * comb(B, s - k) for k in ks); return v, " + ".join(f"C({A},{k})·C({B},{s - k})" for k in ks) + f" = {v}"


def split(T):
    t = T.t; m = re.search(N + r" (?:[a-z]+ )?([a-z]+)\b", t)
    if not m: return
    n = n_(m.group(1)); s = re.search(r"(?:groups?|teams?|sets?) of ((?:" + N + r"\s*(?:,|and|&)?\s*(?:and )?){2,})", t); named = [n_(x) for x in re.findall(N + r" (?:for|to|will|do|on)\b", t)]
    k = [n_(x) for x in re.findall(N, s.group(1))] if s else named
    if len(k) < 2 or sum(k) != n or not re.search(r"divid|split|assign|distribut|separat", t): return
    if s and len(set(k)) != len(k): return                                    # two groups of the same size: counted in two ways by different books
    T.take(r"different (?:ways|tasks|groups)")
    if T.clean(): v = F(n) // math.prod(map(F, k)); return v, f"choose one group after the other: {n}!/(" + " × ".join(f"{x}!" for x in k) + f") = {v}"


def numbers(T):
    """k-digit numbers with conditions, simply counted one by one."""
    t = T.t; m = re.search(N + r"[- ]?digit", t) or re.search(r"(?:having|with|of) " + N + r"(?: different| distinct)? digits", t)
    if not m or not re.search(r"number|integer|code", t) or re.search(r"probab|sum of", t): return
    k = n_(m.group(1)); s = re.search(r"digits?:? (?:from )?[({]?((?:\d\s*(?:,|and|&|;)?\s*(?:and )?){3,})[)}]?", t); r = re.search(r"digits? (?:from )?(\d) ?(?:-|–|to|through) ?(\d)", t); D = sorted({int(x) for x in re.findall(r"\d", s.group(1))}) if s else list(range(int(r.group(1)), int(r.group(2)) + 1)) if r else list(range(10)); given = bool(s or r)
    if k > 5: return
    test, say = [], []; T.take(r"\b(?:different|distinct) (?=\w+[- ]?digit)") if re.search(r"ascending|increasing|descending|decreasing|repeat|repetition", t) else None
    if T.take(r"(?:without|no|not?)[a-z ]*? (?:repeat\w*|repetition\w*)(?: of (?:the )?digits| is allowed| allowed)?|(?:digits? )?(?:cannot|must not|can not|may not) be (?:repeated|used more than once)|repetition (?:of (?:the )?digits )?(?:is )?not allowed|(?:with |have |having )?(?:all |its )?(?:different|distinct) digits|(?:all )?digits (?:are |must be )?(?:all )?(?:different|distinct)"): test.append(lambda x: len(set(x)) == len(x)); say.append("no digit twice"); free = False
    elif T.take(r"(?:if |when |where |and )?(?:the )?(?:repetitions?(?: of (?:the )?digits)?|digits?) (?:is |are |may |can |be )*(?:allowed|repeated|repeat)|with repetition"): free = True; say.append("digits may repeat")
    elif T.take(r"(?:such that |so that |where |if |with )?(?:the |its )*digits (?:are |is |must be |being )?(?:arranged )?(?:in )?(?:strictly )?(ascending|increasing)(?: order)?"): test.append(lambda x: all(a < b for a, b in zip(x, x[1:]))); say.append("digits rising")
    elif T.take(r"(?:such that |so that |where |if |with )?(?:the |its )*digits (?:are |is |must be |being )?(?:arranged )?(?:in )?(?:strictly )?(descending|decreasing)(?: order)?"): test.append(lambda x: all(a > b for a, b in zip(x, x[1:]))); say.append("digits falling")
    else: return
    T.take(r"\bif\b(?=\s*¤)")
    if T.take(r"\beven\b"): test.append(lambda x: x[-1] % 2 == 0); say.append("even")
    if T.take(r"\bodd\b"): test.append(lambda x: x[-1] % 2 == 1); say.append("odd")
    val = lambda x: int("".join(map(str, x)))
    if y := T.take(r"(?:divisible by|(?:a )?multiples? of) (\d+)"): q = int(y.group(1)); test.append(lambda x: val(x) % q == 0); say.append(f"divisible by {q}")
    if y := T.take(r"(?:greater|more|larger|bigger) than (\d+)"): q = int(y.group(1)); test.append(lambda x: val(x) > q); say.append(f"above {q}")
    if y := T.take(r"(?:less|smaller|fewer) than (\d+)"): p = int(y.group(1)); test.append(lambda x: val(x) < p); say.append(f"below {p}")
    if y := T.take(r"(?:that )?(?:begins?|starts?|beginning|starting) with (?:the digit )?(\d)"): a = int(y.group(1)); test.append(lambda x: x[0] == a); say.append(f"first digit {a}")
    if y := T.take(r"(?:that )?(?:ends?|ending) with (?:the digit )?(\d)"): z = int(y.group(1)); test.append(lambda x: x[-1] == z); say.append(f"last digit {z}")
    if not T.clean(r"\bdistinct\b" if any("digits " in x for x in say) else r"¤"): return
    v = sum(1 for x in itertools.product(D, repeat=k) if (x[0] or k == 1) and all(f(x) for f in test)); return v, f"{k}-digit numbers from the digits {D[0]}–{D[-1]}" .replace(f"{D[0]}–{D[-1]}", ", ".join(map(str, D)) if given else "0 to 9") + f" ({', '.join(say)}, the first digit is not 0), counted one by one: {v}"


def codes(T):
    t = T.t
    if m := re.search(r"binary (?:strings?|words?|numbers?|sequences?|codes?)(?: \w+){0,3}? (?:length|of) " + N, t) or re.search(N + r"[- ](?:bit|digit binary)", t):
        k, f, l = n_(m.group(1)), None, None
        if x := T.take(r"(?:that |which )?(?:begins?|starts?) and ends? with (?:a )?([01])"): f = l = x.group(1)
        else:
            if x := T.take(r"(?:that |which )?(?:begins?|starts?|beginning|starting) with (?:a )?([01])"): f = x.group(1)
            if x := T.take(r"(?:that |which )?(?:ends?|ending) (?:with|in) (?:a )?([01])"): l = x.group(1)
        left = k - (f is not None) - (l is not None)
        if T.clean() and left >= 0: return 2 ** left, f"{left} places are free, each 0 or 1: 2^{left} = {2 ** left}"
        return
    if m := re.search(N + r" (?:multiple[- ]choice )?questions?,? ?(?:and )?(?:each |every )?(?:one |question |of them )?(?:with |has |have |having )?" + N + r" (?:choices|options|alternatives|answers|possible)", t):
        q, c = n_(m.group(1)), n_(m.group(2)); T.take(r"\beach\b"); T.take(r"\bevery\b"); T.take(r"different ways")
        if T.clean(): return c ** q, f"{c} choices for each of {q} questions: {c}^{q} = {c ** q}"
        return
    if m := re.search(N + r" (different |distinct )?(?:english |capital )?letters? (?:and|followed by|then) (?:a )?" + N + r" (different |distinct )?digits?", t):
        a, d = n_(m.group(1)), n_(m.group(3)); da, dd = m.group(2), m.group(4); T.t = t.replace(m.group(0), " ")
        rd = T.take(r"\(?\s*(?:the )?digits (?:may|can) (?:be )?repeat(?:ed)?\s*\)?"); rl = T.take(r"\(?\s*(?:the )?letters (?:may|can) (?:be )?repeat(?:ed)?\s*\)?"); both = T.take(r"\(?\s*(?:if |where )?repetition (?:is )?(not )?allowed\s*\)?|(without) repetition")
        no = both and (both.group(1) or both.group(2)); A = None if not (da or rl or both) else perm(26, a) if da or no else 26 ** a; B = None if not (dd or rd or both) else perm(10, d) if dd or no else 10 ** d; T.take(r"different (?:plates|codes|passwords)")
        if A and B and T.clean(): return A * B, f"letters {A} × digits {B} = {A * B}"


def paths(T):
    m = re.search(r"\b(\d)\s*(?:×|x|by)\s*(\d)\b", T.t)
    if not m or re.search(r"through|pass|via|avoid|gate|block(?:ed|age)", T.t) or not re.search(r"path|route|\bways?\b", T.t) or not re.search(r"grid|block|street", T.t) or not T.take(r"(?:moving |travel\w* |go(?:ing)? |move |can |may |you |and |but )*only (?:to the |towards the |moving |move )?(?:north|east|up|right|down|left|south|west)(?:ward)?s? (?:or|and) (?:to the )?(?:north|east|up|right|down|left|south|west)(?:ward)?s?|(?:only )?(?:north|right|up|east)(?:/| or | and )(?:east|up|right|north) (?:moves )?only"): return
    T.take(r"different (?:paths|routes|ways)"); a, b = int(m.group(1)), int(m.group(2))
    if T.clean(): return comb(a + b, a), f"each path is {a} moves one way and {b} the other in some order: C({a + b},{a}) = {comb(a + b, a)}"


def shapes(T):
    """Triangles, lines, parallelograms, diagonals and handshakes."""
    T.take(r"^\s*if\b"); t = T.t; pts = re.search(N + r" (?:distinct |different )?points", t); col = re.search(r"(?<!no )" + N + r" (?:of (?:them|which|the points|these) )?(?:are |points are |lie )?(?:collinear|on (?:a|one|the same) (?:straight )?line)", t)
    if pts:
        n = n_(pts.group(1)); k = n_(col.group(1)) if col else 0; free = col or T.take(r"no (?:three|3)(?: points| of them| of which)*(?: are| is)? (?:collinear|on (?:a|one|the same) (?:straight )?line)|(?:on|of) (?:the circumference of )?(?:a|the) circle"); T.take(r"\bout\b")
        if not free or k > n or k == 1: return
        if re.search(r"triangle", t) and T.clean(): v = comb(n, 3) - comb(k, 3); return v, f"three points make a triangle unless all three are on one line: C({n},3)" + (f" − C({k},3) = {comb(n, 3)} − {comb(k, 3)}" if k > 2 else "") + f" = {v}"
        if re.search(r"straight lines|number of lines|how many lines|chords", t) and T.clean(): v = comb(n, 2) - (comb(k, 2) - 1 if k > 2 else 0); return v, f"C({n},2)" + (f" − C({k},2) + 1" if k > 2 else "") + f" = {v}"
        return
    if m := re.search(N + r" parallel (?:straight )?lines .{0,40}?" + N + r" (?:other )?parallel (?:straight )?lines", t):
        a, b = n_(m.group(1)), n_(m.group(2)); return (comb(a, 2) * comb(b, 2), f"two lines from each set: C({a},2) × C({b},2) = {comb(a, 2)} × {comb(b, 2)} = {comb(a, 2) * comb(b, 2)}") if "parallelogram" in t and T.clean() else None
    if re.search(r"handshake|shakes? hands?", t) and (m := re.search(N + r" (?:people|persons|students|friends|guests|men|women|members)", t)):
        T.take(r"\b(?:each|every) (?:person|one|student|guest|member|of them) (?:shakes?|shook)[^.?]*(?:once|other[s]?)"); n = n_(m.group(1)); return (comb(n, 2), f"every pair shakes hands once: C({n},2) = {comb(n, 2)}") if T.clean() else None


UP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉", "01234567890123456789")
def value(o):
    """11!, 3×10³, C(5,2), ⁷P₄ − ⁶P₃, P³₃₀, 4! × 5!/2! -> a number, or None."""
    s = o.strip().rstrip(".").replace("−", "-").replace(",", "," if re.search(r"[CP]\s*\(", o) else "").replace("·", "*").replace("×", "*").replace("÷", "/").replace("[", "(").replace("]", ")")
    s = re.sub(r"([⁰¹²³⁴-⁹]+)\s*([CP])\s*([₀-₉]+)", lambda m: f"{m.group(2)}({m.group(1).translate(UP)};{m.group(3).translate(UP)})", s); s = re.sub(r"([CP])\s*([⁰¹²³⁴-⁹]+)([₀-₉]+)", lambda m: f"{m.group(1)}({m.group(3).translate(UP)};{m.group(2).translate(UP)})", s)
    s = re.sub(r"(?<![A-Za-z])(\d+)\s?([CP])\s?(\d+)", r"\2(\1;\3)", s); s = re.sub(r"([CP])\s*\(\s*(\d+)\s*[,;]\s*(\d+)\s*\)", lambda m: str((comb if m.group(1) == "C" else perm)(int(m.group(2)), int(m.group(3)))), s)
    s = re.sub(r"(?<=\d)([⁰¹²³⁴-⁹]+)", lambda m: "**" + m.group(1).translate(UP), s).replace("^", "**"); s = re.sub(r"(\d+)\s*!", lambda m: str(F(int(m.group(1)))) if int(m.group(1)) < 40 else "x", s)
    if not re.fullmatch(r"[\d\s.()+*/-]+", s) or re.search(r"\*\*\s*\(?\d{3,}|\d\s+\d", s): return None
    from calc import value as calc
    try: return calc(re.sub(r"\)\s*(?=[\d(])", ")*", s))
    except Exception: return None


def facts(stem, options=None):
    raw = re.sub(r"\s+", " ", stem); low = re.sub(r"\b([A-Z])\b(?=(?:,| and| must| should| are| is))", lambda m: "\0" + m.group(1), raw); low = re.sub(r"\0([A-Z])|([A-Z])", lambda m: m.group(1) or m.group(2).lower(), low)
    if not ASK.search(raw) or len(raw) > 420 or re.search(r"probab", raw, re.I): return ""
    for f in (shapes, numbers, codes, paths, word, roles, split, seats, teams):
        T = Text(low); T.raw = raw
        try: r = f(T)
        except (ValueError, KeyError, IndexError, StopIteration): r = None
        if r:
            hit = [L for L, o in (options or {}).items() if (v := value(o)) is not None and abs(v - r[0]) < 1e-6 * max(1, r[0])]; return r[1] + (f", which is option {hit[0]}" if len(hit) == 1 else "")
    return ""

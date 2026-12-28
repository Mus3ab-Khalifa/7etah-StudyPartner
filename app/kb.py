"""Knowledge base: finds the same question in the answer keys, similar solved questions, and textbook passages."""
import collections, difflib, math, os, re, sqlite3, threading, unicodedata
import pages
from keysteps import answer_text

STOP = set("a an the is are was were be been of to that this these those which what following it its as and or by with for from at in on if then than will would can could".split())
QUERY_STOP = STOP | set("find calculate determine choose correct answer true false statement given question does do has have when how many much one two each all none above below figure shown".split())
_TR = str.maketrans({"−": "-", "–": "-", "—": "-", "’": "'", "‘": "'", "“": '"', "”": '"', "×": "x", "·": " ", "⋅": " ", "µ": "u", "μ": "u", "º": "°",
                     "ﬁ": "fi", "ﬂ": "fl", "∙": " ", "…": " ", "_": " ", "→": " -> ", "⇌": " <-> ", "⇄": " <-> "})
OPT = re.compile(r"(?:(?<=\s)|^)\(?([A-Ea-e])\s?[).\]:-]\)?\s*(?=\S)")


_SUPS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ", "0123456789+-n")


def sups(s): return re.sub("([⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿ]+)", lambda m: "^" + m.group(1).translate(_SUPS), s or "")


def norm(s):
    s = unicodedata.normalize("NFKC", sups(s).translate(_TR)).lower()
    s = re.sub(r"(?<=\d)[ ,](?=\d{3}\b)", "", s)
    return re.sub(r"\s+", " ", s).strip()


def in_order(ms):
    run = []
    for m in ms:
        if m.group(1).upper() == chr(65 + len(run)): run.append(m)
    return run


def labels(q, ms):
    """The option labels in this text. ms[0] is an "A"; the others should look like it: "A) … between a and b.  B) C. elegans …" """
    look = lambda m: (m.group(1).isupper(), re.search(r"[).\]:-]", m.group(0)[m.group(0).index(m.group(1)) + 1:]).group())
    own_line = lambda m: not q[:m.start()].split("\n")[-1].strip()
    run = in_order(ms); same = [m for m in ms if look(m) == look(ms[0])]
    # printed in two columns, options are read row by row: A) … D) … B) … E) … C) …
    if sorted(m.group(1).upper() for m in same) != [chr(65 + i) for i in range(len(same))] or not (look(ms[0])[1] == ")" or all(map(own_line, same[1:]))): same = in_order(same)
    return same if len(same) >= len(run) else run


def without_label(answer, letter):
    """"C — 8 days", "D (0.40 m)" -> the answer without its letter. Only the letter the key names is one: "CoCl2" and "Area = 8" stay whole."""
    return re.sub(rf"^\W*\(?{letter}(?:\s?[).:\]]+|\s*[—–-]+)?(?=[\s(]|$)\s*", "", answer, flags=re.I) if letter else answer.strip()


def split_options(q):
    """-> stem, {letter: option text}"""
    ms = list(OPT.finditer(q)); picked = in_order(ms)
    if len(picked) < 2: return q.strip(), {}
    # start from the last "A" that still has a full run after it, so an 'a.' in the stem is not mistaken for option A
    for i in range(len(ms) - 1, -1, -1):
        if ms[i].group(1).upper() == "A" and len(run := labels(q, ms[i:])) >= len(picked): picked = run; break
    m0, out = picked[0].start(), {}
    for i, m in enumerate(picked):
        t = q[m.end():picked[i + 1].start() if i + 1 < len(picked) else len(q)].strip(" \n.;,")
        if t.endswith(")") and t.count(")") > t.count("("):
            if t[-2:-1].upper() == chr(ord(m.group(1).upper()) + 1) and (len(t) == 2 or t[-3].isspace()): t = t[:-2].strip(" \n.;,")      # the next option has no text: "D) 25  E)"
            elif i + 1 == len(picked) and "(" in (q[m0 - 1:m0], q[m0:m0 + 1]): t = t[:-1].rstrip()                 # the whole list stood in brackets: "(A: …, D: 0.40 m)"
        out[m.group(1).upper()] = t
    return q[:m0].strip(), dict(sorted(out.items()))


FIG_LINE = re.compile(r"^[ \t]*(?:the[ \t]+)?(from before|figure|fig\.?|drawing|diagram|circuit|graph)(?:[ \t]+shows)?[ \t]*:[ \t]*(?P<said>.*(?:\n(?![ \t]*[(\[]?[A-Ea-e][).\]-])[^\n]+)*)", re.I | re.M)


def figure_line(text):
    """The student may add a line "Figure: …" or "From before: …" anywhere. -> the question with that line before its options, the question without it, and what the line says."""
    m = FIG_LINE.search(text or "")
    if not m: return text, text, ""
    end = m.end() if text[:m.start()].strip() else m.start("said") + len(m.group("said").split("\n")[0])      # as the first line, it ends where the question begins
    rest = (text[:m.start()].rstrip() + "\n" + text[end:].lstrip()).strip(); said = " ".join(text[m.start("said"):end].split())
    if not said: return rest, rest, ""
    stem, opts = split_options(rest); return stem + ("\nFrom before: " if m.group(1).lower() == "from before" else "\nFigure: ") + said + "".join(f"\n{L}) {t}" for L, t in opts.items()), rest, said


_ROMAN = {"lv": "iv", "vl": "vi", "vll": "vii", "lx": "ix"}


def toks(s):
    """Words and numbers. Screen readers confuse I, l and |, so (II), (ll) and (|l) count as the same Roman numeral."""
    out = re.findall(r"[a-zα-ωθ°√|]+|\d+(?:\.\d+)?", norm(s))
    return [t for t in ("i" * len(t) if re.fullmatch(r"[il|]{2,3}", t) else _ROMAN.get(t, t.replace("|", "")) for t in out) if t]


LEAD_NO = re.compile(r"^\s*(?:(?:Q|Question)\s*[.:#]?\s*\d{1,3}\s*[.):\-–]*|\(?\d{1,3}\s*[.)\-–:](?!\d))\s+(?=\S)", re.I)
LO_TAG = re.compile(r"\s*[\-–—|(\[]*\s*(?:LO\s*:?\s*)?\b[A-Z][A-Zl]\s?[.,]\s?2\s?[.,]\s?\d{2}\b[)\]]*")
def clean(s): return LO_TAG.sub("", LEAD_NO.sub("", s or "")).strip()
def stem_w(w): return w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
def content(s): return [stem_w(t) for t in toks(s) if t not in STOP]
def compact(s): return re.sub(r"[^a-z0-9α-ω+\-/^√.]", "", norm(s)).strip(".")


def strict(s, case=True):
    """Everything that can change the meaning of an option: letters, digits, operators, bars, inequality signs and case."""
    s = unicodedata.normalize("NFKC", sups(s).translate(_TR))
    if not case: s = s.lower()
    return re.sub(r"[\s.,;:'\"^]+", "", s)                      # a snip loses the raised position of a power: 10^-9 and 10-9 are the same here


def genotypes(s):
    """AaBb vs aabb, XHXh vs XhY: words whose meaning lives in the letter case."""
    return sorted(t for t in re.findall(r"(?<![A-Za-z])[A-Za-z]{2,8}(?![A-Za-z])", s or "")
                  if re.fullmatch(r"(?:([A-Za-z])(?i:\1))+", t) and t.lower() not in ("ee", "oo") and not re.fullmatch(r"[IiLl|]+", t) or re.fullmatch(r"X[A-Za-z]?(?:X[A-Za-z]?|Y)", t))


def signs(s):
    """Operators that sit next to a number or a one-letter variable, in order: x^2-3x+2 -> - +"""
    return re.findall(r"(?:(?<=\d)|(?<=[)|])|(?<=(?<![a-zα-ω])[a-zα-ω])|(?<=[=+\-*/(<>≤≥√|]))\s*([+\-/=<>≤≥√|])|(?<![a-z])([+\-√|<>≤≥])(?=\s*(?:\d|[a-zα-ω]\b|\())", norm(s).replace("^", ""))


class KB:
    def __init__(self, data):
        self.data = data
        self.path = os.path.join(data, "kb.sqlite")
        self.local = threading.local()
        self.src = {r[0]: r for r in self.db.execute("select id,name,path,subject,kind from src")}
        self.qmeta, self.qtopic = {}, {}
        for i, sub, kind, flag, topic in self.db.execute("select id,subject,kind,flag,topic from q"): self.qmeta[i] = (sub, kind, flag); self.qtopic[i] = topic or ""
        self.cmeta = {r[0]: (r[1], r[2]) for r in self.db.execute("select id,subject,tier from c")}
        self.vocab = dict(self.db.execute("select w,n from df"))              # in how many questions each word appears
        self.pages = pages.Pages(lambda: self.db)                             # the printed exam papers

    @property
    def db(self):
        if not hasattr(self.local, "db"):
            self.local.db = sqlite3.connect(f"file:{self.path.replace(os.sep, '/')}?mode=ro", uri=True, check_same_thread=False)
            self.local.db.row_factory = sqlite3.Row
        return self.local.db

    def question(self, i): return dict(self.db.execute("select * from q where id=?", (int(i),)).fetchone())
    def clash(self, i):
        """What another final's key says about the same question, when the two disagree."""
        r = self.db.execute("select * from clash where id=?", (int(i),)).fetchone(); return f"{r['exam']}, question {r['num']}, gives another answer: {r['answer'].rstrip('.')}." if r else ""
    def passage(self, i): return dict(self.db.execute("select * from c where id=?", (int(i),)).fetchone())

    def key(self, i):
        """What the answer key says about this question of the library -> (question row, letter, answer), or None if there is no answer to rely on"""
        r = self.question(i)
        if r["flag"] in (2, 3) or not r["answer"]: return None
        L = r["letter"]; return r, L, split_options(clean(r["question"]))[1].get(L, "") or answer_text(L, without_label(r["answer"].split("\n")[0], L))

    def printed(self, readings, img):
        """Was this snip cut from one of the student's own exam papers? Then the question is known by its place on the page, with its figure and everything.
        readings: the words that ocr.read found. -> (question row, letter, answer, True: surely the same print, False: almost the same, for the student to decide), or None"""
        for i, same, _, odd, *_ in self.pages.find(readings, img)[:1]:
            if same >= .5 and (k := self.key(i)): return *k, same >= .9 and odd == 0

    # ---------- the same question in an answer key ----------
    def _known(self, w): return self.db.execute("select 1 from vocab where w=?", (w,)).fetchone() is not None

    def _same_word(self, a, b):
        if a == b: return True
        # Accept a typo / OCR slip only: exactly one side is a real word (seen in the books), same first letter, similar length.
        # So increase/decrease, hypertonic/hypotonic, chloride/chlorate, critical/subcritical never count as "the same".
        if min(len(a), len(b)) < 5 or a[0] != b[0] or abs(len(a) - len(b)) > 1 or self._known(a) == self._known(b): return False
        for x, y in (("hyper", "hypo"), ("inter", "intra"), ("homo", "hetero"), ("micro", "macro")):
            if a.startswith((x, y)) and b.startswith((x, y)) and a.startswith(x) != b.startswith(x): return False
        return difflib.SequenceMatcher(None, a, b).ratio() >= 0.8

    def _same_stem(self, a, b):
        ta, tb = content(a), content(b)
        if not ta or not tb: return False
        if [t for t in ta if t[0].isdigit()] != [t for t in tb if t[0].isdigit()]: return False
        if genotypes(a) != genotypes(b) or signs(a) != signs(b): return False
        wa, wb = collections.Counter(t for t in ta if not t[0].isdigit()), collections.Counter(t for t in tb if not t[0].isdigit())
        da, dbb = list((wa - wb).elements()), list((wb - wa).elements())
        typo = {}
        for x in list(da):
            y = next((y for y in dbb if self._same_word(x, y)), None)
            if y is not None: da.remove(x); dbb.remove(y); typo[x] = y
        return not da and not dbb and [typo.get(t, t) for t in ta] == [typo.get(t, t) for t in tb]      # in the same order: "in the solution … in the vapor" is another question than "in the vapor … in the solution"

    def _wordy(self, a, b):
        if re.search(r"[√/^+=<>≤≥|\d]", norm(a) + norm(b)) or genotypes(a) != genotypes(b): return False
        ta, tb = content(a), content(b)
        return len(ta) == len(tb) and len(ta) > 0 and all(self._same_word(x, y) for x, y in zip(ta, tb))

    def _pick(self, opts, key_text, ref):
        """Letter in the user's option list that says exactly what the key's answer says; None if that is not unique."""
        for same in (lambda a, b: strict(a) == strict(b), lambda a, b: strict(a, False) == strict(b, False), self._wordy):
            c = [L for L, o in opts.items() if same(o, key_text)]
            if len(c) > 1: return None
            if c: return c[0] if sum(same(p, key_text) for p in ref.values()) <= 1 else None
        return None

    def _agree(self, g, h):
        """Two keys that say the same in other words: brackets, an extra word, or only the letter."""
        a, b = (set(re.findall(r"[^\W_]+", norm(x[2]))) for x in (g, h)); lone = min(len(strict(x[2], False)) for x in (g, h)) < 2
        return a <= b or b <= a if not lone and g[1] else g[0]["letter"] == h[0]["letter"] or a <= b or b <= a

    def match(self, text, exclude=None):
        """Return (question row, letter in the *user's* ordering, answer text) or None. Strict on purpose: numbers, wording
        and options must agree, because two test-bank questions can differ by one word and have different answers."""
        text = clean(text); stem, opts = split_options(text)
        ids = self._bm25_q(text, 40, exclude=exclude)
        hits = []
        for i in ids:
            r = self.question(i)
            if r["flag"] in (2, 3) or not r["answer"]: continue
            rs, ro = split_options(clean(r["question"]))
            if not self._same_stem(stem, rs): continue
            key_letter = r["letter"]
            key_text = ro.get(key_letter, "") or answer_text(key_letter, without_label(r["answer"].split("\n")[0], key_letter))
            if opts:
                user_letter = self._pick(opts, key_text, ro) if key_text else None
                if not user_letter: continue
                if ro and any(self._pick(ro, o, {}) is None for o in opts.values()): continue      # some option is different
                hits.append((r, user_letter, opts[user_letter]))
            else:
                if len(content(stem)) < 6: continue
                hits.append((r, "", key_text or key_letter or r["answer"]))
        if not hits: return None
        hits.sort(key=lambda h: (h[0]["kind"] != "exam", h[0]["flag"], not h[0]["solution"])); best = hits[0]; said = lambda h: strict(h[2], False)
        if len({said(h) for h in hits}) > 1:                               # two keys disagree: take what most finals say, and tell the student about the other one
            if best[0]["kind"] != "exam": return None                      # in a test bank it is more likely a different question
            hits = [h for h in hits if h[0]["kind"] == "exam"]; words = [h for h in hits if len(said(h)) > 1] or hits; best = max(words, key=lambda h: (sum(self._agree(h, g) for g in hits), -hits.index(h)))
            o = next((h for h in hits if not self._agree(h, best)), None)
            if o: best[0]["clash"] = f"{o[0]['exam']}, question {o[0]['num']}, gives another answer: {(o[1] + ') ' if o[1] else '') + o[2].strip().rstrip('.')}."
        return best

    def near(self, text, exclude=None, floor=.80):
        """The most similar question in the answer keys, for the student to confirm by eye. Never used as the answer by itself."""
        text = clean(text); stem, _ = split_options(text); a = collections.Counter(content(stem))
        if sum(a.values()) < 5: return None
        n = len(self.qmeta); w = lambda t: 1.6 if t[0].isdigit() else min(1.5, .25 + math.log(n / (1 + self.vocab.get(t, 0))) / 6); best = None
        for i in self._bm25_q(text, 25, exclude=exclude):
            r = self.question(i)
            if r["flag"] in (2, 3) or not r["answer"]: continue
            b = collections.Counter(content(split_options(clean(r["question"]))[0])); both = sum(w(t) * c for t, c in (a & b).items()); allw = sum(w(t) * c for t, c in (a | b).items())
            sc = both / allw if allw else 0
            if sc >= floor and (best is None or (sc, r["kind"] == "exam") > (best[0], best[1]["kind"] == "exam")): best = (sc, r)
        return best

    # ---------- search ----------
    def _terms(self, text, stop=QUERY_STOP, cap=24):
        seen = []
        for t in toks(text):
            if t not in stop and len(t) > 1 and t not in seen: seen.append(t)
        seen.sort(key=lambda t: self.vocab.get(stem_w(t), 0) or 10 ** 6)
        return " OR ".join('"' + t + '"' for t in seen[:cap])

    def _bm25_q(self, text, k, subject=None, exclude=None):
        m = self._terms(text)
        if not m: return []
        rows = self.db.execute("select rowid from qf where qf match ? order by bm25(qf,3.0,1.0,0.6) limit ?", (m, k * 4 if subject or exclude else k))
        out = [r[0] for r in rows]
        if subject: out = [i for i in out if self.qmeta[i][0] == subject]
        if exclude: out = [i for i in out if i not in exclude]
        return out[:k]

    def _bm25_c(self, text, k, subject=None):
        m = self._terms(text)
        if not m: return []
        out = [r[0] for r in self.db.execute("select rowid from cf where cf match ? order by bm25(cf,1.5,1.0) limit ?", (m, k * 4 if subject else k))]
        return ([i for i in out if self.cmeta[i][0] == subject] if subject else out)[:k]

    def search(self, text, subject=None, nq=4, nc=4, exclude=None):
        """Closest solved questions and textbook passages by their words -> (questions, passages, detected subject)."""
        exclude = exclude or set(); rank = lambda ids, weight: [(weight(i) / (30 + r), i) for r, i in enumerate(ids)]
        q = sorted(rank(self._bm25_q(text, 40, subject, exclude), lambda i: (1.35 if self.qmeta[i][1] == "exam" else 1.0) * {0: 1, 1: .8, 2: .6, 3: .3}[self.qmeta[i][2]]), reverse=True)
        c = sorted(rank(self._bm25_c(text, 30, subject), lambda i: {0: .5, 1: 1.1, 2: 1.0, 3: .8}[self.cmeta[i][1]]), reverse=True)
        votes, topic = collections.Counter(), collections.Counter()
        for s, i in q[:6]: votes[self.qmeta[i][0]] += s
        for s, i in c[:6]: votes[self.cmeta[i][0]] += s
        sub = subject or (votes.most_common(1)[0][0] if votes else None)
        for s, i in q[:12]: topic[self.qtopic[i]] += s if self.qtopic[i] else 0
        tot = sum(topic.values()) or 1                                        # neighbours vote: helpers from the likely subject and topic go first
        q = sorted(((s * (1 if self.qmeta[i][0] == sub else .35) * (1 + topic[self.qtopic[i]] / tot), i) for s, i in q), reverse=True); c = sorted(((s * (1 if self.cmeta[i][0] == sub else .5), i) for s, i in c), reverse=True)
        qs, seen, cs, used = [], set(), [], collections.Counter()
        for s, i in q:
            r = self.question(i); k = compact(split_options(r["question"])[0])[:120]
            if k in seen: continue
            seen.add(k); r["score"] = s; qs.append(r)
            if len(qs) >= nq: break
        for s, i in c:
            r = self.passage(i)
            if used[(r["src"], r["page"])] or used[r["src"]] >= 2: continue
            used[(r["src"], r["page"])] += 1; used[r["src"]] += 1; r["score"] = s; r["source"] = self.src[r["src"]][1]; cs.append(r)
            if len(cs) >= nc: break
        return qs, cs, sub

    def excerpt(self, t, query, n=420):
        """The stretch of a passage (whole sentences, at most n letters) that has most of the question's rare words in it."""
        t = re.sub(r"\s+", " ", t).strip(); parts = [p for p in re.split(r"(?<=[.!?;:])\s+", t) if p]; q = set(content(query)); big = len(self.qmeta); w = {x: math.log(big / (1 + self.vocab.get(x, 0))) for x in q if not x[0].isdigit()}
        have = [{x for x in content(p) if x in w} for p in parts]; best = (-1, 0, 1)
        for i in range(len(parts)):
            size, got = 0, set()
            for j in range(i, len(parts)):
                size += len(parts[j]) + 1
                if size > n and j > i: break
                got |= have[j]; s = sum(w[x] for x in got) - .002 * size
                if s > best[0]: best = (s, i, j + 1)
        s = " ".join(parts[best[1]:best[2]]); return ("… " if best[1] else "") + (s if len(s) <= n + 40 else s[:n].rsplit(" ", 1)[0] + " …")

    def source_file(self, sid):
        p = self.src[sid][2]
        return p if os.path.isabs(p) else os.path.join(self.data, p)

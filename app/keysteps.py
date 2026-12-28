"""Turns the written solution in an answer key into clear numbered steps. Plain code, instant, no AI.
The key's own words are kept; only spacing, broken symbols and the split into steps are ours."""
import re, unicodedata

ABBR = re.compile(r"(?:\b(?:e\.g|i\.e|vs|approx|Fig|fig|Eq|eq|no|No|St|Dr|etc|al|cf|ch|Ch)|\b[A-Z]|\b\d)\.$")


def neat(t):
    """Repair what the PDF did to the text: maths letters, accents before their letter, glued minus signs and arrows, broken lines."""
    t = re.sub(r"([\u20d7\u0302])\1+", r"\1", t or ""); t = re.sub(r"(?<=[a-z]{2})(?=[\u20d7\u0302]?\s?[\U0001d434-\U0001d467])", " ", t)
    t = re.sub(r"([\u20d7\u0302])\s*([\U0001d400-\U0001d7ff])", r"\2\1", t)                  # the finals print an arrow or hat before its (mathematical) letter, the test banks after it
    t = re.sub(r"(?<=[\U0001d434-\U0001d467])(?=[a-z]{2})", " ", t)
    t = "".join(unicodedata.normalize("NFKC", c) if 0x1D400 <= ord(c) <= 0x1D7FF else c for c in t)
    t = re.sub(r"(?<![A-Za-z\u20d7\u0302])([\u20d7\u0302])\s*([A-Za-z])", r"\2\1", t)
    t = re.sub(r"[ \t]*\n[ \t]*(?=[-•]\s|\d{1,2}[.)]\s)", "\x00", t); t = re.sub(r"\s+", " ", t).replace("\x00", "\n")
    t = re.sub(r"(?<=[\w)\]₀-₉⁰-⁹²³¹′’}°%]) ([−–])(?=[\w(\[√])", r" \1 ", t)                     # "d −x" -> "d − x"
    t = re.sub(r"\s*(?:⟹|=>|⟶)\s*", " ⇒ ", t); t = re.sub(r"\s*([→⇌⇒≈∩∪])\s*", r" \1 ", t); t = re.sub(r"\s+•\s+", "\n- ", t); t = re.sub(r"(?<=[A-Za-z])[’'](?=\s*[=:]|\s*$)", "′", t)
    t = re.sub(r"(?<=[ₐ-ₜᵢᵣᵤᵥⱼ])(?=[a-z]{3,}\b)", " ", t); t = re.sub(r"(?<=[\w)²³]) +(?=[,;](?:\s|$))|(?<=[\w)²³%°⁻⁺|}\]])(?<!\b[A-Za-z]) +(?=\.(?:\s+[A-Z0-9(-]|\s*$))", "", t)
    t = re.sub(r"\((?:garbled|printed options|read from the page|no legible)[^)]*\)", "", t, flags=re.I)
    return t.replace("$", "﹩").replace("*", "∗").strip()


# The key's author sometimes talks about the scan or another question. Only those words go; the reasoning around them stays.
PHRASE = re.compile(r"\b(?:as (?:explained|shown|discussed|noted) (?:above|earlier|before|in Q\d+),?\s*)|\s*\((?:same|see|cf|as in|matches|tested in)[^()]*\bQ\s?\d+[^()]*\)|\s*,?\s*(?:and |which )?(?:independently |re-?check(?:ed)? |freshly )*re-?computed\b[^.]*\.?(?=\s|$)"
                    r"|\s*[,;—–-]*\s*(?:and |which |this )?(?:exactly )?match(?:es|ing|ed)? (?:exactly )?(?:the |this )?(?:sheet|key|printed|handwritten|marked)[^.]*\.?(?=\s|$)", re.I)
REMARK = re.compile(r"\bBaya\b|legible|garbled|hand-?written|high confidence|\bOCR\b|transcri(?:bed|ption) (?:from|error)|original source|source (?:figure|scan)|\bscan(?:ned|s)?\b|verify against|printed (?:key|sheet|option)|answer key|the sheet[’']s", re.I)


def _sentences(t):
    out, cur = [], ""
    for bit in re.split(r"(?<=[.;!?])\s+(?=[A-Z(“\"⁰-⁹₀-₉ΔμρλΣ0-9])|\n+", t):
        cur = (cur + " " + bit).strip() if cur else bit.strip()
        if cur and not ABBR.search(cur) and cur.count("(") <= cur.count(")"): out.append(cur); cur = ""
    if cur: out.append(cur)
    return out


def _cap(t):
    """A sentence starts with a capital letter, a formula does not: "mg sin θ" is not magnesium, "f(0) = 8" not F(0)."""
    m = re.match(r"(?![a-z],)([a-z]+)(?=[ ,:-])(?! ?[·×^(])", t)
    return t[:1].upper() + t[1:] if m and (len(m.group(1)) > 3 or m.group(1) in SMALL) and not (len(m.group(1)) < 4 and re.match(r"[a-z]+ [=<>≈]", t)) else t


SMALL = set("a is in it so to as at by if no of on or we an be do the for and not but use its let are any all one two has can how why who now add due see non low".split())


def _own(t):
    """The solution itself, without remarks about the scan."""
    t = PHRASE.sub("", t or "").strip(); xs = _sentences(t)
    keep = [x for x in xs if not (REMARK.search(x) and " = " not in x)]
    return _cap(" ".join(keep).strip())


UNIT = r"(?:[NJWAVKMCFTLΩhmsg]|kg·wt|kg|km|cm|mm|nm|mol|min|torr|atm|rad|eV|MeV|Pa|kPa|Hz|m/s²?|m²|km/h|g/mol|mol/L|mol/kg|M/s|M/min|kW|kWh|kJ|mA|mV|mT|[μµnp][FCJA]|mL|°C|units|years|days|ways)"
RUNON = re.compile(r"([=≈≠<>≤≥∝→] ?(?:(?![a-z]{4,}| - )[^=≈;:]){0,70}?(?:[\d)\]²³⁰-⁹₀-₉ⁿ%°πΩ\u20d7\u0302]|(?<=[\d⁰-⁹)] )" + UNIT + r"|(?<=[=≈] )[A-Z])(?: \([^()]{2,80}\))?) (?=(?!(?:Newton|Joule|Watt|Volt|Amp|Ampere|Kelvin|Coulomb|Celsius|Pascal|Tesla|Hertz|Ohm|Farad)s?\b)(?:[A-Z][a-z]{2,}|So|By|At|In|If|As|It|We|On)(?:[ :,]|$))")      # "= 10 N Force from q₂ …": the full stop is missing in the file


def split(sol):
    """-> list of steps: numbered or bulleted parts if the key has them, otherwise groups of sentences."""
    t = neat(sol); t = re.sub(r"[\s,;]*(?:\b(?:hence|so|therefore|thus|making),? )?(?:the )?(?:most complete,? ?(?:and )?)?(?:correct |best |right )?answer(?: is)?\s*[:=]?\s*\(?[A-E]\)?\s*\.?\s*$", "", t, flags=re.I)
    t = re.sub(r"\s*\b(?:final )?answer\s*[:=]\s*\(?[A-E]\)?\s*[—–:.-]\s*[^.]{1,90}\.?\s*$", "", t, flags=re.I) if len(t) > 60 else t
    if not t: return []
    marks = [int(x) for x in re.findall(r"\bStep (\d{1,2})\s*[—–:.]", t)]
    steps = len(marks) > 1 and marks == list(range(1, len(marks) + 1))
    if steps: t = re.sub(r"\bStep (\d{1,2})\s*[—–:.]\s*", r"\1. ", t)
    t = RUNON.sub(r"\1\n", t); run = []
    for m in re.finditer(r"(?:^|(?<=\s))(\d{1,2})[.)]\s+(?=\S)", t):
        a = t[run[-1].end() if run else 0:m.start()]
        if int(m.group(1)) == len(run) + 1 and a.count("(") <= a.count(")") and not re.search(r"[=+−–×·/≈<>]\s*$", a): run.append(m)          # the 3) of C(11, 3) and the 2. of "= x − 2." are not step numbers
    listed = len(run) >= 2 and (steps or run[0].start() < 60); cut = next((m for m in CHECK.finditer(t, 40) if not listed or m.start() > run[-1].end()), None); tail = _own(t[cut.end():]) if cut else ""; t = t[:cut.start()] if cut else t      # "... Check: ..." to the end is one check, not some more steps
    if listed:
        head = t[:run[0].start()].strip(" :"); parts = [t[m.end():(run[i + 1].start() if i + 1 < len(run) else len(t))].strip() for i, m in enumerate(run)]
        parts = ([head] if len(head) > 25 else []) + parts
    else:
        t = BULLET.sub("\n- ", t)
        if t.startswith("- "): t = re.sub(r"(?<=[\w)²³%.]) - (?=[A-Za-zΔ][\w ()₀-₉,]{0,40} = )", "\n- ", t)
        b = [x.strip() for x in re.split(r"(?:^|\n)[-•] ", t) if x.strip()]
        parts = b if len(b) >= 2 and re.match(r"\s*[-•] ", t) else _group(_sentences(t))
    parts = [y for x in parts for z in re.split(r"(?<!Final)(?<=[\w.)⁰-⁹₀-₉²³])\s+(?=(?:Final )?[Aa]nswer\s*:)", x) for y in _equations(z)]
    parts = [x for x in parts if not re.match(r"(?:final )?answer\s*[:=—–-]", x, re.I)] or parts
    kept = [y for y in ("\n".join(z for z in (_own(l) for l in x.split("\n")) if z) for x in parts) if len(y) > 3]; parts = kept or parts
    parts = _lists(parts)
    while len(parts) > 7:                                                    # never more than seven steps: join the shortest neighbours
        i = min(range(len(parts) - 1), key=lambda i: len(parts[i]) + len(parts[i + 1])); parts[i:i + 2] = [parts[i] + "\n" + parts[i + 1]]
    return ["\n".join(l if l.startswith("- ") else _chain(l) for l in BULLET.sub("\n- ", p).split("\n")) for p in parts] + ([tail] if tail else [])


LABEL = re.compile(r"(?:quick |sanity |numerical |cross-?|dimension\w* )?(?:check|verif\w+)\b\s*(?:\(([^()]*)\))?\s*[:=—–-]?\s*", re.I)
CHECK = re.compile(r"\s+(?=(?:(?:Quick|Sanity|Numerical|Dimension\w*) |Cross-?)?[Cc]heck(?: \([^()]{3,60}\))?\s*:\s)")


INTRO = re.compile(r"(?<=[.)])\s+(?=[A-Z][^.\n:]{3,60}:(?:\s+- |$))")                             # "… = 1/2. Test each pair: - A,B: …"
AFTER = re.compile(r"(?<=\))\s+(?=[A-Z][\w₀-₉]* [a-z(].{30})|(?<=[\w)²³%.])\s+(?=(?:Order|Ranking|Comparing|Overall|So|Thus|Hence|Therefore)\b[ :,])")


def _lists(parts):
    """An introduction such as "Compare each one:" keeps its list; what is said after the last item becomes the next step."""
    parts = [y for x in parts for y in INTRO.split(BULLET.sub("\n- ", x).strip())]; i = 0
    while i < len(parts) - 1:
        a, b = parts[i], parts[i + 1]
        if a.endswith(":") or (b.startswith("- ") and re.search(r":\s+- ", a) and len(a) + len(b) < 800): parts[i:i + 2] = [a + "\n" + b]
        else: i += 1
    for k in range(len(parts) - 1, -1, -1):
        j = parts[k].rfind("\n- "); m = AFTER.search(parts[k], j + 16) if j > 0 else None
        if m: parts[k:k + 1] = [parts[k][:m.start()], parts[k][m.end():]]
    return parts


def _group(s):
    """Very short sentences read better with their neighbour."""
    out = []
    for x in s:
        if out and (len(out[-1]) < 55 or len(x) < 28) and len(out[-1]) + len(x) < 210: out[-1] += ("\n" if not re.search(r"[.;:,!?…][”\")]?$", out[-1]) or " = " in x[:40] and not WORDS.search(x[:x.index(" = ")]) else " ") + x
        else: out.append(x)
    return out


BULLET = re.compile(r"(?:(?<=[.:;)])\s*|(?<=[.:;)] )|(?<=[\w²³°⁺⁻] ))[-•] (?=[A-Z(“\"ρμπλθτσ]|[a-z]{4,}|(?<=[.:;)] - )[a-z])(?![A-Z]\)(?! ))")           # the keys write minus as −, so a plain " - " starts a list item
NAME = r"(?:[A-ZΔΣΦ][\w₀-₉′ₐ-ₜ]{0,5}(?:/[A-ZΔ]\w{0,3})?|[A-Za-zμρλθωφτΔ]_[A-Za-z0-9₀-₉]{1,8}|[a-zμρλθωφτ][₀-₉′²ₐ-ₜ⁰-⁹]{0,3}|[2-9][a-zA-Z]?[ⁿ₀-₉ˣ])"
LHS = r"(?:" + NAME + r"(?:[·/]" + NAME + r"){0,3}|√\([^()=]{1,24}\)|%? ?[A-Z][a-z]+ [a-z]+)"
UNITS = set("cm mm km nm kg mg mol rad ms min atm eV keV lb hr sec torr bar".split())
NEWEQ = re.compile(r"(?<=[\d)%°²³⁰-⁹₀-₉a-zA-Z.])(?<!\d(?= [msNJKgVACWTFHLM] = ))\s+(?=" + LHS + r" = )")
WORDS = re.compile(r"[A-Za-z]{4,}")


def _equations(p):
    """Two or more separate calculations printed on one line become separate steps."""
    if p.count(" = ") < 3 or "\n" in p: return [p]
    bits = []
    for x in NEWEQ.split(p):                                                 # "... proportional to V², and P = I²R": still the same sentence
        w = re.search(r"(?<![\w/·.])([a-z]{2,}|If|As|At|For|So|Let|Since|Then|When|With|Where|Thus|Hence|Here|And|But)$", bits[-1]) if bits else None
        if w and w.group(1) not in UNITS: bits[-1] += " " + x
        else: bits.append(x)
    if len(bits) < 2 or sum(x.count(" = ") > 0 for x in bits) < 2: return [p]
    out = [bits[0]]
    for x in bits[1:]:
        if out[-1].count(" = ") == 0 or len(out[-1]) < 24 or (len(x) < 24 and x.count(" = ") == 1): out[-1] += ("\n" if " = " in out[-1] else " ") + x
        else: out.append(x)
    return out


def _chain(x):
    """a = b = c = d: one move per line. Only when nothing but maths stands between the signs."""
    if x.count(" ⇒ ") >= 2 or (" ⇒ " in x and len(x) > 60): return "\n".join(("⇒ " if i else "") + y.strip() for i, y in enumerate(x.split(" ⇒ ")))
    y = x.split(" → ")
    if len(y) > 1 and len(x) > 44 and all("=" in re.split(r"[.;:] ", z)[-1] for z in y[:-1]) and all(re.match(r"(?:[^.;:=]|\.\d){1,60}=", z) for z in y[1:]): return "\n→ ".join(z.strip() for z in y)                  # "2S = −3 → S = −1.5": one conclusion per line. A reaction has no = before its arrow
    bits = re.split(r" ([=≈]) ", x); mid = bits[2:-1:2]
    if len(bits) < 7 or len(x) < 44 or any(WORDS.search(m) or re.search(r"[.;:→⇒] | (?:vs|and|or|so|is|to) |, [^,()]{1,12}$", m) for m in mid): return x                    # "N = 100, I = 0.08 A, B = 4 T" is a list of values
    return bits[0] + f" {bits[1]} " + bits[2] + "".join(f"\n{bits[i]} {bits[i + 1]}" for i in range(3, len(bits), 2))


DOUBT = r"(?:confidence|flagged|disagreement note|hand-?written key)"                       # the window itself says when a key is uncertain, so these words of its author are not needed


def answer_text(letter, a):
    """The answer in the key's own words, without what its author says about the scan or about being sure. "" when only the letter is left."""
    a = neat(a)
    a = re.sub(rf"\s*(?:[—–-]+\s*)?\((?:[^()]|\([^()]*\))*\b{DOUBT}\b(?:[^()]|\([^()]*\))*\)", "", a, flags=re.I)                 # "0.18 W (low confidence — see note)"
    a = re.sub(r"\s*(?:[—–-]+\s*)?\bflagged\b[^.]*\bconfidence\b.*$|^flagged\s*[—–:-]+\s*|\s*\(marked by student:[^()]*\)|\s*;?\s*please verify\b[^.]*\.?", "", a, flags=re.I)
    a = re.sub(r"\s*(?:[—–;,]\s*)?\bsee note\b(?: (?:below|above|on confidence))?", "", a, flags=re.I); a = re.sub(r"^\s*[—–]\s+(?=[A-Za-z(])", "", a).strip()
    m = re.fullmatch(r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)", a); a = m.group(1) if m else a
    return _cap(_own(a) or a) if " " in a else _own(a) or a


def shown(letter, a):
    """"C) 8 days", or only "C" when the key says no more."""
    a = answer_text(letter, a); return f"{letter}) {a}" if letter and a and a != letter else letter or a


def build(concept, solution, note, letter, answer):
    """-> the same layout the AI uses, or "" when the key has nothing to explain with."""
    if len(solution or "") < 25: return ""
    idea, parts, note = BULLET.sub("\n- ", _own(neat(concept))), split(solution), BULLET.sub("\n- ", _own(neat(note)))
    if not parts: return ""
    md = [f"**Idea:** {idea}"] if idea else []
    md += [f"### Step {i}\n{p}" for i, p in enumerate(parts, 1)]
    check = next((i for i, p in enumerate(parts) if i and LABEL.match(p)), None)
    if check: c = parts.pop(check); md = [x for x in md[:1] if x.startswith("**Idea")] + [f"### Step {i}\n{p}" for i, p in enumerate(parts, 1)]; m = LABEL.match(c); check = (m.group(1) + ": " if m.group(1) else "") + c[m.end():]
    md.append(f"### Answer\n**{shown(letter, answer)}**")
    if check: md.append(f"**Check:** {_cap(check)}")
    if len(note) > 20: md.append(f"**Watch out:** {note}")
    return "\n\n".join(md)

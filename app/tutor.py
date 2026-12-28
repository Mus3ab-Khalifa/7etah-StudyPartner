"""The tutor. The lightest thing that gives a right answer always goes first.
1. The same question is in an answer key with a written solution -> its steps are shown at once. No AI.
2. The same question is in a test bank that only has the letter  -> the answer is shown at once and the AI writes the steps to it.
3. A new question -> the AI solves it with the closest solved question beside it, and every line of arithmetic is checked while it is being written.
4. A picture -> if it was cut from one of the student's own exam papers, the printed page is recognised, figure and all, and 1 or 2 follows. Otherwise the AI looks at the picture itself.
   The text reader of Windows also reads it, but only to find the question in the library: what it misreads never reaches the AI.
"""
import hashlib, math, os, re, threading, time
import algebra, chance, checkwork, counting, crib, exact, given, keysteps, relations, particles, scaling, unknown, visual, whatif
from kb import KB, figure_line, split_options
from los import LOS
from server import MARK

SYSTEM = r"""You are 7etah, a tutor for Grade 11 STEM students. Solve each question step by step so that a stuck student understands every move. Use simple English and short sentences.

Layout of every answer, nothing before or after it:
**Given:** the values from the question, with units (only when there are values)
**Idea:** the one principle that solves it, in one sentence
### Step 1: short title
### Step 2: short title
### Answer
**the option letter and its text, or the result with its unit**
**Watch out:** the mistake students make most often here

Rules:
- 2 to 4 steps, each at most 3 short lines. One calculation per line: formula, numbers, result with unit. Keep formulas plain: no \mathbf, \vec or \left.
- Before using a formula, make sure it fits this exact situation. Convert units first. Take care with signs, powers and what is really asked.
- Concept question: Step 1 explains the concept, Step 2 says in a few words why each wrong option is wrong.
- With options, the Answer line must start with the letter. If no option fits your result, say so; never bend the working to fit.
- Every question is a new one: never reuse numbers, letters or sentences from an earlier question or from the notes.
- Friction: find N from all the vertical forces first (N = 0 means no friction). A body that stays at rest feels only the friction it needs, never more than μN.
- If a figure or value you need is missing, say exactly what is missing.
- If the student writes in Arabic, explain in Arabic and keep the headings in English."""

# Two answers in the right layout, shown as an earlier part of the conversation. (Inside the instructions, the AI once copied the example instead of answering.)
EXAMPLES = [("user", """Question:
A 2 kg box moving at 3 m/s on a level floor is stopped by friction (coefficient 0.25). How far does it slide?
A) 0.92 m B) 1.84 m C) 3.67 m D) 4.90 m"""),
("assistant", r"""**Given:** $m = 2\ \text{kg}$, $v = 3\ \text{m/s}$, $\mu = 0.25$
**Idea:** Friction is the only force doing work, so all the kinetic energy is lost to friction.

### Step 1: Find the kinetic energy
$KE = \frac{1}{2}mv^2 = \frac{1}{2}(2)(3)^2 = 9\ \text{J}$

### Step 2: Find the friction force
The floor is level, so $N = mg$.
$f = \mu m g = 0.25(2)(9.8) = 4.9\ \text{N}$

### Step 3: Set the work of friction equal to the energy
$d = \frac{KE}{f} = \frac{9}{4.9} = 1.84\ \text{m}$

### Answer
**B) 1.84 m**

**Watch out:** Square only the speed, not the mass."""),
("user", """Question:
Most of the ATP in an animal cell is made in the:
A) ribosome B) Golgi body C) mitochondrion D) lysosome"""),
("assistant", """**Idea:** ATP is made where cellular respiration finishes.

### Step 1: Recall where the energy is released
Respiration breaks glucose down in stages. The last stages release most of the energy, and they happen in the mitochondrion.

### Step 2: Rule out the other options
A) The ribosome builds proteins.
B) The Golgi body packs and sends proteins.
D) The lysosome digests waste.

### Answer
**C) mitochondrion**

**Watch out:** Glycolysis also makes ATP outside the mitochondrion, but only a little.""")]

FINAL = re.compile(r"(?im)^\s*(?:#+\s*|\*\*)?(?:final\s+)?answer\b\s*:?\s*(?:\*\*)?\s*:?\s*(.*(?:\n+(?!\s*(?:\*\*(?:Check|Watch)|#)).*)?)")
FIGURE = re.compile(r"\b(?:figure|graph|diagram|picture|circuit shown|shown (?:above|below|here|in)|as shown|opposite|the (?:above|following) (?:curve|circuit|map))\b", re.I)
_OF = r"(?! of (?:the )?(?:function |curve |equation |line )?[a-zA-Z0-9(|√−-]{1,3}(?![a-zA-Z]))"                                  # "the graph of f(x) = x²" says everything
REFERS = re.compile(rf"\b(?:the|this|these) (?:(?:two|three|four|given|following|opposite|above|attached|accompanying|adjacent) )?(?:figures?|graphs?|diagrams?|pictures?|photos?|drawings?|sketch|charts?|pedigree|cladogram)\b{_OF}|\b(?:following|opposite|given|attached|adjacent|accompanying) (?:[\w-]+ ){{0,2}}?(?:figures?|graphs?|diagrams?|pictures?|pedigree|cladogram)\b{_OF}|\b(?:following|opposite|given|attached|adjacent|accompanying) (?:electric(?:al)? |simple )?(?:curve|map|circuit|network|setup)\b"
                    r"|\b(?:shown|illustrated|pictured|drawn|marked|labell?ed) (?:above|below|here|opposite|in the)|\bas shown\b|\b(?:circuit|graph|diagram|curve|map|network|apparatus|system|loop|field|wires?|charges?|forces?|blocks?|structure|molecule|cell|process) (?:is |are )?(?:shown|pictured)\b|\bfig(?:ure|\.)?\s?\d|\((?:use|see|refer)[^)]*(?:figure|graph|curve|diagram)", re.I)
LABELS = re.compile(r"\b[Ww]hich (?:number|letter|point|label|region|curve|line|part|arrow)|\blabell?ed|\bmarked|\b(?:points?|regions?|structures?|parts?|lines?|curves?|process|taxon|letters?|numbers?|arrows?|zones?) \(?(?:[A-Z]|\d)\)?(?![\w.])")


def needs_figure(text, opts):
    """The question points at a drawing and does not say enough without it. Then the student is asked, because the AI would invent the missing part."""
    stem = split_options(text)[0] if opts else text; there = bool(REFERS.search(stem))
    if there and re.search(r"\bcircuit|\bresist|\bcapacitors?\b|\bbulbs?\b", stem, re.I): return not re.search(r"\b(?:series|parallel)\b", stem, re.I)
    if len(re.findall(r"(?<![\w.])\d[\d.,]*\s?-?\s?(?:×\s?10|[°%Ωμµ]|[a-zA-Z]{1,3}\b)", stem)) > 1: return False
    if FIGURE.search(stem) and LABELS.search(stem): return True
    return there and not re.search(r"(?:figure|diagram|graph|picture|map|chart) (?:shows|illustrates|represents|depicts|describes) (?:[^\s.?]+ ){6,}|(?:figure|diagram|graph|picture|map|chart)[^.?()]{0,40}\((?:[^\s()]+ ){6,}", stem, re.I)                 # put into words already


_THING = r"(?:questions?|problems?|parts?|figures?|graphs?|curves?|tables?|examples?|experiments?|reactions?|exercises?|cases?|equations?|items?|diagrams?|data|circuits?|statements?|information|passages?|scenarios?|situations?|results?|answers?|setups?)"
EARLIER = re.compile(rf"\b(?:the|this|that|its|your) (?:previous|preceding|earlier|prior) (?:[\w-]+ ){{0,2}}?{_THING}\b|\b(?:in|of|from|to|as|with|using|see|by|and|after) (?:questions?|problems?|items?|exercises?|examples?|parts?) \(?(?:no\.? ?)?(\d{{1,3}}|[a-h])\b\)?(?!\.\d)"
                     r"|\b(?:results?|answers?|values?|setup|found|calculated) (?:of|from|in|to|as) Q\.? ?(\d{1,3})\b|\bthis (?:person|student|family|patient|man|woman|boy|girl|child|couple|player|customer|worker)\b", re.I)
LACKS = re.compile(r"\b(?:cannot|can't|can’t|can not|could not) be (?:determined|found|calculated|solved|answered|worked out)\b|\bmissing\b|\bnot (?:given|provided|stated|enough (?:information|data))\b|\binsufficient\b", re.I)
PEOPLE = re.compile(r"\b(?:persons?|people|students?|someone|somebody|m[ae]n|wom[ae]n|boys?|girls?|child(?:ren)?|patients?|famil(?:y|ies)|individuals?|readers?|workers?|customers?|drivers?|players?|couples?|teams?|who)\b", re.I)


def earlier(text, opts):
    """What the question borrows from an earlier one ("this person", "the previous graph", "part (a)") without saying it. Then the student is asked as well."""
    stem = split_options(text)[0] if opts else text
    for m in EARLIER.finditer(stem):
        old, said, mark = stem[:m.start()], m.group(), m.group(1) or m.group(2)
        if len(re.findall(r"\d[\d.,]*", old)) > 2: continue                                       # it has values of its own
        if mark and re.search(rf"(?:^|[\s(]){mark}\s?[).:]", old, re.I): continue                 # that part was copied along
        if said.lower().startswith("this ") and not re.search("previous|preceding|earlier|prior", said, re.I) and PEOPLE.search(old): continue
        if not mark and re.search(rf"\b{re.escape(said.split()[-1].rstrip('s'))}s?\b", old, re.I): continue
        return " ".join(said.split())
    return ""


BARE = re.compile(r"^\W*(?:(?:\(?\d{1,3}[.)]|Q\.? ?\d{1,3}[.):]?|question \d{1,3}[.:]?)\s*)?(?:(?:please )?(?:find|calculate|determine|compute|work out|solve for)|what (?:is|was|were|will be|would be|must be)|how (?:much|many|long|far|fast|high))\b(?=[^.?:;]*\b(?:accelerations?|velocity|speed|mass|weight|tension|force|volume|pressure|temperature|concentration|molarity|molality|ph|poh|rate constant|probability|percentage|resistance|current|voltage|potential difference|charge|energy|work|power|height|distance|displacement|time|period|frequency|wavelength|moles?|momentum|impulse|students|people|persons)\b)"
                  r"(?=[^.?:;]*\b(?:the|this|that|its) (?:[\w-]+ ){0,2}?(?:block|box|crate|car|truck|ball|object|body|particle|stone|projectile|string|rope|cable|spring|gas|sample|solution|mixture|reaction|decomposition|trait|population|wire|resistor|circuit|battery|students?|person|people|exams?|sum|resultant|flask|container|piston|rate constant)\b)[^.?:;]*[.?:]?\s*$", re.I)
NOT_BARE = re.compile(r"\b(?:called|normal|gravity|friction|means?|meant|units?|formula|symbol|depends?|caused?|direction|types?|kinds?|named?|why|proportional|equal|same|twice|double[ds]?|half|halved|tripled?|pure|neutral|free|fall(?:s|ing)?|rest|always|never|constant (?:speed|velocity)|maximum|minimum|measured?|used to|instrument|terms of|between|versus|when|if|during|after|before|while|without|zero|function|role|effect|affects?|happens?)\b|[=²³√πθλμρω]|\b[a-zA-Z]\b(?<![aAI])", re.I)


def no_values(text, opts):
    """ "What is the acceleration of the block?" and nothing else: the numbers stood somewhere else."""
    stem = split_options(text)[0] if opts else text; words = stem.split()
    return len(words) <= 12 and bool(BARE.match(stem)) and not NOT_BARE.search(stem) and not re.search(r"\d", re.sub(r"^\W*(?:Q\.? ?|question )?\d{1,3}[.):]", "", stem, flags=re.I)) and not any(w.lower().strip(".,?") in given.WORDS for w in words)


LABEL = re.compile(r"[\s*($\\{]*(?:(?i:option|choice)\s+)?(?:([A-E])(?=\s*(?:[).:*,$}\]–—-]|$))|([a-e])(?=\s*[).:]))", re.M)


def final_letter(text, options=None):
    """The option letter in the Answer section: "B) 4 N", "b) Decreases", or the option's own words."""
    for m in reversed(list(FINAL.finditer(text))):
        line = m.group(1).replace("\\text{", "{").replace("\\mathbf{", "{")
        k = LABEL.match(line)                                                                  # "b) C > B > A > D" is answer B: the letter in front counts, not the last one of a ranking
        if k: return (k.group(1) or k.group(2)).upper()
        k = re.search(r"[\s*($\\{]([A-Ea-e])\s*\)", line) if line.count(">") > 1 or line.count("<") > 1 else re.search(r"(?:^|[\s*($\\{])(?:option\s+)?([A-E])(?=\s*(?:[).:*,$}–—-]|$))", line) or re.search(r"(?i:option|answer is|choice|letter)\s*\**([A-E])\b", line) or re.search(r"(?:^|[\s*($\\{])([a-e])(?=[).:])", line)
        if k: return k.group(1).upper()
        if options:
            said = re.sub(r"\W+", "", line.lower()); same = [L for L, t in options.items() if said and re.sub(r"\W+", "", t.lower()) == said]
            if len(same) == 1: return same[0]
    return ""


def chain(s):
    """A ranking such as "glucose (1) > CH₃COOH > NaCl" as a list from the largest to the smallest."""
    s = re.sub(r"\((?!aq|s\)|l\)|g\))[^()]*\)|\\(?:text|mathrm|mathbf|ce|,|;|!)|[{}$*_\s]", "", s.replace("\\gt", ">").replace("\\lt", "<").replace("&gt;", ">").replace("&lt;", "<")).translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")).lower().strip(".,;:")
    up, down = s.count("<"), s.count(">"); items = re.split(r"[<>]", s)
    return [] if up and down or up + down < 2 or "=" in s or not all(items) else items[::-1] if up else items


def ranked(text, options):
    """The option that states the same ranking as the last one worked out in the steps, or ''."""
    want = {L: chain(o) for L, o in options.items()}
    if len(want) < 2 or not all(want.values()) or len({tuple(sorted(c)) for c in want.values()}) > 1: return ""
    steps = re.split(r"(?m)^\s*(?:#+\s*|\*\*)Answer", text)[0].rsplit("### Step", 1)[-1]; found = [c for line in steps.split("\n") for part in re.split(r":\s", line) if (c := chain(part)) and sorted(c) == sorted(next(iter(want.values())))]
    hit = [L for L, c in want.items() if found and c == found[-1] and all(f == found[-1] for f in found)]; return hit[0] if len(hit) == 1 else ""


def settle(text, options):
    """The answer line has to name the option it quotes. A lone letter gets its text, a lone text gets its letter, and "B) 5 N" becomes "D) 5 N" when 5 N is option D."""
    ms = list(FINAL.finditer(text)); L = final_letter(text, options)
    if not ms or not options or not L or L not in options: return text
    m = ms[-1]; line = m.group(1)
    if (R := ranked(text, options)) and R != L: at = m.start(1) - (2 if text[m.start(1) - 3:m.start(1)] == "\n**" else 0); return text[:at] + f"**{R}) {options[R].strip()}**" + text[m.start(1) + len(line.split("\n")[0]):]
    flat = lambda t: re.sub(r"\\(?:text|mathrm|mathbf|,|;|!)|[^\w+\-−/.²³⁰-⁹₀-₉]", "", t).lower().strip(".")
    said = re.sub(r"^[\s*($\\{]*(?:text\{|mathbf\{)?(?:(?i:option)\s+)?[A-Ea-e]\s*[).:}\]–—-]*(?:\s|\*|\$|$)", "", line.split("\n")[0], count=1) if not re.match(r"[\s*]*" + re.escape(options[L][:12]), line) else line
    other = [X for X, t in options.items() if flat(said) and flat(t) == flat(said)]
    if len(other) == 1 and other[0] != L and flat(options[L]) != flat(said): L = other[0]
    elif flat(said) and flat(said) != flat(options[L]): return text                             # it says more than the option (a unit, a reason): leave it alone
    at, end = m.start(1), m.start(1) + len(line.split("\n")[0])
    if text[at - 3:at] == "\n**": at -= 2
    return text[:at] + f"**{L}) {options[L].strip()}**" + text[end:]


def guessed(text):
    """Does the answer name a value that no step ever reached ("1000 Ω" after three steps without it)? Then the AI has picked it, not worked it out."""
    ms = list(FINAL.finditer(text)); at = text.find("### Step"); clean = lambda s: re.sub(r"[{}$*]|\\[a-zA-Z]+", " ", re.sub(r"\\[,;! ]|(?<=\d)(?:\{,\}|,)(?=\d{3})|_(?:\{[^{}]*\}|\w)", " ", re.sub(r"(?<=\d)(?:\{,\}|,)(?=\d{3})", "", s)))
    if not ms or at < 0 or at > ms[-1].start(): return False
    line = clean(ms[-1].group(1).split("\n")[0]); k = LABEL.match(line); found = lambda s: [abs(float(x)) for x in re.findall(r"\d+(?:\.\d+)?", s)]; n = found(line[k.end():] if k else line)
    if len(n) != 1 or re.search(r"\^|sqrt|frac|/|√|π|pi\b", ms[-1].group(1).split("\n")[0]): return False                              # only a plain value can be looked for
    return not any(abs(x - n[0]) <= .02 * n[0] for x in found(clean(text[at:ms[-1].start()])))


def unfinished(text):
    """An answer that ended too early gets the heading that comes next, and the AI goes on from there. '' if the answer is complete."""
    if re.search(r"(?im)^\s*(?:#+\s*|\*\*)(?:final\s+)?answer\b", text): return ""
    text = text.rstrip(); steps = re.findall(r"(?m)^### Step (\d)", text)
    if len(steps) > 1: return text + "\n\n### Answer\n**"
    return text + (f"\n\n### Step {int(steps[-1]) + 1}:" if steps else "\n\n### Step 1:" if "**Idea" in text else "\n\n**Idea:**")


def join_up(text):
    """The answer names a value that no step reached: usually the last step is missing (three areas, but nobody adds them). The answer goes, the heading of that step comes. '' if all is well."""
    if not guessed(text): return ""
    steps = re.findall(r"(?m)^### Step (\d)", text); return text[:list(FINAL.finditer(text))[-1].start()].rstrip().rstrip("#* \n") + f"\n\n### Step {int(steps[-1]) + 1}: Put the results together\n"


FACTS = ("Biology", "Earth Science", "Computer Science")                                # subjects where the AI reads the best passage first


def clip(s, n): return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " …"


def looping(t):
    """Small models can get stuck repeating themselves; stop them."""
    t = t[-900:]
    return any(len(t) >= n * 4 and t[-n:] == t[-2 * n:-n] == t[-3 * n:-2 * n] for n in (30, 60, 120, 200))


def _turn(r, t): return f"<|im_start|>{r}\n{t.replace('<|', '< |')}<|im_end|>\n"


NO_THINKING = "<think>\n\n</think>\n\n"
LOOK = f"""Question:
{MARK}
The whole question is in this picture. Read its text, then study the figure: every number with its unit, every label, and where each arrow, wire or curve goes. Do not solve anything yet. Write only this:
**In the picture:** what the figure shows, with the exact values, labels and directions that the solution needs"""
EACH = f"""Question:
{MARK}
The whole question is in this picture. Its choices A, B, C and D are drawings that differ only in details. Do not solve anything yet. Look at each drawing by itself and write only these five lines:
**In the picture:** what is asked, with every given value or formula
- A: every arrow, sign, label and curve of drawing A, and where it points or runs
- B: the same for drawing B
- C: the same for drawing C
- D: the same for drawing D"""
SOLVE = "Now solve it in the usual layout, with the values that you have just read from the picture."
TEST = "Now solve it in the usual layout, short, without Given. **Idea:** the rule in one line. Step 1: what the right drawing must show; if the drawings differ in their conditions, say it for each condition. Step 2: one short line for each of A, B, C and D: its condition, what it shows, right or wrong. Exactly one is right."
DRAWN = re.compile(r"\bwhich\s+(?:one\s+)?(?:of\s+(?:the\s+)?(?:following|these|four|below)\s+)?(?:\w+\s+){0,2}(?:diagrams?|graphs?|patterns?|sketch\w*|curves?|drawings?|figures?|sequences?|pictures?)\b|\bthen,?\s+the\s+graph\s+of\b|\bthe\s+graph\s+of\s+the\s+function\b.{0,60}\bis\b", re.I)


def drawn(text):
    """Are the choices drawings? Then the text reader finds the question but nothing next to A, B, C, D."""
    o = split_options(text)[1]; return bool(DRAWN.search(" ".join(text.split()))) and sum(len(re.sub(r"[^a-z0-9]", "", v.lower())) > 1 for v in o.values()) < 3


def look_at(note="", twice=False, each=False):
    """The message that goes with a picture. The follow-up questions repeat it word for word, so that the AI does not have to look again.
    twice: the figure is there once more, enlarged. each: the choices are drawings."""
    t = EACH if each else LOOK; note = " ".join(note.replace(MARK, " ").split())
    if twice: t = t.replace("The whole question is in this picture. Read its text", "The whole question is in this picture. Its figure is shown a second time, enlarged. Read the text").replace("in this picture. Its choices", "in this picture. Its figure is shown a second time, enlarged. Its choices")
    return t + (f"\n\nThe student adds, and this counts more than what you see: {note}" if note else "")


def seen_all(text, each):
    """Where the description of the picture ends, if the AI has finished it: it only gets the rules after that."""
    m = re.search(r"\n\s*(?:#+ |\*\*(?:Given|Find|Idea|Step|Answer)|(?:Given|Idea|Step 1)\s*:)", text) or each and re.search(r"(?m)^\W*D\W.*\S.*(?=\n)", text); return (m.end() if m[0].lstrip("*- \n")[:1] == "D" else m.start()) if m else 0


HEAD = f"<|im_start|>system\n{SYSTEM}<|im_end|>\n" + "".join(_turn(r, t) for r, t in EXAMPLES)          # read once, then kept in a file


def prompt(turns, partial=""):
    """The model's own chat layout, with thinking switched off."""
    return HEAD + "".join(_turn(r, t) for r, t in turns) + "<|im_start|>assistant\n" + NO_THINKING + partial


DOUBT = re.compile(r"\b[Ww]ait\b\s*[,.:!…]|\b(?:[Ll]et me|[Ll]et['’]s) re-?(?:calc|comp|check|eval|exam|consid|read|think|verif|assess|count|do\b)\w*|\b(?:Hmm|Oops)\b")


NUM = re.compile(r"-?\s*\d[\d,]*(?:\.\d+)?(?:\s*\\times\s*10\s*\^\s*(?:\{\s*-?\d+\s*\}|-?\d))?")


def corrected(text, bad):
    """Put the exact value in place of a wrong result in the line that was just written. None if that cannot be done safely."""
    line, wrote, x = bad["line"], bad["wrote"], float(bad["exact"]); m = NUM.search(wrote); at = text.rfind(line)
    if not m or at < 0 or re.search(r"[+/*]|\\frac|\\sqrt|\\cdot|\(", re.sub(checkwork.UNIT, "", wrote[:m.start()] + wrote[m.end():])): return None
    k = line.rfind(wrote); old = m.group(0)
    if k < 0: return None
    if x == int(x) and abs(x) < 1e9 and "times" not in old and "." not in old: new = str(int(x))                       # counts stay whole: 72072, not 7.207 × 10⁴
    elif x and (abs(x) >= 1e4 or abs(x) < 1e-3): a, e = f"{x:.3g}".split("e") if "e" in f"{x:.3g}" else f"{x:.3e}".split("e"); new = f"{float(a):.4g} \\times 10^{{{int(e)}}}"
    else: new = f"{x:.4g}"
    i = at + k + m.start(); return text[:i] + (" " if old[:1] == " " else "") + new + text[i + len(old):]


class Tutor:
    def __init__(self, data, chat):
        self.kb = KB(data); self.chat = chat; self.snap = f"ready-{hashlib.md5(HEAD.encode()).hexdigest()[:10]}.bin"; self.saved = None; self.timings = {}; self.log = []; self.held = self.asked = None; self.pace = 0.075

    # ------------------------------------------------------------------ engine
    def ready(self, see=False):
        """Load the AI if it is not in memory, with its instructions already read (kept in a file, so they cost no time)."""
        self.chat.start(see=see)
        if self.saved == self.chat.port: return
        try: self.chat.post("/slots/0?action=restore", {"filename": self.snap})
        except RuntimeError:
            self.chat.post("/completion", dict(prompt=HEAD, n_predict=0, cache_prompt=True)); self.chat.post("/slots/0?action=save", {"filename": self.snap})
        self.saved, self.held = self.chat.port, None

    def write(self, turns, emit, cancelled, limit=750, heat=0.1, guard=None, picture=None, whole=True, until=None):
        """Stream one answer. A wrong line of arithmetic is corrected the moment it is finished, and the AI goes on from the right number.
        guard(text) looks at the finished "Given" line; if it returns something, the AI stops there.
        until(text) says where to stop, 0 = go on.
        whole: the full layout is wanted. Now and then the AI stops after the first line (often after it has described a picture): then it gets the next heading and goes on.
        picture: an eyes.Picture; it stands at the MARK in the first message. Looking at it is the slow part, so what the AI saw stays in its memory for the follow-up questions."""
        self.ready(see=bool(picture)); text, fixes, left, stop, doubts, nudged, self.unsure = "", 0, limit, "", 0, 0, False; joined = False; mine = (self.chat.port, picture and picture.id); known = bool(picture) and self.held == mine
        ask = lambda: dict(prompt_string=prompt(turns, text), multimodal_data=[picture.data, *getattr(picture, "more", ())]) if picture else prompt(turns, text)
        while True:
            if self.chat.port == self.saved and not text and not known:
                try: self.chat.post("/slots/0?action=restore", {"filename": self.snap})
                except RuntimeError: pass
            again, self.held = False, mine if picture else None; first = threading.Event()
            if picture and not text and not known: threading.Thread(target=self._looking, args=(picture.tokens, emit, first, cancelled), daemon=True).start()
            for j in self.chat.stream("/completion", dict(prompt=ask(), n_predict=left, temperature=heat, top_p=0.9, cache_prompt=True, return_progress=True, stop=["<|im_end|>", "<|im_start|>"]), cancelled):
                p = j.get("prompt_progress")
                if p and p.get("total") and picture: continue                                      # it jumps from nothing to everything: _looking() shows the time instead
                if p and p.get("total"): emit("progress", dict(part=max(0.02, (p["processed"] - p.get("cache", 0)) / max(1, p["total"] - p.get("cache", 0))))); continue
                bit = j.get("content") or ""; text += bit; left -= 1; first.set()
                if bit: emit("text", bit)
                if j.get("stop"):
                    self.timings = j.get("timings") or {}; stop = j.get("stop_type") or "eos"; n = self.timings.get("prompt_n", 0)
                    if picture and n >= picture.tokens: self.pace = min(.4, max(.02, self.timings.get("prompt_ms", 0) / 1000 / n))      # how fast this PC looks: the next picture's progress goes by it
                if until and (n := until(text)): text = text[:n]; stop = "eos"; break
                if guard and "**Idea" in text:
                    if guard(text): return "", 0, False
                    guard = None
                if ("\n" in bit or j.get("stop")) and fixes < 5 and text.count("$") % 2 == 0:
                    for b in checkwork.check(text)[1][-1:]:
                        new = corrected(text, b)
                        if new and new != text: self.log.append((b["line"], b["wrote"], b["exact"])); text = new; fixes += 1; emit("replace", text); again = stop not in ("eos", "word") or "### Answer" not in text
                    if again: break
                if doubts < 3 and (m := DOUBT.search(text, max(0, len(text) - 80))):                 # "Wait, let me recalculate": nobody can study from that
                    text, new, doubts = self._doubt(text[:m.start()], doubts, left); fixes += new; again = True; emit("replace", text)
                    if not new: heat = 0.6; self.unsure = doubts > 2; emit("status", "Checking that step again")
                    break
                if looping(text): text = text[:-300]; stop = "loop"; break
            if whole and not again and stop in ("eos", "word") and nudged < 2 and text.strip() and not cancelled() and (new := unfinished(text) or (picture and not joined and left > 90 and join_up(text))):
                joined = joined or new.endswith("Put the results together\n"); text, nudged, again = new, nudged + 1, True; emit("replace", text)
            if again and left < 40: stop = "limit"
            first.set(); known = bool(picture)
            if cancelled() or not again or left < 40: break
            stop = ""
        return text.strip(), fixes, stop in ("limit", "loop")

    def study(self, picture, note, bare, emit, cancelled=lambda: False):
        """A question in a picture, in two parts. First the AI only says what it sees: with a rule in front of it, it sees what the rule makes it expect. Then it gets the rules that fit (crib.py) and solves."""
        each = drawn(bare); ask = look_at(note, picture.twice, each); self.asked = (picture.id, ask); facts = crib.rules(bare)
        seen, *_ = self.write([("user", ask)], emit, cancelled, limit=420 if each else 280, picture=picture, whole=False, until=lambda t: seen_all(t, each)); seen = re.sub(r"^\W*in the (?:picture|figure)\W*", "", seen, flags=re.I).strip()
        if cancelled() or not seen: return seen, 0, False
        seen = f"**In the picture:** {seen}\n\n"; emit("replace", seen); emit("status", "Working it out"); later = lambda k, x: emit(k, seen + x if k == "replace" else x)
        go = ("Always true for such figures:\n" + "".join(f"- {x}\n" for x in facts) if facts else "") + (TEST if each else SOLVE); text, fixes, cut = self.write([("user", ask), ("assistant", NO_THINKING + seen.strip()), ("user", go)], later, cancelled, picture=picture)
        return seen + text, fixes, cut

    def _looking(self, tokens, emit, first, cancelled):
        """While the AI looks at a picture, the engine says nothing about how far it is. So the ball climbs with the time that a picture of this size took last time."""
        t0, all = time.time(), max(2, (tokens + 110) * self.pace)
        while not first.wait(.8) and not cancelled(): emit("progress", dict(part=min(.97, (time.time() - t0) / all), text="Looking at your picture"))

    def _doubt(self, text, doubts, left):
        """The AI has begun to argue with itself. A wrong sum is put right on the spot. Otherwise: write that step once more; if that fails, start over; if that fails too, stop and give the answer.
        -> (text to go on from, wrong sums corrected, doubts so far)"""
        text = text.rstrip(" (.…\n"); text += "$" if text.count("$") % 2 else ""
        for b in checkwork.check(text)[1][-1:]:
            new = corrected(text, b)
            if new and new != text: self.log.append((b["line"], b["wrote"], b["exact"])); return new + "\n", 1, doubts
        self.log.append(("doubt", text[-60:], doubts)); step = text.rfind("\n### Step")
        if doubts == 0 and step > 0: return text[:step + 1], 0, 1
        if doubts < 2 and left > 330: return "", 0, 2
        return text + "\n\n### Answer\n**", 0, 3

    # ------------------------------------------------------------------ what is known about a question without any AI
    def look(self, text):
        stem, opts = split_options(text or ""); return dict(stem=stem or text, options=opts)

    def facts(self, text, subject):
        """Numbers worked out by code (vectors, circuits, probability, molar masses ...): exact, instant and free."""
        stem, opts = split_options(text)
        try: return particles.facts(stem, opts) or scaling.facts(stem, opts) or relations.facts(stem, opts) or exact.facts(stem, opts, subject) or counting.facts(stem, opts) or unknown.facts(stem, opts) or chance.facts(stem, opts) or algebra.facts(visual.plain(stem), {L: visual.plain(o) for L, o in opts.items()}) or visual.fact(visual.make(text))
        except Exception: return ""

    def key_steps(self, r, letter, answer): return keysteps.build(r["concept"], r["solution"], r["note"], letter, answer)

    def notes(self, text, subject, exclude=None):
        """One solved question and one textbook passage, kept short: everything here has to be read before the first word is written."""
        qs, cs, sub = self.kb.search(text, subject, nq=6, nc=1, exclude=exclude); out, used = [], []
        for r in qs:
            why = keysteps.neat(" ".join(x for x in (r["concept"], r["solution"]) if x))
            if r["flag"] in (2, 3) or len(why) < 40: continue
            out.append(f"Solved question: {clip(split_options(r['question'])[0], 260)}\nAnswer: {clip(r['answer'], 90)}\nWhy: {clip(why, 420)}")
            used.append(dict(type="question", id=r["id"], name=r["exam"] + (f", Q{r['num']}" if r["num"] else ""), src=r["src"], page=r["page"], text=clip(r["question"], 140))); break
        for r in cs:
            out.append(f"{r['source']}: {self.kb.excerpt(r['text'], text)}"); used.append(dict(type="passage", id=r["id"], name=r["source"], src=r["src"], page=r["page"], text=clip(r["text"], 140)))
        return "\n\n".join(out), used, sub

    def brief(self, text, subject=None, exclude=None, help=True):
        """What the AI gets to read -> (the message, files used, subject, results worked out by code)."""
        notes, used, sub = self.notes(text, subject, exclude) if text and help else ("", [], subject); known = self.facts(text, sub or subject)
        root = relations.decimals(split_options(text)[1])
        if (sub or subject) not in FACTS: notes = ""                                      # calculations: reading a passage takes 8 seconds and did not make the answers better, so the student only gets the links
        return (f"Notes:\n{notes}\n\n----\n" if notes else "") + f"Question:\n{text}" + (f"\n\nIn decimals: {root}" if root else "") + (f"\n\nWorked out exactly by a calculator, so trust it: {known}" if known else ""), used, sub, known

    # ------------------------------------------------------------------ one question
    def solve(self, text, emit, cancelled=lambda: False, subject=None, exclude=None, use_key=True, slow=False, help=True, force=False, picture=None, note="", printed=None):
        """emit(kind, payload): status | progress | key | near | sources | text | replace | verdict.
        picture: the question as a picture. Then text is what the text reader made of it, and note is what the student wrote next to it.
        printed: the question of the library that this one is known to be (see KB.printed and KB.key)."""
        t0 = time.time(); text, bare, seen = figure_line((text or "").strip()); same = None if not use_key else printed[:3] if printed and printed[3] else self.kb.match(bare, exclude) if len(bare) > 12 else None
        hit = None if picture and note.strip() else same; done = lambda **k: emit("verdict", dict(k, seconds=round(time.time() - t0)))
        if hit:
            r, L, ans = hit
            emit("key", dict(letter=L, answer=keysteps.answer_text(L, ans), exam=r["exam"], num=r["num"], kind=r["kind"], flag=r["flag"], clash=r.get("clash") or self.kb.clash(r["id"]), src=r["src"], page=r["page"], topic=LOS.get(r["topic"] or r["lo"], ("",))[0], subject=r["subject"]))
            md = "" if slow else self.key_steps(r, L, ans)
            if md: emit("text", md); done(source="key", letter=L, agrees=True, checked=0, wrong=0, cut=False, instant=True); return md
            if picture: text = look_at(note, picture.twice)
            known = "\n".join(x for x in (f"Correct answer: {L + ') ' if L else ''}{ans}", r["concept"] and f"Concept: {clip(r['concept'], 500)}", r["solution"] and f"Solution: {clip(r['solution'], 1200)}") if x)
            ask = f"{text}\n\n----\nFrom the answer key:\n{known}\n\nTeach the way to this answer in the layout, filling in every move the key skips. Do not mention the key. If honest working does not lead there, say so in Watch out."
            emit("status", "Writing the steps")
        else:
            if use_key:                                                                          # a note may change the question, and so may another number in it: then the student decides
                n = same or printed; n = n and n[0] or len(text) > 30 and (n := self.kb.near(bare, exclude)) and n[1]["solution"] and n[1]
                if n: emit("near", dict(id=n["id"], question=n["question"], exam=n["exam"], num=n["num"], same=bool(same)))
            if picture:
                known = ""; words = len(re.findall(r"[A-Za-z]{3,}", bare)) > 5; notes, used, sub = self.notes(bare, subject, exclude) if words and help else ("", [], subject); emit("sources", dict(items=used, subject=sub)); emit("status", "Looking at your picture"); ask = ""
            else: ask, used, sub, known = self.brief(text, subject, exclude, help); emit("sources", dict(items=used, subject=sub)); emit("status", "Reading the question")
            if not (known or force or seen or picture):                                              # something is not in the text: ask for it, because the AI would make it up
                if needs_figure(text, split_options(text)[1]): done(source="ask", what="figure"); return ""
                if said := earlier(text, split_options(text)[1]): done(source="ask", what="before", said=said); return ""
                if no_values(text, split_options(text)[1]): done(source="ask", what="none", said=" "); return ""
        if cancelled(): return ""
        self.asked = (picture and picture.id, ask); many = picture and len(split_options(bare)[1]) > 2; stem, opts = ("", {}) if picture else split_options(text); made = []; few = len(given.numbers(stem, True)) < 2; sure = set(re.findall(r"which is option ([A-E])", known)) if not hit else set(); sure = sure.pop() if len(sure) == 1 and sure <= set(opts) else ""      # the option that the code's own result names

        def guard(t):                                                                     # numbers "given" that the student never gave
            made[:] = given.made_up(stem + "\n" + (ask[:ask.find("Question:")] if ask.startswith("Notes:") else ""), t, opts); return made and few and not force

        def write(go):                                                                    # such a start is thrown away and written once more
            if picture and not hit: return self.study(picture, note, bare, emit, cancelled)
            res = self.write([("user", go)], emit, cancelled, guard=None if hit or known or picture else guard, picture=picture)
            if made and not res[0] and not cancelled():
                self.log.append(("made up", ", ".join(made), "")); emit("replace", ""); emit("status", "Reading the question again")
                res = self.write([("user", go + "\n\nUse only what this question says. If a value is missing, do not make one up: write in the Answer section exactly what is missing.")], emit, cancelled, guard=guard)
            return res
        for go in (ask, f"{ask}\n\nThe calculator's result is certain, so the answer is {sure}) {opts.get(sure, '')}. Write the steps that lead to it."):
            out, fixes, cut = write(go)
            if cancelled(): return out
            if made and not out: emit("replace", ""); done(source="ask", what="values", said=", ".join(made[:4])); return ""
            neat = settle(out, opts); mine = final_letter(neat, opts)
            if neat != out: emit("replace", neat); out = neat
            if not sure or mine == sure: break
            if go is ask: emit("status", "The numbers do not fit, so it is written again"); emit("replace", "")
        good, bad = checkwork.check(out); lacks = not mine and bool(LACKS.search(out, max(0, out.rfind("### Answer"))))
        if hit: done(source="key", letter=hit[1], agrees=not hit[1] or not mine or mine == hit[1], checked=good, wrong=len(bad), cut=cut)
        else: done(source="ai", letter=sure or (mine if opts or picture else ""), checked=good + fixes, wrong=len(bad), cut=cut, seen=bool(picture), figure=not seen and not picture and bool(FIGURE.search(text)), unsure=self.unsure or bool((opts or many) and not mine), made=", ".join(made[:4]), lacks=lacks, drawn=bool(picture) and drawn(bare), guess=bool(picture) and not cut and guessed(out), exact=f"{sure}) {opts[sure]}" if sure and sure != mine else "")
        return out

    # ------------------------------------------------------------------ follow-ups
    def follow_up(self, question, solution, ask, emit, cancelled=lambda: False, step=None, picture=None):
        if picture: question = ""                                                          # the AI looks at the picture, or still remembers it
        stem = split_options(figure_line(question)[0])[0]; new = "" if step else whatif.changed(stem, ask); known = "" if step else (self.facts(new, None) if new else "") or self.facts(ask, None) or (scaling.facts(stem, None, ask) if whatif.ASKS.search(ask) and scaling.CHANGE.search(ask) else "")      # "what if the mass were 10 kg?": the calculators work with the new numbers
        if known and new and (pic := visual.make(new)) and pic["type"] != "idea": emit("picture", pic)
        want = (f"Explain only this step in more detail:\n\n{step}\n\nBreak it into smaller moves, say where each number or fact comes from, and give one tiny everyday example if it helps. " if step else ask + "\n\n" + (f"Worked out exactly by a calculator{' for the new numbers' if new else ''}, so trust it: {known}\n\n" if known else "")) + \
               "Answer only this, in at most 6 short lines. Do not use the layout and do not repeat the solution."
        emit("status", "Thinking about that step" if step else "Thinking")
        a = self.asked; past = [("user", a[1] if a and a[0] == picture.id else look_at(twice=picture.twice)), ("assistant", NO_THINKING + solution)] if picture else [("user", f"Question:\n{clip(question, 1200)}"), ("assistant", clip(solution, 2200))]
        out, fixes, cut = self.write(past + [("user", want)], emit, cancelled, limit=320, picture=picture, whole=False)
        emit("verdict", dict(source="follow", letter="", checked=checkwork.check(out)[0] + fixes, wrong=0, cut=cut, seconds=0)); return out

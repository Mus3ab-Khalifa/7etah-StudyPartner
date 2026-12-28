"""'The charge on each is doubled and the distance is halved: what is the new force?' Worked out from the law itself: every quantity that changes is read from the sentence, the rest stays as it was.
A question is only answered when every change word was understood and all laws that fit agree."""
import math, re
from fractions import Fraction as F

# the quantities, the longer names first
Q = [("escape", r"escape (?:velocity|speed)"), ("orbital", r"orbital (?:velocity|speed)"), ("fr", r"resonan(?:t|ce) frequency"), ("xl", r"inductive reactance"), ("xc", r"capacitive reactance"), ("n", r"(?:number of )?turns[- ]per[- ](?:unit[- ]length|cm|meter|metre|length)"),
     ("g", r"acceleration due to gravity|gravitational (?:acceleration|field strength)|surface gravity|gravity at (?:the|its) surface|surface g\b|(?<![\w/])g(?= (?:on|at)\b)"), ("satmass", r"mass of (?:the|a) satellite|satellite['’]s mass"), ("ke", r"kinetic energ(?:y|ies)"), ("pe", r"(?:gravitational |elastic )?potential energy"), ("k", r"spring constant|force constant|stiffness"),
     ("d", r"plate separation|separation (?:of|between) (?:the |its )?plates|distance between (?:the |its )?(?:two )?plates|spacing between (?:the )?plates"), ("height", r"(?:maximum )?height"), ("voltage", r"potential difference|voltages?|emfs?\b|e\.m\.f\.?"), ("resistivity", r"resistivity"), ("resistance", r"resistances?"), ("capacitance", r"capacitance"), ("inductance", r"(?:self[- ])?inductance"),
     ("r", r"distances?|separation|spacing"), ("charge", r"charges?"), ("mass", r"mass(?:es)?"), ("radius", r"radius|radii"), ("diameter", r"diameters?"), ("area", r"cross[- ]?section(?:al)?(?: areas?)?|(?:plate )?areas?"), ("current", r"currents?"), ("frequency", r"frequency"), ("speed", r"speed|velocity"), ("field", r"(?:magnetic|electric) (?:field(?: (?:strength|intensity))?|flux density|intensity)|flux density|field intensity|field"),
     ("turns", r"(?:number of )?turns"), ("density", r"density"), ("amplitude", r"amplitude"), ("length", r"lengths?"), ("momentum", r"momentum"), ("power", r"power|rate of energy dissipation"), ("period", r"period(?:ic time)?"), ("force", r"forces?|attraction|repulsion"), ("x", r"compression|extension|elongation"), ("wavelength", r"wavelength"), ("energy", r"energy"), ("acceleration", r"acceleration"), ("temperature", r"(?:absolute |kelvin )?temperature"), ("volume", r"volume"), ("pressure", r"pressure")]
NOUN = re.compile("|".join(f"(?P<{k}>\\b(?:{r}))(?![\\w])" for k, r in Q), re.I)
W = {"half": F(1, 2), "one-half": F(1, 2), "one half": F(1, 2), "a half": F(1, 2), "third": F(1, 3), "one-third": F(1, 3), "one third": F(1, 3), "a third": F(1, 3), "quarter": F(1, 4), "a quarter": F(1, 4), "one quarter": F(1, 4), "one-quarter": F(1, 4), "one fourth": F(1, 4), "one-fourth": F(1, 4), "a fourth": F(1, 4), "twice": F(2), "double": F(2), "triple": F(3), "thrice": F(3), "quadruple": F(4), "two": F(2), "three": F(3), "four": F(4), "five": F(5), "six": F(6), "eight": F(8), "nine": F(9), "ten": F(10)}
NUM = r"\d+(?:\.\d+)?|two|three|four|five|six|eight|nine|ten"; PART = r"(?:an? |one[- ])?half|one[- ](?:third|quarter|fourth)|a (?:third|quarter|fourth)(?= (?:of|the|its|that|as)\b|\s*[.,;?]|$)|1/\d"
VERB = r"doubled|doubles|tripled|triples|quadrupled|quadruples|halved|halves"; GER = r"doubling|tripling|quadrupling|halving"
CHANGE = re.compile(rf"\b(?:(?P<verb>{VERB})(?: to 2\w)?|(?P<ger>{GER})|(?P<cut>(?:reduc|decreas|lower|shorten|cut|increas|rais|chang|stretch|brought|mov)\w* (?:only )?(?P<how>to|by) (?:(?:a factor of |only )?(?P<cn>{NUM})(?P<ct> times)?|(?P<cp>{PART})|(?P<cw>twice|double|triple))(?![\w./]))|(?<![\d/.])(?P<times>(?:{NUM}) times|twice|double|triple|{PART})(?![\w/]))", re.I)
KEEP = re.compile(r"\bsame\b|\bequal\b|\bconstant\b|\bfixed\b", re.I)


def value(s):
    s = s.lower().strip(); m = re.fullmatch(r"1/(\d)", s)
    return F(1, int(m.group(1))) if m else W[s] if s in W else F(s) if re.fullmatch(r"\d+(?:\.\d+)?", s) else None


def nouns(t): return [(m.lastgroup, m.start(), m.end(), m) for m in NOUN.finditer(t)]


def pair(t, a, b):
    """'the charge on each', 'both masses', 'the charges are' -> the change counts twice in a law with two of them."""
    s = t[max(0, a - 26):min(len(t), b + 24)]; w = t[a:b].lower()
    if re.search(r"\b(?:one|either) (?:of the |of these )?(?:charges?|mass(?:es)?|currents?)|\b(?:large|small|bigg?|heav|light|first|second|other)\w* (?:charge|mass|current)", s, re.I): return False
    return bool(re.search(r"\b(?:each|both)\b", s, re.I)) or w.endswith("s") and w not in ("mass",)


def changes(t):
    """-> ({quantity: factor}, start of the first change, end of the last) or None when a change word is not understood."""
    out, marks, last = {}, list(CHANGE.finditer(t)), 0
    if not marks: return None
    for i, m in enumerate(marks):
        lo = max([last] + [x.end() for x in re.finditer(r"[.;:?!]\s|\b(?:if|when|suppose|while|whose|but|then)\b", t[:m.start()], re.I)]); ns = nouns(t); f = None
        if m.group("verb") or m.group("ger"): w = (m.group("verb") or m.group("ger")).lower(); f = F(2) if w[0] == "d" else F(3) if w[0] == "t" else F(4) if w[0] == "q" else F(1, 2)
        elif m.group("cut"):
            if m.group("cn") and m.group("how").lower() == "to" and not m.group("ct"): return None                             # "raised to 373 K" is a value, not a factor
            f = value(m.group("cn") or m.group("cp") or m.group("cw")); down = re.match(r"reduc|decreas|lower|shorten|cut", m.group(0), re.I)
            if m.group("how").lower() == "by":
                if m.group("cp") and value(m.group("cp")) != F(1, 2) or m.group("cn") and "factor" not in m.group(0).lower() and not m.group("ct"): return None
                if m.group("cn") and down: f = 1 / f
                if m.group("cp") and not down: return None
        else: f = value(re.sub(r"\s+times$", "", m.group("times"), flags=re.I))
        if not f: return None
        after = [n for n in ns if n[1] >= m.end() and n[1] - m.end() < 42]; before = [n for n in ns if lo <= n[1] and n[2] <= m.start()]; pick = []
        if m.group("ger") or m.group("times") and after and re.fullmatch(r"\s*(?:of )?(?:the |its |their |both |as |only the |[Ee]arth['’]s |the [Ee]arth['’]s |[\w-]+ ){0,3}", t[m.end():after[0][1]]) and not re.match(r"\s*(?:that of|of that|as (?:large|great|much|long|big|high)|larger|greater|its (?:original|initial)|the (?:original|initial))", t[m.end():], re.I):
            pick = after[:1]
            while len(after) > len(pick) and re.fullmatch(r"\s*(?:and|,) (?:the |its |both |the number of )?(?:[\w-]+ )?", t[pick[-1][2]:after[len(pick)][1]]): pick.append(after[len(pick)])
            last = pick[-1][2] if pick else m.end()
        else:
            m2 = m.group("cut") and after and re.fullmatch(r"\s*(?:of )?(?:its|the|their) (?:original |initial )?", t[m.end():after[0][1]]); pick = after[:1] if m2 else before[-1:]             # "stretched to double its length"
            while pick and not m2 and (g := [n for n in before if n[2] <= pick[0][1]]) and re.fullmatch(r"\s*(?:strength |intensity )?(?:between\s+(?:[\w'’-]+\s+){1,3}and\s+(?:[\w'’-]+\s+){0,3}|(?:between|of|on|from|in|at|to|through|across)\s+(?:(?!(?:is|are|was|were|and|has|have|but)\b)[\w'’-]+\s+){0,7})", t[g[-1][2]:pick[0][1]]): pick = g[-1:]      # "the distance between the charges": the distance changes
            while pick and not m2 and len(before) > len(pick) and before[-1] is pick[-1] and re.fullmatch(r"\s*(?:and|,)(?: and)? (?:the |its |both |the number of )?(?:[\w-]+ )?", t[before[-len(pick) - 1][2]:pick[0][1]]): pick.insert(0, before[-len(pick) - 1])
            last = pick[-1][2] if m2 else m.end()
        if not pick: return None
        for k, a, b, _ in pick:
            if k in out: return None
            out[k] = (f, pair(t, a, b))
    return out, marks[0].start(), last


# (words that call the law, words that rule it out, exponents that multiply to a constant, how it is written)
SPACE = r"planet|star|earth|moon|asteroid|satellite|gravitat|celestial"
LAW = [(r"charge|coulomb|electrostatic", r"gravitat|\bfield\b|flux|plate|capacitor|sphere|third", dict(force=-1, charge=1, r=-2), "F = kq₁q₂/r²"), (rf"mass|{SPACE}", r"charge|circular|circle|friction|spring|acceler", dict(force=-1, mass=1, r=-2), "F = Gm₁m₂/r²"),
       (r"charge", r"plate|capacitor|magnetic|sphere|flux|dipole|line of charge|wire|sheet", dict(field=-1, charge=1, r=-2), "E = kq/r²"), (r"charge", r"plate|capacitor|sphere|dipole|resist|battery|accelerat", dict(voltage=-1, charge=1, r=-1), "V = kq/r"),
       (SPACE, r"altitude|above|height|depth|density", dict(g=-1, mass=1, radius=-2, diameter=-2), "g = GM/R²"), (SPACE, r"altitude|above|height|depth|\bmass\b", dict(g=-1, density=1, radius=1, diameter=1), "g = (4/3)πGρR"),
       (SPACE, r"altitude|above|height|density|vehicle|rocket|object", dict(escape=-2, mass=1, radius=-1, diameter=-1), "v = √(2GM/R)"), (SPACE, r"altitude|above|density|\bmass\b", dict(escape=-2, g=1, radius=1, diameter=1), "v = √(2gR)"), (r"satellite|orbit", r"altitude|above|density", dict(orbital=-2, satmass=0, r=-1, radius=-1), "v = √(GM/r)"),
       (r"wire|conductor|resist|cylind", r"stretch|drawn|volume|solenoid|coil|parallel|series|temperature|melt|mass", dict(resistance=-1, resistivity=1, length=1, area=-1, radius=-2, diameter=-2), "R = ρL/A"), (r"stretch|drawn out", r"spring|string|solenoid|coil|cut", dict(resistance=-1, length=2), "R = ρL/A with the volume of the wire unchanged"), (r"stretch|drawn out", r"spring|string|solenoid|coil|cut", dict(resistance=-1, radius=-4, diameter=-4), "R = ρL/A with the volume of the wire unchanged"),
       (r"wire|conductor|cylind", r"material|temperature|heat", dict(resistivity=-1, length=0, area=0, radius=0, diameter=0, current=0, voltage=0), "resistivity belongs to the material"),
       (r"capacitor|plates", r"dielectric|sheet|slab|series|three|combin|\bac\b|charging", dict(capacitance=-1, area=1, d=-1, r=-1, voltage=0, charge=0), "C = ε₀A/d"),
       (r"(?:capacitor|plates).*(?:connected|battery|source|supply)|(?:connected|battery|source|supply).*(?:capacitor|plates)", r"disconnect|isolat|removed|dielectric|sheet|slab|series|\bac\b|charging", dict(charge=-1, area=1, d=-1, r=-1, voltage=1, capacitance=1), "Q = CV with V kept by the battery"),
       (r"(?:capacitor|plates).*(?:connected|battery|source|supply)|(?:connected|battery|source|supply).*(?:capacitor|plates)", r"disconnect|isolat|removed|dielectric|sheet|slab|series|\bac\b|charging", dict(energy=-1, area=1, d=-1, r=-1, voltage=2, capacitance=1), "U = ½CV² with V kept by the battery"),
       (r"(?:capacitor|plates).*(?:disconnect|isolat)|(?:disconnect|isolat).*(?:capacitor|plates)", r"reconnect|dielectric|sheet|slab|series", dict(voltage=-1, charge=1, d=1, r=1, area=-1, capacitance=-1), "V = Q/C with Q unchanged"), (r"(?:capacitor|plates).*(?:disconnect|isolat)|(?:disconnect|isolat).*(?:capacitor|plates)", r"reconnect|dielectric|sheet|slab|series", dict(energy=-1, charge=2, d=1, r=1, area=-1, capacitance=-1), "U = Q²/2C with Q unchanged"),
       (r"straight|long wire|current-carrying wire", r"solenoid|coil|loop|two|parallel|electric field|moving|rod|charged? (?:wire|rod)", dict(field=-1, current=1, r=-1), "B = μ₀I/2πd"), (r"solenoid", r"battery|cell|same wire|same length|wound|reconnect|removed|inductance|core|two|toroid", dict(field=-1, turns=1, current=1, length=-1, n=1, radius=0, diameter=0, area=0), "B = μ₀NI/L"),
       (r"circular (?:loop|coil|turn)|\bloop\b|\bcoil\b", r"solenoid|battery|cell|same wire|fixed length|same length|wound|torque|moment|flux through|induc|emf|two", dict(field=-1, turns=1, current=1, radius=-1, diameter=-1), "B = μ₀NI/2r"),
       (r"(?:charged? particle|electron|proton|ion|alpha).*(?:circ|radius)|(?:circ|radius).*(?:particle|electron|proton|ion)", r"orbit|nucle|bohr|hydrogen|spiral|electric field|accelerated through|kinetic", dict(radius=-1, mass=1, speed=1, charge=-1, field=-1), "r = mv/qB"), (r"solenoid|coil", r"mutual|core|two|same (?:kind|wire|length)|wound", dict(inductance=-1, turns=2, area=1, length=-1, radius=2, diameter=2, current=0), "L = μ₀N²A/l"),
       (r"induct|coil|reactance", r"resonan|impedance", dict(xl=-1, frequency=1, inductance=1, voltage=0, current=0), "X_L = 2πfL"), (r"capacit|reactance", r"resonan|impedance", dict(xc=-1, frequency=-1, capacitance=-1, voltage=0, current=0), "X_C = 1/2πfC"), (r"resonan", r"zz", dict(fr=-2, inductance=-1, capacitance=-1, resistance=0, voltage=0), "f = 1/2π√(LC)"),
       (r"kinetic", r"spring|height|fall|drop|photo|relativ|rest energy|wavelength|orbit|rotat|gas|molecul|temperature|momentum|electron|collision|distance|same (?:momentum|force|work)", dict(ke=-1, mass=1, speed=2), "KE = ½mv²"), (r"kinetic", r"relativ|photon|collision|rest energy|speed|velocity", dict(ke=-1, momentum=2, mass=-1), "KE = p²/2m"), (r"momentum", r"relativ|photon|angular|collision|kinetic|impulse", dict(momentum=-1, mass=1, speed=1), "p = mv"),
       (r"spring|elastic", r"series|parallel|cut|launch|vertical|period|frequency", dict(pe=-1, energy=-1, k=1, x=2), "U = ½kx²"), (r"resist|heater|bulb|wire", r"series|parallel|\bac\b|rlc|reactance|material|proportional|internal|transmi", dict(power=-1, current=2, resistance=1), "P = I²R"), (r"resist|heater|bulb|wire", r"series|parallel|\bac\b|rlc|reactance|material|proportional|internal|transmi|current", dict(power=-1, voltage=2, resistance=-1), "P = V²/R"),
       (r"resist|ohm|conductor", r"series|parallel|\bac\b|rlc|reactance|material|proportional|internal|bulb|transmi|power|transistor|diode|capacitor", dict(current=-1, voltage=1, resistance=-1), "I = V/R"), (r"induct|coil|solenoid", r"mutual|resonan|circuit", dict(energy=-1, inductance=1, current=2), "U = ½LI²"),
       (r"pendulum", r"elevator|lift|moon|clock|temperature|physical|clay|catches", dict(period=-2, length=1, g=-1, mass=0, amplitude=0), "T = 2π√(l/g)"), (r"pendulum", r"elevator|lift|moon|clock|temperature|physical|clay|catches", dict(frequency=-2, length=-1, g=1, mass=0, amplitude=0), "f = (1/2π)√(g/l)"),
       (r"spring", r"pendulum|series|parallel|cut|second spring|two springs|speed|damp", dict(period=-2, mass=1, k=-1, amplitude=0), "T = 2π√(m/k)"), (r"spring", r"pendulum|series|parallel|cut|second spring|two springs|speed|damp", dict(frequency=-2, mass=-1, k=1, amplitude=0), "f = (1/2π)√(k/m)"),
       (r"photon", r"electron|photoelectric|compton|work function|kinetic|particle", dict(energy=-1, frequency=1), "E = hf"), (r"photon", r"electron|photoelectric|compton|work function|kinetic|particle", dict(energy=-1, wavelength=-1), "E = hc/λ"), (r"projectile|thrown|fired|shot|vertical", r"spring|angle|horizontal|planet|mass|launch", dict(height=-1, speed=2), "h = v²/2g"),
       (r"circular|circle", r"magnetic|gravitat|orbit|vertical|bank|friction|charge", dict(force=-1, mass=1, speed=2, radius=-1), "F = mv²/r"), (r"circular|circle", r"magnetic|gravitat|orbit|tangential|angular", dict(acceleration=-1, speed=2, radius=-1), "a = v²/r"), (r"\bgas\b", r"isothermal|adiabat|heat|root|rms|speed|real|energy|bubble|partial|effus|moles|mixture|bulb|container|thermometer|process|cylinder", dict(pressure=-1, volume=-1, temperature=1), "PV = nRT"),
       (r"parallel (?:\w+[- ]){0,3}(?:wires|conductors)", r"field|flux|third", dict(force=-1, current=1, r=-1, length=1), "F = μ₀I₁I₂L/2πd")]
SYM = {"ke": "kinetic energy", "pe": "potential energy", "g": "g", "r": "distance", "d": "plate separation", "n": "turns per length", "k": "spring constant", "x": "compression", "fr": "resonant frequency", "xl": "inductive reactance", "xc": "capacitive reactance", "satmass": "mass of the satellite", "escape": "escape speed", "orbital": "orbital speed", "field": "field"}


def text(f):
    """16, 1/4, √2, 1/√2, 2√2"""
    if abs(f - round(f)) < 1e-9: return str(round(f))
    if abs(1 / f - round(1 / f)) < 1e-9: return f"1/{round(1 / f)}"
    for g, s in ((f, ""), (1 / f, "1/")):
        q = round(g * g)
        if q > 1 and abs(g * g - q) < 1e-9: k = max(i for i in range(1, int(math.sqrt(q)) + 1) if q % (i * i) == 0); return s + (str(k) if k > 1 else "") + (f"√{q // (k * k)}" if q // (k * k) > 1 else "")
    q = F(f).limit_denominator(64); return str(q) if abs(float(q) - f) < 1e-9 else f"{f:.3g}"


FACT = {"doubl": 2, "twice": 2, "tripl": 3, "quadrupl": 4, "halv": .5, "half": .5, "quarter": .25, "one-fourth": .25, "one fourth": .25, "one-third": 1 / 3, "one third": 1 / 3}
AMT = re.compile(r"(?<![\w.])(\d+(?:[. ]\d+)*)\s*(?:×\s*10\s*([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+))?\s*-?((?:[a-zA-ZΩµμ°]+(?:/[a-zA-Z]+)?[²³]?)?)(?![\w])")
def amount(m):
    v = float(m.group(1).replace(" ", "")) if m.group(1).count(".") < 2 else math.nan; return v * 10.0 ** int((m.group(2) or "0").translate(str.maketrans("⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "-0123456789"))), m.group(3)


def says(o, stem=""):
    """The factor an answer option stands for: 16F, F/9, ¼g, 4×, 'Increase four times', 'Decrease to its quarter', 'remains the same' ..., or None."""
    s = o.strip(" .").replace("−", "-").replace("·", ""); s = re.sub(r"^(?:it|the \w+(?: \w+)?|they)\s+", "", s, flags=re.I); s = s.replace("½", "1/2 ").replace("¼", "1/4 ").replace("⅓", "1/3 ").replace("⅛", "1/8 "); low = s.lower()
    if re.search(r"\band\b|,|;|while|\bbut\b|more than|less than|depends|between|not given|information", low): return None
    if re.search(r"unchanged|same|no change|not change|constant|not affected|unaffected", low): return 1.0
    y = r"[A-Za-zβμεΩθρ][ₑₒ₀-₉a-z]?(?:_\w)?"; n = r"(\d+(?:\.\d+)?)?\s*(?:√\s*\(?(\d+)\)?)?"
    m = re.fullmatch(rf"\(?{n}\s*[×x]?\s*\)?\s*({y})?\s*(?:/\s*{n})?", s)
    if m and s and (m.group(3) or "×" in s) and not ((u := re.search(r"\d\s*(m|s|N|J|V|A|W|kg|T|K|C)$", s)) and not re.search(rf"(?<![\d.])(?<![\d.]\s)\b{u.group(1)}\b", stem)): a = float(m.group(1) or 1) * math.sqrt(float(m.group(2) or 1)); b = float(m.group(4) or 1) * math.sqrt(float(m.group(5) or 1)); return a / b
    m = re.fullmatch(rf"\(?1/(\d+)\)?\s*(?:{y}|times)?", s)
    if m: return 1 / float(m.group(1))
    m = re.search(rf"factor of (?:(\d+(?:\.\d+)?)|√\s*\(?(\d+)\)?|({'|'.join(k for k in W if len(k) < 6)})\b)\s*$", low)
    if m: v = float(m.group(1) or 0) or (math.sqrt(float(m.group(2))) if m.group(2) else float(W.get(m.group(3), 0))); return (1 / v if re.search(r"decreas|reduc|less|smaller|drop", low) else v) if v else None
    m = re.fullmatch(r"(?:increases?|is multiplied|becomes?|will be|increased|greater|larger)?\s*(?:by |to )?(\d+|two|three|four|five|six|eight|nine|ten|sixteen)\s*(?:times|×|-?fold)(?: (?:as (?:large|great|much)|larger|greater|the original|its original value|more))?", low)
    if m: return float(m.group(1)) if m.group(1).isdigit() else 16.0 if m.group(1) == "sixteen" else float(W[m.group(1)])
    hit = {v for k, v in FACT.items() if re.search(rf"\b{k}", low)}
    return float(hit.pop()) if len(hit) == 1 and len(low.split()) < 8 and not re.search(r"by (?:a )?(?:quarter|third|one)", low) else None


def facts(stem, options=None, ask=""):
    """`ask`: a follow-up such as 'What if the distance were halved instead?'; its changes come on top of those in the question."""
    t, ask = (re.sub(r"\s+", " ", x.replace("’", "'")).strip() for x in (stem, ask)); more = changes(ask) if ask else None
    if len(t) > 460 or ask and not more or not (ask or CHANGE.search(t)) or re.search(r"\bratios?\b|percent|%|how many times|at what|how (?:much|far|long|fast)|must|need|would (?:you|have to)|maintain|which (?:of the following )?change|\bhalf[- ](?:life|cell|reaction|way|filled)|half (?:of )?(?:a|the) (?:wheel|circle|turn|cycle)|\bremoved\b|cut off|cut in|taken away", f"{t} {ask}", re.I): return ""
    c = changes(t) if CHANGE.search(t) else ({}, len(t), len(t))
    if not c: return ""
    ch, a, b = c; ch = {**ch, **more[0]} if ask else ch; whole = nouns(t); ask = [n for n in whole if n[1] >= b] or [n for n in whole if n[2] <= a and re.search(r"\b(?:what|how|find|calculate|determine)\b[^.?]*$", t[:n[1]], re.I)]; goal = []
    for k, *_ in ask:
        if k not in ch and k not in goal: goal.append(k)
    same = {n[0] for n in whole if re.search(r"\b(?:same|equal|constant|fixed) (?:[\w'-]+ ){0,2}$", t[:n[1]], re.I) or re.match(r"(?:\s+(?:on|at|of|in|from|between)\s+[\w' -]{1,34}?)?\s+(?:is|are|remains?|stays?|being|kept|held)\s+(?:the |at |held |kept )*(?:same|equal|constant|fixed)", t[n[2]:], re.I)} - set(ch)
    goal = [k for k in goal if k not in same]; said = re.search(r"\b(?:what|find|calculate|determine)\b[^.?]{0,24}?\b(?:is|are|be|find|calculate|determine) (?:the |its )?(?:new |resulting |final |approximate )?(?P<np>[^.?]{3,60})", t[a if not ask or ask[0][1] < b else b:], re.I)
    if len(goal) != 1 or said and not (n := NOUN.search(said.group("np"))) or said and (n.lastgroup != goal[0] or len(said.group("np")[:n.start()].split()) > 3): return ""
    tag = lambda x: re.findall(r"\b(?:object|photon|beam|sphere|wire|planet|particle|body|block|car|ball|resistor|conductor|solenoid|coil|spring|capacitor|satellite|star|pendulum|gas|light|case|system|set|circuit|loop)s?\s+([A-Z]|\d)\b", x)
    who, whose = tag(t[b:]), tag(t[:a])                                              # "B has 4 times the frequency of A. What is the energy of A?": only the one that differs can be asked about
    if (who or whose) and (not who or not whose or who[0] != whose[-1]) and not (whose and not who and len(set(whose)) == 1) or re.search(r"\bthe (?:first|original|other) (?:one|\w+)(?: is| has|\?|:|$)", t[b:], re.I): return ""
    k = goal[0]; found = {}; near = {"r", "radius", "diameter", "d"}
    if k in near and near & set(ch): return ""
    for need, veto, ex, name in LAW:
        if k not in ex or not ex[k] or any(x not in ex for x in ch) or any(x not in ex for x in same) or not re.search(need, t, re.I) or re.search(veto, t, re.I): continue
        f = 1.0
        for x, (v, two) in ch.items(): f *= float(v) ** (ex[x] * (2 if two and x in ("charge", "mass", "current") and k == "force" else 1))
        found[name] = f ** (-1 / ex[k])
    if not found or max(found.values()) - min(found.values()) > 1e-9: return ""
    f, name = next(iter(found.values())), next(iter(found)); o = {L: x.strip(" .") for L, x in (options or {}).items()}; hit = [L for L, x in o.items() if (v := says(x, t)) is not None and abs(v - f) < 6e-3 * max(1, f)]
    if not hit and k == "g" and not re.search(r"\d ?m/s", t): hit = [L for L, x in o.items() if (m := re.match(r"(\d+(?:\.\d+)?) ?m/s", x)) and min(abs(float(m.group(1)) / u - f) for u in (9.8, 10)) < .012 * f]
    if not hit and re.search(r"factor", t, re.I): hit = [L for L, x in o.items() if (v := float(x) if re.fullmatch(r"\d+(?:\.\d+)?", x) else value(x)) is not None and abs(float(v) - f) < .015 * f]
    new = [AMT.fullmatch(x) for x in o.values()]
    if not hit and len(o) > 2 and all(new) and len({m.group(3) for m in new}) == 1 and new[0].group(3) and len(was := [amount(m)[0] for m in AMT.finditer(t) if m.group(3) == new[0].group(3)]) == 1: hit = [L for L, m in zip(o, new) if abs(amount(m)[0] - was[0] * f) < .012 * was[0] * f]
    if not hit and all(says(x, t) in (None, 1.0) for x in o.values()): hit = [L for L, x in o.items() if re.fullmatch(r"(?:it )?(?:will )?(?:be )?" + ("(?:increase[sd]?|greater|larger)" if f > 1 + 1e-9 else "(?:decrease[sd]?|smaller|less|lower)" if f < 1 - 1e-9 else "zz"), x, re.I)]
    how = ", ".join(f"{SYM.get(x, x)} × {text(float(v))}" + (" for each of the two" if two and x in ("charge", "mass", "current") and k == "force" else "") for x, (v, two) in ch.items())
    return f"{name}; {how}; so the {SYM.get(k, k)} is multiplied by {text(f)}" + (" (unchanged)" if abs(f - 1) < 1e-9 else "") + (f", which is option {hit[0]}" if len(hit) == 1 else "")

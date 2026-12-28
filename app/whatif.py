"""'What if the clay were 45 % and the sand 40 %?' -> the question again with the new numbers in place of the old ones, so that the calculators and the drawing can work with them.
Whenever it is not certain which number is meant, nothing is changed and the answer is "". """
import re

UNIT = r"%|percent|°\s?C|°|degrees?|Ω|ohms?|[kmMµμnc]?(?:mol/L|mol/kg|m/s(?:²|\^?2)?|rad/s|N/m|kg/m(?:³|\^?3)|J/kg|N|kg|g|m|s|V|A|W|J|Hz|Pa|L|M|F|H|T|C|K|atm|min|h|km/h|kgf|kg\.?wt)(?![A-Za-z/²³])"
NUM = re.compile(rf"(?<![\w.^_])(\d+(?:\.\d+)?)(?:\s?-?\s?({UNIT}))?")
SAME = {"percent": "%", "Ω": "ohm", "ohms": "ohm", "degree": "°", "degrees": "°", "m/s2": "m/s²", "m/s^2": "m/s²", "μ": "µ"}
KIND = {"kg": "mass weight", "g": "mass", "N": "force weight push pull", "m/s": "speed velocity", "V": "voltage battery source emf supply", "A": "current", "°": "angle inclined slope", "ohm": "resistor resistance", "Hz": "frequency", "m/s²": "acceleration g gravity", "%": ""}
IDLE = set("a an the of is are was were be been being to and or it its in on at by with from what if would happen will change changes changed had has have instead when then this that these those we i you there only just now but new value equal equals became becomes become made make for".split())
ASKS = re.compile(r"\b(?:what (?:if|about|happens|changes|would|will)|how (?:about|would|does|will)|if|suppose|instead|change)\b", re.I); ADDS = re.compile(r"\b(?:second|another|add(?:s|ed|ing|itional)?|more|extra|also|too|on top|remov\w*|by a factor|increas\w* by|decreas\w* by|double\w*|triple\w*|halve\w*|half|twice|times|both|each|every|per|third|after|before|until|later)\b", re.I)


def unit(u): u = re.sub(r"\s", "", u or ""); return SAME.get(u, SAME.get(u.lower(), u)) if u else ""


def numbers(t):
    """Every number with its unit and the words around it, each word with its distance."""
    ms, out = list(NUM.finditer(t)), []
    for i, m in enumerate(ms):
        lo, hi = ms[i - 1].end() if i else 0, ms[i + 1].start() if i + 1 < len(ms) else len(t); left, right = re.split(r"[;:?!]|[,.](?=\s)", t[lo:m.start()])[-1], re.split(r"[;:?!]|[,.](?=\s|$)", t[m.end():hi])[0]; near = {}
        for side in (re.findall(r"[A-Za-zµμθφ]+", left)[::-1], re.findall(r"[A-Za-zµμθφ]+", right)):
            for d, w in enumerate(side[:7], 1):
                w = w if len(w) == 1 else re.sub(r"(?<=[a-z]{3})s$", "", w.lower())
                if w.lower() not in IDLE: near[w] = min(near.get(w, 99), d)
        out.append((m, unit(m.group(2)), near))
    return out


def changed(stem, ask):
    if not ASKS.search(ask) or ADDS.search(ask) or len(ask) > 220: return ""
    old, new, swap = numbers(stem), numbers(ask), {}
    if not old or not new or len(new) > 6: return ""
    gone = set()
    for i, (m, u, near) in enumerate(new):
        if i in gone: continue
        nxt = new[i + 1] if i + 1 < len(new) else None; mid = ask[m.end():nxt[0].start()] if nxt else ""
        a, b = (m, nxt[0]) if nxt and re.fullmatch(r"\s*(?:\w+\s+){0,2}?(?:were|was|is|became|becomes|changed? (?:in)?to|to|replaced (?:by|with)|->|→)\s*(?:an?\s+|only\s+)?", mid) else (nxt[0], m) if nxt and re.fullmatch(r"\s*(?:\w+\s+){0,2}?(?:instead of|and not|not|rather than)\s*", mid) else (None, m)
        if a:                                                                   # "the 4 ohm were 10 ohm": the old number is named
            gone.add(i + 1); U = unit(b.group(2)) or unit(a.group(2)); hit = [k for k, (x, v, _) in enumerate(old) if float(x.group(1)) == float(a.group(1)) and (v == U or not U or not v)]
        else:
            kin = [k for k, x in enumerate(old) if x[1] == u]; score = {k: sum(1 / (near[w] * old[k][2][w]) for w in near if w in old[k][2]) for k in kin}; best = sorted(kin, key=lambda k: -score[k])
            hit = best[:1] if best and score[best[0]] > 0 and (len(best) < 2 or score[best[0]] > 1.4 * score[best[1]]) else kin if len(kin) == 1 and any(w in KIND.get(u, "").split() for w in near) else []
        if len(hit) != 1 or hit[0] in swap: return ""
        swap[hit[0]] = b.group(1)
    for k in sorted(swap, reverse=True): m = old[k][0]; stem = stem[:m.start(1)] + swap[k] + stem[m.end(1):]
    return stem

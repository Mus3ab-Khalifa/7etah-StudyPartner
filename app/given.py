"""Compares the numbers the AI lists under "Given" with the question: a number that is in neither the question nor a table of constants was made up."""
import re

WORDS = dict(zip("one two three four five six seven eight nine ten eleven twelve".split(), range(1, 13))) | {"half": .5, "halved": .5, "third": 1 / 3, "quarter": .25, "double": 2, "doubled": 2, "twice": 2, "triple": 3, "tripled": 3, "thrice": 3, "dozen": 12, "zero": 0, "rest": 0, "hundred": 100, "thousand": 1000, "million": 1e6}
CONSTANTS = [9.8, 9.81, 10, 32, 8.314, 8.31, .0821, .08206, .0831, 62.4, 6.02e23, 6.022e23, 6.023e23, 1.6e-19, 1.602e-19, 9e9, 8.99e9, 8.988e9, 8.85e-12, 8.854e-12, 1.26e-6, 1.257e-6, 1e-7, 3e8, 2.998e8, 22.4, 22.7, 24.5, 273, 273.15, 298, 298.15, 1e-14, 96500, 96485, 4.18, 4.184, 4186, 1000, 1, 100, 760, 101.3, 101325, 1.013e5, 6.67e-11, 6.674e-11, 9.11e-31, 1.67e-27, 6.63e-34, 6.626e-34, 1.38e-23, 5.67e-8, .512, .51, 1.86, 2.18e-18, 1.097e7, 5.98e24, 6.37e6, 180, 360, 90, 3.14, 25, 55.5, 55.6]
NUM = re.compile(r"(?<![\w.])-?(\d+(?:,\d{3})+(?:\.\d+)?|\d*\.\d+|\d+)(?:\s?(?:×|x|\*|·)\s?10\s?\^?\s?\{?\(?([+-]?\d+)\)?\}?|e([+-]?\d+))?")
UNIT = re.compile(r"\s*(?:°|%|Ω|[µμmkcM]?(?:g|m|s|N|J|W|V|A|C|F|T|L|Pa|Hz|mol|eV|Ω)\b|K\b|M\b|atm\b|min\b|h\b|hours?\b|seconds?\b|met(?:er|re)s?\b|Wb\b|rad\b)")
SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺", "0123456789-+")


def plain(s):
    s = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺]+", lambda m: "^" + m.group().translate(SUP), s.replace("−", "-").replace("–", "-").replace("\\times", "×").replace("\\cdot", "·").replace("{,}", ","))
    s = re.sub(r"\\d?frac\{([^{}]+)\}\{([^{}]+)\}", r"\1/\2", s)
    return re.sub(r"\\(?:text|mathrm|mathbf|mathit)\{([^{}]*)\}", r"\1", s).replace("\\", " ").replace("$", " ")


def numbers(s, formulas=False, tail=False):
    """(value, as written) for every number; not the ones inside formulas and names such as H2O, CO₃²⁻ or x₁. With `tail`: also whether a unit follows."""
    s = plain(s); out = []
    s = re.sub(r"_\{?[\w+-]+\}?", " ", s) if not formulas else s
    for m in re.finditer(r"(?<![\w./])(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)(?!\.?\d|[A-Za-z_/])", s):                                       # 4/7 is one value
        if float(m.group(2)): out.append((float(m.group(1)) / float(m.group(2)), re.sub(r"\s", "", m.group()), True))
    s = re.sub(r"(?<![\w./])\d+(?:\.\d+)?\s*/\s*\d+(?:\.\d+)?(?!\.?\d|[A-Za-z_/])", " ", s)
    for m in NUM.finditer(s):
        try: v = float(m.group(1).replace(",", "")) * 10 ** int(m.group(2) or m.group(3) or 0)
        except (ValueError, OverflowError): continue
        out.append((v, m.group().strip(" -"), bool(UNIT.match(s, m.end()))))
    return out if tail else [x[:2] for x in out]


def made_up(text, answer, opts=None):
    """The numbers under "Given" that `text` (the question without its options, plus the notes the AI got) does not contain."""
    m = re.search(r"\*\*\s*Given\s*:?\s*\*\*\s*:?(.*?)(?=\n\s*\n|\n\s*\*\*|\n#|\Z)", answer, re.S)
    if not m: return []
    have = [abs(float(w)) for w in re.findall(r"\d*\.?\d+", plain(text).replace(",", ""))] + [abs(v) for v, _ in numbers(text, True)] + [WORDS[w] for w in re.findall(r"[a-z]+", text.lower()) if w in WORDS]
    near = lambda a, b: abs(a - b) <= .006 * max(abs(a), abs(b), 1e-30); few = sorted(set(have))[:24]
    base = have + [1 + h / 100 for h in few] + [abs(1 - h / 100) for h in few] + [f(a, b) for a in few for b in few for f in (lambda a, b: a + b, lambda a, b: abs(a - b), lambda a, b: a * b, lambda a, b: a / b if b else a)] + [h + t for h in few for t in (273, 273.15)] + [abs(h - t) for h in few for t in (273, 273.15, 90, 180, 100, 1)]
    scale = (1, 1e3, 1e-3, 1e2, 1e-2, 1e6, 1e-6, 1e9, 1e-9, 1e-4, 1e4, 10, .1, 60, 1 / 60, 3600, 1 / 3600, 3.6, 1 / 3.6, 1e-12, 1e-15, 1e-10, .5, 2)
    said = numbers(re.sub(r"[\d.]+\s*(?:\\text\{\s*)?g\s*/\s*mol", " ", m.group(1)), tail=True)                                  # molar masses are looked up, not given
    bad = [(v, w) for v, w, unit in said if not (abs(v) <= 10 and v == int(v) and not (unit and abs(v) > 1)) and not any(near(abs(v), b * f) for b in base for f in scale) and not any(near(abs(v), k) for k in CONSTANTS)]
    from_options = {L: {abs(v) for v, _ in numbers(t, True)} for L, t in (opts or {}).items()}
    if bad and sum(any(near(abs(v), x) for x in xs for v, _, _ in said) for xs in from_options.values()) > 1: return []           # "which solution is the most acidic?": the options hold the data
    return list(dict.fromkeys(w for _, w in bad))

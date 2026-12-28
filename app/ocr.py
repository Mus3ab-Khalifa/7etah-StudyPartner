"""Reads text from a screen snip with the OCR that is built into Windows (offline). It only serves to find the question in the library: the AI looks at the snip itself.
That reader drops or misreads different words at different sizes, so the snip is read at four sizes at once and the readings vote, piece by piece."""
import asyncio, collections, difflib, re, statistics
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter

SIZES, PAD, LARGEST = (1.2, 1.6, 2.1, 2.8), 30, 2560


def _prepare(img, s):
    q = img.scaled(max(1, int(img.width() * s)), max(1, int(img.height() * s)), Qt.IgnoreAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_Grayscale8).convertToFormat(QImage.Format_RGB32)      # grey: no coloured fringes
    o = QImage(q.width() + 2 * PAD, q.height() + 2 * PAD, QImage.Format_RGB32); o.fill(q.pixelColor(0, 0)); p = QPainter(o); p.drawImage(PAD, PAD, q); p.end(); return o


def straight(img, slant):
    """The picture turned so that its lines lie level."""
    if abs(slant) < .15: return img
    o = QImage(img.size(), QImage.Format_RGB32); o.fill(img.pixelColor(0, 0)); p = QPainter(o); p.setRenderHint(QPainter.SmoothPixmapTransform); x, y = img.width() / 2, img.height() / 2
    p.translate(x, y); p.rotate(-slant); p.translate(-x, -y); p.drawImage(0, 0, img); p.end(); return o


async def _words(img, s):
    """-> how slanted the lines are (degrees, clockwise), and [(x0, x1, y0, y1, text)] in the snip's own pixels. Windows reads a slanted picture as if it had been turned level around its middle: the places are those on straight(img, slant)"""
    from winrt.windows.globalization import Language
    from winrt.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage.streams import DataWriter
    eng = OcrEngine.try_create_from_language(Language("en-US")) or OcrEngine.try_create_from_user_profile_languages()
    if eng is None: return 0, []
    img = _prepare(img, s); w, h = img.width(), img.height(); dw = DataWriter(); dw.write_bytes(bytes(img.constBits())[: w * h * 4])
    res = await eng.recognize_async(SoftwareBitmap.create_copy_from_buffer(dw.detach_buffer(), BitmapPixelFormat.BGRA8, w, h)); out = []
    for ln in res.lines:
        rs = [(x.bounding_rect, x.text) for x in ln.words]; top, bot = min(r.y for r, _ in rs), max(r.y + r.height for r, _ in rs)           # the height of the line, so that a comma counts as high as its line
        out += [((r.x - PAD) / s, (r.x + r.width - PAD) / s, (top - PAD) / s, (bot - PAD) / s, t) for r, t in rs]
    return res.text_angle or 0, out


def _vote(reads):
    """The reading most of the others agree with."""
    seen = [r for r in reads if r]
    if not seen: return ""
    n = collections.Counter(seen); like = lambda a: sum(difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() for b in seen)
    return max(n, key=lambda t: (n[t] * 2 + like(t), len(t)))


HOLE = re.compile(r"\(?[A-Ea-e][).](?=\s*(?:\(?[B-Eb-e][).]|$))")                 # an answer option with nothing behind it
solid = lambda t: len(re.findall(r"\w", t))


def _merge(sets, one=False):
    """-> [(top, bottom, text, sure?)] line by line. one: the picture is a single line"""
    words = sorted(((y0 + y1) / 2, y1 - y0, x0, x1, t, k, y0, y1) for k, ws in enumerate(sets) for x0, x1, y0, y1, t in ws); rows, out = [], []
    for y, h, x0, x1, t, k, y0, y1 in words:
        if rows and (one or abs(rows[-1][0] - y) < 0.5 * min(h, rows[-1][1])): rows[-1][2].append((x0, x1, t, k, y0, y1)); rows[-1][0] += (y - rows[-1][0]) / len(rows[-1][2])
        else: rows.append([y, h, [(x0, x1, t, k, y0, y1)]])
    for _, h, ws in rows:
        ws.sort(); parts = []                                                  # cut the row where nobody saw a word: these cuts are the same for all readings
        for w in ws:
            if parts and w[0] < parts[-1][1] - 0.1 * h: parts[-1][1] = max(parts[-1][1], w[1]); parts[-1][2].append(w)
            else: parts.append([w[0], w[1], [w]])
        line, end, sure = "", None, True
        for x0, x1, p in parts:
            reads = [" ".join(w[2] for w in p if w[3] == k) for k in range(len(sets))]; t = _vote(reads); seen = sum(map(bool, reads))
            if seen * 2 <= len(sets): sure = False
            if seen > 1 or solid(t) > 1 or len(sets) < 3: line += ("" if end is None else "   " if x0 - end > 1.6 * h else " ") + t; end = x1
        if line: out.append((min(w[4] for w in ws), max(w[5] for w in ws), line, sure and not HOLE.search(line)))
    return out


async def _look_again(img, rows):
    """Short lines such as "(C) 8 m/s²" are easily overlooked on a full snip. Where the readings do not agree, read only that line, larger."""
    out = []
    for y0, y1, t, sure in rows:
        if not sure:
            h = y1 - y0; cut = img.copy(0, max(0, int(y0 - .35 * h)), img.width(), int(1.7 * h) + 1); top = LARGEST - 2 * PAD; sizes = {min(s, top / max(1, cut.width())) for s in (2, 2.6, 3.2, 4)}
            mid = cut.height() / 2; again = _merge([[w for w in ws if abs((w[2] + w[3]) / 2 - mid) < .45 * h] for _, ws in await asyncio.gather(*[_words(cut, s) for s in sizes])], one=True); new = "   ".join(x[2] for x in again)
            if (len(HOLE.findall(new)), -solid(new)) <= (len(HOLE.findall(t)), -.8 * solid(t)): t = new
            elif not solid(new) and solid(t) < 4: continue
        out.append(t)
    return "\n".join(out)


UP = str.maketrans("0123456789-−–", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁻⁻")


def _raise(t):
    """Raised digits and unit signs come back as look-alikes: put them back where they are certain."""
    t = re.sub(r"\brn(?=/s)", "m", t); t = re.sub(r"(?<=\d) ?[gu](?=[FC]\b)", " µ", t); t = re.sub(r"(?<=\d )(k?)Q(?![\w=]| =)", r"\1Ω", t); t = re.sub(r"(?<=\d )([vw])(?=\s|[.,?)]|$)", lambda m: m.group(1).upper(), t)
    t = re.sub(r"(?<=m/s)[2:]\b|(?<=m/s)2(?!\d)", "²", t); t = re.sub(r"(?<=\d )([cmk]?m)([23])(?![\d\w])", lambda m: m.group(1) + m.group(2).translate(UP), t)
    return re.sub(r"(?<=\d)\s*[x×X]\s*10\s?([-−–]\s?\d{1,2}|\d)(?![\d.])", lambda m: " × 10" + m.group(1).replace(" ", "").translate(UP), t)


def read(img: QImage) -> tuple[str, float, list]:
    """-> the text, how high its lines are (0 = no text found), and [(how slanted the lines are, the words with their places)], once for each size"""
    if img.isNull(): return "", 0, []
    top = LARGEST - 2 * PAD; big = max(img.width(), img.height()); sizes = sorted({min(s, top / big) for s in SIZES})
    if len(sizes) == 1: sizes = [sizes[0], sizes[0] * .8, sizes[0] * .65]

    async def work():
        sets = await asyncio.gather(*[_words(img, s) for s in sizes]); rows = _merge([ws for _, ws in sets]); high = [b - t for t, b, x, _ in rows if solid(x) > 2]; slants = [a for a, ws in sets if ws]
        return await _look_again(straight(img, statistics.median(slants)) if slants else img, rows), statistics.median(high) if high else 0, sets
    try: t, h, sets = asyncio.run(work()); return _raise(t).strip(), h, sets
    except Exception: return "", 0, []

"""Knows the printed exam papers by sight: which question of which paper is on this snip?
It goes by where the words stand, not only by what they say. Two questions with the same words but another figure or other numbers are never laid out in the same way,
so a snip that fits a page like a tracing is that very question, with its figure. Then the answer key can be opened, and nothing has to be guessed from the picture."""
import cmath, collections, json, math, re, zlib

plain = lambda t: re.sub(r"[\W_]+", "", t.lower())
LOOKS = str.maketrans("il|o", "1110")                                          # the text reader mixes these up from one size to the next
FEW = 6                                                                        # so many words have to stand in their places, at the very least


def tidy(words):
    """[(x0, x1, y0, y1, text)] -> [(x, y, height, letters)]: the middle of each word that says something"""
    out = []
    for x0, x1, y0, y1, t in words:
        t = plain(t)
        if t: out.append(((x0 + x1) / 2, (y0 + y1) / 2, y1 - y0, t.translate(LOOKS)))
    return out


def pack(words): return zlib.compress(json.dumps([[round(x), round(y), round(h), t] for x, y, h, t in words], ensure_ascii=False, separators=(",", ":")).encode(), 9)
def unpack(b): return [tuple(w) for w in json.loads(zlib.decompress(b))]


class Sheet:
    """One page, ready to have snips laid on it."""

    def __init__(self, words):
        self.at = collections.defaultdict(list); hs = sorted(w[2] for w in words); self.h = hs[len(hs) // 2] if hs else 20
        for x, y, h, t in words: self.at[t].append((x, y))

    def hits(self, words, s, tx, ty):
        """The words of the snip that find themselves in their place, if the snip is laid on the page like this."""
        near, high, out = .9 * self.h, .55 * self.h, []
        for w in words:
            X, Y = s * w[0] + tx, s * w[1] + ty; wide = near + .12 * self.h * len(w[3])
            if any(abs(X - x) < wide and abs(Y - y) < high for x, y in self.at.get(w[3], ())): out.append(w)
        return out

    def fit(self, words):
        """How does the snip lie on this page? -> (scale, shift x, shift y, the words that fit) or None. Two words that stand far apart give a guess; the guess under which most words fit is it."""
        sure = sorted((w for w in words if len(w[3]) > 3 and 0 < len(self.at.get(w[3], ())) < 4), key=lambda w: (len(self.at[w[3]]), -len(w[3])))[:22]; best = None
        for i, a in enumerate(sure):
            for b in sure[i + 1:]:
                dx, dy = b[0] - a[0], b[1] - a[1]; far = math.hypot(dx, dy)
                if far < 4 * a[2]: continue
                for ax, ay in self.at[a[3]]:
                    for bx, by in self.at[b[3]]:
                        s = math.hypot(bx - ax, by - ay) / far
                        if not .15 < s < 8 or abs(bx - ax - s * dx) + abs(by - ay - s * dy) > .06 * s * far + .5 * self.h: continue
                        tx, ty = ax - s * a[0], ay - s * a[1]; n = len(self.hits(sure, s, tx, ty))
                        if best is None or n > best[0]: best = (n, s, tx, ty)
            if best and best[0] >= .8 * len(sure): break
        if not best or best[0] < 3: return None
        _, s, tx, ty = best
        for _ in range(2):                                                     # settle it with all the words that fit
            on = [(w, min(self.at[w[3]], key=lambda p: abs(p[0] - s * w[0] - tx) + abs(p[1] - s * w[1] - ty))) for w in self.hits(words, s, tx, ty) if len(w[3]) > 1]
            if len(on) < 3: return None
            mx, my = sum(w[0] for w, _ in on) / len(on), sum(w[1] for w, _ in on) / len(on); px, py = sum(p[0] for _, p in on) / len(on), sum(p[1] for _, p in on) / len(on)
            up = sum((w[0] - mx) * (p[0] - px) + (w[1] - my) * (p[1] - py) for w, p in on); down = sum((w[0] - mx) ** 2 + (w[1] - my) ** 2 for w, _ in on)
            if down <= 0 or up <= 0: return None
            s = up / down; tx, ty = px - s * mx, py - s * my
        return s, tx, ty, self.hits(words, s, tx, ty)


SMALL = 2                                                                      # the pages are kept this many times smaller, in grey
TILE = 16


def _tile(buf, line, x, y):
    p = b"".join([buf[(y + r) * line + x:(y + r) * line + x + TILE] for r in range(TILE)]); m = sum(p) / 256; return p, m, max(0, math.sumprod(p, p) / 256 - m * m)


def _like(a, b): return (math.sumprod(a[0], b[0]) / 256 - a[1] * b[1]) / max(1, (a[2] * b[2]) ** .5)


def _over(img, page, z, t, div, step, enough, reach, half=False, top=0, bottom=1e9):
    """Lays the snip over the picture of the page (div times smaller than the page), tile by tile; each tile looks for its own best place close by. A dot p of the snip belongs to z * p + t on the page (complex numbers: z turns and scales).
    -> [(how alike -1..1, how strong the print is (1 and more: letters and lines, less: grey shading), where on the snip, where on the page)]. reach: how far a tile may look; half: also half a dot further."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter
    k, turn = abs(z) / div, cmath.phase(z); W, H = img.width() * k, img.height() * k; corners = [cmath.rect(1, turn) * complex(x, y) + t / div for x in (0, W) for y in (0, H)]; ix, iy = math.floor(min(c.real for c in corners)) - reach, math.floor(min(c.imag for c in corners)) - reach
    w, h, rim = math.ceil(max(c.real for c in corners)) - ix - reach + 1, math.ceil(max(c.imag for c in corners)) - iy - reach + 1, math.ceil(abs(math.sin(turn)) * max(W, H)) + 1
    if min(w, h) < TILE + 2 * rim or w * h > 4e6: return []
    pic = img.convertToFormat(QImage.Format_RGB32).scaled(max(1, round(2 * W)), max(1, round(2 * H)), Qt.IgnoreAspectRatio, Qt.SmoothTransformation); mine, steps = [], (0, 1) if half else (0,); moves = [((half - 2 * a) / 4, (half - 2 * b) / 4) for a in steps for b in steps]
    two = QImage(2 * w + 2, 2 * h + 2, QImage.Format_RGB32); two.fill(0xffffffff); p = QPainter(two); p.setRenderHint(QPainter.SmoothPixmapTransform); p.translate(2 * (t.real / div - ix - reach) + half / 2, 2 * (t.imag / div - iy - reach) + half / 2); p.rotate(math.degrees(turn)); p.scale(1.00001 * 2 * W / pic.width(), 1.00001 * 2 * H / pic.height()); p.drawImage(0, 0, pic); p.end()
    for a in steps:                                                            # drawn twice as large, so that half a dot is a whole one (Qt rounds a picture that is only moved to whole dots)
        for b in steps: o = two.copy(a, b, 2 * w, 2 * h).scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_Grayscale8); mine.append((bytes(o.constBits()), o.bytesPerLine()))
    b = page.copy(ix, iy, w + 2 * reach, h + 2 * reach); B, lb = bytes(b.constBits()), b.bytesPerLine(); last = (0, reach, reach); out, bad = [], 0                       # what lies outside the page is black, so it never fits
    around = sorted(((v, x, y) for v in range(len(mine)) for x in range(2 * reach + 1) for y in range(2 * reach + 1)), key=lambda c: (c[1] - reach) ** 2 + (c[2] - reach) ** 2)
    places = lambda size: sorted({*range(rim, size - TILE - rim + 1, step), size - TILE - rim})      # the last one lies flush with the edge
    for y in places(h):
        if not top <= (y + iy + reach + TILE / 2) * div < bottom: continue
        for x in places(w):
            q, c = _tile(*mine[0], x, y), _tile(B, lb, x + reach, y + reach); ink = max(q[2], c[2])
            if ink < 250: continue                                             # empty paper on both
            best, at = -1, last
            for v, dx, dy in [last] + around:
                r = _like(_tile(*mine[v], x, y) if v else q, _tile(B, lb, x + dx, y + dy))
                if r > best:
                    best, at = r, (v, dx, dy)
                    if r > enough: last = at; break
            here = complex(x + 8 + ix + reach, y + 8 + iy + reach) * div - complex(*moves[at[0]]) * div; out.append((best, ink ** .5 / 30, (here - t) / z, complex(x + ix + at[1] + 8, y + iy + at[2] + 8) * div)); bad += best < .65
            if half and bad > 25 and bad > .5 * len(out): return out           # not this page
    return out


def _settle(pairs):
    """The turn, scale and shift that lead from the first points to the second ones -> (z, t)"""
    a, b = (sum(p[i] for p in pairs) / len(pairs) for i in (0, 1)); down = sum(abs(p[0] - a) ** 2 for p in pairs)
    if down <= 0: return None
    z = sum((p[1] - b) * (p[0] - a).conjugate() for p in pairs) / down; return (z, b - z * a) if z else None


def same_print(img, page, s, tx, ty, top=0, bottom=1e9):
    """Text alone can repeat, and an old question can come back with another number in it. So the snip is laid over the picture of the page like a tracing.
    -> (how much of the print is the same 0..1, the places that do not look the same [(how alike, x, y)], or None if the snip does not lie well enough to say that). First roughly, which also puts the snip straight; then finely, where one other digit already shows."""
    from PySide6.QtCore import Qt
    rough = page.scaled(max(1, page.width() // 2), max(1, page.height() // 2), Qt.IgnoreAspectRatio, Qt.SmoothTransformation); div = 2 * SMALL; seen = _over(img, rough, complex(s), complex(tx, ty), div, TILE, .8, 5, top=top, bottom=bottom)
    if len(seen) < 6: return 0, None
    part = lambda seen, least: sum(min(1, x[1]) for x in seen if x[0] > least) / sum(min(1, x[1]) for x in seen); share = round(part(seen, .65), 2)
    if share < .3: return share, None
    for again in range(2):
        on = [x[2:] for x in seen if x[0] > .75]
        for limit in (3 * div, 1.2 * div, .8 * div):
            new = _settle(on) if len(on) > 5 else None
            if not new or not .95 < abs(new[0]) / s < 1.05 or abs(cmath.phase(new[0])) > .1: return share, None
            z, t = new; on = [p for p in on if abs(z * p[0] + t - p[1]) < limit]
        if len(on) > .8 * len(seen): break                                     # else the photo of a page that is a little turned or bent: once more, from this better place
        seen = _over(img, rough, z, t, div, TILE, .8, 4, top=top, bottom=bottom)
        if len(seen) < 6: return share, None
        share = max(share, round(part(seen, .65), 2))
    seen = _over(img, page, z, t, SMALL, TILE // 2, .87, 2, half=True, top=top, bottom=bottom)
    if len(seen) < 12: return share, None
    return round(part(seen, .8), 3), [(x[0], x[3].real, x[3].imag) for x in seen if x[0] < (.8 if x[1] > .85 else .6)]            # the speckles of grey shading are never quite the same


def changed(sheet, readings, s, tx, ty, places):
    """Of the places that do not look the same: how many are really different? Another program draws the same page with slightly other edges. Where the text reader finds the same words on both, nothing was changed."""
    h, n = sheet.h, 0; page = [(x, y, t) for t, ps in sheet.at.items() for x, y in ps]; mine = [[(s * w[0] + tx, s * w[1] + ty, w[3]) for w in ws] for ws in readings]
    near = lambda ws, x, y: [w for w in ws if abs(w[0] - x) < TILE + .25 * h * len(w[2]) and abs(w[1] - y) < TILE + .25 * h]
    same = lambda w, ws: any(v[2] == w[2] and abs(v[0] - w[0]) < .9 * h + .12 * h * len(w[2]) and abs(v[1] - w[1]) < .55 * h for v in ws)
    for r, x, y in places:
        there, here = near(page, x, y), [near(ws, x, y) for ws in mine]; both = there and all(any(same(w, ws) for ws in mine) for w in there); other = any(re.search(r"\d", w[2]) and not same(w, page) and sum(same(w, ws) for ws in mine) > 1 for ws in here for w in ws)
        n += r < .5 or not both or other
    return n


class Pages:
    def __init__(self, db):
        """db: a function that gives this thread's connection to the library"""
        self.db, self.sheets = db, {}; self.spots = collections.defaultdict(list)
        try:
            for q, p, y0, y1 in db().execute("select q,page,y0,y1 from spot order by page,y0"): self.spots[p].append((q, y0, y1))
        except Exception: self.spots = {}

    def sheet(self, p):
        if p not in self.sheets:
            if len(self.sheets) > 60: self.sheets.clear()
            self.sheets[p] = Sheet(unpack(self.db().execute("select words from page where id=?", (p,)).fetchone()[0]))
        return self.sheets[p]

    def lay(self, readings, skip=()):
        """On which pages does the snip lie? -> [(how much of its words fit 0..1, how many, page, scale, shift x, shift y, the heights of its words on the page, how slanted that reading saw it)], best first"""
        sets = [(a, w) for a, w in ((a, tidy(ws)) for a, ws in readings) if len(w) >= FEW]; many = collections.Counter(t for _, ws in sets for t in {w[3] for w in ws if len(w[3]) > 2})
        if not self.spots or len(many) < 3: return []
        ask = " OR ".join(f'"{t}"' for t, _ in sorted(many.items(), key=lambda x: (-x[1], -len(x[0])))[:40]); out = []
        for p, in self.db().execute("select rowid from pf where pf match ? order by bm25(pf) limit 12", (ask,)).fetchall():
            if p in skip: continue
            sheet = self.sheet(p); best = None
            for a, ws in sets:
                f = sheet.fit(ws)
                if f and len(f[3]) >= FEW:
                    n = sum(min(4, len(w[3])) for w in f[3]) / sum(min(4, len(w[3])) for w in ws)
                    if best is None or n > best[0]: best = (n, len(f[3]), p, *f[:3], [f[0] * w[1] + f[2] for w in ws], a)
            if best and best[0] >= .6: out.append(best)
        return sorted(out, key=lambda x: -x[0])

    def find(self, readings, img, skip=()):
        """readings: what ocr.read gives, the words of the snip once for each size; img: the snip itself. -> [(id of the question, how much of the print is the same, how much of the words, how many places are clearly different, share of the snip that belongs to the question, share of the question that is on the snip)], best first.
        Empty if no page fits, or if the snip shows more than one question, or only a small part of one."""
        from PySide6.QtGui import QImage
        from ocr import straight
        out = []
        for n, count, p, s, tx, ty, ys, slant in self.lay(readings, skip):
            top, bottom, line = ty, ty + s * img.height(), self.sheet(p).h; full = {}
            for q, y0, y1 in self.spots[p]:
                mine, seen = sum(y0 <= y < y1 for y in ys) / len(ys), max(0, min(y1, bottom) - max(y0, top)) / max(1, y1 - y0)
                if mine and seen: full[q] = (mine, seen, y0 >= top - 1.6 * line, y0, y1)
            whole = [q for q, (mine, seen, *_) in full.items() if mine > .25 and seen > .5]
            if len(whole) > 1 or not full: continue
            q, (mine, seen, starts, y0, y1) = max(full.items(), key=lambda x: x[1][0])
            if mine < .6 or seen < .45 and not (starts and seen > .3): continue
            row = self.db().execute("select small from page where id=?", (p,)).fetchone(); same, odd = same_print(straight(img, slant), QImage.fromData(row[0]).convertToFormat(QImage.Format_Grayscale8), s, tx, ty, y0, y1) if row and row[0] else (0, None)
            odd = 99 if odd is None else changed(self.sheet(p), [w for w in (tidy(ws) for _, ws in readings) if len(w) >= FEW], s, tx, ty, odd); out.append((q, same, round(n, 2), odd, round(mine, 2), round(seen, 2)))
        return sorted(out, key=lambda x: (-x[1], -x[2]))

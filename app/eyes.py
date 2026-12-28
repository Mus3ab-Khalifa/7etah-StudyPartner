"""Gets a snip ready for the AI's eyes: empty edges off, the text at a size at which it can just be read, and a small figure once more below it, enlarged. Every bit of 32 x 32 points costs about 0.07 seconds, so no larger than needed."""
import base64, collections, hashlib, re
from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRect, Qt
from PySide6.QtGui import QImage, QPainter, QTransform

Picture = collections.namedtuple("Picture", "data tokens id twice")            # twice: the figure is there once more, enlarged
BIT, MOST, LEAST = 32, 760, 150                             # the AI sees a picture in bits of this size; the most and the fewest of them
FIGURE, DRAWN = 250, 420                                    # so many of them for a figure that is shown again, and for a snip that is mostly figure


def _span(img, k=26):
    """First and last row in which something is drawn."""
    w, h, s, b = img.width(), img.height(), img.bytesPerLine(), bytes(img.constBits()); ink = [y for y in range(h) if max(r := b[y * s:y * s + w]) - min(r) > k]
    return (ink[0], ink[-1]) if ink else (0, h - 1)


def edges(img, pad=12):
    """The part of the snip that is not empty."""
    g = img.convertToFormat(QImage.Format_Grayscale8); t, b = _span(g); l, r = _span(g.transformed(QTransform(0, 1, 1, 0, 0, 0)))
    box = QRect(l - pad, t - pad, r - l + 1 + 2 * pad, b - t + 1 + 2 * pad).intersected(img.rect()); return box if box.width() > 24 and box.height() > 24 else img.rect()


OPTION = re.compile(r"^\W?[A-Ea-e]\s?[-.):]")


def figure(img, words, high):
    """The box around what is drawn on the snip (not written), or None. words: [(x0, x1, y0, y1, text)] in its own points; high: how high its lines are."""
    B = 8; g = img.convertToFormat(QImage.Format_Grayscale8); W, HH = g.width(), g.height(); s, b = g.bytesPerLine(), bytes(g.constBits()); nx, ny = W // B, HH // B; high = high or 24
    if nx < 12 or ny < 8: return None
    rows = []                                                                 # the lines of text
    for w in sorted(words, key=lambda w: w[0]):
        m = (w[2] + w[3]) / 2; r = next((r for r in rows if abs(r[0] - m) < .55 * high and w[0] - r[1][-1][1] < (8 if len(r[1]) == 1 and OPTION.match(r[1][0][4]) else 1.8) * high), None)      # far away on the same line: a label of the figure
        if r: r[1].append(w)
        else: rows.append((m, [w]))
    taken, loose = bytearray(nx * ny), []
    for m, ws in rows:                                                        # no word counts as drawn. A line of several words or a choice is surely text; single words and numbers may be labels of the figure
        t = " ".join(w[4] for w in ws); sure = sum(len(re.sub(r"[^A-Za-z]", "", w[4])) > 2 for w in ws) > 2 or bool(OPTION.match(t)); loose += [] if sure else ws; a, c = (high, .35 * high) if sure else (3, 3)
        for x0, x1, y0, y1 in [(min(w[0] for w in ws), max(w[1] for w in ws), min(w[2] for w in ws), max(w[3] for w in ws))] if sure else [w[:4] for w in ws]:
            for j in range(max(0, int(y0 - c) // B), min(ny, int(y1 + c) // B + 1)):
                for i in range(max(0, int(x0 - a) // B), min(nx, int(x1 + a) // B + 1)): taken[j * nx + i] = 1
    ink = bytearray(nx * ny)
    for j in range(ny):
        rs = [b[y * s:y * s + W] for y in range(j * B, j * B + B)]
        for i in range(nx): c = b"".join([r[i * B:i * B + B] for r in rs]); ink[j * nx + i] = max(c) - min(c) > 45 or max(c) < 190
    # frames of tables: lines that run through nearly the whole snip, one bit thick
    for j in range(ny):
        if sum(ink[j * nx:j * nx + nx]) > .8 * nx and (j < 1 or sum(ink[(j - 1) * nx:j * nx]) < .55 * nx or j > ny - 2 or sum(ink[(j + 1) * nx:(j + 2) * nx]) < .55 * nx):
            for i in range(nx): taken[j * nx + i] = 1
    for i in range(nx):
        if sum(ink[i::nx]) > .8 * ny:
            for j in range(ny): taken[j * nx + i] = 1
    for a in range(nx * ny):
        if taken[a]: ink[a] = 0
    seen, out = bytearray(nx * ny), []; R = 2                                 # drawn bits that lie close to each other are one thing
    for a in range(nx * ny):
        if not ink[a] or seen[a]: continue
        stack, box, n = [a], [nx, ny, 0, 0], 0; seen[a] = 1
        while stack:
            k = stack.pop(); y, x = divmod(k, nx); n += 1; box = [min(box[0], x), min(box[1], y), max(box[2], x), max(box[3], y)]
            for v in range(max(0, y - R), min(ny, y + R + 1)):
                for u in range(max(0, x - R), min(nx, x + R + 1)):
                    m = v * nx + u
                    if ink[m] and not seen[m]: seen[m] = 1; stack.append(m)
        w, h = (box[2] - box[0] + 1) * B, (box[3] - box[1] + 1) * B
        if max(w, h) > 2.6 * high and min(w, h) > .6 * high and n > 8: out.append([box[0] * B, box[1] * B, box[2] * B + B, box[3] * B + B, w * h, w * h])
    if not out: return None
    left = min((w[0] for m, ws in rows if len(ws) > 3 for w in ws), default=0); out = [o for o in out if not (o[2] - o[0] < 3 * high and o[0] < left + 2.5 * high)] or out      # A, B, C, D in front of the choices, which the text reader has missed
    away = lambda o, c: max(o[0] - c[2], c[0] - o[2], o[1] - c[3], c[1] - o[3])                                 # the gap between two boxes
    while pair := next(((a, b) for a in out for b in out if a is not b and away(a, b) < high), None):           # a word in the middle had cut it in two
        a, b = pair; out = [o for o in out if o is not a and o is not b]; m = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]; out.append(m + [(m[2] - m[0]) * (m[3] - m[1]), max(a[5], b[5])])                        # the last number: its largest piece
    big = max(out, key=lambda o: o[4]); flat = lambda o: o[3] - o[1] < 1.9 * high
    use = [o for o in out if away(o, big) < 2 * high or (o[5] >= .38 * big[5] or o[4] > .1 * big[4]) and (flat(big) or not flat(o))]     # small or flat and by itself: a formula or a row of letters that the text reader could not read
    c = [min(o[0] for o in use), min(o[1] for o in use), max(o[2] for o in use), max(o[3] for o in use)]
    for _ in range(2):                                                        # its labels
        for w in loose:
            if away((w[0], w[2], w[1], w[3]), c) < 1.1 * high: c = [min(c[0], w[0]), min(c[1], w[2]), max(c[2], w[1]), max(c[3], w[3])]
    p = .5 * high; x0, y0, x1, y1 = max(0, int(c[0] - p)), max(0, int(c[1] - p)), min(W, int(c[2] + p)), min(HH, int(c[3] + p))
    return (x0, y0, x1 - x0, y1 - y0) if min(x1 - x0, y1 - y0) > 2.6 * high else None


def size(w, h, print_height=0, least=LEAST):
    """The size to look at. print_height: how high a line of its text is (0 = not known)."""
    k = 21 / print_height if print_height else 1; k = max(.35, min(k, 2.2)); n = w * h * k * k / BIT ** 2
    if n > MOST: k *= (MOST / n) ** .5
    elif n < least: k *= min(max(1.8, 1.4 / k), (least / n) ** .5)
    return max(BIT, round(w * k)), max(BIT, round(h * k))


def prepare(img, print_height=0, words=()):
    """words: what the text reader found, [(x0, x1, y0, y1, text)] in the snip's own points"""
    def scaled(q, a, b): return q if (a, b) == (q.width(), q.height()) else q.scaled(a, b, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    box, gap, twice = edges(img), BIT // 2, False; W, H = box.width(), box.height(); f = figure(img, words, print_height) if words else None; w, h = size(W, H, print_height); k = w / W; z = 0
    if f: z = min(3.2 * k, 2.5, (FIGURE * BIT ** 2 / (f[2] * f[3])) ** .5)     # how much larger than on the screen the figure can be shown
    if z > 1.45 * k and f[2] * f[3] < .5 * W * H:
        fw, fh = round(f[2] * z), round(f[3] * z); below, beside = (max(w, fw), h + gap + fh), (w + gap + fw, max(h, fh)); one = beside if beside[0] * beside[1] < below[0] * below[1] else below
        s = QImage(*one, QImage.Format_RGB888); s.fill(Qt.white); p = QPainter(s); p.drawImage(0, 0, scaled(img.copy(box), w, h)); twice = True
        if one is below: p.fillRect(0, h + gap // 2 - 1, one[0], 2, Qt.gray); p.drawImage(0, h + gap, scaled(img.copy(*f), fw, fh))
        else: p.fillRect(w + gap // 2 - 1, 0, 2, one[1], Qt.gray); p.drawImage(w + gap, 0, scaled(img.copy(*f), fw, fh))
        p.end()
    else: s = scaled(img.copy(box), *size(W, H, print_height, DRAWN if f or not words else LEAST)).convertToFormat(QImage.Format_RGB888)      # the figure fills most of the snip
    b = QByteArray(); q = QBuffer(b); q.open(QIODevice.WriteOnly); s.save(q, "PNG"); d = bytes(b.toBase64()).decode()
    return Picture(d, max(1, round(s.width() / BIT)) * max(1, round(s.height() / BIT)), hashlib.md5(d.encode()).hexdigest(), twice)

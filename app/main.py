"""7etah: a floating, fully offline study tutor for Windows."""
import base64, ctypes, hashlib, json, os, random, re, sqlite3, sys, threading, time, traceback, winreg
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes

FROZEN = getattr(sys, "frozen", False)
CODE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
ROOT = os.environ.get("APP_ROOT") or (os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, "data")
USER = os.environ.get("APP_USER") or DATA                       # settings, progress and logs
# The window's content is drawn by the web view that is part of Windows (WebView2). It is cut off from the network:
# every host name is made unresolvable, on top of the page's own rule that it may load nothing but its own files.
os.environ["QT_WEBVIEW_PLUGIN"] = "webview2"
os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = ('--host-resolver-rules="MAP * ~NOTFOUND" --disable-background-networking --disable-component-update --disable-sync --no-pings --no-first-run '
    '--disable-features=msSmartScreenProtection,msEdgeUpdate,OptimizationHints,CalculateNativeWinOcclusion --renderer-process-limit=1 --disk-cache-size=1048576')

from PySide6.QtCore import (QAbstractNativeEventFilter, QBuffer, QByteArray, QEvent, QIODevice, QObject, QPoint, QPointF, QRect, QRectF, QSettings, QStorageInfo, QTimer, Qt, QUrl, Signal, Slot)
from PySide6.QtGui import (QColor, QGuiApplication, QIcon, QImage, QPainter, QPainterPath, QPen, QPixmap)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWebView import QtWebView, QWebView, QWebViewSettings
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QProgressDialog, QSystemTrayIcon, QVBoxLayout, QWidget

import eyes
import ocr
import visual
from kb import figure_line, split_options
from los import LOS, SUBJECTS, for_subject
from server import Engine
from tutor import Tutor

APP, OLD = os.environ.get("APP_NAME", "7etah"), "StudyBuddy"          # OLD: the program's former name
DEFAULTS = {"theme": "auto", "size": 14.5, "reveal": False, "autostart": False, "bubble": None, "win": None}
RUN_KEY = r"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run"
BLUE, YEL = QColor("#2747e6"), QColor("#ffe45c")


# ------------------------------------------------------------------- settings / progress
class Store:
    def __init__(self):
        self.path = os.path.join(USER, "settings.json"); self.v = dict(DEFAULTS)
        try: self.v.update(json.load(open(self.path, encoding="utf-8")))
        except (OSError, ValueError): pass

    def set(self, k, v):
        self.v[k] = v; tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(self.v, f, indent=1)
        os.replace(tmp, self.path)


class Progress:
    def __init__(self):
        self.db = sqlite3.connect(os.path.join(USER, "progress.sqlite"), check_same_thread=False)
        self.db.execute("create table if not exists done(ts real, q text, lo text, ok int)"); self.lock = threading.Lock()

    def add(self, q, lo, ok):
        with self.lock: self.db.execute("insert into done values(?,?,?,?)", (time.time(), q, lo, int(ok))); self.db.commit()

    def by_lo(self): return {lo: (n, int(r or 0)) for lo, n, r in self.db.execute("select lo,count(*),sum(ok) from done group by lo")}
    def days(self):
        """How many were answered on each of the last seven days."""
        n = dict(self.db.execute("select date(ts,'unixepoch','localtime'),count(*) from done where ts>? group by 1", (time.time() - 7 * 86400,)))
        return [{"d": time.strftime("%a", t), "n": n.get(time.strftime("%Y-%m-%d", t), 0)} for t in (time.localtime(time.time() - 86400 * i) for i in range(6, -1, -1))]
    def last(self): return dict(self.db.execute("select q,ok from (select q,ok,max(ts) from done group by q)"))


def qkey(question): return hashlib.md5(re.sub(r"\W+", "", question.lower()).encode()).hexdigest()


# ------------------------------------------------------------------- the hidden engine
SERVER, BRAIN, EYES = r"engine\llama-server.exe", r"models\Qwen3.5-4B-Q4_K_M.gguf", r"models\mmproj-Qwen3.5-4B-Q8_0.gguf"
PIECES = os.path.join(ROOT, "models", "pieces")                 # GitHub takes no file over 100 MB, so a downloaded copy brings the AI in pieces


def in_pieces():
    """-> the files of the AI that still have to be put together: {name: {size, pieces, sha256}}"""
    try: plan = json.load(open(os.path.join(PIECES, "pieces.json"), encoding="utf-8"))
    except (OSError, ValueError): return {}
    return {n: p for n, p in plan.items() if not os.path.exists(os.path.join(ROOT, "models", n))}


def put_together(plan):
    """Only at the first start. A file gets its name when it is complete and its checksum is right; the pieces go when everything is there. -> what went wrong, or nothing"""
    size, done = sum(p["size"] for p in plan.values()), 0; part = lambda n, i: os.path.join(PIECES, f"{n}.{i:03}")
    gone = [part(n, i) for n, p in plan.items() for i in range(1, p["pieces"] + 1) if not os.path.exists(part(n, i))]
    if gone: return f"Pieces of the AI are missing: {len(gone)} of {sum(p['pieces'] for p in plan.values())}. The first one is\n\n{gone[0]}\n\nDownload {APP} again and unpack all of it."
    if QStorageInfo(ROOT).bytesAvailable() < size + 2 ** 28: return f"The AI needs {(size + 2 ** 28) / 1e9:.1f} GB of free space on this disk for a moment. Make some room, then start {APP} again."
    box = QProgressDialog(f"{APP} is putting its AI together.\nThis happens only once and can take a few minutes.", "Not now", 0, size >> 20); box.setWindowTitle(APP); box.setWindowModality(Qt.WindowModality.ApplicationModal); box.setMinimumDuration(0); box.setMinimumWidth(380); box.setAutoReset(False); box.setValue(0)
    new = ""
    try:
        for n, p in plan.items():
            h, new = hashlib.sha256(), os.path.join(ROOT, "models", n + ".new")
            with open(new, "wb") as o:
                for i in range(1, p["pieces"] + 1):
                    with open(part(n, i), "rb") as f:
                        while d := f.read(1 << 22):
                            o.write(d); h.update(d); done += len(d); box.setValue(done >> 20)
                            if box.wasCanceled(): raise InterruptedError
            if h.hexdigest() != p["sha256"]: return f"A piece of the AI is damaged. Download {APP} again and unpack all of it."
            os.replace(new, new[:-4])
    except InterruptedError: return f"The AI is not ready yet. {APP} asks again at the next start."
    except OSError as e: return f"The AI could not be put together: {e}"
    finally:
        box.close()
        if os.path.exists(new):
            try: os.remove(new)
            except OSError: pass
    if not os.path.exists(os.path.join(ROOT, os.pardir, ".git")):          # in a folder that belongs to Git they are still needed
        try:
            for n, p in json.load(open(os.path.join(PIECES, "pieces.json"), encoding="utf-8")).items(): [os.remove(part(n, i)) for i in range(1, p["pieces"] + 1) if os.path.exists(part(n, i))]
            os.remove(os.path.join(PIECES, "pieces.json")); os.rmdir(PIECES)
        except OSError: pass
    return ""


class AI(Engine):
    def start(self, wait=180, see=False):
        gone = [f for f in [SERVER, BRAIN] + [EYES] * see if not os.path.exists(os.path.join(ROOT, f))]
        if gone and os.path.basename(gone[0]) in in_pieces(): raise RuntimeError(f"The AI is still in pieces. Close {APP} (right-click its round button) and start it again, then it puts them together.")
        if gone: raise RuntimeError(f"The AI cannot start, this file is missing: {os.path.join(ROOT, gone[0])}")
        super().start(wait, see)


def engine():
    """Nothing runs until a question needs the AI. Not repacked: it is ready in 3 seconds and Windows can take the memory back at any time."""
    own, logs = os.path.join(USER, "engine"), os.path.join(USER, "logs"); os.makedirs(own, exist_ok=True); os.makedirs(logs, exist_ok=True)
    return AI(os.path.join(ROOT, SERVER), ["-m", os.path.join(ROOT, BRAIN), "--no-ui", "-np", "1", "-c", "4096", "-t", str(max(2, (os.cpu_count() or 4) - 1)),
              "--no-repack", "--fit", "off", "--slot-save-path", own], os.path.join(logs, "engine.log"), eyes=os.path.join(ROOT, EYES))


# ------------------------------------------------------------------- page <-> Python
class Api(QObject):
    push = Signal(str, str)
    _snipped = Signal(str, int, bool)
    _out = Signal(str, str)                                # worker threads -> window thread -> page

    def __init__(self, app):
        super().__init__(); self.app, self.run, self.stop = app, 0, threading.Event()
        self._out.connect(self._forward, Qt.QueuedConnection)
        self.tutor = None; self.ready = threading.Event(); self.fail = ""; self.working = False; self.used = time.time(); self.pics, self.shots = {}, 0
        threading.Thread(target=self._load, daemon=True).start()

    IDLE = 600                                             # seconds without a question before the AI leaves memory

    def _load(self):
        try: self.chat = engine(); self.tutor = Tutor(DATA, self.chat)
        except Exception as e: traceback.print_exc(); self.fail = f"The knowledge base could not be opened: {e}"
        self.ready.set()

    def rest(self):
        if self.tutor and not self.working and time.time() - self.used > self.IDLE and self.chat.proc: threading.Thread(target=self.chat.stop, daemon=True).start()

    @Slot(str, str)
    def _forward(self, kind, js): self.push.emit(kind, js)
    def _emit(self, run, kind, data): self._out.emit(kind, json.dumps({"run": run, "data": data}, ensure_ascii=False))

    def _job(self, fn):
        self.stop.set(); self.run += 1; run, stop = self.run, threading.Event(); self.stop = stop
        self.app.set_busy(True)

        def work():
            self.ready.wait(); self.working = True
            try:
                if not self.tutor: raise RuntimeError(self.fail)
                fn(lambda k, p: self._emit(run, k, p) if not stop.is_set() else None, stop.is_set)
            except Exception as e:
                traceback.print_exc()
                if not stop.is_set(): self._emit(run, "error", str(e) or "Something went wrong. Try again.")
            self._emit(run, "end", {"cancelled": stop.is_set()}); self.used = time.time()
            if run == self.run: self.working = False; self.app.busy_done.emit(not stop.is_set())
        threading.Thread(target=work, daemon=True).start()
        return run

    @Slot(result=str)
    def hello(self):
        k = self.app
        return json.dumps({"settings": k.store.v, "subjects": SUBJECTS, "practice_subjects": [s for s in SUBJECTS if s != "Computer Science"], "hotkeys": k.hotkeys, "old_start": bool(k.reg.value(OLD)), "system_dark": k.system_dark(),
                           "about": "Everything runs on this PC. Nothing is sent anywhere."})

    @Slot(str, result=str)
    def solve(self, js):
        q = json.loads(js)
        def fn(emit, dead):
            s, said, key = self._shot(q.get("shot")), q.get("question", ""), not q.get("nokey"); page = q.get("qid") and self.tutor.kb.key(q["qid"]); page = page and (*page, True)      # qid: the student chose this question of the library
            if s and key: s["found"].wait(20); page = s["page"]
            self.tutor.solve(s["text"] if s else said, emit, dead, subject=q.get("subject") or None, use_key=key, slow=bool(q.get("slow")), force=bool(q.get("force")), picture=s and s["pic"], note=said if s else "", printed=page)
        return json.dumps(self._job(fn))

    @Slot(str, result=str)
    def follow(self, js):
        q = json.loads(js)
        def fn(emit, dead): s = self._shot(q.get("shot")); self.tutor.follow_up(q["question"] or "(see the solution)", q["solution"], q.get("ask", ""), emit, dead, step=q.get("step"), picture=s and s["pic"])
        return json.dumps(self._job(fn))

    @Slot()
    def cancel(self): self.stop.set(); self.app.set_busy(False)

    # ---- library
    def _kb(self): self.ready.wait(20); return self.tutor.kb if self.tutor else None

    @Slot(str, str, result=str)
    def look(self, text, subject):
        """What can be shown at once, without the AI: the question, its options and its picture."""
        text = figure_line(text)[0]; stem, opts = split_options(text)
        return json.dumps(dict(stem=stem or text, options=opts, picture=self._picture(text, subject)), ensure_ascii=False)

    def _picture(self, text, subject=None):
        try: return visual.make(text, subject or (self.tutor.kb.search(text, None, nq=6, nc=0)[2] if self.tutor else None))
        except Exception: traceback.print_exc(); return None

    @Slot(str, result=str)
    def samples(self, subject):
        kb = self._kb()
        if not kb: return "[]"
        out = []
        for s in [subject] * 3 if subject else random.sample([x for x in SUBJECTS if x != "Computer Science"], 3):
            r = kb.db.execute("select id,question,exam,num,subject from q where kind='exam' and pick=1 and subject=? and length(question) between 80 and 300 and length(solution)>60 order by random() limit 1", (s,)).fetchone()
            if r and r[0] not in [x["id"] for x in out]: out.append(dict(id=r[0], question=r[1], stem=split_options(r[1])[0], exam=f"{r[2]}, question {r[3]}", subject=r[4]))
        return json.dumps(out, ensure_ascii=False)

    @Slot(str, result=str)
    def topics(self, subject):
        kb = self._kb(); done = self.app.progress.by_lo(); out = []
        if not kb: return json.dumps(dict(topics=[], days=[], done=0, right=0))
        n = dict(kb.db.execute("select topic,count(*) from q where subject_topic=? and pick=1 group by topic", (subject,)).fetchall())
        for lo in for_subject(subject):
            if n.get(lo): d = done.get(lo, (0, 0)); out.append(dict(lo=lo, title=LOS[lo][0], count=n[lo], done=d[0], right=d[1]))
        return json.dumps(dict(topics=out, days=self.app.progress.days(), done=sum(x["done"] for x in out), right=sum(x["right"] for x in out)), ensure_ascii=False)

    @Slot(str, result=str)
    def drill(self, js):
        p = json.loads(js); kb = self._kb()
        if not kb: return "null"
        rows = kb.db.execute("select id,question,kind from q where subject_topic=? and pick=1" + (" and topic=?" if p.get("lo") else ""), (p["subject"], p["lo"]) if p.get("lo") else (p["subject"],)).fetchall()
        last = self.app.progress.last(); random.shuffle(rows)
        # finals first, then unseen, then ones answered wrongly; already-mastered questions come last
        rows.sort(key=lambda r: ({None: 0, 0: 1, 1: 3}[last.get(qkey(r[1]))], 0 if r[2] == "exam" or random.random() < .3 else 1))
        for r in rows[:60]:
            q = kb.question(r[0]); stem, opts = split_options(q["question"])
            if len(opts) >= 3 and q["letter"] in opts and len(stem) > 12 and all(opts.values()):
                return json.dumps(dict(id=q["id"], stem=stem, options=opts, letter=q["letter"], steps=self.tutor.key_steps(q, q["letter"], opts[q["letter"]]), picture=self._picture(q["question"], q["subject"]), exam=q["exam"], num=q["num"],
                                       lo=q["topic"], topic=LOS.get(q["topic"], ("",))[0], question=q["question"]), ensure_ascii=False)
        return "null"

    @Slot(int, str, bool, result=str)
    def mark(self, qid, lo, ok): self.app.progress.add(qkey(self._kb().question(qid)["question"]), lo, ok); return "1"

    @Slot(int, int, result=str)
    def page_image(self, src, page):
        try:
            f = self._kb().source_file(src)
            if not os.path.exists(f): return json.dumps({"error": f"The file has moved: {f}"})
            if not f.lower().endswith(".pdf"): return json.dumps({"error": f"Open this one in its own program: {f}"})
            import pypdfium2 as pdfium
            d = pdfium.PdfDocument(f); n = len(d); page = max(1, min(page, n)); g = d[page - 1]; b = g.render(scale=1300 / max(1, g.get_width()), rev_byteorder=False, prefer_bgrx=True)
            out = QImage(bytes(b.buffer), b.width, b.height, b.stride, QImage.Format_RGB32).copy(); d.close()
            return json.dumps({"image": data_url(out, "JPG", 88), "pages": n})
        except Exception as e: return json.dumps({"error": str(e)})

    # ---- pictures
    @Slot(str)
    def read_image(self, url):
        img = QImage.fromData(base64.b64decode(url.split(",", 1)[-1]))
        if not img.isNull(): self.take(img, False)

    def take(self, img, go):
        """A snip or a pasted picture. The page gets it at once. go: solve it straight away. While the student looks at it, Windows' text reader looks for the words, and the AI gets its eyes."""
        m = 2000
        if max(img.width(), img.height()) > m: img = img.scaled(m, m, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.shots += 1; s = self.pics[self.shots] = dict(img=QImage(img), text="", high=0, pic=None, page=None, done=threading.Event(), found=threading.Event())
        for k in list(self.pics)[:-4]: del self.pics[k]

        def read():
            words = []
            try: s["text"], s["high"], words = ocr.read(s["img"])
            except Exception: traceback.print_exc()                                # without the text reader, the AI still sees the picture
            try: s["pic"] = eyes.prepare(s["img"], s["high"], max((w for _, w in words), key=len, default=()))
            finally: s["done"].set()
            try: self.ready.wait(); s["page"] = self.tutor and self.tutor.kb.printed(words, s["img"])      # is it from one of the student's own papers?
            except Exception: traceback.print_exc()
            finally: s["found"].set()

        def wake():
            self.ready.wait()
            if self.tutor and not self.working: self.used = time.time(); self.tutor.ready(see=True)
        threading.Thread(target=read, daemon=True).start(); go or threading.Thread(target=wake, daemon=True).start(); self._snipped.emit(data_url(img, "PNG"), self.shots, go)

    def _shot(self, n):
        if not n: return None
        s = self.pics.get(int(n))
        if not s: raise RuntimeError("This picture is no longer in memory. Please snip it once more.")
        s["done"].wait(30)
        if not s["pic"]: raise RuntimeError("This picture could not be read. Please snip it once more.")
        return s

    # ---- window
    @Slot()
    def snip(self): self.app.snip()
    @Slot()
    def hide_window(self): self.app.win.hide()
    @Slot(str)
    def cover(self, c): self.app.win.paint_frame(c)
    @Slot()
    def drag(self):
        u = ctypes.windll.user32
        if u.GetAsyncKeyState(1) & 0x8000: u.ReleaseCapture(); u.PostMessageW(wintypes.HWND(int(self.app.win.winId())), 0xA1, 2, 0)      # hand the drag to Windows
    @Slot(str)
    def copy(self, t): QGuiApplication.clipboard().setText(t)
    @Slot()
    def quit(self): self.app.quit()
    @Slot(str, str, result=str)
    def set(self, k, v): self.app.change(k, json.loads(v)); return json.dumps(self.app.store.v)


def data_url(img, fmt="PNG", q=-1):
    b = QByteArray(); buf = QBuffer(b); buf.open(QIODevice.WriteOnly); img.save(buf, fmt, q)
    return f"data:image/{'jpeg' if fmt == 'JPG' else 'png'};base64," + bytes(b.toBase64()).decode()


def webview_ready():
    """The web view that Windows ships with. True if it is there."""
    k = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for root, base in ((winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node"), (winreg.HKEY_LOCAL_MACHINE, "SOFTWARE"), (winreg.HKEY_CURRENT_USER, "Software")):
        try:
            with winreg.OpenKey(root, base + "\\" + k) as h:
                if winreg.QueryValueEx(h, "pv")[0] not in ("", "0.0.0.0"): return True
        except OSError: pass
    return False


def touched():
    """when the mouse or the keyboard was last used, on Windows' own clock"""
    t = (wintypes.DWORD * 2)(8, 0); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(t)); return t[1]


def free_folder():
    """The web view's own folder. After the program is closed the old view needs it for some more seconds: then another one is used, so a restart never has to wait.
    Its list of profiles is thrown away before each start: when Windows' web view finds one, it looks up the account of the Windows user at Microsoft (substrate.office.com). No switch stops that, and this program is meant to stay offline."""
    f = os.path.join(USER, unused())
    try: os.remove(os.path.join(f, "EBWebView", "Local State"))
    except OSError: pass
    return f


def unused():
    late = []
    for n in ("window", "window2", "window3"):
        f, age = os.path.join(USER, n, "EBWebView"), 1e9
        try: open(os.path.join(f, "lockfile"), "rb").close()
        except PermissionError: continue                                 # in use
        except OSError: pass
        try: age = time.time() - os.path.getmtime(f)                     # its lock went away at that moment
        except OSError: pass
        if not 0 <= age < 20: return n
        late.append((age, n))
    return max(late)[1] if late else "window"


class Window(QWidget):
    EDGE = 5                                               # thin frame around the page, for resizing
    QUICK = {"hello", "solve", "follow", "cancel", "snip", "hide_window", "drag", "copy", "quit", "set", "read_image", "cover"}
    LIBRARY = {"look", "samples", "topics", "drill", "mark", "page_image"}          # may take a moment: never on the window's thread
    _ret = Signal(int, str)

    def __init__(self, app):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.app = app; self.setWindowTitle(APP); self.setWindowIcon(icon()); self.setMinimumSize(380, 420); self.setMouseTracking(True)
        lay = QVBoxLayout(self); lay.setContentsMargins(*[self.EDGE] * 4); self.pool, self.edge, self.tries = ThreadPoolExecutor(1), QColor("#141b2e"), 0
        self.view = self.box = self.chrome = None; self.seen, self.live, self.drawn, self.out, self.missed, self.blind, self.tried = "", False, False, [], 0, 0, 0
        self.bell = QTimer(self, interval=25, timeout=self._listen); self.flush = QTimer(self, singleShot=True, interval=30, timeout=self._flush)
        self._ret.connect(self._answer, Qt.QueuedConnection); app.api.push.connect(self._push)
        self.save = QTimer(self, singleShot=True, interval=600, timeout=lambda: app.store.set("win", [self.width(), self.height()]))
        self.pulse = QTimer(self, interval=2000, timeout=self._pulse); self.bell.start(); self.pulse.start()

    def _open(self):
        """Build the web view, or build it again: it is a part of Windows, and it can fail to start or crash. Only while this window is on the screen: a view that starts hidden stays black for good.
        So a quiet start with Windows costs no memory for it until the window is opened for the first time."""
        if not self.isVisible(): return
        self._drop(); os.environ["WEBVIEW2_USER_DATA_FOLDER"] = free_folder()
        self.view = QWebView(); self.view.settings().setAttribute(QWebViewSettings.WebAttribute.AllowFileAccess, True)      # its own page is a local file
        self.box = QWidget.createWindowContainer(self.view, self); self.box.setFocusPolicy(Qt.StrongFocus); self.box.setCursor(Qt.ArrowCursor)
        self.seen, self.missed = "", 0; self.layout().addWidget(self.box); self.box.show(); self.view.setUrl(QUrl.fromLocalFile(os.path.join(CODE, "web", "index.html")))

    def _drop(self):
        old, self.view, self.box, self.live, self.drawn, self.chrome = self.box, None, None, False, False, None
        if old: self.layout().removeWidget(old); old.hide(); old.deleteLater()

    def _again(self, why):
        self.tries += 1; self.out = []; self.app.api.cancel(); print("the web view", why, self.tries); self._drop()
        if self.tries > 3: self.pulse.stop(); self.bell.stop(); QMessageBox.warning(self, APP, f"Windows could not draw the {APP} window. Close {APP} (right-click its round button) and restart the PC.")
        else: self._open()

    def _pulse(self):
        """Ask the page for a sign of life. If none comes for 10 s (30 s while it starts), make it again."""
        if not self.view or not self.isVisible(): self.missed = 0; return
        self.missed += 1
        if self.missed > (5 if self.live else 15): self._again("gave no sign of life")
        elif self.live: self.view.runJavaScript("document.visibilityState", lambda r, v=self.view: v is self.view and self._alive(r))

    def _alive(self, state):
        self.missed = 0
        if state == "visible": self.drawn = True; self.blind = 0
        elif not self.drawn and self.isVisible() and (self.blind < 3 or touched() > self.tried):      # it started while the screen was locked: rebuilding it helps only once somebody is back at the PC
            self.blind += 1; self.tried = ctypes.windll.kernel32.GetTickCount(); print("the web view started hidden", self.blind); self._open()

    # ---- messages
    def _listen(self):
        if not self.view: return
        if self.live and self.chrome and not ctypes.windll.user32.IsWindow(wintypes.HWND(self.chrome)): self._again("is gone"); return       # Qt itself crashes when it asks a dead view for its title
        t = self.view.title()
        if t != self.seen: self.seen = t; self.view.runJavaScript("window.__take?__take():'[]'", self._take)

    def _take(self, s):
        for m in json.loads(s or "[]"):
            i, name, args = m["i"], m["m"], m["a"]
            if name in self.QUICK: self._answer(i, self._run(name, args))
            elif name in self.LIBRARY: self.pool.submit(lambda i=i, n=name, a=args: self._ret.emit(i, self._run(n, a)))

    def _run(self, name, args):
        try: r = getattr(self.app.api, name)(*args)
        except Exception: traceback.print_exc(); r = None
        if name == "hello": self.live = True; self.missed = 0; self.chrome = self._chrome(); QTimer.singleShot(20000, lambda v=self.view: v is self.view and setattr(self, "tries", 0)); self.flush.start(); QTimer.singleShot(0, self.keyboard); QTimer.singleShot(60, self._pulse)
        return "null" if r is None else r

    @Slot(int, str)
    def _answer(self, i, r): self.view and self.view.runJavaScript(f"__ret({i},{json.dumps(r)});1", lambda _: None)

    @Slot(str, str)
    def _push(self, kind, js):
        self.out.append([kind, js])
        if self.live and not self.flush.isActive(): self.flush.start()

    def _flush(self):
        if self.out and self.live: o, self.out = self.out, []; self.view.runJavaScript(f"__push({json.dumps(o)});1", lambda _: None)

    # ---- the frame
    def paint_frame(self, c):
        c = QColor(c)
        if c.isValid() and c != self.edge: self.edge = c; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.fillRect(self.rect(), self.edge)

    def _edges(self, q):
        g = 14; w, h = self.width(), self.height(); e = Qt.Edges()
        in_x, in_y = q.x() < self.EDGE or q.x() >= w - self.EDGE, q.y() < self.EDGE or q.y() >= h - self.EDGE
        if in_x or in_y:
            if q.x() < (g if in_y else self.EDGE): e |= Qt.LeftEdge
            if q.x() >= w - (g if in_y else self.EDGE): e |= Qt.RightEdge
            if q.y() < (g if in_x else self.EDGE): e |= Qt.TopEdge
            if q.y() >= h - (g if in_x else self.EDGE): e |= Qt.BottomEdge
        return e

    def mouseMoveEvent(self, e):
        k = self._edges(e.position().toPoint()); L, R, T, B = Qt.LeftEdge, Qt.RightEdge, Qt.TopEdge, Qt.BottomEdge
        self.setCursor(Qt.SizeFDiagCursor if k in (L | T, R | B) else Qt.SizeBDiagCursor if k in (R | T, L | B) else Qt.SizeHorCursor if k & (L | R) else Qt.SizeVerCursor if k & (T | B) else Qt.ArrowCursor)

    def mousePressEvent(self, e):
        k = self._edges(e.position().toPoint())
        if e.button() == Qt.LeftButton and k: self.windowHandle().startSystemResize(k)

    def resizeEvent(self, e): super().resizeEvent(e); self.save.start()

    def hideEvent(self, e): super().hideEvent(e); self.bell.setInterval(400)

    def showEvent(self, e):
        super().showEvent(e); self.bell.setInterval(25); self.blind = 0; QTimer.singleShot(0, lambda: self.view and self.drawn or self._open()); QTimer.singleShot(600, self._pulse); h, d = wintypes.HWND(int(self.winId())), ctypes.windll.dwmapi                         # Windows' own window shadow
        try: on = ctypes.c_int(2); d.DwmSetWindowAttribute(h, 2, ctypes.byref(on), 4); m = (ctypes.c_int * 4)(0, 0, 0, 1); d.DwmExtendFrameIntoClientArea(h, m)
        except OSError: pass

    def focus_page(self): self.keyboard(); self.app.api.push.emit("focus", "{}")

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.ActivationChange: QTimer.singleShot(0, self.keyboard)

    def _chrome(self):
        """The window that the web view's own process draws in."""
        if not self.view: return None
        find = ctypes.windll.user32.FindWindowExW; find.restype = wintypes.HWND; return find(wintypes.HWND(int(self.view.winId())), None, "Chrome_WidgetWin_0", None)

    def keyboard(self):
        """The page sits in a window of its own inside this one, and Windows gives the keys to the frame. Pass them on, or typing does nothing until the page is clicked."""
        u, b = ctypes.windll.user32, ctypes.create_unicode_buffer(40); u.GetFocus.restype = u.FindWindowExW.restype = wintypes.HWND
        if not self.isActiveWindow(): return
        h, f = self._chrome(), u.GetFocus()
        if f: u.GetClassNameW(wintypes.HWND(f), b, 40)
        if h and not b.value.startswith("Chrome"): u.SetFocus(wintypes.HWND(h))


# ------------------------------------------------------------------- the button at the edge of the screen
def draw_mark(p, r, ink, ball, at=3):
    """Three steps, and a ball standing on one of them (3 = the top)."""
    s = r.width() / 48; x0, y0 = r.x(), r.y() + (r.height() - 40 * s) / 2; p.setPen(Qt.NoPen); p.setBrush(ink)
    for x, y in ((2, 30), (17.5, 21), (33, 12)): p.drawRect(QRectF(x0 + x * s, y0 + y * s, 13 * s, (40 - y) * s))
    cx, cy = ((8.5, 24), (24, 15), (39.5, 6))[max(0, min(2, at - 1))]; p.setBrush(ball); p.drawEllipse(QPointF(x0 + cx * s, y0 + cy * s), 5.4 * s, 5.4 * s)


def icon():
    ic = QIcon()
    for n in (16, 24, 32, 48, 64, 256):
        px = QPixmap(n, n); px.fill(Qt.transparent); p = QPainter(px); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen); p.setBrush(BLUE)
        p.drawRoundedRect(QRectF(0, 0, n, n), n * .22, n * .22); draw_mark(p, QRectF(n * .16, n * .16, n * .68, n * .68), QColor("white"), YEL); p.end(); ic.addPixmap(px)
    return ic


class Bubble(QWidget):
    S = 62

    def __init__(self, app):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus | Qt.NoDropShadowWindowHint)
        self.app, self.busy, self.dot, self.at, self.hot, self.grab_at, self.moved = app, False, False, 3, False, None, False
        self.setAttribute(Qt.WA_TranslucentBackground); self.setAttribute(Qt.WA_ShowWithoutActivating); self.setFixedSize(self.S, self.S); self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(f"Open {APP}"); self.setToolTip(f"{APP}: click to open, drag to move, right-click for more")
        self.spin = QTimer(self, interval=420, timeout=self._tick); self.place()       # two small redraws a second while it works, none otherwise

    def place(self):
        a = QGuiApplication.primaryScreen().availableGeometry(); at = self.app.store.v.get("bubble")
        pt = QPoint(*at) if at else QPoint(a.right() - self.S - 2, a.top() + int(a.height() * .62))
        if not any(s.availableGeometry().contains(pt + QPoint(self.S // 2, self.S // 2)) for s in QGuiApplication.screens()): pt = QPoint(a.right() - self.S - 2, a.top() + int(a.height() * .62))
        self.move(pt)

    def state(self, busy=None, dot=None):
        if busy is not None: self.busy, self.at = busy, 1 if busy else 3; self.spin.start() if busy else self.spin.stop()
        if dot is not None: self.dot = dot
        self.update()

    def _tick(self): self.at = self.at % 3 + 1; self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); r = QRectF(7, 6, self.S - 14, self.S - 14); p.setPen(Qt.NoPen)
        for i in range(5): p.setBrush(QColor(16, 26, 56, 13)); p.drawRoundedRect(r.adjusted(-i, -i + 2, i, i + 2), 14 + i, 14 + i)
        p.setBrush(BLUE.lighter(115) if self.hot else BLUE); p.drawRoundedRect(r, 14, 14); draw_mark(p, r.adjusted(8, 8, -8, -8), QColor("white"), YEL, self.at)
        if self.dot: p.setPen(QPen(QColor("white"), 2)); p.setBrush(QColor("#ec4a2f")); p.drawEllipse(QRectF(r.right() - 11, r.top() - 3, 14, 14))

    def enterEvent(self, _): self.hot = True; self.update()
    def leaveEvent(self, _): self.hot = False; self.update()
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton: self.grab_at, self.moved = e.globalPosition().toPoint() - self.pos(), False
    def mouseMoveEvent(self, e):
        if self.grab_at is None: return
        to = e.globalPosition().toPoint() - self.grab_at
        if self.moved or (to - self.pos()).manhattanLength() > 5: self.moved = True; self.move(to)
    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton or self.grab_at is None: return
        self.grab_at = None
        if not self.moved: return self.app.toggle()
        a = (QGuiApplication.screenAt(self.geometry().center()) or QGuiApplication.primaryScreen()).availableGeometry(); x = a.left() + 2 if self.geometry().center().x() < a.center().x() else a.right() - self.S - 2
        self.move(x, max(a.top(), min(self.y(), a.bottom() - self.S))); self.app.store.set("bubble", [self.x(), self.y()])
    def contextMenuEvent(self, e): self.app.menu.popup(e.globalPos())


class Snipper(QWidget):
    """Freeze the screen, drag a box, get that part as a picture."""
    done = Signal(object)

    def __init__(self, screen):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool); self.shot = screen.grabWindow(0); self.a = self.b = None
        self.setGeometry(screen.geometry()); self.setCursor(Qt.CrossCursor); self.setAttribute(Qt.WA_DeleteOnClose)

    def box(self): return QRect(self.a, self.b).normalized() if self.a and self.b else QRect()
    def paintEvent(self, _):
        p = QPainter(self); p.drawPixmap(self.rect(), self.shot); p.fillRect(self.rect(), QColor(12, 18, 38, 105)); r = self.box()
        if r.width() > 2:
            k = self.shot.width() / self.width(); p.drawPixmap(r, self.shot, QRect(int(r.x() * k), int(r.y() * k), int(r.width() * k), int(r.height() * k))); p.setPen(QPen(YEL, 2)); p.drawRect(r)
        else:
            f = p.font(); f.setPointSize(15); f.setBold(True); p.setFont(f); p.setPen(Qt.white); p.drawText(self.rect().adjusted(0, 60, 0, 0), Qt.AlignHCenter | Qt.AlignTop, "Drag a box around the question. Esc to cancel.")
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton: self.a = self.b = e.position().toPoint()
        else: self.done.emit(None)
    def mouseMoveEvent(self, e): self.b = e.position().toPoint(); self.update()
    def mouseReleaseEvent(self, e):
        r = self.box()
        if r.width() < 12 or r.height() < 10: self.a = self.b = None; self.update(); return
        k = self.shot.width() / self.width(); img = self.shot.copy(QRect(int(r.x() * k), int(r.y() * k), int(r.width() * k), int(r.height() * k))).toImage(); img.setDevicePixelRatio(1); self.done.emit(img)
    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape: self.done.emit(None)


# ------------------------------------------------------------------- keyboard shortcuts that work from any program
class Hotkeys(QAbstractNativeEventFilter):
    MOD = {"Ctrl": 2, "Alt": 1, "Shift": 4, "Win": 8}

    def __init__(self): super().__init__(); self.cb = {}; self.u = ctypes.windll.user32

    def add(self, options, fn):
        for combo in options:
            *mods, key = combo.split("+"); vk = 0x20 if key == "Space" else ord(key); i = len(self.cb) + 0x5B00
            if self.u.RegisterHotKey(None, i, sum(self.MOD[m] for m in mods) | 0x4000, vk): self.cb[i] = fn; return combo
        return ""

    def nativeEventFilter(self, kind, msg):
        if kind == b"windows_generic_MSG":
            m = wintypes.MSG.from_address(int(msg))
            if m.message == 0x0312 and m.wParam in self.cb: self.cb[m.wParam]()
        return False, 0

    def clear(self):
        for i in self.cb: self.u.UnregisterHotKey(None, i)


class App(QObject):
    busy_done = Signal(bool)

    def __init__(self, qt):
        super().__init__(); self.qt = qt; self.store, self.progress = Store(), Progress(); self.hotkeys = {}
        self.reg = QSettings(RUN_KEY, QSettings.NativeFormat); self.store.v["autostart"] = bool(self.reg.value(APP))                       # the switch shows what Windows really does
        self.api = Api(self); self.api._snipped.connect(self._snip_ready); self.busy_done.connect(self._finished)
        self.menu = QMenu(); self.menu.addAction("Open", self.show); self.menu.addAction("Snip a question", self.snip); self.menu.addSeparator()
        self.act = self.menu.addAction("Hide the edge button", self.flip_bubble); self.menu.addAction("Quit", self.quit)
        self.keys = Hotkeys(); qt.installNativeEventFilter(self.keys)
        self.hotkeys = {"toggle": self.keys.add(["Ctrl+Alt+Space", "Ctrl+Shift+Space", "Ctrl+Alt+S"], self.toggle), "snip": self.keys.add(["Ctrl+Alt+Q", "Ctrl+Shift+Q", "Ctrl+Alt+W"], self.snip)}
        self.win = Window(self); self.bubble = Bubble(self); self.bubble.show()
        self.tray = QSystemTrayIcon(icon(), self); self.tray.setToolTip(APP); self.tray.setContextMenu(self.menu); self.tray.activated.connect(lambda r: self.toggle() if r == QSystemTrayIcon.Trigger else None); self.tray.show()
        qt.styleHints().colorSchemeChanged.connect(lambda _: self.api.push.emit("theme", json.dumps({"dark": self.system_dark()})))
        for s in (qt.screenAdded, qt.screenRemoved, qt.primaryScreenChanged): s.connect(lambda *_: QTimer.singleShot(400, self.bubble.place))
        self.top = QTimer(self, interval=4000, timeout=self._stay_on_top); self.top.start(); self.snips = []; self.nap = QTimer(self, interval=60000, timeout=self.api.rest); self.nap.start()

    def system_dark(self): return self.qt.styleHints().colorScheme() == Qt.ColorScheme.Dark
    def dark(self): t = self.store.v.get("theme"); return self.system_dark() if t == "auto" else t == "dark"

    def _stay_on_top(self):
        """Full-screen programs can push it down; quietly put the button back without taking focus."""
        if self.bubble.isVisible() and not self.snips: ctypes.windll.user32.SetWindowPos(wintypes.HWND(int(self.bubble.winId())), wintypes.HWND(-1), 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)

    def show(self):
        w = self.win
        if not w.isVisible():
            scr = QGuiApplication.screenAt(self.bubble.geometry().center()) or QGuiApplication.primaryScreen(); a = scr.availableGeometry(); size = self.store.v.get("win") or [496, 760]
            W, H = min(size[0], a.width()), min(size[1], a.height() - 8); b = self.bubble.geometry(); left = b.center().x() > a.center().x()
            x = b.left() - W + 6 if left else b.right() - 6; y = max(a.top() + 4, min(b.center().y() - H // 2, a.bottom() - H - 4)); w.setGeometry(max(a.left(), min(x, a.right() - W)), y, W, H); w.show()
        w.raise_(); w.activateWindow(); self.bubble.state(dot=False); QTimer.singleShot(30, w.focus_page)

    def toggle(self): self.win.hide() if self.win.isVisible() and self.win.isActiveWindow() else self.show()
    def flip_bubble(self): v = not self.bubble.isVisible(); self.bubble.setVisible(v); self.act.setText("Hide the edge button" if v else "Show the edge button")
    def set_busy(self, b): self.bubble.state(busy=b)
    def _finished(self, ok): self.bubble.state(busy=False, dot=ok and not self.win.isVisible())

    def snip(self):
        if self.snips: return
        self.was = self.win.isVisible(); self.win.hide(); self.bubble.hide(); QTimer.singleShot(220, self._snip_go)

    def _snip_go(self):
        for s in QGuiApplication.screens(): w = Snipper(s); w.done.connect(self._snip_done); self.snips.append(w)
        for w in self.snips: w.show()
        self.snips[0].activateWindow(); self.snips[0].raise_()

    def _snip_done(self, img):
        for w in self.snips: w.close()
        self.snips = []; self.bubble.show()
        if img is not None: self.api.take(img, True)
        elif self.was: self.show()

    def _snip_ready(self, url, n, go): self.show(); self.api.push.emit("snip", json.dumps({"image": url, "id": n, "go": go}))

    def change(self, k, v):
        if k not in DEFAULTS: return
        self.store.set(k, v); self.win.update()
        if k == "autostart":
            if v: self.reg.setValue(APP, f'"{sys.executable}" --quiet' if FROZEN else f'"{sys.executable}" "{os.path.abspath(__file__)}" --quiet'); self.reg.remove(OLD)      # two copies must not start together
            else: self.reg.remove(APP)

    def quit(self):
        self.api.stop.set(); self.keys.clear(); self.tray.hide()
        if hasattr(self.api, "chat"): self.api.chat.stop()
        self.qt.quit()


def main():
    ctypes.windll.kernel32.SetPriorityClass(wintypes.HANDLE(-1), 0x8000)     # above normal: it uses next to nothing, and on a PC filled by other programs a solved question opens in 0.2 s instead of up to 1.1
    if FROZEN or "--log" in sys.argv:                                    # a windowed program has no console: keep a small log instead
        os.makedirs(os.path.join(USER, "logs"), exist_ok=True); sys.stdout = sys.stderr = open(os.path.join(USER, "logs", "app.log"), "w", encoding="utf-8", buffering=1)
    QtWebView.initialize(); qt = QApplication(sys.argv); qt.setApplicationName(APP); qt.setQuitOnLastWindowClosed(False); qt.setWindowIcon(icon())
    pic = next((os.path.abspath(a) for a in sys.argv[1:] if a.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp")) and os.path.isfile(a)), "")      # a picture that was dropped on the program's icon
    s = QLocalSocket(); s.connectToServer(APP)
    if s.waitForConnected(300): s.write(f"show {pic}".encode()); s.waitForBytesWritten(500); return 0       # already running: just open it
    if not webview_ready():
        QMessageBox.warning(None, APP, f"{APP} draws its window with the Microsoft Edge WebView2 part of Windows, and it is missing on this PC. Installing Microsoft Edge brings it back."); return 1
    QLocalServer.removeServer(APP); srv = QLocalServer(); srv.listen(APP)         # from here on a second double-click only opens this one
    if (plan := in_pieces()) and (why := put_together(plan)):
        QMessageBox.information(None, APP, f"{why}\n\nUntil then, {APP} can only answer questions that are in its past exams.")
    app = App(qt)

    def take(f): f and not (i := QImage(f)).isNull() and app.api.take(i, True)
    def called(): c = srv.nextPendingConnection(); c.waitForReadyRead(300); f = bytes(c.readAll()).decode("utf-8", "ignore")[5:]; app.show(); take(f)
    srv.newConnection.connect(called)
    if pic: QTimer.singleShot(1500, lambda: take(pic))
    if "--quiet" not in sys.argv: QTimer.singleShot(0, app.show)
    code = qt.exec(); app.quit(); return code


if __name__ == "__main__": sys.exit(main())

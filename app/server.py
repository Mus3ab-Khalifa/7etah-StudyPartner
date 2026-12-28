"""Runs the bundled llama.cpp engine as hidden child processes, reachable only from this PC (127.0.0.1 + a random key)."""
import contextlib, ctypes, http.client, json, os, secrets, socket, subprocess, threading, time
from ctypes import wintypes

NO_WINDOW = 0x08000000
NORMAL, AHEAD = 0x00000020, 0x00008000                     # lower priorities get no time at all on a busy PC; one core is left free instead (-t 3)
k32 = ctypes.WinDLL("kernel32")
MARK = "<__7etah_picture__>"                               # stands for the picture in the text that the engine gets


def _seconds(h=None):
    """Processor time so far: used by one process, or (idle, all) of the whole PC."""
    t = [wintypes.FILETIME() for _ in range(4)]
    k32.GetProcessTimes(h, *map(ctypes.byref, t)) if h else k32.GetSystemTimes(*map(ctypes.byref, t[1:]))
    a = [((x.dwHighDateTime << 32) + x.dwLowDateTime) / 1e7 for x in t]
    return a[2] + a[3] if h else (a[1], a[2] + a[3])           # the PC's kernel time contains its idle time


class _Job:
    """Windows job object: if the app dies for any reason, the engine dies with it (no orphan using 3 GB of RAM)."""
    def __init__(self):
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = wintypes.HANDLE
        k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]

        class BASIC(ctypes.Structure):
            _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("LimitFlags", wintypes.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t),
                        ("e", wintypes.DWORD), ("f", ctypes.c_size_t), ("g", wintypes.DWORD), ("h", wintypes.DWORD)]

        class EXT(ctypes.Structure):
            _fields_ = [("Basic", BASIC), ("io", ctypes.c_uint64 * 6), ("p", ctypes.c_size_t), ("j", ctypes.c_size_t), ("q", ctypes.c_size_t), ("r", ctypes.c_size_t)]
        self.k, self.h = k, k.CreateJobObjectW(None, None)
        info = EXT(); info.Basic.LimitFlags = 0x2000          # KILL_ON_JOB_CLOSE
        k.SetInformationJobObject(self.h, 9, ctypes.byref(info), ctypes.sizeof(info))

    def add(self, proc): self.k.AssignProcessToJobObject(self.h, wintypes.HANDLE(int(proc._handle)))


_job = None


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]


class Engine:
    def __init__(self, exe, args, log, eyes=None):
        """eyes: the file with the part of the AI that looks at pictures. It takes 0.5 GB of memory, so it is only loaded when a picture comes in."""
        self.exe, self.args, self.log, self.eyes, self.sees = exe, args, log, eyes, False
        self.port = self.key = self.proc = None
        self.lock = threading.Lock()

    def start(self, wait=180, see=False):
        """see: a picture is waiting. An engine that can see answers written questions just as well, so it is never exchanged for a blind one."""
        global _job
        with self.lock:
            if self.proc and self.proc.poll() is None and (self.sees or not see) and self._ok(): return
            self.stop(); self.sees = see
            if _job is None: _job = _Job()
            self.port, self.key = _free_port(), secrets.token_urlsafe(24)
            env = dict(os.environ, LLAMA_API_KEY=self.key, LLAMA_MEDIA_MARKER=MARK)     # by environment, so the key is not visible in the process list
            cmd = [self.exe, "--host", "127.0.0.1", "--port", str(self.port), "--offline"] + self.args + (["--mmproj", self.eyes, "--no-mmproj-offload"] if see else [])
            with open(self.log, "wb") as f:
                self.proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, cwd=os.path.dirname(self.exe),
                                             creationflags=NO_WINDOW | AHEAD)      # somebody is waiting for it to load
            _job.add(self.proc)
            end = time.time() + wait
            while time.time() < end:
                p = self.proc
                if p is None: raise RuntimeError("The AI engine was switched off.")
                if p.poll() is not None: raise RuntimeError(f"The AI engine stopped while loading (code {p.returncode}). Details: {self.log}")
                if self._ok(): return
                time.sleep(0.25)
            raise RuntimeError("The AI engine took too long to load. Close some other apps to free memory and try again.")

    def _ok(self):
        try:
            c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3); c.request("GET", "/health")
            return c.getresponse().status == 200
        except OSError: return False

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try: self.proc.wait(5)
            except subprocess.TimeoutExpired: self.proc.kill()
        self.proc = None

    @contextlib.contextmanager
    def _working(self):
        """Each answer starts as an equal among the running programs. If they fill the processor and leave the engine too little of it, the engine goes ahead of them:
        on a PC with a virus scan running that was 4.4 words per second instead of 0.5."""
        done, p = threading.Event(), self.proc

        def watch(h, n):
            t, c, (i, a) = time.time(), _seconds(h), _seconds()
            while not done.wait(1.5):
                t1, c1, (i1, a1) = time.time(), _seconds(h), _seconds()
                if i1 - i < .06 * (a1 - a) and c1 - c < .8 * n * (t1 - t): k32.SetPriorityClass(h, AHEAD)
                t, c, i, a = t1, c1, i1, a1
        if p:
            h = wintypes.HANDLE(int(p._handle)); k32.SetPriorityClass(h, NORMAL)
            threading.Thread(target=watch, args=(h, int(self.args[self.args.index("-t") + 1]) if "-t" in self.args else 3), daemon=True).start()
        try: yield
        finally: done.set()

    def _conn(self, path, body, timeout):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        c.request("POST", path, json.dumps(body).encode(), {"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
        r = c.getresponse()
        if r.status != 200:
            msg = r.read(2000).decode("utf-8", "replace"); c.close()
            try: msg = json.loads(msg)["error"]["message"]
            except Exception: pass
            raise RuntimeError(f"AI engine error {r.status}: {msg}")
        return c, r

    def post(self, path, body, timeout=600):
        self.start()
        with self._working():
            c, r = self._conn(path, body, timeout)
            try: return json.loads(r.read())
            finally: c.close()

    def stream(self, path, body, cancelled=lambda: False, timeout=900):
        """Yield the parsed chunks of a streaming answer. Closing the connection makes the engine stop at once."""
        self.start()
        with self._working():
            c, r = self._conn(path, dict(body, stream=True), timeout)
            try:
                for raw in r:
                    if cancelled(): return
                    line = raw.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"): continue
                    d = line[5:].strip()
                    if d == "[DONE]": return
                    j = json.loads(d)
                    if "error" in j: raise RuntimeError(j["error"].get("message", "engine error"))
                    yield j
            finally: c.close()

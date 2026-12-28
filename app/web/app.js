"use strict";
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html !== undefined) e.innerHTML = html; return e; };
const btn = (cls, text, f) => { const b = el("button", cls); b.textContent = text; b.onclick = f; return b; };
let api, cfg = {}, info = {};
let cur = null, subj = "", shot = null;                    // the solution on screen, the chosen subject, a waiting snip
let busy = false, mode = "new", modeTouched = false;
const call = (name, ...a) => new Promise(r => api[name](...a, x => { try { r(JSON.parse(x)); } catch { r(x); } }));

/* ---------- start ---------- */
(async () => {
  api = window.StudyAPI;
  api.push.connect((k, p) => onPush(k, JSON.parse(p)));
  info = await call("hello"); cfg = info.settings;
  look(); home(); $("#ask").focus();
})();

function look() {
  document.documentElement.dataset.theme = cfg.theme === "dark" || (cfg.theme === "auto" && info.system_dark) ? "dark" : "light";
  document.documentElement.style.setProperty("--fs", (cfg.size || 14.5) + "px"); cover(subj);
}
/* the whole window takes the subject's colour, and so does the frame the program paints around the page */
function cover(s) {
  const r = document.documentElement; if (s && SUB[s]) r.dataset.s = code(s); else delete r.dataset.s;
  api.cover(getComputedStyle(r).getPropertyValue("--cover").trim());
}
function onPush(kind, p) {
  if (kind === "snip") { setTab("solve"); shot = {url: p.image, id: p.id}; modeSet("new"); if (p.go && !busy && !$("#ask").value.trim()) go(); else { showShot(); toEnd(); } }          // a snip is solved at once, unless something is being written
  else if (kind === "theme") { info.system_dark = p.dark; look(); }
  else if (kind === "focus") $("#ask").focus();
  else if (cur && p.run === cur.run) onAnswer(kind, p.data);
}

/* ---------- home: the subject wall ---------- */
const tile = (s, on) => `<button class="tile" data-s="${code(s)}" data-n="${esc(s)}" aria-pressed="${on}" title="${esc(s)}">${art(s)}<b>${esc(s)}</b></button>`;
async function home() {
  cur = null; setMarks([]); $("#about").hidden = true; modeSet("new"); cover(subj);
  const t = $("#thread"), h = info.hotkeys || {}, all = ["Physics", "Chemistry", "Biology", "Math", "Mechanics", "Earth Science", "Computer Science"]; t.innerHTML = "";
  const s = el("div", "start", `<h1>What are you stuck on?</h1><div class="wall"><div>${all.slice(0, 4).map(x => tile(x, x === subj)).join("")}</div><div>${all.slice(4).map(x => tile(x, x === subj)).join("")}</div></div><h2></h2><div class="tries"></div>
    <div class="keys">${h.toggle ? `<span><kbd>${esc(h.toggle)}</kbd>opens this window anywhere</span>` : ""}${h.snip ? `<span><kbd>${esc(h.snip)}</kbd>snips a question</span>` : ""}</div>`);
  t.append(s);
  s.querySelectorAll(".tile").forEach(b => b.onclick = () => { subj = subj === b.dataset.n ? "" : b.dataset.n; s.querySelectorAll(".tile").forEach(x => x.setAttribute("aria-pressed", x.dataset.n === subj)); cover(subj); tries(s); $("#ask").focus({preventScroll: true}); });
  tries(s);
}
async function tries(s) {
  const want = subj, list = await call("samples", subj); if (want !== subj || !s.isConnected) return;
  s.querySelector("h2").textContent = !list.length ? (subj ? `No ${subj} finals in your files yet. Ask anything about it below.` : "") : subj ? `Try one from your ${subj} finals` : "Try one from your finals";
  const box = s.querySelector(".tries"); box.innerHTML = "";
  for (const q of list) { const b = el("button", "try", `<i>${code(q.subject)}</i><div><span>${esc(q.stem)}</span><small>${esc(q.exam)}</small></div>`); b.dataset.s = code(q.subject); b.onclick = () => start({question: q.question}); box.append(b); }
}

/* ---------- asking ---------- */
function modeSet(m, touched) { mode = m; if (touched) modeTouched = true; $$("#about button").forEach(b => b.setAttribute("aria-checked", b.dataset.m === m)); $("#b-go").textContent = busy ? "Stop" : m === "follow" ? "Ask" : "Solve"; }
function toEnd() { const a = $("#ask"); a.focus(); a.setSelectionRange(1e6, 1e6); a.scrollTop = a.scrollHeight; }
function grow() { const a = $("#ask"); a.style.height = "auto"; a.style.height = Math.min(a.scrollHeight, 190) + "px"; }
function showShot() { $("#shot").hidden = !shot; $("#ask").placeholder = shot ? "Add a note if you like, for example: only part b" : "Type or paste a question"; if (shot) { $("#shot img").src = shot.url; $("#tip").textContent = "7etah looks at the picture itself. There is nothing to write down."; } }
function setBusy(b) { busy = b; $("#b-go").classList.toggle("stop", b); modeSet(mode); }
$("#ask").addEventListener("input", e => {
  grow();
  if (cur && !modeTouched) { const v = e.target.value; modeSet(!shot && v.length < 110 && !/\b[A-D][).]\s/.test(v) && !/\d.*\d/.test(v) ? "follow" : "new"); }
});
$("#ask").addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); if (!busy) go(); } });
$("#ask").addEventListener("paste", e => {
  const it = [...e.clipboardData.items].find(i => i.type.startsWith("image/")); if (!it) return;
  e.preventDefault(); const r = new FileReader(); r.onload = () => api.read_image(r.result); r.readAsDataURL(it.getAsFile());
});
$("#b-go").onclick = () => busy ? api.cancel() : go();
$("#b-snip").onclick = () => api.snip();
$("#shot button").onclick = () => { shot = null; showShot(); };
$$("#about button").forEach(b => b.onclick = () => modeSet(b.dataset.m, true));

function go() {
  const text = $("#ask").value.trim().replace(/(?:^|\n)(?:figure|it is really):$/i, ""); if (!text && !shot) { $("#ask").focus(); return; }
  if (mode === "follow" && cur && !shot) followUp(text); else { start({question: text, image: shot?.url, shot: shot?.id}); shot = null; showShot(); }
  $("#ask").value = ""; grow(); modeTouched = false;
}

async function start(q) {
  if (busy) api.cancel();
  const mine = cur = {run: null, q, raw: "", key: null, src: null, verdict: null, live: true, limit: cfg.reveal ? 1 : Infinity, step: 0};
  setBusy(true); const L = !q.image && await call("look", q.question || "", subj) || {stem: q.question || "", options: {}}; if (cur !== mine) return;
  try { setMarks(L.picture?.marks); } catch (e) { console.error(e); setMarks([]); }                      // colours are extra: they must never cost the student the question
  const t = $("#thread"); t.innerHTML = "";
  if (q.image) { const i = el("img", "q-img"); i.src = q.image; i.alt = "The question you snipped"; i.title = "Click to enlarge"; i.onclick = () => enlarge(q.image); t.append(i); }
  if (q.question) { const d = el("div", q.image ? "q mine" : "q"); d.dir = "auto"; d.innerHTML = typed(L.stem); t.append(d); cur.opts = options(L.options); if (cur.opts) t.append(cur.opts.box); }
  if (L.picture) t.append(cur.stage = stage(L.picture));
  cur.top = el("div"); cur.page = el("div", "page"); cur.status = el("div", "wait", `${steps()}<span role="status"></span>`); cur.foot = el("div");
  t.append(cur.top, cur.page, cur.status, cur.foot); t.scrollTop = 0; $("#about").hidden = false; status("Looking in your answer keys");
  cur.run = await call("solve", JSON.stringify({question: q.question, shot: q.shot, slow: q.slow, force: q.force, nokey: q.nokey, qid: q.qid, subject: subj}));
}

/* the options as tiles; the right one lights up when it is known */
function options(o, pick) {
  const e = Object.entries(o || {}); if (e.length < 2) return null;
  const box = el("div", "opts" + (e.some(([, t]) => t.length > 34) ? " wide" : "")), at = {};
  for (const [L, t] of e) { const b = at[L] = el(pick ? "button" : "div", "opt"); b.append(el("b", "", L), el("span")); b.lastChild.dir = "auto"; b.lastChild.innerHTML = typed(t) || "<em>(no text in the file)</em>"; if (pick) b.onclick = () => pick(L); box.append(b); }
  return {box, at, light(right, mine) { box.classList.add("done"); for (const [k, b] of Object.entries(at)) { b.disabled = true; b.classList.toggle("right", k === right); b.classList.toggle("wrong", k === mine && mine !== right); } }};
}

/* ---------- the picture ---------- */
function stage(p) {
  const s = el("div", "stage"); try { s.append(drawPicture(p)); } catch (e) { console.error(e); return el("div"); }                // a drawing that fails must never cost the student the steps
  if (p.caption) s.append(el("div", "cap", `<span>${esc(p.caption)}</span>`)); return s;
}
$("#thread").addEventListener("scroll", () => {                                        // it stays in view and gets smaller while the student reads on
  const t = $("#thread"), s = cur?.stage, p = s?.previousElementSibling; if (!s?.isConnected) return;
  const top = p ? p.offsetTop + p.offsetHeight : 0, mini = s.classList.contains("mini"); if (!mini) s._h = Math.max(s._h || 0, s.offsetHeight);
  s.classList.toggle("mini", t.scrollTop > top + (mini ? 8 : Math.max(60, s._h - 150) + 40));      // the two limits lie further apart than the page shrinks, so it cannot flicker
}, {passive: true});
/* room to read: what was asked moves up to just under the picture, and the answer fills the space below it */
function lift(x) { x.style.scrollMarginTop = (cur.stage ? 162 : 6) + "px"; const go = () => x.isConnected && x.scrollIntoView({block: "start", behavior: "smooth"}); go(); setTimeout(go, 420); }
$("#thread").addEventListener("mouseover", e => {                                      // pointing at a step lights its quantities up in the picture
  const pic = $("#thread .pic"); if (!pic) return; const row = e.target.closest(".row"), on = new Set(row ? [...row.querySelectorAll(".qk")].map(x => x.className.match(/q(\d)/)?.[1]) : []);
  let any = 0; pic.querySelectorAll("[data-q]").forEach(x => { const y = on.has(x.dataset.q); any += y; x.classList.toggle("on", y); }); pic.classList.toggle("dim", any > 0);
});

/* ---------- while it works: the ball climbs with real progress, nothing spins ---------- */
function status(s, part) {
  const n = cur.fu || cur, w = n.status; if (!s) { w.hidden = true; return; } w.hidden = false; w.querySelector("span").textContent = s;
  if (part !== undefined) { const k = part > .66 ? 3 : part > .33 ? 2 : part > 0 ? 1 : 0, at = [[-32, 24], [-31, 18], [-15.5, 9], [0, 0]][k]; w.querySelectorAll(".steps path").forEach((p, i) => p.classList.toggle("on", i < k)); w.querySelector(".ball").style.transform = `translate(${at[0]}px,${at[1]}px)`; }
}
const nearEnd = () => { const t = $("#thread"); return t.scrollHeight - t.scrollTop - t.clientHeight < 110; };
let timer = 0;
function draw() { if (!timer) timer = setTimeout(() => { timer = 0; drawNow(); }, 120); }
function drawNow() {
  if (!cur) return;
  const stick = cur.live && cur.follow === true;
  if (cur.fu) cur.fu.body.innerHTML = md(cur.fu.raw, cur.fu.live);
  else if (cur.raw.trim()) {
    const r = drawPage(cur.page, cur.raw, cur.live, cur.limit); nextButton(r.hidden);
    if (cur.live && r.steps !== cur.step) { cur.step = r.steps; status(`Writing step ${r.steps}`, Math.min(1, r.steps / 3)); }
  }
  if (stick) $("#thread").scrollTop = 1e9;
}
function nextButton(hidden) {
  if (!hidden) { cur.next?.remove(); cur.next = null; keyBar(); return; }
  if (!cur.next) {
    cur.next = el("div", "next"); cur.page.after(cur.next);
    cur.next.append(btn("go", "Show the next step", () => { cur.limit++; drawNow(); foot(); cur.page.lastChild?.scrollIntoView({block: "nearest", behavior: "smooth"}); }), btn("soft", "Show everything", () => { cur.limit = Infinity; drawNow(); foot(); }));
  }
}

function onAnswer(kind, p) {
  const f = cur.fu;
  if (kind === "status") status(p, f || cur.raw ? undefined : 0);
  else if (kind === "progress") status(p.text || "Reading the question", p.part);
  else if (kind === "key") { cur.key = p; if (!subj) cover(p.subject); keyBar(); }
  else if (kind === "near") near(p);
  else if (kind === "sources") { cur.src = p; if (!subj && p.subject) cover(p.subject); }
  else if (kind === "picture") { if (f) { const d = stage(p); d.classList.add("still"); f.box.prepend(d); } }                       // a "what if" gets its own drawing with the new numbers
  else if (kind === "text") { if (f) f.raw += p; else cur.raw += p; draw(); }
  else if (kind === "replace") { if (f) f.raw = p; else cur.raw = p; draw(); }
  else if (kind === "verdict") { if (!f) cur.verdict = p; }
  else if (kind === "error") {
    if (/^\[(WinError|Errno) |^Remote end closed|^IncompleteRead|^timed out/.test(p)) p = "The AI stopped in the middle of its work, perhaps because the memory ran out. Close some other programs, then try again.";      // the engine is gone
    status(""); if (f) { const n = el("div", "note bad"); n.textContent = p; f.box.append(n); } else cur.error = p;      // foot() shows it: it draws everything under the answer anew
  }
  else if (kind === "end") {
    status(""); setBusy(false);
    if (f) { f.live = false; drawNow(); cur.fu = null; } else { cur.live = false; cur.cancelled = p.cancelled; drawNow(); foot(); }
  }
}

/* ---------- where the answer came from ---------- */
const hidden = () => cur.limit !== Infinity && cur.next && !cur.peek;
function keyBar() {
  const k = cur.key; if (!k) return; const hide = hidden() || (cfg.reveal && cur.live && !cur.peek), doubt = k.flag === 1 || !!k.clash || cur.verdict?.agrees === false;
  if (!hide && k.letter) cur.opts?.light(k.letter);
  cur.top.querySelector(".keybar")?.remove(); const b = el("div", "keybar" + (doubt ? " doubt" : ""));
  b.innerHTML = `<b>${hide ? "This one is in your answer keys" : "Answer key: " + inline((k.letter ? k.letter + ") " : "") + k.answer)}</b><button class="link">${hide ? "Show answer" : "Open the page"}</button><span class="from">${esc(k.exam)}${k.num ? ", question " + k.num : ""}${k.topic ? ". Topic: " + esc(k.topic) : ""}</span>` +
    (cur.verdict?.agrees === false ? `<span class="from">Careful: working it out did not lead to this answer. Compare the steps with the key, and ask your teacher.</span>` : k.clash ? `<span class="from">Careful, your keys disagree here. ${esc(k.clash)} Ask your teacher which one counts.</span>` : k.flag === 1 ? `<span class="from">The key itself marks this question as uncertain.</span>` : "");
  b.querySelector("button").onclick = () => hide ? (cur.peek = true, keyBar()) : openSource(k.src, k.page, k.exam);
  cur.top.prepend(b);
}
/* no exact match, but a question that looks almost the same: the student decides */
function near(p) {
  const b = el("div", "near", `<strong>${p.same ? "This question is in your keys" : "Almost the same question is in your keys"}</strong><p>${typed(p.question)}</p><span class="from">${esc(p.exam)}${p.num ? ", question " + p.num : ""}</span>`);
  b.append(btn("soft", "Show its solution", () => start({question: p.question, qid: p.id}))); cur.top.append(b);
}

function foot() {
  const f = cur.foot, v = cur.verdict || {}; f.innerHTML = ""; if (cur.next) return;
  const add = (kind, fig = true) => btn(kind, fig ? "Add what the figure shows" : "Add what is missing", () => { modeSet("new"); $("#ask").value = cur.q.question.trim() + (fig ? "\nFigure: " : "\nFrom before: "); grow(); toEnd(); });
  if (v.source === "ask") {                                                              // something is missing: ask for it instead of making it up
    const said = `“${esc(v.said || "")}”`, [head, why] = {
      before: ["This question leans on an earlier one", `It says ${said}, but this text does not explain that, so the AI would have to make it up. Add the facts in one line, for example: 700 of 1,000 people read Newsweek, 400 read both.`],
      none: ["The values are missing", "This text asks for a result but gives nothing to work with, so the AI would have to make the numbers up. Add them in one line, for example: a 2 kg block, pulled with 10 N, μ = 0.2."],
      values: ["Some values are missing", `The AI began to use ${said} as given, but your question does not say that. Add the missing values in one line, for example: 700 of 1,000 people read Newsweek, 400 read both.`],
    }[v.what] || ["This question needs its figure", "The figure is not in your text. Snip the question together with its figure and 7etah looks at it, or write in one line what it shows, for example: 6 Ω and 3 Ω in parallel, that pair in series with 4 Ω."];
    const d = el("div", "near", `<strong>${head}</strong><p>${why}</p>`), a = el("div", "acts");
    a.append(add("go", !v.said), btn("soft", "Solve it anyway", () => start({...cur.q, force: true}))); d.append(a); f.append(d); $("#about").hidden = true; return;
  }
  if (cur.key) keyBar(); else if (v.letter && !cur.cancelled) cur.opts?.light(v.letter);
  const say = (t, bad) => { const d = el("p", "note" + (bad ? " bad" : "")); d.textContent = t; f.append(d); }, whole = (!cur.cancelled || v.source) && !cur.error;      // one line per remark, warnings first
  if (cur.error) say(cur.error, 1); else if (!whole) say("Stopped before the end.", 1); else if (v.cut) say("This answer was cut short.", 1);
  if (v.exact) say(`Careful: an exact calculation gives ${v.exact.replace(/\$/g, "")}. Trust that, not the steps above.`, 1);
  else if (v.lacks && whole) say("The AI says that something is missing in this question. Add it, then solve again.", 1);
  else if (whole && !v.cut && v.unsure) say("The AI was not sure about this one, so ask your teacher before you rely on it.", 1);
  if (v.guess && whole) say("The steps never arrive at this value, so the AI picked it instead of working it out. Do not rely on it.", 1);
  if (v.drawn && whole) say("The choices here are drawings, and that is where the AI makes most of its mistakes. Hold each drawing against the idea and step 1 yourself before you rely on the letter.", 1);
  if (v.made && whole) say(`Check the start: the steps use ${v.made} as given, but your question does not say that.`, 1);
  if (v.figure && whole) say("This question talks about a figure that is not in your text. Snip the question together with its figure, or add what it shows, then solve it again.", 1);
  if (v.wrong) say(`${v.wrong} calculation${v.wrong > 1 ? "s" : ""} above still look${v.wrong > 1 ? "" : "s"} wrong.`, 1);
  const ok = v.checked && !v.wrong ? `${v.checked} calculation${v.checked > 1 ? "s" : ""} re-checked` : "";
  if (!cur.key && whole && cur.raw && v.seen) say("Worked out by the AI on this PC, not taken from an answer key. New figures are hard for it: in a test it got only 10 of 25 right. Compare “Picture” above with your question first, then check the steps." + (ok ? " " + ok + "." : ""), 1);
  else if (!cur.key && whole && cur.raw) say("Worked out by the AI on this PC, not taken from an answer key. " + (ok ? ok + ", but check" : "Check") + " it against your notes."); else if (ok) say(ok + ".");
  const items = cur.src?.items || [];
  if (items.length) {
    const d = el("details", "src", `<summary>${items.length} related place${items.length > 1 ? "s" : ""} in your files</summary>`);
    for (const s of items) { const b = el("button", "", `<b>${esc(s.name)}${s.page && s.type === "passage" ? `, page ${s.page}` : ""}</b><span>${esc(s.text)}</span>`); b.onclick = () => openSource(s.src, s.page, s.name); d.append(b); }
    f.append(d);
  }
  const a = el("div", "acts");
  if (cur.raw && !cur.cancelled && !cur.error) {
    const c = btn("soft", "Copy solution", () => { api.copy(cur.raw); c.textContent = "Copied"; setTimeout(() => c.textContent = "Copy solution", 1400); }); a.append(c);
    if (v.instant) a.append(btn("soft", "Explain it in smaller steps", () => start({...cur.q, slow: true})));
    if (cur.key && cur.q.shot) a.append(btn("soft", "Not this one? Let the AI look", () => start({...cur.q, slow: false, nokey: true})));
    if (v.seen) a.append(btn("soft", "Correct what it saw", () => { modeSet("new"); shot = {url: cur.q.image, id: cur.q.shot}; showShot(); $("#ask").value = (cur.q.question ? cur.q.question + "\n" : "") + "It is really: "; grow(); toEnd(); }));
    else if (v.figure) a.append(add("soft")); else if (v.lacks || v.made) a.append(add("soft", false));
  } else a.append(btn("soft", "Try again", () => start(cur.q)));
  f.append(a);
}

/* ---------- explain a step, follow-up questions ---------- */
$("#thread").addEventListener("click", e => {
  const b = e.target.closest("[data-step]"); if (!b || busy) return;
  const row = b.closest(".row"), r = row._raw; let a = row.querySelector(".aside"); if (!a) row.querySelector(".cell").append(a = el("div", "aside"));
  a.innerHTML = ""; b.hidden = true; ask({step: `Step ${r.n}: ${r.title}\n${r.body}`}, a); if (a.getBoundingClientRect().bottom > $("#thread").getBoundingClientRect().bottom - 150) lift(row);
});
function followUp(text) {
  const t = $("#thread"), box = el("div", "fu"), q = el("div", "fu-q"), pg = el("div", "aside"); q.dir = "auto"; q.textContent = text; box.append(q, pg);
  t.querySelectorAll(".fu").forEach(x => x.style.minHeight = ""); box.style.minHeight = t.clientHeight - (cur.stage ? 172 : 16) + "px"; t.append(box); ask({ask: text}, pg); lift(box);
}
async function ask(x, box) {
  const body = el("div", "cell"), st = el("div", "wait", `${steps()}<span role="status"></span>`); st.style.padding = "2px 0"; box.append(body, st);
  cur.fu = {raw: "", live: true, body, status: st, box}; setBusy(true); status("Thinking", 0);
  cur.run = await call("follow", JSON.stringify({question: cur.q.question, shot: cur.q.shot, solution: cur.raw, ...x}));
}

/* ---------- source pages ---------- */
let vw = null;
async function openSource(src, page, name) { vw = {src, page, name}; $("#viewer").hidden = false; $("#viewer").classList.remove("zoom"); await showPage(); }
async function showPage() {
  const v = $("#viewer"), r = await call("page_image", vw.src, vw.page), i = d => `<svg viewBox="0 0 20 20"><path d="${d}"/></svg>`;
  v.innerHTML = `<div class="top"><span>${esc(vw.name)}, page ${vw.page}${r.pages ? " of " + r.pages : ""}</span><button class="ico" aria-label="Previous page">${i("M12 5l-5 5 5 5")}</button><button class="ico" aria-label="Next page">${i("M8 5l5 5-5 5")}</button>
    <button class="ico" aria-label="Zoom">${i("M13 13l4 4M7 9h4M9 7v4M14 9A5 5 0 114 9a5 5 0 0110 0")}</button><button class="ico" aria-label="Close">${i("M5 5l10 10M15 5L5 15")}</button></div>
    <div class="pg">${r.image ? `<img alt="Page ${vw.page}" src="${r.image}">` : `<p class="note bad">${esc(r.error || "This page cannot be shown.")}</p>`}</div>`;
  const [p, n, z, c] = v.querySelectorAll("button");
  p.onclick = () => { if (vw.page > 1) { vw.page--; showPage(); } }; n.onclick = () => { if (!r.pages || vw.page < r.pages) { vw.page++; showPage(); } };
  z.onclick = () => v.classList.toggle("zoom"); c.onclick = () => v.hidden = true; c.focus();
}

function enlarge(url) {
  const v = $("#viewer"); vw = null; v.hidden = false; v.classList.remove("zoom"); v.innerHTML = `<div class="top"><span>Your question</span><button class="ico" aria-label="Close"><svg viewBox="0 0 20 20"><path d="M5 5l10 10M15 5L5 15"/></svg></button></div><div class="pg"><img alt="Your question"></div>`;
  v.querySelector("img").src = url; v.querySelector("img").onclick = () => v.classList.toggle("zoom"); const c = v.querySelector("button"); c.onclick = () => v.hidden = true; c.focus();
}

/* ---------- practice ---------- */
let P = {subject: "Physics", n: 0, ok: 0};
function setTab(t) {
  for (const x of ["solve", "practice"]) { $("#" + x).hidden = x !== t; $("#tab-" + x).setAttribute("aria-selected", x === t); }
  if (t === "practice") { if (subj && info.practice_subjects.includes(subj)) P.subject = subj; topics(); } else cover(cur?.key?.subject || cur?.src?.subject || subj);
}
$("#tab-solve").onclick = () => setTab("solve"); $("#tab-practice").onclick = () => setTab("practice");
async function topics() {
  const root = $("#practice"), r = await call("topics", P.subject), max = Math.max(1, ...r.days.map(d => d.n)); cover(P.subject); root.innerHTML = "";
  const s = el("div", "strip", info.practice_subjects.map(x => `<button class="tile" data-s="${code(x)}" data-n="${esc(x)}" aria-pressed="${x === P.subject}" title="${esc(x)}"><b>${x === P.subject ? esc(x) : code(x)}</b></button>`).join(""));
  s.querySelectorAll("button").forEach(b => b.onclick = () => { P.subject = b.dataset.n; topics(); }); root.append(s);
  const k = el("div", "kpi", `<div><strong>${r.done ? Math.round(100 * r.right / r.done) + "%" : "0"}</strong><small>${r.done ? `right, out of ${r.done} answered` : "answered so far"}</small></div><div class="week">${r.days.map(d => `<div title="${d.n} answered on ${esc(d.d)}"><i style="height:${Math.round(44 * d.n / max)}px"></i>${esc(d.d)}</div>`).join("")}</div>`);
  root.append(k, btn("go", "Mix all topics", () => drill(null)), el("div", "h2", "Topics"));
  for (const t of r.topics) {
    const b = el("button", "topic", `<span>${esc(t.title)}</span><span class="n">${t.done ? `${t.right} of ${t.done} right` : `${t.count} questions`}</span><span class="m"><i style="width:${t.done ? Math.round(100 * t.right / t.done) : 0}%"></i></span>`);
    b.onclick = () => drill(t.lo); root.append(b);
  }
  root.scrollTop = 0;
}
async function drill(lo) {
  const q = await call("drill", JSON.stringify({subject: P.subject, lo})), root = $("#practice"); root.innerHTML = "";
  const m = el("div", "meta", `<span></span><span></span>`), score = () => m.lastChild.textContent = P.n ? `${P.ok} of ${P.n} right this session` : ""; m.firstChild.append(btn("link", "All topics", topics)); score(); root.append(m);
  if (!q || !q.id) { root.append(el("div", "note", "No multiple-choice questions for this topic yet.")); return; }
  const d = el("div", "q"); d.innerHTML = typed(q.stem); root.append(d);
  const o = options(q.options, async L => {
    const ok = L === q.letter; P.n++; P.ok += ok; score(); o.light(q.letter, L); call("mark", q.id, q.lo || "", ok);
    const a = el("div", "acts"), next = btn("go", "Next question", () => drill(lo)); a.style.paddingTop = "10px";
    a.append(next, btn("soft", q.steps ? "Open in Solve" : "Solve it step by step", () => { setTab("solve"); start({question: q.question}); })); root.append(a);
    if (q.steps) { setMarks(q.picture?.marks); if (q.picture) root.append(stage(q.picture)); const pg = el("div", "page"); drawPage(pg, q.steps, false); pg.querySelectorAll(".more").forEach(x => x.remove()); root.append(pg); }
    next.focus({preventScroll: true}); a.scrollIntoView({block: "nearest", behavior: "smooth"});
  });
  root.append(o.box, el("div", "meta", `<span>${esc(q.exam)}${q.num ? ", question " + q.num : ""}</span><span>${esc(q.topic)}</span>`)); root.scrollTop = 0;
}

/* ---------- settings + window ---------- */
$("#b-set").onclick = () => { const s = $("#settings"); s.hidden = !s.hidden; $("#b-set").setAttribute("aria-expanded", !s.hidden); if (!s.hidden) drawSettings(); };
function drawSettings() {
  const s = $("#settings"), seg = (k, o) => `<div class="seg" data-k="${k}">${o.map(([v, t]) => `<button data-v="${v}" aria-pressed="${String(cfg[k]) === String(v)}">${t}</button>`).join("")}</div>`;
  const sw = (k, l) => `<button class="switch" role="switch" data-k="${k}" aria-checked="${!!cfg[k]}" aria-label="${l}"></button>`;
  s.innerHTML = `<div class="r"><span>Theme</span>${seg("theme", [["auto", "Auto"], ["light", "Light"], ["dark", "Dark"]])}</div>
   <div class="r"><span>Text size</span>${seg("size", [[13.5, "S"], [14.5, "M"], [16, "L"], [18, "XL"]])}</div>
   <div class="r"><span>One step at a time<small>Hides the answer so you can try first</small></span>${sw("reveal", "One step at a time")}</div>
   <div class="r"><span>Start with Windows<small>${info.old_start && !cfg.autostart ? "In place of the old StudyBuddy, which starts now" : "The button waits at the screen edge"}</small></span>${sw("autostart", "Start with Windows")}</div>
   <div class="r"><span>Shortcuts<small>${esc(info.hotkeys?.toggle || "none")} to open, ${esc(info.hotkeys?.snip || "none")} to snip</small></span></div>
   <div class="r"><span><small>${esc(info.about)}</small></span><button class="soft" id="quit">Quit</button></div>`;
  s.querySelectorAll(".seg button").forEach(b => b.onclick = () => save(b.parentNode.dataset.k, b.parentNode.dataset.k === "size" ? +b.dataset.v : b.dataset.v));
  s.querySelectorAll(".switch").forEach(b => b.onclick = () => save(b.dataset.k, !cfg[b.dataset.k])); $("#quit").onclick = () => api.quit();
}
async function save(k, v) { cfg = await call("set", k, JSON.stringify(v)); look(); drawSettings(); }
document.addEventListener("mousedown", e => { if (!e.target.closest("#settings,#b-set")) $("#settings").hidden = true; });
$("#b-new").onclick = () => { if (busy) api.cancel(); setBusy(false); setTab("solve"); home(); $("#ask").focus(); };
$("#b-hide").onclick = () => api.hide_window();
$("#bar").addEventListener("mousedown", e => { if (e.button === 0 && !e.target.closest("button")) api.drag(); });
// This is a program window, not a browser tab: no refresh, print, page search, page zoom, dropped files or browser menu.
document.addEventListener("contextmenu", e => { if (!e.target.closest("textarea")) e.preventDefault(); });
for (const k of ["dragover", "drop"]) document.addEventListener(k, e => e.preventDefault());
document.addEventListener("wheel", e => { if (e.ctrlKey) e.preventDefault(); }, {passive: false});
document.addEventListener("keydown", e => {
  const k = e.key.toLowerCase(), c = e.ctrlKey || e.metaKey;
  if (/^f([1-9]|1[0-2])$/.test(k) || (c && "rpsfgujhotdkle+-=0".includes(k)) || (e.altKey && (k === "arrowleft" || k === "arrowright"))) e.preventDefault();
}, true);
document.addEventListener("keydown", e => {                                                // typing or pasting anywhere on the page lands in the question box
  const a = $("#ask"), c = e.ctrlKey || e.metaKey;
  if (((e.key.length === 1 && e.key !== " " && !c && !e.altKey) || (c && e.key.toLowerCase() === "v")) && !document.activeElement.matches("input,textarea,select") && a.offsetParent && $("#settings").hidden && $("#viewer").hidden) a.focus();
}, true);
document.addEventListener("keydown", e => {
  if (e.key === "Escape") { if (!$("#viewer").hidden) $("#viewer").hidden = true; else if (!$("#settings").hidden) $("#settings").hidden = true; else api.hide_window(); }
  if (e.ctrlKey && e.key.toLowerCase() === "n") { e.preventDefault(); $("#b-new").click(); }
});
$("#thread").addEventListener("wheel", e => { if (cur) cur.follow = e.deltaY > 0 && nearEnd(); }, {passive: true});

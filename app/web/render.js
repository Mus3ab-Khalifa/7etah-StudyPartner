/* Text -> solution rows. Everything that comes from the AI or a file is escaped first; only the markup built here reaches the page. */
"use strict";
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

/* ---------- maths ---------- */
/* A quantity that is drawn in the picture gets the picture's colour behind its symbol. marks = [{base:"q", sub:"1", n:1}] */
let marks = [], marksKey = "";
function setMarks(m) { marks = (m || []).filter(x => x.base).map(x => ({...x, re: new RegExp("^" + x.base.replace(/\\/g, "\\\\") + (x.sub ? `\\s*_\\s*(?:\\{\\s*(?:\\\\(?:text|mathrm)\\s*\\{)?${x.sub}\\}?\\s*\\}|${x.sub.length === 1 ? x.sub : "(?!)"})` : "(?![_a-zA-Z']|\\s*_)"))})); marksKey = marks.map(x => x.base + x.sub + x.n).join(); }
function markTex(s) {
  if (!marks.length) return s;
  const group = i => { let d = 0; for (; i < s.length; i++) { if (s[i] === "\\") { i++; continue; } if (s[i] === "{") d++; else if (s[i] === "}" && --d === 0) return i + 1; } return i; };
  let out = "", i = 0;
  while (i < s.length) {
    const rest = s.slice(i); let m;
    if ((m = rest.match(/^\\(?:text|mathrm|textbf|operatorname\*?|begin|end|tag)\s*(?=\{)/))) { const j = group(i + m[0].length); out += s.slice(i, j); i = j; continue; }
    const k = marks.find(x => (m = rest.match(x.re)));
    if (k) { out += `\\htmlClass{qk q${k.n}}{${m[0]}}`; i += m[0].length; continue; }
    if ((m = rest.match(/^\\(?:[a-zA-Z]+|.)/))) { out += m[0]; i += m[0].length; continue; }
    if (s[i] === "_") { const j = s[i + 1] === "{" ? group(i + 1) : i + 2; out += s.slice(i, j); i = j; continue; }
    out += s[i++];
  }
  return out;
}
const texCache = new Map();
const OWN = c => c.command === "\\htmlClass" && /^qk q\d$/.test(c.class);
function tex(src, display) {
  const k = (display ? "D" : "I") + marksKey + "|" + src;
  if (!texCache.has(k)) {
    const run = s => katex.renderToString(s, {displayMode: display, throwOnError: true, trust: OWN, strict: "ignore", maxExpand: 200});
    let h; try { h = run(markTex(src)); } catch { try { h = run(src); } catch { h = `<code>${esc(src)}</code>`; } }
    if (texCache.size > 1200) texCache.clear();
    texCache.set(k, h);
  }
  return texCache.get(k);
}
const MATH = /\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|\$((?:\\\$|[^$\n])+?)\$/g;

/* Formulas typed without a formula editor: K_f, v_max, T_(k+1), 10^(−pH), Σ_{k=0}^{10}. Works on escaped text; names such as my_list stay as they are. */
const LOW = "_(?:\\{([^{}]{1,12})\\}|\\(([^()]{1,9})\\)|([kr]\\+1|[A-Za-z0-9]{1,11}))(?![\\w{(])",
  RAISE = /(?<=[\w)\]}₀-₉ₐ-ₜ²³°])\^(?:\{([^{}]{1,14})\}|\(((?:[^()]|\([^()]*\)){1,24})\)|([+\-−]?(?:\d+(?:\.\d+)?|Δ?[A-Za-z]))(?![A-Za-z]))/g,
  LOWER = new RegExp("(?<![A-Za-z_])([A-Za-zΑ-ω]°?|mv|[A-Z][A-Za-z]{1,3})" + LOW, "g"), AFTER = new RegExp("(<\\/(?:su[bp]|span)>|[\\])²³])" + LOW, "g");
const SIGN = /(\s[∝≈≤≥≠→⇒⇌])(?=[\w(√∛−Α-ωΔ∆½¼⅓|\[])/g;                // the exam files lose the space after these signs: "T² ∝r³"
const VEC = /([A-Za-z])\u20d7(?:([A-Z])(?![a-z\u20d7]))?/g;                       // "A⃗B" is the vector AB: one arrow over both letters
const scripts = t => scripts2(t.replace(SIGN, "$1 ").replace(VEC, (_, a, b) => `<span class="vec">${a}${b || ""}</span>`));
const scripts2 = s => /[_^]/.test(s) ? s.replace(RAISE, (_, a, b, c) => `<sup>${a ?? b ?? c}</sup>`).replace(LOWER, (_, x, a, b, c) => `${x}<sub>${a ?? b ?? c}</sub>`).replace(AFTER, (_, x, a, b, c) => `${x}<sub>${a ?? b ?? c}</sub>`) : s;

const typed = s => scripts(esc(s));                               // text of a question or option

/* ---------- small, safe markdown: paragraphs, lists, tables, code, bold, italic, maths ---------- */
function md(src, live) {
  const keep = [];
  const hold = h => `\u0001${keep.push(h) - 1}\u0002`;
  let s = String(src || "").replace(/\r/g, "");
  s = s.replace(/```[\w+-]*\n?([\s\S]*?)(?:```|$)/g, (_, c) => "\n" + hold(`<pre><code>${esc(c.replace(/\n$/, ""))}</code></pre>`) + "\n");
  s = s.replace(/`([^`\n]+)`/g, (_, c) => hold(`<code>${esc(c)}</code>`));
  s = s.replace(MATH, (_, a, b, c, d) => (a ?? b) !== undefined ? "\n" + hold(tex((a ?? b).trim(), true)) + "\n" : hold(tex((c ?? d).trim(), false)));
  if (live) s = s.replace(/(\$|\\\(|\\\[)[^$]*$/, "…");             // a formula still being written
  s = scripts(esc(s));
  s = s.replace(/\*\*([^*\n]+?)\*\*/g, "<strong>$1</strong>").replace(/(^|[^\w*])\*([^*\n]+?)\*(?!\w)/g, "$1<em>$2</em>").replace(/\*\*/g, "");
  const out = []; let list = null, para = [];
  const flushP = () => { if (para.length) { out.push(`<p dir="auto">${para.join("<br>")}</p>`); para = []; } };
  const flushL = () => { if (list) { out.push(`<${list.t}>${list.i.map(x => `<li dir="auto">${x}</li>`).join("")}</${list.t}>`); list = null; } };
  const lines = s.split("\n");
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i].trim(); let m;
    if (/^\|.*\|$/.test(l) && /^\|?[\s:|-]+\|?$/.test((lines[i + 1] || "").trim()) && (lines[i + 1] || "").includes("-")) {
      flushP(); flushL();
      const cells = r => r.trim().replace(/^\||\|$/g, "").split("|").map(x => x.trim());
      let h = `<table><tr>${cells(l).map(x => `<th>${x}</th>`).join("")}</tr>`; i += 2;
      for (; i < lines.length && /^\|.*\|?$/.test(lines[i].trim()) && lines[i].trim(); i++) h += `<tr>${cells(lines[i]).map(x => `<td>${x}</td>`).join("")}</tr>`;
      i--; out.push(h + "</table>"); continue;
    }
    if (!l) { flushP(); if (!/^\s*(?:[-*•]|\d+[.)])\s/.test(lines[i + 1] || "")) flushL(); continue; }
    if (/^-{3,}$/.test(l)) { flushP(); flushL(); continue; }
    if ((m = l.match(/^[-*•]\s+(.*)/))) { flushP(); if (list?.t !== "ul") { flushL(); list = {t: "ul", i: []}; } list.i.push(m[1]); continue; }
    if ((m = l.match(/^\d+[.)]\s+(.*)/))) { flushP(); if (list?.t !== "ol") { flushL(); list = {t: "ol", i: []}; } list.i.push(m[1]); continue; }
    if ((m = l.match(/^#{1,6}\s+(.*)/))) { flushP(); flushL(); out.push(`<p dir="auto"><strong>${m[1]}</strong></p>`); continue; }
    if (/^\u0001\d+\u0002$/.test(l) && /katex-display|<pre>/.test(keep[+l.slice(1, -1)])) { flushP(); if (list) list.i[list.i.length - 1] += l; else out.push(l); continue; }
    if (list && /^\s{2,}/.test(lines[i])) { list.i[list.i.length - 1] += " " + l; continue; }
    flushL(); para.push(l);
  }
  flushP(); flushL();
  return out.join("").replace(/\u0001(\d+)\u0002/g, (_, n) => keep[+n]);
}
const inline = s => md(s).replace(/^<p[^>]*>|<\/p>$/g, "");

/* ---------- raw solution text -> [{kind, n, title, body}] ---------- */
const HEAD = /^\s*(#{1,4}\s*)?(\*\*\s*)?(in the (?:picture|figure)|given|find|idea|check|watch out|final answer|answer|step\s+(\d+))\b\s*(:)?\s*(\*\*)?\s*([:.—–-])?\s*(.*)$/i;
const LABEL = {seen: "Picture", given: "Given", find: "Find", idea: "Idea", check: "Check", watch: "Watch out", answer: "Answer"};
function rows(raw) {
  const out = [{kind: "intro", body: ""}]; let code = false;
  for (const line of String(raw || "").split("\n")) {
    if (/^\s*```/.test(line)) code = !code;
    const m = !code && line.match(HEAD);
    if (m && (m[1] || m[2] || m[5] || m[7])) {
      const w = m[3].toLowerCase(), rest = m[8].replace(/\*\*\s*$/, x => (m[8].match(/\*\*/g) || []).length % 2 ? "" : x);
      const kind = w.startsWith("step") ? "step" : w.startsWith("in the") ? "seen" : w.startsWith("watch") ? "watch" : w.includes("answer") ? "answer" : w;
      if (kind === "step") out.push({kind, n: +m[4], title: rest, body: ""});
      else out.push({kind, body: rest});
      continue;
    }
    const last = out[out.length - 1]; last.body += (last.body ? "\n" : "") + line;
  }
  return out.filter(r => r.kind === "step" || r.body.trim());
}

/* "q = 3 C, d = 9 cm" -> one chip per quantity (only when every part really is a quantity) */
function chips(body, live) {
  const parts = []; let d = 0, t = "", m = false;
  for (const c of body.trim().replace(/\n+(?:[-*•]\s*)?/g, "; ")) { if (c === "$") m = !m; if ("({[".includes(c)) d++; if (")}]".includes(c)) d--; if (!m && d <= 0 && (c === "," || c === ";")) { parts.push(t); t = ""; } else t += c; }
  parts.push(t); const p = parts.map(x => x.replace(/^\s*(?:and|[-*•])\s+/, "").trim()).filter(Boolean);
  if (live || p.length < 2 || p.length > 9 || !p.every(x => x.length < 90 && /[=≈]/.test(x))) return md(body, live);
  return `<div class="chips">${p.map(x => { const h = inline(x.replace(/\.$/, "")), q = h.match(/class="enclosing qk (q\d)|class="qk (q\d)|qk (q\d)/); return `<span class="${q ? q[1] || q[2] || q[3] : ""}">${h}</span>`; }).join("")}</div>`;
}

function rowHTML(r, live) {
  if (r.kind === "intro") return `<div class="lab"></div><div class="cell">${md(r.body, live)}</div>`;
  if (r.kind === "step") {
    const ask = live ? "" : `<button class="link more" data-step="${r.n}" title="Explain this step in more detail">Explain</button>`, body = md(r.body, live);
    return `<div class="lab" aria-label="Step ${r.n}">${r.n}</div><div class="cell">${r.title ? `<div class="hd"><h3 dir="auto">${inline(r.title)}</h3>${ask}</div>${body}` : `<div class="hd bare"><div>${body}</div>${ask}</div>`}</div>`;
  }
  if (r.kind === "answer") return `<div class="lab" aria-label="Answer">${steps()}</div><div class="cell"><div>${md(r.body, live)}</div></div>`;
  return `<div class="lab">${LABEL[r.kind]}</div><div class="cell">${r.kind === "given" ? chips(r.body, live) : md(r.body, live)}</div>`;
}

/* Draw rows into a .page, touching only the rows that changed. limit = how many steps are revealed. */
function drawPage(page, raw, live, limit = Infinity) {
  let rs = rows(raw), hidden = 0;
  if (limit !== Infinity) {
    const total = rs.filter(r => r.kind === "step").length; let n = 0; const vis = [];
    for (const r of rs) {
      if (r.kind === "step") { if (++n > limit) { hidden++; continue; } }
      else if (["answer", "check", "watch"].includes(r.kind) && (limit <= total || live)) { hidden++; continue; }
      vis.push(r);
    }
    rs = vis;
  }
  let first = true;
  rs.forEach((r, i) => {
    const isLive = live && !hidden && i === rs.length - 1, sig = r.kind + (r.n || "") + "|" + (r.title || "") + "|" + r.body + "|" + isLive + marksKey;
    let e = page.children[i]; const fresh = !e; if (!e) page.appendChild(e = document.createElement("div"));
    if (e._sig !== sig) {
      const aside = e.querySelector(".aside"); e.className = "row " + r.kind + (r.kind === "step" && first ? " first" : "") + (fresh || e.classList.contains("new") ? " new" : "");
      e.innerHTML = rowHTML(r, isLive); e._sig = sig; e._raw = r; if (aside && r.kind === "step") e.querySelector(".cell").appendChild(aside);
    }
    if (r.kind === "step") first = false;
  });
  while (page.children.length > rs.length) page.lastChild.remove();
  return {hidden, steps: rs.filter(r => r.kind === "step").length};
}

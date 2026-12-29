"use strict";
/* Draws what visual.py found in a question. Every number is worked out there; this file only puts it on paper.
   Parts that belong to one quantity carry data-q="n": the same number, and so the same colour, as that symbol in the steps. */
const drawPicture = (() => {
  const W = 580, r1 = v => Math.round(v * 10) / 10, c = n => typeof n === "number" ? `var(--c${n})` : n, mix = (n, p) => `color-mix(in srgb,${c(n)} ${p}%,var(--paper))`;
  const at = o => Object.entries(o).map(([k, v]) => v === undefined || v === null || v === false ? "" : ` ${k}="${esc(String(v))}"`).join("");
  const T = (x, y, s, cls = "", a = "middle") => `<text x="${r1(x)}" y="${r1(y)}" text-anchor="${a}"${cls ? ` class="${cls}"` : ""}>${esc(String(s))}</text>`;
  const L = (x1, y1, x2, y2, o = {}) => `<line x1="${r1(x1)}" y1="${r1(y1)}" x2="${r1(x2)}" y2="${r1(y2)}"${at({stroke: "var(--ink)", "stroke-width": 2, ...o})}/>`;
  const R = (x, y, w, h, o = {}) => `<rect x="${r1(x)}" y="${r1(y)}" width="${r1(w)}" height="${r1(h)}"${at({rx: 4, ...o})}/>`;
  const C = (x, y, r, o = {}) => `<circle cx="${r1(x)}" cy="${r1(y)}" r="${r1(r)}"${at(o)}/>`;
  const D = (d, o = {}) => `<path d="${d}"${at(o)}/>`;
  const G = (q, s) => `<g data-q="${q}">${s}</g>`;
  const thin = {stroke: "var(--faint)", "stroke-width": 1.4}, dash = {"stroke-dasharray": "5 5", "stroke-width": 1.8};
  const arrow = (x, y, dx, dy, n, w = 4) => {
    const l = Math.hypot(dx, dy) || 1, u = dx / l, v = dy / l, h = Math.min(13, l * .6), bx = x + dx - u * h, by = y + dy - v * h, s = h * .6;
    return L(x, y, bx, by, {stroke: c(n), "stroke-width": w, "stroke-linecap": "butt"}) + D(`M${r1(x + dx)} ${r1(y + dy)}L${r1(bx - v * s)} ${r1(by + u * s)}L${r1(bx + v * s)} ${r1(by - u * s)}z`, {fill: c(n)});
  };
  const span = (x1, x2, y, s) => L(x1, y, x2, y, thin) + L(x1, y - 5, x1, y + 5, thin) + L(x2, y - 5, x2, y + 5, thin) + T((x1 + x2) / 2, y + 5, s);
  const SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹⁻ⁿˣ", up = e => [...e].map(k => SUP["0123456789-nx".indexOf(k)] || k).join("");
  const maths = s => s.replace(/\^\(?(-?[\dnx]+)\)?/g, (_, e) => up(e)).replace(/-/g, "−").replace(/\*/g, "·").replace(/sqrt/g, "√").replace(/\s+/g, " ");
  const ticks = (a, b, n) => { const s = (b - a) / n, m = 10 ** Math.floor(Math.log10(s)), k = s / m, st = m * (k < 1.5 ? 1 : k < 3.5 ? 2 : k < 7.5 ? 5 : 10), out = []; for (let i = Math.ceil(a / st - 1e-9); i * st <= b + st * 1e-9; i++) out.push(+(i * st).toPrecision(12)); return out; };
  const num = v => (Math.abs(v) < 1e-12 ? "0" : Math.abs(v) >= 1e5 || Math.abs(v) < 1e-3 ? v.toExponential(1).replace(".0e", "e").replace(/e([+-]?)(\d+)/, (_, s, e) => "×10" + up((s === "-" ? "-" : "") + e)) : String(+v.toPrecision(5))).replace("-", "−");
  let uid = 0;

  const make = {
    /* ---------- graphs ---------- */
    plot(p, later) {
      const sq = p.inverse, H = 236, x0 = sq ? 180 : 52, x1 = sq ? 400 : 562, y0 = 10, y1 = sq ? 230 : p.xlab ? 200 : 212, [a, b] = p.x, [lo, hi] = p.y, X = v => x0 + (v - a) / (b - a) * (x1 - x0), Y = v => y1 - (v - lo) / (hi - lo) * (y1 - y0), id = "clip" + ++uid;
      let s = `<clipPath id="${id}"><rect x="${x0}" y="${y0}" width="${x1 - x0}" height="${y1 - y0}"/></clipPath>` + R(x0, y0, x1 - x0, y1 - y0, {rx: 0, fill: "var(--paper)"});
      for (const t of ticks(a, b, sq ? 6 : 9)) s += L(X(t), y0, X(t), y1, {stroke: t ? "var(--rule)" : "var(--faint)", "stroke-width": t ? 1 : 1.8}) + (sq ? "" : T(X(t), y1 + 17, num(t), "s"));
      for (const t of ticks(lo, hi, 5)) s += L(x0, Y(t), x1, Y(t), {stroke: t ? "var(--rule)" : "var(--faint)", "stroke-width": t ? 1 : 1.8}) + (sq ? "" : T(x0 - 7, Y(t) + 4, num(t), "s", "end"));
      let g = "";
      if (p.shade) { const [m, n] = p.shade, q = p.curves[0].pts.filter(t => t && t[0] >= m && t[0] <= n); g += G(1, D(`M${r1(X(m))} ${r1(Y(0))}` + q.map(([u, v]) => `L${r1(X(u))} ${r1(Y(v))}`).join("") + `L${r1(X(n))} ${r1(Y(0))}z`, {fill: mix(1, 28)})) + L(X(m), Y(0), X(m), Y(q[0][1]), dash) + L(X(n), Y(0), X(n), Y(q.at(-1)[1]), dash); }
      if (sq) g += L(X(a), Y(lo), X(b), Y(hi), {...dash, stroke: "var(--soft)"});
      for (const v of p.vlines || []) g += L(X(v.x), y0, X(v.x), y1, {...dash, stroke: c(2), "stroke-width": 2.2});
      for (const v of p.hlines || []) g += L(x0, Y(v.y), x1, Y(v.y), {...dash, stroke: c(4), "stroke-width": 2.2});
      if (p.slant) { const [m, k] = p.slant; g += L(X(a), Y(m * a + k), X(b), Y(m * b + k), {...dash, stroke: c(4), "stroke-width": 2.2}); }
      for (const v of p.drops || []) g += D(`M${r1(X(v.x))} ${y1}V${r1(Y(v.y))}H${x0}`, {...dash, stroke: "var(--faint)", "stroke-width": 1.4});
      p.curves.forEach((k, i) => { let d = "", pen = false; for (const q of k.pts) { if (!q) { pen = false; continue; } d += `${pen ? "L" : "M"}${r1(X(q[0]))} ${r1(Math.max(-900, Math.min(1200, Y(q[1]))))}`; pen = true; } g += D(d, {stroke: c(k.n), "stroke-width": 3, "stroke-linejoin": "round", "stroke-linecap": "round", "data-q": k.n}); });
      s += `<g clip-path="url(#${id})">${g}</g>`;
      const taken = [], dots = p.curves.flatMap(k => k.pts.filter(Boolean).map(q => [X(q[0]), Y(q[1])])).filter(q => q[1] > y0 - 2 && q[1] < y1 + 2);
      const put = (places, t, cls) => {                                                 // every label takes the emptiest of its possible places
        let best = null, low = 1e9; const w = String(t).length * 7.3 + 6;
        for (const [x, y, a] of places) { const l = a === "start" ? x : a === "end" ? x - w : x - w / 2, b = [l, y - 13, l + w, y + 5]; let n = b[0] < x0 || b[2] > x1 + 3 || b[1] < y0 - 3 || b[3] > y1 + 2 ? 500 : 0; for (const k of taken) if (b[0] < k[2] && b[2] > k[0] && b[1] < k[3] && b[3] > k[1]) n += 240; for (const q of dots) if (q[0] > b[0] && q[0] < b[2] && q[1] > b[1] && q[1] < b[3]) n += 1; if (n < low) { low = n; best = [x, y, a, b]; } }
        taken.push(best[3]); return T(best[0], best[1], t, cls, best[2]);
      };
      for (const m of [...(p.marks || []), ...(p.drops || []), ...(p.holes || [])]) taken.push([X(m.x) - 7, Y(m.y) - 7, X(m.x) + 7, Y(m.y) + 7]);
      const around = (x, y, k = 10) => [[x, y + 21, "middle"], [x, y - 12, "middle"], [x + k, y - 8, "start"], [x - k, y - 8, "end"], [x + k, y + 18, "start"], [x - k, y + 18, "end"]];
      for (const h of p.holes || []) s += C(X(h.x), Y(h.y), 5, {stroke: c(1), "stroke-width": 2.5, fill: "var(--paper)"});
      for (const d of p.drops || []) s += C(X(d.x), Y(d.y), 4.5, {fill: c(1), stroke: "var(--paper)", "stroke-width": 2});
      for (const m of p.marks || []) s += C(X(m.x), Y(m.y), m.big ? 7 : 5.5, {fill: c(2), stroke: "var(--paper)", "stroke-width": 2});
      if (p.ylab) { s += T(x0 + 7, y0 + 15, p.ylab, "s", "start"); taken.push([x0, y0, x0 + 60, y0 + 20]); }
      if (p.xlab) s += T(x1, y1 + 33, p.xlab, "s", "end");
      for (const m of p.marks || []) s += put(m.side || m.big ? [2, 3, 4, 5, 0, 1].map(i => around(X(m.x), Y(m.y), 11)[i]) : around(X(m.x), Y(m.y)), m.label);
      for (const h of p.holes || []) s += put(around(X(h.x), Y(h.y)), "hole");
      for (const d of p.drops || []) s += put([[X(d.x) + 9, Y(d.y) - 7, "start"], [X(d.x) + 9, Y(d.y) + 18, "start"]], d.label);
      for (const v of p.vlines || []) { const x = X(v.x); s += put([[x + 7, y1 - 8, "start"], [x - 7, y1 - 8, "end"], [x + 7, y0 + 16, "start"], [x - 7, y0 + 16, "end"]], v.label); }
      for (const v of p.hlines || []) { const y = Y(v.y); s += put([[x1 - 8, y - 7, "end"], [x1 - 8, y + 17, "end"], [x0 + 8, y - 7, "start"], [x0 + 8, y + 17, "start"]], v.label); }
      if (p.note) { const [m, n] = p.shade, q = p.curves[0].pts.filter(t => t && t[0] >= m && t[0] <= n), mean = q.reduce((u, t) => u + t[1] / q.length, 0); s += T((X(m) * .4 + X(n) * .6), Math.min(y1 - 14, Math.max(y0 + 24, (Y(mean * .5) + Y(0)) / 2 + 5)), p.note, "flat"); }
      const names = p.curves.filter(k => k.name && (p.curves.length > 1 || !p.xlab || p.shade));
      if (sq) { let y = y0 + 17; for (const k of names) { s += L(414, y + 2, 434, y + 2, {stroke: c(k.n), "stroke-width": 4}) + T(441, y + 7, maths(k.name), "", "start"); y += 20; } s += T(441, y + 7, "y = x", "", "start") + L(414, y + 2, 434, y + 2, {...dash, stroke: "var(--soft)"}); }
      else names.forEach((k, i) => { const m = (p.curves.length > 1 ? "● " : "") + maths(k.name), t = put([[x1 - 9, y0 + 17 + i * 20, "end"], [x0 + 9, y0 + 17 + i * 20, "start"], [(x0 + x1) / 2, y0 + 17 + i * 20, "middle"], [x1 - 9, y1 - 10 - i * 20, "end"], [x0 + 9, y1 - 10 - i * 20, "start"], [x0 + 130, y0 + 17, "start"]], m); s += p.curves.length > 1 ? t.replace("● ", `<tspan style="fill:${c(k.n)}">● </tspan>`) : t; });
      s += `<g class="probe" visibility="hidden"><line y1="${y0}" y2="${y1}" stroke="var(--ink)" stroke-width="1.2"/><circle r="6" fill="${c(1)}" stroke="var(--paper)" stroke-width="2"/><text class="tip"></text></g>`;
      later.push(svg => {                                                              // point at the curve to read it
        const pr = svg.querySelector(".probe"), pts = p.curves[0].pts.filter(Boolean);
        svg.addEventListener("pointermove", e => {
          const m = svg.getScreenCTM(); if (!m) return; const x = (e.clientX - m.e) / m.a, v = a + (x - x0) / (x1 - x0) * (b - a);
          if (x < x0 || x > x1) { pr.setAttribute("visibility", "hidden"); return; }
          const q = pts.reduce((u, t) => Math.abs(t[0] - v) < Math.abs(u[0] - v) ? t : u), y = Y(q[1]), out = y < y0 || y > y1, end = X(q[0]) > x1 - 110, t = pr.querySelector("text");
          pr.setAttribute("visibility", "visible"); const l = pr.querySelector("line"); l.setAttribute("x1", X(q[0])); l.setAttribute("x2", X(q[0])); const k = pr.querySelector("circle"); k.setAttribute("cx", X(q[0])); k.setAttribute("cy", y); k.setAttribute("visibility", out ? "hidden" : "inherit");
          t.textContent = `(${num(+q[0].toPrecision(3))}, ${num(+q[1].toPrecision(3))})`; t.setAttribute("x", X(q[0]) + (end ? -10 : 10)); t.setAttribute("y", y1 - 26); t.setAttribute("text-anchor", end ? "end" : "start");
        });
        svg.addEventListener("pointerleave", () => pr.setAttribute("visibility", "hidden"));
      });
      return [H, s];
    },
    bars(p) {
      const mx = Math.max(...p.items.map(i => i.v)), s = p.items.map((i, k) => { const y = 14 + k * 38, w = Math.max(6, 290 * i.v / mx); return T(14, y + 19, i.label, "", "start") + D(`M196 ${y}h${r1(w - 5)}a5 5 0 0 1 5 5v18a5 5 0 0 1 -5 5h${r1(5 - w)}z`, {fill: i.hi ? c(1) : mix("var(--faint)", 45)}) + T(196 + w + 10, y + 19, `${i.sub} = ${num(i.v)}`, "", "start"); }).join("");
      return [26 + p.items.length * 38, s + T(196, 16 + p.items.length * 38, p.unit, "s", "start")];
    },
    ph(p) {
      let s = ""; const X = v => 30 + v * 520 / 14;
      for (let i = 0; i < 14; i++) { const t = (6.5 - i) / 6.5; s += R(X(i) + 1, 74, 520 / 14 - 2, 38, {rx: 3, fill: `color-mix(in srgb,${c(t > 0 ? 2 : 1)} ${Math.round(12 + Math.abs(t) * 82)}%,var(--rule))`}); }
      for (let i = 0; i <= 14; i += 1) s += T(X(i), 130, i, "s");
      for (const [v, n] of [[1, "stomach"], [2.4, "lemon"], [5, "coffee"], [7, "pure water"], [10, "soap"], [13, "bleach"]]) s += T(X(v), 151, n, "s");
      const v = Math.max(0, Math.min(14, p.v)), x = X(v); s += T(30, 62, "acid", "s", "start") + T(550, 62, "base", "s", "end");
      return [164, s + D(`M${r1(x)} 72l-10 -15h20z`, {fill: "var(--ink)"}) + L(x, 72, x, 114, {"stroke-width": 3}) + T(Math.max(56, Math.min(524, x)), 46, `pH ${p.v.toFixed(2).replace(/\.?0+$/, "").replace("-", "−")}`, "b")];
    },
    profile(p) {
      const lo = Math.min(0, p.dh), hi = p.ea, Y = v => 196 - (v - lo) / (hi - lo) * 150, a = Y(0), b = Y(p.dh), t = Y(hi), top = Math.max(0, p.dh), k = Y(top + (hi - top) * .5), hump = y => `M50 ${r1(a)}H150C215 ${r1(a)} 232 ${r1(y)} 290 ${r1(y)}S368 ${r1(b)} 430 ${r1(b)}H540`;
      let s = L(38, 18, 38, 206, thin) + L(38, 206, 548, 206, thin) + T(46, 26, "energy", "s", "start") + T(548, 222, "progress of the reaction", "s", "end") + L(150, a, 470, a, {...dash, ...thin, "stroke-dasharray": "4 5"});
      if (p.cat) s += D(hump(k), {stroke: c(5), "stroke-width": 3, "stroke-dasharray": "8 6"}) + T(290, (a + k) / 2 + 10, "with catalyst");
      s += D(hump(t), {stroke: c(1), "stroke-width": 3.5}) + T(98, a - 10, "reactants") + T(492, b - 10, "products");
      const ex = 218; s += p.plain ? T(290, t - 9, "without catalyst") : G(2, L(290, a, 290, t + 12, {stroke: c(2), "stroke-width": 3}) + D(`M290 ${r1(t + 2)}l-6 11h12z`, {fill: c(2)}) + T(290, t - 9, `Ea = ${num(p.ea)} kJ`));
      if (!p.plain) s += G(4, arrow(452, a, 0, b - a, 4, 3) + T(462, (a + b) / 2 + 5, `ΔH = ${p.dh > 0 ? "+" : ""}${num(p.dh)} kJ`, "", "start"));
      return [230, s];
    },

    /* ---------- counting and chance ---------- */
    venn(p) {
      const none = p.v[1] === "0" && /^P|region/.test(p.caption) || p.v[1] === "0", gap = none ? 88 : 54, y = 110, l = W / 2 - gap, r = W / 2 + gap, k = 78, n = p.v;
      return [212, R(96, 12, 388, 188, {rx: 12, stroke: "var(--faint)", "stroke-width": 1.8, fill: "var(--paper)"}) + C(l, y, k, {fill: c(1), "fill-opacity": .24, stroke: c(1), "stroke-width": 3}) + C(r, y, k, {fill: c(2), "fill-opacity": .24, stroke: c(2), "stroke-width": 3}) +
        T(l - (none ? 0 : 36), y + 7, n[0], "b") + (none ? "" : T(W / 2, y + 7, n[1], "b")) + T(r + (none ? 0 : 36), y + 7, n[2], "b") + T(472, 188, n[3], "b", "end") + T(l - 42, 27, p.A) + T(r + 42, 27, p.B)];
    },
    dice(p) {
      const hit = new Set(p.hit.map(h => h.join())), x0 = 214, y0 = 40, k = 31; let s = "";
      const pips = {1: [[0, 0]], 2: [[-1, -1], [1, 1]], 3: [[-1, -1], [0, 0], [1, 1]], 4: [[-1, -1], [1, -1], [-1, 1], [1, 1]], 5: [[-1, -1], [1, -1], [0, 0], [-1, 1], [1, 1]], 6: [[-1, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [1, 1]]};
      const die = (x, y, n, q) => R(x - 12, y - 12, 24, 24, {rx: 5, fill: c(q)}) + pips[n].map(([u, v]) => C(x + u * 6, y + v * 6, 2.2, {fill: "#fff"})).join("");
      for (let i = 1; i < 7; i++) { s += die(x0 + (i - .5) * k, 22, i, 1) + die(x0 - 20, y0 + (i - .5) * k, i, 2); for (let j = 1; j < 7; j++) { const h = hit.has(`${i},${j}`), x = x0 + (i - 1) * k, y = y0 + (j - 1) * k; s += R(x + 1, y + 1, k - 2, k - 2, {rx: 4, fill: h ? "var(--mark)" : "var(--paper)", stroke: h ? "var(--mark-ink)" : false, "stroke-width": h ? 1.6 : false}) + `<text x="${x + k / 2}" y="${y + k / 2 + 5}" text-anchor="middle" class="${h ? "ink" : "s flat"}">${i + j}</text>`; } }
      return [236, s + T(92, 124, `${p.hit.length} / 36`, "xl") + T(92, 146, "sums that count", "s")];
    },
    letters(p) {
      const w = [...p.word], k = Math.min(52, 548 / w.length), x0 = (W - k * w.length) / 2, rep = Object.keys(p.cnt).filter(x => p.cnt[x] > 1); let s = "";
      w.forEach((ch, i) => { const j = rep.indexOf(ch); s += R(x0 + i * k + 2, 18, k - 4, 50, {rx: 7, fill: j < 0 ? "var(--paper)" : mix(j % 5 + 1, 42), stroke: j < 0 ? "var(--rule)" : c(j % 5 + 1), "stroke-width": 2}) + `<text x="${r1(x0 + (i + .5) * k)}" y="51" text-anchor="middle" class="b flat">${ch}</text>`; });
      return [rep.length ? 100 : 84, s + (rep.length ? T(W / 2, 90, rep.map(x => `${x} × ${p.cnt[x]}`).join(",  ") + ": swapping equal letters changes nothing", "s") : "")];
    },
    slots(p) {
      const n = p.cells.length, k = Math.min(78, 540 / n), x0 = (W - k * n) / 2;
      return [112, p.cells.map((q, i) => R(x0 + i * k + 4, 16, k - 8, 58, {rx: 8, fill: q.ch ? mix(1, 34) : "var(--paper)", stroke: q.ch ? c(1) : "var(--faint)", "stroke-width": 2}) + `<text x="${r1(x0 + (i + .5) * k)}" y="54" text-anchor="middle" class="b flat">${q.ch || q.n}</text>` + T(x0 + (i + .5) * k, 94, q.ch ? "fixed" : k < 60 ? "" : q.n === 1 ? "choice" : "choices", "s")).join("")];
    },
    choose(p) {
      const g = p.groups, w = 540 / g.length; let H = 0;
      const s = g.map((q, j) => { const per = Math.min(q.n, g.length > 1 ? 6 : 12), rows = Math.ceil(q.n / per), k = 38, cx = 20 + w * (j + .5), x0 = cx - per * k / 2; H = Math.max(H, 48 + rows * k); let t = T(cx, 24, `${q.k} of ${q.n}${q.label ? " " + q.label : ""}`); for (let i = 0; i < q.n; i++) t += C(x0 + (i % per + .5) * k, 54 + Math.floor(i / per) * k, 14, i < q.k ? {fill: c(j + 1)} : {fill: "var(--paper)", stroke: c(j + 1), "stroke-width": 2}); return t; }).join("") + (g.length > 1 ? T(W / 2, 64, "×", "xl") : "");
      return [H, s];
    },
    pascal(p) {
      const n = p.n, big = n > 7, rows = big ? [p.row] : Array.from({length: n + 1}, (_, r) => { let v = [1]; for (let i = 1; i <= r; i++) v.push(v[i - 1] * (r - i + 1) / i); return v; }), k = big ? Math.min(50, 560 / (n + 1)) : 54, h = 27, hi = new Set(p.hi);
      let s = ""; rows.forEach((row, r) => row.forEach((v, i) => { const last = r === rows.length - 1, x = W / 2 + (i - (row.length - 1) / 2) * k, y = 20 + r * h, on = last && hi.has(i); if (last) s += R(x - k / 2 + 2, y - 14, k - 4, 27, {rx: 6, fill: on ? "var(--mark)" : mix(1, 24)}); s += `<text x="${r1(x)}" y="${y + 5}" text-anchor="middle" class="${on ? "ink" : last ? "flat" : "s flat"}"${big && String(v).length > 4 ? ' style="font-size:11px"' : ""}>${v}</text>`; if (last) s += T(x, y + 30, `r = ${i}`.slice(big && k < 40 ? 4 : 0), "s"); }));
      return [rows.length * h + 34, s];
    },

    /* ---------- physics ---------- */
    charges(p) {
      const z = p.null, lo = Math.min(0, z ?? 0), hi = Math.max(p.dist, z ?? 0), k = 350 / (hi - lo), X = v => W / 2 + (v - (lo + hi) / 2) * k, y = z === undefined ? 62 : 86; let s = L(44, y, 536, y, thin);
      p.q.forEach((q, i) => { const x = X(i * p.dist), out = (i ? 1 : -1) * (p.force === "repel" ? 1 : -1); if (z === undefined && !p.mid) s += arrow(x + out * 26, y, out * 46, 0, 4) + T(x + out * 52, y - 14, "F"); s += G(q.n, C(x, y, 26, {fill: c(q.n)}) + L(x - 11, y, x + 11, y, {stroke: "#fff", "stroke-width": 4.5}) + (q.v > 0 ? L(x, y - 11, x, y + 11, {stroke: "#fff", "stroke-width": 4.5}) : "") + T(x, y + 47, `q${"₁₂"[i]} = ${q.label}`)); });
      s += span(X(0), X(p.dist), y + 68, "").replace(/<text.*?<\/text>/, "") + T((X(0) + X(p.dist)) / 2, y + 73, p.d);
      const e = (x, from, q, n, dy) => { const d = Math.sign(x - X(from)) * Math.sign(q); return arrow(x + d * 9, y + dy, d * 38, 0, n); };
      if (z !== undefined) { const x = X(z); s += e(x, 0, p.q[0].v, 1, 0) + e(x, p.dist, p.q[1].v, 2, 0) + C(x, y, 9, {fill: "var(--mark)", stroke: "var(--ink)", "stroke-width": 2.5}) + T(x, y - 48, "E = 0", "b") + T(x, y - 26, p.nulltext); }
      if (p.mid) { const x = W / 2, same = p.q[0].v * p.q[1].v < 0; s += e(x, 0, p.q[0].v, 1, same ? -9 : 0) + e(x, p.dist, p.q[1].v, 2, same ? 9 : 0) + C(x, y, 7, {fill: "var(--mark)", stroke: "var(--ink)", "stroke-width": 2}); }
      return [y + 88, s];
    },
    rule(p) {
      const low = p.v.some(v => v.d[2] < 0 && p.compass), o = [290, low ? 96 : 128], k = 84, P = p.compass ? ([x, y, z]) => [x * k + y * k * .52, -z * k - y * k * .46] : ([x, y, z]) => [x * k - z * k * .56, -y * k + z * k * .46]; let s = "";
      if (p.compass) { const q = (x, y) => { const [a, b] = P([x, y, 0]); return `${r1(o[0] + a)} ${r1(o[1] + b)}`; }; s += D(`M${q(-1.25, -1.1)}L${q(1.25, -1.1)}L${q(1.25, 1.1)}L${q(-1.25, 1.1)}z`, {fill: "var(--paper)", stroke: "var(--rule)", "stroke-width": 1.5}); for (const [n, d] of [["N", [0, 1.32, 0]], ["S", [0, -1.4, 0]], ["E", [1.45, 0, 0]], ["W", [-1.45, 0, 0]]]) { if (p.v.some(v => !v.d[2] && v.d[0] * d[0] + v.d[1] * d[1] > 1)) continue; const [a, b] = P(d); s += T(o[0] + a, o[1] + b + 5, n, "s"); } }
      else s += R(150, 12, 280, 200, {rx: 8, fill: "var(--paper)", stroke: "var(--rule)", "stroke-width": 1.5}) + T(420, 203, "the page", "s", "end");
      for (const v of [...p.v].sort((a, b) => P(a.d)[1] - P(b.d)[1])) { const [a, b] = P(v.d), l = Math.hypot(a, b), side = Math.abs(a) > 30; s += G(v.n, arrow(...o, a, b, v.n, 6) + T(o[0] + a + (side ? Math.sign(a) * 12 : 0), o[1] + b + (side ? 5 : b < 0 ? -11 : 22), `${v.name}: ${v.say}`, "", side ? (a > 0 ? "start" : "end") : "middle")); }
      return [low ? 214 : p.compass ? 196 : 226, s + C(...o, 5, {fill: "var(--ink)"})];
    },
    circuit(p) {
      const n = p.parts.length, gap = (x, y, w, h) => R(x - w / 2, y - h / 2, w, h, {rx: 0, fill: "var(--tint)"}), wire = d => D(d, {stroke: "var(--ink)", "stroke-width": 2.4});
      const zig = (x, y, q, turn) => `<g transform="translate(${r1(x)} ${r1(y)})${turn ? " rotate(90)" : ""}">` + (p.kind === "C" ? R(-7, -20, 14, 40, {rx: 0, fill: "var(--tint)"}) + L(-7, -18, -7, 18, {stroke: c(q), "stroke-width": 5}) + L(7, -18, 7, 18, {stroke: c(q), "stroke-width": 5}) : R(-32, -12, 64, 24, {rx: 0, fill: "var(--tint)"}) + D("M-32 0l5.33 -10l10.67 20l10.67 -20l10.67 20l10.67 -20l10.67 20l5.33 -10", {stroke: c(q), "stroke-width": 4, "stroke-linejoin": "round"})) + "</g>";
      const cell = (x, y, turn) => `<g transform="translate(${x} ${y})${turn ? " rotate(90)" : ""}">` + R(-6, -18, 12, 36, {rx: 0, fill: "var(--tint)"}) + L(-6, -17, -6, 17, {"stroke-width": 2.6}) + L(6, -9, 6, 9, {"stroke-width": 6, "stroke-linecap": "butt"}) + "</g>", ends = (x, y, turn) => (turn ? gap(x, y, 6, 30) : gap(x, y, 30, 6)) + (turn ? C(x, y - 15, 4, {fill: "var(--ink)"}) + C(x, y + 15, 4, {fill: "var(--ink)"}) : C(x - 15, y, 4, {fill: "var(--ink)"}) + C(x + 15, y, 4, {fill: "var(--ink)"}));
      if (p.mode === "cell") return [196, wire("M110 52H470V142H110z") + G(1, zig(290, 52, 1) + T(290, 28, p.parts[0].label)) + R(196, 112, 188, 60, {rx: 9, stroke: "var(--faint)", "stroke-width": 1.6, "stroke-dasharray": "5 5"}) + cell(236, 142) + T(236, 188, p.source) + G(2, zig(326, 142, 2) + T(326, 188, p.r)) + arrow(420, 52, 26, 0, 3) + T(436, 38, "I")];
      if (p.mode === "series") { const w = 440 / n; return [176, wire("M70 56H510V136H70z") + p.parts.map((q, i) => { const x = 70 + w * (i + .5); return G(q.n, zig(x, 56, q.n) + T(x, 26, q.label) + (q.flow ? T(x, 92, q.flow, "s") : "")); }).join("") + (p.source ? cell(290, 136) + T(290, 170, p.source) : ends(290, 136))]; }
      const x0 = 84, st = [0, 0, 190, 142, 112][n], X = i => x0 + st * (i + .72); return [186, wire(`M${x0} 26H${X(n - 1)}V158H${x0}z` + p.parts.slice(0, -1).map((_, i) => `M${X(i)} 26V158`).join("")) + p.parts.map((q, i) => G(q.n, zig(X(i), 92, q.n, true) + T(X(i) + (p.kind === "C" ? 27 : 18), q.flow ? 88 : 97, q.label, "", "start") + (q.flow ? T(X(i) + (p.kind === "C" ? 27 : 18), 107, q.flow, "s", "start") : ""))).join("") + (p.source ? cell(x0, 92, true) + T(x0 - 24, 97, p.source, "", "end") : ends(x0, 92, true))];
    },
    network(p) {
      const cap = p.kind === "C", lw = 104, lh = (cap ? 62 : 46) + (p.source ? 18 : 0), wire = d => D(d, {stroke: "var(--ink)", "stroke-width": 2.4}), dot = (x, y) => C(x, y, 4, {fill: "var(--ink)"});
      const size = t => { if (!t.c) return [lw, lh]; const a = t.c.map(size); return t.k === "s" ? [a.reduce((s, q) => s + q[0], 0), Math.max(...a.map(q => q[1]))] : [Math.max(...a.map(q => q[0])) + 40, a.reduce((s, q) => s + q[1], 0)]; };
      const part = (t, x, y) => G(t.n, `<g transform="translate(${r1(x)} ${r1(y)})">` + (cap ? R(-7, -18, 14, 36, {rx: 0, fill: "var(--tint)"}) + L(-7, -16, -7, 16, {stroke: c(t.n), "stroke-width": 5}) + L(7, -16, 7, 16, {stroke: c(t.n), "stroke-width": 5}) : R(-28, -12, 56, 24, {rx: 0, fill: "var(--tint)"}) + D("M-28 0l4.67 -9l9.33 18l9.33 -18l9.33 18l9.33 -18l9.33 18l4.67 -9", {stroke: c(t.n), "stroke-width": 4, "stroke-linejoin": "round"})) + "</g>" + T(x, y - (cap ? 23 : 16), t.label) + (t.flow ? T(x, y + (cap ? 34 : 27), t.flow, "s") : ""));
      const put = (t, x, y, w) => {
        if (!t.c) return part(t, x + w / 2, y);
        const a = t.c.map(size); if (t.k === "s") { const more = (w - size(t)[0]) / t.c.length; let at = x; return t.c.map((q, i) => { const u = a[i][0] + more, s = put(q, at, y, u); at += u; return s; }).join(""); }
        const H = size(t)[1], ys = []; let at = y - H / 2; for (const q of a) { ys.push(at + q[1] / 2); at += q[1]; }
        const l = x + 12, r = x + w - 12, lo = Math.min(y, ...ys), hi = Math.max(y, ...ys); return R(l, ys[0], r - l, ys.at(-1) - ys[0], {rx: 0, fill: "var(--tint)"}) + wire(`M${r1(l)} ${r1(lo)}V${r1(hi)}M${r1(r)} ${r1(lo)}V${r1(hi)}` + ys.map(v => `M${r1(l)} ${r1(v)}H${r1(r)}`).join("")) + dot(l, y) + dot(r, y) + t.c.map((q, i) => put(q, l, ys[i], r - l)).join("");
      };
      const [w0, h0] = size(p.tree), w = Math.min(540, w0 * 1.15 + 30), x = (W - w) / 2, y = 6 + h0 / 2, y1 = h0 + (p.source ? 26 : 0); let s = p.source ? wire(`M${r1(x)} ${r1(y)}H${r1(x + w)}V${y1}H${r1(x)}z`) : wire(`M${r1(x)} ${r1(y)}H${r1(x + w)}`) + dot(x, y) + dot(x + w, y);
      s += put(p.tree, x + 8, y, w - 16); if (p.source) s += `<g transform="translate(290 ${y1})">` + R(-6, -18, 12, 36, {rx: 0, fill: "var(--tint)"}) + L(-6, -17, -6, 17, {"stroke-width": 2.6}) + L(6, -9, 6, 9, {"stroke-width": 6, "stroke-linecap": "butt"}) + "</g>" + T(306, y1 - 8, p.source, "", "start");
      return [y1 + (p.source ? 24 : 10), s];
    },
    orbit(p) {
      const x = 290, y = 114; let s = "";
      const world = (x, y, r) => C(x, y, r, {fill: c(4)});
      if (p.ellipse) { const a = 190, b = 92, f = Math.sqrt(a * a - b * b), sx = x + f; return [232, `<ellipse cx="${x}" cy="${y}" rx="${a}" ry="${b}" stroke="var(--faint)" stroke-width="2" stroke-dasharray="6 6"/>` + C(sx, y, 13, {fill: "var(--mark)", stroke: "var(--ink)", "stroke-width": 2}) + G(3, arrow(x + a, y, 0, -78, 3, 5) + arrow(x - a, y, 0, 30, 3, 5) + T(x + a + 12, y - 62, "v large", "", "start") + T(x - a + 12, y + 26, "v small", "", "start")) + C(x + a, y, 9, {fill: c(1)}) + C(x - a, y, 9, {fill: c(1)}) + T(x + a + 14, y + 16, "nearest", "s", "start") + T(x - a - 14, y - 12, "farthest", "s", "end")]; }
      const mx = Math.max(...p.rings.map(r => r.r)), k = 100 / mx, core = p.h ? k : p.generic ? 28 : Math.min(16, k * .8); s += p.rings.map(r => C(x, y, r.r * k, {stroke: "var(--faint)", "stroke-width": 2, "stroke-dasharray": "6 6"})).join("") + world(x, y, core);
      p.rings.forEach((r, i) => { const t = (p.h ? -32 : p.generic ? -14 : [-38, 205, 60][i]) * Math.PI / 180, R0 = r.r * k, sx = x + R0 * Math.cos(t), sy = y + R0 * Math.sin(t), ux = Math.cos(t), uy = Math.sin(t);
        if (p.generic) s += G(1, L(x, y, sx, sy, {stroke: c(1), "stroke-width": 2.4, "stroke-dasharray": "4 5"}) + T(x + ux * 42, y + uy * 42 + 18, "r")) + G(2, arrow(sx, sy, -ux * 48, -uy * 48, 2, 5) + T(sx - ux * 40, sy - uy * 40 - 10, "F")) + G(3, arrow(sx, sy, uy * 62, -ux * 62, 3, 5) + T(sx + uy * 62 + 12, sy - ux * 62 + 8, "v", "", "start"));
        else if (p.h) s += L(x, y, sx, sy, {stroke: "var(--paper)", "stroke-width": 2, "stroke-dasharray": "4 5"}) + L(x + ux * core, y + uy * core, sx, sy, {stroke: c(1), "stroke-width": 4}) + T(sx + 14, sy + 2, r.label, "", "start") + T(x - 8, y + 22, "R", "flat");
        else s += G(r.n, L(x, y, sx, sy, {stroke: c(r.n), "stroke-width": 2.6}) + T(sx + Math.sign(ux) * 16, sy + 4, r.label, "", ux > 0 ? "start" : "end"));
        s += C(sx, sy, 8, {fill: c(p.h ? 1 : p.generic ? 1 : r.n), stroke: "var(--paper)", "stroke-width": 2}); });
      return [228, s];
    },
    incline(p) {
      const th = p.angle * Math.PI / 180, tn = Math.tan(th), b = Math.min(340, 158 / tn), x0 = W / 2 - b * .52, y0 = 214, co = Math.cos(th), si = Math.sin(th), mx = x0 + b * .56, my = y0 - b * .56 * tn, q = 46, bx = mx - si * q / 2, by = my - co * q / 2, F = Object.fromEntries(p.forces.map(f => [f.k, f])), w = 82, low = p.angle < 13 || p.angle >= 40, ar = p.angle < 40 ? 46 : p.angle < 55 ? 30 : 24;      // very flat or steep: the angle is written under the ground line
      let s = D(`M${r1(x0)} ${y0}H${r1(x0 + b)}V${r1(y0 - b * tn)}z`, {fill: mix("var(--ink)", 16)}) + L(x0 - 40, y0, x0 + b + 40, y0) + D(`M${r1(x0 + ar)} ${y0}A${ar} ${ar} 0 0 0 ${r1(x0 + ar * co)} ${r1(y0 - ar * si)}`, {stroke: "var(--ink)", "stroke-width": 1.8}) + (low ? T(x0 + (p.angle < 13 ? 58 : 12), y0 + 17, `${num(p.angle)}°`) : T(x0 + 62 * Math.cos(th / 2) + 8, y0 - 62 * Math.sin(th / 2) + 6, `${num(p.angle)}°`));
      s += `<rect x="${-q / 2}" y="${-q / 2}" width="${q}" height="${q}" rx="4" fill="${"var(--paper)"}" stroke="var(--ink)" stroke-width="2.4" transform="translate(${r1(bx)} ${r1(by)}) rotate(${-p.angle})"/>`;
      if (F.along) { const l = Math.max(26, w * si), e = q / 2; s += G(4, arrow(bx - co * e, by + si * e, -co * l, si * l, 4) + T(bx - co * (e + l + 9) - 4, Math.min(by + si * (e + l + 9) + 2, y0 - 8), F.along.label, "", "end")); }
      if (F.f) { const d = F.f.up ? 1 : -1, l = 54, sx = mx + d * co * q / 2, sy = my - d * si * q / 2; s += G(3, arrow(sx, sy, d * co * l, -d * si * l, 3, 5) + T(sx + d * co * (l + 8) + d * 4, sy - d * si * (l + 8) + (F.f.up ? 2 : 16), F.f.label, "", d > 0 ? "start" : "end")); }
      s += G(2, arrow(bx, by, 0, w, 2) + T(bx + 11, Math.abs(by + w - 9 - y0) < 15 ? y0 - 8 : by + w - 4, F.W.label, "", "start")) + G(1, arrow(bx, by, -si * w * co, -co * w * co, 1) + T(bx - si * w * co - 11, by - co * w * co + 6, F.N.label, "", "end"));
      return [Math.max(low ? 238 : 232, by + w + 16), s + C(bx, by, 4, {fill: "var(--ink)"})];
    },
    flat(p) {
      const F = Object.fromEntries(p.forces.map(f => [f.k, f])), mx = Math.max(...p.forces.map(f => f.v)), len = v => 26 + 58 * v / mx, x = 290, y = 118, a = (F.P?.ang || 0) * Math.PI / 180; let s = L(90, y + 27, 490, y + 27, {"stroke-width": 2.6});
      if (!p.smooth) for (let i = 0; i < 26; i++) s += L(96 + i * 15.5, y + 28, 88 + i * 15.5, y + 37, thin);
      s += R(x - 38, y - 26, 76, 52, {rx: 5, fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2.4});
      if (F.f) s += G(3, arrow(x - 38, y + 20, -len(F.f.v), 0, 3, 5) + T(x - 46 - len(F.f.v), y + 12, F.f.label, "", "end"));
      if (F.P) { const l = len(F.P.v) + 24, sx = x + 38, sy = y - (a > 0 ? 12 : 0); s += (a ? L(sx, sy, sx + 70, sy, {...dash, stroke: "var(--faint)"}) : "") + G(4, arrow(sx, sy, Math.cos(a) * l, -Math.sin(a) * l, 4, 5) + T(sx + Math.cos(a) * l + 10, sy - Math.sin(a) * l + 5, F.P.label, "", "start")) + (a ? T(sx + 80, sy + (a > 0 === Math.abs(a) > .4 ? -4 : 16), `${num(Math.abs(F.P.ang))}°`, "s", "start") : ""); }
      s += G(2, arrow(x, y, 0, len(F.W.v), 2) + T(x + 12, y + len(F.W.v) + 2, F.W.label, "", "start")) + (F.N ? G(1, arrow(x, y, 0, -len(F.N.v), 1) + T(x + (a > .7 ? -12 : 12), y - len(F.N.v) + 12, F.N.label, "", a > .7 ? "end" : "start")) : G(1, T(x - 50, y - 16, "N = 0", "", "end")) + G(3, T(x - 50, y + 8, "f = 0", "", "end")));
      return [226, s + C(x, y, 4, {fill: "var(--ink)"})];
    },
    vectors(p) {
      let [u, v] = p.v.map(q => q.d.slice(0, 2)); const an = parseFloat(p.angle.replace("−", "-")) * Math.PI / 180;
      if (p.three) { const [l, m] = p.v.map(q => Math.hypot(...q.d)); u = [l, 0]; v = [m * Math.cos(an), m * Math.sin(an)]; }
      const xs = [0, u[0], v[0]], ys = [0, u[1], v[1]], x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), k = Math.min(340 / (x1 - x0 || 1), 150 / (y1 - y0 || 1), 90), ox = W / 2 - (x0 + x1) / 2 * k, oy = 108 + (y0 + y1) / 2 * k;
      let s = p.three ? "" : L(60, oy, 520, oy, thin) + L(ox, 12, ox, 204, thin) + T(516, oy - 7, "x", "s") + T(ox + 9, 22, "y", "s", "start");
      const A = Math.atan2(u[1], u[0]), B = Math.atan2(v[1], v[0]); let d = B - A; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; const q = Math.abs(d) < .35 ? 0 : 34, pt = t => `${r1(ox + q * Math.cos(t))} ${r1(oy - q * Math.sin(t))}`; s += D(`M${pt(A)}A${q} ${q} 0 0 ${d > 0 ? 0 : 1} ${pt(A + d)}`, {stroke: "var(--ink)", "stroke-width": 2}) + (q ? T(ox + 58 * Math.cos(A + d / 2), oy - 58 * Math.sin(A + d / 2) + 5, p.angle) : "");                      // a very small angle is named in the caption only
      [u, v].forEach((z, i) => {
        const e = [ox + z[0] * k, oy - z[1] * k], name = p.v[i].name + (p.three ? "" : ` (${p.v[i].d.slice(0, 2).map(num).join(", ")})`), t = i ? A + d : A, o = (i ? -d : d) > 0 || !d && !i ? 1 : -1, nx = o * Math.sin(t), ny = o * Math.cos(t);
        s += G(i + 1, arrow(ox, oy, z[0] * k, -z[1] * k, i + 1, 5) + (Math.abs(d) < .6 ? T(e[0] + nx * (12 + name.length * 3.7 * Math.abs(nx)), e[1] + ny * 16 + 5, name)      // two arrows close together: each name on its outer side
          : T(e[0] + (z[0] >= 0 ? 12 : -12), e[1] + (z[1] >= 0 ? -4 : 14), name, "", z[0] >= 0 ? "start" : "end")));
      });
      return [216, s + C(ox, oy, 4.5, {fill: "var(--ink)"})];
    },

    /* ---------- chemistry and biology ---------- */
    balance(p) {
      const box = (x, g, n) => { const per = 4, k = 28; let t = D(`M${x} 30V150H${x + 132}V30`, {stroke: "var(--ink)", "stroke-width": 2.6}) + R(x + 3, 38, 126, 9, {rx: 2, fill: "var(--ink)"}) + L(x + 66, 16, x + 66, 38, {"stroke-width": 5}); for (let i = 0; i < g.n; i++) t += C(x + 24 + i % per * k, 134 - Math.floor(i / per) * k, 10, {fill: c(n)}); return t + T(x + 66, 172, `${g.n} mol of gas`) + T(x + 66, 191, g.label, "s"); };
      return [200, box(98, p.left, 1) + box(350, p.right, 2) + arrow(258, 84, 62, 0, "var(--ink)", 3) + arrow(320, 104, -62, 0, "var(--ink)", 3)];
    },
    punnett(p) {
      const n = p.top.length, k = n > 2 ? 47 : 66, x0 = n > 2 ? 86 : 128, y0 = 34; let s = "";
      p.top.forEach((g, i) => s += T(x0 + (i + .5) * k, 24, g)); p.side.forEach((g, i) => s += T(x0 - 12, y0 + (i + .5) * k + 5, g, "", "end"));
      p.cells.forEach((row, j) => row.forEach((g, i) => s += R(x0 + i * k + 1.5, y0 + j * k + 1.5, k - 3, k - 3, {rx: 6, fill: mix(p.cls[j][i], 40)}) + `<text x="${r1(x0 + (i + .5) * k)}" y="${r1(y0 + (j + .5) * k + 6)}" text-anchor="middle" class="${n > 2 ? "" : "b "}flat">${esc(g)}</text>`));
      const lx = x0 + n * k + 34, ly = y0 + n * k / 2 - p.legend.length * 15 + 15; p.legend.forEach(([name, cnt, q], i) => s += R(lx, ly + i * 30 - 13, 18, 18, {rx: 5, fill: mix(q, 40), stroke: c(q), "stroke-width": 2}) + T(lx + 28, ly + i * 30 + 2, `${name}: ${cnt} of ${n * n}`, "", "start"));
      return [y0 + n * k + 10, s];
    },
    dna(p) {
      const n = Math.max(...p.rows.filter(r => !r.aa).map(r => r.seq.length)), k = Math.min(32, 452 / n), x0 = 118 + (452 - k * n) / 2, hue = {A: 1, T: 2, U: 2, G: 4, C: 3}; let s = "";
      p.rows.forEach((r, j) => { const y = 16 + j * 56; s += T(106, y + 21, r.name, "", "end"); r.seq.forEach((b, i) => { if (r.aa) s += R(x0 + i * 3 * k + 2, y, 3 * k - 4, 32, {rx: 16, fill: mix(5, 38)}) + `<text x="${r1(x0 + (i * 3 + 1.5) * k)}" y="${y + 21}" text-anchor="middle" class="flat">${b}</text>`; else s += (j && !p.rows[j - 1].aa ? L(x0 + (i + .5) * k, y - 24, x0 + (i + .5) * k, y, {stroke: "var(--faint)", "stroke-width": 2}) : "") + R(x0 + i * k + 1, y, k - 2, 32, {rx: 5, fill: mix(hue[b], 46)}) + `<text x="${r1(x0 + (i + .5) * k)}" y="${y + 21}" text-anchor="middle" class="flat">${b}</text>`; }); });
      return [p.rows.length * 56 + 2, s];
    },
    soiltri(p) {
      const X = (sa, cl) => 48 + 2.72 * (100 - sa - cl / 2), Y = cl => 244 - 2.34 * cl, at = q => q.map(([a, b], i) => `${i ? "L" : "M"}${r1(X(a, b))} ${r1(Y(b))}`).join("") + "z", col = {clay: 2, silt: 1, sand: 4}; let s = "";
      for (const [n, q] of p.area) s += D(at(q), {fill: n === p.cls ? "var(--mark)" : "var(--paper)", stroke: "var(--faint)", "stroke-width": 1.3, "stroke-linejoin": "round"});
      s += D(at([[0, 100], [100, 0], [0, 0]]), {stroke: "var(--ink)", "stroke-width": 2.2, "stroke-linejoin": "round"});
      for (const v of [20, 40, 60, 80]) s += T(X(100 - v, v) - 6, Y(v) + 4, v, "s", "end") + T(X(0, 100 - v) + 6, Y(100 - v) + 4, v, "s", "start") + T(X(v, 0), 258, v, "s");
      if (p.at) { const [a, , b] = p.at, x = X(a, b), y = Y(b), l = (u, v, n) => L(x, y, X(u, v), Y(v), {stroke: c(n), "stroke-width": 2.6, "stroke-dasharray": "6 4"}); s += l(100 - b, b, 2) + l(0, a + b, 1) + l(a, 0, 4) + C(x, y, 6, {fill: "var(--ink)", stroke: "var(--paper)", "stroke-width": 2}); }
      for (const [n, , [a, b]] of p.area) { if (p.at && n === p.cls) continue; const w = n.split(" "), on = n === p.cls, l = w.length > 2 ? [w[0] + " " + w[1], w[2]] : /^(silt|clay|sandy) loam|loamy/.test(n) ? [n] : w, x = X(a, b), y = Y(b); s += l.map((k, i) => `<text x="${r1(x)}" y="${r1(y + 3.5 + (i - (l.length - 1) / 2) * 10)}" text-anchor="middle"${n === "loamy sand" ? ` transform="rotate(31 ${r1(x)} ${r1(y)})"` : ""} style="font-size:${n === "loamy sand" ? 8.6 : 9.5}px;stroke-width:2.6px;stroke:var(${on ? "--mark" : "--paper"});fill:var(${on ? "--mark-ink" : "--soft"})">${k}</text>`).join(""); }
      return [264, s + T(X(60, 40) - 34, Y(52), "clay %", "", "end") + T(X(0, 48) + 32, Y(52), "silt %", "", "start") + T(300, 258, "sand %", "", "start") + T(362, 150, p.cls, "b", "start") + p.rows.map(([n, v], i) => R(364, 166 + i * 24, 13, 13, {rx: 3, fill: c(col[n])}) + T(386, 177 + i * 24, `${n}: ${v}`, "", "start")).join("")];
    },
    idea(p) { return IDEA[p.id](); },
  };

  /* ---------- fixed drawings of an idea ---------- */
  const pc = (x, y, n = 1) => R(x - 20, y - 15, 40, 27, {rx: 5, fill: c(n)}) + R(x - 15, y - 10, 30, 17, {rx: 2, fill: "var(--paper)"}) + L(x - 9, y + 17, x + 9, y + 17, {"stroke-width": 3.4, stroke: c(n)}), cable = d => D(d, {stroke: "var(--ink)", "stroke-width": 2.6});
  const ln = (x, y, a, cls = "", an = "middle", h = 16) => a.map((t, i) => T(x, y + i * h, t, cls, an)).join("");
  const box = (x, y, w, h, n, a, cls = "") => R(x, y, w, h, {rx: 8, fill: mix(n, 30), stroke: c(n), "stroke-width": 2}) + ln(x + w / 2, y + h / 2 + 5 - (a.length - 1) * 8, a, cls + " flat");
  const path = (q, n, w = 4, o = {}) => D("M" + q.map(p => `${r1(p[0])} ${r1(p[1])}`).join("L"), {stroke: c(n), "stroke-width": w, "stroke-linecap": "round", "stroke-linejoin": "round", ...o});
  const fn = (f, a, b, k = 60) => Array.from({length: k + 1}, (_, i) => f(a + (b - a) * i / k));
  const axes = (x0, y0, x1, y1, xl, yl) => L(x0, y0, x0, y1, thin) + L(x0, y1, x1, y1, thin) + (xl ? T(x1, y1 + 17, xl, "s", "end") : "") + (yl ? T(x0 + 7, y0 + 9, yl, "s", "start") : "");
  const ion = (x, y, s, n, r = 13) => C(x, y, r, {fill: c(n)}) + `<text x="${x}" y="${y + 5}" text-anchor="middle" class="light">${s}</text>`;
  const IDEA = {
    soil() {
      const h = [["O", 20, "#33261a", "leaf litter and humus"], ["A", 40, "#5d4028", "topsoil: minerals mixed with humus"], ["E", 28, "#c8ad88", "washed out and pale"], ["B", 46, "#a65f34", "subsoil: clay and minerals collect here"], ["C", 40, "#cfa874", "broken pieces of the parent rock"], ["R", 32, "#8b929f", "solid bedrock"]]; let y = 22, s = "", x = 44, w = 168;
      for (const [n, k, f, t] of h) { s += R(x, y, w, k, {rx: 0, fill: f}); if (n === "C") for (const [a, b, r] of [[22, 14, 8], [52, 26, 10], [86, 13, 7], [116, 27, 9], [146, 14, 8]]) s += D(`M${x + a - r} ${y + b}l${r * .7} ${-r * .8}l${r} ${r * .2}l${r * .4} ${r * .8}l${-r} ${r * .5}z`, {fill: "#8b929f"}); if (n === "R") s += D(`M${x + 30} ${y}l10 14l-6 18M${x + 104} ${y}l-8 12l12 20`, {stroke: "#666d7a", "stroke-width": 2}); s += T(x + w + 18, y + k / 2 + 5, n, "b", "start") + T(x + w + 44, y + k / 2 + 5, t, "", "start"); y += k; }
      for (let i = 0; i < 12; i++) s += D(`M${x + 8 + i * 14} 22q-1 -8 -5 -13M${x + 8 + i * 14} 22q1 -7 5 -11`, {stroke: "#1f8f58", "stroke-width": 2.4, "stroke-linecap": "round"});
      return [240, s + D(`M${x + 50} 22q3 22 -6 38M${x + 50} 30q6 12 14 20M${x + 120} 22q-3 20 5 34M${x + 120} 32q-8 10 -12 22`, {stroke: "#e9dcc3", "stroke-width": 2, "stroke-linecap": "round"})];
    },
    aquifer() {
      const land = "M20 66C90 34 170 30 250 52S372 60 408 96Q470 140 536 96L560 88", s = D(land + "V196H20z", {fill: "#d9b98a"}) + D("M20 118C120 96 220 98 300 106S390 104 414 101Q470 138 530 101L560 99V196H20z", {fill: "#8fb1ee"}) + D("M20 118C120 96 220 98 300 106S390 104 414 101M530 101L560 99", {stroke: "#2747e6", "stroke-width": 3, "stroke-dasharray": "8 5"}) + D("M414 101Q470 138 530 101z", {fill: "#2747e6"}) + R(20, 176, 540, 26, {rx: 0, fill: "#737b8a"}) + D(land, {stroke: "#1f8f58", "stroke-width": 5, "stroke-linecap": "round"});
      return [216, s + R(252, 40, 14, 110, {rx: 0, fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2}) + R(254, 104, 10, 44, {rx: 0, fill: c(1)}) + arrow(112, 8, 0, 26, 1, 3) + arrow(150, 4, 0, 24, 1, 3) + T(170, 20, "rain soaks in", "s", "start") + T(274, 40, "well", "s", "start") + `<text x="40" y="92" class="dark">pores hold air and water</text><text x="40" y="150" class="dark">every pore full: aquifer</text><text x="150" y="113" class="dark">water table</text><text x="290" y="194" text-anchor="middle" class="light">layer that lets no water through</text>` + T(472, 92, "lake", "s")];
    },
    meander() {
      const d = "M20 150C120 150 130 48 235 48S345 160 440 160S520 100 566 96";
      return [214, D(d, {stroke: "#d9b98a", "stroke-width": 74, "stroke-opacity": .5}) + D(d, {stroke: c(1), "stroke-width": 40}) + D("M188 82Q236 54 284 90Q236 106 188 82z", {fill: "#e8c98f", stroke: "#b48a45", "stroke-width": 1.6}) + D("M176 34Q236 10 300 38", {stroke: c(2), "stroke-width": 6, "stroke-linecap": "round"}) + D("M392 181Q440 200 490 172", {stroke: c(2), "stroke-width": 6, "stroke-linecap": "round"}) + D("M404 142Q440 126 474 142Q440 154 404 142z", {fill: "#e8c98f", stroke: "#b48a45", "stroke-width": 1.6}) +
        T(306, 28, "cut bank: fast water, erosion", "", "start") + T(236, 128, "point bar: slow water, sand drops") + T(440, 116, "point bar") + T(300, 204, "cut bank", "", "end") + arrow(312, 200, 74, -6, "var(--faint)", 1.6) + `<g transform="translate(74 143) rotate(-14)">${arrow(-20, 0, 44, 0, "#fff", 3.5)}</g>`];
    },
    dune() {
      return [204, D("M30 168H140C230 158 300 88 352 74L424 168H550V186H30z", {fill: "#e8c98f"}) + D("M140 168C230 158 300 88 352 74L424 168", {stroke: "#b48a45", "stroke-width": 3}) + [0, 1, 2].map(i => arrow(48, 48 + i * 28, 74, 0, 1, 4)).join("") + T(48, 32, "wind", "", "start") + [[230, 122], [262, 102], [296, 82]].map(([x, y]) => C(x, y, 3, {fill: "#b48a45"}) + D(`M${x} ${y}q10 -16 22 -10`, {stroke: "#b48a45", "stroke-width": 1.8})).join("") + D("M362 78l46 62", {stroke: c(2), "stroke-width": 3}) + D("M412 145l-13 -4l9 -7z", {fill: c(2)}) + `<text x="312" y="156" text-anchor="middle" class="dark">gentle windward side</text>` + T(418, 104, "steep slip face, about 34°", "", "start") + arrow(440, 144, 70, 0, "var(--ink)", 3) + T(475, 134, "dune moves", "s")];
    },
    bus() { return [150, cable("M60 76H520") + [110, 230, 350, 470].map((x, i) => cable(`M${x} 76V${i % 2 ? 112 : 42}`) + pc(x, i % 2 ? 122 : 30)).join("") + R(52, 66, 10, 20, {fill: "var(--ink)"}) + R(518, 66, 10, 20, {fill: "var(--ink)"}) + T(290, 68, "one shared cable", "s")]; },
    star() { const q = [[140, 40], [140, 150], [290, 28], [440, 40], [440, 150], [290, 172]]; return [204, q.map(([x, y]) => cable(`M290 98L${x} ${y}`)).join("") + q.map(([x, y]) => pc(x, y)).join("") + R(256, 82, 68, 32, {rx: 7, fill: c(2)}) + `<text x="290" y="103" text-anchor="middle" class="ink">switch</text>`]; },
    ring() { const q = [0, 1, 2, 3, 4, 5].map(i => [290 + 150 * Math.cos(i * Math.PI / 3), 102 + 74 * Math.sin(i * Math.PI / 3)]); return [204, `<ellipse cx="290" cy="102" rx="150" ry="74" stroke="var(--ink)" stroke-width="2.6"/>` + q.map(([x, y]) => pc(x, y)).join("") + D("M250 84a44 22 0 1 1 -2 32", {stroke: c(2), "stroke-width": 3}) + D("M241 108l2 14l11 -8z", {fill: c(2)}) + T(290, 107, "data", "s")]; },
    mesh() { const q = [0, 1, 2, 3, 4].map(i => [290 + 150 * Math.cos((i * 72 - 90) * Math.PI / 180), 108 + 80 * Math.sin((i * 72 - 90) * Math.PI / 180)]); let s = ""; q.forEach((a, i) => q.slice(i + 1).forEach(b => s += cable(`M${r1(a[0])} ${r1(a[1])}L${r1(b[0])} ${r1(b[1])}`))); return [204, s + q.map(([x, y]) => pc(x, y)).join("")]; },
    dogma() {
      const wave = (x, y, n, f, a = 9) => { let d = `M${x} ${y}`; for (let i = 0; i < n; i++) d += `q7 ${(i % 2 ^ f ? 1 : -1) * a * 2} 14 0`; return d; };
      let s = R(14, 20, 316, 150, {rx: 72, fill: mix(5, 14), stroke: c(5), "stroke-width": 2, "stroke-dasharray": "7 6"}) + T(172, 40, "nucleus", "s"); for (let i = 0; i < 8; i++) s += L(47 + i * 14, 88, 47 + i * 14, 112, {stroke: "var(--faint)", "stroke-width": 2.4}); s += D(wave(40, 92, 8, 0), {stroke: c(1), "stroke-width": 5}) + D(wave(40, 108, 8, 1), {stroke: c(4), "stroke-width": 5}) + T(96, 142, "DNA") + arrow(166, 100, 50, 0, "var(--ink)", 3.4) + T(190, 82, "transcription", "s") + D(wave(230, 100, 6, 0), {stroke: c(2), "stroke-width": 5}) + T(272, 142, "mRNA") + arrow(340, 100, 56, 0, "var(--ink)", 3.4) + T(368, 82, "translation", "s");
      s += D("M414 98a22 18 0 1 1 44 0z", {fill: mix(3, 70)}) + D("M418 104h36a18 12 0 0 1 -36 0z", {fill: c(3)}) + T(436, 142, "ribosome"); [[470, 92, 1], [488, 82, 2], [506, 88, 4], [522, 100, 3], [540, 92, 5]].forEach(([x, y, n]) => s += C(x, y, 9.5, {fill: c(n), stroke: "var(--paper)", "stroke-width": 2})); return [180, s + T(512, 64, "protein")];
    },
    friction() {
      return [212, L(60, 14, 60, 178, thin) + L(60, 178, 540, 178, thin) + T(68, 24, "friction", "s", "start") + T(540, 196, "push", "s", "end") + L(60, 52, 268, 52, {...dash, stroke: "var(--faint)"}) + D("M60 178L268 52", {stroke: c(1), "stroke-width": 4, "stroke-linecap": "round"}) + D("M268 52C276 84 290 90 312 90H530", {stroke: c(2), "stroke-width": 4, "stroke-linecap": "round"}) + C(268, 52, 6.5, {fill: "var(--mark)", stroke: "var(--ink)", "stroke-width": 2}) + T(282, 46, "maximum = μₛN", "", "start") + T(214, 146, "static: equals the push", "", "start") + T(420, 80, "kinetic = μₖN")];
    },
    /* earth science */
    watermol() {
      const m = (x, y, a) => { const h = [-52, 52].map(d => [x + 40 * Math.cos((a + d) * Math.PI / 180), y + 40 * Math.sin((a + d) * Math.PI / 180)]); return h.map(([u, v]) => L(x, y, u, v, {"stroke-width": 5, stroke: "var(--faint)"}) + C(u, v, 15, {fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2}) + `<text x="${r1(u)}" y="${r1(v) + 5}" text-anchor="middle" class="flat">H</text>`).join("") + C(x, y, 26, {fill: c(2)}) + `<text x="${x}" y="${y + 6}" text-anchor="middle" class="light b">O</text>`; };
      return [150, L(172, 78, 266, 91, {...dash, stroke: c(1), "stroke-width": 3}) + L(344, 87, 430, 74, {...dash, stroke: c(1), "stroke-width": 3}) + m(120, 70, 60.4) + m(290, 95, -60.6) + m(455, 70, 60) + T(120, 32, "δ−") + T(74, 122, "δ+") + T(240, 58, "δ+") + T(290, 142, "δ−") + T(455, 32, "δ−") + T(518, 98, "δ+") + T(214, 112, "hydrogen bond", "s") + T(376, 118, "hydrogen bond", "s")];
    },
    capillary() {
      const t = (x, w, h) => R(x - w / 2, 132 - h, w, h + 34, {rx: 0, fill: mix(1, 62)}) + D(`M${x - w / 2} ${128 - h}Q${x} ${138 - h} ${x + w / 2} ${128 - h}`, {fill: "var(--tint)", stroke: c(1), "stroke-width": 2}) + L(x - w / 2, 10, x - w / 2, 166, {"stroke-width": 2.4}) + L(x + w / 2, 10, x + w / 2, 166, {"stroke-width": 2.4});
      return [206, R(60, 132, 460, 46, {rx: 4, fill: mix(1, 40)}) + t(150, 58, 14) + t(290, 28, 38) + t(420, 9, 98) + T(150, 198, "wide: low", "s") + T(290, 198, "narrow: higher", "s") + T(420, 198, "very narrow: highest", "s")];
    },
    watercycle() {
      const cloud = (x, y) => [[0, 0, 17], [20, -9, 20], [44, -3, 17], [60, 5, 12], [-15, 5, 11]].map(([a, b, r]) => C(x + a, y + b, r, {fill: "#fff"})).join("") + D(`M${x - 24} ${y + 12}H${x + 70}`, {stroke: "var(--faint)", "stroke-width": 2});
      return [214, D("M236 138C300 134 350 104 410 74L450 52L560 100V206H20V186H200Q226 166 236 138z", {fill: "#d9b98a"}) + D("M20 138H236Q226 166 200 186H20z", {fill: c(1)}) + C(48, 32, 17, {fill: "var(--mark)", stroke: "var(--mark-ink)", "stroke-width": 1.4}) + arrow(96, 130, 0, -56, 2, 4) + arrow(140, 130, 0, -56, 2, 4) + T(118, 62, "evaporation") + cloud(230, 30) + T(252, 62, "condensation", "s") + cloud(440, 24) + [430, 446, 462, 478, 494].map(x => L(x, 42, x - 5, 56, {stroke: c(1), "stroke-width": 2.4})).join("") + T(514, 48, "rain, snow", "s", "start") +
        arrow(392, 78, -86, 42, 1, 4) + T(330, 92, "runoff", "", "end") + arrow(500, 92, 0, 44, 1, 4) + `<text x="490" y="128" text-anchor="end" class="dark">infiltration</text>` + arrow(480, 166, -190, 14, 1, 3) + `<text x="452" y="194" text-anchor="middle" class="dark">groundwater flows back</text><text x="100" y="170" text-anchor="middle" class="light">ocean</text>`];
    },
    density() {
      const X = t => 62 + t * 22, Y = d => 40 + 100 * (1 - d), q = fn(t => [X(t), Y(1 - ((t - 4) / 9) ** 2)], 0, 12);
      return [200, axes(62, 14, 336, 164, "", "density") + T(199, 194, "temperature, °C", "s") + [0, 4, 8, 12].map(t => T(X(t), 180, t, "s")).join("") + L(X(4), 40, X(4), 164, {...dash, stroke: "var(--faint)"}) + path(q, 1) + C(X(4), 40, 6, {fill: "var(--mark)", stroke: "var(--ink)", "stroke-width": 2}) + T(X(4) + 12, 34, "4 °C: densest, 1 g/cm³", "", "start") + path([[62, 154], [84, 154]], 2) + T(92, 158, "ice: only 0.92", "s", "start") +
        D("M372 40H556V150Q464 196 372 150z", {fill: mix(1, 62)}) + R(372, 40, 184, 22, {rx: 0, fill: "var(--paper)", stroke: c(1), "stroke-width": 2}) + T(464, 56, "ice floats") + `<text x="464" y="86" text-anchor="middle" class="flat">0 °C under the ice</text><text x="464" y="156" text-anchor="middle" class="flat">4 °C at the bottom</text>`];
    },
    texture() {
      const g = (x, t, r, f, a) => { let s = R(x, 14, 160, 104, {rx: 6, fill: "var(--paper)", stroke: "var(--faint)", "stroke-width": 1.6}) + R(x + 8, 20, 146, 92, {rx: 3, fill: mix(1, 40)}); const k = r * 2.12; for (let j = 0; 112 - r - j * k * .9 >= 20 + r - 3; j++) for (let i = 0; 8 + r + i * k + (j % 2 ? r : 0) <= 154 - r; i++) s += C(x + 8 + r + i * k + (j % 2 ? r : 0), 112 - r - j * k * .9, r, {fill: f}); return s + T(x + 80, 142, a[0]) + T(x + 80, 160, a[1], "s") + T(x + 80, 178, a[2], "s"); };
      return [188, g(20, 0, 17, "#cfa874", ["sand", "2 to 0.05 mm", "water runs through fast"]) + g(210, 0, 7.5, "#b98a55", ["silt", "0.05 to 0.002 mm", "in between"]) + g(400, 0, 3.2, "#8a5a34", ["clay", "under 0.002 mm", "holds water, drains slowly"])];
    },
    contour() {
      let s = ""; const lv = [100, 120, 140, 160, 180]; lv.forEach((h, i) => { s += `<ellipse cx="${170 + i * 14}" cy="98" rx="${130 - i * 27}" ry="${80 - i * 16}" fill="${mix(4, 12 + i * 11)}" stroke="#9a6a35" stroke-width="${i ? 2 : 2.8}"/>`; });
      lv.forEach((h, i) => { if (i < 4) s += T(60 + i * 41, 102, h, "s"); }); const P = lv.map((h, i) => [332 + i * 34, 170 - i * 32]).concat(lv.slice().reverse().map((h, i) => [506 + i * 11, 170 - (4 - i) * 32]));
      s += D("M" + P.map(q => q.join(" ")).join("L") + "z", {fill: mix(4, 40), stroke: "#9a6a35", "stroke-width": 3, "stroke-linejoin": "round"}); lv.forEach((h, i) => s += T(326 + 0, 174 - i * 32, h, "s", "end")); return [208, s + T(226, 102, "top") + T(92, 200, "far apart: gentle", "s") + T(262, 200, "close: steep", "s") + T(372, 74, "gentle", "s") + T(548, 74, "steep", "s") + T(446, 194, "the same hill from the side", "s")];
    },
    basin() {
      const r = (d, w) => D(d, {stroke: c(1), "stroke-width": w, "stroke-linecap": "round"});
      return [214, D("M66 40C150 -4 430 -2 520 46S462 156 326 184H262C120 156 16 96 66 40z", {fill: mix(4, 22), stroke: c(2), "stroke-width": 3, "stroke-dasharray": "9 6"}) + r("M120 48C170 74 230 84 284 118S292 160 292 190", 8) + r("M462 52C410 76 344 92 290 124", 6) + r("M214 22C214 46 222 70 236 90", 4) + r("M360 24C366 50 360 74 348 96", 4) + r("M112 104C150 104 196 100 226 88", 4) + r("M446 112C414 108 382 102 360 92", 4) + D("M292 186L266 208H318z", {fill: c(1)}) + T(98, 40, "headwaters", "", "start") + T(474, 56, "tributary", "", "end") + T(536, 100, "divide", "", "start") + T(306, 162, "main river", "", "start") + T(326, 208, "mouth and delta", "", "start")];
    },
    drainage() {
      const r = (d, w = 3.4) => D(d, {stroke: c(1), "stroke-width": w, "stroke-linecap": "round", "stroke-linejoin": "round"}), b = (x, t, u, s) => R(x, 12, 126, 116, {rx: 6, fill: "var(--paper)"}) + `<g transform="translate(${x} 12)">${s}</g>` + T(x + 63, 150, t) + T(x + 63, 168, u, "s");
      return [178, b(14, "dendritic", "same rock everywhere", r("M63 110V64L34 22M63 64L92 20M46 40L22 38M80 38L106 42M63 86L30 72M63 78L98 68")) + b(156, "radial", "around a dome", C(63, 58, 9, {fill: "#b48a45"}) + [0, 1, 2, 3, 4, 5, 6, 7].map(i => { const a = i * Math.PI / 4 + .2; return r(`M${r1(63 + 14 * Math.cos(a))} ${r1(58 + 14 * Math.sin(a))}L${r1(63 + 48 * Math.cos(a))} ${r1(58 + 48 * Math.sin(a))}`); }).join("")) + b(298, "rectangular", "along cracks in rock", r("M20 24H54V58H92V108M92 58H112V30M54 58V92H24M54 24V10")) + b(440, "trellis", "tilted, folded layers", r("M63 8V110", 5) + r("M14 30H112M14 60H112M14 90H112") + r("M30 30V42M46 30V18M84 30V42M98 30V18M30 60V72M46 60V48M84 60V72M98 60V48M30 90V102M46 90V78M84 90V102M98 90V78", 2))];
    },
    load() {
      let s = R(14, 20, 552, 118, {rx: 0, fill: mix(1, 34)}) + R(14, 138, 552, 22, {rx: 0, fill: "#d9b98a"}) + arrow(26, 34, 92, 0, 1, 4); for (let i = 1; i < 27; i++) s += C(28 + 116 * (i * .618 % 1), 56 + 76 * (i * .7549 % 1), 1.8, {fill: c(5)}); for (let i = 1; i < 21; i++) s += C(168 + 112 * (i * .618 % 1), 32 + 96 * (i * .7549 % 1), 3, {fill: "#8a5a34"});
      s += D("M300 134Q318 70 340 134Q356 88 376 134Q388 104 404 134", {stroke: "var(--ink)", "stroke-width": 1.8, "stroke-dasharray": "4 4"}) + [[318, 101], [358, 108], [390, 118], [404, 132], [340, 132]].map(([x, y]) => C(x, y, 5.5, {fill: "#c08a46"})).join("") + [[452, 122, 16], [492, 125, 13], [530, 121, 17]].map(([x, y, r]) => C(x, y, r, {fill: "#7d8594", stroke: "#5d6470", "stroke-width": 1.6})).join("") + arrow(446, 96, 74, 0, "var(--ink)", 2.6);
      return [204, s + [["dissolved", "ions", 86], ["suspension", "clay and silt", 226], ["saltation", "sand bounces", 354], ["traction", "stones roll", 492]].map(([a, b, x]) => T(x, 180, a) + T(x, 197, b, "s")).join("")];
    },
    eutro() {
      const q = [["fertiliser:", "N and P"], ["algae", "bloom"], ["algae die", "and sink"], ["bacteria use", "up the O₂"], ["fish", "suffocate"]], n = [3, 4, 4, 2, 2];
      return [176, q.map((t, i) => box(10 + i * 115, 10, 99, 50, n[i], t) + (i ? arrow(-4 + i * 115 - 1, 35, 13, 0, "var(--ink)", 3) : "")).join("") + D("M10 92H570V160Q290 178 10 160z", {fill: mix(1, 40)}) + D("M125 92H570V104Q400 116 240 108T125 92z", {fill: c(4)}) + path(fn(t => [16 + t * 548, 118 + 40 / (1 + Math.exp(-(t - .55) * 11))], 0, 1), 2, 4) + `<text x="22" y="110" class="flat">oxygen in the water</text><text x="556" y="146" text-anchor="end" class="flat">almost none left</text>`];
    },
    sewage() {
      const k = (x, n, t, u, v, s) => R(x, 14, 168, 92, {rx: 6, fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2.2}) + R(x + 3, 32, 162, 71, {rx: 3, fill: mix(1, [52, 40, 26][n - 1])}) + s + T(x + 84, 130, `${n}. ${t}`) + T(x + 84, 148, u, "s") + T(x + 84, 164, v, "s"); let a = "", b = "";
      for (let i = 0; i < 9; i++) a += L(28 + i * 6, 28, 28 + i * 6, 100, {"stroke-width": 1.8, stroke: "var(--faint)"}); for (let i = 0; i < 22; i++) a += C(90 + 84 * (i * .618 % 1), 98 - (i % 3) * 6, 3.4, {fill: "#7a5a38"}); for (let i = 0; i < 20; i++) b += C(220 + (i * 37) % 142, 40 + (i * 23) % 58, 2.4 + i % 3, {stroke: c(1), "stroke-width": 1.5}); for (let i = 0; i < 12; i++) b += R(222 + (i * 53) % 136, 42 + (i * 31) % 52, 9, 4, {rx: 2, fill: c(4)});
      return [172, k(16, 1, "primary", "screens, then settling", "solids sink", a) + k(206, 2, "secondary", "air and bacteria", "they eat the organic waste", b) + k(396, 3, "tertiary", "filters and chlorine", "nutrients, germs removed", R(399, 72, 162, 31, {rx: 0, fill: "#d9b98a"}) + R(399, 90, 162, 13, {rx: 0, fill: "#8b929f"}) + [420, 460, 500, 540].map(x => arrow(x, 42, 0, 24, 1, 3)).join("")) + arrow(186, 60, 19, 0, "var(--ink)", 3) + arrow(376, 60, 19, 0, "var(--ink)", 3)];
    },
    drinking() {
      const k = (x, t, u, s) => R(x, 12, 122, 94, {rx: 6, fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2.2}) + R(x + 3, 26, 116, 77, {rx: 3, fill: mix(1, 34)}) + s + T(x + 61, 130, t) + T(x + 61, 147, u, "s"); let a = "", b = ""; for (let i = 0; i < 8; i++) { const x = 30 + (i * 31) % 90, y = 40 + (i * 23) % 52; a += C(x, y, 4, {fill: "#7a5a38"}) + C(x + 6, y + 3, 4, {fill: "#7a5a38"}) + C(x + 2, y + 7, 4, {fill: "#7a5a38"}); b += C(168 + (i * 14) % 100, 96 - (i % 2) * 7, 6, {fill: "#7a5a38"}); }
      return [156, k(14, "coagulation", "alum makes clumps", a) + k(158, "sedimentation", "clumps sink", b + arrow(219, 42, 0, 34, "var(--ink)", 3)) + k(302, "filtration", "sand and gravel", R(305, 58, 116, 24, {rx: 0, fill: "#e8c98f"}) + R(305, 82, 116, 21, {rx: 0, fill: "#8b929f"})) + k(446, "disinfection", "chlorine kills germs", [[474, 52], [510, 44], [538, 66], [486, 84], [522, 90]].map(([x, y]) => `<text x="${x}" y="${y}" text-anchor="middle" class="flat">Cl₂</text>`).join("")) + [137, 281, 425].map(x => arrow(x, 58, 20, 0, "var(--ink)", 3)).join("")];
    },
    hardness() {
      const na = [[290, 34], [338, 54], [352, 100], [242, 54], [228, 100]];
      return [176, C(290, 92, 46, {fill: mix(3, 60), stroke: c(3), "stroke-width": 2.4}) + T(290, 90, "resin", "flat") + T(290, 106, "bead", "flat") + na.map(([x, y]) => ion(x, y, "Na⁺", 1, 15)).join("") + ion(262, 140, "Ca²⁺", 2, 19) + ion(66, 60, "Ca²⁺", 2, 19) + ion(108, 104, "Mg²⁺", 5, 19) + arrow(140, 82, 60, 0, "var(--ink)", 4) + arrow(378, 82, 60, 0, "var(--ink)", 4) + ion(470, 58, "Na⁺", 1, 16) + ion(506, 84, "Na⁺", 1, 16) + ion(468, 110, "Na⁺", 1, 16) + T(86, 156, "hard water") + T(86, 172, "soap makes scum", "s") + T(488, 156, "soft water") + T(488, 172, "soap lathers", "s")];
    },
    reservoirs() {
      const x = 30, w = 520;
      return [178, T(30, 20, "all the water on Earth", "s", "start") + R(x, 28, w * .975, 34, {rx: 3, fill: c(1)}) + R(x + w * .975, 28, w * .025, 34, {rx: 2, fill: c(4)}) + `<text x="280" y="50" text-anchor="middle" class="light">97.5% salt water</text>` + T(550, 20, "2.5% fresh", "", "end") + L(x + w * .975, 64, x, 102, thin) + L(x + w, 64, x + w, 102, thin) + T(290, 94, "the fresh water", "s") + R(x, 102, w * .687, 38, {rx: 3, fill: mix(1, 34), stroke: c(1), "stroke-width": 1.6}) + R(x + w * .687, 102, w * .301, 38, {rx: 0, fill: "#b48a45"}) + R(x + w * .988, 102, w * .012, 38, {rx: 0, fill: c(2)}) + `<text x="208" y="126" text-anchor="middle" class="flat">68.7% ice and glaciers</text><text x="465" y="126" text-anchor="middle" class="light">30.1% groundwater</text>` + T(550, 162, "rivers, lakes, air, soil: 1.2%", "", "end")];
    },
    irrigation() {
      const pl = (x, y) => D(`M${x} ${y}V${y - 22}M${x} ${y - 10}q-11 -2 -12 -13q11 1 12 13M${x} ${y - 14}q11 -2 12 -13q-11 1 -12 13`, {stroke: c(4), "stroke-width": 2.4, fill: c(4)}), b = (x, t, k, s) => R(x, 84, 128, 28, {rx: 0, fill: "#a9764a"}) + s + pl(x + 34, 84) + pl(x + 94, 84) + T(x + 64, 132, t) + R(x + 14, 142, 100, 9, {rx: 4, fill: "var(--rule)"}) + R(x + 14, 142, k, 9, {rx: 4, fill: c(2)});
      return [176, b(10, "flood", 88, R(10, 76, 128, 12, {rx: 0, fill: c(1)})) + b(154, "furrow", 66, [172, 212, 252].map(x => D(`M${x - 14} 84h28l-7 14h-14z`, {fill: c(1)})).join("")) + b(298, "sprinkler", 38, L(362, 84, 362, 40, {"stroke-width": 3}) + D("M362 40Q330 14 306 60M362 40Q344 24 332 62M362 40Q394 14 418 60M362 40Q380 24 392 62", {stroke: c(1), "stroke-width": 2, "stroke-dasharray": "3 5"})) + b(442, "drip", 12, L(442, 72, 570, 72, {stroke: "var(--ink)", "stroke-width": 4}) + [476, 536].map(x => D(`M${x} 78q-5 8 0 11q5 -3 0 -11z`, {fill: c(1)})).join("")) + T(290, 170, "red: water lost to the air and to runoff", "s")];
    },
    karst() {
      return [196, R(20, 40, 540, 150, {rx: 0, fill: "#cfc3a4"}) + D("M20 40H196Q226 44 236 78H288Q296 46 330 40H560V30H20z", {fill: c(4)}) + D("M196 40Q226 44 236 78H288Q296 46 330 40z", {fill: "var(--tint)"}) + D("M300 112Q370 84 470 100Q536 116 520 146Q440 172 340 164Q276 150 300 112z", {fill: "#4c4a55"}) + [[346, 103, 26], [388, 97, 34], [430, 97, 22], [474, 102, 28]].map(([x, y, h]) => D(`M${x - 7} ${y}L${x} ${y + h}L${x + 7} ${y}z`, {fill: "#efe6cc"})).join("") + [[366, 165, 20], [410, 167, 26], [456, 164, 16]].map(([x, y, h]) => D(`M${x - 9} ${y}L${x} ${y - h}L${x + 9} ${y}z`, {fill: "#efe6cc"})).join("") + D("M120 40L128 84L116 118L126 184M262 78L256 118L268 150L300 140", {stroke: c(1), "stroke-width": 3}) + `<text x="262" y="66" text-anchor="middle" class="flat">sinkhole</text><text x="92" y="100" text-anchor="end" class="dark">limestone</text><text x="140" y="104" class="dark">water with CO₂</text><text x="140" y="120" class="dark">dissolves it</text>` + T(400, 184, "cave", "dark") + T(548, 90, "stalactites hang", "dark", "end")];
    },
    /* physics and mechanics */
    magwire() {
      let s = ""; for (const [r, y] of [[44, 58], [78, 104], [110, 152]]) s += D(`M${160 - r} ${y}A${r} ${r * .26} 0 0 1 ${160 + r} ${y}`, {stroke: mix(1, 55), "stroke-width": 3}); s += L(160, 196, 160, 24, {"stroke-width": 9, stroke: "#c07a3a"}) + arrow(160, 40, 0, -34, 2, 5) + T(174, 18, "I", "b", "start");
      for (const [r, y] of [[44, 58], [78, 104], [110, 152]]) s += D(`M${160 - r} ${y}A${r} ${r * .26} 0 0 0 ${160 + r} ${y}`, {stroke: c(1), "stroke-width": 3.4}) + D(`M${160 + 12} ${r1(y + r * .26 - 6)}l12 6l-12 6z`, {fill: c(1)});
      [30, 54, 78].forEach((r, i) => s += C(420, 100, r, {stroke: c(1), "stroke-width": 3.6 - i}) + D(`M${420 + 5} ${100 - r - 5}l-11 5l11 5z`, {fill: c(1)})); return [206, s + C(420, 100, 12, {fill: "#c07a3a"}) + C(420, 100, 4, {fill: "#fff"}) + T(420, 200, "current coming towards you", "s") + T(284, 160, "B", "b") + T(306, 24, "B = μ₀·I / (2πr)", "", "start")];
    },
    wireforce() {
      let s = ""; for (let i = 0; i < 9; i++) for (let j = 0; j < 5; j++) { if (j === 4 && i > 1 && i < 7 || j === 3 && i > 4 && i < 8 || i === 3 && j < 3) continue; const x = 30 + i * 40, y = 24 + j * 40; s += D(`M${x - 5} ${y - 5}l10 10M${x + 5} ${y - 5}l-10 10`, {stroke: "var(--faint)", "stroke-width": 1.8}); }
      return [206, s + L(16, 124, 366, 124, {"stroke-width": 11, stroke: "#c07a3a"}) + arrow(236, 124, 88, 0, 2, 4) + T(280, 150, "current I", "", "middle") + arrow(150, 118, 0, -92, 1, 7) + T(168, 50, "F", "b", "start") + T(190, 189, "field B, into the page") + ln(404, 62, ["F = B·I·L·sin θ", "largest straight across", "the field, zero along it", "turn B or I around:", "F turns around too"], "", "start", 24).replace(/class=""/g, "")];
    },
    wires() {
      const p = (x, up) => L(x, 34, x, 150, {"stroke-width": 9, stroke: "#c07a3a"}) + arrow(x, up ? 128 : 52, 0, up ? -76 : 76, 2, 4);
      return [186, p(110, 1) + p(210, 1) + arrow(120, 92, 32, 0, 1, 5) + arrow(200, 92, -32, 0, 1, 5) + T(160, 174, "same direction: attract") + p(370, 1) + p(470, 0) + arrow(360, 92, -38, 0, 1, 5) + arrow(480, 92, 38, 0, 1, 5) + T(420, 174, "opposite directions: repel") + T(110, 24, "I₁") + T(210, 24, "I₂") + T(370, 24, "I₁") + T(470, 24, "I₂") + L(290, 20, 290, 176, thin)];
    },
    solenoid() {
      let a = "", b = ""; for (let i = 0; i < 9; i++) { const x = 176 + i * 28; a += D(`M${x} 64A9 34 0 0 1 ${x} 132`, {stroke: "#8a5527", "stroke-width": 4}); b += D(`M${x} 64A9 34 0 0 0 ${x} 132`, {stroke: "#d08a45", "stroke-width": 5}); }
      return [196, a + [82, 98, 114].map(y => arrow(120, y, 356, 0, 1, 3)).join("") + b + D(`M168 90l-5 10l-5 -10z`, {fill: "var(--ink)"}) + D("M480 82C560 60 540 14 290 14S30 60 112 82M480 114C560 136 540 182 290 182S30 136 112 114", {stroke: mix(1, 60), "stroke-width": 2.6}) + D("M296 9l-12 5l12 5zM296 177l-12 5l12 5z", {fill: c(1)}) + T(500, 104, "N", "b") + T(92, 104, "S", "b") + T(290, 46, "B = μ₀nI inside, n = turns per metre")];
    },
    loop() {
      return [184, D("M70 118A110 34 0 0 1 290 118", {stroke: "#8a5527", "stroke-width": 6}) + arrow(180, 118, 0, -96, 1, 5) + D("M70 118A110 34 0 0 0 290 118", {stroke: "#d08a45", "stroke-width": 8}) + D("M176 144l16 8l-16 8z", {fill: c(2)}) + T(196, 34, "B and m", "", "start") + T(180, 176, "current I", "s") + C(180, 118, 4, {fill: "var(--ink)"}) + L(180, 118, 288, 118, {...dash, stroke: "var(--faint)"}) + T(236, 112, "R", "s") + ln(340, 50, ["B at the centre = μ₀NI / 2R", "magnetic moment m = N·I·A", "torque τ = m·B·sin θ"], "", "start", 30) + T(340, 142, "Curl the right fingers along I:", "s", "start") + T(340, 158, "the thumb gives B and m.", "s", "start")];
    },
    chargeb() {
      let s = ""; for (let i = 0; i < 9; i++) for (let j = 0; j < 5; j++) { const x = 30 + i * 40, y = 24 + j * 40; s += D(`M${x - 5} ${y - 5}l10 10M${x + 5} ${y - 5}l-10 10`, {stroke: "var(--faint)", "stroke-width": 1.8}); }
      return [206, s + C(190, 106, 74, {stroke: c(1), "stroke-width": 3, "stroke-dasharray": "8 6"}) + arrow(190, 32, -78, 0, 4, 5) + T(118, 22, "v", "b") + arrow(190, 42, 0, 44, 2, 5) + T(202, 84, "F", "b", "start") + ion(190, 32, "+", 2, 13) + L(190, 106, 264, 106, {"stroke-width": 1.6}) + T(226, 122, "r") + C(190, 106, 3.5, {fill: "var(--ink)"}) + ln(404, 66, ["F = q·v·B, always across v,", "so the path is a circle:", "r = m·v / (q·B)"], "", "start", 28) + T(404, 162, "× = field going into the page", "s", "start")];
    },
    capacitor() {
      let s = ""; for (let i = 0; i < 6; i++) { const y = 32 + i * 23; s += arrow(142, y, 116, 0, 1, 3) + `<text x="124" y="${y + 5}" text-anchor="middle" class="light">+</text><text x="276" y="${y + 5}" text-anchor="middle" class="light">−</text>`; }
      return [196, L(40, 90, 114, 90, {"stroke-width": 3}) + L(286, 90, 360, 90, {"stroke-width": 3}) + R(114, 18, 20, 144, {rx: 3, fill: c(2)}) + R(266, 18, 20, 144, {rx: 3, fill: "#40506f"}) + s + span(134, 266, 180, "d") + T(96, 30, "area A", "s", "end") + T(200, 26, "E", "b") + ln(400, 44, ["C = κ·ε₀·A / d", "Q = C·V", "E = V / d", "U = ½·C·V²"], "", "start", 30)];
    },
    rc() {
      const X = t => 56 + t * 92, Y = v => 172 - v * 140; return [200, axes(56, 14, 540, 172, "time", "") + L(X(1), 24, X(1), 172, {...dash, stroke: "var(--faint)"}) + L(56, Y(1), 530, Y(1), {...dash, stroke: "var(--faint)"}) + path(fn(t => [X(t), Y(1 - Math.exp(-t))], 0, 5.1), 1) + path(fn(t => [X(t), Y(Math.exp(-t))], 0, 5.1), 2) + C(X(1), Y(.632), 6, {fill: "var(--mark)", stroke: "var(--ink)", "stroke-width": 2}) + C(X(1), Y(.368), 6, {fill: "var(--mark)", stroke: "var(--ink)", "stroke-width": 2}) + T(X(1) + 12, Y(.632) + 14, "63%", "", "start") + T(X(1) + 12, Y(.368) - 6, "37%", "", "start") + T(X(1), 189, "τ = R·C") + T(X(3), Y(.95) + 26, "charging: V on the capacitor") + T(X(2.6), Y(.075) - 18, "discharging", "", "start") + T(50, Y(1) + 5, "V₀", "s", "end")];
    },
    kirchhoff() {
      const r = (x, y, w, h, t) => R(x, y, w, h, {rx: 3, fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2.4}) + T(x + w / 2, y + h / 2 + 5, t, "flat");
      return [186, arrow(26, 84, 92, 0, 1, 5) + arrow(132, 78, 76, -50, 2, 5) + arrow(132, 90, 76, 50, 4, 5) + C(126, 84, 8, {fill: "var(--ink)"}) + T(66, 72, "I₁") + T(214, 32, "I₂") + T(214, 146, "I₃") + T(130, 176, "in = out: I₁ = I₂ + I₃") + L(280, 10, 280, 180, thin) + D("M340 40H540V140H340z", {stroke: "var(--ink)", "stroke-width": 2.6}) + R(330, 78, 20, 22, {rx: 0, fill: "var(--tint)"}) + L(324, 80, 356, 80, {"stroke-width": 3}) + L(332, 98, 348, 98, {"stroke-width": 6}) + T(316, 94, "ε", "b", "end") + r(414, 27, 54, 26, "R₁") + r(414, 127, 54, 26, "R₂") + D("M462 74a26 20 0 1 1 -40 6", {stroke: c(2), "stroke-width": 3}) + D("M414 86l6 -14l10 9z", {fill: c(2)}) + T(440, 176, "around a loop: ε = I·R₁ + I·R₂")];
    },
    serpar() {
      const r = (x, y, t, n) => R(x, y, 50, 24, {rx: 3, fill: mix(n, 34), stroke: c(n), "stroke-width": 2.4}) + T(x + 25, y + 17, t, "flat"), bat = x => R(x - 9, 128, 18, 16, {rx: 0, fill: "var(--tint)"}) + L(x - 8, 122, x - 8, 150, {"stroke-width": 3}) + L(x + 8, 128, x + 8, 144, {"stroke-width": 6}), w = d => D(d, {stroke: "var(--ink)", "stroke-width": 2.6});
      return [208, w("M40 46H250V136H40z") + bat(145) + r(76, 34, "R₁", 1) + r(164, 34, "R₂", 2) + T(145, 88, "same current") + T(145, 108, "voltages add up", "s") + T(145, 180, "series: R = R₁ + R₂") + T(145, 198, "more resistors, more R", "s") + L(290, 14, 290, 200, thin) + w("M330 136V26H540V136zM330 74H540") + bat(435) + r(410, 14, "R₁", 1) + r(410, 62, "R₂", 2) + T(435, 108, "same voltage, currents add up", "s") + T(435, 180, "parallel: 1/R = 1/R₁ + 1/R₂") + T(435, 198, "more resistors, less R", "s")];
    },
    ohm() {
      const cyl = (x, y, l, h) => R(x, y - h / 2, l, h, {rx: 0, fill: "#d08a45"}) + `<ellipse cx="${x}" cy="${y}" rx="${h * .28}" ry="${h / 2}" fill="#d08a45"/><ellipse cx="${x + l}" cy="${y}" rx="${h * .28}" ry="${h / 2}" fill="#f0bd85" stroke="#8a5527" stroke-width="2"/>`;
      return [172, cyl(40, 34, 320, 16) + T(380, 39, "long and thin: large R", "", "start") + cyl(40, 96, 140, 50) + T(210, 101, "short and thick: small R", "", "start") + span(40, 360, 56, "") + T(200, 74, "L", "s") + T(180, 102, "A", "ink") + T(400, 101, "", "") + T(40, 158, "R = ρ·L / A", "b", "start") + T(190, 157, "ρ depends only on the material and its temperature", "s", "start")];
    },
    field() {
      let s = ""; for (const k of [-96, -46, 0, 46, 96]) { const m = 100 + k * .75; s += D(`M200 100C250 ${100 + k} 330 ${100 + k} 380 100`, {stroke: c(1), "stroke-width": 2.6}) + D(`M284 ${r1(m - 5)}l13 5l-13 5z`, {fill: c(1)}); }
      for (const [a, b] of [[-70, -70], [-104, 0], [-70, 70]]) s += L(200, 100, 200 + a, 100 + b, {stroke: c(1), "stroke-width": 2.6}) + arrow(200 + a * .4, 100 + b * .4, a * .28, b * .28, 1, 2.6) + L(380, 100, 380 - a, 100 + b, {stroke: c(1), "stroke-width": 2.6}) + arrow(380 - a * .9, 100 + b * .9, a * .28, -b * .28, 1, 2.6);
      return [206, s + ion(200, 100, "+", 2, 20) + C(380, 100, 20, {fill: "#40506f"}) + `<text x="380" y="106" text-anchor="middle" class="light b">−</text>` + T(290, 200, "close lines: strong field", "s") + T(20, 34, "E = kQ / r²", "", "start")];
    },
    energy() {
      const H = 150, ball = (x, y) => C(x, y, 11, {fill: c(2)}), bars = (x, p, k) => R(x, H - 66 * p - 0, 18, 66 * p + .1, {rx: 2, fill: c(1)}) + R(x + 22, H - 66 * k, 18, 66 * k + .1, {rx: 2, fill: c(4)});
      return [196, D("M20 26C80 26 110 60 150 100S230 152 300 152H350", {stroke: "var(--ink)", "stroke-width": 4}) + ball(38, 14) + ball(140, 76) + ball(290, 140) + L(38, 26, 38, 152, {...dash, stroke: "var(--faint)"}) + T(46, 124, "h", "", "start") + bars(386, 1, 0) + bars(450, .5, .5) + bars(514, 0, 1) + L(376, H, 562, H, {"stroke-width": 2}) + T(406, 168, "top", "s") + T(470, 168, "halfway", "s") + T(534, 168, "bottom", "s") + R(384, 20, 12, 12, {rx: 2, fill: c(1)}) + T(402, 31, "PE = mgh", "s", "start") + R(474, 20, 12, 12, {rx: 2, fill: c(4)}) + T(492, 31, "KE = ½mv²", "s", "start") + T(180, 186, "mgh = ½mv², so v = √(2gh)") + T(470, 188, "PE + KE stays the same", "s")];
    },
    work() {
      const b = (x, a, t, u, n) => { const r = a * Math.PI / 180; return R(x, 74, 46, 36, {rx: 4, fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2.4}) + arrow(x + (a > 90 ? 0 : a === 90 ? 23 : 46), a === 90 ? 74 : 92, 52 * Math.cos(r), -52 * Math.sin(r), n, 5) + arrow(x - 4, 130, 104, 0, "var(--faint)", 3) + T(x + 48, 148, "d", "s") + T(x + 46, 168, t) + T(x + 46, 185, u, "s"); };
      return [192, L(16, 112, 564, 112, {"stroke-width": 2.6}) + b(40, 30, "W = F·d·cos θ", "slanted: part of F works", 1) + b(182, 0, "θ = 0°", "all of F: most work", 4) + b(330, 90, "θ = 90°", "no work", 3) + b(470, 180, "θ = 180°", "negative: friction", 2) + T(148, 60, "F", "b")];
    },
    power() {
      const l = (x, t, n) => L(x, 150, x, 14, {"stroke-width": 3}) + L(x + 96, 150, x + 96, 14, {"stroke-width": 3}) + R(x + 22, 26, 52, 36, {rx: 4, fill: mix(n, 60), stroke: c(n), "stroke-width": 2.4}) + R(x + 22, 114, 52, 36, {rx: 4, stroke: "var(--faint)", "stroke-width": 2, "stroke-dasharray": "5 4"}) + arrow(x + 48, 110, 0, -42, n, 5) + C(x + 132, 60, 22, {fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2.6}) + D(`M${x + 132} 60V46`, {stroke: "var(--ink)", "stroke-width": 2.6}) + arrow(x + 132, 60, t === "5 s" ? 13 : 0, t === "5 s" ? 0 : 14, n, 2.6) + T(x + 132, 102, t, "b");
      return [186, L(20, 150, 560, 150, {"stroke-width": 2.6}) + l(40, "5 s", 2) + l(320, "10 s", 1) + T(120, 174, "same work, half the time: twice the power", "s") + T(410, 174, "P = W / t = F·v", "")];
    },
    dotcross() {
      return [190, D("M190 40V140", {stroke: "var(--faint)", "stroke-width": 1.8, "stroke-dasharray": "5 5"}) + arrow(50, 140, 210, 0, 1, 5) + arrow(50, 140, 140, -100, 2, 5) + L(50, 150, 190, 150, {stroke: c(4), "stroke-width": 6}) + D("M92 140A42 42 0 0 0 84 116", {stroke: "var(--ink)", "stroke-width": 2}) + T(108, 128, "θ") + T(262, 130, "a", "b") + T(178, 34, "b", "b") + T(120, 168, "|b| cos θ", "s") + T(140, 186, "a·b = |a|·|b|·cos θ: a number") + D("M330 140H480L540 50H390z", {fill: mix(3, 42)}) + arrow(330, 140, 150, 0, 1, 5) + arrow(330, 140, 60, -90, 2, 5) + T(480, 160, "a", "b") + T(380, 42, "b", "b") + T(436, 100, "|a×b| = area", "flat") + T(440, 186, "a×b: a vector at right angles to both") + L(292, 14, 292, 170, thin)];
    },
    gravity() {
      return [164, C(110, 72, 44, {fill: c(1)}) + C(440, 72, 24, {fill: c(5)}) + `<text x="110" y="78" text-anchor="middle" class="light b">m₁</text><text x="440" y="77" text-anchor="middle" class="light">m₂</text>` + arrow(156, 72, 76, 0, 2, 5) + arrow(414, 72, -76, 0, 2, 5) + T(194, 60, "F") + T(376, 60, "F") + span(110, 440, 122, "") + T(275, 114, "r, from centre to centre") + T(30, 152, "F = G·m₁·m₂ / r²", "", "start") + T(556, 152, "r × 2 gives F ÷ 4,   r ÷ 2 gives F × 4", "s", "end")];
    },
    induction() {
      let b = ""; for (let i = 0; i < 6; i++) b += `<ellipse cx="${318 + i * 20}" cy="82" rx="10" ry="40" stroke="#d08a45" stroke-width="5"/>`;
      return [178, b + R(70, 64, 60, 36, {rx: 3, fill: "#40506f"}) + R(130, 64, 60, 36, {rx: 3, fill: c(2)}) + `<text x="100" y="88" text-anchor="middle" class="light b">S</text><text x="160" y="88" text-anchor="middle" class="light b">N</text>` + arrow(200, 82, 76, 0, "var(--ink)", 5) + T(236, 70, "moves in", "s") + D("M318 122V150H396M418 122V150H440", {stroke: "var(--ink)", "stroke-width": 2.6}) + C(496, 82, 34, {fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2.6}) + arrow(496, 100, 18, -36, 2, 3) + D("M418 42V22H496V48M440 150H496V116", {stroke: "var(--ink)", "stroke-width": 2.6}) + R(314, 146, 90, 8, {rx: 0, fill: "var(--tint)"}) + D("M318 122V150H440", {stroke: "var(--ink)", "stroke-width": 2.6}) + T(70, 134, "emf = −N·ΔΦ / Δt", "", "start") + T(70, 154, "Only a changing flux gives a current;", "s", "start") + T(70, 170, "it pushes back against the change.", "s", "start")];
    },
    transformer() {
      let a = "", b = ""; for (let i = 0; i < 4; i++) a += `<ellipse cx="180" cy="${62 + i * 20}" rx="28" ry="8" stroke="${c(2)}" stroke-width="5"/>`; for (let i = 0; i < 8; i++) b += `<ellipse cx="380" cy="${52 + i * 13}" rx="28" ry="6" stroke="${c(1)}" stroke-width="4"/>`;
      return [196, D("M160 20H400V176H160zM200 52V144H360V52z", {fill: "#8b929f", "fill-rule": "evenodd"}) + a + b + D("M152 62H84M152 122H84", {stroke: c(2), "stroke-width": 3}) + D("M408 52H480M408 143H480", {stroke: c(1), "stroke-width": 3}) + T(76, 98, "Vₚ, Nₚ", "", "end") + T(490, 102, "Vₛ, Nₛ", "", "start") + T(280, 92, "Vₛ / Vₚ = Nₛ / Nₚ") + T(280, 114, "Iₛ / Iₚ = Nₚ / Nₛ") + T(280, 192, "more turns out: higher voltage, smaller current", "s")];
    },
    ac() {
      const X = t => 50 + t * 38, q = fn(t => [X(t), 98 - 66 * Math.sin(t)], 0, 12.6, 120); return [196, L(50, 98, 548, 98, thin) + L(50, 16, 50, 180, thin) + L(50, 32, 540, 32, {...dash, stroke: c(2)}) + L(50, 98 - 46.7, 540, 98 - 46.7, {...dash, stroke: c(4)}) + path(q, 1) + T(546, 28, "peak V₀", "", "end") + T(546, 47, "V rms = V₀ / √2 = 0.707 V₀", "", "end") + T(548, 114, "time", "s", "end") + span(X(0), X(6.283), 186, "") + T(X(3.14), 180, "one period T = 1 / f", "s")];
    },
    lcr() {
      return [190, arrow(110, 98, 150, 0, 4, 5) + arrow(110, 98, 0, -76, 1, 5) + arrow(110, 98, 0, 76, 2, 5) + T(268, 103, "V on R, with I", "", "start") + T(122, 28, "V on L: 90° ahead", "", "start") + T(122, 182, "V on C: 90° behind", "", "start") + ln(390, 40, ["resonance:", "L and C cancel each other", "Z = R, so I is largest", "I and V are in step (0°)"], "", "start", 22) + C(110, 98, 4, {fill: "var(--ink)"})];
    },
    /* chemistry */
    equilibrium() {
      const X = t => 56 + t * 84, k = t => 1 - Math.exp(-t * 1.25); return [196, axes(56, 14, 540, 168, "time", "concentration") + R(X(3), 18, 540 - X(3), 150, {rx: 0, fill: mix(3, 26)}) + path(fn(t => [X(t), 34 + 82 * k(t)], 0, 5.7), 2) + path(fn(t => [X(t), 166 - 82 * k(t)], 0, 5.7), 1) + T(X(.55), 54, "reactants", "", "start") + T(X(.75), 152, "products", "", "start") + T(X(4.4), 42, "equilibrium") + T(X(4.4), 60, "both reactions still run,", "s") + T(X(4.4), 142, "at the same rate", "s")];
    },
    ksp() {
      const p = [[52, 60, "Ag⁺", 1], [96, 44, "Cl⁻", 4], [150, 64, "Ag⁺", 1], [196, 46, "Cl⁻", 4], [74, 98, "Cl⁻", 4], [180, 96, "Ag⁺", 1]];
      return [186, D("M20 12V168H230V12", {stroke: "var(--ink)", "stroke-width": 3}) + R(22, 30, 206, 136, {rx: 0, fill: mix(1, 22)}) + p.map(([x, y, t, n]) => ion(x, y, t, n, 16)).join("") + D("M64 166q14 -34 44 -30q30 -14 52 8q22 2 30 22z", {fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2}) + T(126, 160, "solid AgCl", "flat") + arrow(118, 128, 0, -26, "var(--ink)", 2.6) + arrow(136, 102, 0, 26, "var(--ink)", 2.6) + ln(266, 46, ["AgCl(s) ⇌ Ag⁺ + Cl⁻", "Kₛₚ = [Ag⁺]·[Cl⁻]"], "", "start", 26) + ln(266, 108, ["The solid is left out of Kₛₚ.", "Adding more Cl⁻ (a common ion)", "makes more solid come out."], "s", "start", 18)];
    },
    weakacid() {
      const b = (x, t, u, s) => D(`M${x} 12V140H${x + 220}V12`, {stroke: "var(--ink)", "stroke-width": 3}) + R(x + 2, 26, 216, 112, {rx: 0, fill: mix(1, 20)}) + s + T(x + 110, 160, t) + T(x + 110, 177, u, "s"); const h = (x, y) => ion(x, y, "H⁺", 2, 13), a = (x, y) => ion(x, y, "A⁻", 4, 13), m = (x, y) => C(x + 9, y, 13, {fill: c(4)}) + C(x - 11, y, 11, {fill: c(2)}) + `<text x="${x - 1}" y="${y + 5}" text-anchor="middle" class="light">HA</text>`;
      return [184, b(40, "strong acid: 100% split", "low pH, conducts well", h(70, 48) + a(112, 60) + h(156, 46) + a(200, 58) + h(232, 90) + a(76, 92) + h(118, 108) + a(166, 100) + h(208, 116) + a(238, 50)) + b(320, "weak acid: mostly whole", "Kₐ = [H⁺]·[A⁻] / [HA], small", m(356, 50) + m(412, 62) + m(470, 46) + m(508, 84) + m(360, 104) + m(462, 116) + h(420, 104) + a(520, 120))];
    },
    conjugate() {
      const p = (x, t, u, n) => R(x, 52, 92, 44, {rx: 10, fill: mix(n, 34), stroke: c(n), "stroke-width": 2.4}) + T(x + 46, 80, t, "b flat") + T(x + 46, 116, u, "s");
      return [166, p(24, "HA", "acid", 2) + T(134, 80, "+", "b") + p(154, "B", "base", 1) + T(290, 82, "⇌", "xl") + p(334, "A⁻", "conjugate base", 2) + T(444, 80, "+", "b") + p(464, "HB⁺", "conjugate acid", 1) + D("M70 50C90 14 180 14 198 44", {stroke: c(3), "stroke-width": 4}) + D("M202 50l-11 -6l10 -7z", {fill: c(3)}) + T(134, 18, "gives H⁺") + D("M70 122V146H380V122M200 122V136H510V122", {stroke: "var(--faint)", "stroke-width": 2}) + T(290, 162, "a pair differs by exactly one H⁺", "s")];
    },
    titration() {
      const X = v => 56 + v * 4.6, Y = p => 176 - p * 11.2, s = (lo, hi, mid, b) => fn(v => { const t = (v - 50) / 50; return [X(v), Y(lo + (hi - lo) / (1 + Math.exp(-t * 26)) + b * v / 100)]; }, 0, 104, 160);
      return [206, axes(56, 14, 540, 176, "strong base added", "pH") + [0, 7, 14].map(p => T(48, Y(p) + 5, p, "s", "end")).join("") + L(56, Y(7), 540, Y(7), {...dash, stroke: "var(--faint)"}) + path(s(1, 11.8, 50, .9), 2) + path(s(3.2, 11.6, 50, 1.4).map(([x, y], i) => [x, y - 0]), 1) + C(X(50), Y(6.9), 6, {fill: "var(--mark)", stroke: "var(--ink)", "stroke-width": 2}) + C(X(50), Y(8.1), 6, {fill: "var(--mark)", stroke: "var(--ink)", "stroke-width": 2}) + T(X(50) - 14, Y(9.4), "equivalence point", "", "end") + T(X(57), Y(4.6), "blue: weak acid, above 7 there", "s", "start") + T(X(57), Y(2.9), "red: strong acid, exactly 7 there", "s", "start")];
    },
    buffer() {
      return [158, box(196, 44, 84, 52, 2, ["HA"], "b") + box(300, 44, 84, 52, 1, ["A⁻"], "b") + D("M56 70C110 20 250 -8 330 38", {stroke: c(2), "stroke-width": 4}) + D("M336 44l-13 -3l9 -9z", {fill: c(2)}) + T(30, 92, "acid added: H⁺", "", "start") + T(30, 110, "A⁻ catches it", "s", "start") + D("M524 70C470 134 330 156 246 106", {stroke: c(1), "stroke-width": 4}) + D("M239 100l14 1l-7 11z", {fill: c(1)}) + T(552, 40, "base added: OH⁻", "", "end") + T(552, 58, "HA neutralises it", "s", "end") + T(290, 154, "pH = pKₐ + log([A⁻] / [HA]), so the pH hardly moves", "s")];
    },
    colligative() {
      const X = t => 90 + (t + 12) * 3.1, b = (y, t, f, g, n) => R(X(-12), y, X(114) - X(-12), 30, {rx: 4, fill: "var(--rule)"}) + R(X(f), y, X(g) - X(f), 30, {rx: 0, fill: c(n)}) + T(80, y + 20, t, "", "end") + `<text x="${X(50)}" y="${y + 20}" text-anchor="middle" class="light">liquid</text>`;
      return [172, b(28, "pure", 0, 100, 1) + b(92, "solution", -9, 108, 2) + T(X(0), 20, "0 °C", "s") + T(X(100), 20, "100 °C", "s") + L(X(0), 60, X(0), 92, dash) + L(X(100), 60, X(100), 92, dash) + T(X(0) + 8, 82, "freezes lower", "s", "start") + T(X(100) - 8, 82, "boils higher", "s", "end") + T(290, 146, "ΔT = i·K·m") + T(290, 164, "i = number of particles each formula unit gives", "s")];
    },
    osmosis() {
      let d = ""; for (let i = 1; i < 16; i++) d += C(306 + 112 * (i * .618 % 1), 56 + 110 * (i * .7549 % 1), 5, {fill: c(2)}); for (let i = 0; i < 2; i++) d += C(196 + i * 46, 120 + i * 28, 5, {fill: c(2)});
      return [196, R(152, 92, 136, 84, {rx: 0, fill: mix(1, 50)}) + R(292, 42, 136, 134, {rx: 0, fill: mix(1, 50)}) + d + D("M150 14V178H430V14", {stroke: "var(--ink)", "stroke-width": 3}) + L(290, 20, 290, 178, {"stroke-width": 4, "stroke-dasharray": "7 6"}) + arrow(236, 104, 88, 0, 1, 6) + T(140, 100, "dilute", "", "end") + T(140, 118, "more water", "s", "end") + T(440, 70, "concentrated", "", "start") + T(440, 88, "level rises", "s", "start") + T(290, 14, "membrane: only water passes", "s") + T(440, 140, "π = i·M·R·T", "", "start")];
    },
    catalyst() {
      const f = h => t => { const x = 60 + t * 440, y = 128 + 34 * (1 / (1 + Math.exp(-(t - .62) * 16))) - h * Math.exp(-(((t - .5) / .15) ** 2)); return [x, y]; };
      return [204, axes(52, 12, 540, 182, "progress of the reaction", "energy") + path(fn(f(116), 0, 1, 90), 2) + path(fn(f(58), 0, 1, 90), 1) + L(100, 16.4, 280, 16.4, {...dash, stroke: c(2)}) + L(150, 74.4, 280, 74.4, {...dash, stroke: c(1)}) + arrow(112, 127, 0, -110, 2, 3) + arrow(162, 127, 0, -52, 1, 3) + T(104, 66, "Eₐ", "", "end") + T(172, 104, "Eₐ", "", "start") + T(352, 40, "without catalyst", "", "start") + T(362, 108, "with catalyst: lower Eₐ,", "", "start") + T(362, 124, "same start, same end, same ΔH", "s", "start") + T(66, 146, "reactants", "s", "start") + T(500, 176, "products", "s", "end")];
    },
    rates() {
      const X = e => 56 + e * 58, g = (T0, k) => e => [X(e), 170 - k * e * e * Math.exp(-e * e / T0)], a = g(3.2, 108), b = g(6.4, 46), E = 4.05, sh = f => { const q = fn(f, E, 8.2); return D(`M${r1(X(E))} 170L` + q.map(p => p.map(r1).join(" ")).join("L") + "z", {fill: mix(2, 60)}); };
      return [198, axes(56, 14, 540, 170, "energy of the molecules", "how many") + sh(b) + path(fn(a, 0, 8.2), 1) + path(fn(b, 0, 8.2), 2) + L(X(E), 40, X(E), 170, {...dash, "stroke-width": 2.4}) + T(X(E) + 8, 50, "Eₐ: enough energy to react", "", "start") + T(X(2.5), 34, "cold", "", "start") + T(X(3.35), 118, "hot", "", "start") + T(X(5.1), 118, "hotter, more concentrated or finely", "s", "start") + T(X(5.1), 134, "ground: more useful collisions", "s", "start")];
    },
    /* biology */
    basepair() {
      let s = D("M170 12H410", {stroke: c(5), "stroke-width": 9}) + D("M170 168H410", {stroke: c(5), "stroke-width": 9}); [["A", "T", 2, 2, 4], ["G", "C", 3, 1, 3], ["T", "A", 2, 4, 2], ["C", "G", 3, 3, 1]].forEach(([a, b, h, m, n], i) => { const x = 200 + i * 60; s += R(x - 17, 16, 34, 56, {rx: 4, fill: mix(m, 60)}) + R(x - 17, 108, 34, 56, {rx: 4, fill: mix(n, 60)}); for (let k = 0; k < h; k++) s += L(x - (h - 1) * 5 + k * 10, 74, x - (h - 1) * 5 + k * 10, 106, {"stroke-width": 2.6, "stroke-dasharray": "4 3"}); s += T(x, 50, a, "b flat") + T(x, 143, b, "b flat"); });
      return [186, s + T(158, 18, "5′", "", "end") + T(422, 18, "3′", "", "start") + T(158, 174, "3′", "", "end") + T(422, 174, "5′", "", "start") + ln(446, 66, ["A with T:", "2 hydrogen bonds", "G with C:", "3 hydrogen bonds"], "s", "start", 18) + T(24, 74, "%A = %T", "", "start") + T(24, 96, "%G = %C", "", "start")];
    },
    fork() {
      const st = (d, n, w = 6) => D(d, {stroke: c(n), "stroke-width": w, "stroke-linecap": "round"});
      return [204, st("M40 40H270C320 40 340 84 380 84H540", 5) + st("M40 164H270C320 164 340 112 380 112H540", 5) + [396, 420, 444, 468, 492, 516].map(x => L(x, 88, x, 108, {stroke: "var(--faint)", "stroke-width": 3})).join("") + C(350, 98, 17, {fill: c(3), stroke: "var(--ink)", "stroke-width": 1.6}) + T(372, 60, "helicase opens the helix", "s", "start") + arrow(56, 62, 238, 0, 1, 6) + T(170, 84, "leading strand: in one piece") + arrow(292, 142, -70, 0, 2, 6) + arrow(206, 142, -70, 0, 2, 6) + arrow(120, 142, -70, 0, 2, 6) + T(170, 126, "lagging strand: Okazaki fragments") + T(28, 46, "3′", "", "end") + T(28, 170, "5′", "", "end") + T(44, 66, "5′", "s", "end") + T(300, 67, "3′", "s", "start") + T(556, 90, "5′") + T(556, 118, "3′") + T(290, 196, "new DNA always grows from 5′ to 3′", "s")];
    },
    gel() {
      const l = (x, t, b) => R(x - 18, 18, 36, 9, {rx: 2, fill: "var(--ink)"}) + b.map(y => R(x - 17, y, 34, 6, {rx: 2, fill: c(1)})).join("") + T(x, 202, t, "s");
      return [208, R(120, 10, 290, 176, {rx: 6, fill: mix(1, 20), stroke: c(1), "stroke-width": 2}) + l(156, "ladder", [48, 70, 92, 116, 142, 164]) + l(228, "1", [58, 128]) + l(300, "2", [92, 150]) + l(372, "3", [58, 92, 128, 150]) + C(90, 26, 13, {fill: "#40506f"}) + `<text x="90" y="31" text-anchor="middle" class="light">−</text>` + C(90, 172, 13, {fill: c(2)}) + `<text x="90" y="177" text-anchor="middle" class="light">+</text>` + arrow(90, 48, 0, 104, "var(--ink)", 4) + ln(424, 52, ["large pieces: slow,", "stay near the wells"], "s", "start", 16) + ln(424, 140, ["small pieces: fast,", "travel furthest"], "s", "start", 16) + T(76, 96, "DNA", "", "end") + T(76, 114, "is negative", "s", "end")];
    },
    plasmid() {
      const ring = (x, g) => C(x, 70, 36, {stroke: c(1), "stroke-width": 8}) + (g ? D(`M${x - 25} 44A36 36 0 0 1 ${x + 25} 44`, {stroke: c(2), "stroke-width": 9}) : "");
      return [158, ring(62, 0) + T(62, 128, "plasmid", "s") + D("M54 30l16 10M70 30l-16 10", {stroke: "var(--ink)", "stroke-width": 2.4}) + T(118, 76, "+", "b") + L(136, 70, 196, 70, {stroke: c(2), "stroke-width": 9}) + T(166, 128, "wanted gene", "s") + arrow(212, 70, 44, 0, "var(--ink)", 4) + T(234, 56, "ligase", "s") + ring(306, 1) + T(306, 128, "recombinant", "s") + arrow(356, 70, 40, 0, "var(--ink)", 4) + R(408, 32, 158, 76, {rx: 38, fill: mix(4, 24), stroke: c(4), "stroke-width": 3}) + C(452, 70, 17, {stroke: c(1), "stroke-width": 5}) + D("M440 58A17 17 0 0 1 464 58", {stroke: c(2), "stroke-width": 6}) + D("M490 58q14 -12 26 2t22 6q-2 18 -20 16t-28 -4z", {stroke: c(5), "stroke-width": 3}) + T(487, 128, "bacterium copies it", "s") + T(290, 152, "the same restriction enzyme cuts both, so the sticky ends fit", "s")];
    },
    mitosis() {
      const ch = (x, y, n, a = 0) => `<g transform="translate(${x} ${y}) rotate(${a})">` + D("M-6 -11L6 11M6 -11L-6 11", {stroke: c(n), "stroke-width": 5, "stroke-linecap": "round"}) + "</g>", v = (x, y, n, d) => D(`M${x - 7} ${y + 8 * d}L${x} ${y}L${x + 7} ${y + 8 * d}`, {stroke: c(n), "stroke-width": 4.6, "stroke-linecap": "round", "stroke-linejoin": "round"}), cell = x => C(x, 62, 50, {fill: mix(4, 14), stroke: c(4), "stroke-width": 2.6}), sp = x => [-24, -8, 8, 24].map(k => D(`M${x} 14Q${x + k * 1.5} 62 ${x} 110`, {stroke: "var(--faint)", "stroke-width": 1.2})).join("");
      const at = [74, 218, 362, 506]; return [160, cell(74) + C(74, 62, 34, {stroke: "var(--faint)", "stroke-width": 2, "stroke-dasharray": "5 5"}) + ch(60, 50, 1, 20) + ch(88, 58, 2, -30) + ch(64, 78, 2, 60) + ch(86, 82, 1, 10) + cell(218) + sp(218) + [[-30, 1], [-10, 2], [10, 1], [30, 2]].map(([d, n]) => ch(218 + d, 62, n)).join("") + cell(362) + sp(362) + [[-24, 1], [-8, 2], [8, 1], [24, 2]].map(([d, n]) => v(362 + d, 34, n, 1) + v(362 + d, 90, n, -1)).join("") + `<ellipse cx="506" cy="36" rx="40" ry="26" fill="${mix(4, 14)}" stroke="${c(4)}" stroke-width="2.6"/><ellipse cx="506" cy="88" rx="40" ry="26" fill="${mix(4, 14)}" stroke="${c(4)}" stroke-width="2.6"/>` + [36, 88].map(y => [[-18, 1], [-6, 2], [6, 1], [18, 2]].map(([d, n]) => L(506 + d, y - 8, 506 + d, y + 8, {stroke: c(n), "stroke-width": 4.6, "stroke-linecap": "round"})).join("")).join("") + ["prophase", "metaphase", "anaphase", "telophase"].map((t, i) => T(at[i], 134, t)).join("") + ["chromosomes thicken", "line up in the middle", "copies pulled apart", "2 identical cells"].map((t, i) => T(at[i], 151, t, "s")).join("")];
    },
    meiosis() {
      const x2 = (x, y, a, b) => D(`M${x - 5} ${y - 13}L${x + 3} ${y + 13}`, {stroke: c(a), "stroke-width": 5, "stroke-linecap": "round"}) + D(`M${x + 5} ${y - 13}L${x + 1} ${y}`, {stroke: c(a), "stroke-width": 5, "stroke-linecap": "round"}) + D(`M${x + 1} ${y}L${x - 5} ${y + 13}`, {stroke: c(b), "stroke-width": 5, "stroke-linecap": "round"}), cell = (x, y, r) => C(x, y, r, {fill: mix(4, 14), stroke: c(4), "stroke-width": 2.6}), one = (x, y, a, b) => L(x, y - 12, x, y, {stroke: c(a), "stroke-width": 5, "stroke-linecap": "round"}) + L(x, y, x, y + 12, {stroke: c(b), "stroke-width": 5, "stroke-linecap": "round"});
      return [204, cell(78, 92, 44) + x2(62, 92, 1, 2) + x2(94, 92, 2, 1) + T(78, 154, "2n: a matching pair") + T(78, 171, "swaps pieces", "s") + arrow(130, 76, 72, -22, "var(--ink)", 3.4) + arrow(130, 108, 72, 22, "var(--ink)", 3.4) + cell(246, 48, 32) + cell(246, 136, 32) + x2(246, 48, 1, 2) + x2(246, 136, 2, 1) + T(246, 186, "meiosis I: pairs separate") + arrow(286, 40, 74, -10, "var(--ink)", 3) + arrow(286, 56, 74, 14, "var(--ink)", 3) + arrow(286, 128, 74, -6, "var(--ink)", 3) + arrow(286, 146, 74, 18, "var(--ink)", 3) + [[24, 1, 1], [72, 1, 2], [120, 2, 2], [168, 2, 1]].map(([y, a, b]) => cell(388, y, 21) + one(388, y, a, b)).join("") + T(424, 74, "meiosis II:", "", "start") + T(424, 91, "copies separate", "", "start") + T(424, 112, "4 cells with n each,", "s", "start") + T(424, 128, "all different", "s", "start")];
    },
    gametes() {
      const o = (x, y, r, t, n) => C(x, y, r, {fill: mix(n, 40), stroke: c(n), "stroke-width": 2.4}) + T(x, y + 5, t, "flat"), l = (a, b, x, y) => L(a, b, x, y, {stroke: "var(--faint)", "stroke-width": 2}), sp = x => C(x, 160, 8, {fill: c(1)}) + D(`M${x} 168q6 10 0 20t0 14`, {stroke: c(1), "stroke-width": 2.6});
      return [222, l(140, 36, 90, 90) + l(140, 36, 190, 90) + [[90, 60], [90, 112], [190, 164], [190, 216]].map(([a, b]) => l(a, 100, b, 152)).join("") + o(140, 28, 22, "2n", 1) + o(90, 94, 18, "n", 1) + o(190, 94, 18, "n", 1) + [60, 112, 164, 216].map(sp).join("") + T(140, 218, "testis: 4 sperm") + L(290, 12, 290, 208, thin) + l(430, 36, 390, 94) + l(430, 36, 500, 92) + l(390, 100, 364, 160) + l(390, 100, 444, 160) + l(500, 92, 484, 158) + l(500, 92, 520, 158) + o(430, 30, 26, "2n", 2) + o(390, 96, 24, "n", 2) + o(500, 92, 9, "", 2) + o(364, 164, 27, "egg", 2) + [444, 484, 520].map(x => o(x, 160, 9, "", 2)).join("") + T(430, 218, "ovary: 1 egg + 3 polar bodies") + T(536, 96, "polar body", "s", "middle").replace(/536/, "544")];
    },
    ovulation() {
      const X = d => 50 + d * 17.4, g = (d, m, s, h) => h * Math.exp(-(((d - m) / s) ** 2)); return [212, axes(50, 12, 540, 172, "", "") + R(X(13.4), 14, X(14.9) - X(13.4), 158, {rx: 0, fill: mix(3, 34)}) + path(fn(d => [X(d), 166 - g(d, 12.3, 3.2, 92) - g(d, 21, 4, 58)], 0, 28, 90), 4) + path(fn(d => [X(d), 164 - 10 - g(d, 14, .9, 132)], 0, 28, 140), 2) + path(fn(d => [X(d), 168 - g(d, 21, 4.2, 122)], 0, 28, 90), 5) + [1, 7, 14, 21, 28].map(d => T(X(d), 188, d, "s")).join("") + T(X(14) + 10, 24, "LH peak: ovulation", "", "start") + T(X(8.6), 82, "estrogen", "", "end") + T(X(23.4), 56, "progesterone", "", "start") + T(X(6.5), 206, "follicle grows", "s") + T(X(21), 206, "corpus luteum works", "s") + T(546, 188, "day", "s", "end").replace(/546/, "566")];
    },
    selection() {
      const g = (m, s, h) => t => h * Math.exp(-(((t - m) / s) ** 2)), b = (x, t, u, f) => { const X = v => x + v * 160, Y = v => 116 - v * 92; return L(x, 116, x + 160, 116, {"stroke-width": 2}) + path(fn(v => [X(v), Y(g(.5, .2, .78)(v))], 0, 1), "var(--faint)", 2.4, {"stroke-dasharray": "5 5"}) + path(fn(v => [X(v), Y(f(v))], 0, 1), 1, 4) + T(x + 80, 138, t) + T(x + 80, 155, u, "s"); };
      return [178, b(20, "directional", "one extreme wins", g(.72, .18, .9)) + b(210, "stabilizing", "the middle wins", g(.5, .11, 1)) + b(400, "disruptive", "both extremes win", v => g(.22, .11, .82)(v) + g(.78, .11, .82)(v)) + T(290, 174, "dashed: before,  blue: after,  across: the trait from low to high", "s")];
    },
    natural() {
      const bug = (x, y, f) => `<g transform="translate(${x} ${y})">` + D("M-13 -5h26M-13 1h26M-12 7h24", {stroke: "var(--ink)", "stroke-width": 1.4}) + `<ellipse cx="0" cy="1" rx="9" ry="12" fill="${f}" stroke="var(--ink)" stroke-width="1.4"/>` + C(0, -12, 4.4, {fill: "var(--ink)"}) + "</g>", G1 = "#3fae5f", B1 = "#9a6a35", pan = (x, q) => R(x, 12, 164, 104, {rx: 6, fill: "#d9bd92"}) + q.map((k, i) => bug(x + 26 + (i % 4) * 37, 42 + Math.floor(i / 4) * 46, k ? G1 : B1)).join("");
      return [164, pan(10, [1, 0, 1, 1, 0, 1, 1, 0]) + arrow(180, 64, 24, 0, "var(--ink)", 4) + pan(208, [1, 0, 1, 1, 0, 1, 1, 0]) + [0, 2, 5].map(i => { const x = 208 + 26 + (i % 4) * 37, y = 42 + Math.floor(i / 4) * 46; return D(`M${x - 15} ${y - 15}l30 30M${x + 15} ${y - 15}l-30 30`, {stroke: c(2), "stroke-width": 4}); }).join("") + arrow(378, 64, 24, 0, "var(--ink)", 4) + pan(406, [0, 0, 1, 0, 0, 0, 0, 0]) + T(92, 138, "they already differ") + T(290, 138, "birds see the green ones") + T(488, 138, "brown ones breed more") + T(290, 158, "the group changes over generations; a single beetle does not", "s")];
    },
    strata() {
      const y = [12, 54, 96, 138], f = ["#e2cfa2", "#c9a873", "#a98659", "#8b7a6b"]; let s = y.map((v, i) => R(60, v, 330, 42, {rx: 0, fill: f[i]})).join("");
      s += D("M96 42q18 -20 40 0M106 42v-8M126 42v-8M136 34h12", {stroke: "#4a3a28", "stroke-width": 3}) + D("M210 75q22 -16 44 0q-22 16 -44 0zM254 75l14 -9v18z", {fill: "#4a3a28"}) + D("M300 117a12 12 0 1 1 12 12a8 8 0 1 1 4 -14", {stroke: "#3c2f20", "stroke-width": 3.4}) + `<ellipse cx="140" cy="159" rx="22" ry="13" fill="#4a3f38"/>` + D("M126 150v18M134 147v24M142 146v26M150 148v22", {stroke: "#8b7a6b", "stroke-width": 1.8});
      return [190, s + arrow(424, 172, 0, -150, "var(--ink)", 4) + T(440, 32, "youngest layer", "", "start") + T(440, 172, "oldest layer", "", "start") + T(440, 98, "time", "s", "start")];
    },
    cladogram() {
      const l = (a, b, x, y) => L(a, b, x, y, {"stroke-width": 3.4, "stroke-linecap": "square"}), y = [24, 60, 96, 132, 168], tk = (x, v, t) => R(x - 3, v - 9, 6, 18, {rx: 1, fill: c(2)}) + T(x, v - 14, t, "s");
      return [194, l(24, 134, 70, 134) + l(70, 100, 70, 168) + l(70, 168, 430, 168) + l(70, 100, 170, 100) + l(170, 69, 170, 132) + l(170, 132, 430, 132) + l(170, 69, 270, 69) + l(270, 42, 270, 96) + l(270, 96, 430, 96) + l(270, 42, 370, 42) + l(370, 24, 370, 60) + l(370, 60, 430, 60) + l(370, 24, 430, 24) + ["mouse", "lizard", "frog", "shark", "lamprey"].map((t, i) => T(442, y[i] + 5, t, "", "start")).join("") + tk(120, 100, "jaws") + tk(220, 69, "four limbs") + tk(320, 42, "amniotic egg") + tk(400, 24, "").replace(/<text.*$/, "") + T(404, 12, "hair", "s") + C(370, 42, 6, {fill: "var(--mark)", stroke: "var(--ink)", "stroke-width": 2}) + T(24, 188, "a fork = the last common ancestor; closer forks = closer relatives", "s", "start")];
    },
    ranks() {
      const q = [["domain", "Eukarya"], ["kingdom", "Animalia"], ["phylum", "Chordata"], ["class", "Mammalia"], ["order", "Primates"], ["family", "Hominidae"], ["genus", "Homo"], ["species", "Homo sapiens"]]; return [210, q.map(([a, b], i) => { const w = 420 - i * 46; return R(210 - w / 2 + 10, 6 + i * 25, w, 22, {rx: 4, fill: mix([1, 5, 2, 3, 4, 1, 5, 2][i], 52)}) + T(220, 22 + i * 25, a, "flat") + T(446, 22 + i * 25, b, "s", "start"); }).join("")];
    },
    mendel() { return make.punnett({top: ["A", "a"], side: ["A", "a"], cells: [["AA", "Aa"], ["Aa", "aa"]], cls: [[1, 1], [1, 2]], legend: [["shows A", 3, 1], ["shows a", 1, 2]]}); },
    nondisjunction() {
      const k = (x, y, n) => L(x, y - 10, x, y + 10, {stroke: c(n), "stroke-width": 5.4, "stroke-linecap": "round"}), cell = (x, y, r, n) => C(x, y, r, {fill: mix(n, 20), stroke: c(n), "stroke-width": 2.6});
      return [176, cell(80, 78, 40, 4) + k(72, 78, 1) + k(88, 78, 2) + T(80, 140, "a pair should split,") + T(80, 157, "but stays together", "s") + arrow(128, 64, 66, -18, "var(--ink)", 3.4) + arrow(128, 92, 66, 24, "var(--ink)", 3.4) + cell(230, 40, 27, 2) + k(223, 40, 1) + k(238, 40, 2) + cell(230, 122, 27, 2) + T(268, 45, "n + 1", "", "start") + T(268, 127, "n − 1", "", "start") + arrow(326, 40, 50, 0, "var(--ink)", 3.4) + arrow(326, 122, 50, 0, "var(--ink)", 3.4) + T(388, 36, "trisomy: 3 copies", "", "start") + T(388, 53, "chromosome 21: Down syndrome", "s", "start") + T(388, 118, "monosomy: 1 copy", "", "start") + T(388, 135, "one X only: Turner syndrome", "s", "start")];
    },
    speciation() {
      const f = (x, y, n, k) => D(`M${x - 13} ${y}q13 -${10 + k} 26 0q-13 ${10 + k} -26 0zM${x + 13} ${y}l9 -7v14z`, {fill: c(n)}), P = [[24, 28], [66, 44], [112, 26], [38, 78], [92, 86], [130, 62]], b = (x, s, t, u) => R(x, 10, 164, 106, {rx: 6, fill: mix(4, 18)}) + s + T(x + 82, 136, t) + T(x + 82, 153, u, "s");
      return [162, b(10, P.map(([a, y]) => f(18 + a, y + 4, 1, 0)).join(""), "one species", "they breed together") + arrow(180, 62, 24, 0, "var(--ink)", 4) + b(208, D("M280 10H300L290 60L302 116H280L270 60z", {fill: "#8b7a6b"}) + f(236, 34, 1, 0) + f(240, 74, 1, 0) + f(228, 98, 1, 0) + f(328, 30, 1, 0) + f(342, 62, 1, 0) + f(326, 94, 1, 0), "a barrier splits them", "no genes are exchanged") + arrow(378, 62, 24, 0, "var(--ink)", 4) + b(406, D("M478 10H498L488 60L500 116H478L468 60z", {fill: "#8b7a6b"}) + f(434, 34, 1, 0) + f(438, 74, 1, 0) + f(426, 98, 1, 0) + f(528, 30, 2, 7) + f(540, 62, 2, 7) + f(524, 94, 2, 7), "two species", "they no longer breed")];
    },
    drift() {
      const Q = [1, 1, 2, 1, 3, 1, 1, 2, 1, 3, 1, 1], pan = (x, q, t, u) => R(x, 12, 150, 100, {rx: 8, fill: "var(--paper)", stroke: "var(--ink)", "stroke-width": 2}) + q.map((n, i) => C(x + 24 + (i % 4) * 34, 32 + Math.floor(i / 4) * 30, 10, {fill: c(n)})).join("") + T(x + 75, 132, t) + T(x + 75, 149, u, "s");
      return [160, pan(8, Q, "large population", "many alleles") + arrow(164, 62, 44, 0, 2, 5) + T(186, 48, "disaster", "s") + pan(214, [2, 2, 1], "a few survive", "by chance, not by fitness") + arrow(370, 62, 44, 0, "var(--ink)", 5) + pan(420, [2, 1, 2, 2, 2, 1, 2, 2, 2, 2, 1, 2], "new population", "less variety")];
    },
    hardy() {
      const x = 60, y = 24, w = 164, p = .6, k = w * p; return [204, R(x, y, k, k, {rx: 0, fill: mix(1, 58)}) + R(x + k, y, w - k, k, {rx: 0, fill: mix(3, 50)}) + R(x, y + k, k, w - k, {rx: 0, fill: mix(3, 50)}) + R(x + k, y + k, w - k, w - k, {rx: 0, fill: mix(2, 58)}) + T(x + k / 2, y + k / 2 + 6, "p²", "b flat") + T(x + k + (w - k) / 2, y + k / 2 + 6, "pq", "b flat") + T(x + k / 2, y + k + (w - k) / 2 + 6, "pq", "b flat") + T(x + k + (w - k) / 2, y + k + (w - k) / 2 + 6, "q²", "b flat") + T(x + k / 2, 17, "p (allele A)", "s") + T(x + k + (w - k) / 2, 17, "q (a)", "s") + ln(262, 54, ["p + q = 1", "p² + 2pq + q² = 1"], "b", "start", 28) + ln(262, 116, ["p² = AA,  2pq = Aa,  q² = aa", "Start from the recessive ones: q = √(share of aa).", "Only without selection, mutation, migration or drift."], "s", "start", 19)];
    },
    foodchain() {
      const q = [["plankton", 1], ["small fish", 3], ["large fish", 8], ["bird of prey", 20]]; let s = ""; q.forEach(([t, n], i) => { const w = 330 - i * 78, y = 150 - i * 46; s += D(`M${200 - w / 2} ${y + 40}L${200 - w / 2 + 34} ${y}H${200 + w / 2 - 34}L${200 + w / 2} ${y + 40}z`, {fill: mix([4, 1, 5, 3][i], 40)}); for (let k = 0; k < n; k++) { const m = Math.max(1, Math.ceil(n / (n > 9 ? 4 : 2))), c0 = k % m, r0 = Math.floor(k / m); s += C(200 - (m - 1) * 6 + c0 * 12, y + 10 + r0 * 9 - (n > 9 ? 3 : 0), 3.2, {fill: c(2)}); } s += T(384, y + 26, t, "", "start"); }); return [200, s + T(500, 38, "most poison", "s", "start") + T(480, 176, "least poison", "s", "start")];
    },
    /* mathematics */
    permcomb() {
      const w = (x, y, a, n) => R(x, y, 44, 26, {rx: 6, fill: mix(n, 36), stroke: c(n), "stroke-width": 1.8}) + T(x + 22, y + 19, a, "flat"); return [168, T(145, 20, "order matters: AB ≠ BA") + ["AB", "AC", "BC", "BA", "CA", "CB"].map((a, i) => w(64 + (i % 3) * 56, 34 + Math.floor(i / 3) * 36, a, i % 3 + 1)).join("") + T(145, 126, "permutations: ₃P₂ = 6") + T(145, 146, "₍ₙ₎P₍ᵣ₎ = n! / (n − r)!".replace("₍ₙ₎P₍ᵣ₎", "ₙPᵣ"), "s") + L(290, 10, 290, 156, thin) + T(435, 20, "order does not matter") + ["AB", "AC", "BC"].map((a, i) => w(354 + i * 56, 52, a, i + 1)).join("") + T(435, 126, "combinations: ₃C₂ = 3") + T(435, 146, "ₙCᵣ = n! / (r!·(n − r)!)", "s")];
    },
    union() {
      return [176, C(210, 84, 70, {fill: mix(1, 50), "fill-opacity": .8, stroke: c(1), "stroke-width": 2.6}) + C(300, 84, 70, {fill: mix(2, 50), "fill-opacity": .7, stroke: c(2), "stroke-width": 2.6}) + T(180, 90, "A", "b flat") + T(330, 90, "B", "b flat") + T(255, 88, "both", "flat") + ln(396, 50, ["P(A or B) =", "P(A) + P(B) − P(both)"], "", "start", 20) + ln(396, 108, ["never together: P(both) = 0", "independent:", "P(both) = P(A)·P(B)"], "s", "start", 18) + T(255, 172, "the middle is counted twice, so take it away once", "s")];
    },
    inverse() {
      const X = x => 170 + x * 26, Y = y => 118 - y * 26; return [212, L(X(-4), Y(0), X(4.4), Y(0), thin) + L(X(0), Y(-3.4), X(0), Y(4.1), thin) + L(X(-3.2), Y(-3.2), X(4), Y(4), {...dash, stroke: "var(--faint)"}) + path(fn(t => [X(t), Y(2 ** t)], -4, 2, 60), 1) + path(fn(t => [X(2 ** t), Y(t)], -3.3, 2, 60), 2) + C(X(1), Y(2), 5.5, {fill: c(1)}) + C(X(2), Y(1), 5.5, {fill: c(2)}) + L(X(1), Y(2), X(2), Y(1), {"stroke-dasharray": "3 4", "stroke-width": 1.8}) + T(X(1) - 10, Y(2) - 4, "(1, 2)", "s", "end") + T(X(2) + 10, Y(1) + 14, "(2, 1)", "s", "start") + T(X(4) + 6, Y(4) + 4, "y = x", "s", "start") + T(X(2) - 14, Y(4) + 4, "f", "b", "end") + T(X(4) + 10, Y(2) + 6, "f⁻¹", "b", "start") + ln(336, 104, ["swap x and y, then solve for y", "f has an inverse only if every", "horizontal line meets it once"], "s", "start", 20)];
    },
    symmetry() {
      const pl = (x, f, n, t, u) => { const X = v => x + v * 40, Y = v => 84 - v * 30; return L(X(-2.6), Y(0), X(2.6), Y(0), thin) + L(X(0), Y(-2.2), X(0), Y(2.3), thin) + path(fn(v => [X(v), Y(f(v))], -2.1, 2.1), n) + T(x, 172, t) + T(x, 189, u, "s"); };
      return [196, pl(150, v => v * v / 2, 1, "even: f(−x) = f(x)", "mirror image in the y-axis") + pl(430, v => v ** 3 / 4.6, 2, "odd: f(−x) = −f(x)", "same after half a turn")];
    },
    pascal0() { return [182, [[1], [1, 1], [1, 2, 1], [1, 3, 3, 1], [1, 4, 6, 4, 1]].map((r, j) => r.map((v, i) => { const x = 170 + (i - j / 2) * 52, y = 22 + j * 34; return R(x - 19, y - 14, 38, 27, {rx: 6, fill: mix(j % 5 + 1, 34)}) + T(x, y + 5, v, "flat"); }).join("")).join("") + ln(326, 48, ["(a + b)ⁿ:", "term r + 1 = ₙCᵣ · aⁿ⁻ʳ · bʳ"], "", "start", 24) + ln(326, 106, ["row n gives the coefficients", "each number = the two above it added", "n + 1 terms, powers add up to n"], "s", "start", 20)]; },
  };

  return p => {
    const later = [], [h, body] = make[p.type](p, later), box = document.createElement("div");
    box.innerHTML = `<svg class="pic" viewBox="0 0 ${W} ${Math.round(h)}" role="img" aria-label="${esc(p.caption || "Picture of the problem")}">${body}</svg>`; const svg = box.firstChild; later.forEach(f => f(svg)); return svg;
  };
})();

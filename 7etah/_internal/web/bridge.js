/* Page <-> program. The page queues a message and changes its title; the program notices and collects the queue.
   Answers and events come back through __ret and __push. No network, no ports. */
(() => {
  let n = 0, id = Math.floor(Math.random() * 1e9); const q = [], wait = {}, heard = [];
  window.__take = () => JSON.stringify(q.splice(0));
  window.__ret = (i, r) => { const f = wait[i]; delete wait[i]; if (f) f(r); };
  window.__push = list => { for (const [k, p] of list) for (const f of heard) f(k, p); };
  const push = {connect: f => heard.push(f)};
  window.StudyAPI = new Proxy({}, {get: (_, m) => m === "push" ? push : m === "then" ? undefined : (...a) => {
    const f = typeof a[a.length - 1] === "function" ? a.pop() : null, i = ++id;
    wait[i] = r => f && f(r); q.push({i, m, a}); document.title = "7etah " + (++n);
  }});
})();

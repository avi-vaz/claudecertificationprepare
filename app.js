(() => {
  const ALL = window.QUESTIONS;
  const KEY = "ccdvf-quiz-progress-v1";
  const app = document.getElementById("app");
  const homeBtn = document.getElementById("homeBtn");
  let progress = {};
  try { progress = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) {}
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(progress)); } catch (e) {} };

  const domains = [...new Set(ALL.map(q => q.domain))];
  let st = { list: [], i: 0, sel: new Set(), done: false };

  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const render = fn => { app.replaceChildren(); fn(); window.scrollTo(0, 0); };

  function home() {
    homeBtn.hidden = true;
    render(() => {
      const total = ALL.length, answered = ALL.filter(q => progress[q.id]).length, right = ALL.filter(q => progress[q.id]?.ok).length;
      const intro = el("div", "card");
      intro.append(el("b", null, `${total} questions across ${domains.length} domains`),
        el("div", "meta", `Answered ${answered} · Correct ${right}`));
      const reset = el("button", "link", "Reset progress");
      reset.onclick = () => { if (confirm("Clear all saved progress?")) { progress = {}; save(); home(); } };
      intro.append(reset);
      app.append(intro);
      const box = el("div", "domains");
      domains.forEach(d => {
        const qs = ALL.filter(q => q.domain === d), a = qs.filter(q => progress[q.id]).length, r = qs.filter(q => progress[q.id]?.ok).length;
        const b = el("button", "card domain");
        b.append(el("b", null, d), el("span", "meta", `${qs.length} questions · ${a} answered · ${r} correct`));
        const bar = el("div", "bar"), fill = el("i"); fill.style.width = (100 * a / qs.length) + "%"; bar.append(fill); b.append(bar);
        b.onclick = () => start(d);
        box.append(b);
      });
      app.append(box);
    });
  }

  function start(d) {
    st = { domain: d, list: ALL.filter(q => q.domain === d), i: 0, sel: new Set(), done: false };
    const first = st.list.findIndex(q => !progress[q.id]);
    st.i = first < 0 ? 0 : first;
    question();
  }

  function question() {
    homeBtn.hidden = false;
    const q = st.list[st.i];
    st.sel = new Set(); st.done = false;
    const multi = q.type === "multi", need = q.correct.length;
    render(() => {
      const c = el("div", "card");
      const top = el("div", "top");
      top.append(el("span", "meta", `${st.domain} · Question ${st.i + 1} of ${st.list.length}`),
        el("span", "badge", `${q.sourceLabel} · ${q.ref}`));
      c.append(top, el("div", "q", q.question),
        el("div", "hint", multi ? `Select ${need} answers` : "Select one answer"));
      const btns = {};
      Object.entries(q.options).forEach(([k, t]) => {
        const b = el("button", "opt"); b.append(el("span", "k", k + "."), el("span", null, t));
        b.onclick = () => {
          if (st.done) return;
          if (multi) { st.sel.has(k) ? st.sel.delete(k) : st.sel.add(k); }
          else { st.sel = new Set([k]); }
          Object.entries(btns).forEach(([kk, bb]) => bb.classList.toggle("sel", st.sel.has(kk)));
          validate.disabled = multi ? st.sel.size !== need : st.sel.size !== 1;
        };
        btns[k] = b; c.append(b);
      });
      const result = el("div");
      const validate = el("button", "primary", "Validate"); validate.disabled = true;
      const prev = el("button", null, "← Previous"); prev.disabled = st.i === 0;
      prev.onclick = () => { st.i--; question(); };
      const next = el("button", "primary", st.i === st.list.length - 1 ? "Finish" : "Next →"); next.hidden = true;
      next.onclick = () => { if (st.i === st.list.length - 1) summary(); else { st.i++; question(); } };
      validate.onclick = () => {
        st.done = true; validate.hidden = true; next.hidden = false;
        const ok = st.sel.size === need && [...st.sel].every(k => q.correct.includes(k));
        progress[q.id] = { ok, picked: [...st.sel] }; save();
        Object.entries(btns).forEach(([k, b]) => {
          b.classList.remove("sel");
          if (st.sel.has(k)) b.classList.add(q.correct.includes(k) ? "right" : "wrong");
          else if (q.correct.includes(k)) b.classList.add("missed");
        });
        result.append(el("div", "verdict " + (ok ? "ok" : "bad"),
          ok ? "✓ Correct" : `✗ Incorrect — correct answer: ${q.correct.join(", ")}`));
        if (q.sourceNote) result.append(el("div", "note", "⚠ " + q.sourceNote));
        const block = (title, text) => { const d = el("div", "exp"); d.append(el("h4", null, title), el("p", null, text)); result.append(d); };
        block("Explanation (from your document)", q.explanation);
        if (q.whyNot) block("Why not the others (from your document)", q.whyNot);
        if (q.goDeeper) block("Go deeper (supplementary — not from your document)", q.goDeeper);
      };
      const actions = el("div", "actions"); actions.append(prev, validate, next);
      c.append(result, actions);
      app.append(c);
    });
  }

  function summary() {
    const a = st.list.filter(q => progress[q.id]), r = a.filter(q => progress[q.id].ok).length;
    render(() => {
      const c = el("div", "card");
      c.append(el("b", null, `${st.domain} — finished`), el("div", "q", `Score: ${r} / ${st.list.length}`),
        el("div", "meta", `${a.length} answered`));
      const row = el("div", "row");
      const again = el("button", "primary", "Retry this domain");
      again.onclick = () => { st.list.forEach(q => delete progress[q.id]); save(); start(st.domain); };
      const wrong = el("button", null, "Review wrong answers");
      const missed = st.list.filter(q => !progress[q.id]?.ok);
      wrong.disabled = !missed.length;
      wrong.onclick = () => { st.list = missed; st.i = 0; question(); };
      const back = el("button", null, "All domains"); back.onclick = home;
      row.append(again, wrong, back); c.append(row); app.append(c);
    });
  }

  homeBtn.onclick = home;
  home();
})();

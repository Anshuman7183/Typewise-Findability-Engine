// The Brands section of the main page: for one question, how many answers named each brand.

import { LANGUAGES, calm, day, el } from "./shared.js";

export const brandLink = (id) => `brand.html?b=${encodeURIComponent(id)}`;
export const answersText = (n, of) => `${n} of ${of} answers`;
export const daysText = (first, last) => (day(first) === day(last) ? `on ${day(first)}` : `from ${day(first)} to ${day(last)}`);
export const capital = (text) => text[0].toUpperCase() + text.slice(1);

export async function loadBrands() {
  const reply = await fetch("brands.json").catch(() => null);
  return reply && reply.ok ? reply.json() : null;
}

// One bar. Its full length is every answer in that language, with a gap between the answers.
function bar(language, n, of) {
  return el("span", { class: "bar-line" },
    el("span", { class: "bar-label" }, LANGUAGES[language]),
    el("span", { class: "track", "aria-hidden": "true", style: `--answers:${of}` },
      el("span", { class: `fill ${language}`, style: `--share:${of ? n / of : 0}` })),
    el("span", { class: "bar-count" }, `${n} of ${of}`));
}

export async function startBrands() {
  const area = document.getElementById("brands-area");
  const data = await loadBrands();
  if (!data || !data.questions.length) {
    area.append(el("p", { class: "brands-empty" }, data ? "Brands appear here once a question has all its answers."
      : "The brand counts could not be loaded."));
    return;
  }
  const list = el("ol", { class: "brand-bars" });
  const about = el("p", { class: "brands-about", role: "status" });
  const after = el("div", { class: "brands-after small" });
  const switches = el("div", { class: "switch", role: "group", "aria-label": "Which AI's answers" });
  const select = el("select", { id: "brands-question", onchange: () => choose(select.value) },
    data.questions.map((q) => el("option", { value: q.id }, capital(q.name))));
  let question, source = null; // null means the answers of every AI

  function choose(id) {
    question = data.questions.find((q) => q.id === id);
    const asked = Object.keys(question.answers.sources);
    if (!asked.includes(source)) source = null;
    switches.replaceChildren(...[null, ...asked].map((s) => el("button", {
      "aria-pressed": String(s === source),
      onclick: (event) => {
        source = s;
        for (const b of switches.children) b.setAttribute("aria-pressed", String(b === event.currentTarget));
        show();
      },
    }, s ? data.sources[s].label : "All answers")));
    show();
  }

  // The counts of a brand, or of the question itself, for the chosen AI.
  function part(counts) {
    if (!source) return counts;
    const own = counts.sources[source];
    return { ...own, total: own.en + own.hinglish };
  }

  function show() {
    const of = part(question.answers);
    const rows = question.brands.map((b) => ({ ...b, now: part(b) })).filter((b) => b.now.total);
    rows.sort((a, b) => b.now.total - a.now.total); // a stable sort: equal counts stay in the order of the alphabet
    about.textContent = `${of.total} answers to “${question.text.en.split("?")[0]}?” asked ${daysText(question.first, question.last)}. ` +
      "Each block in a bar is one answer.";
    list.classList.remove("grown");
    list.replaceChildren(...rows.map((b, i) => el("li", { style: `--row:${i}` },
      el("a", { href: brandLink(b.id) },
        el("span", { class: "brand-name" }, b.name),
        el("span", { class: "brand-total" }, el("b", {}, `${b.now.total} of ${of.total}`), " answers"),
        el("span", { class: "bars" }, Object.keys(LANGUAGES).map((lang) => bar(lang, b.now[lang], of[lang])))))));
    after.replaceChildren(...[
      question.unrecognised.length > 0 && el("p", {}, "Brand not recognised by our list: " + question.unrecognised.map((u) =>
        `${u.product} (${answersText(u.total, question.answers.total)})`).join(", ") + "."),
      el("p", {}, "This is what these AI models answered on these dates. It does not say which brand is better or sells more. " +
        "Equal counts are in alphabetical order."),
    ].filter(Boolean));
    if (calm()) list.classList.add("grown");
    else requestAnimationFrame(() => requestAnimationFrame(() => seen && list.classList.add("grown")));
  }

  // The bars grow when they are on the screen.
  let seen = false;
  new IntersectionObserver((entries, watcher) => {
    if (!entries.some((e) => e.isIntersecting)) return;
    watcher.disconnect();
    seen = true;
    list.classList.add("grown");
  }, { rootMargin: "0px 0px -15% 0px" }).observe(list);

  area.append(el("div", { class: "field" }, el("label", { for: "brands-question" }, "Pick a question"), select),
    switches, about, list, after);
  choose(data.questions[0].id);
}

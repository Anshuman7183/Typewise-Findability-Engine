// The raw answers, English next to Hinglish.

import { LANGUAGES, day, el } from "./shared.js";

// Bold text only; everything else stays as the AI wrote it.
function inline(text) {
  return text.split(/(\*\*[^*]+\*\*)/).map((part) =>
    part.startsWith("**") && part.endsWith("**") && part.length > 4 ? el("b", {}, part.slice(2, -2)) : part);
}

// Shows the simple Markdown the AIs use: headings, lists, tables and bold.
export function formatted(text) {
  const out = el("div", { class: "answer-text" });
  let table = null;
  for (const line of text.split("\n")) {
    if (line.trim().startsWith("|")) {
      const cells = line.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
      if (cells.every((c) => /^:?-+:?$/.test(c))) continue;
      const head = !table;
      if (head) {
        table = el("table");
        out.append(el("div", { class: "table-box", tabindex: "0", role: "region", "aria-label": "Table in the answer" }, table));
      }
      table.append(el("tr", {}, cells.map((c) => el(head ? "th" : "td", {},
        c.split(/<br\s*\/?>/).flatMap((p, i) => [i ? el("br") : null, ...inline(p)])))));
      continue;
    }
    table = null;
    if (!line.trim()) continue;
    const heading = line.match(/^#{1,6}\s+(.*)/);
    out.append(heading ? el("p", { class: "answer-heading" }, inline(heading[1].replace(/\*\*/g, "")))
      : el("p", { class: /^\s+\S/.test(line) ? "indented" : null }, inline(line.trim())));
  }
  return out;
}

export function startAnswers(data) {
  const area = document.getElementById("answers-area");
  const pages = el("div", { class: "pages" });
  const sources = el("div", { class: "switch", role: "group", "aria-label": "Choose an AI" });
  let question, source;

  const categories = [...new Set(data.questions.map((q) => q.category))];
  const select = el("select", { id: "question-select", onchange: () => choose(select.value) },
    categories.map((name) => el("optgroup", { label: name },
      data.questions.filter((q) => q.category === name).map((q) =>
        el("option", { value: q.id, disabled: !q.checked },
          q.text.en.split("?")[0] + "?" + (q.checked ? "" : " (not checked yet)"))))));

  function choose(id) {
    question = data.questions.find((q) => q.id === id);
    const available = Object.keys(data.sources).filter((s) => question.answers.some((a) => a.source === s));
    if (!available.includes(source)) source = available[0];
    sources.replaceChildren(...available.map((s) => el("button", {
      "aria-pressed": String(s === source),
      onclick: (event) => {
        source = s;
        for (const b of sources.children) b.setAttribute("aria-pressed", String(b === event.currentTarget));
        show();
      },
    }, data.sources[s].label)));
    show();
  }

  function page(language) {
    const answers = question.answers.filter((a) => a.source === source && a.language === language)
      .sort((a, b) => a.repeat - b.repeat);
    const box = el("article", { class: "page" }, el("h3", {}, LANGUAGES[language]),
      el("p", { class: "page-question" }, question.text[language]));
    if (!answers.length) box.append(el("p", {}, "No answer saved."));
    const body = el("div", {});
    const put = (a) => body.replaceChildren(formatted(a.text),
      el("p", { class: "small" }, `Answered ${day(a.time_utc)}. Searched the web: ${a.searched}.`));
    if (answers.length > 1) {
      const id = `repeat-${language}`;
      box.append(el("div", { class: "field inline" },
        el("label", { for: id }, `Asked ${answers.length} times. Show answer`),
        el("select", { id, onchange: (e) => put(answers[e.target.value]) },
          answers.map((a, i) => el("option", { value: i }, String(i + 1))))));
    }
    if (answers.length) put(answers[0]);
    box.append(body);
    return box;
  }

  const show = () => pages.replaceChildren(...Object.keys(LANGUAGES).map(page));

  const first = data.questions.find((q) => q.checked);
  if (!first) {
    area.append(el("p", {}, "Answers appear here once a question has been checked."));
    return;
  }
  area.append(el("div", { class: "field" }, el("label", { for: "question-select" }, "Choose a question"), select),
    sources, pages);
  select.value = first.id;
  choose(first.id);
}

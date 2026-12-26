// The same tags, regrouped. Each tag slides from its old place to its new one.

import { showDetails } from "./app.js";
import { LANGUAGES, aiPrice, calm, el, outcome, productName, usableText } from "./shared.js";

const NOT_COMPARED = "Not in this comparison";

const ORDER = ["match", "differ", "none"]; // the same order in every group, so shares can be seen

export function startWall(data) {
  const area = document.getElementById("wall-groups");
  const summary = document.getElementById("wall-summary");
  const buttons = document.getElementById("wall-buttons");

  const tags = new Map(data.claims.map((c) => {
    const o = outcome(c);
    return [c.id, el("li", {}, el("button", {
      class: `small-tag ${o.key}`, onclick: () => showDetails(c, data),
    },
    el("span", { class: "small-product" }, productName(c)),
    el("span", { class: "small-price" }, aiPrice(c)),
    el("span", { class: "small-result" }, `${o.sign} ${o.word}`)))];
  }));

  // Search on or off: the same model, and only the questions both of them have.
  const idsOf = (source) => new Set(data.claims.filter((c) => c.source === source).map((c) => c.question_id));
  const on = idsOf("gptoss_search");
  const both = new Set([...idsOf("gptoss")].filter((id) => on.has(id)));

  const VIEWS = {
    result: {
      label: "By result",
      groupOf: (c) => (c.left_out ? "Could not check" : { matches: "Matches", differs: "Differs" }[c.result] || "No current price"),
      order: ["Matches", "Differs", "No current price", "Could not check"],
      text: `All ${data.claims.length} tags, grouped by what the shop page showed.`,
    },
    search: {
      label: "Search on or off",
      groupOf: (c) => (!both.has(c.question_id) ? NOT_COMPARED
        : { gptoss_search: "Search on", gptoss: "Search off" }[c.source] || NOT_COMPARED),
      order: ["Search on", "Search off", NOT_COMPARED],
      text: `One model, with and without web search, on the ${both.size} questions checked for both.`,
    },
    language: {
      label: "English or Hinglish",
      groupOf: (c) => LANGUAGES[c.language],
      order: Object.values(LANGUAGES),
      text: "The same questions, asked in two languages.",
    },
    source: {
      label: "By AI",
      groupOf: (c) => data.sources[c.source].label,
      order: Object.values(data.sources).map((s) => s.label),
      text: "The AIs did not all get the same questions, so these counts are not a ranking.",
    },
  };

  const sorted = (claims) =>
    [...claims].sort((a, b) => ORDER.indexOf(outcome(a).key) - ORDER.indexOf(outcome(b).key));

  function show(key, animate) {
    const view = VIEWS[key];
    for (const b of buttons.children) b.setAttribute("aria-pressed", String(b.dataset.view === key));
    const before = new Map([...tags].map(([id, tag]) => [id, tag.getBoundingClientRect()]));

    area.replaceChildren(...view.order.map((name) => {
      const claims = data.claims.filter((c) => view.groupOf(c) === name);
      if (!claims.length) return null;
      const { main, leftOut } = usableText(claims, data);
      const count = key === "result" || name === NOT_COMPARED
        ? el("p", { class: "group-count" }, el("b", {}, `${claims.length} of ${data.claims.length}`), " tags")
        : el("p", { class: "group-count" }, el("b", {}, main), " usable",
          leftOut ? `; ${leftOut} could not be checked` : "");
      return el("div", { class: "group" + (name === NOT_COMPARED ? " aside" : "") }, el("h3", {}, name), count,
        el("ul", { class: "tags" }, sorted(claims).map((c) => tags.get(c.id))));
    }).filter(Boolean));

    summary.textContent = view.text + (key === "result" ? ""
      : " The groups are small, so a small difference may be chance.");
    if (!animate || calm()) return;
    for (const [id, tag] of tags) {
      const from = before.get(id), to = tag.getBoundingClientRect();
      const x = from.left - to.left, y = from.top - to.top;
      if (x || y) {
        tag.animate([{ transform: `translate(${x}px, ${y}px)` }, { transform: "none" }],
          { duration: 700, easing: "cubic-bezier(.2,.8,.2,1)" });
      }
    }
  }

  buttons.append(...Object.entries(VIEWS).map(([key, view]) =>
    el("button", { "data-view": key, onclick: () => show(key, true) }, view.label)));
  show("result", false);
}

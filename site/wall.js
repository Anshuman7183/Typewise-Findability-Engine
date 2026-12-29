// The same tags, regrouped. Each tag slides from its old place to its new one.

import { showDetails } from "./app.js";
import { LANGUAGES, aiPrice, calm, el, outcome, productName, usableText } from "./shared.js";

const NOT_COMPARED = "Not in this comparison";

const PHONE = matchMedia("(max-width: 500px)");
const limit = () => (PHONE.matches ? 8 : 12);

// Evenly spaced tags from the sorted list. Each result fills its own stretch of the list,
// so it gets the same share of the visible tags as it has of the whole group.
export const spread = (list, size) =>
  list.length <= size ? list : Array.from({ length: size }, (_, i) => list[Math.floor((i + 0.5) * list.length / size)]);

const ORDER = ["match", "differ", "none"]; // the same order in every group, so shares can be seen

export function startWall(data) {
  const area = document.getElementById("wall-groups");
  const summary = document.getElementById("wall-summary");
  const buttons = document.getElementById("wall-buttons");

  if (!data.claims.length) {
    summary.textContent = "No price has been checked yet.";
    return;
  }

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

  // One sentence about the products that do not exist, counted from the tags below it.
  function notFound() {
    const count = (source) => {
      const checked = data.claims.filter((c) => c.source === source && both.has(c.question_id) && !c.left_out);
      return `${checked.filter((c) => c.status === "no such product found").length} of ${checked.length}`;
    };
    return `Without search, ${count("gptoss")} products could not be found anywhere; with search, ${count("gptoss_search")}.`;
  }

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
      finding: both.size ? notFound() : null,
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
    [...claims].sort((a, b) => ORDER.indexOf(outcome(a).key) - ORDER.indexOf(outcome(b).key)
      || outcome(a).word.localeCompare(outcome(b).word));

  let current = "result";
  const open = new Set(); // names of the groups that show every tag

  function moreButton(name, all, few) {
    if (all.length === few.length) return null;
    const isOpen = open.has(name);
    return el("button", {
      class: "button outline more", "data-group": name, "aria-expanded": String(isOpen),
      onclick: (event) => {
        open[isOpen ? "delete" : "add"](name);
        show(current, true);
        const button = [...area.querySelectorAll(".more")].find((b) => b.dataset.group === name);
        if (isOpen) {
          button.focus({ preventScroll: true });
          button.scrollIntoView({ block: "nearest" });
        } else {
          // Go on from the first new tag. A mouse or touch click (detail > 0) must not scroll.
          const firstNew = all.find((c) => !few.includes(c));
          tags.get(firstNew.id).firstChild.focus({ preventScroll: event.detail > 0 });
        }
      },
    }, isOpen ? `Show ${few.length} of ${all.length}` : `Show all ${all.length}`);
  }

  function show(key, animate) {
    if (key !== current) open.clear();
    current = key;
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
      const all = sorted(claims), few = spread(all, limit());
      return el("div", { class: "group" + (name === NOT_COMPARED ? " aside" : "") }, el("h3", {}, name), count,
        el("ul", { class: "tags" }, (open.has(name) ? all : few).map((c) => tags.get(c.id))),
        moreButton(name, all, few));
    }).filter(Boolean));

    summary.replaceChildren(...[view.finding && el("strong", { class: "wall-finding" }, view.finding),
      view.text + (key === "result" ? "" : " The groups are small, so a small difference may be chance.")].filter(Boolean));
    if (!animate || calm()) return;
    for (const [id, tag] of tags) {
      if (!tag.isConnected) continue;
      const from = before.get(id), to = tag.getBoundingClientRect();
      if (!from.width) { // it was hidden, so it has no old place to slide from
        tag.animate([{ opacity: 0, transform: "scale(.85)" }, { opacity: 1, transform: "none" }],
          { duration: 450, easing: "ease-out" });
        continue;
      }
      const x = from.left - to.left, y = from.top - to.top;
      if (x || y) {
        tag.animate([{ transform: `translate(${x}px, ${y}px)` }, { transform: "none" }],
          { duration: 700, easing: "cubic-bezier(.2,.8,.2,1)" });
      }
    }
  }

  buttons.append(...Object.entries(VIEWS).map(([key, view]) =>
    el("button", { "data-view": key, onclick: () => show(key, true) }, view.label)));
  PHONE.addEventListener("change", () => show(current, false));
  show("result", false);
}

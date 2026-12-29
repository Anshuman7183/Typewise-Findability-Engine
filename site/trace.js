// One search answer in three steps: the source page, the AI, the shop.

import { LANGUAGES, aiPrice, difference, el, hostOf, outside, productName, rupees, stamp } from "./shared.js";

// What our check of the search text found. We never show the text itself.
const SOURCE_WORDS = {
  "supported": { sign: "✓", words: "The page shows this product at this price", key: "match" },
  "product only": { sign: "–", words: "The page shows this product. We did not find this price near it", key: "none" },
  "not in the source": { sign: "≠", words: "We did not find this product in what the search returned", key: "differ" },
  "could not check": { sign: "?", words: "The search text was not saved", key: "none" },
};

// The search tool often gives "site.com - viewing lines [0 - 92] of 92" instead of a title.
const pageTitle = (s) => (!s.title || s.title.includes(" - viewing lines [") ? "Open this page" : s.title);

export function startTrace(data) {
  const area = document.getElementById("trace-area");
  const claims = data.claims.filter((c) => c.source_check);
  const waiting = data.claims.filter((c) => c.source_waiting).length;
  if (!claims.length) {
    area.append(el("p", {}, "No answer with web search has been checked yet."));
    return;
  }
  const supported = claims.filter((c) => c.source_check.result === "supported");
  const notUsable = supported.filter((c) => !c.usable && !c.left_out);
  const steps = el("ol", { class: "steps", "aria-live": "polite" });

  const select = el("select", { id: "trace-select", onchange: () => show(claims[select.value]) },
    claims.map((c, i) => el("option", { value: i }, `${productName(c)}, ${aiPrice(c)}`)));

  const text = (value, name) => value && el("p", { class: name || null }, value);

  function show(c) {
    const s = c.source_check;
    const { sign, words, key } = SOURCE_WORDS[s.result];
    steps.replaceChildren(
      el("li", { class: "step" }, el("h3", {}, "The page the AI read"),
        el("div", { class: "webpage" }, el("p", { class: "webpage-bar" }, s.url ? hostOf(s.url) : "No page"),
          text(s.result === "supported" ? aiPrice(c) : "Price not found", "step-main"),
          text(`${sign} ${words}`, `step-result ${key}`),
          s.url && el("p", {}, outside(s.url, pageTitle(s))))),
      el("li", { class: "step" }, el("h3", {}, "What the AI told the shopper"),
        el("div", { class: "tag" }, text(aiPrice(c), "step-main"), text(productName(c), "tag-product"),
          text(`${data.sources[c.source].label}, asked in ${LANGUAGES[c.language]}`))),
      el("li", { class: "step" }, el("h3", {}, "What the shop shows"),
        el("div", { class: "bill" }, text(c.shop ? rupees(c.shop.price) : "No price", "step-main"),
          text(difference(c)),
          c.links[0] && el("p", {}, outside(c.links[0], c.seller || hostOf(c.links[0]))),
          stamp(c))));
  }

  // Start with one that matched its source but was not usable, if there is one.
  const first = Math.max(0, claims.indexOf(notUsable[0]));
  area.append(
    el("div", { class: "field" }, el("label", { for: "trace-select" }, "Choose a price to follow"), select),
    steps,
    supported.length > 0 && el("p", { class: "trace-count" }, "Of ", el("b", {}, String(supported.length)),
      " prices that matched the page the AI read, ", el("b", {}, String(notUsable.length)),
      " were not usable when we looked at the shop."),
    waiting > 0 && el("p", { class: "small" }, waiting === 1
      ? "1 more price is left out here. Our code did not find the product in what the search returned, and a person has not confirmed that yet."
      : `${waiting} more prices are left out here. Our code did not find these products in what the search returned, and a person has not confirmed that yet.`));
  select.value = first;
  show(claims[first]);
}

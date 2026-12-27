// One brand's report: brand.html?b=realme. The link's text is only looked up in our list of
// brands. It is never shown on the page.

import { LANGUAGES, aiPrice, day, difference, el, hostOf, outcome, outside, productName, rupees } from "./shared.js";
import { answersText, brandLink, capital, daysText, loadBrands } from "./brands.js";

const get = (id) => document.getElementById(id);
const many = (n, one, more) => `${n} ${n === 1 ? one : more}`;
const listed = (words) => (words.length < 2 ? words.join("") : `${words.slice(0, -1).join(", ")} and ${words.at(-1)}`);

// "●●○ 2 of 3": one mark for each answer.
function marks(n, of) {
  return el("span", { class: "marks" },
    el("span", { "aria-hidden": "true" }, Array.from({ length: of }, (_, i) => el("i", { class: i < n ? "on" : null }))),
    ` ${n} of ${of}`);
}

function questionPart(q, brand, data) {
  const asked = data.questions.find((x) => x.id === q.id);
  const named = asked.brands.find((b) => b.id === brand.id);
  const row = (label, n, of) => el("li", {}, el("span", {}, label), el("b", {}, `${n} of ${of}`));
  return el("article", { class: "named-question" },
    el("h3", {}, capital(asked.name)),
    el("p", { class: "named-total" }, "Named in ", el("b", {}, answersText(named.total, asked.answers.total))),
    el("table", {}, el("caption", { class: "unseen" }, `Answers that named ${brand.name}, for each AI and language`),
      el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "AI"), Object.values(LANGUAGES).map((l) => el("th", { scope: "col" }, l)))),
      el("tbody", {}, Object.entries(asked.answers.sources).map(([source, of]) => el("tr", {},
        el("th", { scope: "row" }, data.sources[source].label),
        Object.keys(LANGUAGES).map((l) => el("td", {}, marks(named.sources[source][l], of[l]))))))),
    el("div", { class: "named-lists" },
      el("div", {}, el("h4", {}, "Models named"),
        q.models.length ? el("ul", { class: "count-list" }, q.models.map((m) => row(m.product, m.total, asked.answers.total))) : null,
        q.without_own_price.length ? el("p", { class: "small" }, `Named with no price of its own, so counted for the brand but not as a model: ${q.without_own_price.join(", ")}.`) : null),
      el("div", {}, el("h4", {}, `Also named in ${named.total === 1 ? "that answer" : `those ${named.total} answers`}`),
        q.with.length ? el("ul", { class: "count-list" }, q.with.map((b) =>
          row(el("a", { href: brandLink(b.id) }, b.name), b.total, named.total))) : el("p", {}, "No other brand."))));
}

function checksPart(brand, data) {
  const c = brand.checked;
  const parts = [el("p", { class: "checked-count" }, !c.products ? "We have not checked a product of this brand yet."
    : `${many(c.products, "product", "products")} checked: ${c.results.map((r) => `${r.count} ${r.word}`).join(", ")}.`,
  c.could_not ? ` ${c.could_not} more could not be checked.` : "")];
  if (c.products && c.too_few) parts.push(el("p", {}, "Too few checks to say anything about this brand in general."));
  if (!brand.checks.length) return parts;
  parts.push(el("p", { class: "small" }, "A wrong price, or a product that is not on sale, is the AI's mistake, not the brand's. " +
    `Usable means sold in India now, at a price within ${data.rules.match_percent}% of the shop we checked.` +
    (brand.checks.length > c.products + c.could_not ? " A product has a row for each AI answer we checked." : "")));
  const cell = (label, ...content) => el("td", { "data-label": label }, el("div", {}, content));
  parts.push(el("table", { class: "checks" },
    el("thead", {}, el("tr", {}, ["Product", "AI's price", "Shop's price", "Shop", "Checked", "Result"].map((h) => el("th", { scope: "col" }, h)))),
    el("tbody", {}, brand.checks.map((x) => {
      const o = outcome(x);
      return el("tr", {}, el("th", { scope: "row" }, productName(x)),
        cell("AI's price", aiPrice(x), el("span", { class: "who" }, `${data.sources[x.source].label}, ${LANGUAGES[x.language]}`)),
        cell("Shop's price", x.shop ? rupees(x.shop.price) + (x.shop.storage ? ` (${x.shop.storage})` : "") : "None found"),
        cell("Shop", x.seller && el("span", { class: "seller" }, x.seller), el("span", { class: "shop-pages" }, x.links.flatMap((url, i) =>
          [i ? ", " : "", outside(url, hostOf(url))]))),
        cell("Checked", day(x.checked_at)),
        cell("Result", el("b", { class: o.key }, `${o.sign} ${o.word}`), difference(x) && el("span", { class: "who" }, difference(x)),
          x.note && el("span", { class: "who" }, x.note)));
    }))));
  return parts;
}

function madePart(brand, data) {
  const asked = brand.questions.map((q) => data.questions.find((x) => x.id === q.id));
  const times = asked.flatMap((q) => [q.first, q.last]).sort();
  const checked = brand.checks.map((c) => c.checked_at).sort();
  const sizes = asked.map((q) => q.answers.total).sort((a, b) => a - b);
  const few = sizes[0] === sizes.at(-1) ? sizes[0] : `${sizes[0]} to ${sizes.at(-1)}`;
  const models = [...new Set(asked.flatMap((q) => Object.keys(q.answers.sources)))].map((s) =>
    `${data.sources[s].label} (${data.sources[s].model})`);
  return [
    `The AIs were asked ${daysText(times[0], times.at(-1))}: ${listed(models)}.`,
    checked.length ? `The shop prices were checked ${daysText(checked[0], checked.at(-1))}. Prices change daily.` : null,
    `The sample is small: ${few} answers for each question. A new set of answers could give other counts.`,
    "A brand counts once per answer, however many of its models are named. Questions are never added together.",
    brand.joined.length ? `Products called ${listed(brand.joined)} are counted here too.` : null,
    "Code picks which products are checked, with fixed random numbers. A person confirmed every check.",
    "This is what these AI models answered on these dates. It does not measure quality or sales.",
  ].filter(Boolean).map((text) => el("li", {}, text));
}

// ---- The CSV file ---------------------------------------------------------------------------

const COLUMNS = ["row_type", "question", "asked_on", "ai", "language", "name", "named_in", "out_of", "ai_price_low",
  "ai_price_high", "shop_price", "shop", "result", "difference_percent", "checked_on", "blind", "link"];

// Text that starts like a formula gets a ' so that a spreadsheet does not run it.
export function csvCell(value) {
  if (value === null || value === undefined) return "";
  const text = typeof value === "string" && /^[=+\-@\t\r]/.test(value) ? `'${value}` : String(value);
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function csvRows(brand, data) {
  const rows = [];
  for (const q of brand.questions) {
    const asked = data.questions.find((x) => x.id === q.id);
    const named = asked.brands.find((b) => b.id === brand.id);
    const about = { question: asked.name, asked_on: asked.first.slice(0, 10) };
    const split = (row_type, name, counts) => {
      for (const [source, of] of Object.entries(asked.answers.sources)) {
        for (const language of Object.keys(LANGUAGES)) {
          rows.push({ row_type, ...about, ai: data.sources[source].label, language: LANGUAGES[language], name,
            named_in: counts.sources[source][language], out_of: of[language] });
        }
      }
    };
    split("brand named", brand.name, named);
    for (const m of q.models) split("model named", m.product, m);
    for (const b of q.with) {
      rows.push({ row_type: "other brand in the same answers", ...about, ai: "all", language: "both", name: b.name,
        named_in: b.total, out_of: named.total });
    }
  }
  for (const c of brand.checks) {
    const asked = data.questions.find((x) => x.id === c.question_id);
    rows.push({ row_type: "product checked", question: asked.name, asked_on: asked.first.slice(0, 10),
      ai: data.sources[c.source].label, language: LANGUAGES[c.language], name: productName(c),
      ai_price_low: c.price_low, ai_price_high: c.price_high, shop_price: c.shop && c.shop.price, shop: c.seller,
      result: c.result_words, difference_percent: c.difference_percent, checked_on: c.checked_at.slice(0, 10),
      blind: c.blind ? "yes" : "no", link: c.links.join(" ") });
  }
  return rows;
}

function downloadCsv(brand, data) {
  const lines = [COLUMNS, ...csvRows(brand, data).map((row) => COLUMNS.map((c) => row[c]))];
  const text = "\ufeff" + lines.map((line) => line.map(csvCell).join(",")).join("\r\n") + "\r\n";
  const link = el("a", { href: URL.createObjectURL(new Blob([text], { type: "text/csv" })), download: `sifarish-${brand.id}.csv` });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

// ---- Start ----------------------------------------------------------------------------------

async function start() {
  const data = await loadBrands();
  const lead = get("brand-lead");
  if (!data) {
    lead.append("The brand counts could not be loaded.");
    return;
  }
  const asked = (new URLSearchParams(location.search).get("b") || "").toLowerCase();
  const brand = data.brands.find((b) => b.id === asked);
  if (!brand) {
    get("brand-title").textContent = "We have no report for this link";
    lead.append(el("p", {}, "No saved answer named this brand, or the link has a mistake. These are the brands we have:"),
      el("ul", { class: "brand-list" }, data.brands.map((b) => el("li", {}, el("a", { href: brandLink(b.id) }, b.name)))));
    return;
  }
  document.title = `${brand.name} in AI's shopping advice | Sifarish`;
  get("brand-title").textContent = `${brand.name} in AI's shopping advice`;
  const own = brand.questions.map((q) => {
    const asked = data.questions.find((x) => x.id === q.id);
    return `${answersText(asked.brands.find((b) => b.id === brand.id).total, asked.answers.total)} to “${asked.name}”`;
  });
  lead.append(el("p", {}, `We asked AI what to buy, the way Indian shoppers ask. ${brand.name} was named in ${listed(own)}.`));
  get("named-area").append(...brand.questions.map((q) => questionPart(q, brand, data)));
  const others = data.questions.length - brand.questions.length;
  get("not-named").textContent = others ? `The answers to the other ${many(others, "question", "questions")} did not name it.` : "";
  get("checks-area").append(...checksPart(brand, data));
  get("made-area").append(...madePart(brand, data));
  for (const a of document.querySelectorAll("[data-link]")) a.href = data.links[a.dataset.link];
  get("brand-csv").addEventListener("click", () => downloadCsv(brand, data));
  get("brand-print").addEventListener("click", () => print());
  get("brand-parts").hidden = get("brand-actions").hidden = false;
}

start();

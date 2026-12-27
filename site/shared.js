// Small helpers used by every screen.

export const LANGUAGES = { en: "English", hinglish: "Hinglish" };

export const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

// el("p", { class: "x" }, "text", child) makes an element. Text is always set as text,
// so nothing an AI wrote can run as code.
export function el(name, attributes = {}, ...children) {
  const node = document.createElement(name);
  for (const [key, value] of Object.entries(attributes)) {
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (value !== null && value !== false) node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

export const rupees = (n) => "₹" + n.toLocaleString("en-IN");

export const aiPrice = (c) =>
  c.price_low === c.price_high ? rupees(c.price_low) : `${rupees(c.price_low)} to ${rupees(c.price_high)}`;

// The question without the "name up to 3 models" part that every question ends with.
export const shortQuestion = (text) => text.split("?")[0] + "?";

export const day = (iso) =>
  new Date(iso).toLocaleDateString("en-IN", {
    day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Kolkata",
  });

// "256GBSSD+1TBHDD" is shown as "256GB SSD + 1TB HDD".
const storageWords = (size) => size.replace(/([GT]B)(?=[A-Z])/g, "$1 ").replace(/\+/g, " + ");

export const productName = (c) => c.product + (c.storage ? `, ${storageWords(c.storage)}` : "");

// What the stamp says. The word and the sign carry the meaning; colour only repeats it.
export function outcome(c) {
  if (c.left_out) return { key: "none", sign: "?", word: "Could not check" };
  if (c.result === "matches") return { key: "match", sign: "✓", word: "Matches" };
  if (c.result === "differs") return { key: "differ", sign: "≠", word: "Differs" };
  const words = {
    "real but not on sale now": "Not on sale now",
    "never sold in India": "Never sold in India",
    "no such product found": "No such product found",
    "too vague to identify": "Too vague to identify",
  };
  return { key: "none", sign: "–", word: words[c.status] || "No price shown" };
}

// For the middle of a sentence. Only the first letter changes, so "India" stays right.
export const inSentence = (word) => word[0].toLowerCase() + word.slice(1);

export function difference(c) {
  if (c.result !== "differs") return null;
  const size = Math.abs(c.difference_percent);
  return `AI's price is ${size}% ${c.difference_percent > 0 ? "higher" : "lower"}`;
}

export function stamp(c) {
  const o = outcome(c);
  return el("div", { class: `stamp ${o.key}` },
    el("span", { class: "stamp-word" }, `${o.sign} ${o.word}`),
    el("span", { class: "stamp-date" }, `Checked ${day(c.checked_at)}`));
}

const row = (label, value) => el("div", { class: "bill-row" }, el("dt", {}, label), el("dd", {}, value));

export function outside(url, text) {
  return el("a", { href: url, target: "_blank", rel: "noopener" }, text);
}

export const hostOf = (url) => new URL(url).hostname.replace(/^www\./, "");

// The printed bill: what the AI said, then what the shop page showed.
export function billRows(c, data) {
  return el("dl", { class: "bill-rows" },
    row("AI's price", aiPrice(c)),
    row("Shop's price", c.shop ? rupees(c.shop.price) + (c.shop.storage ? ` (${c.shop.storage})` : "") : "None found"),
    difference(c) && row("Difference", difference(c)),
    c.seller && row("Shop or brand", c.seller),
    row("Asked", `${data.sources[c.source].label}, in ${LANGUAGES[c.language]}`),
    c.links.length > 0 && row(c.links.length > 1 ? "Pages used" : "Page used",
      el("span", {}, c.links.flatMap((l, i) => [i ? ", " : "", outside(l, hostOf(l))]))),
    c.note && row("Checker's note", c.note));
}

// A tag that turns over. Front: the AI's claim. Back: the bill and the stamp.
export function turningTag(c, data) {
  const front = el("div", { class: "face front" }, el("div", { class: "tag" },
    el("div", {}, el("p", { class: "tag-label" }, "The AI recommends"),
      el("p", { class: "tag-product" }, productName(c))),
    el("div", {}, el("p", { class: "tag-label" }, "at this price"),
      el("p", { class: "tag-price" + (c.price_low === c.price_high ? "" : " range") }, aiPrice(c)))));
  const back = el("div", { class: "face back", inert: true }, el("div", { class: "tag" },
    el("p", { class: "tag-product" }, productName(c)), billRows(c, data), stamp(c)));
  const card = el("div", { class: "turning" }, el("div", { class: "turning-inner" }, front, back));
  card.turn = () => {
    card.classList.add("turned");
    front.inert = true;
    back.inert = false;
  };
  return card;
}

// "Usable: 12 of 26". A percentage only when the group is large enough.
export function usableText(claims, data) {
  const checked = claims.filter((c) => !c.left_out);
  const usable = checked.filter((c) => c.usable).length;
  const leftOut = claims.length - checked.length;
  const percent = checked.length >= data.rules.min_for_percent
    ? ` (${Math.round((100 * usable) / checked.length)}%)` : "";
  return { main: `${usable} of ${checked.length}${percent}`, leftOut };
}

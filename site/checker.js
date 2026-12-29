// "Check AI's advice": sends a pasted answer or a question to our server and shows the facts.
// Every text that comes back is set as text by el(), never as HTML.

import { calm, day, el, outside, productName, rupees } from "./shared.js";
import { formatted } from "./answers.js";

const SLOW_AFTER = 6000;     // then we say that the server may be waking up
const GIVE_UP_AFTER = 90000;

const get = (id) => document.getElementById(id);
const many = (n, one, more) => `${n} ${n === 1 ? one : more}`;
const shortDay = (iso) => new Date(iso).toLocaleDateString("en-IN",
  { day: "numeric", month: "short", timeZone: "Asia/Kolkata" });

function age(iso) {
  // Whole calendar days in India.
  const date = (moment) => Date.parse(new Date(moment).toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" }));
  const days = Math.round((date(Date.now()) - date(iso)) / 86400000);
  return days <= 0 ? "today" : days === 1 ? "yesterday" : `${days} days ago`;
}

// The study's 5% rule. For several answers, the price furthest from the shop decides.
export function compare(prices, seen, matchPercent) {
  const differences = prices.map(([low, high]) =>
    (100 * (seen < low ? low - seen : seen > high ? high - seen : 0)) / seen);
  const furthest = differences.reduce((a, b) => (Math.abs(b) > Math.abs(a) ? b : a));
  return { matches: Math.abs(furthest) <= matchPercent, percent: Math.round(furthest * 10) / 10 };
}

const inWords = (percent, several, isRange) => {
  const subject = several ? "furthest AI price is" : "AI's price is";
  if (percent === 0) return isRange ? "inside the AI's price range" : "practically the same price";
  return `${subject} ${Math.abs(percent)}% ${percent > 0 ? "higher" : "lower"}`;
};

export function startChecker(data) {
  const state = get("check-state");
  const results = get("check-results");
  const tabs = [get("tab-paste"), get("tab-ask")];
  const buttons = [...document.querySelectorAll("#check form button")];
  let address = null; // our server, once checker.json has been read
  let busy = false;

  // ---- Tabs ------------------------------------------------------------------------------
  function open(tab, focus) {
    for (const t of tabs) {
      const on = t === tab;
      t.setAttribute("aria-selected", String(on));
      t.tabIndex = on ? 0 : -1;
      get(t.getAttribute("aria-controls")).hidden = !on;
    }
    if (focus) tab.focus();
  }
  for (const tab of tabs) {
    tab.addEventListener("click", () => {
      open(tab);
      if (!busy) clear();
    });
    tab.addEventListener("keydown", (event) => {
      if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
      event.preventDefault();
      open(tabs.find((t) => t !== tab), true);
      if (!busy) clear();
    });
  }

  // ---- Messages --------------------------------------------------------------------------
  function say(text, isProblem = false, again = null) {
    state.classList.toggle("problem-state", isProblem);
    state.replaceChildren(text, ...(again ? [el("br"),
      el("button", { class: "button outline", type: "button", onclick: again }, "Try again")] : []));
  }
  function clear() {
    say("");
    results.replaceChildren();
  }

  // ---- Our server ------------------------------------------------------------------------
  async function call(path, body) {
    if (address === null) {
      const reply = await fetch("checker.json").catch(() => null);
      address = reply && reply.ok ? (await reply.json()).address : "";
    }
    if (!address) throw new Error("offline");
    const reply = await fetch(address + path, {
      signal: AbortSignal.timeout(GIVE_UP_AFTER),
      ...(body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
    });
    return reply.json();
  }

  async function run(waiting, path, body, show) {
    if (busy) return;
    busy = true;
    results.replaceChildren();
    say(waiting);
    for (const b of buttons) b.disabled = true;
    const slow = setTimeout(() => say(`${waiting} The server may be waking up, which can take a minute.`), SLOW_AFTER);
    let found = null;
    try {
      found = await call(path, body);
    } catch {
      say("The checker is not available right now. If it is waking up, it works in about a minute. Everything below still works.", true,
        () => run(waiting, path, body, show));
    }
    clearTimeout(slow);
    busy = false;
    for (const b of buttons) b.disabled = false;
    if (!found) return;
    if (found.error) return say(found.message, true);
    say("");
    show(found);
    refreshStatus();
  }

  async function refreshStatus() {
    const s = await call("/api/status").catch(() => null);
    if (!s || s.error) return;
    get("paste-text").maxLength = s.max_answer_chars;
    get("ask-text").maxLength = s.max_question_chars;
    get("ask-model").textContent = ` ${s.ai}`;
    get("ask-left").textContent = !s.can_ask ? "Asking is not set up on this server. You can still paste an answer."
      : s.left_today ? `Free limit: ${s.questions_per_visitor} questions a day for each visitor. ${s.left_today} left today for everyone.`
        : "Today's free questions are used up. You can still paste an answer.";
  }

  // ---- What we show ----------------------------------------------------------------------
  function summary(products) {
    const n = products.length;
    const checked = products.filter((p) => p.shop_check);
    const days = [...new Set(checked.map((p) => shortDay(p.shop_check.checked_at)))];
    const them = n === 1 ? "it" : checked.length === n ? "all of them" : `${checked.length} of them`;
    return `${many(n, "product", "products")} found. ` + (checked.length
      ? `We checked ${them} on ${days.join(" and ")}.` : `We have not checked ${n === 1 ? "it" : "them"} yet.`);
  }

  function shopFact(p) {
    const c = p.shop_check;
    const when = `${day(c.checked_at)} (${age(c.checked_at)})`;
    const page = c.links.length ? [" ", outside(c.links[0], "Page we used")] : [];
    if (!c.seen) {
      const words = {
        "sold in India now": "on sale, but no price was shown",
        "real but not on sale now": "not on sale",
        "never sold in India": "never sold in India",
        "no such product found": "no such product found",
        "too vague to identify": "the name was too vague to look up",
      };
      return [el("b", {}, `Our check: ${words[c.status]}.`), ` ${when}.`, ...page];
    }
    const size = c.seen.storage && !p.storage ? ` for ${c.seen.storage}` : "";
    const result = c.result === "matches" ? " This matches the AI's price."
      : c.result === "differs" ? ` This differs: ${inWords(c.difference_percent, p.prices.length > 1)}.` : "";
    return [el("b", {}, `Our check: ${rupees(c.seen.price)}${size} at ${c.shop}.`), ` ${when}.${result}`, ...page];
  }

  function facts(p, found) {
    const names = {
      exact: "Exact name: it was clear enough for us to look up.",
      "too vague": "Too vague: this name covers different products.",
    };
    // One line when we have not checked it.
    const unchecked = p.name_is === "too vague" ? `${names[p.name_is]} We have not checked it.`
      : "We have not checked this one. Make sure the shop shows the same model.";
    return el("ul", { class: "facts" },
      found.answers && el("li", {}, `${p.named_in} of ${found.answers_read} answers named this model.`),
      p.in_study.length > 0 && el("li", {}, "In our study, AI named this model in " + p.in_study.map((s) =>
        `${s.named} of ${s.answers} answers to “${s.question}”`).join(" and ") + "."),
      p.two_prices && el("li", {}, "An answer gives more than one price for it. This is the first."),
      p.prices.length > 0 && p.unread > 0 && el("li", {}, `We could not read its price in ${many(p.unread, "answer", "answers")}.`),
      p.shop_check ? [names[p.name_is] && el("li", {}, names[p.name_is]), el("li", {}, shopFact(p))]
        : el("li", {}, unchecked));
  }

  function askShop(p, place, compared) {
    const box = el("div", { class: "ask-shop" }, el("h4", {}, "What does the shop say?"),
      el("p", { class: "shop-links" }, p.search_links.map((l) => outside(l.url, l.label))));
    if (!p.prices.length) {
      box.append(el("p", { class: "small" }, `${p.unread ? "We could not read its price" : "The AI gave no price"}, so there is nothing to compare.`));
      return box;
    }
    const id = `seen-${Math.random().toString(36).slice(2)}`;
    const input = el("input", { id, inputmode: "decimal", autocomplete: "off", "aria-describedby": `${id}-note` });
    const note = el("p", { class: "small", id: `${id}-note`, role: "status" }, "This stays in your browser.");
    box.append(el("form", {
      class: "price-seen",
      onsubmit: (event) => {
        event.preventDefault();
        const text = input.value.replace(/₹|rs\.?|,|\s|\/-/gi, "");
        const seen = /^\d{1,8}(\.\d+)?$/.test(text) ? Number(text) : 0;
        if (!seen) {
          place.replaceChildren();
          compared(null);
          note.textContent = "Type the price as a number, for example 17,999.";
          return;
        }
        const r = compare(p.prices, seen, data.rules.match_percent);
        compared(r.matches);
        const words = inWords(r.percent, p.prices.length > 1, p.price_low !== p.price_high);
        place.replaceChildren(el("div", { class: `stamp ${r.matches ? "match" : "differ"}` },
          el("span", { class: "stamp-word" }, r.matches ? "✓ Matches" : "≠ Differs"),
          el("span", { class: "stamp-date" }, words[0].toUpperCase() + words.slice(1))));
        note.textContent = `${r.matches ? "Matches" : "Differs"}: ${words}. ` +
          `We count up to ${data.rules.match_percent}% as a match.`;
      },
    }, el("label", { for: id }, "The price you see, in rupees"),
    el("div", {}, input, el("button", { class: "button" }, "Compare")), note));
    return box;
  }

  function product(p, found, compared) {
    const place = el("div", {});
    const price = !p.prices.length ? el("p", { class: "tag-price missing" }, p.unread ? "We could not read its price" : "No price given")
      : el("p", { class: "tag-price" + (p.price_low === p.price_high ? "" : " range") },
        p.price_low === p.price_high ? rupees(p.price_low) : `${rupees(p.price_low)} to ${rupees(p.price_high)}`);
    const label = !p.prices.length ? null : p.price_low === p.price_high ? "at this price"
      : p.prices.length > 1 ? "lowest and highest price given" : "at this price";
    return el("li", {},
      el("div", { class: "tag" },
        el("div", {}, el("p", { class: "tag-label" }, "The AI recommends"),
          el("h3", { class: "tag-product" }, productName(p))),
        el("div", {}, label && el("p", { class: "tag-label" }, label), price),
        place),
      facts(p, found), askShop(p, place, compared));
  }

  // One line for the whole answer, above the tags. It counts only what the visitor compared.
  function wholeAnswer(products) {
    const line = el("p", { class: "whole-answer", role: "status" });
    const results = new Map(); // product -> true (matches) or false (differs)
    const withPrice = products.filter((p) => p.prices.length).length;
    const compared = (p, matches) => {
      if (matches === null) results.delete(p);
      else results.set(p, matches);
      const match = [...results.values()].filter(Boolean).length, differ = results.size - match;
      const without = products.length - withPrice;
      line.textContent = !results.size ? "" : `${results.size} of ${withPrice} compared: ` + [
        match && many(match, "matches", "match"), differ && many(differ, "differs", "differ"),
      ].filter(Boolean).join(", ") + "." + (without ? ` ${many(without, "product has", "products have")} no price to compare.` : "");
    };
    return { line, compared };
  }

  function show(found, about) {
    const { line, compared } = wholeAnswer(found.products);
    const heading = el("h2", { class: "check-summary", tabindex: "-1" }, found.products.length
      ? summary(found.products) : "We found no product in this text.");
    results.replaceChildren(heading, ...about.map((text) => el("p", { class: "check-about" }, text)),
      found.products.length ? "" : el("p", { class: "check-about" },
        "Our code looks for a product name with a price in rupees, or a known brand with a model number."),
      found.notes.length ? el("ul", { class: "check-notes" }, found.notes.map((n) => el("li", {}, n))) : "",
      line,
      el("ul", { class: "checked" }, found.products.map((p) => product(p, found, (matches) => compared(p, matches)))));
    if (found.answers) {
      results.append(el("div", { class: "ai-answers" }, el("h3", {}, "What the AI wrote"),
        found.answers.map((a, i) => el("details", {}, el("summary", {}, `Answer ${i + 1}`),
          formatted(a.text), a.cut_off && el("p", { class: "small" }, "This answer was cut off.")))));
    }
    heading.focus({ preventScroll: true });
    results.scrollIntoView({ behavior: calm() ? "auto" : "smooth", block: "start" });
  }

  function showAnswers(found) {
    const about = [`Question sent: “${found.question}”`];
    if (found.saved_on) {
      about.unshift(`This is a saved example from our study: ${found.answers_read} answers from ${found.ai}, ` +
        `asked on ${day(found.saved_on)}. No AI was asked now.`);
    } else {
      about.unshift(`We asked ${found.ai} the same question ${found.asked} separate times, without web search. ` +
        "Its prices come from what it learned in training.");
      if (found.answers_read < found.asked) about.push(`Only ${found.answers_read} of ${found.asked} answers arrived.`);
    }
    show(found, about);
  }

  // ---- The two forms and their examples --------------------------------------------------
  const checkText = (text, about = []) => run("Reading the answer…", "/api/check", { text }, (f) => show(f, about));

  get("panel-paste").addEventListener("submit", (event) => {
    event.preventDefault();
    const text = get("paste-text").value;
    if (text.trim()) checkText(text);
    else say("Paste an AI's answer first.", true);
  });
  get("panel-ask").addEventListener("submit", (event) => {
    event.preventDefault();
    const question = get("ask-text").value;
    if (question.trim()) run("Asking the AI three times…", "/api/ask", { question }, showAnswers);
    else say("Type a shopping question first.", true);
  });
  get("ask-example").addEventListener("click", () =>
    run("Reading three saved answers…", "/api/example", null, showAnswers));

  // The answer behind the tag further down the page, which a fixed random number picked.
  const c = data.claims.find((x) => x.id === data.opening);
  const saved = c && data.questions.find((q) => q.id === c.question_id).answers.find((a) =>
    a.source === c.source && a.language === c.language && c.id.split("/")[4] === `r${a.repeat}`);
  get("paste-example").hidden = get("ask-example").hidden = !saved;
  get("paste-example").addEventListener("click", () => {
    get("paste-text").value = saved.text;
    checkText(saved.text, [`A real answer from our study: ${data.sources[c.source].model}, asked on ${day(saved.time_utc)}.`]);
  });

  refreshStatus();
}

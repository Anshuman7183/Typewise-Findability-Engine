// Five rounds: see a recommendation, decide, then the tag turns over.

import { aiPrice, calm, el, inSentence, outcome, productName, shortQuestion, turningTag } from "./shared.js";

const shuffle = (list) => {
  const copy = [...list];
  for (let i = copy.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
};

// Leave out what has no clear answer: could not check, too vague, or no price on the page.
const isClear = (c) => !c.left_out && c.status !== "too vague to identify" &&
  !(c.status === "sold in India now" && !c.shop);

// Different products, both kinds, and never only one kind.
function drawRounds(data) {
  const seen = new Set();
  const pool = shuffle(data.claims.filter(isClear)).filter((c) => {
    const key = c.product.toLowerCase();
    return !seen.has(key) && seen.add(key);
  });
  const good = pool.filter((c) => c.usable);
  const bad = pool.filter((c) => !c.usable);
  if (!good.length || !bad.length) return null;
  const size = Math.min(data.rules.game_rounds, pool.length);
  const half = Math.floor(size / 2);
  let goodCount = half + (size % 2 && Math.random() < 0.5 ? 1 : 0);
  goodCount = Math.max(size - bad.length, Math.min(goodCount, good.length));
  return shuffle([...good.slice(0, goodCount), ...bad.slice(0, size - goodCount)]);
}

export function startGame(data) {
  const area = document.getElementById("game-area");
  const count = document.getElementById("game-count");
  let rounds, results;

  function begin(focus) {
    rounds = drawRounds(data);
    results = [];
    if (!rounds) {
      document.getElementById("game").classList.add("waiting");
      for (const node of document.querySelectorAll("[data-game]")) node.hidden = true;
      area.replaceChildren(el("p", { class: "lead" },
        "The game opens when there are checked prices of both kinds: ones that held up and ones that did not."));
      return;
    }
    round(focus);
  }

  function round(focus) {
    const c = rounds[results.length];
    count.textContent = `Round ${results.length + 1} of ${rounds.length}`;
    const question = data.questions.find((q) => q.id === c.question_id);
    const tag = turningTag(c, data);
    const verdict = el("div", { class: "verdict", role: "status" });
    const choices = el("div", { class: "choices" },
      el("button", { class: "button", onclick: () => decide(true) }, "I'd trust it"),
      el("button", { class: "button outline", onclick: () => decide(false) }, "I'd check first"));
    const asked = el("h3", { class: "asked", tabindex: "-1" }, `“${shortQuestion(question.text[c.language])}”`);

    function decide(trusted) {
      const right = trusted === c.usable;
      results.push({ claim: c, trusted, right });
      tag.turn();
      const last = results.length === rounds.length;
      const next = el("button", { class: "button", onclick: () => (last ? finish() : round(true)) },
        last ? "See your score" : "Next one");
      verdict.append(
        el("p", { class: "verdict-word" }, right ? "Good call." : "Not this time."),
        el("p", {}, explain(c)));
      choices.replaceChildren(next);
      next.focus({ preventScroll: true });
    }

    area.replaceChildren(el("div", { class: "round" },
      el("div", { class: "round-words" },
        el("p", { class: "tag-label" }, "A shopper asked"), asked),
      tag,
      el("div", { class: "round-actions" }, choices, verdict)));
    if (focus) {
      asked.focus({ preventScroll: true });
      document.getElementById("game").scrollIntoView({ behavior: calm() ? "auto" : "smooth" });
    }
  }

  function explain(c) {
    if (c.usable) return "It is sold in India now, and the AI's price is close to the shop's.";
    if (c.result === "differs") return "It is on sale, but the AI's price is not close to the shop's.";
    return `Our check: ${inSentence(outcome(c).word)}.`;
  }

  function finish() {
    const right = results.filter((r) => r.right).length;
    count.textContent = "";
    const heading = el("h3", { class: "score", tabindex: "-1" }, "You caught ", el("span", {}, `${right} of ${results.length}`));
    area.replaceChildren(el("div", { class: "finish" },
      el("div", {}, heading,
        el("p", { class: "lead" }, "That is how often your decision agreed with the shop page."),
        el("div", { class: "choices" },
          el("button", { class: "button", onclick: () => begin(true) }, "Play again"),
          el("a", { class: "button outline", href: "#wall" }, "See every checked price"))),
      el("ol", { class: "score-list" }, results.map(({ claim: c, trusted, right: ok }) =>
        el("li", {},
          el("span", { class: "score-mark" }, ok ? "✓" : "✗"),
          el("span", {}, el("b", {}, productName(c)), ` at ${aiPrice(c)}`, el("br"),
            `You: ${trusted ? "trust" : "check first"}. Shop page: ${inSentence(outcome(c).word)}.`))))));
    heading.focus({ preventScroll: true });
  }

  begin(false);
}

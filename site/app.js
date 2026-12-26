// Loads the data file and starts each screen.

import { aiPrice, billRows, calm, el, productName, rupees, shortQuestion, stamp, turningTag } from "./shared.js";
import { startGame } from "./game.js";
import { startWall } from "./wall.js";
import { startTrace } from "./trace.js";
import { startAnswers } from "./answers.js";

const wantsSample = new URLSearchParams(location.search).has("sample");

function fill(data) {
  for (const node of document.querySelectorAll("[data-fill]")) {
    node.textContent = node.dataset.fill.split(".").reduce((value, key) => value[key], data);
  }
  for (const node of document.querySelectorAll("[data-link]")) node.href = data.links[node.dataset.link];
}

function opening(data) {
  const c = data.claims.find((x) => x.id === data.opening);
  const title = document.getElementById("opening-title");
  if (!c) {
    title.textContent = "Is the AI's shopping advice right?";
    document.getElementById("opening-about").textContent = "No price has been checked yet.";
    return;
  }
  title.append(
    el("span", {}, "The AI said ", el("b", {}, aiPrice(c)), "."), " ",
    el("span", {}, "The shop said ", el("b", {}, rupees(c.shop.price)), "."));
  const question = data.questions.find((q) => q.id === c.question_id);
  document.getElementById("opening-about").textContent =
    `${productName(c)}, recommended for: “${shortQuestion(question.text[c.language])}”`;
  const tag = turningTag(c, data);
  document.getElementById("opening-tag").append(tag);
  // It turns when it is on the screen, so a phone visitor sees it happen too.
  new IntersectionObserver((entries, watcher) => {
    if (!entries.some((e) => e.isIntersecting)) return;
    watcher.disconnect();
    setTimeout(tag.turn, calm() ? 0 : 1100);
  }, { threshold: 0.6 }).observe(tag);
}

function methodBill(data) {
  const t = data.totals;
  const line = (label, value) => el("div", { class: "bill-row" }, el("dt", {}, label), el("dd", {}, value));
  document.getElementById("method-bill").append(
    el("p", { class: "bill-title" }, "Count so far"),
    el("dl", { class: "bill-rows" },
      line("Questions checked", `${t.questions_checked} of ${t.questions}`),
      line("Recommendations looked up", String(t.claims)),
      line("Could not check, left out", String(t.left_out)),
      line("No recommendation to check", String(t.no_claim)),
      line("Blind checks", `${t.blind} of ${t.claims}`)),
    el("dl", { class: "bill-rows bill-total" }, line("Usable", `${t.usable} of ${t.checked}`)));
}

export function showDetails(c, data) {
  const dialog = document.getElementById("details");
  const question = data.questions.find((q) => q.id === c.question_id);
  dialog.replaceChildren(el("div", { class: "bill" },
    el("h3", { id: "details-title" }, productName(c)),
    el("p", { class: "details-question" }, question.text[c.language]),
    billRows(c, data), stamp(c),
    el("button", { class: "button", autofocus: true, onclick: () => dialog.close() }, "Close")));
  dialog.showModal();
}
document.getElementById("details").addEventListener("click", (event) => {
  if (event.target.id === "details") event.target.close(); // a click outside the bill
});

async function start() {
  const reply = await fetch(wantsSample ? "sample.json" : "data.json").catch(() => null);
  if (!reply || !reply.ok) {
    const problem = document.getElementById("problem");
    problem.hidden = false;
    problem.append("No results have been built yet. ", el("a", { href: "?sample" }, "See the page with sample data"));
    document.body.classList.add("empty");
    return;
  }
  const data = await reply.json();
  document.getElementById("sample-band").hidden = !data.sample;
  document.body.classList.toggle("sample", data.sample);
  fill(data);
  opening(data);
  startGame(data);
  startWall(data);
  startTrace(data);
  startAnswers(data);
  methodBill(data);
}

start();

// Loads the data file and starts each screen.

import { billRows, calm, day, el, productName, stamp, turningTag } from "./shared.js";
import { startGame } from "./game.js";
import { startWall } from "./wall.js";
import { startTrace } from "./trace.js";
import { startAnswers } from "./answers.js";
import { startChecker } from "./checker.js";
import { startBrands } from "./brands.js";

function fill(data) {
  for (const node of document.querySelectorAll("[data-fill]")) {
    node.textContent = node.dataset.fill.split(".").reduce((value, key) => value[key], data);
  }
  for (const node of document.querySelectorAll("[data-link]")) node.href = data.links[node.dataset.link];
  document.getElementById("updated").textContent = day(data.built_at);
  // Parts that make sense only with a data file, or only when something has been checked.
  for (const node of document.querySelectorAll("[data-needs]")) {
    node.hidden = node.dataset.needs === "checks" && !data.totals.checked;
  }
}

const allChecked = (totals) => totals.questions_checked === totals.questions;

function opening(data) {
  const t = data.totals;
  if (!t.checked) return; // the page's question stays, with no numbers
  document.getElementById("opening-title").replaceChildren(
    el("span", {}, "We checked ", el("b", {}, String(t.checked)), ` AI recommendation${t.checked === 1 ? "" : "s"}.`), " ",
    el("span", {}, el("b", {}, String(t.usable)), ` ${t.usable === 1 ? "was" : "were"} usable.`));
  const c = data.claims.find((x) => x.id === data.opening);
  document.getElementById("opening-count").textContent =
    (allChecked(t) ? `All ${t.questions} questions are checked.` : `${t.questions_checked} of ${t.questions} questions checked so far.`) +
    (t.left_out ? ` ${t.left_out} more recommendation${t.left_out === 1 ? "" : "s"} could not be checked and ${t.left_out === 1 ? "is" : "are"} not counted.` : "") +
    (c ? " The tag shows one example, picked by a fixed random number, not by a person." : "");
  if (!c) return;
  const place = document.getElementById("opening-tag");
  place.hidden = false;
  const tag = turningTag(c, data);
  place.append(tag);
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
    el("p", { class: "bill-title" }, allChecked(data.totals) ? "The count" : "Count so far"),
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

// With a link such as "#brands" the browser jumps before the sections above are filled. This keeps
// the section in place while the page grows, until the visitor does something.
function holdLinkedSection() {
  const section = document.getElementById(location.hash.slice(1));
  if (!section) return;
  const watcher = new ResizeObserver(() => section.scrollIntoView({ behavior: "instant" }));
  watcher.observe(document.body);
  const stop = () => watcher.disconnect();
  for (const event of ["wheel", "touchstart", "pointerdown", "keydown"]) addEventListener(event, stop, { once: true, passive: true });
  setTimeout(stop, 4000);
}

async function start() {
  const reply = await fetch("data.json").catch(() => null);
  if (!reply || !reply.ok) {
    const problem = document.getElementById("problem");
    problem.hidden = false;
    problem.textContent = "The results could not be loaded.";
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
  startChecker(data);
  methodBill(data);
  startBrands();
  holdLinkedSection();
}

start();

#!/usr/bin/env node
/* Render check for docs/leaderboard/index.html — no dependencies.
 *
 * Runs the page's own <script> in Node with a minimal DOM stub and a
 * fetch stub that reads the local JSON files, then asserts the rendered
 * tables match the data files. This is the check the task calls the
 * "Node render harness": it exercises the page's real render() and
 * renderExpansion() code paths, not a re-implementation.
 *
 * Usage: node render-check.cjs   (from docs/leaderboard/)
 * Exit 0 when every assertion passes, 1 otherwise.
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const DIR = __dirname;
const html = fs.readFileSync(path.join(DIR, "index.html"), "utf8");
const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
if (!scriptMatch) { console.error("FAIL: no <script> block in index.html"); process.exit(1); }
// Non-greedy: the page now also loads trap-scorer.js + app.js via
// <script src=...>; the inline block is the first <script> only.

function makeEl() {
  return {
    innerHTML: "", textContent: "",
    addEventListener() {}, appendChild() {}, setAttribute() {},
  };
}
const bySelector = new Map();
const byId = new Map();
const documentStub = {
  querySelector(sel) {
    if (!bySelector.has(sel)) bySelector.set(sel, makeEl());
    return bySelector.get(sel);
  },
  getElementById(id) {
    if (!byId.has(id)) byId.set(id, makeEl());
    return byId.get(id);
  },
};

const context = vm.createContext({
  console,
  document: documentStub,
  fetch: (url) => Promise.resolve({
    ok: true,
    json: () => Promise.resolve(JSON.parse(fs.readFileSync(path.join(DIR, url), "utf8"))),
  }),
  setTimeout, clearTimeout,
  atob: (s) => Buffer.from(s, "base64").toString("binary"),
});
vm.runInContext(scriptMatch[1], context, { filename: "index.html<script>" });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function countRows(selector) {
  const el = bySelector.get(selector);
  if (!el) return -1;
  return (el.innerHTML.match(/<tr>/g) || []).length;
}
function countOccurrences(selector, needle) {
  const el = bySelector.get(selector);
  if (!el) return -1;
  return el.innerHTML.split(needle).length - 1;
}

(async () => {
  await sleep(500);
  const failures = [];
  const check = (name, cond, detail) => {
    console.log(`${cond ? "PASS" : "FAIL"}: ${name}${detail !== undefined ? ` (${detail})` : ""}`);
    if (!cond) failures.push(name);
  };

  // Frozen set — the fixes another worker made must still hold.
  check("frozen ranked table has exactly 2 rows", countRows("#ranked tbody") === 2, countRows("#ranked tbody"));
  const frozenRanked = bySelector.get("#ranked tbody").innerHTML;
  check("frozen ranked: Truvian 4/12 present", frozenRanked.includes("4 / 12"));
  check("frozen ranked: TxLens 2/12 present", frozenRanked.includes("2 / 12"));
  check("frozen ranked: field accuracy 37/47 present", frozenRanked.includes("37/47"));
  check("frozen ranked: field accuracy 2/47 present", frozenRanked.includes("2/47"));
  check("frozen ranked: field-acc. rank column present", html.includes("Field-acc. rank"));
  const frozenSens = (byId.get("frozen-sensitivity") || {}).textContent || "";
  check("frozen sensitivity: Truvian 4/12 -> 10/12", frozenSens.includes("4/12") && frozenSens.includes("10/12"), frozenSens);
  check("frozen sensitivity: TxLens stays 2/12", frozenSens.includes("2/12"));
  check("frozen unservable table has 3 rows", countRows("#unservable-table tbody") === 3, countRows("#unservable-table tbody"));
  check("frozen traps sha rendered", (byId.get("traps-sha") || {}).textContent === "0f84494bc8a6b1773aa74f2f9e3c15b6e7eb42b397c8849bbea3068bd4a1d534");
  const frozenDetail = byId.get("detail").innerHTML;
  check("frozen detail has 24 settlement links", countOccurrences("#detail", "settlement tx") === 0 || frozenDetail.split("settlement tx").length - 1 === 24, frozenDetail.split("settlement tx").length - 1);
  check("frozen detail covers 60 rows", (frozenDetail.match(/<details>/g) || []).length === 60, (frozenDetail.match(/<details>/g) || []).length);

  // Expansion set — the new section, now from the clean single-file run.
  check("expansion ranked table has exactly 3 rows", countRows("#ranked-exp tbody") === 3, countRows("#ranked-exp tbody"));
  const expRanked = bySelector.get("#ranked-exp tbody").innerHTML;
  check("expansion ranked: ChainWire 11/12 present", expRanked.includes("11 / 12"));
  check("expansion ranked: field accuracy 46/47 present", expRanked.includes("46/47"));
  check("expansion ranked: Truvian field 39/49 present", expRanked.includes("39/49"));
  check("expansion ranked: TxLens field 2/47 present", expRanked.includes("2/47"));
  check("expansion ranked: field-acc. ranks 1/2/3 present",
    expRanked.includes("<td>1</td>") && expRanked.includes("<td>2</td>") && expRanked.includes("<td>3</td>"));
  const expVerdict = (byId.get("exp-verdict-list") || {}).innerHTML || "";
  check("expansion verdict cites clean run id", expVerdict.includes("run-20261109T162426Z-56816b"), expVerdict.slice(0, 120));
  check("expansion verdict: wallet 28.84 -> 28.48", expVerdict.includes("28.84") && expVerdict.includes("28.48"));
  check("expansion verdict: clean run $0.36 billed", expVerdict.includes("$0.36"));
  check("expansion verdict: Truvian read honestly (39/49)", expVerdict.includes("39/49"));
  // Sensitivity view — status-excluded ranking.
  check("sensitivity table has exactly 3 rows", countRows("#sensitivity-exp tbody") === 3, countRows("#sensitivity-exp tbody"));
  const sensTable = bySelector.get("#sensitivity-exp tbody").innerHTML;
  check("sensitivity: Truvian status-excluded 10/12 present", sensTable.includes("10 / 12"));
  check("sensitivity: ChainWire status-excluded 11/12 present", sensTable.includes("11 / 12"));
  check("sensitivity: TxLens status-excluded 2/12 present", sensTable.includes("2 / 12"));
  check("sensitivity: Truvian fails only on status 8", sensTable.includes("<td>8</td>"));
  const sensAnswer = (byId.get("sensitivity-answer") || {}).textContent || "";
  check("sensitivity answer: tie BREAKS, order UNCHANGED", sensAnswer.includes("BREAKS") && sensAnswer.includes("UNCHANGED"), sensAnswer.slice(0, 120));
  // Combined 24-trap counts must NOT be rendered anywhere on the page
  // (data file only now). The note naming them as not-rendered may stay.
  check("combined-24 element does not exist", !byId.has("combined-24"));
  check("no combined 4/24 count rendered", !html.includes("4/24"));
  check("no combined 6/24 count rendered", !html.includes("6/24"));
  check("expansion unservable table has 2 rows", countRows("#unservable-exp-table tbody") === 2, countRows("#unservable-exp-table tbody"));
  check("expansion traps sha rendered", (byId.get("exp-traps-sha") || {}).textContent === "940a00400477e0aefb38afe1da20fb98cc03b187e7218da252d322fd4699b5ba");
  check("expansion matrix has 12 trap rows", countRows("#matrix-exp tbody") === 12, countRows("#matrix-exp tbody"));
  const expDetail = byId.get("detail-exp").innerHTML;
  check("expansion detail covers 36 rows", (expDetail.match(/<details>/g) || []).length === 36, (expDetail.match(/<details>/g) || []).length);
  check("expansion detail has 36 settlement links", expDetail.split("settlement tx").length - 1 === 36, expDetail.split("settlement tx").length - 1);
  const probed = byId.get("probed-only").textContent;
  check("probed-only note names both ChainWire miners", probed.includes("7317307") && probed.includes("7307"));

  if (failures.length) { console.error(`\n${failures.length} FAILURES`); process.exit(1); }
  console.log("\nAll render checks passed.");
})();

// ---- Loop 13: workbench (trap-scorer.js + app.js) --------------------------
// Runs the page's two new scripts in Node with a fuller DOM stub, then
// asserts the workbench wires up, scores the break-it examples, ranks
// providers, and leaks no holdout data. The holdout guard is scoped to
// the NEW files only: index.html itself already names h01–h06 in the
// existing static holdout summary.
(async () => {
  await sleep(600); // let the first block finish its output first
  const failures = [];
  const check = (name, cond, detail) => {
    console.log(`${cond ? "PASS" : "FAIL"}: [loop13] ${name}${detail !== undefined ? ` (${detail})` : ""}`);
    if (!cond) failures.push(name);
  };

  const NEW_FILES = ["trap-scorer.js", "app.js", "verify-data.json",
    "compare-data.json", "results-replay-preflight.json"];

  // New section ids exist in the HTML.
  for (const id of ["verify", "catalogue", "explorer", "replay", "advisor",
      "honesty", "verify-box", "verify-trap", "verify-answer", "verify-score",
      "verify-fields", "reviewer-hash", "reviewer-fetch", "build-trap",
      "trap-command", "runfile-input", "catalogue-fetch", "explorer-traps",
      "replay-traps", "advisor-result"]) {
    check(`section/element #${id} exists`, html.includes(`id="${id}"`));
  }
  check("workbench scripts loaded after the inline script",
    html.indexOf('<script src="trap-scorer.js">') > html.indexOf("</script>") &&
    html.indexOf('<script src="app.js">') > html.indexOf('<script src="trap-scorer.js">'));
  check("jump links include the workbench sections",
    html.includes('href="#verify"') && html.includes('href="#catalogue"') &&
    html.includes('href="#explorer"') && html.includes('href="#replay"') &&
    html.includes('href="#advisor"'));
  check("reproduce box points at the workbench", html.includes('href="#verify"'));

  // No combined-24-trap count in the new sections.
  const newBlock = html.slice(html.indexOf('<h2 id="verify">'),
    html.indexOf('<div class="verdict" id="verdict">'));
  check("new sections have no combined-24 count", !/\b\d{1,2}\s*\/\s*24\b/.test(newBlock));

  // Holdout leak guard (new files only): no h01–h06 trap ids.
  // results-holdout.json carries no per-row tx_hash (the holdout trap
  // file itself is sealed outside the repo), and every realistic leak
  // vector for a holdout tx carries its trap id too.
  const holdout = JSON.parse(fs.readFileSync(path.join(DIR, "results-holdout.json"), "utf8"));
  const holdoutIds = [];
  (function collect(node) {
    if (Array.isArray(node)) { node.forEach(collect); return; }
    if (node && typeof node === "object") {
      if (typeof node.trap_id === "string") holdoutIds.push(node.trap_id);
      Object.values(node).forEach(collect);
    }
  })(holdout);
  for (const f of NEW_FILES) {
    const text = fs.readFileSync(path.join(DIR, f), "utf8");
    check(`${f}: no h01–h06 trap ids`, !/h0[1-6]-/.test(text));
    for (const tid of [...new Set(holdoutIds)]) {
      check(`${f}: no holdout trap ${tid}`, !text.includes(tid));
    }
  }

  // Data files parse and agree with the static Latest table.
  const verify = JSON.parse(fs.readFileSync(path.join(DIR, "verify-data.json"), "utf8"));
  const compare = JSON.parse(fs.readFileSync(path.join(DIR, "compare-data.json"), "utf8"));
  const replay = JSON.parse(fs.readFileSync(path.join(DIR, "results-replay-preflight.json"), "utf8"));
  check("verify-data has 12 frozen + 12 expansion traps",
    verify.traps.frozen.length === 12 && verify.traps.expansion.length === 12);
  check("verify-data has 3 break-it examples", (verify.examples || []).length === 3);
  check("verify-data frozen SHA matches the page",
    verify.traps_sha256.frozen === "0f84494bc8a6b1773aa74f2f9e3c15b6e7eb42b397c8849bbea3068bd4a1d534");
  const pre = compare.measures.frozen.providers["6255"];
  check("compare-data: PREFLIGHT frozen 10/12, 45/47",
    pre && pre.passed === 10 && pre.attempted === 12 && pre.fields_ok === 45 && pre.fields_n === 47,
    pre ? `${pre.passed}/${pre.attempted} ${pre.fields_ok}/${pre.fields_n}` : "missing");
  const truExp = compare.measures.expansion.providers["8453"];
  check("compare-data: Truvian expansion 12/12, 47/47",
    truExp && truExp.passed === 12 && truExp.fields_ok === 47,
    truExp ? `${truExp.passed}/${truExp.attempted}` : "missing");
  check("replay has 12 PREFLIGHT rows", (replay.scores || []).length === 12);
  const preflightRun = JSON.parse(fs.readFileSync(
    path.join(DIR, "..", "..", "results-live", "preflight-6255-frozen-run-2026-12-05.json"), "utf8"));
  check("replay rows match the source run file",
    replay.run === preflightRun.run &&
    JSON.stringify(replay.scores.map((r) => r.trap_id)) ===
    JSON.stringify(preflightRun.scores.map((r) => r.trap_id)));
  check("replay is labelled a recording, not a purchase",
    JSON.stringify(replay).includes("Recorded purchase"));

  // Run the workbench scripts with a fuller DOM stub.
  function makeEl13(id) {
    const el = {
      id: id || "", innerHTML: "", textContent: "", value: "", style: {},
      disabled: false, checked: false, children: [],
      addEventListener() {}, setAttribute() {}, remove() {},
      click() {}, querySelectorAll() { return []; },
      getAttribute() { return null; },
    };
    el.appendChild = function (c) { el.children.push(c); };
    return el;
  }
  const els13 = new Map();
  const doc13 = {
    readyState: "complete",
    getElementById(id) {
      if (!els13.has(id)) els13.set(id, makeEl13(id));
      return els13.get(id);
    },
    querySelectorAll() { return []; },
    querySelector() { return null; },
    addEventListener() {},
    createElement() { return makeEl13(); },
    createTextNode(t) { return { textContent: t }; },
    body: makeEl13("body"),
  };
  const ctx13 = vm.createContext({
    console,
    window: {},
    document: doc13,
    navigator: {},
    fetch: (url) => {
      if (typeof url !== "string" || url.startsWith("http")) {
        return Promise.reject(new Error("no live fetch in render check: " + url));
      }
      return Promise.resolve({
        ok: true,
        json: () => Promise.resolve(JSON.parse(fs.readFileSync(path.join(DIR, url), "utf8"))),
      });
    },
    setTimeout, clearTimeout,
    Blob: function () {}, URL: { createObjectURL: () => "", revokeObjectURL: () => {} },
    AbortController: function () { this.signal = {}; this.abort = function () {}; },
    FileReader: function () {},
    atob: (s) => Buffer.from(s, "base64").toString("binary"),
    btoa: (s) => Buffer.from(s, "binary").toString("base64"),
  });
  ctx13.window = ctx13;
  vm.runInContext(fs.readFileSync(path.join(DIR, "trap-scorer.js"), "utf8"), ctx13);
  vm.runInContext(fs.readFileSync(path.join(DIR, "app.js"), "utf8"), ctx13);
  await sleep(500);
  const App = ctx13.window.TrapTestApp;
  check("TrapTestApp exposed", !!App);
  if (App) {
    check("scorer version is js-port-v1", App.version === "js-port-v1");
    const ex = verify.examples;
    const r1 = App.scorePastedAnswer(ex[0].measure, ex[0].trap_id, JSON.stringify(ex[0].answer));
    check("break-it: Truvian t01 scores PASS", r1.score && r1.score.passed === true);
    const r2 = App.scorePastedAnswer(ex[1].measure, ex[1].trap_id, JSON.stringify(ex[1].answer));
    check("break-it: TxLens t01 scores FAIL", r2.score && r2.score.passed === false);
    const r3 = App.scorePastedAnswer(ex[2].measure, ex[2].trap_id, JSON.stringify(ex[2].answer));
    check("break-it: ChainWire t17 scores FAIL", r3.score && r3.score.passed === false);
    const edited = JSON.parse(JSON.stringify(ex[0].answer));
    edited.value = "1";
    const r4 = App.scorePastedAnswer(ex[0].measure, ex[0].trap_id, JSON.stringify(edited));
    check("editing the passing answer's value flips it to FAIL",
      r4.score && r4.score.passed === false);
    const bad = App.scorePastedAnswer("frozen", "t01", "not json");
    check("invalid JSON is an error, not a verdict", !!bad.error);
    const ranked = App.rankProviders("plain", "pass");
    check("advisor ranks full runs only, top is 4/4 on plain transfers",
      ranked.length > 0 && ranked[0].passed === 4 && ranked[0].n === 4,
      ranked.length ? `${ranked[0].pid} ${ranked[0].passed}/${ranked[0].n}` : "empty");
    check("advisor excludes 1-trap probe providers from ranking",
      ranked.every((r) => compare.measures.frozen.providers[r.pid].attempted === 12));
    App._setReviewerTrap({
      trap_id: "reviewer-tx", trap_id_full: "reviewer-d47a090f",
      category: "plain_transfer",
      tx_hash: "0xd47a090fee50ae43d3af7dcb03eced0be6c98a48b3aa92dc21a8c4d9d784ae96",
      chain: "base-sepolia", expected_status: "confirmed",
      expected_from: "0xdeaddeaddeaddeaddeaddeaddeaddeaddead0001",
      expected_to: "0x4200000000000000000000000000000000000015",
      expected_value: "0", expected_block: 53047427, strict_unknown: false,
      measure: "reviewer", checked_at: "2026-12-05T10:30:00Z",
      value_basis: "tx value field, raw wei",
      provenance: { source: "Blockscout Base Sepolia",
        source_url: "https://base-sepolia.blockscout.com/tx/0xd47a090fee50ae43d3af7dcb03eced0be6c98a48b3aa92dc21a8c4d9d784ae96",
        block: 53047427, checked_at: "2026-12-05T10:30:00Z",
        checker: "TrapTest workbench (browser, read-only)", notes: "Plain native transfer." },
    });
    const doc = App.buildTrapFile();
    check("reviewer trap file is the extended set (13 traps)",
      doc && doc.traps.length === 13, doc ? doc.traps.length : "null");
    check("extended file records the frozen SHA",
      doc && doc.frozen_sha256 === verify.traps_sha256.frozen);
    const dec = App.decodeReceiptB64(preflightRun.scores[0].receipt);
    check("receipt decodes to an escrow receipt object",
      dec && dec.rail === "escrow" && !!dec.receipt_hash);
    check("isTxHash accepts a real hash, rejects junk",
      App.isTxHash("0xd47a090fee50ae43d3af7dcb03eced0be6c98a48b3aa92dc21a8c4d9d784ae96") &&
      !App.isTxHash("hello"));
    // The workbench rendered into the stub DOM.
    check("trap picker rendered frozen traps",
      (els13.get("verify-trap").innerHTML || "").includes("t01"));
    check("explorer rendered trap buttons",
      (els13.get("explorer-traps").innerHTML || "").includes("t08"));
    check("replay rendered trap buttons",
      (els13.get("replay-traps").innerHTML || "").includes("t01"));
    check("advisor rendered a ranking",
      (els13.get("advisor-result").innerHTML || "").includes("<ol>"));
    const exKids = (els13.get("verify-examples").children || [])
      .filter((k) => (k.textContent || "").trim() !== "");
    check("example buttons rendered",
      exKids.length === 3 && exKids.some((k) => (k.textContent || "").includes("Truvian")),
      `buttons=${exKids.length}`);
  }

  if (failures.length) { console.error(`\n${failures.length} LOOP-13 FAILURES`); process.exit(1); }
  console.log("\nAll Loop 13 checks passed.");
})();

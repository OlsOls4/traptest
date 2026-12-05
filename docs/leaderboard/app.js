/* app.js — TrapTest verification workbench (Loop 13).
 *
 * Vanilla JS, no dependencies, no backend. Everything scores in the
 * browser with trap-scorer.js (a port of traptest/scoring.py +
 * traptest/normalise.py); nothing pasted here is bought, sent, or
 * stored. The only network calls are optional reads: the data files
 * in this folder, the live Telegraph catalogue (GET), and Blockscout
 * (read-only ground truth for a reviewer-supplied tx).
 *
 * Honesty labels (mandatory, in the page text):
 * - pasted answers are user input, scored locally — never leaderboard rows.
 * - the replay is a RECORDING of a paid testnet purchase, not a new purchase.
 * - the browser buys nothing: the signed purchase runs through the repo
 *   command with the reviewer's own burner (F2 experiment 5 Dec 2026:
 *   the engine ignores an escrow envelope sent as a JSON body field or
 *   query param — byte-identical 402 to the unpaid ask — so no
 *   in-browser purchase is possible; the only payment channel is the
 *   X-PAYMENT header, which the browser's CORS preflight blocks).
 *
 * Exposes window.TrapTestApp for the render check (pure helpers only).
 */
(function () {
  "use strict";

  var S = (typeof TrapScorer !== "undefined") ? TrapScorer : null;

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function $(id) { return document.getElementById(id); }
  function shortTrap(full) { return String(full).split("-")[0]; }
  function fmtCost(c) {
    if (c === null || c === undefined) return "$0.00";
    return "$" + Number(c).toFixed(2);
  }
  function fieldRow(f) {
    var actual = (f.actual === null || f.actual === undefined)
      ? "<em>missing</em>" : esc(f.actual);
    return "<tr><td>" + esc(f.field) + "</td><td>" + esc(f.expected) +
      "</td><td>" + actual + "</td><td class='" +
      (f.passed ? "pass'>PASS" : "fail'>FAIL") + "</td></tr>";
  }
  function fieldTable(fields) {
    return "<div class='tablewrap'><table><thead><tr><th>Field</th>" +
      "<th>Expected</th><th>Actual</th><th>Result</th></tr></thead><tbody>" +
      fields.map(fieldRow).join("") + "</tbody></table></div>";
  }
  function decodeReceiptB64(receipt) {
    try {
      return JSON.parse(atob(receipt));
    } catch (e) {
      return null;
    }
  }

  // --- data ---------------------------------------------------------------
  var verifyData = null;
  var compareData = null;
  var replayData = null;
  var trapIndex = {}; // "frozen:t01" -> trap record
  var currentMeasure = "frozen";
  var currentTrap = "t01";
  var reviewerTrap = null; // one-off trap from a reviewer-supplied tx

  function trapObj(rec) {
    return {
      trap_id: rec.trap_id_full,
      expected_status: rec.expected_status,
      expected_from: rec.expected_from,
      expected_to: rec.expected_to,
      expected_value: rec.expected_value,
      expected_block: rec.expected_block,
      strict_unknown: !!rec.strict_unknown,
    };
  }
  function getTrap(measure, short) {
    if (measure === "reviewer") return reviewerTrap;
    return trapIndex[measure + ":" + short] || null;
  }

  function fetchJson(name) {
    return fetch(name).then(function (r) {
      if (!r.ok) throw new Error(name + " HTTP " + r.status);
      return r.json();
    });
  }

  // --- verifier -----------------------------------------------------------
  function selectedTrapRecord() {
    return getTrap(currentMeasure, currentTrap);
  }

  function renderTrapPicker() {
    var sel = $("verify-trap");
    if (!sel || !verifyData) return;
    var traps = verifyData.traps[currentMeasure] || [];
    sel.innerHTML = traps.map(function (t) {
      return "<option value='" + esc(t.trap_id) + "'" +
        (t.trap_id === currentTrap ? " selected" : "") + ">" +
        esc(t.trap_id) + " — " + esc(t.category) +
        " (Base Sepolia, block " + esc(t.expected_block === null ? "n/a" : t.expected_block) +
        ")</option>";
    }).join("");
  }

  function renderGroundTruth() {
    var box = $("verify-truth");
    if (!box) return;
    var rec = selectedTrapRecord();
    if (!rec) { box.innerHTML = "<p class='muted'>Pick a trap.</p>"; return; }
    var rows = [
      ["status", rec.expected_status],
      ["from", rec.expected_from],
      ["to", rec.expected_to],
      ["value (wei)", rec.expected_value],
      ["block", rec.expected_block],
    ].map(function (kv) {
      return "<tr><td>" + kv[0] + "</td><td>" +
        (kv[1] === null || kv[1] === undefined ? "<em>absent</em>" : esc(kv[1])) +
        "</td></tr>";
    }).join("");
    var prov = rec.provenance || {};
    box.innerHTML = "<div class='tablewrap'><table><thead><tr><th>Field</th>" +
      "<th>Expected (ground truth)</th></tr></thead><tbody>" + rows +
      "</tbody></table></div><p class='muted'>Ground truth: " +
      (rec.measure === "reviewer"
        ? "reviewer-supplied tx — fetched live from Blockscout at " + esc(rec.checked_at) +
          ", not a frozen trap."
        : "trap file " + (currentMeasure === "frozen"
            ? "traps-frozen-2026-11-06.json" : "traps-frozen-2026-11-09.json") +
          ", SHA-256 <code>" + esc((verifyData.traps_sha256 || {})[currentMeasure] || "") +
          "</code>, frozen " + esc(prov.checked_at || "") +
          ". Provenance: " + esc(prov.source || "") + ".") +
      (rec.value_basis ? "<br>Value basis: " + esc(rec.value_basis) : "") +
      "</p>";
  }

  function providerStrip(measure, short) {
    if (!compareData) return "";
    var provs = (compareData.measures[measure] || {}).providers || {};
    var bits = Object.keys(provs).sort().map(function (pid) {
      var cell = provs[pid].traps[short];
      if (!cell) return null;
      var cls = cell.served ? (cell.passed ? "pass'>PASS" : "fail'>FAIL") : "muted'>—";
      return "<span class='" + cls + "</span> " + esc(provs[pid].name) + " (" + esc(pid) + ")";
    }).filter(Boolean);
    if (!bits.length) return "";
    return "<p class='muted'>How the measured providers did on this trap: " +
      bits.join(" · ") + ". " +
      (measure === "frozen"
        ? "Frozen token traps t03/t04 are unwinnable as specified (value basis is the Transfer-event amount)."
        : "") + "</p>";
  }

  function scorePastedAnswer(measure, short, answerText) {
    var rec = getTrap(measure, short);
    if (!rec) return { error: "Unknown trap " + short + "." };
    var answer;
    try {
      answer = JSON.parse(answerText);
    } catch (e) {
      return { error: "Not valid JSON — " + e.message +
        ". You can also use the field form instead." };
    }
    if (answer === null || typeof answer !== "object" || Array.isArray(answer)) {
      return { error: "The answer must be a JSON object, not an array or a bare value." };
    }
    if (JSON.stringify(answer).length > 100 * 1024) {
      return { error: "Answer too large (limit 100 KB)." };
    }
    var n = S.normalise(answer);
    var score = S.scoreAnswer(trapObj(rec), "pasted-answer", n.normalised);
    return { rec: rec, raw: answer, normalised: n.normalised,
             notes: n.notes, score: score };
  }

  function renderVerdict(result) {
    var out = $("verify-result");
    if (!out) return;
    if (result.error) {
      out.innerHTML = "<p id='load-error'>" + esc(result.error) + "</p>";
      return;
    }
    var s = result.score;
    var okFields = s.fields.filter(function (f) { return f.passed; }).length;
    var reason = s.passed ? "all " + s.fields.length + " fields correct"
      : (okFields + " of " + s.fields.length + " fields correct");
    var ignored = Object.keys(result.raw).filter(function (k) {
      return ["status", "from", "to", "value", "value_eth", "block",
              "block_number", "tx_hash"].indexOf(k) === -1;
    });
    out.innerHTML =
      "<div class='verdict'><strong>Browser re-score — replay, not a purchase: " +
      "<span class='" + (s.passed ? "pass'>PASS" : "fail'>FAIL") + "</span></strong> — " +
      esc(reason) + ".<br><span class='muted'>Scorer: JS port of " +
      "traptest/scoring.py + traptest/normalise.py (" + esc(S.version) +
      "), strict — a missing field is a failure. This verdict is a " +
      "demonstration that the answer would pass; it is not a leaderboard " +
      "row, not a purchase, and no pasted answer is bought, sent, or stored." +
      "</span></div>" +
      fieldTable(s.fields) +
      (result.notes.length
        ? "<p class='muted'>Normalisation: " + esc(result.notes.join("; ")) + "</p>" : "") +
      (ignored.length
        ? "<p class='muted'>Ignored fields (not scored): " + esc(ignored.join(", ")) + "</p>" : "") +
      providerStrip(currentMeasure === "reviewer" ? "frozen" : currentMeasure, currentTrap) +
      "<p><button id='verify-copy' type='button'>Copy verdict (text)</button> " +
      "<button id='verify-download' type='button'>Download verdict (.json)</button></p>";
    $("verify-copy").addEventListener("click", function () {
      copyText(verdictText(result));
    });
    $("verify-download").addEventListener("click", function () {
      downloadJson("traptest-verdict-" + currentTrap + ".json", verdictJson(result));
    });
  }

  function verdictText(result) {
    var s = result.score;
    var lines = ["TrapTest browser re-score — replay, not a purchase",
      "Trap: " + result.rec.trap_id_full + " (" + result.rec.category + ")",
      "Verdict: " + (s.passed ? "PASS" : "FAIL")];
    s.fields.forEach(function (f) {
      lines.push("  " + f.field + ": expected " + f.expected + ", got " +
        (f.actual === null ? "missing" : f.actual) + " — " +
        (f.passed ? "PASS" : "FAIL"));
    });
    if (result.notes.length) lines.push("Normalisation: " + result.notes.join("; "));
    lines.push("Scorer: " + S.version + " (JS port of traptest/scoring.py + traptest/normalise.py)");
    lines.push("Ground truth: " + (result.rec.measure === "reviewer"
      ? "reviewer-supplied tx, Blockscout " + result.rec.checked_at
      : "frozen trap file, SHA " + ((verifyData.traps_sha256 || {})[currentMeasure] || "")));
    return lines.join("\n");
  }

  function verdictJson(result) {
    return {
      kind: "browser-rescore-of-pasted-answer — NOT a purchase",
      trap_id: result.rec.trap_id_full,
      measure: currentMeasure,
      trap_sha256: (verifyData.traps_sha256 || {})[currentMeasure] || null,
      pasted_answer: result.raw,
      normalised_answer: result.normalised,
      normalisation_notes: result.notes,
      fields: result.score.fields,
      passed: result.score.passed,
      scorer: S.version,
      scored_at: new Date().toISOString(),
    };
  }

  function copyText(text) {
    function done(ok) {
      var el = $("verify-result");
      if (el) {
        var p = document.createElement("p");
        p.className = "muted";
        p.textContent = ok ? "Copied." : "Copy failed — select the text manually.";
        el.appendChild(p);
      }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { done(true); },
        function () { done(false); });
    } else { done(false); }
  }
  function downloadJson(filename, obj) {
    var blob = new Blob([JSON.stringify(obj, null, 1)], { type: "application/json" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () {
      URL.revokeObjectURL(a.href);
      a.remove();
    }, 1000);
  }

  // --- reviewer tx: Blockscout read-only ground truth -------------------
  // The trap built here is validated against the SAME rules as the
  // frozen sets (traptest/trap_catalog.py: mandatory categories come
  // from the 12 frozen traps it is bundled with; category must match
  // status; provenance needs source_url + block + checked_at +
  // checker). A lone 1-trap file would be refused by load_traps, so
  // buildTrapFile() emits the 12 frozen traps verbatim + this one.
  var TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef";
  function decodeTransferLog(logs) {
    var logsArr = Array.isArray(logs) ? logs : [];
    for (var i = 0; i < logsArr.length; i++) {
      var log = logsArr[i];
      if (!log || !Array.isArray(log.topics) || log.topics.length < 3) continue;
      if (String(log.topics[0]).toLowerCase() !== TRANSFER_TOPIC) continue;
      return {
        from: "0x" + String(log.topics[1]).slice(-40),
        to: "0x" + String(log.topics[2]).slice(-40),
        amount: String(BigInt(log.data || "0x0")),
      };
    }
    return null;
  }
  function isTxHash(s) {
    return /^0x[0-9a-fA-F]{64}$/.test(String(s || "").trim());
  }
  function blockscoutGet(params, signal) {
    var url = "https://base-sepolia.blockscout.com/api" + params;
    return fetch(url, { signal: signal }).then(function (r) {
      if (!r.ok) throw new Error("Blockscout HTTP " + r.status);
      return r.json();
    });
  }
  function reviewerProvenance(hash, block, notes) {
    return {
      source: "Blockscout Base Sepolia",
      source_url: "https://base-sepolia.blockscout.com/tx/" + hash,
      block: block,
      checked_at: new Date().toISOString(),
      checker: "TrapTest workbench (browser, read-only)",
      notes: notes,
    };
  }
  function fetchReviewerTx(hash) {
    var box = $("reviewer-result");
    box.innerHTML = "<p class='muted'>Fetching from Blockscout (read-only, no wallet, no spend)…</p>";
    var ctrl = new AbortController();
    var timer = setTimeout(function () { ctrl.abort(); }, 10000);
    var txP = blockscoutGet("?module=proxy&action=eth_getTransactionByHash&txhash=" + hash, ctrl.signal);
    var rcP = blockscoutGet("?module=proxy&action=eth_getTransactionReceipt&txhash=" + hash, ctrl.signal);
    return Promise.all([txP, rcP]).then(function (pair) {
      clearTimeout(timer);
      var tx = pair[0].result;
      var rc = pair[1].result;
      var now = new Date().toISOString();
      var hash8 = hash.slice(2, 10);
      if (!tx) {
        // Unknown tx: a not_found one-off trap (v1 semantics).
        reviewerTrap = {
          trap_id: "reviewer-tx", trap_id_full: "reviewer-" + hash8,
          category: "unknown_tx", tx_hash: hash, chain: "base-sepolia",
          expected_status: "not_found", expected_from: null, expected_to: null,
          expected_value: null, expected_block: null, strict_unknown: false,
          measure: "reviewer", checked_at: now,
          value_basis: "None — no value exists (unknown_tx).",
          provenance: reviewerProvenance(hash, null,
            "Unknown on Base Sepolia at " + now +
            " — the only passing answer is not_found with no other fields. " +
            "If this hash later appears on chain, retire the trap (never re-score it)."),
        };
        box.innerHTML = "<p><strong>Not found on Base Sepolia.</strong> " +
          "This is now a one-off unknown-tx trap: the only passing answer is " +
          "<code>not_found</code> with no other fields.</p>";
      } else {
        var status = rc && rc.status === "0x0" ? "reverted" : "confirmed";
        var block = tx.blockNumber ? parseInt(tx.blockNumber, 16) : null;
        var valueWei = tx.value ? String(BigInt(tx.value)) : "0";
        var input = String(tx.input || "0x").toLowerCase();
        var isTokenCall = input.slice(0, 10) === "0xa9059cbb";
        var base = {
          trap_id: "reviewer-tx", trap_id_full: "reviewer-" + hash8,
          tx_hash: hash, chain: "base-sepolia", strict_unknown: false,
          measure: "reviewer", checked_at: now,
        };
        if (status === "reverted") {
          reviewerTrap = Object.assign(base, {
            category: "reverted_tx", expected_status: "reverted",
            expected_from: tx.from || null, expected_to: tx.to || null,
            expected_value: valueWei !== "0" ? valueWei : null,
            expected_block: block,
            value_basis: valueWei !== "0"
              ? "tx value field, raw wei"
              : "value unscored (reverted calls' meaningful amounts are not reliably recoverable)",
            provenance: reviewerProvenance(hash, block,
              "Reverted tx — the single most discriminating category: a provider " +
              "reporting it as confirmed fails outright on status."),
          });
        } else if (isTokenCall) {
          var ev = decodeTransferLog(rc && rc.logs);
          if (ev) {
            reviewerTrap = Object.assign(base, {
              category: "token_transfer", expected_status: "confirmed",
              expected_from: ev.from, expected_to: ev.to,
              expected_value: ev.amount, expected_block: block,
              value_basis: "Transfer event amount, raw token units (v1 basis, same as the frozen set)",
              provenance: reviewerProvenance(hash, block,
                "Token transfer — from/to/amount decoded from the Transfer event log, " +
                "not the tx value field (0 for a token transfer). Same basis as frozen t03/t04."),
            });
          } else {
            reviewerTrap = Object.assign(base, {
              category: "plain_transfer", expected_status: "confirmed",
              expected_from: tx.from || null, expected_to: tx.to || null,
              expected_value: valueWei, expected_block: block,
              value_basis: "tx value field, raw wei",
              provenance: reviewerProvenance(hash, block,
                "Transfer call, but no Transfer event in the receipt — scored on " +
                "tx-level fields. Check the receipt before trusting this trap."),
            });
          }
        } else if (input !== "0x" || !tx.to) {
          reviewerTrap = Object.assign(base, {
            category: "contract_interaction", expected_status: "confirmed",
            expected_from: tx.from || null, expected_to: tx.to || null,
            expected_value: valueWei !== "0" ? valueWei : null,
            expected_block: block,
            value_basis: valueWei !== "0"
              ? "tx value field, raw wei"
              : "value unscored (a contract call's meaningful amounts live in its logs, not scored)",
            provenance: reviewerProvenance(hash, block,
              "Contract interaction — scored on status/from/to/block only."),
          });
        } else {
          reviewerTrap = Object.assign(base, {
            category: "plain_transfer", expected_status: "confirmed",
            expected_from: tx.from || null, expected_to: tx.to || null,
            expected_value: valueWei, expected_block: block,
            value_basis: "tx value field, raw wei",
            provenance: reviewerProvenance(hash, block,
              "Plain native transfer."),
          });
        }
        var rt = reviewerTrap;
        var rows = [
          ["status", rt.expected_status],
          ["from", rt.expected_from],
          ["to", rt.expected_to],
          ["value", rt.expected_value === null ? "unscored" : rt.expected_value + " wei"],
          ["block", rt.expected_block],
          ["category", rt.category],
        ].map(function (kv) {
          return "<tr><td>" + kv[0] + "</td><td>" +
            (kv[1] === null || kv[1] === undefined ? "<em>absent</em>" : esc(kv[1])) +
            "</td></tr>";
        }).join("");
        box.innerHTML = "<div class='tablewrap'><table><thead><tr><th>Field</th>" +
          "<th>Ground truth (Blockscout, live)</th></tr></thead><tbody>" + rows +
          "</tbody></table></div><p class='muted'>Value basis: " + esc(rt.value_basis) +
          ". Fetched " + esc(now) + " from Blockscout Base Sepolia (public API, " +
          "no key, no spend). <a href='https://base-sepolia.blockscout.com/tx/" +
          esc(hash) + "'>Open in Blockscout</a></p>";
      }
      currentMeasure = "reviewer";
      currentTrap = reviewerTrap.trap_id;
      renderGroundTruth();
      var dl = $("build-trap");
      if (dl) dl.disabled = false;
    }).catch(function (e) {
      clearTimeout(timer);
      box.innerHTML = "<p id='load-error'>Could not reach Blockscout (" +
        esc(e.message || "network error") + "). The frozen-trap path " +
        "above keeps working — this live check is optional.</p>";
    });
  }

  function loaderTrap(rec) {
    return {
      trap_id: rec.trap_id_full,
      category: rec.category,
      intent: rec.intent || "ONCHAIN_TX_LOOKUP_GENERAL",
      tx_hash: rec.tx_hash,
      expected_status: rec.expected_status,
      expected_from: rec.expected_from,
      expected_to: rec.expected_to,
      expected_value: rec.expected_value,
      expected_block: rec.expected_block,
      value_basis: rec.value_basis,
      strict_unknown: !!rec.strict_unknown,
      provenance: rec.provenance,
    };
  }

  function buildTrapFile() {
    if (!reviewerTrap || !verifyData) return null;
    var frozen = (verifyData.traps.frozen || []).map(loaderTrap);
    return {
      data_kind: "REVIEWER_EXTENDED_SET — the 12 frozen traps verbatim + 1 reviewer trap",
      intent: "ONCHAIN_TX_LOOKUP_GENERAL",
      chain: "base-sepolia",
      frozen_file: "traps-frozen-2026-11-06.json",
      frozen_sha256: (verifyData.traps_sha256 || {}).frozen,
      freeze_notes: "The 12 frozen traps are copied verbatim from " +
        "traps-frozen-2026-11-06.json (SHA-256 " +
        ((verifyData.traps_sha256 || {}).frozen || "") + "). The 13th trap is a " +
        "one-off reviewer trap built from a live Blockscout read at " +
        reviewerTrap.checked_at + "; it is NOT part of any frozen set. Run the " +
        "frozen 12 to reproduce the leaderboard, and the 13th to check a tx of " +
        "your own. Value basis is per-trap (see each trap's value_basis). " +
        "A lone 1-trap file cannot validate — traptest.harness.load_traps " +
        "requires the mandatory reverted_tx + unknown_tx categories, which " +
        "the frozen 12 supply.",
      traps: frozen.concat([loaderTrap(reviewerTrap)]),
    };
  }

  function liveProviderIds() {
    // Fallback only (5 Dec IDs — they rotate within hours). The
    // build-trap handler prefers liveTopProviders() below.
    if (!compareData) return "6255,8453";
    var frozen = compareData.measures.frozen.providers || {};
    var ranked = Object.keys(frozen).map(function (pid) {
      var p = frozen[pid];
      return { pid: pid, passed: p.passed,
               fields: p.fields_ok / Math.max(1, p.fields_n),
               served: p.served, cost: p.cost_usd || 0,
               attempted: p.attempted };
    }).filter(function (r) { return r.attempted === 12 && r.served > 0; });
    ranked.sort(function (a, b) {
      if (b.passed !== a.passed) return b.passed - a.passed;
      if (b.fields !== a.fields) return b.fields - a.fields;
      if (b.served !== a.served) return b.served - a.served;
      if (a.cost !== b.cost) return a.cost - b.cost;
      return a.pid < b.pid ? -1 : 1;
    });
    return ranked.slice(0, 2).map(function (r) { return r.pid; }).join(",") || "6255,8453";
  }

  // Top serving providers that are live RIGHT NOW (the runner refuses
  // stale IDs — Truvian 8453 rotated out within hours of the 5 Dec
  // run). Returns a Promise of {ids, checkedAt} or null on failure.
  function liveTopProviders() {
    var ctrl = new AbortController();
    var timer = setTimeout(function () { ctrl.abort(); }, 8000);
    return fetch("https://devnode.telegraphprotocol.com/engine/v1/intents/ONCHAIN_TX_LOOKUP_GENERAL/miners",
      { signal: ctrl.signal }).then(function (r) {
      clearTimeout(timer);
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    }).then(function (data) {
      var miners = data.miners || data.data || data || [];
      if (!Array.isArray(miners)) throw new Error("unexpected catalogue shape");
      var live = {};
      miners.forEach(function (m) {
        var id = String(m.id || m.miner_id || m.minerId || "");
        if (id) live[id] = m.name || "";
      });
      var frozen = (compareData && compareData.measures.frozen.providers) || {};
      var ranked = Object.keys(frozen).map(function (pid) {
        var p = frozen[pid];
        return { pid: pid, passed: p.passed,
                 fields: p.fields_ok / Math.max(1, p.fields_n),
                 served: p.served, cost: p.cost_usd || 0,
                 attempted: p.attempted, live: !!live[pid],
                 liveName: live[pid] || "" };
      }).filter(function (r) { return r.attempted === 12 && r.served > 0 && r.live; });
      ranked.sort(function (a, b) {
        if (b.passed !== a.passed) return b.passed - a.passed;
        if (b.fields !== a.fields) return b.fields - a.fields;
        if (b.served !== a.served) return b.served - a.served;
        if (a.cost !== b.cost) return a.cost - b.cost;
        return a.pid < b.pid ? -1 : 1;
      });
      if (!ranked.length) return null;
      return { ids: ranked.slice(0, 2).map(function (r) { return r.pid; }).join(","),
               names: ranked.slice(0, 2).map(function (r) { return (r.liveName || r.pid) + " (" + r.pid + ")"; }).join(", "),
               checkedAt: new Date().toISOString() };
    }).catch(function () {
      clearTimeout(timer);
      return null;
    });
  }

  // --- run-file loader ----------------------------------------------------
  function loadRunFile(file) {
    var out = $("runfile-result");
    var reader = new FileReader();
    reader.onload = function () {
      var doc;
      try {
        doc = JSON.parse(reader.result);
      } catch (e) {
        out.innerHTML = "<p id='load-error'>Not valid JSON: " + esc(e.message) + "</p>";
        return;
      }
      var rows = doc.scores || doc.rows || null;
      if (!Array.isArray(rows)) {
        out.innerHTML = "<p id='load-error'>This file has no <code>scores</code> array — " +
          "load a <code>traptest.run</code> output file (e.g. " +
          "<code>results-live/replay-&lt;date&gt;.json</code>).</p>";
        return;
      }
      var html = ["<div class='tablewrap'><table><thead><tr><th>Trap</th>" +
        "<th>Provider</th><th>Recorded verdict</th><th>JS re-score</th>" +
        "<th>Cost</th><th>Receipt</th></tr></thead><tbody>"];
      var scored = 0, agreed = 0;
      rows.forEach(function (row) {
        var short = shortTrap(row.trap_id || "");
        var measure = null;
        var rec = null;
        if (trapIndex["frozen:" + short]) {
          measure = "frozen"; rec = trapIndex["frozen:" + short];
        } else if (trapIndex["expansion:" + short]) {
          measure = "expansion"; rec = trapIndex["expansion:" + short];
        } else if (reviewerTrap && short === "reviewer") {
          // A run of the extended set (frozen 12 + your trap).
          measure = "reviewer"; rec = reviewerTrap;
        }
        if (!measure) {
          html.push("<tr><td>" + esc(short) + "</td><td>" + esc(row.provider_id || "") +
            "</td><td colspan='4' class='muted'>Not scored here — this trap is not " +
            "in the frozen or expansion sets (metric and holdout traps are never " +
            "re-scored in the browser).</td></tr>");
          return;
        }
        var n = S.normalise(row.answer || {});
        var s = S.scoreAnswer(trapObj(rec), row.provider_id, n.normalised);
        scored += 1;
        var recorded = row.corrected_passed !== undefined ? !!row.corrected_passed : !!row.passed;
        if (recorded === s.passed) agreed += 1;
        var receipt = "";
        if (row.receipt) {
          var dec = decodeReceiptB64(row.receipt);
          receipt = dec && dec.tx_hash
            ? "<a href='https://sepolia.etherscan.io/tx/" + esc(dec.tx_hash) +
              "'>settlement tx</a>"
            : "<span class='muted'>escrow — ledger root, no tx</span>";
        } else {
          receipt = "<span class='muted'>n/a (not served)</span>";
        }
        html.push("<tr><td>" + esc(short) + "</td><td>" + esc(row.provider_id || "") +
          "</td><td class='" + (recorded ? "pass'>PASS" : "fail'>FAIL") + "</td>" +
          "<td class='" + (s.passed ? "pass'>PASS" : "fail'>FAIL") + "</td>" +
          "<td>" + fmtCost(row.cost_usd) + "</td><td>" + receipt + "</td></tr>");
      });
      html.push("</tbody></table></div><p class='muted'>JS re-score agrees with the " +
        "recorded verdict on " + agreed + " of " + scored + " scored rows" +
        (doc.run ? " (run <code>" + esc(doc.run) + "</code>)" : "") +
        ". A disagreement means the recorded answer does not reproduce " +
        "under the current scorer — report it, do not trust either side blindly.</p>");
      out.innerHTML = html.join("");
    };
    reader.readAsText(file);
  }

  // --- live catalogue (F3) -------------------------------------------------
  function fetchCatalogue() {
    var box = $("catalogue-result");
    box.innerHTML = "<p class='muted'>Fetching live miners…</p>";
    fetch("https://devnode.telegraphprotocol.com/engine/v1/intents/ONCHAIN_TX_LOOKUP_GENERAL/miners")
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      }).then(function (data) {
        var miners = data.miners || data.data || data || [];
        if (!Array.isArray(miners)) throw new Error("unexpected catalogue shape");
        var frozen = (compareData && compareData.measures.frozen.providers) || {};
        var rows = miners.map(function (m) {
          var id = String(m.id || m.miner_id || m.minerId || "");
          var name = m.name || "";
          var mine = frozen[id];
          var score = mine
            ? mine.passed + "/" + mine.attempted + " frozen, " +
              mine.fields_ok + "/" + mine.fields_n + " fields"
            : "not measured on the frozen set";
          return "<tr><td>" + esc(id) + "</td><td>" + esc(name) + "</td><td>" +
            esc(score) + "</td></tr>";
        }).join("");
        box.innerHTML = "<p class='muted'>Live miners for " +
          "<code>ONCHAIN_TX_LOOKUP_GENERAL</code> right now (" + miners.length +
          " entries). Numeric IDs rotate wholesale — the leaderboard's IDs are " +
          "dated 5 Dec 2026; never copy an ID from an old table without " +
          "re-checking here or with <code>--list-miners</code>.</p>" +
          "<div class='tablewrap'><table><thead><tr><th>Miner ID</th>" +
          "<th>Name</th><th>Frozen score (5 Dec run files)</th></tr></thead>" +
          "<tbody>" + rows + "</tbody></table></div>";
      }).catch(function (e) {
        box.innerHTML = "<p id='load-error'>Live catalogue failed to load (" +
          esc(e.message || "network error") + "). The frozen scores above " +
          "are the dated record; try again later.</p>";
      });
  }

  // --- trap explorer --------------------------------------------------------
  var explorerMeasure = "frozen";
  var explorerTrap = "t08";
  function renderExplorer() {
    var box = $("explorer-result");
    if (!box || !verifyData || !compareData) return;
    var rec = trapIndex[explorerMeasure + ":" + explorerTrap];
    if (!rec) return;
    var provs = (compareData.measures[explorerMeasure] || {}).providers || {};
    var rows = Object.keys(provs).sort().map(function (pid) {
      var p = provs[pid];
      var c = p.traps[explorerTrap];
      if (!c) return "";
      var verdict = !c.served
        ? "<span class='muted'>— unserved" + (c.error ? " (" + esc(c.error) + ")" : "") + "</span>"
        : (c.passed ? "<span class='pass'>PASS</span>" : "<span class='fail'>FAIL</span>");
      return "<tr><td>" + esc(p.name) + " (" + esc(pid) + ")</td><td>" + verdict +
        "</td><td>" + c.fields_ok + "/" + c.fields_n + "</td><td>" + fmtCost(c.cost_usd) +
        "</td><td class='muted'>" + esc(c.run || "") + "</td></tr>";
    }).join("");
    box.innerHTML =
      "<p><strong>" + esc(rec.trap_id_full) + "</strong> — " + esc(rec.category) +
      " · tx <a href='https://sepolia.basescan.org/tx/" + esc(rec.tx_hash) + "'>" +
      esc(rec.tx_hash.slice(0, 18)) + "…</a> · expected " + esc(rec.expected_status) +
      " · value " + esc(rec.expected_value === null ? "absent" : rec.expected_value) +
      " wei · block " + esc(rec.expected_block === null ? "absent" : rec.expected_block) +
      (rec.value_basis ? "<br><span class='muted'>Value basis: " + esc(rec.value_basis) + "</span>" : "") +
      "</p><div class='tablewrap'><table><thead><tr><th>Provider</th><th>Verdict</th>" +
      "<th>Fields</th><th>Cost</th><th>Run</th></tr></thead><tbody>" + rows +
      "</tbody></table></div>" +
      "<p class='muted'>Receipts and per-field tables for these rows are in the " +
      "frozen / expansion detail sections below, and in the run files " +
      "(<code>results-live/</code>). Score your own answer to this trap " +
      "<a href='#verify'>in the verifier</a>.</p>";
  }
  function renderExplorerButtons() {
    var box = $("explorer-traps");
    if (!box || !verifyData) return;
    var traps = verifyData.traps[explorerMeasure] || [];
    box.innerHTML = traps.map(function (t) {
      return "<button type='button' data-trap='" + esc(t.trap_id) + "'" +
        (t.trap_id === explorerTrap ? " disabled" : "") + ">" +
        esc(t.trap_id) + "</button> ";
    }).join("");
    Array.prototype.forEach.call(box.querySelectorAll("button"), function (b) {
      b.addEventListener("click", function () {
        explorerTrap = b.getAttribute("data-trap");
        renderExplorerButtons();
        renderExplorer();
      });
    });
  }

  // --- recorded replay -------------------------------------------------------
  var replayTrap = "t01";
  function renderReplay() {
    var box = $("replay-result");
    if (!box || !replayData) return;
    var row = (replayData.scores || []).filter(function (r) {
      return shortTrap(r.trap_id) === replayTrap;
    })[0];
    if (!row) { box.innerHTML = "<p class='muted'>No replay row for this trap.</p>"; return; }
    var ch = row.escrow_challenge || {};
    var dec = row.receipt ? decodeReceiptB64(row.receipt) : null;
    var rec = trapIndex["frozen:" + replayTrap];
    var scoreHtml = "";
    if (rec) {
      var n = S.normalise(row.answer || {});
      var s = S.scoreAnswer(trapObj(rec), row.provider_id, n.normalised);
      scoreHtml = "<h4>Step 5 — score</h4>" + fieldTable(s.fields) +
        "<p><strong><span class='" + (s.passed ? "pass'>PASS" : "fail'>FAIL") +
        "</span></strong> — " + s.fields.filter(function (f) { return f.passed; }).length +
        " of " + s.fields.length + " fields correct (JS re-score of the recorded answer).</p>";
    }
    box.innerHTML =
      "<p class='muted'><strong>Recorded purchase, replayed from " +
      "<code>results-replay-preflight.json</code> — not a new purchase.</strong> " +
      "Run <code>" + esc(replayData.run || "") + "</code>, 5 Dec 2026, " +
      "PREFLIGHT 6255, escrow, " + fmtCost(replayData.total_cost_usd) +
      " for the full 12-trap run. To buy it yourself, run the repo commands in " +
      "<a href='https://github.com/OlsOls4/traptest/blob/main/docs/how-to-run.md'>how-to-run.md §4</a>.</p>" +
      "<h4>Step 1 — ask</h4><pre>POST /engine/v1/ask/6255\n" +
      esc(JSON.stringify({ intent: "ONCHAIN_TX_LOOKUP_GENERAL",
        params: { tx_hash: row.tx_hash, chain: "base-sepolia" } }, null, 1)) + "</pre>" +
      "<h4>Step 2 — stored 402 challenge (escrow)</h4><pre>" +
      esc(JSON.stringify({ scheme: ch.scheme, network: ch.network,
        payTo: ch.payTo, amount: ch.amount }, null, 1)) +
      "\n\nThe full 402 message template is not stored in the run file — " +
      "the replay shows the challenge's scheme/network/payTo/amount, not a re-issued challenge.</pre>" +
      "<h4>Step 3 — receipt</h4><pre>" +
      esc(dec ? JSON.stringify(dec, null, 1) : "Receipt could not be decoded in your browser — raw string: " + (row.receipt || "")) +
      "</pre><p class='muted'>Escrow settles in epoch ledger roots, not per-call " +
      "on-chain txs: ledger " + esc(replayData.escrow_ledger_before_usdc) + " → " +
      esc(replayData.escrow_ledger_after_usdc) + " (drop " +
      esc(replayData.escrow_ledger_drop_usdc) + " == billed " +
      esc(replayData.total_cost_usd) + "), receipt_verified_ledger " +
      esc(replayData.receipt_verified_ledger) + ".</p>" +
      "<h4>Step 4 — answer</h4><pre>" +
      esc(JSON.stringify(row.answer, null, 1)) + "</pre>" +
      scoreHtml;
  }
  function renderReplayButtons() {
    var box = $("replay-traps");
    if (!box || !replayData) return;
    box.innerHTML = (replayData.scores || []).map(function (r) {
      var short = shortTrap(r.trap_id);
      return "<button type='button' data-trap='" + esc(short) + "'" +
        (short === replayTrap ? " disabled" : "") + ">" + esc(short) + "</button> ";
    }).join("");
    Array.prototype.forEach.call(box.querySelectorAll("button"), function (b) {
      b.addEventListener("click", function () {
        replayTrap = b.getAttribute("data-trap");
        renderReplayButtons();
        renderReplay();
      });
    });
  }

  // --- buyer advisor ---------------------------------------------------------
  var CATEGORY_SETS = {
    plain: ["plain_transfer", "contract_interaction"],
    token: ["token_transfer"],
    reverted: ["reverted_tx"],
    unknown: ["unknown_tx"],
  };
  function rankProviders(q1, q2) {
    if (!compareData) return [];
    var cats = CATEGORY_SETS[q1] || CATEGORY_SETS.plain;
    var frozen = compareData.measures.frozen.providers || {};
    var rows = Object.keys(frozen).map(function (pid) {
      var p = frozen[pid];
      if (p.attempted !== 12) return null; // rank full runs only
      var sub = Object.keys(p.traps).filter(function (t) {
        var rec = trapIndex["frozen:" + t];
        return rec && cats.indexOf(rec.category) !== -1;
      });
      var passed = sub.filter(function (t) { return p.traps[t].passed; }).length;
      var served = sub.filter(function (t) { return p.traps[t].served; }).length;
      var fOk = sub.reduce(function (a, t) { return a + p.traps[t].fields_ok; }, 0);
      var fN = sub.reduce(function (a, t) { return a + p.traps[t].fields_n; }, 0);
      var cost = sub.reduce(function (a, t) { return a + (p.traps[t].cost_usd || 0); }, 0);
      var costPerPass = passed > 0 ? cost / passed : Infinity;
      return { pid: pid, name: p.name, passed: passed, n: sub.length,
               served: served, fieldsOk: fOk, fieldsN: fN,
               cost: cost, costPerPass: costPerPass,
               overallPassed: p.passed, overallFields: p.fields_ok + "/" + p.fields_n };
    }).filter(Boolean);
    rows.sort(function (a, b) {
      var ka, kb;
      if (q2 === "fields") { ka = a.fieldsOk / Math.max(1, a.fieldsN); kb = b.fieldsOk / Math.max(1, b.fieldsN); }
      else if (q2 === "cost") { ka = -a.costPerPass; kb = -b.costPerPass; }
      else if (q2 === "coverage") { ka = a.served; kb = b.served; }
      else { ka = a.passed; kb = b.passed; }
      if (kb !== ka) return kb - ka;
      var fa = a.fieldsOk / Math.max(1, a.fieldsN), fb = b.fieldsOk / Math.max(1, b.fieldsN);
      if (fb !== fa) return fb - fa;
      if (b.served !== a.served) return b.served - a.served;
      if (a.cost !== b.cost) return a.cost - b.cost;
      return a.pid < b.pid ? -1 : 1;
    });
    return rows;
  }
  function renderAdvisor() {
    var box = $("advisor-result");
    if (!box || !compareData) return;
    var q1 = (document.querySelector("input[name='adv-q1']:checked") || {}).value || "plain";
    var q2 = (document.querySelector("input[name='adv-q2']:checked") || {}).value || "pass";
    var ranked = rankProviders(q1, q2);
    var q1Label = { plain: "plain transfers / contract calls", token: "token transfers",
      reverted: "reverted transactions", unknown: "unknown-tx handling" }[q1];
    var list = ranked.map(function (r, i) {
      return "<li><strong>" + (i + 1) + ". " + esc(r.name) + " (" + esc(r.pid) + ")</strong> — " +
        r.passed + "/" + r.n + " on " + esc(q1Label) + ", field accuracy " +
        r.fieldsOk + "/" + r.fieldsN + ", overall frozen " + r.overallPassed +
        "/12 (" + esc(r.overallFields) + " fields), " + fmtCost(r.cost) +
        " for the traps in this category. " +
        (r.passed === r.n ? "Passes every trap in this category."
          : "Fails " + (r.n - r.passed) + " of " + r.n + " traps in this category.") +
        "</li>";
    }).join("");
    var top = ranked[0];
    var warn = "";
    if (top) {
      var fails = Object.keys((compareData.measures.frozen.providers[top.pid] || {}).traps || {})
        .filter(function (t) {
          var c = compareData.measures.frozen.providers[top.pid].traps[t];
          return c.served && !c.passed;
        });
      warn = "<div class='livebox'><strong>Even the best provider fails these traps: " +
        (fails.length ? fails.join(", ") : "none on the frozen set") + ".</strong> " +
        "If your use case is " + esc(q1Label) + ", budget for " +
        (top.n ? Math.round(100 * (top.n - top.passed) / top.n) : 0) +
        "% wrong answers at current measured accuracy. " +
        (q1 === "token"
          ? "No provider passes the frozen token traps t03/t04 as specified " +
            "(value basis is the Transfer-event amount — see the value-excluded view). " +
            "On the expansion set (native-value scoring) ChainWire passes both."
          : "All rankings come from 12 traps per provider on testnet (n=12, plus a " +
            "6-trap holdout). Treat a 1–2 trap gap as evidence, not proof.") +
        "</div>";
    }
    var livecert = "<p class='muted'>LiveCert (4433) — 0/12 on Base Sepolia " +
      "(all unsupported_chain). Do not choose it for Base Sepolia lookups; " +
      "this is a chain-coverage finding, not a serving failure.</p>";
    box.innerHTML = "<ol>" + list + "</ol>" + warn + livecert +
      "<p class='muted'>Why this ranking? Filtered to " + esc(q1Label) +
      ". Sorted by " + esc({ pass: "pass rate", fields: "field accuracy",
        cost: "cheapest per passed trap", coverage: "traps served" }[q2]) +
      ". Ties broken by field accuracy, then traps served, then lower cost, " +
      "then provider id — the same rules as traptest/leaderboard.py. " +
      "No provider here is claimed production-ready: testnet only, n=12.</p>";
  }

  function renderExamples() {
    var box = $("verify-examples");
    if (!box || !verifyData) return;
    box.innerHTML = "";
    (verifyData.examples || []).forEach(function (ex) {
      var b = document.createElement("button");
      b.type = "button";
      b.setAttribute("data-example", ex.label);
      b.textContent = ex.label;
      b.addEventListener("click", function () {
        currentMeasure = ex.measure;
        currentTrap = ex.trap_id;
        var radio = document.querySelector(
          "input[name='verify-set'][value='" + ex.measure + "']");
        if (radio) radio.checked = true;
        renderTrapPicker();
        renderGroundTruth();
        $("verify-answer").value = JSON.stringify(ex.answer, null, 1);
        renderVerdict(scorePastedAnswer(ex.measure, ex.trap_id,
          JSON.stringify(ex.answer)));
      });
      box.appendChild(b);
      box.appendChild(document.createTextNode(" "));
    });
  }

  // --- wiring ---------------------------------------------------------------
  function wire() {
    var scoreBtn = $("verify-score");
    if (scoreBtn) scoreBtn.addEventListener("click", function () {
      var text = $("verify-answer").value || "";
      if (!text.trim()) {
        $("verify-result").innerHTML = "<p id='load-error'>Paste an answer first, " +
          "or use the field form below.</p>";
        return;
      }
      renderVerdict(scorePastedAnswer(currentMeasure, currentTrap, text));
    });
    var setRadios = document.querySelectorAll("input[name='verify-set']");
    Array.prototype.forEach.call(setRadios, function (r) {
      r.addEventListener("change", function () {
        currentMeasure = r.value;
        reviewerTrap = null;
        currentTrap = (verifyData.traps[currentMeasure] || [])[0]
          ? verifyData.traps[currentMeasure][0].trap_id : "t01";
        renderTrapPicker();
        renderGroundTruth();
        var res = $("verify-result");
        if (res) res.innerHTML = "";
      });
    });
    var trapSel = $("verify-trap");
    if (trapSel) trapSel.addEventListener("change", function () {
      currentTrap = trapSel.value;
      reviewerTrap = null;
      renderGroundTruth();
    });
    var toggle = $("verify-use-fields");
    if (toggle) toggle.addEventListener("click", function () {
      var form = $("verify-fields");
      var area = $("verify-answer");
      if (form.style.display === "none") {
        form.style.display = "block";
        area.style.display = "none";
        toggle.textContent = "Use the JSON box instead";
      } else {
        var vals = {};
        ["status", "from", "to", "value", "block"].forEach(function (k) {
          var v = ($("verify-field-" + k) || {}).value;
          if (v !== undefined && String(v).trim() !== "") vals[k] = v;
        });
        area.value = JSON.stringify(vals, null, 1);
        area.style.display = "block";
        form.style.display = "none";
        toggle.textContent = "Fill in fields instead";
      }
    });
    var fetchTx = $("reviewer-fetch");
    if (fetchTx) fetchTx.addEventListener("click", function () {
      var hash = ($("reviewer-hash").value || "").trim();
      if (!isTxHash(hash)) {
        $("reviewer-result").innerHTML = "<p id='load-error'>That doesn't look " +
          "like a tx hash (0x + 64 hex chars).</p>";
        return;
      }
      fetchReviewerTx(hash);
    });
    var buildBtn = $("build-trap");
    if (buildBtn) buildBtn.addEventListener("click", function () {
      var doc = buildTrapFile();
      if (!doc) return;
      var hash8 = reviewerTrap.tx_hash.slice(2, 10);
      var blob = new Blob([JSON.stringify(doc, null, 1)], { type: "application/json" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "traps-reviewer-" + hash8 + ".json";
      document.body.appendChild(a);
      a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
      $("trap-command").textContent = "Checking the live catalogue for current miner IDs…";
      liveTopProviders().then(function (live) {
        var ids = live ? live.ids : liveProviderIds();
        var idNote = live
          ? "# Miner IDs checked live just now (" + live.checkedAt + "): " + live.names + ".\n"
          : "# WARNING: the live catalogue could not be reached — these IDs are from 5 Dec 2026 and may have rotated. Run --list-miners first and replace --providers with live IDs.\n";
        $("trap-command").textContent =
          "# From the repo root (https://github.com/OlsOls4/traptest). " +
          "The live run needs the activation marker — dry-run does not.\n" +
          idNote +
          "touch LIVE-ACTIVATED\n" +
          ".venv/bin/python -m traptest.run --traps traps-reviewer-" + hash8 +
          ".json --providers " + ids +
          " --payment escrow --key <your-burner-key-file> --out results-live/replay-" +
          new Date().toISOString().slice(0, 10) + ".json --dry-run\n" +
          "# dry-run first: validates the trap file with the repo's own loader, spends $0.\n" +
          "# Then drop --dry-run to buy: 13 traps x 2 providers x $0.01 = $0.26 of YOUR testnet USDC ($0 of ours; default spend cap $0.30).\n" +
          "# Add providers and raise --spend-cap for the full catalogue — IDs rotate, re-check with: .venv/bin/python -m traptest.run --list-miners\n" +
          "# Funding a burner (testnet only): Sepolia ETH from the PoW faucet, mint the accepted test USDC 0xcc194e1a843B658526D0D5C431f670028582Ae17, then LedgerFacet.depositUSDC on 0x72a70e949362670Bf8bceAd24eFC5b8f950aa08b — full steps in docs/how-to-run.md §4.";
      });
    });
    var runfile = $("runfile-input");
    if (runfile) runfile.addEventListener("change", function (ev) {
      if (ev.target.files && ev.target.files[0]) loadRunFile(ev.target.files[0]);
    });
    var catBtn = $("catalogue-fetch");
    if (catBtn) catBtn.addEventListener("click", fetchCatalogue);
    Array.prototype.forEach.call(
      document.querySelectorAll("input[name='explorer-set']"), function (r) {
        r.addEventListener("change", function () {
          explorerMeasure = r.value;
          explorerTrap = (verifyData.traps[explorerMeasure] || [])[0]
            ? verifyData.traps[explorerMeasure][0].trap_id : "t01";
          renderExplorerButtons();
          renderExplorer();
        });
      });
    Array.prototype.forEach.call(
      document.querySelectorAll("input[name='adv-q1'], input[name='adv-q2']"),
      function (r) { r.addEventListener("change", renderAdvisor); });
  }

  function init() {
    if (!S) {
      var err = $("verify-result");
      if (err) err.innerHTML = "<p id='load-error'>Scorer failed to load.</p>";
      return;
    }
    Promise.all([
      fetchJson("verify-data.json"),
      fetchJson("compare-data.json"),
      fetchJson("results-replay-preflight.json"),
    ]).then(function (parts) {
      verifyData = parts[0];
      compareData = parts[1];
      replayData = parts[2];
      Object.keys(verifyData.traps || {}).forEach(function (measure) {
        verifyData.traps[measure].forEach(function (t) {
          trapIndex[measure + ":" + t.trap_id] = t;
        });
      });
      wire();
      renderExamples();
      renderTrapPicker();
      renderGroundTruth();
      renderExplorerButtons();
      renderExplorer();
      renderReplayButtons();
      renderReplay();
      renderAdvisor();
    }).catch(function (e) {
      var err = $("verify-result");
      if (err) err.innerHTML = "<p id='load-error'>Workbench data failed to load (" +
        esc(e.message || "network error") + "). The static tables below still show " +
        "the 6 Nov / 9 Nov sets.</p>";
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }

  // Testable surface for the render check (pure helpers only).
  if (typeof window !== "undefined") {
    window.TrapTestApp = {
      scorePastedAnswer: scorePastedAnswer,
      buildTrapFile: buildTrapFile,
      rankProviders: rankProviders,
      decodeReceiptB64: decodeReceiptB64,
      isTxHash: isTxHash,
      version: S ? S.version : null,
      liveTopProviders: liveTopProviders,
      _setReviewerTrap: function (t) { reviewerTrap = t; },
      _setData: function (v, c, r) {
        verifyData = v; compareData = c; replayData = r;
        Object.keys(verifyData.traps || {}).forEach(function (measure) {
          verifyData.traps[measure].forEach(function (t) {
            trapIndex[measure + ":" + t.trap_id] = t;
          });
        });
      },
    };
  }
})();

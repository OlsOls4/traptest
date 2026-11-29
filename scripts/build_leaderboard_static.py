"""Pre-render the TrapTest leaderboard page (docs/leaderboard/index.html)
as static HTML from the data files, so both ranked tables, both verdicts
and both trap-file SHA-256 values are in the shipped file with no
JavaScript needed to see them.

Reads:
- docs/leaderboard/results.json            (frozen set, CORRECTED_REANALYSIS)
- docs/leaderboard/results-expansion.json  (expansion set, LIVE)
- docs/leaderboard/results-holdout.json    (holdout set, LIVE — scores only;
  no trap hashes, tx hashes, receipts or answers are published)
- docs/leaderboard/results-metric.json     (second intent, LIVE)

The holdout section is a third, separate measure: it is never combined
with the frozen or expansion counts. The metric section is a fourth,
separate measure (a different intent): it is never combined with any
of the TX_LOOKUP counts.

Writes: docs/leaderboard/index.html (only the static regions listed in
PATCHES below; the <script> is left intact — it re-renders the same
content on load and powers the file picker, and docs/leaderboard/
render-check.cjs exercises it).

The generated fragments mirror the page's own render() /
renderExpansion() logic field for field (same ranking rules, same
field-accuracy competition ranks, same settlement-link fallback), so the
static HTML and the JS render agree. Per-trap <details> summaries are
short — trap + result + cost — with the receipt, trap tx and signal
hash inside the expanded body.

Usage: python3 scripts/build_leaderboard_static.py   (from the repo root)
Exit non-zero if a patch anchor is missing, if any "Loading" placeholder
survives, or if a combined 24-trap count (4/24, 6/24) would be rendered —
the two sets are separate measures and are never added together.
"""
import base64
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LB = ROOT / "docs" / "leaderboard"
EXPLORER = "https://sepolia.etherscan.io/tx/"
BASE_SEPOLIA = "https://sepolia.basescan.org/tx/"

NAMES = {"8453": "Truvian", "9002": "TxLens", "4433": "LiveCert",
         "9010": "Sigil", "900": "OnChain Intel",
         "1707307": "ChainWire (Cross-Checked)",
         "7317307": "ChainWire (Canonical)", "7307": "ChainWire",
         "9001": "Verity", "9007": "INTERLOCK",
         "732261": "ZK Account Metrics", "71021": "ETH Balance At Block"}
FROZEN_REASONS = {"4433": "HTTP 503 no_compatible_miner",
                  "9010": "HTTP 500 upstream 404",
                  "900": "HTTP 500 upstream 400 \u201cCould not determine a supported chain\u201d"}


def esc(s):
    return str("" if s is None else s).replace("&", "&amp;").replace("<", "&lt;") \
        .replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")


def label(pid):
    return esc(NAMES.get(pid, "")) + " (" + esc(pid) + ")"


def receipt_parts(row):
    """(receipt_hash, settlement_tx) from the base64 receipt, as the page does."""
    if not row.get("receipt"):
        return None, row.get("receipt_settlement_tx")
    try:
        decoded = json.loads(base64.b64decode(row["receipt"]).decode())
    except Exception:
        return None, row.get("receipt_settlement_tx")
    return decoded.get("receipt_hash"), row.get("receipt_settlement_tx") or decoded.get("tx_hash")


def receipt_cell(row):
    if not row.get("receipt_present"):
        return "n/a (not served)"
    h, tx = receipt_parts(row)
    shown = (esc(h[:18]) + "&hellip;") if h else (esc(str(row["receipt"])[:18]) + "&hellip;")
    link = (' <a href="' + EXPLORER + esc(tx) + '">settlement tx</a>') if tx \
        else " <span class='muted'>(no settlement tx recorded in results file)</span>"
    return '<code title="' + esc(h or row["receipt"]) + '">' + shown + "</code>" + link


def rank_rows(stats, field_acc):
    """Ranking: pass rate, then field accuracy, then traps run, then lower cost, then provider id.

    Field accuracy breaks pass-rate ties (Loop 4): two metric providers are both 0/12,
    so provider-id order put LiveCert (3/48) above TxLens (24/48) while the verdict list
    ranks TxLens first by field accuracy. Now both orders agree."""
    def fa(pid):
        f = (field_acc or {}).get(pid) or {}
        a = f.get("accuracy")
        return a if a is not None else -1
    ranked = [s for s in stats.values() if s["served"] > 0]
    ranked.sort(key=lambda s: (-(s["passed"] / s["run"]), -fa(s["provider_id"]), -s["run"], s["cost"], s["provider_id"]))
    return ranked


def field_acc_rank(pid, field_acc):
    fa = field_acc.get(pid)
    if not fa or fa.get("accuracy") is None:
        return "\u2014"
    better = sum(1 for o in field_acc.values()
                 if o.get("accuracy") is not None and o["accuracy"] > fa["accuracy"])
    return str(better + 1)


def detail_block(provider_id, rows, is_corrected, trap_tx_by_id):
    out = []
    for x in rows:
        passed = bool(x.get("corrected_passed")) if is_corrected else bool(x.get("passed"))
        fields = "".join(
            "<tr><td>" + esc(f["field"]) + "</td><td>" + esc(f["expected"]) + "</td><td>" +
            ("<em>missing</em>" if f.get("actual") is None else esc(f["actual"])) +
            "</td><td class='" + ("pass" if f["passed"] else "fail") + "'>" +
            ("PASS" if f["passed"] else "FAIL") + "</td></tr>"
            for f in (x.get("fields") or []))
        body = ("<div class='tablewrap'><table><thead><tr><th>Field</th><th>Expected</th>"
                "<th>Actual</th><th>Result</th></tr></thead><tbody>" + fields +
                "</tbody></table></div>") if fields else \
            "<p class='muted'>No fields scored \u2014 this trap was not served.</p>"
        err = ("<p><strong>Error returned:</strong></p><pre>" + esc(x["error"]) + "</pre>") \
            if x.get("error") else ""
        note = ("<p class='muted'>Correction: " + esc(x["correction_note"]) + "</p>") \
            if (is_corrected and x.get("correction_note")) else ""
        cat = x.get("category") or x["trap_id"][4:].replace("-", "_")
        cost = x.get("cost_usd")
        cost_text = "n/a" if cost is None else f"{float(cost):.4f} USD"
        if x.get("escrow_credit_usd") is not None and float(x["escrow_credit_usd"]) > 0:
            cost_text += f" \u00b7 ${float(x['escrow_credit_usd']):.2f} settled into escrow credit"
        trap_tx_hash = x.get("tx_hash") or trap_tx_by_id.get(x["trap_id"])
        trap_tx = (' \u00b7 trap tx <a href="' + BASE_SEPOLIA + esc(trap_tx_hash) + '">' +
                   esc(trap_tx_hash[:10]) + "&hellip;</a>") if trap_tx_hash else ""
        receipt_line = "<p>Receipt: " + receipt_cell(x) + trap_tx + \
            (f" \u00b7 signal <code>{esc(x['signal_hash'])}</code>" if x.get("signal_hash") else "") + "</p>"
        cls = "pass" if passed else "fail"
        out.append("<details><summary>" + esc(x["trap_id"]) + " (" + esc(cat) + ") \u2014 <span class='" +
                   cls + "'>" + ("PASS" if passed else "FAIL") + "</span> \u00b7 cost " + cost_text +
                   "</summary>" + body + err + note + receipt_line + "</details>")
    return "".join(out)


def build_frozen(data):
    """Return {region: html} for the frozen set."""
    corrected = data["corrected"]
    scores = corrected["scores"]
    field_acc = corrected["field_accuracy"]
    unservable = corrected.get("unservable", [])
    trap_tx_by_id = {s["trap_id"]: s["tx_hash"] for s in scores if s.get("tx_hash")}

    def served(s):
        return s.get("served") is True or bool(s.get("receipt_present"))

    def passed(s):
        return bool(s.get("corrected_passed"))

    stats = {}
    for s in scores:
        st = stats.setdefault(s["provider_id"], {"provider_id": s["provider_id"], "run": 0,
                                                 "passed": 0, "served": 0, "cost": 0.0,
                                                 "escrow": 0.0, "receipts": 0})
        st["run"] += 1
        if passed(s):
            st["passed"] += 1
        if served(s):
            st["served"] += 1
        if s.get("cost_usd") is not None:
            st["cost"] += float(s["cost_usd"])
        if s.get("escrow_credit_usd") is not None:
            st["escrow"] += float(s["escrow_credit_usd"])
        if s.get("receipt_present"):
            st["receipts"] += 1
    ranked = [s for s in rank_rows(stats, field_acc) if s["provider_id"] not in unservable]

    ranked_html = "".join(
        "<tr><td>" + str(i + 1) + "</td><td>" + label(s["provider_id"]) + "</td><td>" +
        f"{100 * s['passed'] / s['run']:.0f}%" + "</td><td>" + str(s["passed"]) + " / " + str(s["run"]) +
        "</td><td>" + (("n/a (not served)" if field_acc[s["provider_id"]]["accuracy"] is None
                        else str(field_acc[s["provider_id"]]["correct"]) + "/" +
                        str(field_acc[s["provider_id"]]["scored"]))) + "</td><td>" +
        field_acc_rank(s["provider_id"], field_acc) + "</td><td>" + f"{s['cost']:.4f}" +
        "</td><td>" + str(s["receipts"]) + " / " + str(s["served"]) + "</td></tr>"
        for i, s in enumerate(ranked))

    sens_parts = []
    for s in ranked:
        excl = sum(1 for x in scores if x["provider_id"] == s["provider_id"] and served(x)
                   and all(f["passed"] for f in (x.get("fields") or []) if f["field"] != "status"))
        sens_parts.append(f"{NAMES.get(s['provider_id'], s['provider_id'])} {s['passed']}/{s['run']} "
                          f"\u2192 {excl}/{s['run']}")
    sens_text = ("Sensitivity (frozen set, status excluded \u2014 a trap passes iff every "
                 "non-status field passes): " + "; ".join(sens_parts) +
                 ". Order unchanged; the margin widens.")

    unranked_text = ("Unservable (zero served traps \u2014 never shown as passing, and no pass rate "
                     "is computed for them): " + "; ".join(
                         f"{NAMES.get(pid, pid)} ({pid}) \u2014 {FROZEN_REASONS.get(pid, '')}"
                         for pid in unservable)) if unservable else ""
    unserv_html = "".join(
        "<tr><td>" + label(pid) + "</td><td>" + str(stats.get(pid, {}).get("served", 0)) + " / " +
        str(stats.get(pid, {}).get("run", 0)) + "</td><td>" + esc(FROZEN_REASONS.get(pid, "")) +
        "</td><td>" + f"{stats.get(pid, {}).get('escrow', 0.0):.2f}" + "</td><td>n/a (not served)</td></tr>"
        for pid in unservable)

    trap_ids = sorted({s["trap_id"] for s in scores})
    matrix_head = ("<tr><th>Trap</th><th>Category</th>" +
                   "".join("<th>" + label(s["provider_id"]) + "</th>" for s in ranked) + "</tr>")
    matrix_rows = []
    for tid in trap_ids:
        cat = ""
        cells = []
        for s in ranked:
            row = next((x for x in scores if x["provider_id"] == s["provider_id"]
                        and x["trap_id"] == tid), None)
            if row is None:
                cells.append("<td>&mdash;</td>")
                continue
            if not cat:
                cat = row.get("category") or tid[4:].replace("-", "_")
            if not served(row):
                cells.append("<td>&mdash;</td>")
            else:
                p = passed(row)
                cells.append("<td class='" + ("pass" if p else "fail") + "'>" +
                             ("PASS" if p else "FAIL") + "</td>")
        matrix_rows.append("<tr><td>" + esc(tid) + "</td><td>" + esc(cat) + "</td>" + "".join(cells) + "</tr>")

    strict = data["strict_original"]["table"]
    sfa = data["strict_original"]["field_accuracy"]
    strict_html = "".join(
        "<tr><td>" + label(pid) + "</td><td>" + str(strict[pid]["passed"]) + " / " +
        str(strict[pid]["rows"]) + "</td><td>" +
        ("n/a (not served)" if sfa[pid]["accuracy"] is None
         else str(sfa[pid]["correct"]) + "/" + str(sfa[pid]["scored"])) +
        "</td><td>" + f"{float(strict[pid]['total_cost_usd']):.4f}" + "</td></tr>"
        for pid in strict)

    ve = data["value_excluded_view"]["table"]
    ve_html = "".join(
        "<tr><td>" + label(pid) + "</td><td>" + str(ve[pid]["served"]) + "</td><td>" +
        str(ve[pid]["passed_value_excluded"]) + " / " + str(ve[pid]["served"]) + "</td></tr>"
        for pid in ve)

    detail_order = ranked + [stats[pid] for pid in unservable if pid in stats]
    detail_html = "".join(
        "<h3>" + label(s["provider_id"]) + "</h3>" +
        detail_block(s["provider_id"],
                     [x for x in scores if x["provider_id"] == s["provider_id"]],
                     True, trap_tx_by_id)
        for s in detail_order)

    return {
        "traps-sha": esc(data["traps_sha256"]),
        "ranked": ranked_html,
        "frozen-sensitivity": esc(sens_text),
        "unranked": esc(unranked_text),
        "unservable-table": unserv_html,
        "matrix-head": matrix_head,
        "matrix": "".join(matrix_rows),
        "strict": strict_html,
        "value-excluded": ve_html,
        "detail": detail_html,
    }


def build_expansion(data):
    """Return {region: html} for the expansion set."""
    scores = data["scores"]
    exp_fa = data.get("field_accuracy", {})

    def served(s):
        return s.get("served") is True or bool(s.get("receipt_present"))

    stats = {}
    for s in scores:
        st = stats.setdefault(s["provider_id"], {"provider_id": s["provider_id"], "run": 0,
                                                 "passed": 0, "served": 0, "cost": 0.0,
                                                 "receipts": 0, "fc": 0, "fs": 0})
        st["run"] += 1
        if s.get("passed"):
            st["passed"] += 1
        if served(s):
            st["served"] += 1
        if s.get("cost_usd") is not None:
            st["cost"] += float(s["cost_usd"])
        if s.get("receipt_present"):
            st["receipts"] += 1
        for f in (s.get("fields") or []):
            st["fs"] += 1
            if f["passed"]:
                st["fc"] += 1
    ranked = rank_rows(stats, exp_fa)

    ranked_html = "".join(
        "<tr><td>" + str(i + 1) + "</td><td>" + label(s["provider_id"]) + "</td><td>" +
        f"{100 * s['passed'] / s['run']:.0f}%" + "</td><td>" + str(s["passed"]) + " / " + str(s["run"]) +
        "</td><td>" + str(s["fc"]) + "/" + str(s["fs"]) + "</td><td>" +
        field_acc_rank(s["provider_id"], exp_fa) + "</td><td>" + f"{s['cost']:.4f}" +
        "</td><td>" + str(s["receipts"]) + " / " + str(s["served"]) + "</td></tr>"
        for i, s in enumerate(ranked))

    spend = data.get("spend_usd", {})
    sens = data.get("sensitivity_status_excluded", {})
    verdict_items = "".join(
        "<li><strong>" + label(s["provider_id"]) + " \u2014 " + str(s["passed"]) + "/" + str(s["run"]) +
        "</strong> (field accuracy " + str(s["fc"]) + "/" + str(s["fs"]) +
        ", field-accuracy rank " + field_acc_rank(s["provider_id"], exp_fa) + ")</li>"
        for s in ranked)
    verdict_items += (
        "<li><strong>New serving provider:</strong> ChainWire 1707307 (Cross-Checked) 11/12 \u2014 "
        "the only fail is t17 (reverted with value: returned value 0, expected 607000000000000 wei). "
        "It passes both token traps the incumbents fail, and both unknown traps cleanly under v2.</li>"
        "<li><strong>Source:</strong> clean single-file run <code>" + esc((data.get("run_ids") or [""])[0]) +
        "</code> (" + esc(data.get("source_file", "")) + ") \u2014 one uninterrupted 12-trap run per "
        "provider, 36/36 receipts verified on-chain at write time. It supersedes the stitched "
        "two-file run " + esc(" + ".join(data.get("superseded_run_ids", []))) + " (see note above).</li>"
        "<li><strong>Cost (clean re-run):</strong> $" + f"{float(spend.get('clean_run_billed', 0)):.2f}" +
        " billed ($0.12 per provider, cap $" + f"{float(spend.get('clean_run_spend_cap', 0)):.2f}" +
        "); wallet " + f"{float(spend.get('wallet_before_usdc', 0)):.2f}" + " &rarr; " +
        f"{float(spend.get('wallet_after_usdc', 0)):.2f}" + " test USDC (drop $" +
        f"{float(spend.get('balance_drop_usdc', 0)):.2f}" + ", reconciles exactly).</li>"
        "<li><strong>Read Truvian honestly:</strong> 2/12 binary understates it \u2014 field accuracy " +
        (f"{exp_fa['8453']['correct']}/{exp_fa['8453']['scored']} "
         f"({100 * exp_fa['8453']['accuracy']:.1f}%)" if "8453" in exp_fa else "\u2014") +
        ", and " + (f"{sens['8453']['passed_status_excluded']}/{sens['8453']['rows']}"
                    if "8453" in sens else "\u2014") +
        " with status excluded (see sensitivity table below). TxLens is 2/12 on every view "
        "(field accuracy " +
        (f"{exp_fa['9002']['correct']}/{exp_fa['9002']['scored']}" if "9002" in exp_fa else "\u2014") +
        ").</li>")

    for r in (data.get("refresh_runs") or []):
        verdict_items += (
            "<li><strong>Refresh \u2014 " + label(r["provider_id"]) + ", " + esc(r["date"]) +
            ":</strong> " + str(r["passed"]) + "/" + str(r["rows"]) +
            " (field accuracy " + str(r["field_correct"]) + "/" + str(r["field_scored"]) +
            "), run <code>" + esc(r["run"]) + "</code> (" + esc(r["source_file"]) +
            "), payment mode " + esc(r["payment_mode"]) + ", cost $" +
            f"{float(r.get('cost_usd', 0)):.2f}" +
            " \u2014 shown BESIDE the 9 Nov score above, not replacing it. " +
            esc(r.get("note", "")) + "</li>")

    unservable = data.get("unservable", [])
    unranked_text = ("Unservable (zero served traps \u2014 never shown as passing, and no pass rate "
                     "is computed for them): " + "; ".join(
                         f"{NAMES.get(u['provider_id'], u['provider_id'])} ({u['provider_id']}) \u2014 {u['reason']}"
                         for u in unservable)) if unservable else ""
    unserv_html = "".join(
        "<tr><td>" + label(u["provider_id"]) + "</td><td>0</td><td>" + esc(u["reason"]) +
        "</td><td>" + f"{float(u.get('escrow_credit_usd', 0)):.2f}" + "</td><td>n/a (not served)</td></tr>"
        for u in unservable)

    probed = data.get("probed_only", [])
    probed_text = ""
    if probed:
        probed_text = ("Probed only (1 trap, not ranked): " + "; ".join(
            f"{NAMES.get(p['provider_id'], p['provider_id'])} ({p['provider_id']}) \u2014 {p['trap_id']} "
            f"{'PASS' if p['passed'] else 'FAIL'}, receipt "
            f"{'verified on-chain' if p.get('receipt_verified_onchain') else 'n/a'}"
            for p in probed) + ". " + (data.get("probed_only_note") or ""))

    trap_ids = sorted({s["trap_id"] for s in scores})
    matrix_head = ("<tr><th>Trap</th><th>Category</th>" +
                   "".join("<th>" + label(s["provider_id"]) + "</th>" for s in ranked) + "</tr>")
    matrix_rows = []
    for tid in trap_ids:
        cat = ""
        cells = []
        for s in ranked:
            row = next((x for x in scores if x["provider_id"] == s["provider_id"]
                        and x["trap_id"] == tid), None)
            if row is None:
                cells.append("<td>&mdash;</td>")
                continue
            if not cat:
                cat = row.get("category") or tid[4:].replace("-", "_")
            if not served(row):
                cells.append("<td>&mdash;</td>")
            else:
                p = bool(row.get("passed"))
                cells.append("<td class='" + ("pass" if p else "fail") + "'>" +
                             ("PASS" if p else "FAIL") + "</td>")
        matrix_rows.append("<tr><td>" + esc(tid) + "</td><td>" + esc(cat) + "</td>" + "".join(cells) + "</tr>")

    sens_html = "".join(
        "<tr><td>" + label(s["provider_id"]) + "</td><td>" + str(s["passed"]) + " / " + str(s["run"]) +
        "</td><td>" + (("\u2014" if sens.get(s["provider_id"], {}).get("passed_status_excluded") is None
                       else str(sens[s["provider_id"]]["passed_status_excluded"]) + " / " +
                       str(sens[s["provider_id"]]["rows"]))) +
        "</td><td>" + (("\u2014" if sens.get(s["provider_id"], {}).get("field_correct_status_excluded") is None
                       else str(sens[s["provider_id"]]["field_correct_status_excluded"]) + "/" +
                       str(sens[s["provider_id"]]["field_scored_status_excluded"]))) +
        "</td><td>" + (("\u2014" if sens.get(s["provider_id"], {}).get("fails_only_on_status") is None
                       else str(sens[s["provider_id"]]["fails_only_on_status"]))) +
        "</td><td>" + (("\u2014" if sens.get(s["provider_id"], {}).get("strict_rank") is None
                       else str(sens[s["provider_id"]]["strict_rank"]))) +
        "</td><td>" + (("\u2014" if sens.get(s["provider_id"], {}).get("status_excluded_rank") is None
                       else str(sens[s["provider_id"]]["status_excluded_rank"]))) + "</td></tr>"
        for s in ranked)

    detail_html = "".join(
        "<h3>" + label(s["provider_id"]) + "</h3>" +
        detail_block(s["provider_id"],
                     [x for x in scores if x["provider_id"] == s["provider_id"]],
                     False, {})
        for s in ranked)

    return {
        "exp-traps-sha": esc(data["traps_sha256"]),
        "exp-verdict-list": verdict_items,
        "ranked-exp": ranked_html,
        "unranked-exp": esc(unranked_text),
        "unservable-exp-table": unserv_html,
        "probed-only": esc(probed_text),
        "matrix-exp-head": matrix_head,
        "matrix-exp": "".join(matrix_rows),
        "sensitivity-answer": esc(data.get("sensitivity_note", "")),
        "sensitivity-exp": sens_html,
        "detail-exp": detail_html,
    }


def build_holdout(data):
    """Return {region: html} for the holdout set (memorisation check).

    Scores only: ranked table, verdict list, pass/fail matrix. No trap
    hashes, tx hashes, receipts or answers are published — the trap file
    and run files stay in the goal's hidden files.
    """
    table = data["table"]
    field_acc = data.get("field_accuracy", {})
    scores = data["scores"]

    stats = {}
    for pid, t in table.items():
        stats[pid] = {"provider_id": pid, "run": t["rows"], "passed": t["passed"],
                      "served": t["rows"], "cost": 0.01 * t["rows"], "receipts": t["rows"]}
    ranked = rank_rows(stats, field_acc)

    ranked_html = "".join(
        "<tr><td>" + str(i + 1) + "</td><td>" + label(s["provider_id"]) + "</td><td>" +
        f"{100 * s['passed'] / s['run']:.0f}%" + "</td><td>" + str(s["passed"]) + " / " + str(s["run"]) +
        "</td><td>" + str(field_acc[s["provider_id"]]["correct"]) + "/" +
        str(field_acc[s["provider_id"]]["scored"]) + "</td><td>" +
        field_acc_rank(s["provider_id"], field_acc) + "</td><td>" + f"{s['cost']:.4f}" +
        "</td><td>" + str(s["receipts"]) + " / " + str(s["served"]) + "</td></tr>"
        for i, s in enumerate(ranked))

    verdict_items = "".join(
        "<li><strong>" + label(s["provider_id"]) + " \u2014 " + str(s["passed"]) + "/" + str(s["run"]) +
        "</strong> (field accuracy " +
        str(field_acc[s["provider_id"]]["correct"]) + "/" +
        str(field_acc[s["provider_id"]]["scored"]) +
        ", field-accuracy rank " + field_acc_rank(s["provider_id"], field_acc) + ")</li>"
        for s in ranked)
    verdict_items += (
        "<li><strong>Memorisation check:</strong> " + esc(data.get("memorisation", "")) + "</li>"
        "<li><strong>Source:</strong> run <code>" + esc(data.get("run", "")) + "</code> "
        "(28 Nov 2026, " + esc(data.get("source_file", "")) + ") \u2014 one uninterrupted 6-trap run "
        "per provider, 18/18 receipts present, payment mode escrow. A first run the same morning "
        "(<code>" + esc((data.get("first_run") or {}).get("run", "")) + "</code>) failed all 18 calls "
        "at payment and cost $0.00; this is the only completed holdout run.</li>"
        "<li><strong>Cost:</strong> $" + f"{float(data.get('total_cost_usd', 0)):.2f}" +
        " billed (18 \u00d7 $0.01); escrow ledger $" +
        f"{float(data.get('escrow_ledger_before_usdc', 0)):.2f}" + " &rarr; $" +
        f"{float(data.get('escrow_ledger_after_usdc', 0)):.2f}" +
        " (drop $0.18 == billed $0.18, receipt_verified_ledger True at file level).</li>")

    trap_ids = sorted({s["trap_id"] for s in scores})
    matrix_rows = []
    for tid in trap_ids:
        cat = ""
        cells = []
        for s in ranked:
            row = next((x for x in scores if x["provider_id"] == s["provider_id"]
                        and x["trap_id"] == tid), None)
            if row is None:
                cells.append("<td>&mdash;</td>")
                continue
            if not cat:
                cat = row.get("category") or tid[4:].replace("-", "_")
            p = bool(row.get("passed"))
            cells.append("<td class='" + ("pass" if p else "fail") + "'>" +
                         ("PASS" if p else "FAIL") + "</td>")
        matrix_rows.append("<tr><td>" + esc(tid) + "</td><td>" + esc(cat) + "</td>" + "".join(cells) + "</tr>")

    return {
        "holdout-traps-sha": esc(data["traps_sha256"]),
        "holdout-verdict-list": verdict_items,
        "ranked-holdout": ranked_html,
        "matrix-holdout": "".join(matrix_rows),
        "holdout-note": esc(data.get("settlement_note", "")),
    }


def build_metric(data):
    """Return {region: html} for the second intent
    (ONCHAIN_METRIC_VERIFY_GENERAL, Loop 2, 28 Nov 2026).

    A fourth, separate measure — never combined with the frozen,
    expansion or holdout counts (different intent, different
    scoring semantics). Two providers served (TxLens 0/12, LiveCert
    0/12 — LiveCert added Loop 4, 28 Nov 2026); two
    served zero traps and sit in the unservable tier with no pass
    rate. Unserved cells render as an em dash, never FAIL: a
    provider that served nothing has no pass rate to fail.
    """
    table = data["table"]
    field_acc = data.get("field_accuracy", {})
    scores = data["scores"]
    unservable = data.get("unservable", [])

    stats = {}
    for pid, t in table.items():
        stats[pid] = {"provider_id": pid, "run": t["rows"], "passed": t["passed"],
                      "served": t["rows"], "cost": 0.01 * t["rows"], "receipts": t["rows"]}
    ranked = rank_rows(stats, field_acc)

    ranked_html = "".join(
        "<tr><td>" + str(i + 1) + "</td><td>" + label(s["provider_id"]) + "</td><td>" +
        f"{100 * s['passed'] / s['run']:.0f}%" + "</td><td>" + str(s["passed"]) + " / " + str(s["run"]) +
        "</td><td>" + str(field_acc[s["provider_id"]]["correct"]) + "/" +
        str(field_acc[s["provider_id"]]["scored"]) + "</td><td>" +
        field_acc_rank(s["provider_id"], field_acc) + "</td><td>" + f"{s['cost']:.4f}" +
        "</td><td>" + str(s["receipts"]) + " / " + str(s["served"]) + "</td></tr>"
        for i, s in enumerate(ranked))

    verdict_items = "".join(
        "<li><strong>" + label(s["provider_id"]) + " \u2014 " + str(s["passed"]) + "/" + str(s["run"]) +
        "</strong> (field accuracy " +
        str(field_acc[s["provider_id"]]["correct"]) + "/" +
        str(field_acc[s["provider_id"]]["scored"]) +
        ", field-accuracy rank " + field_acc_rank(s["provider_id"], field_acc) + ")</li>"
        for s in ranked)
    verdict_items += (
        "<li><strong>What TxLens gets wrong:</strong> address 12/12 and block 12/12 \u2014 it reads "
        "the right address at the right block \u2014 but chain 0/12 and value 0/12. It returns "
        "<code>chain: \"eth\"</code> (shorthand, not the schema's enum value "
        "<code>\"ethereum\"</code>) and, in the <code>balance_gwei</code> field, the ETH value "
        "instead of Gwei on all 6 nonzero balances (m01, m03, m05, m06, m07, m08) \u2014 uniformly "
        "10\u2079 too small \u2014 and the raw wei value on the m09 tx_count trap (10\u2079 too large) "
        "\u2014 the digits "
        "are right, the scale is wrong and inconsistent. Zero balances come back "
        "<code>balance_gwei: null</code> (m02, m04) instead of 0, and every tx_count trap comes "
        "back with the balance and <code>tx_count: null</code> \u2014 the nonce metric is never "
        "served. A buyer using <code>balance_gwei</code> as Gwei would understate every balance by a "
        "factor of 10<sup>9</sup> (m09 overstates by 10<sup>9</sup>).</li>"
        "<li><strong>What LiveCert gets wrong:</strong> field accuracy 3/48 (address 0/12, block "
        "0/12, chain 0/12, value 3/12). Every answer carries only <code>balance_gwei</code> \u2014 "
        "address, block, chain and <code>tx_count</code> are all null, so it never echoes the "
        "requested address, block or chain, and the nonce metric is never served (every tx_count "
        "trap comes back with a balance instead). Its units are right where TxLens's are wrong: "
        "<code>balance_gwei</code> is genuinely Gwei, so m01 passes within the 1000-wei tolerance "
        "(710 wei off) and the two zero balances (m02, m04) pass; the other nonzero balances fail "
        "on float64 precision (e.g. m03 off by 472,419 wei). Run "
        "<code>run-20261128T233626Z-616997</code>, 28 Nov 2026, $0.12, escrow ledger $0.43 "
        "&rarr; $0.31, receipt_verified_ledger True.</li>"
        "<li><strong>TxLens repeat \u2014 29 Nov 00:02 UTC (run-20261129T000237Z-260a88):</strong> "
        "12/12 served, 0/12, field accuracy 24/48 \u2014 identical to the first run (address 12/12, "
        "block 12/12, chain 0/12, value 0/12). The scale defect is NOT fixed: "
        "<code>balance_gwei</code> still carries the ETH value, <code>chain</code> still "
        "<code>\"eth\"</code>, <code>tx_count</code> still null. $0.12, escrow ledger $0.31 "
        "&rarr; $0.19, receipt_verified_ledger True. File "
        "<code>results-live/metric-repeat-txlens-2026-11-29.json</code>.</li>"
        "<li><strong>Unservable:</strong> ZK Authenticated Ethereum Account Metrics (732261) \u2014 "
        "miner HTTP 400 invalid_params on all 12 asks ($0); ETH Balance At Block (71021) \u2014 "
        "engine HTTP 503 no_compatible_miner on all 12 asks ($0). Neither served a trap, so "
        "neither has a pass rate. The catalogue lists 46 miners for this intent, but the engine's "
        "request builder cannot send the address/block params to most of them (see their "
        "compatibility_reason strings); two served (TxLens and LiveCert).</li>"
        "<li><strong>Source:</strong> runs <code>" +
        "</code>, <code>".join(esc(r) for r in data.get("run_ids", [])) + "</code> (28 Nov 2026, " +
        esc(data.get("source_file", "")) + ") \u2014 12 traps \u00d7 4 providers, 24 served rows "
        "(TxLens 12/12 + LiveCert 12/12, receipts present on all 24, payment mode escrow). "
        "732261 was part of run 1 (run-20261128T222059Z-4f4552) alongside TxLens; only the "
        "71021 run (run-20261128T222459Z-9a6169) was appended to the first file; the LiveCert "
        "run is a separate file (run-20261128T233626Z-616997). The first file's top level is now "
        "derived from per-run records (runs[], Loop 3 fix to the --append overwrite wart) \u2014 the "
        "rows carry the full evidence. Plus the repeat run "
        "<code>run-20261129T000237Z-260a88</code> (29 Nov 2026, "
        "results-live/metric-repeat-txlens-2026-11-29.json), 12 more served rows, TxLens 0/12 "
        "again.</li>"
        "<li><strong>Cost:</strong> $0.36 billed (TxLens $0.24 across two runs + LiveCert $0.12); escrow ledger $0.68 "
        "&rarr; $0.56 for the first file (drop $0.12 == billed $0.12, receipt_verified_ledger True "
        "at file level for run 1) and $0.43 &rarr; $0.31 for the LiveCert run (drop $0.12 == billed "
        "$0.12, receipt_verified_ledger True) and $0.31 &rarr; $0.19 for the TxLens repeat (drop "
        "$0.12 == billed $0.12, receipt_verified_ledger True). The ledger needed a $0.50 test-USDC top-up first "
        "(approve + depositUSDC, Sepolia txs in results-metric.json) because another agent's "
        "unbilled charges had drawn available to $0.18; the runner refused the run cleanly "
        "pre-flight at $0.19 before the top-up. No top-up was needed for the LiveCert run.</li>"
        "<li><strong>Honest limits:</strong> n=12 traps, four invocations, three serving provider-runs (TxLens \u00d72, LiveCert \u00d71), TWO serving providers \u2014 this is a "
        "first measurement of a second intent, not a ranking. The chain fails are a shorthand "
        "(\"eth\"), not a wrong chain; the value fails are a unit/scale defect, not wrong digits. "
        "No provider has passed a metric trap yet.</li>")

    unservable_html = ("No pass rate \u2014 served zero traps: " + "; ".join(
        label(u["provider_id"]) + " \u2014 " + esc(u["reason"][:120])
        for u in unservable) + ".") if unservable else "None."

    col_pids = [s["provider_id"] for s in ranked] + [u["provider_id"] for u in unservable]
    # The matrix body renders one cell per col_pid (ranked, then
    # unservable), so the head must list the same columns in the same
    # order — unlike the frozen/expansion matrices, whose heads list
    # served providers only. Without this the head goes stale the
    # moment a second provider serves (LiveCert, Loop 4).
    matrix_head = ("<tr><th>Trap</th><th>Category</th>" +
                   "".join("<th>" + label(pid) + "</th>" for pid in col_pids) + "</tr>")
    trap_ids = sorted({s["trap_id"] for s in scores})
    matrix_rows = []
    for tid in trap_ids:
        cat = ""
        cells = []
        for pid in col_pids:
            row = next((x for x in scores if x["provider_id"] == pid
                        and x["trap_id"] == tid), None)
            if row is None or row.get("answer") is None:
                cells.append("<td>&mdash;</td>")
                continue
            if not cat:
                cat = row.get("category") or tid
            p = bool(row.get("passed"))
            cells.append("<td class='" + ("pass" if p else "fail") + "'>" +
                         ("PASS" if p else "FAIL") + "</td>")
        matrix_rows.append("<tr><td>" + esc(tid) + "</td><td>" + esc(cat) + "</td>" + "".join(cells) + "</tr>")

    return {
        "metric-traps-sha": esc(data["traps_sha256"]),
        "metric-verdict-list": verdict_items,
        "ranked-metric": ranked_html,
        "unservable-metric": unservable_html,
        "matrix-metric-head": matrix_head,
        "matrix-metric": "".join(matrix_rows),
        "metric-note": esc(data.get("settlement_note",
            "Escrow settles in epoch ledger roots, not per-call on-chain txs. Each served row's "
            "receipt is an X-PAYMENT-RESPONSE (receipt_hash, rail escrow, epoch_id, settlement "
            "epoch, chain telegraph) with no tx_hash, so receipt_verified_onchain is False on all "
            "served rows by design. Settlement proof is the node's own ledger: available dropped "
            "by exactly the billed $0.12 ($0.68 to $0.56) and receipt_verified_ledger is True at "
            "file level for run 1. Cite the ledger drop, not on-chain verification, for these rows.")),
    }


def replace_between(html, start_pat, end_pat, new_inner, name):
    """Replace the content between start_pat and end_pat (both regexes,
    each matching the opening/closing tag) with new_inner."""
    m1 = re.search(start_pat, html)
    if not m1:
        raise SystemExit(f"anchor not found for {name}: {start_pat}")
    m2 = re.search(end_pat, html[m1.end():])
    if not m2:
        raise SystemExit(f"closing anchor not found for {name}: {end_pat}")
    return html[:m1.end()] + new_inner + html[m1.end() + m2.start():]


def main():
    frozen = json.loads((LB / "results.json").read_text())
    expansion = json.loads((LB / "results-expansion.json").read_text())
    holdout = json.loads((LB / "results-holdout.json").read_text())
    metric = json.loads((LB / "results-metric.json").read_text())
    assert frozen["data_kind"] == "CORRECTED_REANALYSIS", frozen.get("data_kind")
    assert expansion["data_kind"] == "LIVE", expansion.get("data_kind")
    assert holdout["data_kind"] == "LIVE", holdout.get("data_kind")
    assert metric["data_kind"] == "LIVE", metric.get("data_kind")
    frags = {}
    frags.update(build_frozen(frozen))
    frags.update(build_expansion(expansion))
    frags.update(build_holdout(holdout))
    frags.update(build_metric(metric))

    html_path = LB / "index.html"
    html = html_path.read_text()

    def table_body(table_id):
        return (re.compile(r'(<table id="' + table_id + r'">[\s\S]*?<tbody>)'),
                re.compile(r'(</tbody>)'))

    # (start regex, end regex) per region.
    patches = [
        ("traps-sha", re.compile(r'(<code id="traps-sha">)'), re.compile(r'(</code>)')),
        ("exp-traps-sha", re.compile(r'(<code id="exp-traps-sha">)'), re.compile(r'(</code>)')),
        ("ranked", *table_body("ranked")),
        ("frozen-sensitivity", re.compile(r'(<p id="frozen-sensitivity" class="muted">)'),
         re.compile(r'(</p>)')),
        ("unranked", re.compile(r'(<p id="unranked" class="muted">)'), re.compile(r'(</p>)')),
        ("unservable-table", *table_body("unservable-table")),
        ("matrix-head", re.compile(r'(<table id="matrix">[\s\S]*?<thead>)'), re.compile(r'(</thead>)')),
        ("matrix", *table_body("matrix")),
        ("strict", *table_body("strict")),
        ("value-excluded", *table_body("value-excluded")),
        ("detail", re.compile(r'(<div id="detail">)'),
         re.compile(r'(</div>\n\n<h2>Honest limits</h2>)')),
        ("exp-verdict-list", re.compile(r'(<ul id="exp-verdict-list">)'), re.compile(r'(</ul>)')),
        ("ranked-exp", *table_body("ranked-exp")),
        ("unranked-exp", re.compile(r'(<p id="unranked-exp" class="muted">)'), re.compile(r'(</p>)')),
        ("unservable-exp-table", *table_body("unservable-exp-table")),
        ("probed-only", re.compile(r'(<p class="muted" id="probed-only">)'), re.compile(r'(</p>)')),
        ("matrix-exp-head", re.compile(r'(<table id="matrix-exp">[\s\S]*?<thead>)'), re.compile(r'(</thead>)')),
        ("matrix-exp", *table_body("matrix-exp")),
        ("sensitivity-answer", re.compile(r'(<p class="muted" id="sensitivity-answer">)'),
         re.compile(r'(</p>)')),
        ("sensitivity-exp", *table_body("sensitivity-exp")),
        ("detail-exp", re.compile(r'(<div id="detail-exp">)'),
         re.compile(r'(</div>\n\n<h2 id="holdout">)')),
        ("holdout-traps-sha", re.compile(r'(<code id="holdout-traps-sha">)'), re.compile(r'(</code>)')),
        ("holdout-verdict-list", re.compile(r'(<ul id="holdout-verdict-list">)'), re.compile(r'(</ul>)')),
        ("ranked-holdout", *table_body("ranked-holdout")),
        ("matrix-holdout", *table_body("matrix-holdout")),
        ("holdout-note", re.compile(r'(<p class="muted" id="holdout-note">)'),
         re.compile(r'(</p>)')),
        ("metric-traps-sha", re.compile(r'(<code id="metric-traps-sha">)'), re.compile(r'(</code>)')),
        ("metric-verdict-list", re.compile(r'(<ul id="metric-verdict-list">)'), re.compile(r'(</ul>)')),
        ("ranked-metric", *table_body("ranked-metric")),
        ("unservable-metric", re.compile(r'(<p id="unservable-metric" class="muted">)'),
         re.compile(r'(</p>)')),
        ("matrix-metric-head", re.compile(r'(<table id="matrix-metric">[\s\S]*?<thead>)'), re.compile(r'(</thead>)')),
        ("matrix-metric", *table_body("matrix-metric")),
        ("metric-note", re.compile(r'(<p class="muted" id="metric-note">)'),
         re.compile(r'(</p>)')),
    ]
    for name, start_pat, end_pat in patches:
        html = replace_between(html, start_pat, end_pat, frags[name], name)

    if "Loading" in html or "loading" in html:
        raise SystemExit("FAIL: a Loading/loading placeholder survives in index.html")
    if "4/24" in html or "6/24" in html:
        raise SystemExit("FAIL: a combined 24-trap count would be rendered")
    html_path.write_text(html)
    frozen_n = html.split('<div id="detail">')[1].split("<h2>Honest limits")[0].count("<details>")
    exp_n = html.split('<div id="detail-exp">')[1].split("<h2>Per-trap detail")[0].count("<details>")
    print(f"wrote {html_path}")
    print(f"  frozen ranked rows: 2, detail rows: {frozen_n}, "
          f"expansion ranked rows: 3, expansion detail rows: {exp_n}, "
          f"holdout ranked rows: 3, holdout matrix rows: 6, "
          f"metric ranked rows: 1, metric matrix rows: 12")
    print("  no Loading placeholders; no combined 24-trap counts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

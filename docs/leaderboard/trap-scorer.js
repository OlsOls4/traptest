/* trap-scorer.js — JS port of traptest/normalise.py + traptest/scoring.py.
 *
 * DOM-free and dependency-free: loadable by the leaderboard page via
 * <script src> and by Node via require() for the parity test
 * (tests/test_js_scorer_parity.py). Exposes `TrapScorer` (browser global)
 * / module.exports (Node).
 *
 * RULES (must stay byte-identical to the Python):
 * - status exact, case-insensitive; a status mismatch fails the trap.
 * - every expected field scored individually; a missing provider field
 *   is a failure, never a pass.
 * - value compared as exact decimal wei, block as int, so "100" /
 *   "100.0" / "0x64" all pass, and "1e-05" ETH normalised to wei
 *   compares equal to its decimal form.
 * - v2 strict-unknown (expansion only): a not_found answer carrying
 *   any invented from/to/value/block fails outright, each invented
 *   field recorded as expected "(absent)".
 * - normalise(): block_number -> block; value_eth -> value in wei
 *   (ETH x 10^18, hex value_eth read as raw wei, integer 1 means
 *   1 ETH not 1 wei); bare value canonicalised hex/decimal -> decimal
 *   wei string. Input never mutated.
 *
 * ARITHMETIC: BigInt-only. No float64 anywhere in the value/block
 * paths — the h01 5-wei float64 rounding finding is the reason.
 * A decimal is {coef: BigInt, exp: number} meaning coef * 10^exp.
 * Non-scalar values (objects/arrays) parse as null, mirroring Python
 * (str([1]) == "[1]" is not numeric); the string fallback then uses
 * String(), which can differ from Python's str() on containers — no
 * real provider answer carries a container in a scored field.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  } else {
    root.TrapScorer = api;
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  var WEI_PER_ETH_EXP = 18;

  // --- exact decimal parsing -------------------------------------------
  // Returns {coef: BigInt, exp: number} or null when not numeric.
  function parseDecimal(value) {
    if (value === null || value === undefined) return null;
    if (typeof value === "boolean") return null;
    if (typeof value === "bigint") return { coef: value, exp: 0 };
    if (typeof value === "number") {
      if (!isFinite(value)) return null;
      if (Number.isInteger(value)) return { coef: BigInt(value), exp: 0 };
      return parseDecimalString(String(value));
    }
    if (typeof value === "string") return parseDecimalString(value);
    return null; // objects/arrays: not numeric
  }

  function parseDecimalString(raw) {
    var s = String(raw).trim();
    if (s === "") return null;
    if (/^0[xX]/.test(s)) {
      try {
        return { coef: BigInt(s.toLowerCase()), exp: 0 };
      } catch (e) {
        return null;
      }
    }
    // [sign]digits[.digits][e[sign]digits]
    var m = /^([+-]?)(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?$/.exec(s);
    if (!m) return null;
    var sign = m[1] === "-" ? -1n : 1n;
    var intPart = m[2];
    var fracPart = m[3] || "";
    var sciExp = m[4] ? parseInt(m[4], 10) : 0;
    if (!isFinite(sciExp)) return null;
    var digits = (intPart + fracPart).replace(/^0+(?=\d)/, "");
    if (digits === "") return { coef: 0n, exp: 0 };
    var coef = BigInt(digits) * sign;
    var exp = sciExp - fracPart.length;
    return { coef: coef, exp: exp };
  }

  // Compare two parsed decimals: -1, 0, 1. Assumes both non-null.
  function compareDecimals(a, b) {
    var minExp = Math.min(a.exp, b.exp);
    var ca = a.coef * 10n ** BigInt(a.exp - minExp);
    var cb = b.coef * 10n ** BigInt(b.exp - minExp);
    if (ca < cb) return -1;
    if (ca > cb) return 1;
    return 0;
  }

  function decimalToBigInt(d) {
    // Exact integer value of a parsed decimal, or null if fractional.
    if (d.exp >= 0) return d.coef * 10n ** BigInt(d.exp);
    var div = 10n ** BigInt(-d.exp);
    if (d.coef % div !== 0n) return null;
    return d.coef / div;
  }

  function isIntegralDecimal(d) {
    return decimalToBigInt(d) !== null;
  }

  // Parse a block-like value as BigInt, or null if not numeric/integral.
  function parseIntValue(value) {
    var d = parseDecimal(value);
    if (d === null) return null;
    return decimalToBigInt(d);
  }

  // Canonical decimal-string form of a wei amount, or null.
  function canonicalWei(value) {
    var d = parseDecimal(value);
    if (d === null) return null;
    var n = decimalToBigInt(d);
    if (n === null) return null;
    return n.toString();
  }

  function decimalMulPow10(d, powExp) {
    return { coef: d.coef, exp: d.exp + powExp };
  }

  // CPython str()/repr() for a JSON number, as far as JSON can tell:
  // JSON cannot distinguish int 0 from float 0.0, so integral numbers
  // render in INT form ("0", "1", "100000") and non-integral numbers
  // in CPython float-repr form (shortest round-trip; scientific when
  // the decimal exponent is < -4 or >= 16, e.g. 1e-05 stays "1e-05"
  // where JS String() would give "0.00001"). This matches Python
  // byte-for-byte for every int-typed answer and every non-integral
  // float in the recorded corpus; it differs from Python only for
  // integral FLOATS (1.0 -> "1", Python "1.0") — a notes-only
  // divergence for a case that never occurs in recorded answers.
  function pythonFloatStr(n) {
    if (n === 0) return "0";
    if (!isFinite(n)) return n > 0 ? "inf" : "-inf";
    var neg = n < 0;
    var s = String(Math.abs(n));
    var m = /^(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?$/.exec(s);
    var intPart = m[1];
    var fracPart = m[2] || "";
    var ePart = m[3] ? parseInt(m[3], 10) : 0;
    var digits = intPart + fracPart;
    var lead = 0;
    while (lead < digits.length - 1 && digits[lead] === "0") lead += 1;
    var sig = digits.slice(lead).replace(/0+$/, "") || "0";
    var exp10 = intPart.length - 1 - lead + ePart;
    var out;
    if (exp10 < -4 || exp10 >= 16) {
      var mant = sig.length > 1 ? sig[0] + "." + sig.slice(1) : sig;
      var expStr = (exp10 < 0 ? "-" : "+") + String(Math.abs(exp10)).padStart(2, "0");
      out = mant + "e" + expStr;
    } else if (exp10 >= 0) {
      var intDigits = sig + "0".repeat(Math.max(0, exp10 + 1 - sig.length));
      var fracDigits = sig.slice(exp10 + 1);
      out = fracDigits ? intDigits.slice(0, exp10 + 1) + "." + fracDigits
                       : intDigits;
    } else {
      out = "0." + "0".repeat(-exp10 - 1) + sig;
    }
    return (neg ? "-" : "") + out;
  }

  // String form of a raw answer value as Python's str() would render
  // it (numbers use CPython float repr; everything else String()).
  function pythonStr(value) {
    if (typeof value === "number") return pythonFloatStr(value);
    return String(value);
  }

  // --- normalise (port of traptest/normalise.py::normalise) ------------
  // Returns {normalised, notes}. Input is never mutated.
  function normalise(answer) {
    var out = {};
    var notes = [];
    var src = answer || {};
    Object.keys(src).forEach(function (k) { out[k] = src[k]; });

    if (!("block" in out) && out.block_number !== null && out.block_number !== undefined) {
      var rawBlock = out.block_number;
      delete out.block_number;
      var parsedBlock = parseIntValue(rawBlock);
      out.block = parsedBlock !== null ? Number(parsedBlock) : rawBlock;
      notes.push("block_number -> block");
    } else if (out.block !== null && out.block !== undefined) {
      var parsed = parseIntValue(out.block);
      if (parsed !== null && String(out.block) !== parsed.toString()) {
        out.block = Number(parsed);
        notes.push("block canonicalised to int");
      }
    }

    if (!("value" in out) && out.value_eth !== null && out.value_eth !== undefined) {
      var rawEth = out.value_eth;
      delete out.value_eth;
      var s = pythonStr(rawEth).trim();
      if (/^0[xX]/.test(s)) {
        var weiHex = canonicalWei(rawEth);
        out.value = weiHex !== null ? weiHex : s;
        notes.push("value_eth " + s + " (hex, wei) -> " + out.value + " wei");
      } else {
        var eth = parseDecimal(rawEth);
        if (eth === null) {
          out.value = s;
          notes.push("value_eth " + s + " unparseable -> value as-is");
        } else {
          var weiDec = decimalMulPow10(eth, WEI_PER_ETH_EXP);
          var weiInt = decimalToBigInt(weiDec);
          if (weiInt === null) {
            out.value = s;
            notes.push("value_eth " + s + " ETH is fractional wei (< 1 wei) -> value as-is");
          } else {
            out.value = weiInt.toString();
            notes.push("value_eth " + s + " ETH -> " + out.value + " wei");
          }
        }
      }
    } else if (out.value !== null && out.value !== undefined) {
      var canon = canonicalWei(out.value);
      if (canon !== null && String(out.value) !== canon) {
        out.value = canon;
        notes.push("value canonicalised to decimal wei");
      }
    }
    return { normalised: out, notes: notes };
  }

  // --- scoring (port of traptest/scoring.py::score_answer) --------------
  function normStr(value) {
    if (value === null || value === undefined) return null;
    return String(value).trim().toLowerCase();
  }

  function normValue(expected, actual) {
    if (expected === null || expected === undefined) return false;
    if (actual === null || actual === undefined) return false;
    var exp = parseDecimal(expected);
    var act = parseDecimal(actual);
    if (exp !== null && act !== null) return compareDecimals(exp, act) === 0;
    return normStr(expected) === normStr(actual);
  }

  function normBlock(expected, actual) {
    if (expected === null || expected === undefined) return false;
    if (actual === null || actual === undefined) return false;
    var exp = parseIntValue(expected);
    var act = parseIntValue(actual);
    if (exp !== null && act !== null) return exp === act;
    return normStr(expected) === normStr(actual);
  }

  // trap: {trap_id, expected_status, expected_from, expected_to,
  //        expected_value, expected_block, strict_unknown}
  // answer: the NORMALISED answer (call normalise() first, as the
  // Python runner does in build_scored_row).
  function scoreAnswer(trap, providerId, answer) {
    var actual = answer || {};
    var fields = [];

    function check(name, expected, actualValue, compare) {
      if (expected === null || expected === undefined) return null;
      var passed;
      if (compare) {
        passed = compare(expected, actualValue);
      } else {
        passed = normStr(expected) === normStr(actualValue);
      }
      fields.push({
        field: name,
        expected: String(expected),
        actual: actualValue === null || actualValue === undefined ? null : String(actualValue),
        passed: passed,
      });
      return passed;
    }

    var statusOk = check("status", trap.expected_status, actual.status);
    var fromOk = check("from", trap.expected_from, actual.from);
    var toOk = check("to", trap.expected_to, actual.to);
    var valueOk = check("value", trap.expected_value, actual.value, normValue);
    var blockOk = check("block", trap.expected_block, actual.block, normBlock);

    var scored = [statusOk, fromOk, toOk, valueOk, blockOk].filter(function (r) { return r !== null; });
    var passed = scored.length > 0 && scored.every(function (r) { return r; });

    if (trap.strict_unknown && trap.expected_status === "not_found") {
      ["from", "to", "value", "block"].forEach(function (name) {
        var v = actual[name];
        if (v !== null && v !== undefined && String(v).trim() !== "") {
          fields.push({ field: name, expected: "(absent)", actual: String(v), passed: false });
          passed = false;
        }
      });
    }
    return { trap_id: trap.trap_id, provider_id: providerId, passed: passed, fields: fields };
  }

  function fieldAccuracy(scores) {
    var correct = 0;
    var scored = 0;
    scores.forEach(function (s) {
      (s.fields || []).forEach(function (f) {
        scored += 1;
        if (f.passed) correct += 1;
      });
    });
    return [correct, scored];
  }

  return {
    version: "js-port-v1",
    parseDecimal: parseDecimal,
    canonicalWei: canonicalWei,
    normalise: normalise,
    scoreAnswer: scoreAnswer,
    fieldAccuracy: fieldAccuracy,
  };
});

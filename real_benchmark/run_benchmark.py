#!/usr/bin/env python3
"""Score findings against ground truth; run a deterministic baseline.

No network, no API key, $0. This does NOT measure SubQ Savant. It
(1) re-scores the saved Dec 13 Savant response against the seeded
ground truth, and (2) runs a small pattern baseline over real-defect
pattern cases (cases.py) so precision/recall/false-positives are
measurable today and the same scorer can grade a future live Savant
rerun when a key/budget is approved.

Usage: python3 real_benchmark/run_benchmark.py [--out results.json]
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import CASES  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def score(findings, ground_truth_ids):
    """findings: iterable of ids claimed buggy. Returns metrics dict."""
    claimed = list(dict.fromkeys(findings))
    truth = set(ground_truth_ids)
    tp = sum(1 for c in claimed if c in truth)
    fp = len(claimed) - tp
    fn = len(truth) - tp
    return {
        "tp": tp, "fp": fp, "fn": fn,
        "precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "recall": round(tp / (tp + fn), 4) if tp + fn else None,
        "claimed": claimed,
        "missed": sorted(truth - set(claimed)),
    }


def detect(case):
    """Deterministic cross-file pattern baseline. Returns rule name or None.

    Deliberately simple and disclosed as such: it checks for a dangerous
    sink in one file plus the absence of its guard, which is exactly the
    kind of check a verifier can run on a model's file:line evidence.
    """
    files = case["files"]
    joined = "\n".join(files.values())
    if "extractall" in joined and "realpath" not in joined:
        return "tar-slip: extractall without resolved-path guard"
    if re.search(r"recall\(\s*month\s*\)", joined):
        return "cache-key: recall(month) drops account identity"
    gate = files.get("gate.py", "")
    if "startswith(ROOT" in gate and "normpath" not in gate \
            and "normpath" in joined:
        return "path: check on raw path, normalize in another file"
    if "dict(_BASE)" in joined and "['grants'].append" in joined:
        return "shared-mutable: shallow copy, nested list appended"
    if re.search(r"^WINDOW = \d+", joined, re.M) and "+ WINDOW" in joined:
        return "unit: bare WINDOW added to monotonic seconds"
    if re.search(r"execute\(f[\"']", joined):
        return "sql: f-string formatted into execute()"
    if "payload_length" in joined and "ljust(n" in joined and "min(" not in joined:
        return "length: peer length trusted, response padded to it"
    if "read_bytes()" in joined and "is_symlink" not in joined \
            and "resolve()" not in joined:
        return "symlink: read_bytes with no symlink/containment check"
    return None


def rescore_demo():
    """Parse saved Savant response; a seeded bug counts only if both
    evidence files are cited (the BENCHMARK.md rule)."""
    raw = (ROOT / "demo" / "raw-response.md").read_text(encoding="utf-8")
    seeded = {
        "ledger-cache": ["ledger/memo_store.py", "ledger/monthly_view.py"],
        "hold-unit": ["hold/tuning.py", "hold/guard.py"],
        "files-path": ["files/gate.py", "files/reader.py"],
        "identity-grants": ["identity/baseline.py", "identity/enrich.py"],
    }
    # Split into numbered findings; match each finding to a seeded bug
    # only when it cites both sides.
    chunks = re.split(r"\n(?=\d+\. \*\*)", raw)
    claimed = []
    for chunk in chunks:
        for bug, sides in seeded.items():
            if all(s in chunk for s in sides):
                claimed.append(bug)
    meta = json.loads((ROOT / "demo" / "run-metadata.json").read_text())
    result = score(claimed, seeded.keys())
    result.update({
        "source": "demo/raw-response.md (Dec 13, 2026, saved verbatim)",
        "findings_in_response": len([c for c in chunks if re.match(r"\d+\. \*\*", c.strip())]),
        "prompt_tokens": meta["usage"]["prompt_tokens"],
        "runtime_s": meta["elapsed_s"],
        "cost_usd": 0,
        "cost_note": "free Savant window; ~$0.19 input at list price",
    })
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).parent / "results.json"))
    args = ap.parse_args()

    start = time.perf_counter()
    per_case = []
    claimed = []
    for case in CASES:
        rule = detect(case)
        if rule:
            claimed.append(case["id"])
        per_case.append({"id": case["id"], "buggy": case["buggy"],
                         "detected": bool(rule), "rule": rule,
                         "source": case["source"]})
    elapsed = time.perf_counter() - start
    baseline = score(claimed, [c["id"] for c in CASES if c["buggy"]])
    baseline.update({
        "cases": len(CASES),
        "buggy_cases": sum(1 for c in CASES if c["buggy"]),
        "fixed_controls": sum(1 for c in CASES if not c["buggy"]),
        "runtime_s": round(elapsed, 4),
        "cost_usd": 0,
        "note": "Deterministic pattern baseline on reconstructed "
                "real-defect patterns. Not a Savant score; perfect or "
                "near-perfect here would not generalize.",
    })
    results = {
        "generated": "local run, no network, no SUBQ_API_KEY",
        "savant_demo_rescored": rescore_demo(),
        "deterministic_baseline_real_patterns": baseline,
        "per_case": per_case,
        "live_savant_rerun": {
            "status": "not run",
            "reason": "No SUBQ_API_KEY in environment and no spend "
                      "approved; free window ended Dec 14, 2026. "
                      "Scorer above grades a rerun unchanged.",
        },
    }
    Path(args.out).write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps({k: results[k] for k in
                      ("savant_demo_rescored",
                       "deterministic_baseline_real_patterns")}, indent=2))
    print(f"written: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

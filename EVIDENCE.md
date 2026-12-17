# Evidence ledger — what was measured, separately

This file exists because three different kinds of evidence were being read
as one number. They are not interchangeable.

## A. Savant seeded-demo smoke check (n=1 run, 4 seeded bugs)

One Savant request over Django + 4 seeded cross-file bugs returned exactly
4 findings, all seeded, 0 unseeded. Counts: TP 4, FP 0, FN 0.
Recall 4/4, Wilson 95% CI 51.0–100%. Precision 4/4, same CI.
This is a smoke check that whole-repo context can surface zero-shared-
vocabulary bug pairs at 1.87M prompt tokens (46.8% of the advertised 4M
window — not a 4M stress test). Temperature is fixed at 1.0 by the
provider, n=1, so variance is unmeasured. It does not prove general
code-review reliability.

## B. Deterministic baseline on real-defect patterns (15 cases, not Savant)

15 cases: 9 buggy reconstructions + 6 fixed negative controls.
Counts: TP 8, FP 0, FN 1, TN 6.
Recall 8/9 = 0.889, Wilson 95% CI 56.5–98.0%.
Precision 8/8 = 1.00, Wilson 95% CI 67.6–100%.
False-positive rate on controls 0/6, Wilson 95% CI 0–39.0%.
The baseline is a disclosed pattern checker written for these defect
classes; its score does not generalize and is not a Savant score. Its
purpose is ground truth with negative controls, ready to grade a live
model run unchanged.

Live Savant run Dec 17, 2026 (free extension, $0, one request,
anonymized case_01–case_15): TP 8, FP 0, FN 1, TN 6. Precision 8/8,
recall 8/9 = 0.889, same Wilson CIs as above. Savant caught the
cache-key alias case the baseline missed and missed length-not-validated.
97.1 s, prompt 1,446 tokens, completion 8,308 (reasoning 7,899).
Raw scored artifact: `real_benchmark/savant-15-results.json`.
Symlink-case mechanism cited path traversal rather than symlink
following; counted TP for both evidence files/containment failure and
disclosed in the artifact. Small cases do not prove whole-repo scale;
section A remains the scale evidence.

## C. Dogfooding case study (unscripted, own repo)

Auditing this repo against its own demo evidence found 3 naturally
occurring defects (missing max_tokens/findings cap, symlink pack leak,
dead `.env.example` suffix entry), each fixed with a regression test.
These were found by local audit, not emitted by Savant, so they are not
counted in A or B precision/recall. Savant emitted no unscripted
findings in the demo run, so there are no censored unscripted false
positives. Self-found bugs are weaker evidence than third-party finds
and are labeled as such.

## Adjudication rules (locked for scoring)

- A finding is TP only if it cites file:line on both sides of the bug
  and names the correct mechanism; one side or wrong mechanism = FN,
  and the claim also counts as FP if it asserts a different bug.
- Duplicate findings on one root cause count once (first match TP,
  repeats ignored, not FP).
- Info/style nitpicks without a failure scenario are excluded from
  both TP and FP and listed separately.
- Unseeded findings are hand-checked and reported as TP/FP separately;
  none occurred in the demo run.
- Scorer (`real_benchmark/run_benchmark.py:score`) was written Dec 17
  to re-score the saved Dec 13 response; matching is by seeded-bug id
  keywords, disclosed in code, not tuned per finding.

## Short-context / retrieval comparison (why whole-repo)

Two seeded pairs share no distinctive vocabulary, so a query-driven
retriever has no bridge to fetch both halves:

1. Cache identity: `ledger/memo_store.py` speaks of documents/memo;
   `ledger/monthly_view.py` speaks of accounts/monthly summaries. A
   grep for "account" never reaches the memo store; a grep for
   "document" never reaches the account view. Either file alone looks
   correct: a clean key-value memo, and a view that checks its rows by
   account. Only together does the month-only key leak across accounts.
2. Lock units: `hold/tuning.py` defines `SETTLEMENT_WINDOW = 250`
   with no unit; `hold/guard.py` adds it to `time.monotonic()`
   seconds. Grep finds the constant, but nothing in either file states
   milliseconds — the intended 250 ms exists only in the ground-truth
   test. A single-file reader sees a plausible 250-second guard.

Honest limit: a strong static analyzer or an agent with repo-wide grep
tools could find pair 1 by following the import; the claim is narrower
— retrieval-by-similarity and single-file review miss these, and one
whole-repo request did not. No RAG baseline was run; that comparison
remains unmeasured.

## Run ledger (saved demo artifact)

- Provider/endpoint: SubQ API, `POST https://api.subq.ai/v1/chat/completions`
- Model id sent: `subq-savant-latest` (moving alias; exact underlying
  version not recorded — reproducibility gap, stated plainly)
- Reasoning effort: not set/recorded. Temperature: provider-fixed 1.0.
- Request 1: max_tokens 10000, finish length, 1,870,967 prompt tokens,
  10,000 completion tokens all reasoning, empty content, 332 s. Kept in
  the ledger, not dropped.
- Request 2: max_tokens 60000, finish stop, 67.6 s API elapsed
  (pack/score time not separately timed; n=1, no variance).
- Tokens request 2: prompt 1,870,986 (cached 0), completion 3,267
  (reasoning 2,583, visible 684).
- Cost: $0 in free window. At list $0.10/M input + $0.50/M output:
  input $0.1871 + output $0.0016 = $0.1887. Cached-input rate $0.01/M
  did not apply (cached_tokens 0).
- Pack manifest: Django HEAD 56b3b1bf02099ec86c6a4ef7ed17dd674689cedd
  + benchmark_fixture/src modules; 1,128 files, 7,266,308 chars.
  Excluded: proof tests, binaries, lockfiles, >1 MB, credential-named.
- Failures/retries: 2 requests total, no 400/429/timeout observed.
- Free extension Dec 17: SubQ email said Savant/Snap stay free a few
  more days on API; tiny test returned HTTP 200 and the 15-case live
  run above cost $0. No payment made.

## What this does NOT prove

- Not general code-review quality; 4 seeded + 15 pattern cases is small.
- Not 4M-window behavior; 1.87M is 46.8% of the window.
- Not variance or reliability at temperature 1.0; n=1 saved run.
- Findings are static hypotheses until a test/human confirms; seeded
  bugs had pre-written failing tests, unseeded ones would need proof.
- No RAG/short-context model baseline was run on the same haystack.

## Artifact scrub (Dec 17)

Repo tree and saved demo artifact scanned for keys, private keys,
host paths, and .env contents: no secrets found; only the env-var name
`SUBQ_API_KEY` and `<redacted>` placeholders. The symlink leak was
proven with a temp repo outside this tree and fixed before any pack of
this repo was sent anywhere; no packed artifact containing outside
files is published. `__pycache__` removed from the tree.

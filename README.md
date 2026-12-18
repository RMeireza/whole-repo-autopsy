# Whole-Repo Autopsy

**Audit an entire codebase in one request — no retrieval, no chunking, no hoping the right files were fetched.**

> Status: demo run complete (Sun Dec 13, 2026, free Savant window).
> One request, 1,870,986 prompt tokens, found 4 of 4 seeded cross-file
> bugs, 0 false positives. Raw output and scoring in `demo/`.

## Unscripted catch + real-bug benchmark (Dec 17, 2026)

Not everything here was planted. Auditing our own shipped code
against our own demo evidence found three naturally occurring
defects, now fixed with regression tests (`tests/`):

1. `build_request` sent no `max_tokens` and no findings cap, the two
   settings the demo proved necessary (10,000 tokens eaten by
   reasoning, empty content). The shipped command did not reproduce
   the demo. Now defaults to `max_tokens=60000`, "at most 8 findings".
2. `collect_files` followed symlinks: a link inside a repo packed a
   file **outside** it, ready to send to the API. Proven locally,
   then fixed (symlinks skipped, containment/size checked before
   reading, credential-named files never packed).
3. `.env.example` sat in the suffix set where it could never match
   (`Path.suffix` is `.example`), so it was silently never packed.

Real-defect benchmark (`real_benchmark/`, $0, no API key): 15 cases,
9 buggy reconstructions of real defect patterns (tar-slip,
peer-length trust, cache-key identity omission, traversal, shared
mutable, unit mismatch, SQL formatting, plus the symlink leak above)
and 6 fixed negative controls. A disclosed deterministic baseline
scored **precision 8/8 (Wilson 95% CI 67.6–100%), recall 8/9 = 0.889
(Wilson 95% CI 56.5–98.0%), 0 FP on 6 fixed controls** in <0.01 s;
its one miss (cache key via local alias) is reported, not tuned away.
Separately, the saved Savant demo is a 4-case smoke check (n=1 run):
4/4 found, 0 unseeded, Wilson 95% CI 51.0–100% — not parity with the
15-case set. Full split, adjudication rules, short-context comparison,
run ledger, and what-this-does-not-prove box: `EVIDENCE.md`. Live
Savant 15-case run Dec 17 under SubQ free extension ($0): TP 8, FP 0,
FN 1, TN 6, precision 8/8, recall 8/9, 97.1 s. Artifact:
`real_benchmark/savant-15-results.json`.

## The problem

Code-review assistants usually work by retrieval: embed the repo, fetch the
chunks that look relevant to a question, and reason over that slice. That
works for "where is X defined?" It fails for a class of bugs that only exist
*between* files:

- a value is produced with one meaning in module A and consumed with another
  meaning in module B;
- a safety check exists in one layer and is quietly bypassed by a second
  entry point;
- two defaults, units, or namespaces drift apart across files that never
  mention each other by name.

Retrieval can't fetch what the query doesn't know to ask for. If the two
halves of a bug share no vocabulary, similarity search will not put them in
the same context — so the model never sees the contradiction.

## How it works

SubQ Savant offers a context window large enough (advertised at 4M tokens)
to hold a whole repository at once. Whole-Repo Autopsy uses exactly that:

1. **Pack.** Walk the repo, skip the noise (`.git`, `node_modules`, virtual
   envs, binaries, lockfiles, minified bundles), and concatenate every
   source file into one text blob. Each file gets a
   `=== path:line-count ===` header and every line is numbered, so the
   model can cite `file:line` evidence precisely.
2. **Ask once.** Send the entire packed repo in a single
   `POST https://api.subq.ai/v1/chat/completions` request
   (model `subq-savant-latest`), asking specifically for cross-file bugs,
   each with an evidence chain of `file:line` references in data-flow order.
3. **Verify.** Every finding must cite lines that exist in the pack. A
   finding without a checkable chain is discarded, not trusted.

One request, whole repo, evidence or it didn't happen.

## Usage

Stdlib-only Python 3. No dependencies to install.

```bash
# Pack a repo and see its size (file count, bytes, approx tokens)
python3 autopsy.py pack /path/to/repo --out packed.txt

# Dry-run audit: pack + show request size, send nothing
python3 autopsy.py audit /path/to/repo

# Live audit: one Savant request (key read from the environment only)
SUBQ_API_KEY=... python3 autopsy.py audit /path/to/repo
```

Token counts printed by `pack` are an estimate (`chars / 4`) and are
labeled as such — real tokenizers vary by language. Use them for sizing,
not billing.

## Demo results (Dec 13, 2026)

![Whole-Repo Autopsy demo run](demo/IMG-20261215-WA0175.jpg)

![Savant findings versus ground truth](demo/IMG-20261215-WA2765.jpg)

Target: Django's `django/` package (shallow clone, HEAD
`56b3b1bf02099ec86c6a4ef7ed17dd674689cedd`) as a large real-world
haystack, with four seeded cross-file bugs injected from
`benchmark_fixture/src/` (see `BENCHMARK.md`). Each bug was proven real
by a failing ground-truth test before the run; the proof tests were not
packed into the request.

- Packed: **1,128 files, 7,266,308 chars** (~1.82M tokens estimated)
- One Savant request: **1,870,986 prompt tokens** actual, 67.6 s, HTTP 200
- Cost: $0 inside the free Savant window (~$0.19 input at list price)
- **Found 4 of 4 seeded bugs, 0 false positives** — the model returned
  exactly the four seeded defects, each citing `file:line` evidence on
  both sides of the bug.

Full scoring, verbatim response, prompt, and run metadata: `demo/`.
That directory also documents the failed first request
(`max_tokens: 10000` was consumed entirely by reasoning, empty content)
and the fix.

## Honest limitations

- **Estimate, not measurement.** Pack sizes use `chars / 4`. A repo near a
  context boundary needs a real tokenizer count before anyone claims it
  fits or doesn't.
- **Packing is lossy by design.** Binaries, lockfiles, generated and
  minified files, and files over 1 MB are skipped. A bug hiding in a
  skipped file is invisible to the audit.
- **One shot, no tools.** The model cannot run code, grep, or ask follow-ups
  inside the single request. Findings are hypotheses until a human (or a
  test) confirms them.
- **False positives are expected.** Cross-file reasoning over a huge
  context will produce plausible-but-wrong chains. That is why every
  finding requires `file:line` evidence and why the benchmark scores
  precision, not just recall.
- **Cost and privacy.** Sending a whole repo to an API means the whole repo
  leaves your machine, and large requests cost accordingly. Only audit
  code you are allowed to send.
- **Small benchmark.** Four seeded bugs in one haystack is a demonstration,
  not a general code-review benchmark. Seeded modules are small and clean
  compared with real defect sites. `real_benchmark/` adds real-defect
  patterns with fixed controls, but its baseline is a pattern checker,
  not Savant. Savant was also run live on that 15-case set on Dec 17
  (TP 8, FP 0, FN 1, TN 6; see `EVIDENCE.md`), but those small cases
  do not prove whole-repo scale.

# Real-bug benchmark (Dec 17, 2026)

The seeded demo (`../BENCHMARK.md`, `../demo/`) proves Savant can find
four planted cross-file bugs in a Django haystack. Judges rightly ask:
what about bugs nobody planted? This directory answers as far as can
be done locally, honestly, and at $0.

## What was run

```bash
python3 real_benchmark/run_benchmark.py   # writes results.json
python3 -m unittest discover -s tests -v
```

No network, no `SUBQ_API_KEY`, no spend. The free Savant window ended
Dec 14, 2026 and no key was in the environment, so **no live Savant
rerun is claimed here**. The scorer is the same one that would grade
a live rerun unchanged once a key/budget is approved.

## Results (results.json)

| Run | TP | FP | FN | Precision | Recall | Runtime | Cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| Savant demo smoke check, re-scored saved response (n=1) | 4 | 0 | 0 | 4/4, CI 51–100% | 4/4, CI 51–100% | 67.6 s | $0 (free window; $0.1887 list) |
| Deterministic baseline, real-defect patterns (15 cases) | 8 | 0 | 1 | 8/8, CI 67.6–100% | 8/9, CI 56.5–98.0% | <0.01 s | $0 |

Baseline set: 15 cases in `cases.py` — 9 buggy, 6 fixed negative
controls. Buggy patterns are original reconstructions of real defect
classes (tar-slip / CVE-2007-4559 pattern, peer-length trust /
CVE-2014-0160 pattern, cache-key identity omission, check-before-
normalize traversal, shared-mutable privilege leak, ms-vs-s unit
mismatch, SQL string formatting) plus one naturally occurring bug
from this repo itself (below). Fixed controls are the same code with
the guard present, so false positives are measurable: the baseline
produced none. Its one miss is deliberate realism: a cache key built
through a local alias (`key = month`) evades the simple pattern.

**What this does not show:** the baseline is a disclosed pattern
checker, not Savant and not a general code reviewer. A high score on
reconstructions of patterns it was written to check would not
generalize, and is not claimed to. The value is (a) ground truth with
negative controls, ready to grade a live model, and (b) the
unscripted catches below, which were real.

## Unscripted catches in this repo (found Dec 17, fixed, tested)

Auditing our own shipped code against our own demo evidence found
three naturally occurring defects nobody seeded:

1. **Shipped command did not reproduce the demo.** `build_request`
   sent no `max_tokens` and the prompt had no findings cap — the two
   settings the Dec 13 demo proved necessary (10,000 tokens were
   eaten by reasoning, empty content; 60,000 + "at most 8 findings"
   succeeded). Fixed: default `max_tokens=60000`, cap in prompt,
   `--max-tokens` flag.
2. **Symlink pack leak.** `collect_files` read through symlinks, so a
   link inside a repo packed (and would have sent to the API) a file
   outside the repo; it also read whole files before the 1 MB cap
   applied. Proven with a temp repo linking outside, then fixed:
   symlinks skipped, containment + size checked before reading,
   credential-named files never packed.
3. **Dead `.env.example` entry.** It sat in the suffix set, but
   `Path(".env.example").suffix` is `.example`, so the file was
   silently never packed. Fixed by name matching.

Each has a regression test in `../tests/test_autopsy.py`. The README
screenshot embeds also pointed at files missing from the local pack
(they existed on GitHub, uploaded Dec 15); the local copies are now
restored byte-identical to the remote, so embeds resolve both places.

## Next step for a live number

With an approved key/budget (~$0.19 input at list price for a
Django-scale pack), pack `cases.py` buggy+fixed files into a haystack
the same way as the demo, run one Savant request, and grade with
`run_benchmark.score()`. Until then, Savant's only measured number
remains the seeded 4/4, 0 FP demo — stated as such.

Evidence split, CIs, adjudication, short-context comparison, run
ledger, scrub, and limits: `../EVIDENCE.md`.

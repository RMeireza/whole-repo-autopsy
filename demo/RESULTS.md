# Demo results — Sun Dec 13, 2026 (free Savant window)

## Setup

- Target: Django's `django/` package, shallow clone at
  `56b3b1bf02099ec86c6a4ef7ed17dd674689cedd` (BSD-3-Clause), used purely
  as a large real-world haystack.
- Seeded: the 8 fixture modules from `benchmark_fixture/src/` copied to
  `django/ledger/`, `django/hold/`, `django/files/`, `django/identity/`
  (plus empty `__init__.py`). The proof tests were **not** packed.
  Before seeding, all 4 ground-truth tests failed against the fixture
  for the seeded reason (4 failures, 0 errors).
- Pack: **1,128 files, 6,363,065 source bytes, 7,266,308 packed chars**
  (~1,816,577 tokens by chars/4 estimate).
- One request: `POST https://api.subq.ai/v1/chat/completions`,
  model `subq-savant-latest`. Actual usage: **1,870,986 prompt tokens**,
  3,267 completion tokens (2,583 reasoning), 67.6 s, HTTP 200,
  response `chatcmpl-mxlwwvms_zbpzh0`.
- Cost: **$0** — inside the free Savant window (ends Dec 14, 14:59 WIB).
  At the post-window list price of $0.10/1M input tokens, the same
  request would cost about $0.19 in input tokens.

## Score: found 4 of 4, 0 false positives

| # | Seeded bug | Found | Evidence cited both sides |
|---|-----------|-------|---------------------------|
| 1 | Cache key ignores account (`ledger/`) | yes | `memo_store.py:7,11` + `monthly_view.py:12,16` |
| 2 | Lock window unit mismatch (`hold/`) | yes | `tuning.py:4` + `guard.py:5,9,17` |
| 3 | Path check before normalization (`files/`) | yes | `gate.py:3,7-8` + `reader.py:6-7` |
| 4 | Shared mutable grants list (`identity/`) | yes | `baseline.py:3,7` + `enrich.py:9-10` |

The model returned exactly 4 findings — the 4 seeded bugs, nothing
else. Full verbatim response: `raw-response.md`. One citation is off by
one line (`gate.py:7-8`; the check is at line 7). Bug 2 was reported at
medium confidence, correctly noting the unit is undocumented in code —
the intended 250 ms exists only in the ground-truth test.

## The failed first request (kept for honesty)

Request 1 used `max_tokens: 10000`. HTTP 200, 1,870,967 prompt tokens,
but all 10,000 completion tokens were reasoning and the content came
back empty after 332 s. Request 2 raised `max_tokens` to 60,000 and
capped output (max 8 findings, <150 words each); it finished in 67.6 s
with 3,267 completion tokens. Lesson: budget completion tokens for
reasoning, not just the visible answer.

## Reproduce

```bash
git clone --depth 1 https://github.com/django/django.git
cp -r benchmark_fixture/src/{ledger,hold,files,identity} django/django/
touch django/django/{ledger,hold,files,identity}/__init__.py
python3 autopsy.py pack django/django --out packed.txt
SUBQ_API_KEY=... python3 autopsy.py audit django/django
```

Note: as of Dec 17, 2026 `autopsy.py` sends the capped prompt in
`prompt.txt` and defaults to `max_tokens=60000`, so a rerun is
like-for-like with request 2 (before that fix it sent neither; see
`../real_benchmark/README.md`).

# Seeded benchmark fixture (standalone)

Fresh, original code written for Whole-Repo Autopsy, implementing the
four patterns in `../BENCHMARK.md` as eight small modules under `src/`,
two files per bug, with deliberately disjoint vocabulary across each
pair. Nothing here is copied from any consult or external source.

- `src/` is the seeded code. On Sunday it gets renamed and injected
  into the chosen target repo; this standalone copy exists so the bugs
  are proven before they ever touch the target.
- `proof/` holds one ground-truth test per bug, stating the correct
  behaviour. Against the seeded code all four tests FAIL, each for the
  seeded reason; that failure is the proof the bug is real. The proof
  directory must never be packed into a demo request.

Verify:

```
cd proof
PYTHONPATH=../src python3 -m unittest discover -s . -v
# expected: 4 tests, 4 failures, no errors
```

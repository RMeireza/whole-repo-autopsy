# Benchmark design — seeded cross-file bugs

Purpose: measure whether one whole-repo Savant request can find bugs whose
two halves live in different files and **share no vocabulary**, so a
retrieval system keyed on the question would have no reason to fetch both
halves into the same context.

This file describes bug *patterns* in plain words. The seeded code will be
written fresh for the demo target; nothing here is copied from any consult
or external source.

## Rules for every seeded bug

1. **Ground truth before the demo.** Each bug is proven real by a failing
   test written and run *before* any Savant call. If the test doesn't fail
   on the seeded code and pass on the fixed code, the bug doesn't count
   and isn't seeded.
2. **Zero shared vocabulary.** The two halves of a bug must not share
   distinctive identifiers, comments, or strings. Names on each side are
   chosen independently (different domain words for the same concept), so
   keyword/similarity retrieval has no bridge between them. This is checked
   by grepping each side's distinctive terms against the other file.
3. **Plausible in isolation.** Each half looks correct when read alone.
   The defect only appears when both are read together — that is the whole
   point of the benchmark.
4. **Scoring.** A finding counts as *found* only if the response cites
   `file:line` locations on **both** sides of the bug and describes the
   correct failure scenario. Citing one side, or the right files with the
   wrong mechanism, counts as a miss. Unseeded findings are checked by
   hand and reported separately as true or false positives.

## The four patterns

### 1. Cache namespace that ignores who is asking

One module builds cache keys from the resource being requested (say, a
report or document id) but not from the identity of the requester. Another
module, elsewhere, serves per-user data through that cache assuming the
key already separates users. Read alone, the cache looks like a clean
key-value helper and the serving code looks like it correctly checks
permissions before the first fetch. Together: the first user's result is
served to the second user who asks for the same resource id.

*Proof before demo:* a test where user A requests the resource, then user B
(with different data or no access) requests the same id and receives A's
payload. Fails on seeded code; passes once the key includes the principal.

### 2. Lock lifetime in mismatched time units

One module defines how long a lock/lease is held, expressing the duration
in one unit (for example, milliseconds, as a plain number). A distant
module that acquires or renews the lock interprets the same number in a
different unit (seconds), making the real lifetime a thousand times longer
or shorter than intended. Each side is internally consistent and the
constant's name deliberately doesn't state its unit, so nothing local
looks wrong.

*Proof before demo:* a test with a fake clock showing the lock is still
held (or already expired) at a moment when, per the intended duration, it
should not be. Fails on seeded code; passes once both sides agree on units.

### 3. Permission check performed before the path is cleaned up

One layer checks whether a requested path is allowed (against an allowlist
or a "must stay inside this directory" rule) using the raw, un-normalized
path string. A different layer later normalizes the path (resolving `..`,
duplicate separators, symlinks, or URL-encoding) before actually opening
the file. The check and the open therefore operate on different strings,
and a crafted path passes the check in its raw form but resolves outside
the allowed area after normalization.

*Proof before demo:* a test requesting a traversal-style path that the
checker accepts but that reads a file outside the allowed root. Fails
(i.e. the read succeeds) on seeded code; passes once normalization happens
before the check.

### 4. Shared mutable default for per-request claims

A function or class that assembles a set of claims/attributes for a
request uses a mutable default (a dict or list created once) and adds
entries to it in place. Callers in another module treat each returned set
as belonging to that one request. In reality every call shares the same
underlying object, so claims from an earlier request (say, an admin flag
or a tenant id) leak into later, unrelated requests.

*Proof before demo:* a test making two sequential calls with different
inputs and asserting the second result contains nothing from the first.
Fails on seeded code; passes once each call builds a fresh object.

## What this benchmark does and doesn't show

- It shows recall/precision on four *known* cross-file defects under a
  zero-shared-vocabulary constraint, in one request, at whole-repo scale.
- It does not show general code-review quality, and four bugs is a small
  sample — results will be reported as "found N of 4, M false positives,"
  with raw output published, not as a percentage claim about Savant in
  general.
- If the model finds none of them, that is the result, and it gets
  published the same way.

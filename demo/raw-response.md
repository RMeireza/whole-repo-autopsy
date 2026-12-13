# Raw Savant response (request 2, verbatim)

1. **Path-traversal check bypassed by normalization in the file reader**
   - Evidence: `files/gate.py:3` (`ALLOWED_ROOT = "/srv/public"`), `files/gate.py:7-8` (`may_serve` tests the raw string), `files/reader.py:6-7` (`resolved_location` runs `posixpath.normpath`).
   - Why: the gate decides on the unnormalized name, but the reader opens the normalized one. A request for `/srv/public/../../etc/passwd` starts with `/srv/public/`, so `may_serve` returns True, yet `resolved_location` yields `/etc/passwd`, outside the allowed root.
   - Severity: high. Confidence: high.

2. **Baseline profile grants leak between users via a shared list**
   - Evidence: `identity/baseline.py:3` (`_BASE` holds `"grants": ["read"]`), `identity/baseline.py:7` (`profile = dict(_BASE)` shallow copy), `identity/enrich.py:9-10` (`profile["grants"].append("manage-members")`).
   - Why: `dict()` copies only the outer dict, so every profile shares `_BASE["grants"]`. After one org admin signs in, the privilege is permanently appended to the shared list and every later ordinary sign-in inherits `manage-members`.
   - Severity: high. Confidence: high.

3. **Monthly-summary memo keyed by month only, leaking one account's data to another**
   - Evidence: `ledger/memo_store.py:7` and `:11` (cache keyed solely by `document_id`), `ledger/monthly_view.py:12` (`recall(month)`), `ledger/monthly_view.py:16` (`remember(month, rendered)`), with distinct rows at `ledger/monthly_view.py:6-7`.
   - Why: `account_id` is dropped from the cache key. `monthly_summary("acct-a", "2026-11")` stores `"A: balance 1200"` under `"2026-11"`; the next call `monthly_summary("acct-b", "2026-11")` returns A's summary instead of B's.
   - Severity: high. Confidence: high.

4. **Settlement window constant has no unit and is consumed as seconds**
   - Evidence: `hold/tuning.py:4` (`SETTLEMENT_WINDOW = 250`, described only as a contention window), `hold/guard.py:5` (imports it), `hold/guard.py:9` (clock is `time.monotonic`), `hold/guard.py:17` (`now + SETTLEMENT_WINDOW`).
   - Why: the value was tuned as a sub-second contention window (milliseconds), but `monotonic()` is in seconds, so `acquire()` keeps returning False for 250 seconds after one acquisition instead of ~0.25 s.
   - Severity: medium. Confidence: medium (unit is undocumented; the mismatch is factual).

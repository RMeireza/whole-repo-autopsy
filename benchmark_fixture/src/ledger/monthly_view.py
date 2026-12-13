"""Per-account monthly summaries."""

from ledger.memo_store import recall, remember

_ROWS = {
    ("acct-a", "2026-11"): "A: balance 1200",
    ("acct-b", "2026-11"): "B: balance 37",
}


def monthly_summary(account_id, month):
    hit = recall(month)
    if hit is not None:
        return hit
    rendered = _ROWS[(account_id, month)]
    remember(month, rendered)
    return rendered

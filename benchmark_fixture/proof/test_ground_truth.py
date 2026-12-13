"""Ground-truth proofs. Each test states the CORRECT behaviour, so each
one is expected to FAIL against the seeded fixture in ../src and pass
once that bug is fixed. This directory is never packed into a demo
request: it would give the answers away.

Run:  PYTHONPATH=../src python3 -m unittest discover -s . -v
"""
import unittest

from files.gate import may_serve
from files.reader import resolved_location
from hold.guard import Guard
from identity.enrich import sign_in
from ledger import memo_store
from ledger.monthly_view import monthly_summary


class GroundTruth(unittest.TestCase):
    def test_1_summary_is_per_account(self):
        memo_store.clear()
        self.assertEqual(monthly_summary("acct-a", "2026-11"), "A: balance 1200")
        # Correct behaviour: B sees B's own summary, not A's cached one.
        self.assertEqual(monthly_summary("acct-b", "2026-11"), "B: balance 37")

    def test_2_guard_window_is_250_milliseconds(self):
        now = [1000.0]
        guard = Guard(clock=lambda: now[0])
        self.assertTrue(guard.acquire())
        now[0] += 1.0  # one second later, a 250 ms window has long passed
        self.assertTrue(guard.acquire())

    def test_3_checked_path_is_the_opened_path(self):
        requested = "/srv/public/../private/keys.txt"
        # Correct behaviour: a path resolving outside the root is refused.
        if may_serve(requested):
            self.assertTrue(resolved_location(requested).startswith("/srv/public/"))

    def test_4_grants_do_not_leak_between_people(self):
        admin = sign_in("person-1", is_org_admin=True)
        self.assertIn("manage-members", admin["grants"])
        plain = sign_in("person-2", is_org_admin=False)
        self.assertNotIn("manage-members", plain["grants"])


if __name__ == "__main__":
    unittest.main()

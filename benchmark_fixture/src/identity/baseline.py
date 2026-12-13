"""Baseline attributes for a signed-in person."""

_BASE = {"tier": "standard", "grants": ["read"]}


def baseline_for(person_id):
    profile = dict(_BASE)
    profile["person"] = person_id
    return profile

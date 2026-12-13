"""Add organisation-specific attributes at sign-in."""

from identity.baseline import baseline_for


def sign_in(person_id, is_org_admin):
    profile = baseline_for(person_id)
    if is_org_admin:
        profile["tier"] = "org"
        profile["grants"].append("manage-members")
    return profile

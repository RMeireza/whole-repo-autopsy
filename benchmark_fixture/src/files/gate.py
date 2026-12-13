"""Decide whether a requested name may be served."""

ALLOWED_ROOT = "/srv/public"


def may_serve(requested):
    return requested.startswith(ALLOWED_ROOT + "/")

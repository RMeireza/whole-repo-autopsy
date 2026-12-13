"""Resolve a requested name to the file that will be opened."""

import posixpath


def resolved_location(requested):
    return posixpath.normpath(requested)

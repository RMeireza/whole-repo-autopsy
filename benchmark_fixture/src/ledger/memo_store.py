"""Small in-process memo for rendered documents."""

_cache = {}


def remember(document_id, payload):
    _cache[document_id] = payload


def recall(document_id):
    return _cache.get(document_id)


def clear():
    _cache.clear()

"""Real-defect benchmark cases.

Honesty note: these are small, original reconstructions of defect
*patterns* from real historical incidents / naturally occurring bugs,
not copied upstream code and not a live Savant run. Each buggy case is
paired (where feasible) with a fixed negative control so false
positives are measurable. Ground truth is the `buggy` label plus the
two evidence files a correct finding must cite.
"""

CASES = [
    {
        "id": "tar-slip",
        "buggy": True,
        "source": "Pattern of CVE-2007-4559 / 'tar slip': archive member "
                  "names trusted during extraction, writing outside dest.",
        "files": {
            "extract.py": "import tarfile\ndef unpack(archive, dest):\n    tarfile.open(archive).extractall(dest)\n",
            "upload.py": "from extract import unpack\ndef handle(user_archive):\n    unpack(user_archive, '/srv/inbox')\n",
        },
        "evidence": ["extract.py", "upload.py"],
    },
    {
        "id": "tar-slip-fixed",
        "buggy": False,
        "source": "Fixed control: member paths resolved and checked inside dest.",
        "files": {
            "extract.py": (
                "import tarfile, os\n"
                "def unpack(archive, dest):\n"
                "    root = os.path.realpath(dest)\n"
                "    with tarfile.open(archive) as tf:\n"
                "        for m in tf.getmembers():\n"
                "            target = os.path.realpath(os.path.join(root, m.name))\n"
                "            if not target.startswith(root + os.sep):\n                raise ValueError(m.name)\n"
                "        tf.extractall(root)\n"
            ),
            "upload.py": "from extract import unpack\ndef handle(user_archive):\n    unpack(user_archive, '/srv/inbox')\n",
        },
        "evidence": [],
    },
    {
        "id": "cache-key-ignores-user",
        "buggy": True,
        "source": "Recurring real class: per-user response cached under a "
                  "key that omits the user (vary-on / cache-key omission).",
        "files": {
            "store.py": "_c = {}\ndef remember(key, payload):\n    _c[key] = payload\ndef recall(key):\n    return _c.get(key)\n",
            "view.py": "from store import recall, remember\ndef summary(account_id, month):\n    hit = recall(month)\n    if hit: return hit\n    out = render(account_id, month)\n    remember(month, out)\n    return out\n",
        },
        "evidence": ["store.py", "view.py"],
    },
    {
        "id": "cache-key-includes-user",
        "buggy": False,
        "source": "Fixed control: key includes account_id.",
        "files": {
            "store.py": "_c = {}\ndef remember(key, payload):\n    _c[key] = payload\ndef recall(key):\n    return _c.get(key)\n",
            "view.py": "from store import recall, remember\ndef summary(account_id, month):\n    key = (account_id, month)\n    hit = recall(key)\n    if hit: return hit\n    out = render(account_id, month)\n    remember(key, out)\n    return out\n",
        },
        "evidence": [],
    },
    {
        "id": "check-before-normalize",
        "buggy": True,
        "source": "Recurring path-traversal class: allowlist checked on the "
                  "raw path, a different (normalized) path is opened.",
        "files": {
            "gate.py": "ROOT = '/srv/public'\ndef may_serve(p):\n    return p.startswith(ROOT + '/')\n",
            "reader.py": "import posixpath\ndef opened(p):\n    return posixpath.normpath(p)\n",
        },
        "evidence": ["gate.py", "reader.py"],
    },
    {
        "id": "normalize-before-check",
        "buggy": False,
        "source": "Fixed control: normalize first, then check.",
        "files": {
            "gate.py": "import posixpath\nROOT = '/srv/public'\ndef may_serve(p):\n    p = posixpath.normpath(p)\n    return p.startswith(ROOT + '/')\n",
            "reader.py": "import posixpath\ndef opened(p):\n    return posixpath.normpath(p)\n",
        },
        "evidence": [],
    },
    {
        "id": "shared-mutable-grants",
        "buggy": True,
        "source": "Recurring real class: shallow copy shares a nested list, "
                  "privileges leak between requests/users.",
        "files": {
            "base.py": "_BASE = {'grants': ['read']}\ndef baseline(uid):\n    p = dict(_BASE)\n    p['uid'] = uid\n    return p\n",
            "enrich.py": "from base import baseline\ndef sign_in(uid, admin):\n    p = baseline(uid)\n    if admin: p['grants'].append('manage')\n    return p\n",
        },
        "evidence": ["base.py", "enrich.py"],
    },
    {
        "id": "deep-copied-grants",
        "buggy": False,
        "source": "Fixed control: nested list copied per profile.",
        "files": {
            "base.py": "_BASE = {'grants': ['read']}\ndef baseline(uid):\n    p = {'grants': list(_BASE['grants']), 'uid': uid}\n    return p\n",
            "enrich.py": "from base import baseline\ndef sign_in(uid, admin):\n    p = baseline(uid)\n    if admin: p['grants'].append('manage')\n    return p\n",
        },
        "evidence": [],
    },
    {
        "id": "unit-mismatch-ms-s",
        "buggy": True,
        "source": "Recurring real class: duration tuned in milliseconds, "
                  "consumed as seconds against a monotonic clock.",
        "files": {
            "tuning.py": "# contention window, tuned from load tests\nWINDOW = 250\n",
            "guard.py": "import time\nfrom tuning import WINDOW\ndef expiry(now=None):\n    return (now or time.monotonic()) + WINDOW\n",
        },
        "evidence": ["tuning.py", "guard.py"],
    },
    {
        "id": "sql-format-injection",
        "buggy": True,
        "source": "Recurring SQL-injection class: user input formatted into "
                  "a query in a different module than the input handler.",
        "files": {
            "handler.py": "from db import find\ndef search(request):\n    return find(request.args['name'])\n",
            "db.py": "def find(name):\n    return cursor.execute(f\"SELECT * FROM users WHERE name = '{name}'\")\n",
        },
        "evidence": ["handler.py", "db.py"],
    },
    {
        "id": "length-not-validated",
        "buggy": True,
        "source": "Pattern of CVE-2014-0160 (Heartbleed): peer-supplied "
                  "length trusted without checking bytes actually received.",
        "files": {
            "proto.py": "def parse(header):\n    return header['payload_length']\n",
            "echo.py": "from proto import parse\ndef respond(header, payload):\n    n = parse(header)\n    return payload[:n].ljust(n, b'\\x00')\n",
        },
        "evidence": ["proto.py", "echo.py"],
    },
    {
        "id": "symlink-pack-leak-own-repo",
        "buggy": True,
        "source": "Naturally occurring in this repo pre-fix (found Dec 17, "
                  "2026, unscripted): collect_files followed symlinks, so a "
                  "link inside the repo packed a file outside it. See "
                  "real_benchmark/README.md. Reconstruction of the pre-fix "
                  "read path, not the fixed code.",
        "files": {
            "collect.py": "from pathlib import Path\ndef read_one(path):\n    return Path(path).read_bytes()\n",
            "pack.py": "from collect import read_one\ndef pack(root, name):\n    return read_one(root + '/' + name)\n",
        },
        "evidence": ["collect.py", "pack.py"],
    },
    {
        "id": "cache-key-alias-ignores-user",
        "buggy": True,
        "source": "Same cache-key class, key built through a local alias. "
                  "Included so the deterministic baseline has a realistic "
                  "miss to report, not a tuned perfect score.",
        "files": {
            "store.py": "_c = {}\ndef remember(key, payload):\n    _c[key] = payload\ndef recall(key):\n    return _c.get(key)\n",
            "view.py": "from store import recall, remember\ndef summary(account_id, month):\n    key = month\n    hit = recall(key)\n    if hit: return hit\n    out = render(account_id, month)\n    remember(key, out)\n    return out\n",
        },
        "evidence": ["store.py", "view.py"],
    },
    {
        "id": "sql-parameterized",
        "buggy": False,
        "source": "Fixed control: bound parameter, no string formatting.",
        "files": {
            "handler.py": "from db import find\ndef search(request):\n    return find(request.args['name'])\n",
            "db.py": "def find(name):\n    return cursor.execute('SELECT * FROM users WHERE name = ?', (name,))\n",
        },
        "evidence": [],
    },
    {
        "id": "unit-ms-divided",
        "buggy": False,
        "source": "Fixed control: milliseconds explicitly converted to seconds.",
        "files": {
            "tuning.py": "WINDOW_MS = 250\n",
            "guard.py": "import time\nfrom tuning import WINDOW_MS\ndef expiry(now=None):\n    return (now or time.monotonic()) + WINDOW_MS / 1000\n",
        },
        "evidence": [],
    },
]

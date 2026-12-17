#!/usr/bin/env python3
"""Whole-Repo Autopsy — pack a repo into one text blob and (optionally)
ask SubQ Savant to audit it in a single long-context request.

Stdlib only. No dependencies.

Usage:
    python3 autopsy.py pack  <repo> [--out packed.txt]
    python3 autopsy.py audit <repo> [--out packed.txt] [--model MODEL]

`pack`  walks source files, prints stats, writes packed text.
`audit` packs, then:
        - if SUBQ_API_KEY is set in the environment, POSTs ONE request
          to https://api.subq.ai/v1/chat/completions
        - otherwise dry-runs: prints request size and exits cleanly.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API_URL = "https://api.subq.ai/v1/chat/completions"
DEFAULT_MODEL = "subq-savant-latest"

SKIP_DIRS = {
    ".git", "node_modules", "venv", ".venv", "__pycache__",
    ".mypy_cache", ".pytest_cache", ".tox", "dist", "build",
    ".next", ".idea", ".vscode", "target", "vendor",
}

SKIP_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "Cargo.lock",
    "poetry.lock", "Pipfile.lock", "composer.lock", "Gemfile.lock",
    "go.sum",
}

# Extensions we treat as source / text worth packing.
TEXT_EXTS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",
    ".go", ".rs", ".java", ".kt", ".scala", ".rb", ".php",
    ".c", ".h", ".cpp", ".cc", ".cxx", ".hpp", ".cs", ".swift",
    ".sh", ".bash", ".zsh", ".sql", ".graphql", ".proto",
    ".html", ".css", ".scss", ".vue", ".svelte",
    ".md", ".rst", ".txt", ".toml", ".yaml", ".yml", ".json",
    ".ini", ".cfg",
}

# Names whose suffix alone doesn't identify them as packable text.
# (".env.example" as a suffix entry never matches: Path.suffix is
# ".example". That dead entry was an unscripted catch, Dec 17, 2026.)
PACKABLE_NAMES = {"Dockerfile", "Makefile", "LICENSE", ".env.example"}

# Never pack credential material, even if its extension is packable.
SECRET_NAME_PARTS = ("credential", "secret", "id_rsa", ".pem", ".key")

MAX_FILE_BYTES = 1_000_000  # skip anything larger (likely generated/data)


def is_probably_minified(path: Path, text: str) -> bool:
    name = path.name.lower()
    if ".min." in name:
        return True
    lines = text.splitlines()
    if not lines:
        return False
    # A few very long lines = minified / generated bundle.
    longest = max(len(line) for line in lines)
    return longest > 2000 and len(lines) < 50


def looks_binary(data: bytes) -> bool:
    return b"\x00" in data[:8192]


def collect_files(root: Path):
    """Yield (relative_path, text) for packable files under root, sorted."""
    root = root.resolve()
    collected = []
    skipped = 0
    for dirpath, dirnames, filenames in os.walk(root):
        # Never descend into symlinked directories: a link inside the
        # repo must not pack files outside it (unscripted catch,
        # Dec 17, 2026; proven by tests/test_autopsy.py).
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_DIRS and not (Path(dirpath) / d).is_symlink()
        )
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if name in SKIP_FILES or any(
                part in name.lower() for part in SECRET_NAME_PARTS
            ):
                skipped += 1
                continue
            if path.suffix.lower() not in TEXT_EXTS \
                    and name not in PACKABLE_NAMES \
                    and not name.endswith(".env.example"):
                skipped += 1
                continue
            # Symlink / containment / size checks BEFORE reading: the
            # old code read the whole file first, so a link to a file
            # outside the repo was packed and sent, and a huge file
            # was loaded into memory before the size cap applied.
            try:
                if path.is_symlink() or not path.resolve().is_relative_to(root):
                    skipped += 1
                    continue
                if path.stat().st_size > MAX_FILE_BYTES:
                    skipped += 1
                    continue
                data = path.read_bytes()
            except OSError:
                skipped += 1
                continue
            if looks_binary(data):
                skipped += 1
                continue
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                skipped += 1
                continue
            if is_probably_minified(path, text):
                skipped += 1
                continue
            collected.append((path.relative_to(root), text))
    return collected, skipped


def pack(root: Path):
    """Return (packed_text, stats_dict)."""
    files, skipped = collect_files(root)
    chunks = []
    total_bytes = 0
    for rel, text in files:
        lines = text.splitlines()
        total_bytes += len(text.encode("utf-8"))
        chunks.append(f"=== {rel.as_posix()}:{len(lines)} ===")
        for i, line in enumerate(lines, start=1):
            chunks.append(f"{i}: {line}")
        chunks.append("")  # blank separator
    packed = "\n".join(chunks)
    stats = {
        "files": len(files),
        "skipped": skipped,
        "bytes": total_bytes,
        "packed_chars": len(packed),
        # Rough heuristic only — real tokenizers differ by language.
        "approx_tokens": len(packed) // 4,
    }
    return packed, stats


def print_stats(stats, out_path):
    print(f"files packed : {stats['files']} (skipped {stats['skipped']})")
    print(f"source bytes : {stats['bytes']:,}")
    print(f"packed chars : {stats['packed_chars']:,}")
    print(f"approx tokens: {stats['approx_tokens']:,}  (estimate, chars/4)")
    if out_path:
        print(f"written to   : {out_path}")


AUDIT_PROMPT = """You are auditing an entire codebase provided below in one context.
Every file is headed by `=== path:line-count ===` and each line is prefixed
with its line number.

Find cross-file bugs: defects that only become visible when two or more
files are read together (for example, a value produced in one file being
misused in another, inconsistent units or defaults across modules, or a
check in one place that another place bypasses).

For each finding, give:
1. A one-sentence title.
2. The evidence chain as file:line references, in the order the data flows.
3. Why it is a bug, and a concrete scenario that triggers it.
4. Severity (high / medium / low) and your confidence.

Report at most 8 findings, the strongest first. Keep each finding
under 150 words. Only report findings you can support with file:line
evidence from the packed source. Do not invent files or lines. If you
find nothing solid, say so plainly.

--- PACKED SOURCE BEGINS ---
"""

# The Dec 13 demo proved this matters: max_tokens=10000 was consumed
# entirely by reasoning and returned empty content; 60000 succeeded.
# build_request previously sent no max_tokens and no findings cap,
# so the shipped command did not reproduce the demo (unscripted
# catch, Dec 17, 2026).
DEFAULT_MAX_TOKENS = 60000


def build_request(packed: str, model: str,
                  max_tokens: int = DEFAULT_MAX_TOKENS) -> dict:
    return {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "user", "content": AUDIT_PROMPT + packed},
        ],
    }


def cmd_pack(args) -> int:
    root = Path(args.repo).expanduser().resolve()
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 2
    packed, stats = pack(root)
    out = Path(args.out) if args.out else Path("packed.txt")
    out.write_text(packed, encoding="utf-8")
    print_stats(stats, out)
    return 0


def cmd_audit(args) -> int:
    root = Path(args.repo).expanduser().resolve()
    if not root.is_dir():
        print(f"error: not a directory: {root}", file=sys.stderr)
        return 2
    packed, stats = pack(root)
    if args.out:
        Path(args.out).write_text(packed, encoding="utf-8")
    print_stats(stats, args.out)

    payload = build_request(packed, args.model, args.max_tokens)
    body = json.dumps(payload).encode("utf-8")
    print(f"model        : {args.model}")
    print(f"request bytes: {len(body):,}")

    api_key = os.environ.get("SUBQ_API_KEY", "").strip()
    if not api_key:
        print("SUBQ_API_KEY not set — dry run, no request sent.")
        print("Set SUBQ_API_KEY to send this single audit request.")
        return 0

    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    print(f"POST {API_URL} ...")
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:2000]
        print(f"error: HTTP {e.code}: {detail}", file=sys.stderr)
        return 1
    except urllib.error.URLError as e:
        print(f"error: request failed: {e}", file=sys.stderr)
        return 1

    try:
        print(result["choices"][0]["message"]["content"])
    except (KeyError, IndexError, TypeError):
        print(json.dumps(result, indent=2)[:8000])
    usage = result.get("usage")
    if usage:
        print(f"\nusage: {json.dumps(usage)}", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="autopsy.py",
        description="Pack a whole repo and audit it in one Savant request.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_pack = sub.add_parser("pack", help="pack a repo into one text file")
    p_pack.add_argument("repo")
    p_pack.add_argument("--out", default=None, help="output path (default packed.txt)")
    p_pack.set_defaults(func=cmd_pack)

    p_audit = sub.add_parser("audit", help="pack, then audit via SubQ Savant")
    p_audit.add_argument("repo")
    p_audit.add_argument("--out", default=None, help="also write packed text here")
    p_audit.add_argument("--model", default=DEFAULT_MODEL)
    p_audit.add_argument("--max-tokens", type=int,
                         default=DEFAULT_MAX_TOKENS,
                         help="completion budget incl. reasoning "
                              "(default 60000; 10000 returned empty "
                              "in the Dec 13 demo)")
    p_audit.set_defaults(func=cmd_audit)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

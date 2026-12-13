#!/usr/bin/env python3
"""Block commits that would publish private terms or image metadata.

The terms never live in this repo. Each source file is named in the clone's
local git config (`git config --add siteguard.terms <path>`): a `.toml` file
contributes its string values and any key that isn't a plain snake_case name,
and any other file contributes one term per line (`#` starts a comment).

The guard fails closed: with no sources configured, or a source it can't read,
every commit blocks.

    site_guard.py staged          pre-commit: author, staged paths, text, and images
    site_guard.py message FILE    commit-msg: the commit message
"""

import re
import subprocess
import sys
import tomllib
from pathlib import Path

MIN_TERM = 4
MAX_TEXT_BYTES = 5_000_000
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".heic", ".heif"}
BLOCKED_SUFFIXES = {".tif", ".tiff", ".dng", ".raw", ".pdf", ".docx", ".xlsx", ".pptx"}
# Byte signatures of EXIF blocks (JPEG, HEIC, AVIF, PNG eXIf, WebP EXIF) and of GPS fields in XMP.
METADATA_MARKERS = (b"Exif\x00\x00", b"eXIf", b"GPSLatitude", b"GPSLongitude", b"GPSPosition")
PLAIN_KEY = re.compile(r"^[a-z_]+$")
# Marks copy that isn't final. A push deploys, so marked copy never gets committed.
STAND_IN = re.compile(r"STAND-IN")


def fail(lines):
    for line in lines:
        print(f"site-guard: {line}", file=sys.stderr)
    sys.exit(1)


def git(*args, binary=False):
    result = subprocess.run(["git", *args], capture_output=True)
    if result.returncode != 0:
        return None
    return result.stdout if binary else result.stdout.decode()


def toml_terms(node):
    terms = set()
    if isinstance(node, dict):
        for key, value in node.items():
            if not PLAIN_KEY.match(key):
                terms.add(key)
            terms |= toml_terms(value)
    elif isinstance(node, list):
        for item in node:
            terms |= toml_terms(item)
    elif isinstance(node, (str, int)) and not isinstance(node, bool):
        terms.add(str(node))
    return terms


def load_terms():
    configured = git("config", "--get-all", "siteguard.terms") or ""
    sources = [line.strip() for line in configured.splitlines() if line.strip()]
    if not sources:
        fail(["no term sources configured, so every commit is blocked.",
              "add each one with: git config --add siteguard.terms <path>"])
    terms = set()
    for source in sources:
        path = Path(source).expanduser()
        try:
            text = path.read_text(encoding="utf-8")
            if path.suffix == ".toml":
                terms |= toml_terms(tomllib.loads(text))
            else:
                terms |= {line.strip() for line in text.splitlines()
                          if line.strip() and not line.lstrip().startswith("#")}
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
            fail([f"can't read term source {path.name} ({error.__class__.__name__}), so the commit is blocked.",
                  "check that the file exists and can be read, then commit again."])
    terms = {term.strip() for term in terms if len(term.strip()) >= MIN_TERM}
    if not terms:
        fail(["the term sources hold no terms, so the commit is blocked."])
    return terms


def compile_terms(terms):
    patterns = []
    for term in sorted(terms, key=len, reverse=True):
        before = r"(?<![A-Za-z0-9])" if term[0].isalnum() else ""
        after = r"(?![A-Za-z0-9])" if term[-1].isalnum() else ""
        patterns.append(re.compile(before + re.escape(term) + after, re.IGNORECASE))
    return patterns


def mask(term):
    return term[:2] + "*" * (len(term) - 2)


def scan_text(label, text, patterns):
    hits = []
    for number, line in enumerate(text.splitlines(), start=1):
        for pattern in patterns:
            match = pattern.search(line)
            if match:
                hits.append(f"{label}:{number}: private term {mask(match.group(0))}")
    return hits


def check_staged(patterns):
    listing = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    if listing is None:
        fail(["git diff failed, so the commit is blocked."])
    problems = []
    for path in [p for p in listing.split("\0") if p]:
        problems += scan_text(f"{path} (file name)", path, patterns)
        suffix = Path(path).suffix.lower()
        if suffix in BLOCKED_SUFFIXES:
            problems.append(f"{path}: {suffix} files can carry hidden metadata; publish a PNG, JPEG, or text instead")
            continue
        blob = git("show", f":{path}", binary=True)
        if blob is None:
            problems.append(f"{path}: couldn't read the staged copy")
            continue
        if suffix in IMAGE_SUFFIXES:
            if any(marker in blob for marker in METADATA_MARKERS):
                problems.append(f"{path}: image metadata (EXIF or GPS); run npm run strip-image -- {path}")
            continue
        if b"\0" in blob[:8192] or len(blob) > MAX_TEXT_BYTES:
            continue
        text = blob.decode("utf-8", errors="replace")
        problems += scan_text(path, text, patterns)
        if path != "scripts/site_guard.py":
            problems += [f"{path}:{number}: stand-in copy; replace it with final text first"
                         for number, line in enumerate(text.splitlines(), start=1) if STAND_IN.search(line)]
    return problems


def check_identity(patterns):
    """The author and committer emails ship with every commit in a public repo."""
    problems = []
    for var in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
        ident = git("var", var)
        if ident is None:
            problems.append(f"couldn't read {var}")
            continue
        label = var.removeprefix("GIT_").removesuffix("_IDENT").lower()
        for hit in scan_text(f"commit {label}", ident, patterns):
            problems.append(hit + "; set this clone's user.email to your GitHub noreply address")
    return problems


def main(argv):
    if len(argv) < 2 or argv[1] not in {"staged", "message"}:
        fail(["usage: site_guard.py staged | message FILE"])
    patterns = compile_terms(load_terms())
    if argv[1] == "staged":
        problems = check_identity(patterns) + check_staged(patterns)
    else:
        if len(argv) < 3:
            fail(["usage: site_guard.py message FILE"])
        message = Path(argv[2]).read_text(encoding="utf-8", errors="replace")
        message = "\n".join(line for line in message.splitlines() if not line.startswith("#"))
        problems = scan_text("commit message", message, patterns)
    if problems:
        fail(problems + ["commit blocked. Check the off-limits list, fix the lines above, and commit again."])


if __name__ == "__main__":
    main(sys.argv)

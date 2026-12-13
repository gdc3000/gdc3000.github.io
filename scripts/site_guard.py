#!/usr/bin/env python3
"""Block commits that would publish private terms or image metadata.

The terms never live in this repo. Each source file is named in the clone's
local git config (`git config --add siteguard.terms <path>`):

- A `.toml` file contributes its string values and any key that isn't a plain
  snake_case name.
- A `.hashes` file holds salted SHA-256 fingerprints of terms, so answers to
  security questions are never stored in readable form.
- Any other file contributes one term per line (`#` starts a comment).

The guard fails closed: with no sources configured, or a source it can't read,
every commit blocks.

    site_guard.py staged          pre-commit: author, staged paths, text, and images
    site_guard.py message FILE    commit-msg: the commit message
    site_guard.py add             asks security questions and saves the answers'
                                  fingerprints to the `.hashes` source
"""

import datetime
import getpass
import hashlib
import os
import re
import secrets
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
WORD = re.compile(r"[^\W_]+")
MAX_HASHED_WORDS = 6
HASHES_HEADER = "# site-guard fingerprints. Add answers with: python3 -I scripts/site_guard.py add"


def fail(lines):
    for line in lines:
        print(f"site-guard: {line}", file=sys.stderr)
    sys.exit(1)


def git(*args, binary=False):
    result = subprocess.run(["git", *args], capture_output=True)
    if result.returncode != 0:
        return None
    return result.stdout if binary else result.stdout.decode()


def normalize(text):
    """Lowercase words with punctuation dropped: "St. Mary's" becomes "st mary s"."""
    return " ".join(WORD.findall(text.casefold()))


def fingerprint(salt, phrase):
    return hashlib.sha256(f"{salt}:{phrase}".encode()).hexdigest()


class HashedTerms:
    """Finds terms known only by fingerprint, by fingerprinting every run of up to six words."""

    def __init__(self, salt, hashes):
        self.salt = salt
        self.hashes = hashes

    def search(self, line):
        words = WORD.findall(line.casefold())
        for size in range(1, MAX_HASHED_WORDS + 1):
            for start in range(len(words) - size + 1):
                phrase = " ".join(words[start:start + size])
                if len(phrase) >= MIN_TERM and fingerprint(self.salt, phrase) in self.hashes:
                    return phrase
        return None


def read_hashes(path):
    salt, hashes = None, set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("salt "):
            salt = line.split(None, 1)[1]
        elif re.fullmatch(r"[0-9a-f]{64}", line):
            hashes.add(line)
        else:
            raise ValueError("unexpected line")
    if not salt:
        raise ValueError("no salt line")
    return salt, hashes


def write_hashes(path, salt, hashes):
    temp = path.with_name(path.name + ".tmp")
    temp.write_text("\n".join([HASHES_HEADER, f"salt {salt}", *sorted(hashes)]) + "\n", encoding="utf-8")
    os.replace(temp, path)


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


def term_sources():
    configured = git("config", "--get-all", "siteguard.terms") or ""
    return [Path(line.strip()).expanduser() for line in configured.splitlines() if line.strip()]


def load_matchers():
    sources = term_sources()
    if not sources:
        fail(["no term sources configured, so every commit is blocked.",
              "add each one with: git config --add siteguard.terms <path>"])
    terms, hashed = set(), []
    for path in sources:
        try:
            if path.suffix == ".hashes":
                hashed.append(HashedTerms(*read_hashes(path)))
                continue
            text = path.read_text(encoding="utf-8")
            if path.suffix == ".toml":
                terms |= toml_terms(tomllib.loads(text))
            else:
                terms |= {line.strip() for line in text.splitlines()
                          if line.strip() and not line.lstrip().startswith("#")}
        except (OSError, UnicodeDecodeError, ValueError, tomllib.TOMLDecodeError) as error:
            hint = ("create it with: python3 -I scripts/site_guard.py add" if path.suffix == ".hashes"
                    else "check that the file exists and can be read, then commit again.")
            fail([f"can't read term source {path.name} ({error.__class__.__name__}), so the commit is blocked.", hint])
    terms = {term.strip() for term in terms if len(term.strip()) >= MIN_TERM}
    if not terms and not any(h.hashes for h in hashed):
        fail(["the term sources hold no terms, so the commit is blocked."])
    return compile_terms(terms) + hashed


def compile_terms(terms):
    patterns = []
    for term in sorted(terms, key=len, reverse=True):
        before = r"(?<![A-Za-z0-9])" if term[0].isalnum() else ""
        after = r"(?![A-Za-z0-9])" if term[-1].isalnum() else ""
        patterns.append(re.compile(before + re.escape(term) + after, re.IGNORECASE))
    return patterns


def mask(term):
    return term[:2] + "*" * (len(term) - 2)


def scan_text(label, text, matchers):
    hits = []
    for number, line in enumerate(text.splitlines(), start=1):
        for matcher in matchers:
            found = matcher.search(line)
            if not found:
                continue
            if isinstance(matcher, HashedTerms):
                # Never echo any part of a fingerprinted term, not even masked.
                hits.append(f"{label}:{number}: a security-question answer")
            else:
                hits.append(f"{label}:{number}: private term {mask(found.group(0))}")
    return hits


def check_identity(matchers):
    """The author and committer emails ship with every commit in a public repo."""
    problems = []
    for var in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
        ident = git("var", var)
        if ident is None:
            problems.append(f"couldn't read {var}")
            continue
        label = var.removeprefix("GIT_").removesuffix("_IDENT").lower()
        for hit in scan_text(f"commit {label}", ident, matchers):
            problems.append(hit + "; set this clone's user.email to your GitHub noreply address")
    return problems


def check_staged(matchers):
    listing = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    if listing is None:
        fail(["git diff failed, so the commit is blocked."])
    problems = []
    for path in [p for p in listing.split("\0") if p]:
        problems += scan_text(f"{path} (file name)", path, matchers)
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
        problems += scan_text(path, text, matchers)
        if path != "scripts/site_guard.py":
            problems += [f"{path}:{number}: stand-in copy; replace it with final text first"
                         for number, line in enumerate(text.splitlines(), start=1) if STAND_IN.search(line)]
    return problems


# --- add: fingerprint security-question answers -------------------------------

QUESTIONS = (
    ("Mother's maiden name", None),
    ("Father's middle name", None),
    ("City you were born in", None),
    ("Street you grew up on, with its suffix (like Maple Street)", "street"),
    ("First pet's name", None),
    ("First car, make and model (like Honda Civic)", None),
    ("Elementary school", None),
    ("Middle school", None),
    ("High school", None),
    ("Childhood best friend's name", None),
    ("Favorite teacher's name", None),
    ("Your birthday as YYYY-MM-DD", "date"),
)
STREET_SUFFIXES = {"street": "st", "avenue": "ave", "road": "rd", "drive": "dr", "lane": "ln",
                   "court": "ct", "boulevard": "blvd", "place": "pl", "terrace": "ter", "circle": "cir"}


def ordinal(day):
    suffix = "th" if 10 <= day % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return f"{day}{suffix}"


def date_forms(answer):
    day = datetime.date.fromisoformat(answer.strip())
    month, short = day.strftime("%B"), day.strftime("%b")
    d, m, y = day.day, day.month, day.year
    forms = {f"{month} {d} {y}", f"{month} {d}", f"{month} {ordinal(d)}", f"{d} {month} {y}",
             f"{short} {d} {y}", f"{m}/{d}/{y}", f"{m:02}/{d:02}/{y}", f"{y}-{m:02}-{d:02}", f"{m}/{d}/{y % 100:02}"}
    if m == 9:
        forms.add(f"Sept {d} {y}")
    return forms


def street_forms(answer):
    words = normalize(answer).split()
    forms = {" ".join(words)}
    if len(words) > 1:
        last = words[-1]
        swap = STREET_SUFFIXES.get(last) or next((k for k, v in STREET_SUFFIXES.items() if v == last), None)
        if swap:
            forms.add(" ".join(words[:-1] + [swap]))
    return forms


def ask(prompt):
    while True:
        first = getpass.getpass(f"{prompt} (Enter to skip): ").strip()
        if not first:
            return None
        if getpass.getpass("  Type it again: ").strip() == first:
            return first
        print("  Those didn't match. Try again.")


def tracked_hits(matcher):
    """Tracked files at HEAD that already contain the answer."""
    listing = git("ls-files", "-z") or ""
    found = []
    for path in [p for p in listing.split("\0") if p]:
        blob = git("show", f"HEAD:{path}", binary=True)
        if blob is None or b"\0" in blob[:8192] or len(blob) > MAX_TEXT_BYTES:
            continue
        if any(matcher.search(line) for line in blob.decode("utf-8", errors="replace").splitlines()):
            found.append(path)
    return found


def add():
    if not sys.stdin.isatty():
        fail(["run add in an interactive terminal, so the answers stay off screen."])
    targets = [p for p in term_sources() if p.suffix == ".hashes"]
    if len(targets) != 1:
        fail(["name exactly one fingerprint file first:",
              "git config --add siteguard.terms <folder>/private-terms.hashes"])
    path = targets[0]
    salt, hashes = read_hashes(path) if path.exists() else (secrets.token_hex(16), set())
    print("For each question, type the answer that's true for you, or press Enter to skip.")
    print("Your typing stays hidden. Only fingerprints are saved, never the answers.\n")
    saved = 0
    prompts = list(QUESTIONS)
    while True:
        if prompts:
            prompt, kind = prompts.pop(0)
        else:
            prompt, kind = "Anything else to block", None
        answer = ask(prompt)
        if answer is None:
            if not prompts and prompt == "Anything else to block":
                break
            continue
        try:
            raw = date_forms(answer) if kind == "date" else street_forms(answer) if kind == "street" else {answer}
        except ValueError:
            print("  That isn't a YYYY-MM-DD date. Skipped.")
            continue
        forms = {normalize(form) for form in raw}
        forms = {form for form in forms if len(form) >= MIN_TERM}
        if not forms:
            print(f"  Under {MIN_TERM} letters is too short to match safely. Skipped.")
            continue
        new = {fingerprint(salt, form) for form in forms}
        already = tracked_hits(HashedTerms(salt, new))
        if already:
            print(f"  That's already on the site ({', '.join(already)}), so blocking it would block the site. Skipped.")
            continue
        hashes |= new
        write_hashes(path, salt, hashes)
        saved += 1
        print(f"  Saved ({len(new)} form{'s' if len(new) != 1 else ''}).")
    print(f"\nSaved {saved} answer{'s' if saved != 1 else ''}. The file holds {len(hashes)} fingerprints.")


def main(argv):
    if len(argv) < 2 or argv[1] not in {"staged", "message", "add"}:
        fail(["usage: site_guard.py staged | message FILE | add"])
    if argv[1] == "add":
        try:
            add()
        except (KeyboardInterrupt, EOFError):
            print("\nStopped. Answers saved before this point are kept.")
        return
    matchers = load_matchers()
    if argv[1] == "staged":
        problems = check_identity(matchers) + check_staged(matchers)
    else:
        if len(argv) < 3:
            fail(["usage: site_guard.py message FILE"])
        message = Path(argv[2]).read_text(encoding="utf-8", errors="replace")
        message = "\n".join(line for line in message.splitlines() if not line.startswith("#"))
        problems = scan_text("commit message", message, matchers)
    if problems:
        fail(problems + ["commit blocked. Check the off-limits list, fix the lines above, and commit again."])


if __name__ == "__main__":
    main(sys.argv)

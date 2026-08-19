#!/usr/bin/env python3
"""Refresh foreman's copied files from their private sources.

foreman is downstream only. Nothing here is edited in place: the skills live in
a private dotfiles repository, the retros live in the setpoint repository, and
this script copies them in one direction with three guarantees the plain copy
does not give you.

1. **Allowlist, never denylist.** The skills directory upstream holds ~36
   skills, most of them personal or client work. Only the names in
   ``SKILL_ALLOWLIST`` are ever considered. A skill added upstream does not
   appear here until someone edits this file, which is the point: a denylist
   fails open on every new file, an allowlist fails closed.

2. **Secret scan before write.** Every candidate file is read and scanned
   before anything is written. A hit aborts the whole sync with a non-zero
   exit and leaves the tree untouched. A scrub that runs after the write has
   already lost — the content is in the working tree, and one careless commit
   later it is in history forever.

3. **Provenance in MANIFEST.json.** Every copied file records its source path
   and the commit that last touched it upstream, so a reader can tell a copy
   from an original and drift is detectable rather than assumed.

The private half of the scan — the actual names of people, clients and
projects that must never appear — is deliberately NOT in this file. A denylist
of client names committed to a repository you intend to share is itself the
leak. It is read from ``scripts/denywords.local.txt`` (git-ignored) or from
the file named by ``$PRAXIS_DENYWORDS``. If that file is missing the sync
refuses to run rather than running with half a scanner.

Usage::

    python3 scripts/sync.py            # scan, then write
    python3 scripts/sync.py --check    # scan and report drift, write nothing
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable

HOME = Path.home()
REPO = Path(__file__).resolve().parent.parent

DOTFILES = HOME / "dotfiles"
SETPOINT = HOME / "workspace" / "setpoint"
SCRY = HOME / "workspace" / "context-stack" / "scry"

MANIFEST = REPO / "MANIFEST.json"
DENYWORDS_DEFAULT = REPO / "scripts" / "denywords.local.txt"


# ---------------------------------------------------------------------------
# The allowlist
# ---------------------------------------------------------------------------

# The only skills that ship. Orchestration doctrine and nothing else: how a
# fleet is launched, how a worker behaves inside a room, how a loop is
# authored, how a goal becomes a kickoff prompt, and the three review skills.
# Everything else upstream — client intake, personal automation, vendor
# integrations — is out by construction, not by exclusion.
SKILL_ALLOWLIST: tuple[str, ...] = (
    "fleet",
    "room-worker",
    "loop",
    "kickoff",
    "consensus",
    "jury",
    "super-jury",
)

# Files inside an allowlisted skill that are still withheld, with the reason.
# Keyed by path relative to the skills root. These are recorded in the
# manifest as withheld so a reader knows the copy is incomplete and why,
# rather than wondering whether a reference link is broken.
WITHHELD: dict[str, str] = {
    "loop/references/spec-reference.md": (
        "worked examples are real specs against a private client project and "
        "name its repository path and its tracker ids"
    ),
    "kickoff/references/how-i-prompt-fable.md": (
        "verbatim archive of a third party's article, and its source line "
        "carries the share key for that author's private document"
    ),
}

# Never copied from anywhere: tool state, caches, and the sync marker the
# upstream ai-sync.py uses to recognize the directories it owns.
EXCLUDE_NAMES: frozenset[str] = frozenset({
    ".ai-sync-managed", ".gitignore", ".DS_Store",
    "__pycache__", ".pytest_cache", ".git",
})


def _skip(path: Path) -> bool:
    return any(part in EXCLUDE_NAMES for part in path.parts)


# ---------------------------------------------------------------------------
# The secret scan
# ---------------------------------------------------------------------------

# Generic, publishable patterns. The private word list is loaded separately.
SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("provider api key", re.compile(r"\b(sk-[A-Za-z0-9_-]{16,}|sk_live_[A-Za-z0-9]{8,})")),
    ("github token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}")),
    ("aws access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("google api key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("bearer token", re.compile(r"\b[Bb]earer\s+[A-Za-z0-9._-]{20,}")),
    # A share link's query string is a credential in everything but name: it is
    # the only thing standing between a reader and someone else's private
    # document. Caught here because the first version of this scan missed one
    # sitting in a source-attribution line at the top of an archived article.
    ("url share key", re.compile(
        r"[?&](key|token|secret|access_token|share)=[A-Za-z0-9._-]{12,}")),
    ("assigned credential", re.compile(
        r"(?i)\b(api[_-]?key|secret|password|passwd|token|access[_-]?key)\b"
        r"\s*[:=]\s*['\"][^'\"\n]{8,}['\"]")),
    ("email address", re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
)

# Substrings that look like a credential but are not, in the exact form they
# appear in a source file. Kept narrow and literal: an over-broad allowance
# here is a hole in the only guard that stands between a private source and a
# shared repository.
SCAN_ALLOWANCES: tuple[str, ...] = (
    "SCRY_MEMORY_API_KEY=sk-…",
    "ANTHROPIC_API_KEY",
    "DEEPSEEK_API_KEY",
    "sk-...",
    "sk-…",
)


class SyncRefused(Exception):
    """Raised when the scan hits. Nothing has been written when it is raised."""


@dataclass(frozen=True)
class Hit:
    path: Path
    line_no: int
    pattern: str
    excerpt: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line_no}: {self.pattern} — {self.excerpt}"


def load_denywords(explicit: str | None) -> list[str]:
    """Load the private word list, or refuse.

    A scanner that cannot find half of itself must fail rather than pass. The
    failure mode this prevents is the quiet one: the file goes missing on a
    fresh machine, the sync runs clean, and the words it was meant to catch
    ship in the same run that reported success.
    """
    named = explicit or os.environ.get("PRAXIS_DENYWORDS")
    path = Path(named).expanduser() if named else DENYWORDS_DEFAULT
    if not path.exists():
        raise SyncRefused(
            f"denyword list not found at {path}.\n"
            "The private half of the secret scan (client, project and person "
            "names) is not committed to this repository — a denylist of client "
            "names is itself a disclosure. Create the file, one lowercase word "
            "or phrase per line, '#' for comments, or point $PRAXIS_DENYWORDS "
            "at it. The sync will not run without it."
        )
    words = []
    for raw in path.read_text().splitlines():
        word = raw.split("#", 1)[0].strip().lower()
        if word:
            words.append(word)
    if not words:
        raise SyncRefused(f"denyword list at {path} is empty; refusing to run a half scan")
    return words


def scan(path: Path, text: str, denywords: Iterable[str]) -> list[Hit]:
    hits: list[Hit] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        cleaned = line
        for allowed in SCAN_ALLOWANCES:
            cleaned = cleaned.replace(allowed, "")
        for name, pattern in SECRET_PATTERNS:
            match = pattern.search(cleaned)
            if match:
                hits.append(Hit(path, line_no, name, match.group(0)[:60]))
        lowered = cleaned.lower()
        for word in denywords:
            if word in lowered:
                hits.append(Hit(path, line_no, "private name", word))
    return hits


# ---------------------------------------------------------------------------
# The registry
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Source:
    """One (source, destination, selector) row.

    Adding a new copied corpus means appending a row here and nothing else —
    the scan, the provenance record and the write loop are all driven off this
    table, the same way ai-sync.py drives every engine off its `Tool` table.
    """

    name: str
    root: Path
    dest: Path
    select: Callable[[Path], Iterable[Path]]
    note: str = ""
    withheld: dict[str, str] = field(default_factory=dict)


def _walk(subdirs: tuple[str, ...]) -> Callable[[Path], Iterable[Path]]:
    def selector(root: Path) -> Iterable[Path]:
        for name in subdirs:
            base = root / name
            if not base.exists():
                continue
            for path in sorted(base.rglob("*")):
                if path.is_file() and not _skip(path.relative_to(root)):
                    yield path
    return selector


def _glob(pattern: str) -> Callable[[Path], Iterable[Path]]:
    def selector(root: Path) -> Iterable[Path]:
        for path in sorted(root.glob(pattern)):
            if path.is_file() and not _skip(path.relative_to(root)):
                yield path
    return selector


def sources() -> list[Source]:
    return [
        Source(
            name="skills",
            root=DOTFILES / "ai" / "skills" / "shared",
            dest=REPO / "skills",
            select=_walk(SKILL_ALLOWLIST),
            note="allowlisted orchestration skills from the private dotfiles repo",
            withheld=WITHHELD,
        ),
        Source(
            name="retros",
            root=SETPOINT / "docs" / "retros",
            dest=REPO / "retros",
            select=_glob("*.md"),
            note="post-run retrospectives from the setpoint repo",
        ),
    ]


# ---------------------------------------------------------------------------
# Provenance
# ---------------------------------------------------------------------------

def _git(repo: Path, *args: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", str(repo), *args],
                             capture_output=True, text=True, check=False)
    except OSError:
        return None
    if out.returncode != 0:
        return None
    return out.stdout.strip() or None


def repo_root_of(path: Path) -> Path | None:
    top = _git(path if path.is_dir() else path.parent, "rev-parse", "--show-toplevel")
    return Path(top) if top else None


def source_commit(path: Path) -> str | None:
    """The commit that last touched this file, or None if git does not track it.

    None is a real answer and is recorded as such: an untracked source has no
    revision to drift from, and saying so is more useful than substituting the
    repository HEAD, which would claim a precision that does not exist.
    """
    root = repo_root_of(path)
    if root is None:
        return None
    return _git(root, "log", "-1", "--format=%H", "--", str(path))


def tilde(path: Path) -> str:
    try:
        return "~/" + str(path.relative_to(HOME))
    except ValueError:
        return str(path)


# ---------------------------------------------------------------------------
# The sync
# ---------------------------------------------------------------------------

@dataclass
class Candidate:
    source: Source
    src: Path
    rel: Path
    text: str


def collect(source: Source) -> tuple[list[Candidate], list[str]]:
    if not source.root.exists():
        raise SyncRefused(f"source root missing: {source.root}")
    candidates: list[Candidate] = []
    skipped: list[str] = []
    for src in source.select(source.root):
        rel = src.relative_to(source.root)
        if str(rel) in source.withheld:
            skipped.append(str(rel))
            continue
        try:
            text = src.read_text()
        except UnicodeDecodeError as exc:
            raise SyncRefused(
                f"{src} is not text; this script only copies reviewable text files"
            ) from exc
        candidates.append(Candidate(source, src, rel, text))
    return candidates, skipped


def sync(check_only: bool, denywords_path: str | None) -> int:
    denywords = load_denywords(denywords_path)

    all_candidates: list[Candidate] = []
    withheld_records: list[dict[str, str]] = []
    for source in sources():
        candidates, skipped = collect(source)
        all_candidates.extend(candidates)
        for rel in skipped:
            withheld_records.append({
                "source": f"{tilde(source.root)}/{rel}",
                "reason": source.withheld[rel],
            })

    # Scan everything before writing anything. This ordering is the whole
    # guarantee: a hit anywhere means no file anywhere is written.
    hits: list[Hit] = []
    for candidate in all_candidates:
        hits.extend(scan(candidate.src, candidate.text, denywords))
    if hits:
        print("SYNC REFUSED — the secret scan hit. Nothing was written.\n", file=sys.stderr)
        for hit in hits:
            print(f"  {hit}", file=sys.stderr)
        print(
            "\nEither the source needs fixing upstream, or the file belongs in "
            "WITHHELD with a reason.", file=sys.stderr)
        return 2

    changed: list[str] = []
    files: list[dict[str, str | None]] = []
    for candidate in all_candidates:
        dest = candidate.source.dest / candidate.rel
        current = dest.read_text() if dest.exists() else None
        if current != candidate.text:
            changed.append(str(dest.relative_to(REPO)))
        if not check_only:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(candidate.text)
        files.append({
            "path": str(dest.relative_to(REPO)),
            "source": f"{tilde(candidate.source.root)}/{candidate.rel}",
            "source_commit": source_commit(candidate.src),
            "corpus": candidate.source.name,
        })

    if not check_only:
        # Remove destination files this run did not produce, so a name dropped
        # from the allowlist actually disappears rather than lingering as an
        # unreferenced copy nobody notices.
        produced = {REPO / f["path"] for f in files}
        for source in sources():
            if not source.dest.exists():
                continue
            for existing in sorted(source.dest.rglob("*")):
                if existing.is_file() and existing not in produced \
                        and existing.name != "README.md":
                    existing.unlink()
                    changed.append(f"removed {existing.relative_to(REPO)}")
            for directory in sorted(source.dest.rglob("*"), reverse=True):
                if directory.is_dir() and not any(directory.iterdir()):
                    directory.rmdir()

        manifest = {
            "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "generator": "scripts/sync.py",
            "note": (
                "Per-file provenance for everything foreman copies. Files not "
                "listed here are written by hand in this repository."
            ),
            "engines": engine_pins(),
            "corpora": [
                {"name": s.name, "root": tilde(s.root), "note": s.note}
                for s in sources()
            ],
            "allowlist": list(SKILL_ALLOWLIST),
            "withheld": withheld_records,
            "files": files,
        }
        MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")

    verb = "would change" if check_only else "changed"
    if changed:
        print(f"{len(changed)} file(s) {verb}:")
        for name in changed:
            print(f"  {name}")
    else:
        print("in sync with sources")
    return 1 if (check_only and changed) else 0


LINT_SUFFIXES = frozenset({".md", ".py", ".yaml", ".yml", ".json", ".txt"})


def lint_repo(denywords_path: str | None) -> int:
    """Run the same scan over the hand-written files in this repository.

    The copies are scanned on their way in; the prose written here is not, and
    it quotes freely from private sources. A guarantee that covers only the
    generated half of a repository is not a guarantee.
    """
    denywords = load_denywords(denywords_path)
    hits: list[Hit] = []
    checked = 0
    for path in sorted(REPO.rglob("*")):
        rel = path.relative_to(REPO)
        if not path.is_file() or _skip(rel) or path.suffix not in LINT_SUFFIXES:
            continue
        if path == DENYWORDS_DEFAULT:
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue
        checked += 1
        hits.extend(scan(rel, text, denywords))
    if hits:
        print(f"LINT FAILED — {len(hits)} hit(s) in {checked} file(s):", file=sys.stderr)
        for hit in hits:
            print(f"  {hit}", file=sys.stderr)
        return 2
    print(f"lint clean: {checked} file(s)")
    return 0


def engine_pins() -> list[dict[str, str | None]]:
    """The two public engines and the commit each doc chapter was written against."""
    # The branch NAME is deliberately not recorded, only whether the pin sits
    # on the repo's default branch. A working branch is named after the work,
    # and the work is often named after a private project — the repo lint
    # caught exactly that on the first run of this function.
    def pin(name: str, url: str, local: Path) -> dict[str, str | None]:
        head = _git(local, "rev-parse", "HEAD")
        current = _git(local, "rev-parse", "--abbrev-ref", "HEAD")
        default = (_git(local, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
                   or "origin/main").split("/")[-1]
        return {"name": name, "repo": url, "local": tilde(local), "head": head,
                "on_default_branch": "yes" if current == default else "no",
                "default_branch": default}

    return [
        pin("setpoint", "github.com/jeffdhooton/setpoint", SETPOINT),
        pin("scry", "github.com/jeffdhooton/scry", SCRY),
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="scan and report drift without writing")
    parser.add_argument("--lint", action="store_true",
                        help="run the secret scan over this repository's own "
                             "hand-written files and exit")
    parser.add_argument("--denywords", default=None,
                        help="path to the private word list "
                             "(default: scripts/denywords.local.txt)")
    args = parser.parse_args()
    try:
        if args.lint:
            return lint_repo(args.denywords)
        return sync(check_only=args.check, denywords_path=args.denywords)
    except SyncRefused as exc:
        print(f"SYNC REFUSED — {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

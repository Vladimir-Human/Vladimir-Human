#!/usr/bin/env python3
"""Rewrite the block between the RELEASES markers in README.md.

Reads the latest release of each flagship with `gh api` and prints one line per
repository. Run by .github/workflows/releases.yml; safe to run by hand.

START_MODULE_CONTRACT
  PURPOSE: keep the «Свежие релизы» block of the profile README equal to the
           latest GitHub release of every flagship repository.
  SCOPE:   README.md between <!--RELEASES:START--> and <!--RELEASES:END--> only.
  DEPENDS: gh CLI (GH_TOKEN in CI), Python 3.10+ standard library.
  LINKS:   M-RELEASES; R-RELEASES-FRESH, R-RELEASES-SAFE.
END_MODULE_CONTRACT

START_MODULE_MAP
  latest(repo)          -> release dict from `gh api`; LookupError on any failure
  line(repo, rel)       -> one Markdown line: repo, tag link, date in Russian;
                           ValueError on a missing/blank/line-breaking field or invalid/mismatched URL
  main(readme, fetch)   -> 0 when the block is current, 1 when README is left as is
                           (exactly one START line before one END marker; atomic replace preserving
                           surrounding bytes/EOL and rejecting concurrent edits)
END_MODULE_MAP
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from typing import Callable, Iterator
from urllib.parse import unquote, urlsplit

OWNER = "Vladimir-Human"
REPOS = ["ru-marketplace-mcp", "humanizer-ru", "spec-bank", "dot-harness"]
README = Path(__file__).resolve().parent.parent / "README.md"
START, END = "<!--RELEASES:START-->", "<!--RELEASES:END-->"
START_BYTES, END_BYTES = START.encode("ascii"), END.encode("ascii")
BLOCK = re.compile(
    rb"(^" + re.escape(START_BYTES) + rb"(\r?\n)).*?(^" + re.escape(END_BYTES) + rb")(?=\r?\n|$)",
    re.S | re.M,
)
FIELDS = ("tag_name", "html_url", "published_at")
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня",
          "июля", "августа", "сентября", "октября", "ноября", "декабря"]
GH_TIMEOUT_SEC = 60


# START_BLOCK_FETCH
def latest(repo: str) -> dict:
    """Latest release of OWNER/repo; LookupError if gh fails, times out or is missing."""
    try:
        proc = subprocess.run(
            ["gh", "api", f"repos/{OWNER}/{repo}/releases/latest"],
            capture_output=True, text=True, encoding="utf-8", timeout=GH_TIMEOUT_SEC,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise LookupError(f"{repo}: {exc}") from exc
    if proc.returncode != 0:
        raise LookupError(f"{repo}: gh exit {proc.returncode}: {proc.stderr.strip()[:200]}")
    return json.loads(proc.stdout)
# END_BLOCK_FETCH


# START_BLOCK_RENDER
def _has_line_break(value: str) -> bool:
    """True when value contains any Unicode line boundary (LF, CR, LS, PS, etc.)."""
    return value.splitlines() != [value]


def line(repo: str, rel: dict) -> str:
    """One block line; ValueError when a field is missing, blank, line-breaking or mismatched."""
    for key in FIELDS:
        value = rel.get(key) if isinstance(rel, dict) else None
        if not isinstance(value, str) or not value.strip() or _has_line_break(value):
            raise ValueError(f"{repo}: bad {key}: {value!r}")

    tag_name = rel["tag_name"]
    html_url = rel["html_url"]
    prefix = f"https://github.com/{OWNER}/{repo}/releases/tag/"
    path_prefix = f"/{OWNER}/{repo}/releases/tag/"
    parsed = urlsplit(html_url)
    if (
        not html_url.startswith(prefix)
        or any(ch.isspace() for ch in html_url)
        or parsed.scheme != "https"
        or parsed.netloc != "github.com"
        or parsed.query
        or parsed.fragment
        or not parsed.path.startswith(path_prefix)
    ):
        raise ValueError(f"{repo}: html_url is not a release of this repo: {html_url!r}")

    raw_tag = html_url[len(prefix):]
    if (
        not raw_tag
        or raw_tag != parsed.path[len(path_prefix):]
        or any(seg in ("", ".", "..") for seg in raw_tag.split("/"))
    ):
        raise ValueError(f"{repo}: html_url has invalid release tag path: {html_url!r}")

    decoded_tag = unquote(raw_tag, errors="strict")
    if decoded_tag != tag_name or any(seg in ("", ".", "..") for seg in decoded_tag.split("/")):
        raise ValueError(
            f"{repo}: html_url tag {decoded_tag!r} does not match tag_name {tag_name!r}"
        )

    day = datetime.fromisoformat(rel["published_at"].replace("Z", "+00:00"))
    when = f"{day.day} {MONTHS[day.month - 1]} {day.year}"
    return f"- **{repo}** [{tag_name}]({html_url}) · {when}"
# END_BLOCK_RENDER


# START_BLOCK_WRITE
def _read_snapshot(readme: Path) -> tuple[bytes, bytes, int]:
    """Read raw README bytes, SHA-256 digest and permission bits from one open fd."""
    with readme.open("rb") as handle:
        raw = handle.read()
        mode = stat.S_IMODE(os.fstat(handle.fileno()).st_mode)
    return raw, hashlib.sha256(raw).digest(), mode


def _snapshot_matches(readme: Path, orig_bytes: bytes, orig_digest: bytes) -> bool:
    """True only if readme on disk is still byte-for-byte identical to the snapshot."""
    current = readme.read_bytes()
    return hashlib.sha256(current).digest() == orig_digest and current == orig_bytes


@contextmanager
def _commit_lock(readme: Path) -> Iterator[None]:
    """Cross-platform advisory lock in OS temp dir keyed by target path."""
    resolved = os.path.normcase(os.path.realpath(readme))
    uid = os.getuid() if hasattr(os, "getuid") else 0
    key = hashlib.sha256(os.fsencode(resolved)).hexdigest()[:16]
    lock_path = Path(tempfile.gettempdir()) / f"update-releases-{uid}-{key}.lock"
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(lock_path, flags, 0o600)
    locked = False
    try:
        if os.name == "nt":
            import msvcrt

            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_EX)
        locked = True
        yield
    finally:
        if locked:
            try:
                if os.name == "nt":
                    import msvcrt

                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        os.close(fd)


def _commit_bytes(
    readme: Path,
    new_bytes: bytes,
    orig_bytes: bytes,
    orig_digest: bytes,
    orig_mode: int,
) -> bool:
    """Atomically replace readme if changed and snapshot still matches; True when written."""
    with _commit_lock(readme):
        if not _snapshot_matches(readme, orig_bytes, orig_digest):
            raise RuntimeError("README changed during fetch")
        if new_bytes == orig_bytes:
            return False

        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{readme.name}.",
            suffix=".tmp",
            dir=readme.parent,
        )
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "wb") as handle:
                fd = -1
                handle.write(new_bytes)
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(tmp_path, orig_mode)
            if not _snapshot_matches(readme, orig_bytes, orig_digest):
                raise RuntimeError("README changed during fetch")
            os.replace(tmp_path, readme)
        except BaseException:
            if fd != -1:
                try:
                    os.close(fd)
                except OSError:
                    pass
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                try:
                    os.chmod(tmp_path, 0o600)
                    tmp_path.unlink(missing_ok=True)
                except OSError:
                    pass
            raise
        return True


def main(readme: Path = README, fetch: Callable[[str], dict] = latest) -> int:
    """Replace the block only when every repository answered (R-RELEASES-SAFE)."""
    readme = Path(readme)
    try:
        orig_bytes, orig_digest, orig_mode = _read_snapshot(readme)
    except OSError as exc:
        print(f"[M-RELEASES][BLOCK_WRITE] fail: {exc}; README left as is", file=sys.stderr)
        return 1

    starts, ends = orig_bytes.count(START_BYTES), orig_bytes.count(END_BYTES)
    match = BLOCK.search(orig_bytes)
    if starts != 1 or ends != 1 or match is None:
        print(f"[M-RELEASES][BLOCK_WRITE] fail: expected one START line then one END marker, "
              f"found START x{starts}, END x{ends}; README left as is", file=sys.stderr)
        return 1

    try:
        lines = [line(repo, fetch(repo)) for repo in REPOS]
    except (LookupError, ValueError) as exc:  # KeyError is a LookupError, JSON errors are ValueError
        print(f"[M-RELEASES][BLOCK_FETCH] fail: {exc}; README left as is", file=sys.stderr)
        return 1

    eol = match.group(2).decode("ascii")
    try:
        body_bytes = (eol.join(lines) + eol).encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        print(f"[M-RELEASES][BLOCK_WRITE] fail: {exc}; README left as is", file=sys.stderr)
        return 1

    new_bytes = orig_bytes[:match.end(1)] + body_bytes + orig_bytes[match.start(3):]
    try:
        updated = _commit_bytes(readme, new_bytes, orig_bytes, orig_digest, orig_mode)
    except (OSError, RuntimeError) as exc:
        print(f"[M-RELEASES][BLOCK_WRITE] fail: {exc}; README left as is", file=sys.stderr)
        return 1

    state = "updated" if updated else "unchanged"
    msg = f"[M-RELEASES][BLOCK_WRITE] {state}: " + "; ".join(lines)
    try:
        enc = getattr(sys.stdout, "encoding", None) or "utf-8"
        safe_msg = msg.encode(enc, errors="replace").decode(enc, errors="replace")
        print(safe_msg)
    except OSError:
        pass
    return 0
# END_BLOCK_WRITE


if __name__ == "__main__":
    sys.exit(main())

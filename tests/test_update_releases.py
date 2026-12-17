"""Tests for scripts/update_releases.py, derived from R-RELEASES-FRESH and R-RELEASES-SAFE.

START_MODULE_CONTRACT
  PURPOSE: prove that the releases block shows each flagship's own latest release,
           and that any failure leaves README.md byte-for-byte as it was.
  SCOPE:   main() through its public parameters on a temporary README; the network is
           replaced either by a fake fetch or, for the gh boundary, by a fake subprocess.run.
  DEPENDS: unittest (standard library).
  LINKS:   V-M-RELEASES; R-RELEASES-FRESH, R-RELEASES-SAFE.
END_MODULE_CONTRACT
"""

from __future__ import annotations

import copy
import errno
import importlib.util
import json
import os
import stat
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "update_releases.py"
_spec = importlib.util.spec_from_file_location("update_releases", SCRIPT)
assert _spec is not None and _spec.loader is not None, SCRIPT
ur = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ur)

README_TEXT = (
    "# Профиль\n\n## Свежие релизы\n\n"
    "<!--RELEASES:START-->\n- old line\n<!--RELEASES:END-->\n\n"
    "## Связаться\n\nТекст после блока.\n"
)
BASE = "https://github.com/Vladimir-Human"
RELEASES = {
    "ru-marketplace-mcp": {
        "tag_name": "v2.11.1",
        "html_url": f"{BASE}/ru-marketplace-mcp/releases/tag/v2.11.1",
        "published_at": "2026-11-18T18:23:52Z",
    },
    "humanizer-ru": {
        "tag_name": "v4.0.0",
        "html_url": f"{BASE}/humanizer-ru/releases/tag/v4.0.0",
        "published_at": "2026-03-01T05:00:00Z",
    },
    "spec-bank": {
        "tag_name": "v0.2.0",
        "html_url": f"{BASE}/spec-bank/releases/tag/v0.2.0",
        "published_at": "2026-12-17T10:00:00Z",
    },
    "dot-harness": {
        "tag_name": "v0.1.0",
        "html_url": f"{BASE}/dot-harness/releases/tag/v0.1.0",
        "published_at": "2026-07-05T14:30:00Z",
    },
}
ROW_RMM = f"- **ru-marketplace-mcp** [v2.11.1]({BASE}/ru-marketplace-mcp/releases/tag/v2.11.1) · 18 ноября 2026\n"
ROW_HUM = f"- **humanizer-ru** [v4.0.0]({BASE}/humanizer-ru/releases/tag/v4.0.0) · 1 марта 2026\n"
ROW_SB = f"- **spec-bank** [v0.2.0]({BASE}/spec-bank/releases/tag/v0.2.0) · 17 декабря 2026\n"
ROW_DH = f"- **dot-harness** [v0.1.0]({BASE}/dot-harness/releases/tag/v0.1.0) · 5 июля 2026\n"
ALL_ROWS = ROW_RMM + ROW_HUM + ROW_SB + ROW_DH


def fetch_from(releases: dict, failing: str | None = None):
    def fetch(repo: str) -> dict:
        if repo == failing:
            raise LookupError(f"{repo}: gh exit 1: HTTP 502")
        return releases[repo]
    return fetch


def expected(rows: str) -> bytes:
    return README_TEXT.replace("- old line\n", rows).encode("utf-8")


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.dir = tempfile.TemporaryDirectory()
        self.readme = Path(self.dir.name) / "README.md"
        self.write(README_TEXT)

    def tearDown(self) -> None:
        self.dir.cleanup()

    def write(self, text: str) -> None:
        self.readme.write_bytes(text.encode("utf-8"))

    def assert_fails_untouched(self, fetch=None) -> None:
        before = self.readme.read_bytes()
        kwargs = {"readme": self.readme} if fetch is None else {"readme": self.readme, "fetch": fetch}
        self.assertEqual(ur.main(**kwargs), 1)
        self.assertEqual(self.readme.read_bytes(), before)
        self.assertEqual(list(Path(self.dir.name).iterdir()), [self.readme])


class FreshBlock(Base):
    # R-RELEASES-FRESH.every-flagship
    def test_each_row_carries_its_own_repo_tag_url_and_date(self) -> None:
        self.assertEqual(ur.main(readme=self.readme, fetch=fetch_from(RELEASES)), 0)
        self.assertEqual(self.readme.read_bytes(), expected(ALL_ROWS))

    # R-RELEASES-FRESH.every-flagship
    def test_a_new_release_of_one_repo_changes_only_its_row(self) -> None:
        ur.main(readme=self.readme, fetch=fetch_from(RELEASES))
        newer = copy.deepcopy(RELEASES)
        newer["humanizer-ru"].update(tag_name="v4.3.0", html_url=f"{BASE}/humanizer-ru/releases/tag/v4.3.0",
                                     published_at="2026-11-18T04:22:17Z")
        self.assertEqual(ur.main(readme=self.readme, fetch=fetch_from(newer)), 0)
        row = f"- **humanizer-ru** [v4.3.0]({BASE}/humanizer-ru/releases/tag/v4.3.0) · 18 ноября 2026\n"
        self.assertEqual(self.readme.read_bytes(), expected(ROW_RMM + row + ROW_SB + ROW_DH))

    # R-RELEASES-FRESH.every-flagship
    def test_percent_encoded_tag_url_matching_tag_name_succeeds(self) -> None:
        encoded = copy.deepcopy(RELEASES)
        encoded["spec-bank"].update(
            tag_name="v0.2.0+build.1",
            html_url=f"{BASE}/spec-bank/releases/tag/v0.2.0%2Bbuild.1",
        )
        self.assertEqual(ur.main(readme=self.readme, fetch=fetch_from(encoded)), 0)
        row_sb = (
            f"- **spec-bank** [v0.2.0+build.1]({BASE}/spec-bank/releases/tag/v0.2.0%2Bbuild.1)"
            " · 17 декабря 2026\n"
        )
        self.assertEqual(self.readme.read_bytes(), expected(ROW_RMM + ROW_HUM + row_sb + ROW_DH))

    # R-RELEASES-FRESH.every-flagship
    def test_crlf_readme_preserves_prefix_and_suffix_bytes_byte_for_byte(self) -> None:
        prefix = (
            "# Профиль\r\n\r\nВводный абзац.\r\n\r\n## Свежие релизы\r\n\r\n"
            "<!--RELEASES:START-->\r\n"
        ).encode("utf-8")
        suffix = (
            "<!--RELEASES:END-->\r\n\r\n## Связаться\r\n\r\nТекст после блока.\r\n"
        ).encode("utf-8")
        self.readme.write_bytes(prefix + b"- old line\r\n" + suffix)

        self.assertEqual(ur.main(readme=self.readme, fetch=fetch_from(RELEASES)), 0)
        actual = self.readme.read_bytes()
        expected_body = ALL_ROWS.replace("\n", "\r\n").encode("utf-8")
        self.assertEqual(actual, prefix + expected_body + suffix)
        self.assertTrue(actual.startswith(prefix))
        self.assertTrue(actual.endswith(suffix))
        self.assertEqual(list(Path(self.dir.name).iterdir()), [self.readme])

        # Second run with identical releases is a clean no-op preserving exact bytes.
        self.assertEqual(ur.main(readme=self.readme, fetch=fetch_from(RELEASES)), 0)
        self.assertEqual(self.readme.read_bytes(), prefix + expected_body + suffix)

    # R-RELEASES-FRESH.every-flagship
    def test_atomic_write_fsyncs_and_preserves_file_mode(self) -> None:
        if os.name != "nt":
            os.chmod(self.readme, 0o640)
        expected_mode = stat.S_IMODE(self.readme.stat().st_mode)
        with (
            mock.patch.object(ur.os, "fsync", wraps=ur.os.fsync) as fsync_spy,
            mock.patch.object(ur.os, "chmod", wraps=ur.os.chmod) as chmod_spy,
            mock.patch.object(ur.os, "replace", wraps=ur.os.replace) as replace_spy,
        ):
            self.assertEqual(ur.main(readme=self.readme, fetch=fetch_from(RELEASES)), 0)
        self.assertEqual(fsync_spy.call_count, 1)
        self.assertEqual(replace_spy.call_count, 1)
        self.assertTrue(any(c.args[1] == expected_mode for c in chmod_spy.call_args_list))
        self.assertEqual(stat.S_IMODE(self.readme.stat().st_mode), expected_mode)
        self.assertEqual(self.readme.read_bytes(), expected(ALL_ROWS))
        self.assertEqual(list(Path(self.dir.name).iterdir()), [self.readme])


class SafeBlock(Base):
    # R-RELEASES-SAFE.no-partial-block
    def test_one_failed_lookup_leaves_readme_untouched(self) -> None:
        for repo in ur.REPOS:
            with self.subTest(failing=repo):
                self.assert_fails_untouched(fetch_from(RELEASES, failing=repo))

    # R-RELEASES-SAFE.no-partial-block
    def test_each_bad_field_alone_leaves_readme_untouched(self) -> None:
        bad_values = {
            "missing": ...,
            "null": None,
            "blank": " ",
            "lf": "x\ny",
            "cr": "x\ry",
            "trailing cr": "x\r",
            "crlf": "x\r\ny",
            "line sep": "x\u2028y",
            "para sep": "x\u2029y",
        }
        for repo in ur.REPOS:
            for key in ur.FIELDS:
                for name, value in bad_values.items():
                    with self.subTest(repo=repo, field=key, value=name):
                        broken = copy.deepcopy(RELEASES)
                        if value is ...:
                            del broken[repo][key]
                        else:
                            broken[repo][key] = value
                        self.assert_fails_untouched(fetch_from(broken))
        for repo in ur.REPOS:
            tag = RELEASES[repo]["tag_name"]
            other_repo = next(r for r in ur.REPOS if r != repo)
            bad_urls = {
                "tag dir": f"{BASE}/{repo}/releases/tag/",
                "mismatched tag": f"{BASE}/{repo}/releases/tag/v9.9.9",
                "extra path": f"{BASE}/{repo}/releases/tag/{tag}/extra",
                "trailing slash": f"{BASE}/{repo}/releases/tag/{tag}/",
                "query": f"{BASE}/{repo}/releases/tag/{tag}?ref=main",
                "fragment": f"{BASE}/{repo}/releases/tag/{tag}#top",
                "bad percent utf8": f"{BASE}/{repo}/releases/tag/{tag}%FF",
                "other repo": f"{BASE}/{other_repo}/releases/tag/{tag}",
                "not a release": f"https://example.com/{tag}",
            }
            for name, url in bad_urls.items():
                with self.subTest(repo=repo, html_url=name):
                    broken = copy.deepcopy(RELEASES)
                    broken[repo]["html_url"] = url
                    self.assert_fails_untouched(fetch_from(broken))
            with self.subTest(repo=repo, tag_name="cr with matching percent-encoded url"):
                broken = copy.deepcopy(RELEASES)
                broken[repo]["tag_name"] = f"{tag}\rspoof"
                broken[repo]["html_url"] = f"{BASE}/{repo}/releases/tag/{tag}%0Dspoof"
                self.assert_fails_untouched(fetch_from(broken))
        with self.subTest(published_at="not a date"):
            broken = copy.deepcopy(RELEASES)
            broken["humanizer-ru"]["published_at"] = "yesterday"
            self.assert_fails_untouched(fetch_from(broken))

    # R-RELEASES-SAFE.no-partial-block
    def test_malformed_unicode_in_tag_fails_without_touching_readme(self) -> None:
        broken = copy.deepcopy(RELEASES)
        broken["spec-bank"]["tag_name"] = "v0.2.0\ud800"
        broken["spec-bank"]["html_url"] = f"{BASE}/spec-bank/releases/tag/v0.2.0\ud800"
        self.assert_fails_untouched(fetch_from(broken))

    # R-RELEASES-SAFE.no-partial-block
    def test_failed_write_leaves_original_bytes_untouched_and_cleans_temp(self) -> None:
        with self.subTest(failure="partial write ENOSPC"):
            real_fdopen = ur.os.fdopen

            def failing_fdopen(fd, *args, **kwargs):
                handle = real_fdopen(fd, *args, **kwargs)

                class PartialWriteHandle:
                    def __enter__(self_h):
                        return self_h

                    def __exit__(self_h, exc_type, exc, tb):
                        return handle.__exit__(exc_type, exc, tb)

                    def write(self_h, data):
                        handle.write(data[:12])
                        raise OSError(errno.ENOSPC, "No space left on device")

                    def flush(self_h):
                        return handle.flush()

                    def fileno(self_h):
                        return handle.fileno()

                return PartialWriteHandle()

            with mock.patch.object(ur.os, "fdopen", side_effect=failing_fdopen):
                self.assert_fails_untouched(fetch_from(RELEASES))

        with self.subTest(failure="fsync ENOSPC"):
            with mock.patch.object(
                ur.os, "fsync", side_effect=OSError(errno.ENOSPC, "No space left on device")
            ):
                self.assert_fails_untouched(fetch_from(RELEASES))

        with self.subTest(failure="replace ENOSPC"):
            with mock.patch.object(
                ur.os, "replace", side_effect=OSError(errno.ENOSPC, "No space left on device")
            ):
                self.assert_fails_untouched(fetch_from(RELEASES))

    # R-RELEASES-FRESH.every-flagship
    def test_concurrent_edit_during_fetch_fails_without_overwriting(self) -> None:
        with self.subTest(case="releases changed"):
            edited = README_TEXT.replace("# Профиль", "# Профиль (правка во время fetch)").encode("utf-8")

            def editing_fetch(repo: str) -> dict:
                if repo == "humanizer-ru":
                    self.readme.write_bytes(edited)
                return RELEASES[repo]

            self.assertEqual(ur.main(readme=self.readme, fetch=editing_fetch), 1)
            self.assertEqual(self.readme.read_bytes(), edited)
            self.assertEqual(list(Path(self.dir.name).iterdir()), [self.readme])

        with self.subTest(case="releases unchanged"):
            self.readme.write_bytes(expected(ALL_ROWS))
            edited = expected(ALL_ROWS).replace(b"# \xd0\x9f\xd1\x80\xd0\xbe\xd1\x84\xd0\xb8\xd0\xbb\xd1\x8c",
                                                b"# \xd0\x9f\xd1\x80\xd0\xbe\xd1\x84\xd0\xb8\xd0\xbb\xd1\x8c (no-op edit)")

            def editing_fetch(repo: str) -> dict:
                if repo == "spec-bank":
                    self.readme.write_bytes(edited)
                return RELEASES[repo]

            self.assertEqual(ur.main(readme=self.readme, fetch=editing_fetch), 1)
            self.assertEqual(self.readme.read_bytes(), edited)
            self.assertEqual(list(Path(self.dir.name).iterdir()), [self.readme])

    # R-RELEASES-FRESH.every-flagship
    def test_concurrent_edit_right_before_replace_fails_without_overwriting(self) -> None:
        edited = README_TEXT.replace("# Профиль", "# Профиль (правка перед replace)").encode("utf-8")
        real_fsync = ur.os.fsync

        def racing_fsync(fd: int) -> None:
            real_fsync(fd)
            self.readme.write_bytes(edited)

        with mock.patch.object(ur.os, "fsync", side_effect=racing_fsync):
            self.assertEqual(ur.main(readme=self.readme, fetch=fetch_from(RELEASES)), 1)
        self.assertEqual(self.readme.read_bytes(), edited)
        self.assertEqual(list(Path(self.dir.name).iterdir()), [self.readme])

    # R-RELEASES-FRESH.every-flagship
    def test_two_concurrent_updaters_serialize_and_reject_stale_winner(self) -> None:
        barrier = threading.Barrier(2)
        alt = copy.deepcopy(RELEASES)
        alt["humanizer-ru"].update(
            tag_name="v4.3.0",
            html_url=f"{BASE}/humanizer-ru/releases/tag/v4.3.0",
            published_at="2026-11-18T04:22:17Z",
        )
        alt_row = f"- **humanizer-ru** [v4.3.0]({BASE}/humanizer-ru/releases/tag/v4.3.0) · 18 ноября 2026\n"
        results: dict[str, int] = {}

        def synced_fetch(name: str, data: dict):
            def fetch(repo: str) -> dict:
                if repo == ur.REPOS[0]:
                    barrier.wait(timeout=5)
                return data[repo]
            return fetch

        def run_one(name: str, data: dict) -> None:
            results[name] = ur.main(readme=self.readme, fetch=synced_fetch(name, data))

        t1 = threading.Thread(target=run_one, args=("first", RELEASES))
        t2 = threading.Thread(target=run_one, args=("second", alt))
        t1.start()
        t2.start()
        t1.join(timeout=10)
        t2.join(timeout=10)
        self.assertFalse(t1.is_alive())
        self.assertFalse(t2.is_alive())
        self.assertEqual(sorted(results.values()), [0, 1])
        winner_bytes = expected(ALL_ROWS) if results["first"] == 0 else expected(ROW_RMM + alt_row + ROW_SB + ROW_DH)
        self.assertEqual(self.readme.read_bytes(), winner_bytes)
        self.assertEqual(list(Path(self.dir.name).iterdir()), [self.readme])

    # R-RELEASES-SAFE.one-block
    def test_anything_but_one_start_line_then_one_end_fails_without_writing(self) -> None:
        start, end = "<!--RELEASES:START-->", "<!--RELEASES:END-->"
        one = f"{start}\n- x\n{end}\n"
        cases = {
            "missing": "# Профиль без блока\n",
            "doubled": one + "\n" + one,
            "nested start": f"{start}\nтекст владельца\n{start}\n- x\n{end}\n",
            "extra end": one + f"\nтекст\n{end}\n",
            "reversed": f"{end}\n- x\n{start}\n",
            "start not on its own line": f"{start} - x\n{end}\n",
            "start prefixed inline lf": f"note {start}\n- x\n{end}\n",
            "start prefixed inline crlf": f"note {start}\r\n- x\r\n{end}\r\n",
            "end prefixed inline": f"{start}\n- x\nnote {end}\n",
        }
        for name, text in cases.items():
            with self.subTest(markers=name):
                self.write(text)
                self.assert_fails_untouched(fetch_from(RELEASES))

    # W12-S6-03: strict ASCII stdout must not fail after committing UTF-8 README
    def test_strict_ascii_stdout_still_returns_zero_after_commit(self) -> None:
        import io
        buf = io.BytesIO()
        ascii_out = io.TextIOWrapper(buf, encoding="ascii", errors="strict")
        with mock.patch.object(ur.sys, "stdout", ascii_out):
            rc = ur.main(readme=self.readme, fetch=fetch_from(RELEASES))
        ascii_out.flush()
        self.assertEqual(rc, 0)
        self.assertEqual(self.readme.read_bytes(), expected(ALL_ROWS))


class GhBoundary(Base):
    """The real latest() with only subprocess.run replaced."""

    def run_gh(self, side_effect) -> list:
        with mock.patch.object(ur.subprocess, "run", side_effect=side_effect) as run:
            self.result = ur.main(readme=self.readme)
        return run.call_args_list

    # R-RELEASES-FRESH.every-flagship
    def test_gh_answers_are_parsed_into_the_block(self) -> None:
        def answer(cmd, **kwargs):
            repo = cmd[2].split("/")[2]
            return subprocess.CompletedProcess(cmd, 0, json.dumps(RELEASES[repo]), "")
        calls = self.run_gh(answer)
        self.assertEqual(self.result, 0)
        self.assertEqual(self.readme.read_bytes(), expected(ALL_ROWS))
        self.assertEqual([c.args[0] for c in calls],
                         [["gh", "api", f"repos/Vladimir-Human/{r}/releases/latest"] for r in ur.REPOS])

    # R-RELEASES-SAFE.timeout
    def test_every_gh_call_has_a_60_second_limit_and_a_timeout_fails_safely(self) -> None:
        def hang(cmd, **kwargs):
            raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout", 0))
        calls = self.run_gh(hang)
        self.assertEqual(self.result, 1)
        self.assertEqual(self.readme.read_bytes(), README_TEXT.encode("utf-8"))
        self.assertTrue(calls)
        for call in calls:
            self.assertEqual(call.kwargs.get("timeout"), 60)

    # R-RELEASES-SAFE.no-partial-block
    def test_gh_error_or_bad_json_from_one_repo_fails_safely(self) -> None:
        for name, (code, out) in {"exit 1": (1, ""), "bad json": (0, "<html>502</html>")}.items():
            for bad_repo in ur.REPOS:
                with self.subTest(case=name, repo=bad_repo):
                    def answer(cmd, **kwargs):
                        repo = cmd[2].split("/")[2]
                        if repo == bad_repo:
                            return subprocess.CompletedProcess(cmd, code, out, "HTTP 502")
                        return subprocess.CompletedProcess(cmd, 0, json.dumps(RELEASES[repo]), "")
                    self.run_gh(answer)
                    self.assertEqual(self.result, 1)
                    self.assertEqual(self.readme.read_bytes(), README_TEXT.encode("utf-8"))


if __name__ == "__main__":
    unittest.main()

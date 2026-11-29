import bz2
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).with_name("check-86box-revision.py")
SPEC = importlib.util.spec_from_file_location("check_86box_revision", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
SHA = "b" * 40
ALT = "c" * 40
OVERLAY = "a" * 40
URL = b"https://github.com/86Box/86Box.git"


def checkout(revision=SHA, repo=URL, cached=False):
    lines = [b"   repository:                " + repo]
    if cached:
        lines.append(b"   updating from commit:      " + ALT.encode())
    label = b"   to commit:    " if cached else b"   at the commit:    "
    lines.append(label + revision.encode())
    return b"\n".join(lines) + b"\n"


class RevisionTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vdb = Path(tmp.name)
        self.log = self.vdb / "build.log"
        self.log.write_bytes(checkout())
        (self.vdb / "repository").write_text("goonbox-overlay\n")
        (self.vdb / "USE").write_text("openal qt6\n")
        self.env(f'declare -x EGIT_VERSION="{SHA}"\n')

    def env(self, text):
        (self.vdb / "environment.bz2").write_bytes(bz2.compress(text.encode()))

    def verify(self, audio="openal", sndio="-sndio"):
        return MODULE.verify(self.log, self.vdb, OVERLAY, audio, sndio)

    def test_fresh_checkout(self):
        self.assertEqual(self.verify(), {
            "package": "app-emulation/86Box-9999::goonbox-overlay",
            "overlay_commit": OVERLAY,
            "upstream_commit": SHA,
            "audio_use": ["openal", "-sndio"],
        })

    def test_cached_checkout_ignores_dependency(self):
        self.log.write_bytes(checkout(ALT, b"https://github.com/vendor/dependency.git") + checkout(cached=True))
        self.env(f"EGIT_VERSION='{SHA}'\n")
        self.assertEqual(self.verify()["upstream_commit"], SHA)

    def test_duplicate_or_other_repository_only_fails(self):
        for data in (checkout() * 2, checkout(SHA, b"https://github.com/fork/86Box.git")):
            with self.subTest(data=data):
                self.log.write_bytes(data)
                with self.assertRaisesRegex(ValueError, "exactly one 86Box"):
                    self.verify()

    def test_missing_duplicate_and_mismatch_environment_fail(self):
        for data, pattern in (
            ("OTHER=1\n", "exactly one EGIT_VERSION"),
            (f"EGIT_VERSION={SHA}\nEGIT_VERSION={SHA}\n", "exactly one EGIT_VERSION"),
            ("EGIT_VERSION=abcdef\n", "full commit SHA"),
            (f"EGIT_VERSION={ALT}\n", "does not match"),
        ):
            with self.subTest(data=data):
                self.env(data)
                with self.assertRaisesRegex(ValueError, pattern):
                    self.verify()

    def test_checks_effective_use_and_repo(self):
        with self.assertRaisesRegex(ValueError, "installed USE"):
            self.verify("-openal", "sndio")
        (self.vdb / "repository").write_text("gentoo\n")
        with self.assertRaisesRegex(ValueError, "goonbox-overlay"):
            self.verify()

    def test_cli_receipt_with_negative_flags(self):
        (self.vdb / "USE").write_text("qt6\n")
        output = subprocess.check_output(
            [sys.executable, str(SCRIPT), "--", str(self.log), str(self.vdb), OVERLAY, "-openal", "-sndio"]
        )
        self.assertEqual(json.loads(output)["audio_use"], ["-openal", "-sndio"])


if __name__ == "__main__":
    unittest.main()

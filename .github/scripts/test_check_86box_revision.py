import bz2
import importlib.util
from pathlib import Path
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
        (self.vdb / "CONTENTS").write_text("obj /usr/bin/86Box\n")
        (self.vdb / "repository").write_text("goonbox-overlay\n")
        (self.vdb / "USE").write_text("amd64 qt6\n")
        flags = set(MODULE.FEATURES) | {"roms", "vserver-netboot"}
        (self.vdb / "IUSE").write_text(" ".join(flags))
        self.env(f'declare -x EGIT_VERSION="{SHA}"\n')

    def env(self, text):
        (self.vdb / "environment.bz2").write_bytes(bz2.compress(text.encode()))

    def verify(self, upstream=SHA, flags="qt6"):
        return MODULE.verify(self.log, self.vdb, OVERLAY, upstream, flags)

    def test_fresh_checkout(self):
        self.assertEqual(self.verify(), {
            "package": "app-emulation/86Box-9999::goonbox-overlay",
            "overlay_commit": OVERLAY,
            "upstream_commit": SHA,
            "use": ["qt6"],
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
            self.verify(flags="qt6 vde")
        (self.vdb / "repository").write_text("gentoo\n")
        with self.assertRaisesRegex(ValueError, "goonbox-overlay"):
            self.verify()

    def test_snapshot_mismatch_even_if_log_matches_environment(self):
        with self.assertRaisesRegex(ValueError, "captured master"):
            self.verify(upstream=ALT)
        with self.assertRaisesRegex(ValueError, "full commit SHA"):
            self.verify(upstream="master")

    def test_empty_profile_and_unexpected_feature(self):
        (self.vdb / "USE").write_text("amd64")
        self.assertEqual(self.verify(flags="")["use"], [])
        (self.vdb / "USE").write_text("qt6 vde")
        with self.assertRaisesRegex(ValueError, "installed USE"):
            self.verify()

    def test_live_ebuild(self):
        # The CI-only git-r3 override must never mask an ebuild pin.
        ebuild = SCRIPT.parents[2] / "app-emulation/86Box/86Box-9999.ebuild"
        text = ebuild.read_text()
        self.assertIn('EGIT_BRANCH="master"', text)
        self.assertNotIn("EGIT_COMMIT", text)
        self.assertNotIn("EGIT_OVERRIDE", text)

    def test_private_library_install(self):
        (self.vdb / "CONTENTS").write_text("obj /usr/lib64/libchdr.so.0.3")
        with self.assertRaisesRegex(ValueError, "private libchdr"):
            self.verify()

    def test_unused_argument(self):
        self.log.write_bytes(checkout() + b"Manually-specified variables were not used by the project:")
        with self.assertRaisesRegex(ValueError, "unused CMake"):
            self.verify()


if __name__ == "__main__":
    unittest.main()

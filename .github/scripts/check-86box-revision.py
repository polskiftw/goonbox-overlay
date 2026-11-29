"""Record the exact 86Box source Portage installed and the audio USE settings."""

import argparse
import bz2
import json
from pathlib import Path
import re
import sys


CHECKOUT = re.compile(
    rb"^[ \t]+repository:[ \t]+https://github\.com/86Box/86Box\.git[ \t]*\n"
    rb"(?:[ \t]+updating from commit:[ \t]+[0-9a-f]{40}[ \t]*\n)?"
    rb"[ \t]+(?:at the commit|to commit):[ \t]+([0-9a-f]{40})[ \t]*$",
    re.MULTILINE,
)
ASSIGNMENT = re.compile(rb"^(?:declare (?:-[a-zA-Z]+|--) )?EGIT_VERSION=(.*)$", re.MULTILINE)


def verify(build_log: Path, vdb: Path, overlay_commit: str, audio: str, sndio: str) -> dict:
    if re.fullmatch(r"[0-9a-f]{40}", overlay_commit) is None:
        raise ValueError("overlay revision is not a full commit SHA")
    if audio not in {"openal", "-openal"} or sndio not in {"sndio", "-sndio"}:
        raise ValueError("invalid 86Box audio USE settings")
    if (vdb / "repository").read_text(encoding="ascii").strip() != "goonbox-overlay":
        raise ValueError("expected the installed 86Box package from goonbox-overlay")
    use = set((vdb / "USE").read_text(encoding="ascii").split())
    for flag, expected in (("openal", audio), ("sndio", sndio)):
        if (flag in use) != (flag == expected):
            raise ValueError(f"installed USE does not match {expected}")

    commits = CHECKOUT.findall(build_log.read_bytes())
    if len(commits) != 1:
        raise ValueError("expected exactly one 86Box checkout revision in the build log")

    # Read the saved ebuild environment as data. Do not source it.
    with bz2.open(vdb / "environment.bz2", "rb") as env:
        assignments = ASSIGNMENT.findall(env.read())
    if len(assignments) != 1:
        raise ValueError("expected exactly one EGIT_VERSION assignment in the installed package")
    match = re.fullmatch(rb"([\x22\x27]?)([0-9a-f]{40})\1", assignments[0])
    if match is None:
        raise ValueError("installed EGIT_VERSION is not a full commit SHA")
    if match[2] != commits[0]:
        raise ValueError("installed EGIT_VERSION does not match the 86Box checkout")

    return {
        "package": "app-emulation/86Box-9999::goonbox-overlay",
        "overlay_commit": overlay_commit,
        "upstream_commit": match[2].decode("ascii"),
        "audio_use": [audio, sndio],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_log", type=Path)
    parser.add_argument("vdb", type=Path)
    parser.add_argument("overlay_commit")
    parser.add_argument("audio")
    parser.add_argument("sndio")
    # Audio values may start with '-', so the caller uses '--' before args.
    args = parser.parse_args()
    try:
        receipt = verify(args.build_log, args.vdb, args.overlay_commit, args.audio, args.sndio)
    except (OSError, ValueError, EOFError) as exc:
        sys.exit(str(exc))
    print(json.dumps(receipt, sort_keys=True))

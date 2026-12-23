"""Record the exact 86Box source Portage installed and verify its build features."""

import argparse
import bz2
import json
import os
import subprocess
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


# Each entry checks the CMake option and/or its effect on real compiler commands.
# An empty second column means we check the compiled source selection below.
FEATURES = {
    "automation": ("AUTOMATION", "USE_AUTOMATION"),
    "disasm": ("DISASM", "USE_DISASM"),
    "discord": ("DISCORD", "DISCORD"),
    "experimental": ("DEV_BRANCH", "USE_G100"),
    "fluidsynth": ("FLUIDSYNTH", "USE_FLUIDSYNTH"),
    "gdbstub": ("GDBSTUB", "USE_GDBSTUB"),
    "jit": ("DYNAREC", "USE_DYNAREC"),
    "librashader": ("LIBRASHADER", "LIBRA_RUNTIME_VULKAN"),
    "modem-config": ("ENABLE_MODEM_ADVANCED_CONFIG", "ENABLE_MODEM_ADVANCED_CONFIG"),
    "munt": ("MUNT", "USE_MUNT"),
    "qt6": ("QT", "WAYLAND"),
    "rage128-maxx": ("RAGE128_MAXX", "USE_RAGE128_MAXX"),
    "rage128-vulkan": (None, "R128_GPU_HAVE_VULKAN"),
    "rendition": ("RDV2X_FOUNDATION", "RDV2X_RESEARCH_CARD"),
    "rtmidi": ("RTMIDI", "USE_RTMIDI"),
    "sdl-imgui": ("SDL_UI", "USE_SDL_IMGUI_UI"),
    "sdl-shaders": ("USE_SDL_SHADER", "USE_SDL_SHADER_PIPELINE"),
    "soundcanvas": ("SOUNDCANVAS", "USE_SOUNDCANVAS"),
    "threads": ("CPPTHREADS", None),
    "vde": (None, "HAS_VDE"),
    "vfio": ("VFIO", "USE_VFIO"),
    "vnc": ("VNC", "USE_VNC"),
}
for service in ("ftp", "ipx", "netbeui", "pptp", "smb", "wins"):
    option = "ENABLE_VSERVER_" + service.upper()
    FEATURES["vserver-" + service] = (option, option)


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected!r}, got {actual!r}")


def verify_features(work, flags):
    build = work / "86Box-9999_build"
    cache = dict(re.findall(r"^(\w+):\w+=(.*)$", (build / "CMakeCache.txt").read_text(), re.M))
    commands = json.loads((build / "compile_commands.json").read_text())
    sources = {Path(entry["file"]).name for entry in commands}
    defines = set(re.findall(r"(?:^|\s)-D(\w+)", " ".join(entry["command"] for entry in commands)))

    def option(name, enabled):
        value = cache.get(name, "").upper()
        if value not in ({"ON", "YES", "TRUE", "1"} if enabled else {"OFF", "NO", "FALSE", "0"}):
            raise ValueError(f"{name}: expected enabled={enabled}, got {value!r}")

    qt = "qt6" in flags
    for flag, (key, define) in FEATURES.items():
        enabled = flag in flags
        if key and not ((flag == "librashader" and not qt) or (flag.startswith("sdl-") and qt)
                        or (flag == "vfio" and "experimental" not in flags)):
            option(key, enabled)
        if define:
            check(f"-D{define}", define in defines, enabled)
    option("RDV2X_REGISTER_RESEARCH_CARDS", "rendition" in flags)
    for key in ("ENABLE_VSERVER_RARP", "ENABLE_VSERVER_BOOTP"):
        option(key, "vserver-netboot" in flags)
        check(key, key in defines, "vserver-netboot" in flags)
    for source, flag in {
        "thread.cpp": "threads", "thread_posix.c": "-threads", "qt_main.cpp": "qt6",
        "sdl_main.c": "-qt6", "qt_vmmanager_discord.cpp": "discord", "Zydis.c": "disasm",
        "vfio.c": "vfio", "net_vde.c": "vde", "sdl_shader.c": "sdl-shaders",
        "sdl_ui.cpp": "sdl-imgui", "386_dynarec_ops.c": "jit", "modem_softmodem.c": "experimental",
        "gdbstub.c": "gdbstub", "automation.c": "automation", "net_ftp.c": "vserver-ftp",
        "net_slirp_rarp.c": "vserver-netboot", "midi_soundcanvas.c": "soundcanvas",
    }.items():
        check(source, source in sources, (flag.lstrip("-") in flags) != flag.startswith("-"))
    for key in ("EVDEV_INPUT", "XKBCOMMON_X11"):
        check(key, key in defines, qt)
    option("SDL2", False)
    option("BUILD_SHARED_LIBS", False)
    option("FETCHCONTENT_FULLY_DISCONNECTED", True)
    if qt:
        option("USE_QT6", True)
    if "munt" in flags:
        option("MUNT_EXTERNAL", True)
    if "librashader" in flags:
        option("LIBRASHADER_STATIC", False)
    check("static shader runtime", "LIBRASHADER_STATIC" in defines, False)


def verify_install(work, flags):
    binary = Path("/usr/bin/86Box")
    for path in (binary, Path("/usr/share/applications/net.86box.86Box.desktop"),
                 Path("/usr/share/icons/hicolor/128x128/apps/net.86box.86Box.png"),
                 Path("/usr/share/metainfo/net.86box.86Box.metainfo.xml")):
        check(str(path), path.is_file(), True)
    dynamic = subprocess.check_output(["readelf", "-d", binary], text=True)
    needed = sorted(re.findall(r"NEEDED.*?\[(.*?)\]", dynamic))
    for lib, flag in {
        "libopenal": None, "libSDL3": None, "libarchive": None, "libzstd": None,
        "libslirp": None, "libserialport": None, "libsndfile": None,
        "libQt6Core": "qt6", "libmt32emu": "munt", "libfluidsynth": "fluidsynth",
        "librtmidi": "rtmidi", "libvncserver": "vnc", "libGLESv2": "sdl-shaders",
        "librashader": False, "libvdeplug": False, "libSDL2": False,
        "libFAudio": False, "libsndio": False,
    }.items():
        check(lib, any(name.startswith(lib + ".so") for name in needed), flag is None or flag in flags)
    helper = Path("/usr/libexec/86box/vfio-setup")
    policy = Path("/usr/share/polkit-1/actions/net.86box.86Box.vfio-setup.policy")
    check(str(helper), helper.exists(), "vfio" in flags)
    check(str(policy), policy.exists(), "vfio" in flags)
    if "vfio" in flags:
        check("executable helper", os.access(helper, os.X_OK), True)
        check("policy helper path", str(helper) in policy.read_text(), True)
    check("ROM package", Path("/var/db/pkg/app-emulation/86Box-roms-9999/CONTENTS").is_file(),
          "roms" in flags)
    if "librashader" in flags:
        # Use the emulator's own dlopen wrapper. Missing symbols fall back to no-ops.
        probe = work / "check-libra"
        subprocess.run(["c++", "-std=c++17", "-I", work / "86Box-9999/src/include",
                        "-x", "c++", "-", "-ldl", "-o", probe], input="""
            #define LIBRA_RUNTIME_VULKAN
            #include <librashader_ld.h>
            int main() {
                auto api = librashader_load_instance();
                return !api.instance_loaded || api.instance_api_version() < LIBRASHADER_CURRENT_VERSION
                    || api.vk_filter_chain_create == __librashader__noop_vk_filter_chain_create
                    || api.vk_filter_chain_frame == __librashader__noop_vk_filter_chain_frame;
            }
        """, text=True, check=True)
        subprocess.run([probe], check=True, timeout=30)
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", SDL_VIDEO_DRIVER="dummy", HOME=str(work))
    output = subprocess.check_output([binary, "--help"], env=env, text=True, stderr=subprocess.STDOUT, timeout=30)
    check("help", "Usage: 86box" in output, True)
    check("automation CLI", "--automation endpoint" in output, "automation" in flags)
    check("Qt settings CLI", "--settings" in output, "qt6" in flags)
    return needed


def verify(build_log: Path, vdb: Path, overlay_commit: str, upstream: str, expected_use: str) -> dict:
    for name, sha in (("overlay", overlay_commit), ("upstream", upstream)):
        if re.fullmatch(r"[0-9a-f]{40}", sha) is None:
            raise ValueError(f"{name} revision is not a full commit SHA")
    if (vdb / "repository").read_text(encoding="ascii").strip() != "goonbox-overlay":
        raise ValueError("expected the installed 86Box package from goonbox-overlay")
    use = set((vdb / "USE").read_text(encoding="ascii").split())
    declared = {flag.lstrip("+-") for flag in (vdb / "IUSE").read_text().split()}
    check("declared USE", sorted(declared), sorted(set(FEATURES) | {"vserver-netboot", "roms"}))
    check("installed USE", sorted(use & declared), sorted(expected_use.split()))

    if re.search(r"/usr/(?:include|lib\d*(?:/pkgconfig)?)/libchdr", (vdb / "CONTENTS").read_text()):
        raise ValueError("private libchdr leaked into the system install")

    log = build_log.read_bytes()
    if b"Manually-specified variables were not used" in log:
        raise ValueError("unused CMake arguments in 86Box build log")
    commits = CHECKOUT.findall(log)
    if len(commits) != 1:
        raise ValueError("expected exactly one 86Box checkout revision in the build log")
    check("captured master", commits[0].decode("ascii"), upstream)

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
        "use": sorted(use & declared),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_log", type=Path)
    parser.add_argument("vdb", type=Path)
    parser.add_argument("overlay_commit")
    parser.add_argument("upstream")
    parser.add_argument("expected_use")
    parser.add_argument("--work", type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = verify(args.build_log, args.vdb, args.overlay_commit, args.upstream, args.expected_use)
        verify_features(args.work, receipt["use"])
        receipt["needed"] = verify_install(args.work, receipt["use"])
    except (OSError, ValueError, EOFError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
    print(json.dumps(receipt, sort_keys=True, indent=2))

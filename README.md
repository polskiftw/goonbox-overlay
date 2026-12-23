# goonbox-overlay

[![pkgcheck](https://github.com/polskiftw/goonbox-overlay/actions/workflows/pkgcheck.yml/badge.svg)](https://github.com/polskiftw/goonbox-overlay/actions/workflows/pkgcheck.yml)

A personal Gentoo Portage repository for source-built packages, local packaging fixes, and software that is not available in `::gentoo` in the form wanted on goonbox.

This is an unofficial overlay. Packages are maintained independently from the Gentoo project and their upstream projects.

## Add the repository

Create `/etc/portage/repos.conf/goonbox-overlay.conf` as root:

```ini
[goonbox-overlay]
location = /var/db/repos/goonbox-overlay
sync-type = git
sync-uri = https://github.com/polskiftw/goonbox-overlay.git
auto-sync = yes
```

Then sync normally:

```sh
emerge --sync
```

Packages from this repository will appear as `::goonbox-overlay`.

## Packages

| Package | Description |
| --- | --- |
| `games-action/ship-of-harkinian-9999` | Live native Linux build of Ship of Harkinian, tracking upstream `develop` |
| `app-emulation/86Box-9999` | Live 86Box emulator following upstream `master` |
| `app-emulation/86Box-roms-9999` | Upstream ROM collection, installed into 86Box's system ROM path |
| `media-libs/librashader-0.12.1-r1` | Source-built Vulkan shader runtime for 86Box |
| `media-gfx/rnote` | GTK4 handwritten notes and infinite-canvas drawing, built from source with offline Cargo dependencies |

## Rnote: source-built drawing and handwriting

The current overlay revision, `media-gfx/rnote-0.14.2-r2`, packages upstream
Rnote 0.14.2 and is adapted from Istitov's [::stuff overlay](https://github.com/istitov/stuff).
The RustSec Cargo.lock patch retains the `crossbeam-epoch` and `librsvg` fixes
and updates `url` to 2.5.9 without changing Rnote's application source.

All Cargo crates and the pinned Hayro Git sources are fetched through
Portage and verified against `Manifest` before the Meson/Cargo build.
Compilation uses Gentoo's vendored offline Cargo configuration (Rust >= 1.92).
GTK4 and libadwaita are runtime dependencies; a full GNOME desktop is not required.

To install on a stable amd64 system, accept the testing keyword, then sync and emerge:

```sh
mkdir -p /etc/portage/package.accept_keywords
echo 'media-gfx/rnote ~amd64' >> /etc/portage/package.accept_keywords/rnote
emerge --sync
emerge -1av media-gfx/rnote::goonbox-overlay
```

On a minimal profile, Portage may request additional USE flags for GTK and
its dependencies. Review the proposed changes for your desktop configuration
before accepting them, then rerun the install command.

## Ship of Harkinian (live)

The overlay provides `games-action/ship-of-harkinian-9999`, tracking Shipwright's `develop` branch. There is no versioned Ship of Harkinian ebuild in this repository.

Git submodules and CMake FetchContent dependencies are fetched during Portage's unpack phase at revisions selected by the checked-out source. Configure and build run with FetchContent disconnected, rather than downloading untracked dependencies during compilation.

Like other Gentoo live ebuilds, `9999` has no `KEYWORDS`. To opt in:

```sh
mkdir -p /etc/portage/package.accept_keywords /etc/portage/package.license
echo '=games-action/ship-of-harkinian-9999::goonbox-overlay **' >> /etc/portage/package.accept_keywords/ship-of-harkinian
echo 'games-action/ship-of-harkinian all-rights-reserved' >> /etc/portage/package.license/ship-of-harkinian
emerge -av =games-action/ship-of-harkinian-9999
```

The upstream source has no project-wide license, so the ebuild uses `all-rights-reserved` conservatively rather than guessing. The only optional USE flag is `tts` for eSpeak NG text-to-speech.

The package builds upstream's `NON_PORTABLE` configuration. Portage manages read-only application files under `/usr/libexec/ship-of-harkinian`; writable configuration, saves, mods, and ROM-derived archives remain in the user's application-data directory. No Ocarina of Time ROM or Nintendo-derived game assets are included in the repository.

`emerge --sync` updates the overlay but does not automatically rebuild a live package at newer upstream commits. Use `emerge -1av =games-action/ship-of-harkinian-9999` or `app-portage/smart-live-rebuild` to refresh installed Git-backed sources.

## 86Box live emulator and firmware

Both `9999` ebuilds use `git-r3` to follow `master` directly in
[86Box](https://github.com/86Box/86Box) and [86Box/roms](https://github.com/86Box/roms).
The emulator is patch-free. A live rebuild can pick up incompatible upstream changes.
Syncing the overlay alone leaves the installed binaries and firmware unchanged.

**Migrating from the pinned build**

Remove `openal`, `sndio` and their negative forms from 86Box entries in
`package.use`. OpenAL is always required. Remove any old `new-dynarec`
setting as well. Use `-jit` for the CPU interpreter. SDL users must disable
the default Qt-only features as shown below. Rendition Vérité cards and
the Rage 128 Vulkan rasterizer remain enabled by default, as in the
previous default Qt build. Enable `rage128-maxx` explicitly if you used
the dual-GPU MAXX with `experimental` before; it no longer follows that
flag automatically.

### Installation

The live ebuilds have no keywords. On stable amd64, put the applicable lines
in `/etc/portage/package.accept_keywords/86box`. The shader runtime needs
the testing keyword only when using `librashader`.

```text
=app-emulation/86Box-9999::goonbox-overlay **
=app-emulation/86Box-roms-9999::goonbox-overlay **
media-libs/librashader ~amd64
```

To install the separate firmware package, enable `roms` in
`/etc/portage/package.use/86box` and accept the license for this package
alone in `/etc/portage/package.license/86box` if appropriate for your use.

```text
app-emulation/86Box-roms all-rights-reserved
```

Example `package.use` entries follow. Choose one and adjust it for your system.

```text
# Qt with Portage-managed firmware
app-emulation/86Box roms

# SDL frontend with its optional status bar and shader pipeline
app-emulation/86Box -qt6 -disasm -librashader -discord -vnc sdl-imgui sdl-shaders

# Qt with the experimental hardware and privileged PCI helper
app-emulation/86Box experimental vfio

# Guest SMB service over IPX
app-emulation/86Box vserver-wins vserver-smb vserver-ipx
```

```sh
emerge --sync
emerge -av =app-emulation/86Box-9999
# Refresh the emulator and, if installed, the independent live ROM set
emerge -1av =app-emulation/86Box-9999 =app-emulation/86Box-roms-9999
```

`app-portage/smart-live-rebuild` can also check installed live packages.
For an exact revision, inspect the `git-r3` checkout line in the build log.

### USE flags

Defaults below are ebuild defaults before profile and user overrides. Check
effective settings with `emerge -pv =app-emulation/86Box-9999`.

| USE flag | Default | What it controls | Upstream CMake |
| --- | --- | --- | --- |
| `qt6` | On | Qt 6 UI and VM manager. Disable for the SDL 3 frontend. | `QT`, `USE_QT6` |
| `disasm` | On | Zydis disassembly in the Qt memory viewer. Requires `qt6`. | `DISASM` |
| `librashader` | On | Vulkan shader presets via the shared library. Requires `qt6`. | `LIBRASHADER`, `LIBRASHADER_STATIC=OFF` |
| `discord` | Off | Rich Presence in the VM manager. Requires `qt6`. | `DISCORD` |
| `vnc` | Off | Network-accessible VNC renderer. Requires `qt6`. | `VNC` |
| `sdl-imgui` | Off | ImGui status bar in SDL. Requires `-qt6`. | `SDL_UI` |
| `sdl-shaders` | Off | GLES 2 shader pipeline in SDL. Requires `-qt6`. | `USE_SDL_SHADER` |
| `jit` | On | Dynamic x86 CPU recompilation. | `DYNAREC` |
| `threads` | On | C++ threads. Disabling selects the native POSIX thread implementation. | `CPPTHREADS` |
| `rtmidi` | On | MIDI input and output through host ALSA or JACK ports. | `RTMIDI` |
| `fluidsynth` | On | SoundFont MIDI synthesis. | `FLUIDSYNTH` |
| `munt` | On | Roland MT-32 emulation using system MUNT. Requires suitable firmware. | `MUNT`, `MUNT_EXTERNAL=ON` |
| `soundcanvas` | On | Sound Canvas CLAP hosting and 88Emu support. Supply your own plugins. | `SOUNDCANVAS` |
| `roms` | Off | Pull in the separately licensed firmware collection. | Portage runtime dependency only |
| `experimental` | Off | Development hardware including Matrox G100, Super I/O detection and AC'97 softmodem code. | `DEV_BRANCH` |
| `vfio` | Off | PCI passthrough, privileged setup helper and polkit policy. Requires `experimental`. | `VFIO` |
| `rage128-maxx` | Off | Experimental ATI Rage Fury MAXX. | `RAGE128_MAXX` |
| `rage128-vulkan` | On | Optional Rage 128 Vulkan rasterizer in either frontend. Also enable it in the emulated card settings. | `R128_VULKAN_INCLUDE_DIR` header probe |
| `rendition` | On | Build and register experimental Rendition Vérité cards. | `RDV2X_FOUNDATION`, `RDV2X_REGISTER_RESEARCH_CARDS` |
| `automation` | Off | Allow a Unix or TCP control endpoint via `--automation`. | `AUTOMATION` |
| `gdbstub` | Off | Start a remote debugger when a machine starts. Requires `-jit`. | `GDBSTUB` |
| `modem-config` | Off | Advanced emulated modem settings. | `ENABLE_MODEM_ADVANCED_CONFIG` |
| `vde` | Off | Virtual Distributed Ethernet using the dynamically loaded VDE plug library. | `HAS_VDE`, `VDE_LIB` probes |
| `vserver-wins` | Off | Guest WINS name service. | `ENABLE_VSERVER_WINS` |
| `vserver-smb` | Off | Guest SMB file server. Requires `vserver-wins`. | `ENABLE_VSERVER_SMB` |
| `vserver-netbeui` | Off | NetBEUI access to SMB. Requires `vserver-smb`. | `ENABLE_VSERVER_NETBEUI` |
| `vserver-ipx` | Off | IPX access to SMB. Requires `vserver-smb`. | `ENABLE_VSERVER_IPX` |
| `vserver-pptp` | Off | Virtual server PPTP endpoint. Requires `vserver-smb`. | `ENABLE_VSERVER_PPTP` |
| `vserver-ftp` | Off | Read-only FTP service for guests. | `ENABLE_VSERVER_FTP` |
| `vserver-netboot` | Off | Legacy SLiRP guest boot support through RARP replies and BOOTP-compatible DHCP. | `ENABLE_VSERVER_RARP`, `ENABLE_VSERVER_BOOTP` |

**Access and safety**

The GDB stub binds all IPv4 interfaces, normally on port 12345, and starts
the guest stopped. Use it only on an isolated machine. Prefer a local Unix
socket for automation. Restrict access to VNC and legacy file and VPN
services. The VFIO helper can detach host PCI devices in the same IOMMU
group and raise memory-lock limits. Leave it disabled unless you intend
to pass hardware through.

The overlay keeps Discord opt-in for privacy and preserves upstream's enabled
Vérité research cards. The Rage 128 Vulkan rasterizer also stays on by default
(previous Qt builds detected its headers automatically). MAXX and privileged
VFIO are independent opt-ins instead of being enabled automatically with the
development hardware. Disabled VDE and Rage 128 GPU
probes use empty cached paths so installed headers cannot enable them.
Portage enforces the server prerequisites that upstream otherwise enables
implicitly. Building with `gdbstub` would silently disable the JIT upstream.

### Libraries and data

86Box requires a 64-bit little-endian target. Portage supplies OpenAL, SDL 3,
libarchive, zstd, zlib, iconv, libpng, FreeType, libsndfile, libserialport
and libslirp. SDL 3 handles joysticks in both frontends. The SDL frontend
needs an X11, Wayland or KMS video backend and uses libedit for its monitor.
SDL shaders also need SDL OpenGL support and GLES 2 from libglvnd.

Qt uses QtBase GUI, Widgets, Network, OpenGL and Vulkan, including private
GUI headers. The Vulkan headers and loader are required even with
`-librashader`. The Qt build uses libevdev, X11, Xi, XCB with XKB,
libxkbcommon with X11 support, Wayland and its scanner. Qt Linguist tools
compile the translations and QtBase translations are embedded at build
time. Select a Qt platform plugin that matches your desktop.

Portage manages optional MIDI libraries, VDE, LibVNCServer and the VFIO
helper dependencies. Upstream can also load `net-libs/libpcap` for packet
capture, `app-text/ghostscript-gpl` for PostScript output and, under Qt,
`games-util/gamemode` for GameMode integration. These are optional runtime
discoveries without upstream build switches. Daemon Tools MDS v2/MDX images
and Aaru images (including Aaru-backed writable optical media) additionally
need the dynamically loaded `mdsx.so` and `libaaruformat.so`, respectively.
These auxiliary libraries are not packaged by this overlay or the Gentoo tree
as of this review; the standard image formats remain available. Upstream's private libchdr
uses system zlib and zstd. The emulator installs no standalone libchdr files.

### Firmware ownership

The ROM package installs every non-hidden top-level firmware directory under
`/usr/share/86Box/roms`. Both frontends search this location with the default
XDG data paths. Rebuilding updates the Portage file list, including renames
and removals. The current emulator reads the four PC-9801VX chips from
`machines/pc9801vx`. Refresh the emulator alongside the ROMs if upgrading
from a build that used the old paths.

Keep personal firmware in `$XDG_DATA_HOME/86Box/roms` (normally
`~/.local/share/86Box/roms`) or pass a separate directory with `--rompath`.
The ebuild leaves personal files alone. Firmware belongs to its respective
owners. The package restricts mirroring and binary redistribution, and no
firmware is committed to this overlay.

## librashader (versioned)

`media-libs/librashader-0.12.1-r1` is a separate `~amd64` package. Portage
fetches and verifies the release tarball and every locked Cargo crate.
Cargo builds frozen against the local vendor directory. 86Box uses its
own C loader to open `librashader.so` and requires the Vulkan runtime.
No shader collection is included.

`vulkan` defaults on. `opengl` adds the OpenGL runtime. At least one runtime
must be enabled. `tools` builds the CLI with the selected runtimes,
`static-libs` installs the static archive, `lto` enables thin LTO, and
`debug` selects a debug build. These five flags default off. Remove obsolete
package-specific `X` and `wayland` settings. They never selected a Cargo
backend. Only the CLI's OpenGL test renderer needs X11.

## Repository policy

- Prefer source builds over repackaged binaries.
- Pin upstream source revisions used by versioned packages.
- Do not permit network access during configure, compile, or install phases.
- Keep writable user data out of Portage-managed system paths.
- Use existing Gentoo system libraries where practical.
- Use thin Manifests and inherit `::gentoo` as the repository master.
- New packages should pass `pkgcheck scan` before being considered ready.
- Nintendo ROMs, extracted copyrighted game assets, credentials, and other private data do not belong in this repository.

## Local development

A convenient workflow is to keep a writable clone in your home directory while Portage syncs its own copy:

```text
~/src/goonbox-overlay
        |
        | git push
        v
GitHub
        |
        | emerge --sync
        v
/var/db/repos/goonbox-overlay
        |
        v
Portage
```

Useful QA tools:

```sh
emerge -av app-portage/pkgdev
pkgcheck scan
pkgdev manifest
```

GitHub Actions runs `pkgcheck` on changes. **86Box** and **Ship of Harkinian**
have independent Portage dependency-plan and full Gentoo build workflows:
changing an 86Box ebuild does not start a Ship job, or vice versa. The Ship
workflows also react to changes in their shared workflow definitions. Rnote
has a separate **Rnote - Full Gentoo build** workflow for testing the packaged
release, including its offline Cargo dependencies.

Each full-build workflow can also be launched manually from GitHub Actions.
Full builds compile and install from source inside a fresh Gentoo container
and may consume significant runner time. The Ship dependency-plan workflow
dry-runs the patch that disables CMake network fetching. The 86Box dependency
plan additionally checks the `experimental vfio -disasm` USE configuration.

The [86Box source workflow](.github/workflows/build-86box.yml) captures
`master` once per run. Packaging changes and manual runs build five profiles
from that snapshot. They cover the Qt defaults, minimal SDL, a full Qt build
with experimental devices and no VFIO, SDL with ImGui, shaders and the GDB
stub, and Qt with experimental VFIO and both Qt-only default extras disabled.
A daily run at **04:23 UTC** tests the default profile against fresh upstream
sources, even if the overlay has not changed.

The maximum profile also builds librashader with both rendering runtimes,
its static archive and its CLI. The jobs can use signed Gentoo binaries for
dependencies. They compile
86Box from source with the container network disconnected, compare effective
flags, CMake results, compiler definitions and ELF dependencies, and check
desktop files, optional components and `--help`. Each successful job uploads
a JSON record of the overlay and upstream commits, USE and direct libraries.
The separate [ROM workflow](.github/workflows/build-86box-roms.yml) compares
the installed firmware with the fetched tree.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the package-maintenance checklist.

## Overlay licensing

Original packaging code, metadata, and patches in this overlay are offered under the **Apache License 2.0** where their contributors hold the applicable rights; see [LICENSE](LICENSE). Upstream projects, imported packaging, and other third-party material remain subject to their own terms. In particular, package `LICENSE` values inside ebuilds describe the **packaged software**, not this overlay, and must not be changed to Apache-2.0 merely because the overlay uses that license.

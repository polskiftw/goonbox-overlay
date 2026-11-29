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
| `media-libs/librashader-0.12.1` | Source-built Vulkan shader runtime for 86Box |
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

## 86Box: live emulator and ROM set

The overlay provides `app-emulation/86Box-9999`, adapted from Gentoo's
official 6.0 ebuild to track 86Box's `master` branch through `git-r3`.
It preserves upstream defaults for the retained Gentoo USE switches. The
upstream-removed `NEW_DYNAREC` build option is no longer exposed; remove
`new-dynarec` from any local `package.use` entry. The overlay also exposes:

- `roms` (off): install the separately managed firmware ROM collection.
- `librashader` (on): compile Qt Vulkan shader support and automatically
  install `media-libs/librashader[vulkan]`. Requires `qt6`.
- `sndio` (off): build the optional sndio backend and make it selectable in Preferences.
- `soundcanvas` (on): compile Sound Canvas CLAP host support.
- `disasm` (on): build the Zydis-backed Qt memory viewer disassembler; turn it off to omit that feature.
- `vfio` (off): permit experimental PCI device passthrough. Requires `experimental` and installs a privileged VFIO setup helper and polkit policy.

86Box now requires OpenAL in both builds. The `openal` USE flag keeps
OpenAL as the default output. With `-openal`, the build also enables FAudio
and keeps it as the default when no output backend is set. The `-openal`
build can still select OpenAL explicitly or use it for audio capture.
An explicit backend setting (including None) overrides the default
when that backend is available.
The `vde` USE flag now fully controls VDE detection, including on machines
where its headers happen to be installed.

The ROM package tracks `86Box/roms` `master`, fetches the original
collection directly during Portage's Git unpack phase, and installs it into
`/usr/share/86Box/roms`. Each rebuild replaces the Portage-managed ROM
files, including tracking additions, renames, and removals. ROM binaries
are **not** stored in this overlay.

Both packages are unkeyworded live ebuilds. To opt in, add to
`/etc/portage/package.accept_keywords/86box`:

```text
=app-emulation/86Box-9999::goonbox-overlay **
=app-emulation/86Box-roms-9999::goonbox-overlay **
media-libs/librashader ~amd64
```

To enable the experimental hardware and install ROMs automatically, add
to `/etc/portage/package.use/86box`:

```text
app-emulation/86Box experimental roms
```

The `experimental` flag alone no longer enables VFIO. If you intentionally
want PCI passthrough, additionally enable `vfio`:

```text
app-emulation/86Box experimental vfio
```

This installs a privileged device setup helper and a polkit authorization
policy; leave `vfio` off unless you use that functionality. For a smaller Qt
build, use `-disasm` to omit the bundled memory-viewer disassembler.

The ROMs have no single permissive redistribution license: upstream
notes that the files belong to their respective copyright holders.
Accept this license only for the ROM package, for local use, in
`/etc/portage/package.license/86box`:

```text
app-emulation/86Box-roms all-rights-reserved
```

Then install the emulator and its optional ROM dependency:

```sh
emerge --sync
emerge -av =app-emulation/86Box-9999
```

`emerge --sync` updates the **overlay**, not automatically the installed
source revisions from upstream. To explicitly refresh both live packages
and remove outdated Portage-owned ROMs:

```sh
emerge -1av =app-emulation/86Box-9999 =app-emulation/86Box-roms-9999
```

Alternatively, `app-portage/smart-live-rebuild` can detect which
installed Git-backed live packages have new upstream commits and rebuild
only those. It does not run automatically unless you schedule it.

Upstream development now defaults to SDL3, and the live ebuild follows
that upstream choice. The ebuild uses system `media-libs/libsdl3`, explicitly
disables SDL2, and does not need a separate backend USE flag. Gentoo's SDL3
3.2 series is stable on amd64; newer SDL3 releases may still be `~amd64`,
so only unmask them if you specifically need one. Current upstream CMake
installs desktop assets itself, unlike the released 6.0 tree. Changes to
upstream dependencies or build options may require future updates.

## librashader (versioned)

`media-libs/librashader-0.12.1` builds the upstream Rust C API from its
pinned release source and the crates in upstream's `Cargo.lock`. Portage
verifies every distfile's checksums and builds offline, with no dependence
on an unofficial prepacked Rust dependency archive.

Vulkan runtime support is on by default, matching 86Box's shader backend.
OpenGL is optional; `X`, `wayland`, `lto`, `tools`, and `static-libs`
are optional as well. The runtime installs `librashader.so`, which 86Box
loads dynamically when Vulkan shader presets are used. No shader collection
is bundled.

The versioned librashader ebuild is `~amd64`; on a stable system, accept
that keyword as shown in the 86Box section above. `USE=-librashader` on
86Box avoids this dependency entirely.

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

See [CONTRIBUTING.md](CONTRIBUTING.md) for the package-maintenance checklist.

## Overlay licensing

Original packaging code, metadata, and patches in this overlay are offered under the **Apache License 2.0** where their contributors hold the applicable rights; see [LICENSE](LICENSE). Upstream projects, imported packaging, and other third-party material remain subject to their own terms. In particular, package `LICENSE` values inside ebuilds describe the **packaged software**, not this overlay, and must not be changed to Apache-2.0 merely because the overlay uses that license.

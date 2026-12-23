# Contributing

This repository follows normal Gentoo ebuild conventions as closely as is practical for a personal overlay.

## Package checklist

Before pushing a new package or version:

1. Confirm the package is not already adequately provided by `::gentoo` or another intentionally-used repository.
2. Prefer a stable upstream release over a moving branch.
3. Pin all non-system source inputs.
4. Do not disable Portage's network sandbox to accommodate a build system.
5. Prefer system libraries when upstream supports them cleanly.
6. Keep generated user data outside Portage-managed paths.
7. Add or update `metadata.xml`.
8. Generate/update the Manifest when the package uses `SRC_URI`.
9. Run:
   ```sh
   pkgcheck scan
   ```
10. Test an actual merge on goonbox before treating a new package as proven.

## Ebuild style

- Use the newest EAPI that is appropriate and supported by required eclasses.
- New architecture support starts unstable (`~arch`) after a successful test on that architecture.
- VCS-fetched packages follow Gentoo's VCS keywording rules.
- Small packaging patches belong in `<category>/<package>/files/`.
- Do not include upstream copyrighted assets that are not redistributable.
- Document unusual choices in the ebuild rather than hiding them behind QA suppressions.

## Commit style

Prefer Gentoo-like subjects:

```text
games-action/ship-of-harkinian: add 9.2.3
metadata: add initial repository configuration
```

## Maintaining 86Box

Keep the two live ebuilds on upstream `master`. Review the top-level options,
the nested CMake files and their C/C++ consumers together. For example, Qt
and SDL share joystick support, while only the Qt VM manager uses Discord.
Update the README table, local USE descriptions and
[`check-86box-revision.py`](.github/scripts/check-86box-revision.py) when
changing a feature. Check both enable and disable paths with the providers
installed, especially for `find_path` and optional `find_package` calls.

The live workflow resolves `refs/heads/master` once and passes that SHA to
each job through `EGIT_OVERRIDE_COMMIT_86BOX_86BOX`, the repository-specific
`git-r3` override. The prefetch runs in the disposable container. It cleans
the unpacked tree, then the workflow disconnects Docker networking and
rebuilds with `EVCS_OFFLINE=1`. Set `keepwork` only for the final merge so
previous build artifacts cannot satisfy the checks. Never set the override
in the ebuild. Inspect the first failing build step and the snapshot job's
SHA when investigating a scheduled failure. Fix the packaging or report an
upstream regression and rerun the workflow against current master.

Run these checks before submitting packaging changes.

```sh
python3 -B .github/scripts/test_check_86box_revision.py
pkgcheck scan
git diff --check
```

A successful receipt requires the captured SHA, the checkout log and the
installed `EGIT_VERSION` to agree. It also requires the expected USE,
compiler inputs, libraries, desktop integration, helper policy and startup
checks for that profile. The shader probe loads the shared library using
86Box's header and checks its Vulkan entry points. Separately exercise real
shader rendering and hardware paths when changing those integrations.

On a librashader bump, compare the C header and ABI against 86Box, refresh
`CRATES` from the release lockfile and regenerate the Manifest. Verify
the unversioned loader name and a frozen build without network access.
Keep the system zlib and zstd paths for bundled libchdr. Verify that
`BUILD_SHARED_LIBS=OFF` still prevents the emulator from installing a
competing libchdr library, headers and pkg-config file.

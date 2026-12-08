# Copyright 2026 goonbox-overlay contributors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

EGIT_REPO_URI="https://github.com/86Box/roms.git"
EGIT_BRANCH="master"

inherit git-r3

DESCRIPTION="Firmware ROM collection for the 86Box PC emulator"
HOMEPAGE="https://github.com/86Box/roms"

# The collection contains firmware owned by multiple original vendors.
# It is fetched from upstream on the user's machine, never redistributed
# through the overlay or Gentoo binary package mirrors.
LICENSE="all-rights-reserved"
SLOT="0"
RESTRICT="bindist mirror"

src_install() {
	local romdir chip rom

	insinto /usr/share/86Box/roms
	# Install every current top-level ROM directory, including new ones
	# added upstream. Hidden Git metadata is deliberately not copied.
	for romdir in "${S}"/*; do
		[[ -d ${romdir} ]] || continue
		doins -r "${romdir}" || die "Failed to install ${romdir}"
	done

	# Keep the old PC-9801VX paths usable by installed emulator builds
	# from before upstream moved the four chip dumps into pc9801vx.
	for chip in 01 02 03 04; do
		rom="nec_d27c256d-15_cpu_extboard_yll${chip}.bin"
		[[ -f ${S}/machines/pc9801vx/${rom} ]] || continue
		[[ ! -e ${S}/machines/pc9801/${rom} && ! -L ${S}/machines/pc9801/${rom} ]] || continue
		dosym "../pc9801vx/${rom}" "/usr/share/86Box/roms/machines/pc9801/${rom}" ||
			die "Failed to preserve the old PC-9801VX path for ${rom}"
	done
}

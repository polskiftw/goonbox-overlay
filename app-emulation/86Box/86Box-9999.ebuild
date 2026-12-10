# Copyright 1999-2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

EGIT_REPO_URI="https://github.com/86Box/86Box.git"
EGIT_BRANCH="master"
# Keep the last validated audio backends while upstream #9615 is evaluated.
EGIT_COMMIT="943cf2256f45c104d93b23f9ac29af89f6c41dd5"

inherit cmake flag-o-matic git-r3 xdg-utils

DESCRIPTION="Emulator of x86-based machines based on PCem"
HOMEPAGE="https://github.com/86Box/86Box"

# BSD for bundled SAASound; MIT for the XTCE-Blue CPU cores.
LICENSE="BSD GPL-2+ MIT"
SLOT="0"
IUSE="+disasm discord experimental +fluidsynth +librashader +munt +openal +qt6 roms sndio +soundcanvas +threads vde vfio vnc"
REQUIRED_USE="librashader? ( qt6 ) vfio? ( experimental )"

DEPEND="
	dev-libs/libevdev
	dev-libs/libserialport
	media-libs/freetype:2=
	media-libs/libpng:=
	media-libs/libsdl3
	media-libs/libsndfile
	media-libs/openal
	media-libs/rtmidi
	net-libs/libslirp
	virtual/zlib:=
	fluidsynth? ( media-sound/fluidsynth:= )
	!openal? ( app-emulation/faudio )
	munt? ( media-libs/munt-mt32emu )
	sndio? ( media-sound/sndio:= )
	vde? ( net-misc/vde )
	qt6? (
		dev-util/vulkan-headers
		dev-libs/wayland
		dev-qt/qtbase:6=[gui,network,opengl,vulkan,widgets]
		x11-libs/libX11
		x11-libs/libXi
		x11-libs/libxkbcommon
	)
	vnc? ( net-libs/libvncserver )
"
RDEPEND="${DEPEND}
	librashader? ( media-libs/librashader[vulkan] )
	qt6? ( dev-qt/qttranslations:6 )
	roms? ( app-emulation/86Box-roms )
	vfio? ( sys-auth/polkit )
"
BDEPEND="
	virtual/pkgconfig
	qt6? (
		dev-qt/qttools:6[linguist,opengl]
		dev-qt/qttranslations:6
		kde-frameworks/extra-cmake-modules
	)
"

PATCHES=(
	"${FILESDIR}/${PN}-9999-prefer-faudio.patch"
	"${FILESDIR}/${PN}-9999-ad1816-stereo-stride.patch"
)

src_configure() {
	# LTO needs to be filtered
	# See https://bugs.gentoo.org/854507
	filter-lto
	append-flags -fno-strict-aliasing
	use openal || append-cflags -DGOONBOX_PREFER_FAUDIO

	local mycmakeargs=(
		-DCPPTHREADS="$(usex threads)"
		# Never allow CMake to fetch untracked dependencies outside src_unpack.
		-DFETCHCONTENT_FULLY_DISCONNECTED="ON"
		-DLIBRASHADER="$(usex librashader)"
		-DLIBRASHADER_STATIC="OFF"
		-DDEV_BRANCH="$(usex experimental)"
		-DDISCORD="$(usex discord)"
		-DDISASM="$(usex disasm)"
		-DDYNAREC="ON"
		-DFAUDIO="$(usex openal OFF ON)"
		-DFLUIDSYNTH="$(usex fluidsynth)"
		# find_path(HAS_VDE) must not auto-enable VDE with USE=-vde.
		# An empty defined cache PATH skips its search; the enabled path is
		# where net-misc/vde installs libvdeplug.h.
		-DHAS_VDE:PATH="$(usex vde "${EPREFIX}/usr/include" "")"
		-DMINITRACE="OFF"
		-DMUNT="$(usex munt)"
		-DMUNT_EXTERNAL="$(usex munt)"
		-DPREFER_STATIC="OFF"
		-DQT="$(usex qt6)"
		-DRELEASE="ON"
		-DRTMIDI="ON"
		-DSDL2="OFF"
		-DSNDIO="$(usex sndio)"
		-DSOUNDCANVAS="$(usex soundcanvas)"
		$(usex qt6 '-DUSE_QT6=ON' '')
		-DVFIO="$(usex vfio)"
		-DVNC="$(usex vnc)"
	)

	cmake_src_configure
}

src_install() {
	# Current upstream CMake already installs desktop integration and icons.
	# The 6.0 ebuild's manually installed 96/192/512px icons no longer exist.
	cmake_src_install

	# Retain the copyright and license notice for the bundled XTCE-Blue cores.
	if [[ -f src/cpu/xtce/LICENSE ]]; then
		newdoc src/cpu/xtce/LICENSE XTCE-Blue-LICENSE
	fi

	# SAASound is statically linked and requires its notice with binaries.
	if [[ -f src/sound/saasound/LICENCE ]]; then
		newdoc src/sound/saasound/LICENCE SAASound-LICENSE
	fi
}

pkg_postinst() {
	xdg_desktop_database_update
	xdg_icon_cache_update

	if use roms; then
		elog "System ROMs are installed by app-emulation/86Box-roms."
	else
		elog "In order to use 86Box, you will need some roms for various emulated systems."
		elog "Enable USE=roms to have Portage manage the upstream ROM collection."
		elog "See https://github.com/86Box/roms for more information."
	fi
}

pkg_postrm() {
	xdg_desktop_database_update
	xdg_icon_cache_update
}

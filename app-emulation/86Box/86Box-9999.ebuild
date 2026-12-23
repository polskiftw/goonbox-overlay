# Copyright 1999-2026 Gentoo Authors
# Distributed under the terms of the GNU General Public License v2

EAPI=8

EGIT_REPO_URI="https://github.com/86Box/86Box.git"
EGIT_BRANCH="master"

inherit cmake flag-o-matic git-r3 xdg

DESCRIPTION="Emulator of x86-based machines based on PCem"
HOMEPAGE="https://86box.net/ https://github.com/86Box/86Box"

LICENSE="BSD BSD-2 GPL-2+ LGPL-2.1 LGPL-3+ MIT public-domain"
SLOT="0"
IUSE="
	automation +disasm discord experimental +fluidsynth gdbstub +jit +librashader
	modem-config +munt +qt6 rage128-maxx +rage128-vulkan +rendition roms +rtmidi
	sdl-imgui sdl-shaders +soundcanvas +threads vde vfio vnc
	vserver-ftp vserver-ipx vserver-netbeui vserver-netboot vserver-pptp
	vserver-smb vserver-wins
"
REQUIRED_USE="
	!qt6? ( !disasm !discord !librashader !vnc )
	qt6? ( !sdl-imgui !sdl-shaders )
	gdbstub? ( !jit )
	vfio? ( experimental )
	vserver-smb? ( vserver-wins )
	vserver-ipx? ( vserver-smb )
	vserver-netbeui? ( vserver-smb )
	vserver-pptp? ( vserver-smb )
"

COMMON_DEPEND="
	app-arch/libarchive:=
	app-arch/zstd:=
	dev-libs/libserialport
	media-libs/freetype:2=
	media-libs/libpng:=
	media-libs/libsdl3
	media-libs/libsndfile
	media-libs/openal
	net-libs/libslirp
	virtual/libiconv
	virtual/zlib:=
	fluidsynth? ( media-sound/fluidsynth:= )
	munt? ( media-libs/munt-mt32emu )
	rtmidi? (
		media-libs/rtmidi:=
		|| ( media-libs/rtmidi[alsa] media-libs/rtmidi[jack] )
	)
	qt6? (
		dev-libs/libevdev
		dev-libs/wayland
		dev-qt/qtbase:6=[gui,network,opengl,vulkan,widgets]
		x11-libs/libX11
		x11-libs/libXi
		x11-libs/libxcb:=[xkb]
		x11-libs/libxkbcommon[X]
	)
	!qt6? ( || ( media-libs/libsdl3[X] media-libs/libsdl3[wayland] media-libs/libsdl3[kms] ) )
	sdl-shaders? ( media-libs/libglvnd media-libs/libsdl3[opengl] )
	vde? ( net-misc/vde )
	vnc? ( net-libs/libvncserver[threads] )
"
DEPEND="${COMMON_DEPEND}
	sys-kernel/linux-headers
	qt6? ( dev-util/vulkan-headers )
	rage128-vulkan? ( dev-util/vulkan-headers )
"
RDEPEND="${COMMON_DEPEND}
	!qt6? ( dev-libs/libedit )
	librashader? ( media-libs/librashader[vulkan] )
	qt6? ( media-libs/vulkan-loader )
	rage128-vulkan? ( media-libs/vulkan-loader )
	roms? ( app-emulation/86Box-roms )
	vfio? ( sys-apps/kmod sys-apps/util-linux sys-auth/polkit )
"
BDEPEND="
	virtual/pkgconfig
	qt6? (
		dev-qt/qttools:6[linguist,opengl]
		dev-qt/qttranslations:6
		dev-util/wayland-scanner
	)
"

src_configure() {
	# Gentoo bug 854507. Upstream CompilerFlags.cmake supplies -fno-strict-aliasing.
	filter-lto

	local mycmakeargs=(
		# cmake.eclass defaults to ON, which also installs a private copy of libchdr.
		-DBUILD_SHARED_LIBS=OFF
		-DFETCHCONTENT_FULLY_DISCONNECTED=ON
		-DRELEASE=ON
		-DSDL2=OFF
		-DQT=$(usex qt6)
		-DCPPTHREADS=$(usex threads)
		-DDYNAREC=$(usex jit)
		-DGDBSTUB=$(usex gdbstub)
		-DAUTOMATION=$(usex automation)
		-DDISASM=$(usex disasm)
		-DDISCORD=$(usex discord)
		-DFLUIDSYNTH=$(usex fluidsynth)
		-DMUNT=$(usex munt)
		-DRTMIDI=$(usex rtmidi)
		-DSOUNDCANVAS=$(usex soundcanvas)
		-DDEV_BRANCH=$(usex experimental)
		-DRAGE128_MAXX=$(usex rage128-maxx)
		-DRDV2X_FOUNDATION=$(usex rendition)
		-DRDV2X_REGISTER_RESEARCH_CARDS=$(usex rendition)
		-DVNC=$(usex vnc)
		-DENABLE_MODEM_ADVANCED_CONFIG=$(usex modem-config)
		-DENABLE_VSERVER_BOOTP=$(usex vserver-netboot)
		-DENABLE_VSERVER_RARP=$(usex vserver-netboot)
		-DENABLE_VSERVER_FTP=$(usex vserver-ftp)
		-DENABLE_VSERVER_IPX=$(usex vserver-ipx)
		-DENABLE_VSERVER_NETBEUI=$(usex vserver-netbeui)
		-DENABLE_VSERVER_PPTP=$(usex vserver-pptp)
		-DENABLE_VSERVER_SMB=$(usex vserver-smb)
		-DENABLE_VSERVER_WINS=$(usex vserver-wins)
	)
	# Defined empty paths suppress find_path, even with headers installed.
	use vde || mycmakeargs+=( -DHAS_VDE:PATH= )
	use rage128-vulkan || mycmakeargs+=( -DR128_VULKAN_INCLUDE_DIR:PATH= )
	use munt && mycmakeargs+=( -DMUNT_EXTERNAL=ON )
	use vnc && mycmakeargs+=( -DCMAKE_REQUIRE_FIND_PACKAGE_LibVNCServer=ON )
	# VFIO otherwise defaults to ON on the development branch.
	use experimental && mycmakeargs+=( -DVFIO=$(usex vfio) )
	if use qt6; then
		mycmakeargs+=( -DUSE_QT6=ON -DLIBRASHADER=$(usex librashader) )
		use librashader && mycmakeargs+=( -DLIBRASHADER_STATIC=OFF )
	else
		mycmakeargs+=( -DSDL_UI=$(usex sdl-imgui) -DUSE_SDL_SHADER=$(usex sdl-shaders) )
	fi

	cmake_src_configure
}

src_install() {
	cmake_src_install

	newdoc src/cpu/xtce/LICENSE XTCE-Blue-LICENSE
	newdoc src/sound/saasound/LICENCE SAASound-LICENSE
	newdoc src/sound/ayumi/LICENSE ayumi-LICENSE
	newdoc src/floppy/lzf/LICENSE lzf-LICENSE
	newdoc src/disk/minivhd/LICENSE MiniVHD-LICENSE
	newdoc src/osd/imgui/LICENSE.txt ImGui-LICENSE
	newdoc src/cdrom/libchdr/LICENSE.txt libchdr-LICENSE
	# ymfm keeps its BSD notice in the header rather than a separate license file.
	sed '/^#ifndef /,$d' src/sound/ymfm/ymfm.h > "${T}/YMFM-LICENSE" || die
	dodoc "${T}/YMFM-LICENSE"
	if use disasm; then
		newdoc src/qt/zydis/zydis/LICENSE Zydis-LICENSE
		newdoc src/qt/zydis/zycore/LICENSE Zycore-LICENSE
	fi
}

pkg_postinst() {
	xdg_pkg_postinst

	if ! use roms; then
		elog "86Box needs firmware. Enable USE=roms for Portage-managed ROMs"
		elog "or put your own firmware in ~/.local/share/86Box/roms."
	fi
}

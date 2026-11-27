SUMMARY = "Exercise runtime linking and plugin ABI selection"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"

SRC_URI = "file://Makefile file://main.c file://probe.c file://probe.h file://plugin.c"
S = "${WORKDIR}"
B = "${WORKDIR}/build"

do_compile[cleandirs] = "${B}"
do_compile() {
    oe_runmake -f "${S}/Makefile" SRC_DIR="${S}" PLUGIN_PATH="${libdir}/${BPN}/scale.so"
}

do_install() {
    install -d "${D}${bindir}" "${D}${libdir}/${BPN}/fixtures"
    install -m 0755 "${B}/qemu-check-probe" "${D}${bindir}/"
    install -m 0755 "${B}/libqemucheck.so.1" "${D}${libdir}/"
    install -m 0755 "${B}/scale.so" "${D}${libdir}/${BPN}/"
    install -m 0755 "${B}/wrong-abi.so" "${D}${libdir}/${BPN}/fixtures/"
}

PACKAGES =+ "${PN}-fixtures"
FILES:${PN}-fixtures = "${libdir}/${BPN}/fixtures/wrong-abi.so"
FILES:${PN} += "${libdir}/${BPN}/scale.so"

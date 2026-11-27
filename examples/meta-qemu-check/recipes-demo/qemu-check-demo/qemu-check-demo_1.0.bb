SUMMARY = "Write a configured indicator at boot"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/MIT;md5=0835ade698e0bcf8506ecda2f7b4f302"

SRC_URI = "file://qemu-check-demo file://qemu-check-demo.conf file://qemu-check-demo.service"

inherit systemd features_check
REQUIRED_DISTRO_FEATURES = "systemd"
SYSTEMD_SERVICE:${PN} = "qemu-check-demo.service"

do_install() {
    install -d ${D}${bindir} ${D}${sysconfdir} ${D}${systemd_system_unitdir}
    install -m 0755 ${WORKDIR}/qemu-check-demo ${D}${bindir}/qemu-check-demo
    install -m 0644 ${WORKDIR}/qemu-check-demo.conf ${D}${sysconfdir}/qemu-check-demo.conf
    sed -e 's|@BINDIR@|${bindir}|g' -e 's|@SYSCONFDIR@|${sysconfdir}|g' \
        ${WORKDIR}/qemu-check-demo.service > ${D}${systemd_system_unitdir}/qemu-check-demo.service
    chmod 0644 ${D}${systemd_system_unitdir}/qemu-check-demo.service
}

CONFFILES:${PN} = "${sysconfdir}/qemu-check-demo.conf"

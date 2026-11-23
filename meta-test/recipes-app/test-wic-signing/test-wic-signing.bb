# This software is a part of Isar.
# Copyright (C) 2026 Siemens AG
#
# SPDX-License-Identifier: MIT
#
# Test-only signer for exercising WIC's imaging-chroot command runner.
# This copies the input file, it does not create a cryptographic signature.

DPKG_ARCH = "any"
SRC_URI = "file://test-wic-signing"

MAINTAINER = "isar-users <isar-users@googlegroups.com>"

inherit dpkg-raw

do_install[cleandirs] = "${D}/usr/libexec/isar-test-wic-signing"
do_install() {
    install -m 0755 ${WORKDIR}/test-wic-signing ${D}/usr/libexec/isar-test-wic-signing
}

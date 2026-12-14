# This software is a part of Isar.
#
# SPDX-License-Identifier: MIT
#
# Debian archive signing keys, see https://ftp-master.debian.org/keys.html
#
# A stable release is signed by its own archive key and release key, its
# security archive by its own security archive key. Testing and unstable are
# signed by the newest archive key.

DEBIAN_KEYS_URI = "https://ftp-master.debian.org/keys"

DEBIAN_ARCHIVE_KEYS_BUSTER = " \
    ${DEBIAN_KEYS_URI}/archive-key-10.asc;sha256sum=9c854992fc6c423efe8622c3c326a66e73268995ecbe8f685129063206a18043;downloadfilename=debian-archive-buster-automatic.asc \
    ${DEBIAN_KEYS_URI}/archive-key-10-security.asc;sha256sum=4cf886d6df0fc1c185ce9fb085d1cd8d678bc460e6267d80a833d7ea507a0fbd;downloadfilename=debian-archive-buster-security-automatic.asc \
    ${DEBIAN_KEYS_URI}/release-10.asc;sha256sum=2bf349aa0f243a1d157c82377014fdd17ea05dbf22d3ea35aec3d0e6e6da9039;downloadfilename=debian-archive-buster-stable.gpg \
    "

DEBIAN_ARCHIVE_KEYS_BULLSEYE = " \
    ${DEBIAN_KEYS_URI}/archive-key-11.asc;sha256sum=0b7dc94b880f0b63e2093394b113cafd870badb86e020a35614f49b9d83beb1e;downloadfilename=debian-archive-bullseye-automatic.asc \
    ${DEBIAN_KEYS_URI}/archive-key-11-security.asc;sha256sum=716e79393c724d14ecba8be46e99ecbe1b689f67ceff3cb3cab28f6e69e8b8b8;downloadfilename=debian-archive-bullseye-security-automatic.asc \
    ${DEBIAN_KEYS_URI}/release-11.asc;sha256sum=fb260ce8521a2faa4937d98a29a5347807e10614b97d510fbabe5480c803bda9;downloadfilename=debian-archive-bullseye-stable.asc \
    "

DEBIAN_ARCHIVE_KEYS_BOOKWORM = " \
    ${DEBIAN_KEYS_URI}/archive-key-12.asc;sha256sum=c2a9a16fde95e037bafd0fa6b7e31f41b4ff1e85851de5558f19a2a2f0e955e2;downloadfilename=debian-archive-bookworm-automatic.asc \
    ${DEBIAN_KEYS_URI}/archive-key-12-security.asc;sha256sum=74f81645b4e3156d1e9a88c8dd9259271b89c7099d64af89a2a6996b592faa1f;downloadfilename=debian-archive-bookworm-security-automatic.asc \
    ${DEBIAN_KEYS_URI}/release-12.asc;sha256sum=521e9f6a9f9b92ee8d5ce74345e8cfd04028dae9db6f571259d584b293549824;downloadfilename=debian-archive-bookworm-stable.asc \
    "

DEBIAN_ARCHIVE_KEYS_TRIXIE = " \
    ${DEBIAN_KEYS_URI}/archive-key-13.asc;sha256sum=6f1d277429dd7ffedcc6f8688a7ad9a458859b1139ffa026d1eeaadcbffb0da7;downloadfilename=debian-archive-trixie-automatic.asc \
    ${DEBIAN_KEYS_URI}/archive-key-13-security.asc;sha256sum=844c07d242db37f283afab9d5531270a0550841e90f9f1a9c3bd599722b808b7;downloadfilename=debian-archive-trixie-security-automatic.asc \
    ${DEBIAN_KEYS_URI}/release-13.asc;sha256sum=4d097bb93f83d731f475c5b92a0c2fcf108cfce1d4932792fca72d00b48d198b;downloadfilename=debian-archive-trixie-stable.asc \
    "

DEBIAN_ARCHIVE_KEYS_FORKY = " \
    ${DEBIAN_KEYS_URI}/archive-key-13.asc;sha256sum=6f1d277429dd7ffedcc6f8688a7ad9a458859b1139ffa026d1eeaadcbffb0da7;downloadfilename=debian-archive-trixie-automatic.asc \
    ${DEBIAN_KEYS_URI}/archive-key-13-security.asc;sha256sum=844c07d242db37f283afab9d5531270a0550841e90f9f1a9c3bd599722b808b7;downloadfilename=debian-archive-trixie-security-automatic.asc \
    "

DEBIAN_ARCHIVE_KEYS_SID = " \
    ${DEBIAN_KEYS_URI}/archive-key-13.asc;sha256sum=6f1d277429dd7ffedcc6f8688a7ad9a458859b1139ffa026d1eeaadcbffb0da7;downloadfilename=debian-archive-trixie-automatic.asc \
    "

#!/usr/bin/env python3
#
# This software is a part of Isar.
# Copyright (C) 2022-2026 ilbers GmbH
# Copyright (C) 2022-2025 Siemens AG
#
# SPDX-License-Identifier: MIT

from avocado import skipUnless
from avocado.core import exceptions
from avocado.utils import path, process
from cibase import CIBaseTest
from utils import CIUtils

UMOCI_AVAILABLE = True
SKOPEO_AVAILABLE = True
try:
    path.find_command('umoci')
except path.CmdNotFoundError:
    UMOCI_AVAILABLE = False
try:
    path.find_command('skopeo')
except path.CmdNotFoundError:
    SKOPEO_AVAILABLE = False


class EnvTest(CIBaseTest):

    """
    Test environment

    :avocado: tags=env
    """

    def test_nop(self):
        self.log.info("test_nop finish")

    def test_bitbake(self):
        self.init()
        bitbake_ret = self.exec_cmd("-e", "bitbake")

        self.log.info("result on: bitbake -e")
        self.log.info(f"return code: {str(bitbake_ret[0])}")
        self.log.info(f"stdout: {str(bitbake_ret[1])}")
        self.log.info(f"stderr: {str(bitbake_ret[2])}")

        if(bitbake_ret[0] != 0):
            self.fail("bitbake -e: returned an error")

    def test_build(self):
        targets = [
            'mc:qemuamd64-trixie:prebuilt-deb',
        ]

        self.init()
        self.perform_build_test(targets)


class UnittestTest(CIBaseTest):
    """Run the Python unit tests.

    :avocado: tags=unittest,fast
    """

    def test_unittest(self):
        test = self.params.get('test', default='')
        if test:
            process.run(
                f'python3 -m unittest {test}',
                env={'PYTHONPATH': 'testsuite/unittests'},
            )
        else:
            process.run('python3 -m unittest discover -s testsuite/unittests')


class DevTest(CIBaseTest):

    """
    Developer's test

    :avocado: tags=dev,fast
    """

    def test_dev(self):
        targets = [
            'mc:qemuamd64-trixie:isar-image-ci',
            'mc:qemuarm-trixie:isar-image-base',
            'mc:qemuarm-trixie:isar-image-base:do_populate_sdk',
            'mc:qemuarm64-trixie:isar-image-base',
        ]

        self.init()
        self.perform_build_test(
            targets,
            image_install='example-raw',
            lines=['SDK_FORMATS = "tar.zst"'],
        )

    def test_dev_run_arm_trixie(self):
        self.init()
        self.vm_start('arm', 'trixie', skip_modulecheck=True)

    def test_dev_apps(self):
        targets = [
            'mc:qemuamd64-trixie:isar-image-ci',
            'mc:qemuarm64-trixie:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets)

    def test_dev_run_arm64_trixie(self):
        self.init()
        self.vm_start('arm64', 'trixie')

    def test_dev_rebuild(self):
        self.init()
        layerdir_core = CIUtils.getVars('LAYERDIR_core')

        dpkgbase_file = layerdir_core + '/classes-recipe/dpkg-base.bbclass'

        self.backupfile(dpkgbase_file)
        with open(dpkgbase_file, 'a') as file:
            file.write('do_fetch:append() {\n\n}')

        try:
            self.perform_build_test('mc:qemuamd64-trixie:isar-image-ci')
        finally:
            self.restorefile(dpkgbase_file)

    def test_dev_run_amd64_trixie(self):
        self.init()
        self.vm_start('amd64', 'trixie', image='isar-image-ci')


class LocaleTest(CIBaseTest):

    """
    Test locale generation

    :avocado: tags=locale,fast
    """

    def test_locale(self):
        """
        :avocado: tags=startvm
        """
        targets = [
            'mc:qemuamd64-trixie:isar-image-ci',
        ]

        self.init()
        self.perform_build_test(
            targets,
            image_install='',
            lines=[
                'IMAGE_PREINSTALL += "console-setup"',
                'LOCALE_GEN = "en_US.UTF-8 UTF-8\\nde_DE.UTF-8 UTF-8"',
                'LOCALE_DEFAULT = "de_DE.UTF-8"',
            ],
        )
        # de_DE.UTF-8 must be generated, while the non-UTF-8 en_US locale
        # (listed as the bare "en_US" by locale -a) must not be. Force LC_ALL=C
        # so locale(1) does not warn about the SSH-forwarded client locale.
        self.vm_start(
            'amd64',
            'trixie',
            image='isar-image-ci',
            cmd=(
                "export LC_ALL=C; "
                "locale -a | grep -qi 'de_DE' && "
                "! locale -a | grep -qx 'en_US'"
            ),
        )


class SystemdPresetTest(CIBaseTest):
    """
    Test that systemd presets are applied to the rootfs

    :avocado: tags=preset,fast
    """

    def test_systemd_preset(self):
        target = 'mc:qemuamd64-trixie:isar-image-base'

        self.init()
        self.perform_build_test(
            [target],
            image_install='',
            lines=['IMAGE_FSTYPES = "tar.zst"'])

        deploy_dir, image = CIUtils.getVars(
            'DEPLOY_DIR_IMAGE', 'IMAGE_FULLNAME', target=target
        )
        # enabled only by the upstream systemd preset, not by package scripts
        result = process.run(
            f'tar --zstd -tf {deploy_dir}/{image}.tar.zst '
            './etc/systemd/system/sysinit.target.wants/systemd-sysext.service',
            ignore_status=True,
        )
        self.assertEqual(
            result.exit_status, 0, "systemd presets were not applied"
        )


class CompatTest(CIBaseTest):
    """
    Test compilation of recipes for compat architecture.
    This also tests a custom sbuild chroot for compat.
    :avocado: tags=compat,fast
    """

    def test_compat_recipe(self):
        targets = [
            'mc:qemuamd64-bookworm:hello-isar-compat',
            'mc:qemuarm64-bookworm:hello-isar-compat',
            'mc:qemuamd64-trixie:hello-isar-compat',
            'mc:qemuarm64-trixie:hello-isar-compat',
        ]

        self.init()
        self.perform_build_test(targets, compat_arch=True)


class RepositoryTest(CIBaseTest):
    """
    Test repository functionality.
    :avocado: tags=repository,fast
    """

    def test_repository_nopriority(self):
        """Test that packages without a Priority field can be added to the repo."""
        targets = [
            'mc:qemuamd64-trixie:isar-image-ci',
        ]

        self.init()
        self.perform_build_test(targets,
                                image_install='test-nopriority',
                                bitbake_cmd='do_rootfs_install',
                                )

    def test_repository_shared_source(self):
        """
        Test that recipe variants sharing a source package and an
        architecture keep each other's binary packages in isar-apt.
        """
        targets = [
            'mc:qemuamd64-trixie:test-variants',
            'mc:qemuamd64-trixie:test-variants-kbuildtarget',
        ]

        self.init()
        self.delete_from_build_dir('tmp')
        self.perform_build_test(targets)

        distro = CIUtils.getVars('DISTRO', target=targets[0])
        packages = self.isar_apt_packages(distro)
        for package in ('test-variants', 'test-variants-extra'):
            self.assertIn(package, packages,
                          f"{package} is missing from isar-apt")


class SbuildFlavor(CIBaseTest):
    """
    Test package build with a custom sbuild chroot.
    :avocado: tags=sbuildflavor,fast
    """

    def test_sbuild_flavor(self):
        targets = [
            'mc:qemuamd64-trixie:hello-isar',
            'mc:qemuarm64-trixie:hello-isar',
        ]

        lines = [
            'SBUILD_FLAVOR:hello-isar = "db2m"',
            'SBUILD_FLAVOR:libhello = "db2m"'
        ]

        self.init()
        self.perform_build_test(targets, lines=lines)


class ReproTest(CIBaseTest):

    """
    Test cached base repository

    :avocado: tags=repro,full
    """

    def test_repro_signed(self):
        targets = [
            'mc:rpi-arm-v7-bookworm:isar-image-base',
            'mc:rpi-arm64-v8-bookworm:isar-image-base',
            'mc:qemuarm64-bookworm:isar-image-base',
        ]

        self.init()
        try:
            self.perform_repro_test(targets, signed=True)
        finally:
            self.move_in_build_dir('tmp', 'tmp_repro_signed')

    def test_repro_unsigned(self):
        targets = [
            'mc:qemuamd64-bookworm:isar-image-base',
            'mc:qemuarm-bookworm:isar-image-base',
        ]

        self.init()
        try:
            self.perform_repro_test(targets)
        finally:
            self.move_in_build_dir('tmp', 'tmp_repro_unsigned')


class CcacheTest(CIBaseTest):

    """
    Test rebuild speed improve with ccache

    :avocado: tags=ccache,full
    """

    def test_ccache_rebuild(self):
        targets = ['mc:qemuamd64-trixie:hello-isar']
        self.init()
        self.perform_ccache_test(targets)


class InstallerTest(CIBaseTest):

    """
    Installer test

    :avocado: tags=installer,full
    """

    def test_installer_build(self):
        self.init()
        self.perform_build_test("mc:isar-installer:isar-image-installer",
                                installer_image="isar-image-ci",
                                installer_machine="qemuamd64",
                                installer_distro="debian-bookworm",
                                installer_device="/dev/sda",
                                lines=[
                                    "BBMULTICONFIG:append = ' qemuamd64-bookworm'",
                                    "IMAGE_INSTALL:append = ' test-rootfs-add-files'",
                                ])

    def test_installer_run(self):
        self.init()
        self.vm_start('amd64', 'bookworm', image='isar-image-installer',
                      keep=True)

    def test_installer_root_partition(self):
        self.init()
        self.vm_start('amd64', 'bookworm', image='isar-image-installer',
            cmd='findmnt -n -o SOURCE / | grep -q sda2')


class CrossTest(CIBaseTest):

    """
    Start cross build for the defined set of configurations.
    As this is a fast test, ensure to not depend on custom kernels.

    :avocado: tags=cross,fast
    """

    def test_cross(self):
        targets = [
            'mc:qemuarm-buster:isar-image-ci',
            'mc:qemuarm-bullseye:isar-image-ci',
            'mc:qemuarm-bookworm:isar-image-ci',
            'mc:qemuamd64-trixie:isar-image-base',
            'mc:qemuarm64-trixie:isar-image-base',
            'mc:qemuarm64-focal:isar-image-base',
            'mc:nanopi-neo-efi-bookworm:isar-image-base',
            'mc:qemuamd64-resolute:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets)

    def test_run_arm_bullseye_base(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm', 'bullseye', image='isar-image-ci', keep=True)

    def test_run_arm_bullseye_example_module(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'arm',
            'bullseye',
            image='isar-image-ci',
            cmd='lsmod | grep example_module',
            keep=True,
        )

    def test_run_arm_bullseye_getty_target(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'arm',
            'bullseye',
            image='isar-image-ci',
            script='test_systemd_unit.sh getty.target 10',
        )

    def test_run_arm_buster_base(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm', 'buster', image='isar-image-ci', keep=True)

    def test_run_arm_buster_getty_target(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'arm',
            'buster',
            image='isar-image-ci',
            cmd='systemctl is-active getty.target',
            keep=True,
        )

    def test_run_arm_buster_example_module(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'arm',
            'buster',
            image='isar-image-ci',
            script='test_kernel_module.sh example_module',
        )

    def test_run_arm_bookworm_base(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm', 'bookworm', image='isar-image-ci', keep=True)

    def test_run_arm_bookworm_example_module(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'arm',
            'bookworm',
            image='isar-image-ci',
            cmd='lsmod | grep example_module',
            keep=True,
        )

    def test_run_arm_bookworm_getty_target(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'arm',
            'bookworm',
            image='isar-image-ci',
            script='test_systemd_unit.sh getty.target 10',
        )

    def test_run_amd64_trixie(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('amd64', 'trixie')

    def test_run_arm64_trixie(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm64', 'trixie')

    def test_run_arm64_focal(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm64', 'focal')

    def test_run_amd64_resolute(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('amd64', 'resolute')

    def test_cross_arm64_resolute(self):
        targets = [
            'mc:qemuarm64-resolute:isar-image-base',
        ]

        self.init()
        try:
            self.perform_build_test(targets)
        except exceptions.TestFail:
            self.cancel('KFAIL')

    # TODO: broken because of moving to UEFI
    def test_run_arm64_resolute(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        try:
            self.vm_start('arm64', 'resolute')
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_cross_debsrc(self):
        targets = [
            'mc:qemuarm64-bookworm:isar-image-ci',
        ]

        self.init()
        # only build a single custom package to speedup test
        self.perform_build_test(targets, debsrc_cache=True, image_install='cowsay')

    def test_cross_trixie(self):
        targets = [
            'mc:qemuamd64-trixie:isar-image-base',
            'mc:qemuarm64-trixie:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets)

    def test_cross_kselftest(self):
        targets = [
            'mc:qemuarm-buster:kselftest',
            'mc:qemuarm-bullseye:kselftest',
            'mc:de0-nano-soc-bullseye:kselftest',
            'mc:stm32mp15x-trixie:kselftest',
            'mc:qemuarm-bookworm:kselftest',
            'mc:qemuarm64-bookworm:kselftest',
            'mc:qemuarm64-focal:kselftest',
            'mc:nanopi-neo-efi-trixie:kselftest',
            'mc:phyboard-mira-trixie:kselftest',
        ]

        self.init()
        self.perform_build_test(targets)

    def test_cross_kselftest_forky(self):
        targets = [
            'mc:qemuarm64-forky:kselftest',
            'mc:qemuamd64-forky:kselftest',
        ]

        self.init()
        try:
            self.perform_build_test(targets)
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_cross_rpi(self):
        targets = [
            'mc:rpi-arm-v7-bullseye:isar-image-base',
            'mc:rpi-arm64-v8-efi-bookworm:isar-image-base',
            'mc:rpi-arm64-v8-efi-trixie:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets)

    def test_cross_dependencies(self):
        targets = [
            'mc:qemuarm64-trixie:isar-image-ci',
        ]

        lines = [f"IMAGER_BUILD_DEPS:append = ' test-all-depnocross-native'"]

        self.init()
        image_install = 'test-all-deponlycross test-all-any-doc'
        self.perform_build_test(targets, lines=lines,
                                image_install=image_install)

    def test_native_dependencies(self):
        targets = [
            'mc:qemuamd64-trixie:isar-image-ci',
        ]

        self.init()
        image_install = 'test-all-depnative'
        self.perform_build_test(
            targets,
            image_install=image_install,
            bitbake_extra_args=["-c", "rootfs_install"]
        )

    def test_package_with_epoch(self):
        self.init()
        self.perform_build_test(
            ['mc:qemuamd64-trixie:isar-image-base'],
            image_install='test-with-epoch',
            bitbake_extra_args=["-c", "rootfs_install"])

    def test_cross_riscv64(self):
        """
        :avocado: tags=riscv64
        """
        targets = [
            'mc:qemuriscv64-trixie:isar-image-ci',
            'mc:qemuriscv64-resolute:isar-image-ci',
        ]

        self.init()
        try:
            self.perform_build_test(targets)
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_run_riscv64_trixie(self):
        """
        :avocado: tags=startvm,riscv64
        """
        self.init()
        try:
            self.vm_start('riscv64', 'trixie', image='isar-image-ci')
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_run_riscv64_resolute(self):
        """
        :avocado: tags=startvm,riscv64
        """
        self.init()
        try:
            self.vm_start('riscv64', 'resolute', image='isar-image-ci')
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_cross_forky(self):
        targets = [
            'mc:qemuamd64-forky:isar-image-ci',
            'mc:qemuarm64-forky:isar-image-ci',
        ]

        self.init()
        try:
            self.perform_build_test(targets)
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_run_amd64_forky(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        try:
            self.vm_start('amd64', 'forky', image='isar-image-ci')
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_run_arm64_forky(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        try:
            self.vm_start('arm64', 'forky', image='isar-image-ci')
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_cross_mira_trixie(self):
        targets = [
            'mc:phyboard-mira-trixie:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets)

class PrebuiltTest(CIBaseTest):
    """
    Tests associated with prebuilt artifacts (containers, debs).
    :avocado: tags=prebuilt,full
    """

    def test_prebuilt_containers(self):
        targets = [
            'mc:qemuamd64-trixie:isar-image-ci',
            'mc:qemuarm64-trixie:isar-image-ci',
        ]

        self.init()
        self.perform_build_test(
            targets,
            image_install="prebuilt-docker-img prebuilt-podman-img",
            # for container execution in non-host namespace, we need nftables
            lines=['IMAGE_PREINSTALL += "nftables"']
        )

    def test_run_amd64_trixie_prebuilt_containers(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('amd64', 'trixie', image='isar-image-ci',
                      script='test_prebuilt_containers.sh')

    def test_run_arm64_trixie_prebuilt_containers(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm64', 'trixie', image='isar-image-ci',
                      script='test_prebuilt_containers.sh')


class KernelTests(CIBaseTest):
    """
    Tests associated with kernel builds and development.
    :avocado: tags=kernel,full
    """

    def test_kernel_cross(self):
        """Targets that build a custom kernel"""
        targets = [
            'mc:de0-nano-soc-bullseye:isar-image-base',
            'mc:de0-nano-soc-trixie:isar-image-base',
            'mc:stm32mp15x-trixie:isar-image-base',
            'mc:phyboard-mira-bookworm:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets, ccache=True)

    def test_per_kernel(self):
        """Test per-kernel recipe variants for external kernel modules."""

        targets = ['mc:qemuarm64-trixie:isar-image-ci']
        kernel_names = self.params.get('kernel_names', default='mainline-arm64')
        kernel_names = [k.strip() for k in kernel_names.split(',') if k.strip()]
        modules = [f"example-module-{k}" for k in kernel_names]
        modules.append('example-module-${KERNEL_NAME}')
        kernel_names = ' '.join(sorted(kernel_names))
        lines = [
            f"KERNEL_NAMES:append = ' {kernel_names}'",
        ]
        self.init()
        self.perform_build_test(targets, image_install=' '.join(modules), lines=lines)

    def test_libc_dev_deploy(self):
        """Test that the linux-libc-dev packages are deployed (parse only)."""
        def kernel_recipe(target):
            kernel_name = CIUtils.getVars('KERNEL_NAME', target=target)
            return f'linux-{kernel_name}'

        targets = [
            'mc:hikey-bookworm:isar-image-ci',
            'mc:hikey-trixie:isar-image-ci'
        ]
        lines = [
            "KERNEL_LIBC_DEV_DEPLOY = '1'",
        ]
        self.init()
        buildlist, _ = self.generate_dependency_graph(targets, lines=lines)

        bookworm_kernel = kernel_recipe('mc:hikey-bookworm:isar-image-ci')
        trixie_kernel = kernel_recipe('mc:hikey-trixie:isar-image-ci')

        with open(buildlist, 'r') as f:
            built = set(line.strip() for line in f if line.strip())

        # trixie produces arch=all linux-libc-dev packages, which are built by
        # the dedicated -libctarget variant.
        self.assertIn(
            f'mc:hikey-trixie:{trixie_kernel}-libctarget', built,
            f"trixie: {trixie_kernel}-libctarget "
            "(linux-libc-dev is not built)")

        # bookworm produces an arch-specific linux-libc-dev, built by the base
        # recipe itself; no -libctarget variant is needed.
        self.assertIn(
            f'mc:hikey-bookworm:{bookworm_kernel}', built,
            f"bookworm: {bookworm_kernel} (linux-libc-dev is not built)")
        self.assertNotIn(
            f'mc:hikey-bookworm:{bookworm_kernel}-libctarget', built,
            f"bookworm: unexpected {bookworm_kernel}-libctarget "
            "variant is built")

        # The unrelated cip kernel must not be pulled in as libc-dev provider.
        for target in built:
            self.assertNotIn(
                'linux-cip', target,
                f"unexpected linux-cip provider pulled in: {target}")


class InitRdBaseTest(CIBaseTest):
    """
    Helper class for InitRd build tests
    """

    DRACUT_CONF = [
        "IMAGE_PREINSTALL:append = ' dracut'",
        "IMAGE_INSTALL:remove = 'enable-fsck'",
    ]

    def init(self):
        super().init()
        self.deploy_dir = os.path.join(self.build_dir, 'tmp', 'deploy')

    def deploy_dir_image(self, machine):
        return os.path.join(self.deploy_dir, 'images', machine)

    def dracut_in_image(self, targets):
        machine = 'qemuamd64'
        distro = 'trixie'
        image = 'isar-image-ci'
        self.init()
        self.perform_build_test(
            targets,
            image_install='',
            lines=InitRdBaseTest.DRACUT_CONF)

        for target in targets:
            config = target.split(':')
            machine = config[1].split('-')[0]
            distro = config[1].split('-')[1]
            image = config[2]

            # systems booted via a dracut initrd have a dracut-shutdown service
            # check its presence
            self.vm_start(
                machine.removeprefix('qemu'), distro, image=image,
                cmd="systemctl is-active dracut-shutdown"
            )

    def build_image_with_dependent_initrd(self, image, initrd,
                                          distro="debian-trixie",
                                          machine="qemuamd64",
                                          lines='',
                                          bb_should_fail=False):
        mc = f'mc:{machine}-{distro.removeprefix("debian-")}'
        initrd_image = f'{initrd}-{distro}-{machine}-initrd.img'
        initrd_path = os.path.join(self.deploy_dir_image(machine), initrd_image)

        # cleansstate if the initrd image was already built/deployed to verify
        # that a new build does result in the image being deployed
        ret, _, err = self.exec_cmd(f'{mc}:{initrd}', 'bitbake -c cleansstate')
        if ret:
            self.fail(f"failed to clean {initrd}: {err}")

        # Make sure it is no longer deployed
        if os.path.exists(initrd_path):
            os.unlink(initrd_path)

        # Build the rootfs image and verify that its dependent initrd image
        # was built and deployed
        self.perform_build_test(f'{mc}:{image}', lines=lines, should_fail=bb_should_fail)

        if bb_should_fail is False:
            if os.path.exists(initrd_path) is False:
                self.fail(f"initrd image not found: {initrd_path}!")
        else:
            if os.path.exists(initrd_path):
                self.fail(f"initrd found despite bitbake failure: {initrd_path}!")


class InitRdTest(InitRdBaseTest):
    """
    Tests for initrd generation
    :avocado: tags=initrd,single,full
    """

    def test_dracut_in_image(self):
        """Test switch to dracut in an image recipe."""
        self.dracut_in_image(['mc:qemuamd64-trixie:isar-image-ci'])

    def test_dracut_build_initrd(self):
        """ Test build of an initrd image that uses dracut."""
        self.init()
        self.perform_build_test(['mc:qemuamd64-trixie:isar-dracut'])

    def test_dracut_build_failure(self):
        """ Check if the build fails if dracut fails to generate an initrd."""
        lines = InitRdBaseTest.DRACUT_CONF
        lines.append("ROOTFS_INITRAMFS_GENERATOR_CMDLINE:append = ' --unknown-option'")
        self.init()
        self.perform_build_test('mc:qemuamd64-trixie:isar-image-ci',
                                should_fail=True, lines=lines)

    def test_var_initrd_image(self):
        """ Check if deprecated INITRD_IMAGE variable may be used. """
        initrd = 'isar-initramfs'
        distro = 'debian-trixie'
        machine = 'qemuamd64'

        lines = [
            f"INITRD_IMAGE = '{initrd}-{distro}-{machine}-initrd.img'",
            f"do_image[depends] += '{initrd}:do_build'"
        ]

        self.init()
        self.build_image_with_dependent_initrd('isar-image-ci', initrd,
                                               distro, machine, lines)

    def test_var_image_initrd(self):
        """ Check build of an image with a dependent initrd using IMAGE_INITRD. """
        initrd = 'isar-initramfs'
        lines = [f"IMAGE_INITRD = '{initrd}'"]

        self.init()
        self.build_image_with_dependent_initrd('isar-image-ci', initrd, lines=lines)

    def test_var_image_initrd_and_initrd_image(self):
        """ Check use of both IMAGE_INITRD and INITRD_IMAGE. """
        initrd = 'isar-initramfs'

        self.init()

        # While both may be set, IMAGE_INITRD takes precedence. Ensure
        # by specifying an invalid recipe name: bitbake should fail.
        lines = [
            "IMAGE_INITRD = 'not-a-valid-initrd-recipe'",
            f"INITRD_IMAGE = '{initrd}-debian-trixie-qemuamd64-initrd.img'"
        ]
        self.build_image_with_dependent_initrd('isar-image-ci', initrd, lines=lines,
                                               bb_should_fail=True)

        # The build should succeed if we have a valid IMAGE_INITRD even
        # with an invalifd INITRD_IMAGE
        lines = [
            f"IMAGE_INITRD = '{initrd}'",
            "INITRD_IMAGE = 'not-a-valid-initrd-file'"
        ]
        self.build_image_with_dependent_initrd('isar-image-ci', initrd, lines=lines)


class InitRdCrossTests(InitRdBaseTest):
    """
    Tests for initrd generation
    :avocado: tags=initrd,full
    """

    def test_dracut_in_image(self):
        """Test switch to dracut in an image recipe."""
        self.dracut_in_image([
            'mc:qemuamd64-bookworm:isar-image-ci',
            'mc:qemuamd64-trixie:isar-image-ci',
            'mc:qemuarm64-bookworm:isar-image-ci',
            'mc:qemuarm64-trixie:isar-image-ci'
        ])

    def test_dracut_build_initrd(self):
        """ Test build of initrd images that use dracut."""
        self.init()
        self.perform_build_test([
            'mc:qemuamd64-bookworm:isar-dracut',
            'mc:qemuamd64-trixie:isar-dracut',
            'mc:qemuarm64-bookworm:isar-dracut',
            'mc:qemuarm64-trixie:isar-dracut'
        ])


class WicTest(CIBaseTest):

    """
    Test creation of wic images

    :avocado: tags=wic,full
    """

    def test_wic_nodeploy_partitions(self):
        targets = ['mc:qemuarm64-trixie:isar-image-ci']

        self.init()
        self.move_in_build_dir('tmp', 'tmp_before_wic')
        self.perform_wic_partition_test(
            targets,
            wic_deploy_parts=False,
            compat_arch=False,
        )

    def test_wic_deploy_partitions(self):
        targets = ['mc:qemuarm64-trixie:isar-image-ci']

        self.init()
        # reuse artifacts
        self.perform_wic_partition_test(
            targets,
            wic_deploy_parts=True,
            compat_arch=False,
        )

    def test_wic_signing_script(self):
        targets = ['mc:qemuamd64-trixie:isar-image-base']
        signer = '/usr/libexec/isar-test-wic-signing/test-wic-signing'
        if os.path.exists(signer):
            self.fail(f"WIC signing test requires {signer} to be absent on the host")

        self.init()
        self.perform_build_test(
            targets,
            lines=[
                'WKS_FILE = "test-wic-signing.wks"',
                'IMAGER_BUILD_DEPS += "test-wic-signing"',
                'IMAGER_INSTALL:wic += "test-wic-signing"',
            ],
        )


class DtbDeployTest(CIBaseTest):

    """
    Build some targets potentially causing DTB deploy issues.

    :avocado: tags=dtbdeploy,full
    """

    def test_dtb_deploy_distros(self):
        """
        Cover case: Same machine, different distros
        """
        targets = [
            'mc:phyboard-mira-bookworm:isar-image-base',
            'mc:phyboard-mira-trixie:isar-image-base',
        ]

        self.init()
        self.move_in_build_dir('tmp', 'tmp_before_dtbdeploy')
        try:
            self.perform_build_test(targets, image_install='')
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_dtb_deploy_images(self):
        """
        Cover case: Same machine/distro, different images
        """
        targets = [
            'mc:phyboard-mira-bookworm:isar-image-base',
            'mc:phyboard-mira-trixie:isar-image-ci',
        ]

        self.init()
        try:
            self.perform_build_test(targets, image_install='')
        except exceptions.TestFail:
            self.cancel('KFAIL')
        finally:
            self.move_in_build_dir('tmp', 'tmp_dtbdeploy')


class NoCrossTest(CIBaseTest):

    """
    Start non-cross build for the defined set of configurations

    :avocado: tags=nocross,full
    """

    def test_nocross(self):
        targets = [
            'mc:qemuarm-buster:isar-image-ci',
            'mc:qemuarm-bullseye:isar-image-base',
            'mc:qemuarm64-bullseye:isar-image-base',
            'mc:qemuarm64-bookworm:isar-image-ci',
            'mc:qemui386-buster:isar-image-base',
            'mc:qemui386-bullseye:isar-image-base',
            'mc:qemuamd64-buster:isar-image-ci',
            'mc:qemuamd64-bullseye:isar-initramfs',
            'mc:phyboard-mira-bullseye:isar-image-base',
            'mc:hikey-bullseye:isar-image-base',
            'mc:virtualbox-bullseye:isar-image-base',
            'mc:virtualbox-bookworm:isar-image-base',
            'mc:virtualbox-trixie:isar-image-base',
            'mc:bananapi-bullseye:isar-image-base',
            'mc:bananapi-bookworm:isar-image-base',
            'mc:bananapi-trixie:isar-image-base',
            'mc:nanopi-neo-bullseye:isar-image-base',
            'mc:nanopi-neo-bookworm:isar-image-base',
            'mc:nanopi-neo-trixie:isar-image-base',
            'mc:qemuamd64-focal:isar-image-ci',
            'mc:qemuamd64-bookworm:isar-image-ci',
            'mc:qemuamd64-iso-bookworm:isar-image-ci',
            'mc:qemui386-bookworm:isar-image-base',
            'mc:qemumipsel-bookworm:isar-image-ci',
            'mc:qemuamd64-trixie:isar-image-base',
            'mc:qemuarm64-trixie:isar-image-base',
            'mc:qemuarm-trixie:isar-image-base',
            'mc:qemuriscv64-trixie:isar-image-base',
            'mc:hikey-bookworm:isar-image-base',
            'mc:hikey-trixie:isar-image-base',
            'mc:beagleplay-bookworm:isar-image-base',
            'mc:qemuarm64-noble:isar-image-base',
            'mc:qemuamd64-noble:isar-image-base',
            'mc:qemuamd64-jammy:isar-image-base',
            'mc:qemuarm64-jammy:isar-image-base',
            'mc:x86-pc-bookworm:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets, cross=False)

    def test_run_arm_bullseye(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm', 'bullseye')

    def test_run_arm64_bullseye(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm64', 'bullseye')

    def test_run_arm_buster_base(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm', 'buster', image='isar-image-ci', keep=True)

    def test_run_arm_buster_example_module(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'arm',
            'buster',
            image='isar-image-ci',
            cmd='lsmod | grep example_module',
            keep=True,
        )

    def test_run_arm_buster_getty_target(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'arm',
            'buster',
            image='isar-image-ci',
            script='test_systemd_unit.sh getty.target 10',
        )

    def test_run_arm64_bookworm_base(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm64', 'bookworm', image='isar-image-ci', keep=True)

    def test_run_arm64_bookworm_getty_target(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'arm64',
            'bookworm',
            image='isar-image-ci',
            cmd='systemctl is-active getty.target',
            keep=True,
        )

    def test_run_arm64_bookworm_example_module(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'arm64',
            'bookworm',
            image='isar-image-ci',
            script='test_kernel_module.sh example_module',
        )

    def test_run_i386_buster(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('i386', 'buster')

    def test_run_i386_bullseye(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('i386', 'bullseye')

    def test_run_amd64_buster_base(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        # test efi boot
        self.vm_start('amd64', 'buster', image='isar-image-ci')

    def test_run_amd64_buster_pcbios(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        # test pcbios boot
        self.vm_start('amd64', 'buster', True, image='isar-image-ci')

    def test_run_amd64_focal_base(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('amd64', 'focal', image='isar-image-ci', keep=True)

    def test_run_amd64_focal_example_module(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'amd64',
            'focal',
            image='isar-image-ci',
            cmd='lsmod | grep example_module',
            keep=True,
        )

    def test_run_amd64_focal_getty_target(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'amd64',
            'focal',
            image='isar-image-ci',
            script='test_systemd_unit.sh getty.target 10',
        )

    def test_run_amd64_bookworm(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('amd64', 'bookworm', image='isar-image-ci')

    def test_run_i386_bookworm(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('i386', 'bookworm')

    def test_run_mipsel_bookworm_base(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('mipsel', 'bookworm', image='isar-image-ci', keep=True)

    def test_run_mipsel_bookworm_getty_target(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'mipsel',
            'bookworm',
            image='isar-image-ci',
            cmd='systemctl is-active getty.target',
            keep=True,
        )

    def test_run_mipsel_bookworm_example_module(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start(
            'mipsel',
            'bookworm',
            image='isar-image-ci',
            script='test_kernel_module.sh example_module',
        )

    def test_run_arm_trixie(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm', 'trixie')

    def test_run_arm64_trixie(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm64', 'trixie')

    def test_run_amd64_trixie(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('amd64', 'trixie')

    def test_run_riscv64_trixie(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('riscv64', 'trixie')

    def test_run_arm64_noble(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm64', 'noble')

    def test_run_amd64_noble(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('amd64', 'noble')

    def test_run_amd64_jammy(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('amd64', 'jammy')

    def test_run_arm64_jammy(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm64', 'jammy')

    def test_run_amd64_bookworm_iso_base(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('amd64-iso', 'bookworm', image='isar-image-ci',
                      keep=True
        )

    def test_run_amd64_bookworm_iso_system_check(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('amd64-iso', 'bookworm', image='isar-image-ci',
                      script='test_system_running.sh 30')

    def test_nocross_mipsel_bullseye(self):
        """
        On bullseye mipsel, the pam + adduser combination does not
        work in unprivileged namespaces.
        """
        if bool(int(self.params.get('rootless', default=0))):
            self.cancel('mipsel bullseye not supported in rootless mode')

        self.init()
        self.perform_build_test(
            ['mc:qemumipsel-bullseye:isar-image-base'],
            cross=False)

    def test_run_mipsel_bullseye(self):
        """
        :avocado: tags=startvm
        """
        if bool(int(self.params.get('rootless', default=0))):
            self.cancel('mipsel bullseye not supported in rootless mode')

        self.init()
        self.vm_start('mipsel', 'bullseye')

    def test_nocross_debsrc(self):
        targets = [
            'mc:qemuarm-bookworm:isar-image-ci',
            'mc:stm32mp15x-trixie:isar-image-base',
            'mc:de0-nano-soc-bookworm:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets, cross=False, debsrc_cache=True)

    def test_run_arm_bookworm(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        self.vm_start('arm', 'bookworm', image='isar-image-ci')

    def test_nocross_rpi(self):
        targets = [
            'mc:rpi-arm-bullseye:isar-image-base',
            'mc:rpi-arm-trixie:isar-image-base',
            'mc:rpi-arm-v7-bullseye:isar-image-base',
            'mc:rpi-arm-v7-trixie:isar-image-base',
            'mc:rpi-arm-v7l-bullseye:isar-image-base',
            'mc:rpi-arm-v7l-trixie:isar-image-base',
            'mc:rpi-arm64-v8-bullseye:isar-image-base',
            'mc:rpi-arm64-v8-trixie:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets, cross=False)

    def test_nocross_rpi_debsrc(self):
        targets = [
            'mc:rpi-arm-bookworm:isar-image-base',
            'mc:rpi-arm-v7l-bookworm:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets, cross=False, debsrc_cache=True)

    def test_nocross_riscv_trixie(self):
        targets = [
            'mc:sifive-fu540-trixie:isar-image-base',
            'mc:starfive-visionfive2-trixie:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets, cross=False)

    def test_nocross_sid(self):
        targets = [
            'mc:qemuamd64-sid:isar-image-base',
            'mc:qemuarm64-sid:isar-image-base',
        ]

        self.init()
        try:
            self.perform_build_test(targets, cross=False)
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_run_amd64_sid(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        try:
            self.vm_start('amd64', 'sid')
        except exceptions.TestFail:
            self.cancel('KFAIL')

    def test_run_arm64_sid(self):
        """
        :avocado: tags=startvm
        """
        self.init()
        try:
            self.vm_start('arm64', 'sid')
        except exceptions.TestFail:
            self.cancel('KFAIL')


class ContainerImageTest(CIBaseTest):

    """
    Test containerized images creation

    :avocado: tags=containerbuild,full,container
    """

    @skipUnless(UMOCI_AVAILABLE and SKOPEO_AVAILABLE, 'umoci/skopeo not found')
    def test_container_image(self):
        targets = [
            'mc:container-amd64-buster:isar-image-base',
            'mc:container-amd64-bullseye:isar-image-base',
            'mc:container-amd64-bookworm:isar-image-base',
            'mc:container-amd64-trixie:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets, container=True)


class WSLImageTest(CIBaseTest):

    """
    Test WSL images creation

    :avocado: tags=wslbuild,full,wsl
    """

    def test_wsl_image(self):
        targets = [
            'mc:wsl-bookworm:isar-image-base',
            'mc:wsl-trixie:isar-image-base',
        ]

        self.init()
        self.perform_build_test(targets, image_install='')


class ContainerSdkTest(CIBaseTest):

    """
    Test SDK container image creation

    :avocado: tags=containersdk,full,container
    """

    @skipUnless(UMOCI_AVAILABLE and SKOPEO_AVAILABLE, 'umoci/skopeo not found')
    def test_container_sdk(self):
        targets = ['mc:container-amd64-bullseye:isar-image-base']

        self.init()
        self.perform_build_test(
            targets, bitbake_cmd='do_populate_sdk', container=True
        )


class CustomizationsTest(CIBaseTest):
    """
    Test image customizations using the hostname-customizations package.

    :avocado: tags=customizations,single,full
    """

    def test_single_customization(self):
        self.init()
        machine = self.params.get("machine", default="qemuamd64")
        distro = self.params.get("distro", default="bullseye")

        self.perform_build_test("mc:%s-%s:%s" % (machine, distro, "isar-image-ci"), customizations="hostname", image_install="")
        self.vm_start(
            machine.removeprefix('qemu'),
            distro,
            image="isar-image-ci",
            cmd="hostname | grep isar-ci"
        )


class SbomTest(CIBaseTest):
    """
    Test to check if sbom is generated and contains expected packages.
    Most tests are rootfs tests to avoid costly initrd build and imaging.

    :avocado: tags=sbom,fast
    """

    def test_sbom_rootfs_generate(self):
        targets = [
            'mc:qemuamd64-bookworm:isar-rootfs-ci',
            'mc:qemuarm64-bookworm:isar-rootfs-ci',
            'mc:qemuamd64-trixie:isar-rootfs-ci',
            'mc:qemuarm64-trixie:isar-rootfs-ci',
            'mc:qemuamd64-noble:isar-rootfs-ci',
        ]

        self.init()
        self.perform_sbom_test(targets)

    def test_sbom_unsupported(self):
        targets = [
            'mc:qemuamd64-bullseye:isar-rootfs-ci',
            'mc:qemuamd64-focal:isar-rootfs-ci',
        ]

        self.init()
        self.perform_build_test(
            targets, bitbake_cmd='do_rootfs', image_install='cowsay',
            generate_sbom=True
        )


class SignatureTest(CIBaseTest):

    """
    Test for signature cachability issues which prevent shared state reuse.

    SstateTest also checks for these, but this test is faster and will check
    more cases.

    :avocado: tags=signatures,sstate
    """

    def test_signature_lint(self):
        verbose = bool(int(self.params.get('verbose', default=0)))
        targets = [
            'mc:qemuamd64-trixie:isar-image-ci',
            'mc:qemuarm-trixie:isar-image-base',
            'mc:qemuarm-trixie:isar-image-base:do_populate_sdk',
            'mc:qemuamd64-noble:isar-image-base',
        ]

        self.init()
        self.perform_signature_lint(targets, verbose=verbose)


class SstateTest(CIBaseTest):

    """
    Test builds with artifacts taken from sstate cache

    :avocado: tags=sstate
    """

    IMAGE_INITRD_LINES = ["IMAGE_INITRD = 'isar-initramfs'"]

    def test_sstate_populate(self):
        image_target = 'mc:qemuamd64-bullseye:isar-image-base'

        self.perform_sstate_populate(
            image_target, lines=self.IMAGE_INITRD_LINES
        )

    def test_sstate(self):
        image_target = 'mc:qemuamd64-bullseye:isar-image-base'
        package_target = 'mc:qemuamd64-bullseye:hello'

        self.init('build/build-sstate')
        self.perform_sstate_test(
            image_target,
            package_target,
            lines=self.IMAGE_INITRD_LINES,
        )


class RootfsSstateTest(CIBaseTest):
    """
    Test for correct behavior of sstate for rootfs.
    Contains 3 steps:
     - Step 1: build isar-image-base without any package.
     - Step 2: build isar-image-base with hello-isar package only.
     - Step 3: build again isar-image-base without any package.

    :avocado: tags=sstate,fast
    """

    def test_rootfs_sstate(self):
        import glob

        image = 'isar-image-base'
        arch = 'amd64'
        distro = 'trixie'

        self.init()

        image_target = f'mc:qemu{arch}-{distro}:{image}'
        hello_bin_file = f'{self.build_dir}/tmp/work/*-{distro}-{arch}/{image}-qemu{arch}/*/rootfs/usr/bin/hello-isar'

        self.perform_build_test(image_target, image_install='', sstate=True)
        if glob.glob(hello_bin_file):
            self.fail("Step 1: hello-isar shouldn't be on rootfs")

        self.perform_build_test(image_target, image_install='hello-isar', sstate=True)
        if not glob.glob(hello_bin_file):
            self.fail("Step 2: hello-isar should be on rootfs")

        self.perform_build_test(image_target, image_install='', sstate=True)
        if glob.glob(hello_bin_file):
            self.fail("Step 3: hello-isar shouldn't be on rootfs")


class SingleTest(CIBaseTest):

    """
    Single test for selected target

    :avocado: tags=single
    """

    def test_single_build(self):
        self.init()
        machine = self.params.get('machine', default='qemuamd64')
        distro = self.params.get('distro', default='bullseye')
        image = self.params.get('image', default='isar-image-base')

        self.perform_build_test('mc:%s-%s:%s' % (machine, distro, image))

    def test_single_run(self):
        self.init()
        machine = self.params.get('machine', default='qemuamd64')
        distro = self.params.get('distro', default='bullseye')

        self.vm_start(machine.removeprefix('qemu'), distro)


class SourceTest(CIBaseTest):

    """
    Source contents test

    :avocado: tags=source,full
    """

    def test_source(self):
        targets = [
            'mc:qemuamd64-trixie:libhello',
            'mc:qemuarm64-trixie:libhello',
        ]

        self.init()
        self.perform_source_test(targets)


class World(CIBaseTest):

    """
    All targets build test

    :avocado: tags=world
    """

    def test_world(self):
        name = self.params.get('name')
        image = self.params.get('image', default='isar-image-ci')
        targets = []

        if name is None:
            self.init()
            for target in CIUtils.get_targets():
                for image in CIUtils.get_test_images():
                    targets.append(f'mc:{target}:{image}')
        else:
            targets.append(f'mc:{name}:{image}')
            self.init(f'build-{name}')

        self.perform_build_test(
            targets, container=name and name.startswith('container')
        )

    def test_runworld(self):
        name = self.params.get('name')
        image = self.params.get('image', default='isar-image-ci')
        targets = []

        if name is None:
            self.init()
            for target in CIUtils.get_targets():
                for image in CIUtils.get_test_images():
                    targets.append(f'mc:{target}:{image}')
        else:
            targets.append(f'mc:{name}:{image}')
            self.init(f'build-{name}')

        for target in targets:
            t_list = target.split(':', 2)
            if not t_list[1].startswith('qemu'):
                self.cancel(f"{t_list[1]} skipped as non qemu")
            distro = t_list[1].split('-')[-1]
            arch = t_list[1].removeprefix('qemu').removesuffix(f"-{distro}")
            self.vm_start(arch, distro, image=t_list[2])

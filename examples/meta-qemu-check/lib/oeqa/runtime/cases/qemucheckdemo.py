# SPDX-License-Identifier: MIT
import shlex

from oeqa.core.decorator.depends import OETestDepends
from oeqa.runtime.case import OERuntimeTestCase


class IndicatorTest(OERuntimeTestCase):
    def assert_guest_output(self, command, expected, status=0):
        actual_status, output = self.target.run(command, timeout=30)
        self.assertEqual(actual_status, status, msg=output)
        self.assertEqual(output.strip(), expected)

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_installed_config(self):
        config = shlex.quote(self.td["sysconfdir"] + "/qemu-check-demo.conf")
        self.assert_guest_output("cat " + config, "green")

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_unit_enabled(self):
        self.assert_guest_output("systemctl is-enabled qemu-check-demo.service", "enabled")

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_boot_result(self):
        command = (
            "for i in 1 2 3 4 5 6 7 8 9 10; do "
            "systemctl is-active --quiet qemu-check-demo.service && break; "
            "systemctl is-failed --quiet qemu-check-demo.service && break; sleep 1; done; "
            "systemctl is-active --quiet qemu-check-demo.service && "
            "cat /run/qemu-check-demo/result"
        )
        self.assert_guest_output(command, "indicator=green")

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_alternate_value(self):
        binary = shlex.quote(self.td["bindir"] + "/qemu-check-demo")
        self.assert_guest_output("printf 'amber\\n' | " + binary + " -", "indicator=amber")

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_invalid_value(self):
        binary = shlex.quote(self.td["bindir"] + "/qemu-check-demo")
        self.assert_guest_output("printf 'blue\\n' | " + binary + " - 2>&1", "invalid indicator", 2)

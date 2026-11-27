# SPDX-License-Identifier: MIT
import shlex

from oeqa.core.decorator.depends import OETestDepends
from oeqa.runtime.case import OERuntimeTestCase


class ProbeRuntimeTest(OERuntimeTestCase):
    def check_cli(self, args, code, message):
        command = shlex.join([self.td["bindir"] + "/qemu-check-probe", *args]) + " 2>&1"
        status, output = self.target.run(command, timeout=15)
        self.assertEqual(status, code, msg=f"{command}\n{output}")
        self.assertEqual(output.strip(), message, msg=command)

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_default_plugin(self):
        self.check_cli(["21"], 0, "scaled=42")

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_valid_boundaries(self):
        for value, expected in [("-10000", -20000), ("0", 0), ("+10000", 20000)]:
            self.check_cli([value], 0, f"scaled={expected}")

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_invalid_values(self):
        for value in ("", " ", " 42", "+", "5x", "3.5", "-10001", "10001", "9" * 80):
            self.check_cli([value], 2, "invalid integer: expected -10000..10000")

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_wrong_arity(self):
        for args in ([], ["--plugin"], ["4", "5"]):
            self.check_cli(args, 2, "usage: qemu-check-probe [--plugin PATH] INTEGER")

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_missing_plugin(self):
        # A regular file cannot be the parent of a shared object.
        self.check_cli(["--plugin", "/dev/null/missing.so", "1"], 3, "plugin load failed")

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_missing_entry(self):
        lib = self.td["libdir"] + "/libqemucheck.so.1"
        self.check_cli(["--plugin", lib, "1"], 4, "plugin entry missing")

    @OETestDepends(["ssh.SSHTest.test_ssh"])
    def test_wrong_plugin_abi(self):
        plugin = self.td["libdir"] + "/qemu-check-probe/fixtures/wrong-abi.so"
        self.check_cli(["--plugin", plugin, "1"], 5, "plugin ABI mismatch")

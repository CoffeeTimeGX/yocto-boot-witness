"""Compile and exercise the Linux runtime-probe example in a temporary directory."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile


SOURCE = Path(__file__).resolve().parent / "meta-qemu-check/recipes-demo/qemu-check-probe/files"


def main():
    with tempfile.TemporaryDirectory(prefix="yocto-probe-") as tmp:
        build = Path(tmp)
        shutil.copytree(SOURCE, build, dirs_exist_ok=True)
        subprocess.run(
            ["make", f"PLUGIN_PATH={build / 'scale.so'}"], cwd=build, check=True,
        )
        env = dict(os.environ, LD_LIBRARY_PATH=str(build))
        binary = str(build / "qemu-check-probe")
        integer_error = "invalid integer: expected -10000..10000"
        usage = "usage: qemu-check-probe [--plugin PATH] INTEGER"
        cases = [
            (["21"], 0, "scaled=42"), (["-10000"], 0, "scaled=-20000"),
            (["0"], 0, "scaled=0"), (["+10000"], 0, "scaled=20000"),
            (["--plugin", str(build / "scale.so"), "-3"], 0, "scaled=-6"),
            ([], 2, usage), (["--plugin"], 2, usage), (["4", "5"], 2, usage),
            (["--plugin", str(build / "absent.so"), "1"], 3, "plugin load failed"),
            (["--plugin", str(build / "libqemucheck.so.1"), "1"], 4, "plugin entry missing"),
            (["--plugin", str(build / "wrong-abi.so"), "1"], 5, "plugin ABI mismatch"),
        ]
        cases.extend(([value], 2, integer_error)
                     for value in ("", " ", " 42", "+", "5x", "3.5", "-10001", "10001", "9" * 80))
        for args, code, message in cases:
            outcome = subprocess.run([binary, *args], env=env, capture_output=True, text=True, timeout=10)
            expected_out, expected_err = (message + "\n", "") if code == 0 else ("", message + "\n")
            observed = (outcome.returncode, outcome.stdout, outcome.stderr)
            if observed != (code, expected_out, expected_err):
                raise SystemExit(f"FAIL {args!r}: expected {(code, expected_out, expected_err)!r}, got {observed!r}")
        print(f"PASS: {len(cases)} native Linux CLI assertions")


if __name__ == "__main__":
    main()

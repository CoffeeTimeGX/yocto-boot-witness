import json
import subprocess
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path


FIXTURE = Path(__file__).with_name("http_recovery_fixture.py")


class RecoveryFixtureTests(unittest.TestCase):
    def test_unavailable_then_recovered(self):
        process = subprocess.Popen(
            [sys.executable, str(FIXTURE), "--requests", "3", "--seconds", "8"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        try:
            ready = json.loads(process.stdout.readline())
            client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with self.assertRaises(urllib.error.HTTPError) as absent:
                client.open(ready["url"] + "/unknown", timeout=2)
            self.assertEqual(absent.exception.code, 404)
            absent.exception.close()
            for _ in range(2):
                with self.assertRaises(urllib.error.HTTPError) as failed:
                    client.open(ready["url"], timeout=2)
                self.assertEqual(failed.exception.code, 503)
                failed.exception.close()
            with client.open(ready["url"], timeout=2) as response:
                self.assertEqual(response.status, 200)
                self.assertEqual(response.read(), b"ready-42\n")
            output, errors = process.communicate(timeout=3)
            self.assertEqual(process.returncode, 0, errors)
            records = [json.loads(line) for line in output.splitlines()]
            self.assertEqual([r["status"] for r in records[:-1]], [503, 503, 200])
            self.assertEqual(records[-1], {"event": "stopped", "requests": 3})
        finally:
            if process.poll() is None:
                process.kill()
            process.communicate()

    def test_idle_timeout_is_inconclusive(self):
        result = subprocess.run(
            [sys.executable, str(FIXTURE), "--seconds", "1"],
            capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout.splitlines()[-1])["requests"], 0)


if __name__ == "__main__":
    unittest.main()

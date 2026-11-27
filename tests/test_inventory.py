import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.inventory import inventory


class InventoryTests(unittest.TestCase):
    def test_net_diff_with_untracked_rename_deletion_and_ignored_file(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)

            def git(*args):
                subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)

            git("init")
            for name in ("obsolete", "old", "tracked", ".gitignore"):
                (repo / name).write_text("*.tmp\n" if name == ".gitignore" else name + "\n")
            git("add", ".")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "base")
            git("mv", "old", "renamed")
            (repo / "obsolete").unlink()
            (repo / "tracked").write_text("new\n")
            (repo / "new file").touch()
            (repo / "ignored.tmp").touch()
            changes = {item["path"]: item for item in inventory(repo, "HEAD")["changes"]}
            self.assertEqual(set(changes), {"obsolete", "renamed", "tracked", "new file"})
            self.assertEqual(changes["renamed"]["previous_path"], "old")
            self.assertEqual(changes["obsolete"]["status"], "D")
            self.assertEqual(changes["tracked"]["status"], "M")
            self.assertEqual(changes["new file"]["status"], "?")
            layer = repo / "meta-one"
            layer.mkdir()
            (layer / "recipe.bb").touch()
            self.assertEqual(inventory(layer, "HEAD")["changes"], [{"status": "?", "path": "recipe.bb"}])

# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
"""Tests for tools/_profile_paths.py."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import _profile_paths as pp  # noqa: E402

DRIVE = "C" + ":"


class ProfilePathTests(unittest.TestCase):
    def _repo(self, files):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        subprocess.run(("git", "init", "-q"), cwd=root, check=True)
        for name, text in files.items():
            (root / name).write_text(text, encoding="utf-8")
        subprocess.run(("git", "add", "-A"), cwd=root, check=True)
        return root

    def test_a_profile_path_is_found_in_any_versioned_text_file(self):
        root = self._repo({
            "a.lock": f"    #   -c {DRIVE}/Users/maria/AppData/Local/Temp/c.txt\n",
            "b.spec": f"datas=[('{DRIVE}\\\\Users\\\\maria\\\\x', 'y')]\n",
            "c.md": "see /mnt/" + "c/Users/maria/work\n",
            "ok.md": f"{DRIVE}\\Users\\x\\Temp and <workspace-root> and {DRIVE}/Users/%USERNAME%/z\n",
        })
        self.assertEqual(sorted(hit.split(":")[0] for hit in pp.profile_path_hits(root)), ["a.lock", "b.spec", "c.md"])
        self.assertIn("3", pp.check_profile_paths(root))

    def test_placeholders_and_clean_files_pass(self):
        root = self._repo({"README.md": "Use <workspace-root>/tool and ./tools/run.py.\n"})
        self.assertEqual(pp.profile_path_hits(root), [])
        self.assertIsNone(pp.check_profile_paths(root))

    def test_this_repository_is_clean(self):
        self.assertEqual(pp.profile_path_hits(ROOT), [])


if __name__ == "__main__":
    unittest.main()

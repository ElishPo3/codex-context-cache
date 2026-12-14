"""Verify independent installation, compatibility, and lookup execution for Codex, Antigravity, and Claude."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_compat
import sync


class TestMultiPlatformSupport(unittest.TestCase):
    def test_sync_and_compatibility_pass(self) -> None:
        self.assertEqual(sync.sync_all(check_only=True), [])
        self.assertEqual(check_compat.check_compatibility(), [])

    def test_each_platform_installs_and_runs_independently(self) -> None:
        ps_exe = shutil.which("powershell") or shutil.which("pwsh")
        if not ps_exe:
            self.skipTest("PowerShell not available on this OS")

        expected_global_subpath = {
            "codex": Path(".agents") / "skills",
            "antigravity": Path(".gemini") / "config" / "skills",
            "claude": Path(".claude") / "skills",
        }
        expected_project_subpath = {
            "codex": Path(".agents") / "skills",
            "antigravity": Path(".agents") / "skills",
            "claude": Path(".claude") / "skills",
        }

        for platform in ("codex", "antigravity", "claude"):
            with self.subTest(platform=platform):
                with tempfile.TemporaryDirectory() as tmp:
                    tmp_path = Path(tmp)
                    fake_home = tmp_path / "home"
                    project_dir = tmp_path / "proj"
                    src_dir = project_dir / "src"
                    fake_home.mkdir()
                    src_dir.mkdir(parents=True)
                    shutil.copy2(ROOT / "example" / "orbit.py", src_dir / "orbit.py")

                    env = os.environ.copy()
                    env["HOME"] = str(fake_home)
                    env["USERPROFILE"] = str(fake_home)

                    # 1. Global install for a single platform only
                    subprocess.run(
                        [
                            ps_exe,
                            "-NoProfile",
                            "-ExecutionPolicy",
                            "Bypass",
                            "-File",
                            str(ROOT / "install.ps1"),
                            "-Platform",
                            platform,
                            "-Scope",
                            "global",
                        ],
                        env=env,
                        check=True,
                        capture_output=True,
                        text=True,
                    )

                    global_skills = fake_home / expected_global_subpath[platform]
                    self.assertTrue((global_skills / "context-cache" / "SKILL.md").exists())
                    self.assertTrue((global_skills / "token-saver" / "SKILL.md").exists())
                    lookup_py = global_skills / "context-cache" / "scripts" / "lookup.py"
                    self.assertTrue(lookup_py.exists())

                    # Ensure no sibling platform directories were created in fake_home
                    for other, other_sub in expected_global_subpath.items():
                        if other != platform:
                            self.assertFalse((fake_home / other_sub).exists(), f"{platform} touched {other} dir")

                    # 2. Run core lookup, map, error, and diff from inside that platform's own skill path
                    out1 = subprocess.check_output(
                        [sys.executable, "-X", "utf8", str(lookup_py), str(src_dir), "orbit"],
                        cwd=str(project_dir),
                        text=True,
                    )
                    self.assertIn("read=1", out1)
                    self.assertIn("find_orbit", out1)

                    out2 = subprocess.check_output(
                        [sys.executable, "-X", "utf8", str(lookup_py), str(src_dir), "--map", "find_orbit"],
                        cwd=str(project_dir),
                        text=True,
                    )
                    self.assertIn("read=0 reused=1", out2)

                    out3 = subprocess.check_output(
                        [
                            sys.executable,
                            "-X",
                            "utf8",
                            str(lookup_py),
                            str(src_dir),
                            "--error",
                            "sample error",
                            "--remember",
                            "Run from project root",
                        ],
                        cwd=str(project_dir),
                        text=True,
                    )
                    self.assertIn("Saved", out3)

                    # 3. Project install for the same single platform
                    subprocess.run(
                        [
                            ps_exe,
                            "-NoProfile",
                            "-ExecutionPolicy",
                            "Bypass",
                            "-File",
                            str(ROOT / "install.ps1"),
                            "-Platform",
                            platform,
                            "-Scope",
                            "project",
                            "-ProjectPath",
                            str(project_dir),
                        ],
                        env=env,
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    proj_skills = project_dir / expected_project_subpath[platform]
                    self.assertTrue((proj_skills / "context-cache" / "SKILL.md").exists())
                    self.assertTrue((proj_skills / "token-saver" / "SKILL.md").exists())


if __name__ == "__main__":
    unittest.main()

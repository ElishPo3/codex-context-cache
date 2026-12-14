import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path


def run_lookup_suite(tool: Path) -> None:
    tool = tool.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        src = root / "src"
        src.mkdir()
        f = src / "a.js"
        f.write_text('function archiveView() {\n  return 3;\n}\npassword = "dontprint"')
        (src / "b.py").write_text("def go_home(): pass")

        def ask(*args, folder=src):
            return subprocess.check_output([sys.executable, "-X", "utf8", tool, folder, *args], cwd=root, encoding="utf8")

        assert "read=2" in ask("archive")
        assert "reused=2" in ask("view", "--map")
        assert "archiveView" in ask("--map", "archiveView")
        assert "go_home" in ask("go", "--map")
        assert "dontprint" not in ask("password")
        e = ["--error", "JSX runtime missing"]
        v = ["--visual", "desktop 1366x768 version1 view1"]
        assert "Saved" in ask(*e, "--remember", "Use automatic JSX")
        assert "automatic" in ask("--error", "jsx RUNTIME missing")
        assert "No match" in ask(*e, folder=root)
        assert "Saved" in ask(*v, "--remember", "Checked card")
        assert "Checked card" in ask(*v)
        assert "No match" in ask("--visual", "mobile")
        f.write_text('function archiveView() {\n  return 123;\n}\npassword = "secretvalue"')
        assert "read=1 reused=1" in ask("archive")
        out = ask("--diff")
        assert "return 3" in out and "return 123" in out and "secretvalue" not in out
        assert "Stale" in ask(*v)
        ask(*v, "--remember", "New check")
        for db in (root / "work/context-cache").glob("*.sqlite3"):
            c = sqlite3.connect(db)
            c.execute("UPDATE notes SET ts=0 WHERE kind='visual'")
            c.commit()
            c.close()
        assert "Stale" in ask(*v)
        f.unlink()
        assert "removed a.js" in ask("--diff")
        assert "archiveView" not in ask("archive", "--map")
        assert "automatic" in ask(*e)
        ask("--clear")
        assert "No match" in ask(*e)
        print("Passed: lookup, map, diff, error retrieval, isolation, visual scope/expiry/invalidation, deletion, clear")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "context-cache" / "scripts" / "lookup.py"
    run_lookup_suite(target)

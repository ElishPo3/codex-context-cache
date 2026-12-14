#!/usr/bin/env python3
"""Compile shared skill content and lookup.py into standalone Codex, Antigravity, and Claude Code bundles."""

from __future__ import annotations

import argparse
import filecmp
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED_DIR = ROOT / "shared"
PLATFORMS_DIR = ROOT / "platforms"
CANONICAL_LOOKUP = ROOT / "context-cache" / "scripts" / "lookup.py"

CONTEXT_CACHE_DESC = (
    "Local code search, project-map, smart-diff, error-memory, visual-cache and conversation continuity. "
    "Use for project lookups, repeated errors, prior UI observations or resuming work."
)
TOKEN_SAVER_DESC = (
    "Use task-router for efficient coding, debugging, UI checks and follow-ups, "
    "or when compact answers, model/reasoning guidance, or token savings are requested."
)

PLATFORM_SPECS = {
    "codex": {
        "has_openai_yaml": True,
        "context_frontmatter": [
            "name: context-cache",
            f"description: {CONTEXT_CACHE_DESC}",
        ],
        "token_frontmatter": [
            "name: token-saver",
            f"description: {TOKEN_SAVER_DESC}",
        ],
        "lookup_cmd": (
            'python -X utf8 "$HOME\\.agents\\skills\\context-cache\\scripts\\lookup.py" "C:\\project\\src" --map archiveView\n'
            '# macOS/Linux (or project install): python3 "${HOME}/.agents/skills/context-cache/scripts/lookup.py" ./src --map archiveView'
        ),
        "context_ref": "`$context-cache` session notes",
        "model_behavior": (
            "**Codex Behavior (Advisory Only):** Codex `SKILL.md` frontmatter does not automatically switch the active "
            "session's `model` or `reasoning_effort`. Treat the table above as a **recommendation to the user** "
            "(or configure explicit `model` / `model_reasoning_effort` in `.codex/config.toml` or `.codex/agents/*.toml`)."
        ),
    },
    "antigravity": {
        "has_openai_yaml": False,
        "context_frontmatter": [
            "name: context-cache",
            f"description: {CONTEXT_CACHE_DESC}",
        ],
        "token_frontmatter": [
            "name: token-saver",
            f"description: {TOKEN_SAVER_DESC}",
        ],
        "lookup_cmd": (
            'python -X utf8 "$HOME\\.gemini\\config\\skills\\context-cache\\scripts\\lookup.py" "C:\\project\\src" --map archiveView\n'
            '# Workspace install (.agents/skills): python3 .agents/skills/context-cache/scripts/lookup.py ./src --map archiveView'
        ),
        "context_ref": "`/context-cache` session notes",
        "model_behavior": (
            "**Antigravity Behavior (Advisory + Subagent Parameter):** Antigravity `SKILL.md` files cannot automatically "
            "switch your active chat model. Recommend the suitable tier to the user in the UI; when delegating via "
            "`invoke_subagent`, explicitly choose `Model` (`flash`, `pro`, or `inherit`) to match the task."
        ),
    },
    "claude": {
        "has_openai_yaml": False,
        "context_frontmatter": [
            "name: context-cache",
            f"description: {CONTEXT_CACHE_DESC}",
            "allowed-tools: Bash, Read, Grep, Glob",
            "effort: low",
        ],
        "token_frontmatter": [
            "name: token-saver",
            f"description: {TOKEN_SAVER_DESC}",
            "allowed-tools: Read, Grep, Glob",
        ],
        "lookup_cmd": (
            'python -X utf8 "$HOME\\.claude\\skills\\context-cache\\scripts\\lookup.py" "C:\\project\\src" --map archiveView\n'
            '# Project install (.claude/skills): python3 .claude/skills/context-cache/scripts/lookup.py ./src --map archiveView'
        ),
        "context_ref": "`/context-cache` session notes",
        "model_behavior": (
            "**Claude Code Behavior (Skill `effort` Supported + Session Advisory):** Claude Code supports `effort`, "
            "`model`, and `allowed-tools` in `SKILL.md` frontmatter (`context-cache` sets `effort: low` and pre-allows "
            "`Bash, Read, Grep, Glob` for fast local lookups). `token-saver` intentionally preserves your active session "
            "model and **advises** you when to switch `/model` or `/effort` manually (or delegates to scoped `.claude/agents/*.md`)."
        ),
    },
}


def render_skill(frontmatter_lines: list[str], body: str) -> str:
    return "---\n" + "\n".join(frontmatter_lines) + "\n---\n\n" + body.rstrip() + "\n"


def build_platforms_into(dest_platforms: Path) -> None:
    """Render all 3 platform bundles into dest_platforms."""
    cc_core = (SHARED_DIR / "context-cache" / "core.md").read_text(encoding="utf-8")
    ts_core = (SHARED_DIR / "token-saver" / "core.md").read_text(encoding="utf-8")

    for name, spec in PLATFORM_SPECS.items():
        p_dir = dest_platforms / name
        cc_dir = p_dir / "context-cache"
        ts_dir = p_dir / "token-saver"
        (cc_dir / "scripts").mkdir(parents=True, exist_ok=True)
        ts_dir.mkdir(parents=True, exist_ok=True)

        cc_body = cc_core.replace("{{LOOKUP_CMD_EXAMPLE}}", spec["lookup_cmd"])
        ts_body = ts_core.replace("{{CONTEXT_CACHE_REF}}", spec["context_ref"]).replace(
            "{{PLATFORM_MODEL_BEHAVIOR}}", spec["model_behavior"]
        )

        (cc_dir / "SKILL.md").write_text(render_skill(spec["context_frontmatter"], cc_body), encoding="utf-8")
        (ts_dir / "SKILL.md").write_text(render_skill(spec["token_frontmatter"], ts_body), encoding="utf-8")
        shutil.copy2(CANONICAL_LOOKUP, cc_dir / "scripts" / "lookup.py")

        if spec["has_openai_yaml"]:
            shutil.copytree(ROOT / "context-cache" / "agents", cc_dir / "agents", dirs_exist_ok=True)
            shutil.copytree(ROOT / "token-saver" / "agents", ts_dir / "agents", dirs_exist_ok=True)


def trees_match(dir_a: Path, dir_b: Path) -> list[str]:
    diffs: list[str] = []
    if not dir_a.exists() or not dir_b.exists():
        return [f"Missing directory: {dir_a if not dir_a.exists() else dir_b}"]
    files_a = {p.relative_to(dir_a).as_posix(): p for p in sorted(dir_a.rglob("*")) if p.is_file()}
    files_b = {p.relative_to(dir_b).as_posix(): p for p in sorted(dir_b.rglob("*")) if p.is_file()}
    for rel in sorted(set(files_a) - set(files_b)):
        diffs.append(f"Extra file: {rel}")
    for rel in sorted(set(files_b) - set(files_a)):
        diffs.append(f"Missing file: {rel}")
    for rel in sorted(set(files_a) & set(files_b)):
        if not filecmp.cmp(files_a[rel], files_b[rel], shallow=False):
            diffs.append(f"Out of sync: {rel}")
    return diffs


def sync_all(check_only: bool = False) -> list[str]:
    """Generate platforms/ and keep root Codex-compatible SKILL.md files aligned, or check drift."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_platforms = Path(tmp) / "platforms"
        build_platforms_into(tmp_platforms)
        if check_only:
            diffs = trees_match(PLATFORMS_DIR, tmp_platforms)
            if not filecmp.cmp(ROOT / "context-cache" / "SKILL.md", tmp_platforms / "codex" / "context-cache" / "SKILL.md", shallow=False):
                diffs.append("Out of sync: root context-cache/SKILL.md vs platforms/codex/context-cache/SKILL.md")
            if not filecmp.cmp(ROOT / "token-saver" / "SKILL.md", tmp_platforms / "codex" / "token-saver" / "SKILL.md", shallow=False):
                diffs.append("Out of sync: root token-saver/SKILL.md vs platforms/codex/token-saver/SKILL.md")
            return diffs

        if PLATFORMS_DIR.exists():
            shutil.rmtree(PLATFORMS_DIR)
        shutil.copytree(tmp_platforms, PLATFORMS_DIR)
        shutil.copy2(PLATFORMS_DIR / "codex" / "context-cache" / "SKILL.md", ROOT / "context-cache" / "SKILL.md")
        shutil.copy2(PLATFORMS_DIR / "codex" / "token-saver" / "SKILL.md", ROOT / "token-saver" / "SKILL.md")
        return []


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync shared skills into codex, antigravity, and claude bundles.")
    parser.add_argument("--check", action="store_true", help="Verify generated bundles match shared/ without modifying files.")
    args = parser.parse_args()

    diffs = sync_all(check_only=args.check)
    if args.check:
        if diffs:
            print("Sync check FAILED:", *diffs, sep="\n  - ")
            return 1
        print("Sync check PASSED: root and all 3 platform bundles (codex, antigravity, claude) match.")
        return 0

    print("Synced shared skills and lookup.py -> platforms/codex, platforms/antigravity, platforms/claude (and root).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

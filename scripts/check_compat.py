#!/usr/bin/env python3
"""Verify platform compatibility rules and standalone isolation for codex, antigravity, and claude."""

from __future__ import annotations

import filecmp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLATFORMS_DIR = ROOT / "platforms"
CANONICAL_LOOKUP = ROOT / "context-cache" / "scripts" / "lookup.py"


def parse_frontmatter(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{path}: missing opening ---")
    end = lines.index("---", 1)
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    body = "\n".join(lines[end + 1 :])
    return meta, body


def check_compatibility() -> list[str]:
    errors: list[str] = []
    if not CANONICAL_LOOKUP.exists():
        return [f"Missing canonical script: {CANONICAL_LOOKUP}"]

    for platform in ("codex", "antigravity", "claude"):
        p_dir = PLATFORMS_DIR / platform
        cc_skill = p_dir / "context-cache" / "SKILL.md"
        ts_skill = p_dir / "token-saver" / "SKILL.md"
        p_lookup = p_dir / "context-cache" / "scripts" / "lookup.py"

        for f in (cc_skill, ts_skill, p_lookup):
            if not f.exists():
                errors.append(f"{platform}: missing {f}")
        if not p_lookup.exists():
            continue

        if not filecmp.cmp(CANONICAL_LOOKUP, p_lookup, shallow=False):
            errors.append(f"{platform}: lookup.py diverges from canonical context-cache/scripts/lookup.py")

        cc_meta, cc_body = parse_frontmatter(cc_skill)
        ts_meta, ts_body = parse_frontmatter(ts_skill)

        if cc_meta.get("name") != "context-cache" or not cc_meta.get("description"):
            errors.append(f"{platform}/context-cache: invalid name/description frontmatter")
        if ts_meta.get("name") != "token-saver" or not ts_meta.get("description"):
            errors.append(f"{platform}/token-saver: invalid name/description frontmatter")

        if platform == "codex":
            if set(cc_meta.keys()) != {"name", "description"}:
                errors.append(f"codex/context-cache: unexpected frontmatter keys {set(cc_meta.keys())}")
            if not (p_dir / "context-cache" / "agents" / "openai.yaml").exists():
                errors.append("codex/context-cache: missing agents/openai.yaml")
            if not (p_dir / "token-saver" / "agents" / "openai.yaml").exists():
                errors.append("codex/token-saver: missing agents/openai.yaml")
            if "$context-cache" not in ts_body or ".agents\\skills" not in cc_body:
                errors.append("codex: missing Codex-specific invocation or path")
            if "does not automatically switch" not in ts_body:
                errors.append("codex/token-saver: must explicitly state model/effort is advisory only")

        elif platform == "antigravity":
            if set(cc_meta.keys()) != {"name", "description"} or set(ts_meta.keys()) != {"name", "description"}:
                errors.append("antigravity: SKILL.md frontmatter must contain only name and description")
            if (p_dir / "context-cache" / "agents").exists() or (p_dir / "token-saver" / "agents").exists():
                errors.append("antigravity: should not include Codex agents/openai.yaml")
            if "$context-cache" in ts_body or "$context-cache" in cc_body:
                errors.append("antigravity: must not use Codex '$context-cache' syntax")
            if ".gemini\\config\\skills" not in cc_body or ".agents/skills" not in cc_body:
                errors.append("antigravity/context-cache: missing Antigravity skill paths")
            if "cannot automatically switch" not in ts_body:
                errors.append("antigravity/token-saver: must explicitly state SKILL.md cannot auto-switch chat model")

        elif platform == "claude":
            if "allowed-tools" not in cc_meta or cc_meta.get("effort") != "low":
                errors.append("claude/context-cache: expected allowed-tools and effort: low in frontmatter")
            if "model" in ts_meta:
                errors.append("claude/token-saver: must not hardcode model in frontmatter")
            if (p_dir / "context-cache" / "agents").exists() or (p_dir / "token-saver" / "agents").exists():
                errors.append("claude: should not include Codex agents/openai.yaml")
            if "$context-cache" in ts_body or "$context-cache" in cc_body:
                errors.append("claude: must not use Codex '$context-cache' syntax")
            if ".claude\\skills" not in cc_body and ".claude/skills" not in cc_body:
                errors.append("claude/context-cache: missing .claude/skills path")

    return errors


def main() -> int:
    errors = check_compatibility()
    if errors:
        print("Compatibility check FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("Compatibility check PASSED: codex, antigravity, and claude bundles are valid and standalone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

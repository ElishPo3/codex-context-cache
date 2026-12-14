# Platform Integration Notes

This repository keeps **one shared Python engine** (`context-cache/scripts/lookup.py`) and **shared skill instructions** (`shared/`), compiled into standalone per-platform bundles under `platforms/`. Each platform installs and runs independently with zero cross-environment coupling.

| Capability | Codex CLI (`platforms/codex`) | Antigravity (`platforms/antigravity`) | Claude Code (`platforms/claude`) |
| :--- | :--- | :--- | :--- |
| **Global install path** | `~/.agents/skills/` | `~/.gemini/config/skills/` | `~/.claude/skills/` |
| **Project install path** | `.agents/skills/` | `.agents/skills/` | `.claude/skills/` |
| **Skill invocation** | `$context-cache`, `$token-saver` | `/context-cache`, `/token-saver` | `/context-cache`, `/token-saver` |
| **Extra metadata file** | `agents/openai.yaml` | None (`SKILL.md` only) | None (`SKILL.md` only) |
| **Frontmatter fields** | `name`, `description` | `name`, `description` | `name`, `description`, `allowed-tools`, `effort` |
| **Automatic model/effort switch from `SKILL.md`** | **No** (advisory only; CLI/subagent TOML sets `model` / `model_reasoning_effort`) | **No** (advisory to user; `invoke_subagent` `Model` parameter only for subagent calls) | **Partial** (`effort` / `model` frontmatter supported per skill turn; `context-cache` uses `effort: low`, while `token-saver` preserves session model and advises user) |

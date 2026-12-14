# Codex Context Cache (`context-cache` & `token-saver`)

Find a function, check what changed, recall a verified fix, and choose the right level of compute — **independently in Codex CLI, Antigravity, and Claude Code** — using **one shared Python engine** (`context-cache/scripts/lookup.py`) and **shared skill instructions** (`shared/`).

Each platform installs and runs completely on its own; no cross-environment connection is required.

---

## Architecture: Shared Core vs. Platform-Specific Adapters

| Layer | Location | What It Contains |
| :--- | :--- | :--- |
| **Shared Python Engine** | `context-cache/scripts/lookup.py` | Single zero-dependency Python 3.10+ SQLite FTS5 indexer & cache (copied identically to each platform bundle). |
| **Shared Skill Rules** | `shared/context-cache/core.md`, `shared/token-saver/core.md` | Common lookup modes, security/PII filtering, `task-router`, and task-to-model/reasoning guidance. |
| **Codex Bundle** | `platforms/codex/` (mirrored at repo root) | `SKILL.md` (`name`, `description`), `$context-cache` syntax, `.agents/skills` paths, and `agents/openai.yaml`. |
| **Antigravity Bundle** | `platforms/antigravity/` | `SKILL.md` (`name`, `description` only), `/context-cache` syntax, `~/.gemini/config/skills` & `.agents/skills` paths (no `openai.yaml`). |
| **Claude Code Bundle** | `platforms/claude/` | `SKILL.md` with Claude-native `allowed-tools` and `effort: low` (on `context-cache`), `/context-cache` syntax, `~/.claude/skills` paths (no `openai.yaml`). |

See [shared/platform-matrix.md](shared/platform-matrix.md) for the exact capability matrix.

---

## Model & Reasoning Selection (Automatic vs. Recommendation)

`token-saver` includes guidance for matching compute depth to task risk and complexity (`low` for simple lookups/typos, `medium` for scoped features/tests, `high` for architecture, auth/migrations, and hard debugging).

We explicitly separate **what platforms do automatically** from **what is only a user recommendation**:

| Platform | Automatic from `SKILL.md`? | Actual Behavior |
| :--- | :---: | :--- |
| **Codex CLI** | **No** | `SKILL.md` advises the user on recommended model / `reasoning_effort`. Automatic pins only exist in CLI flags, `.codex/config.toml`, or `.codex/agents/*.toml`. |
| **Antigravity** | **No** | `SKILL.md` cannot switch the active chat model; it advises the user in UI (and notes `invoke_subagent` `Model` choice when delegating). |
| **Claude Code** | **Partial** (`effort` / `allowed-tools`) | Claude Code natively reads `effort: low` and `allowed-tools` in `context-cache/SKILL.md` frontmatter; `token-saver` preserves your active session model and advises when to switch `/model` or `/effort`. |

---

## Install (Pick One Platform or All)

Use Python 3.10+ with SQLite FTS5 enabled (zero external packages required).

### Windows (PowerShell)
```powershell
# Install for a single platform (global):
.\install.ps1 -Platform codex -Scope global
.\install.ps1 -Platform antigravity -Scope global
.\install.ps1 -Platform claude -Scope global

# Or install into a specific project workspace:
.\install.ps1 -Platform claude -Scope project -ProjectPath "C:\path\to\project"
```

### macOS / Linux (Bash)
```bash
chmod +x install.sh
./install.sh --platform codex --scope global
./install.sh --platform antigravity --scope global
./install.sh --platform claude --scope global

# Project-local install:
./install.sh --platform antigravity --scope project --project /path/to/project
```

### Global Install Destinations
- **Codex CLI:** `~/.agents/skills/{context-cache,token-saver}`
- **Antigravity:** `~/.gemini/config/skills/{context-cache,token-saver}` (workspace: `.agents/skills/`)
- **Claude Code:** `~/.claude/skills/{context-cache,token-saver}` (project: `.claude/skills/`)

---

## Try the Example & CLI Options

```sh
python context-cache/scripts/lookup.py example orbit
python context-cache/scripts/lookup.py example --map find_orbit
```

| Option | What it does |
| :--- | :--- |
| `--map NAME` | Find likely declarations and their line numbers. |
| `--diff` | Show a short summary of the most recent indexed change. |
| `--limit N` | Set the result limit between 1 and 20 (default: 6). |
| `--error LABEL` | Recall a verified fix by its label (`--remember "..."` to store). |
| `--visual LABEL` | Recall a sanitized UI observation (expires after 15 minutes or an indexed change). |
| `--refresh` | Reread source files if timestamps may be unreliable. |
| `--clear` | Delete the local index and stored observations for the selected root. |

---

## Sync, Compatibility Checks & Tests

If you edit `shared/` or `context-cache/scripts/lookup.py`, regenerate and verify all 3 platforms:

```sh
python scripts/sync.py
python scripts/sync.py --check
python scripts/check_compat.py
python tests/test_lookup.py context-cache/scripts/lookup.py
python -m unittest discover -s tests -v
```

[MIT License](LICENSE)

# Codex Context Cache

Find a function, check what changed, or recall a verified fix without repeatedly reading the same source files.

This repository contains two Codex skills. **Context Cache** indexes source lines locally using SQLite full-text search. **Token Saver** guides Codex to reuse existing context and choose a focused lookup when it needs more information.

## Install

Use Python 3.10 or later with SQLite FTS5 enabled. The lookup script uses only the Python standard library.

1. Download or clone this repository.
2. Copy the [context-cache](context-cache) and [token-saver](token-saver) folders into your personal Codex skills directory, such as `~/.agents/skills/`. On Windows, use `$HOME\.agents\skills\` in PowerShell.
3. Start a new Codex chat in your project and try one of these prompts.

> Use $context-cache to find where the app initializes its database.

> Use $token-saver to review my latest changes and summarize the test results.

## Try the example

Run these commands from the repository root. Use `python3` if that is the Python command on your system.

~~~sh
python context-cache/scripts/lookup.py example orbit
python context-cache/scripts/lookup.py example --map find_orbit
~~~

On a fresh cache, the first command reads one file. The second finds the declaration in `orbit.py` and reports `read=0 reused=1` if the file is unchanged. These counters measure source file reads. Token usage depends on the task and the amount of context returned.

## Search your project

Replace `example` with the path to a source directory. Run subsequent queries from the same working directory to reuse the index.

| Option | What it does |
| --- | --- |
| `--map NAME` | Find likely declarations and their line numbers. |
| `--diff` | Show a short summary of the most recent indexed change. Use Git for a complete diff. |
| `--limit N` | Set the result limit between 1 and 20. The default is 6. |
| `--error LABEL` | Recall a verified fix by its label. |
| `--visual LABEL` | Recall a written UI observation for the same view and state. It expires after 15 minutes or an indexed change. |
| `--refresh` | Reread source files if their timestamps may be unreliable. |
| `--clear` | Delete the local index and stored observations for the selected source directory. |

To save a verified fix, supply a short label and a note. Reuse the label to retrieve it.

~~~sh
python context-cache/scripts/lookup.py example --error "missing module" --remember "Running from the repository root fixed the import."
python context-cache/scripts/lookup.py example --error "missing module"
~~~

## Local storage

The index and optional session notes live under `work/context-cache/` in the current working directory. The index contains source excerpts. Choose a narrow source directory, keep credentials and private records out of it, and exclude the cache from version control in each project.

## Run the tests

~~~sh
python tests/test_lookup.py context-cache/scripts/lookup.py
~~~

[MIT License](LICENSE)

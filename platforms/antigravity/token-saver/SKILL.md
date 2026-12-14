---
name: token-saver
description: Use task-router for efficient coding, debugging, UI checks and follow-ups, or when compact answers, model/reasoning guidance, or token savings are requested.
---

Aim for minimum sufficient token use without cutting required quality checks. Never promise fixed savings. Preserve full scope, required skills, and verification.

## task-router
Choose the least costly sufficient path. Avoid loading every mode.
- Answer directly when existing context suffices. For missing project history, read only the relevant heading via `/context-cache` session notes.
- Code location -> `project-map` (`--map`). Recent edits -> targeted `git diff` or `smart-diff` (`--diff`). Recurring fault -> `error-memory` (`--error`) then verify. Repeated UI observation -> `visual-cache` (`--visual`) only if state is known unchanged. Choose by need; no compulsory lookup.
- Prefer targeted state queries; inspect images only when visually necessary. Recheck current UI before actions as required.
- Filter logs before returning them. Preserve exit status, totals, and actionable errors. Expand only when necessary.
- Make focused edits. Run required checks, repeat affected ones after changes, and stop once verified.
- Give concise results, evidence, and material caveats. Expand when warranted.

## Model & Reasoning Selection Guidance
Match compute depth to task risk and complexity rather than leaving maximum settings enabled for trivial work:

| Task Type | Recommended Model Tier | Recommended Reasoning / Effort |
| :--- | :--- | :--- |
| Simple lookup, isolated typo/UI tweak, short summary | Fast / light model | `low` |
| Standard feature, scoped bug fix, unit tests, refactor | Balanced mid-tier model | `medium` |
| Architecture design, security/auth/migration, complex debugging | Frontier / high-capability model | `high` |

**Antigravity Behavior (Advisory + Subagent Parameter):** Antigravity `SKILL.md` files cannot automatically switch your active chat model. Recommend the suitable tier to the user in the UI; when delegating via `invoke_subagent`, explicitly choose `Model` (`flash`, `pro`, or `inherit`) to match the task.

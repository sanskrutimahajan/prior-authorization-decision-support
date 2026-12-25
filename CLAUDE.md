# CLAUDE.md

Instructions for Claude Code in this repository.

## Workflow (mandatory)

- Every task starts with:

  ```bash
  git switch main && git pull && git switch -c <type>/<short-description>
  ```

  Types: `feat`, `fix`, `docs`, `chore`, `test`, `refactor`. Never commit to `main`.
- One task per PR. No stacked PRs.
- Update a branch with `git fetch && git rebase origin/main`, then `git push --force-with-lease`.
  Never merge `main` into a branch. Never force-push `main`.
- Push the branch and open a PR with the template (`.github/pull_request_template.md`).
  The PR title uses Conventional Commits style (e.g. `feat(ai-service): ...`); it becomes the
  squash commit message.
- Before pushing, run locally (in `ai-service/`): `uv run ruff check .`,
  `uv run ruff format --check .`, `uv run mypy` (strict) and `uv run pytest`.
- The PR must pass all CI checks. If CI fails, fix it on the same branch and push again.
  Never ask for review with failing CI.
- Never merge a PR yourself; the owner squash-merges.
- After the owner merges: confirm the PR shows "Merged", then

  ```bash
  git switch main && git pull && git fetch --prune && git branch -D <branch>
  ```

  (`-D` is needed because squash merges are not seen as merged by Git.)

## Working with PLAN.md

- Read the whole of PLAN.md and the existing repo (`README.md`, `ai-builder/`, `data/`, `docs/`, `power-apps/`) before writing any code.
- Work **one task at a time**, in the order listed. After each task, stop, summarize what changed, show test/eval results, and wait for approval before starting the next task.
- Never skip an acceptance criterion. If one can't be met, say so and explain why instead of working around it.
- Before using any SDK (Microsoft Agent Framework, Azure AI Search, Document Intelligence, Presidio, Azure OpenAI), check the current official docs for the API. Don't rely on memory for method names or package versions.
- Ask before creating paid Azure resources or anything that costs money.
- Keep the existing Power Platform app working at every step. The new service is added beside it, not instead of it, until Phase 5.

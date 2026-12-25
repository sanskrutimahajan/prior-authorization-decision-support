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

# Agent Guide

This repository is a bot. It posts a random photograph from the Los Angeles
Public Library's digital collection to Mastodon (mastodon.palewi.re). It is not
a library and is never published to PyPI.

## Read this first: the bot posts publicly

- **Never run `make toot` or `python -m oldlaphotos.toot`.** They post to a real,
  public account. A scheduled GitHub Actions workflow (`.github/workflows/mastodon.yaml`)
  does it every three hours.
- **Never dispatch or trigger that workflow**, and never read, print, or copy the
  `MASTODON_*` secrets.
- Do not change its schedule, its secrets, or what it posts without a person's
  explicit approval. The workflow also commits `oldlaphotos/timestamp.txt` back
  to `main` each run, which keeps the schedule alive; leave that alone.
- Tests must use fakes for Mastodon and for downloads. See `tests/test_toot.py`.

## Repository Structure

- `oldlaphotos/toot.py`: the whole bot. `oldlaphotos/photos.csv` is the catalog (44 MB; do not reformat it).
- `tests/`: tests. `scripts/`: worktree and suppression helpers.
- `pyproject.toml`: dependencies (uv) and tool settings. `uv.lock` is the lock file.
- `.github/workflows/`: `mastodon.yaml` (the scheduled bot), `continuous-deployment.yaml` (checks and tests), CodeQL, Scorecard, skill validation.
- `Makefile`: common commands.

The project is not a package (`[tool.uv] package = false`). It supports Python 3.11 to 3.14.

## Development Workflow

```sh
make bootstrap   # install locked dependencies
make check       # fast, non-mutating lint, format, type, dependency and workflow checks
make verify      # checks plus tests
```

Use `make fix` or `make format` only when changes to source files are intended.
`make hooks` may also modify files. If your shell sets `UV_ENV_FILE` to a file that
does not exist, the `make` targets already cope; never create a `.env` to silence it.

### Lint and type suppressions

`make check` includes `make suppression-check`. It lists every `# noqa`,
`# ty: ignore[...]` and `# type: ignore` comment in the Python files and
compares the list with `scripts/suppression_baseline.json`. It fails when a
suppression is new, or when the baseline lists one that is gone. It never
writes the baseline.

Never add a suppression just to make a check pass. Fix the code first. If a
suppression is truly needed, name the rule and write the reason after it, for
example `# noqa: S603 - fixed argument list`.

To remove entries after cleaning up, run
`uv run python scripts/check_suppression_inventory.py --write-baseline`.
To approve a new suppression, first get a reviewer to agree. Then run
`uv run python scripts/check_suppression_inventory.py --write-baseline --allow-growth`
and commit the baseline in the same pull request, so the diff shows the new
entry.

### Agent skills

Skills are short instruction files that an assistant loads for a particular
job. They live in `.github/skills/<name>/SKILL.md`, and this template ships
two examples: `code-review` and `work-safely`. Run `make link-skills` (also part
of `make bootstrap`) to link `.claude/skills` to that folder so Claude Code
finds them. It is safe to re-run, and it refuses to replace a real
`.claude/skills` folder.

To add a skill, create `.github/skills/<name>/SKILL.md` that starts with a
front matter block holding `name` (the same as the folder name) and
`description` (what it does and when to use it), then plain-language steps.
`tests/test_skills.py` checks this layout, and the Validate agent skills
workflow runs `gh skill publish .github/skills --dry-run`, which publishes
nothing.

## Worktrees and Parallel Agents

Start new work from the remote copy of `main`. Fetch first, then branch from
`origin/main`, then set up the new worktree:

```sh
git fetch origin main
git worktree add -b my-branch ../old-la-photos-my-branch origin/main
cd ../old-la-photos-my-branch
make bootstrap
```

Never branch from local `main`. It goes stale quickly in any repository where
bots or several people merge all day, and a branch cut from it carries old code.

- Edit only the current checkout. Never modify the primary checkout or sibling
  worktrees.
- Avoid broad clean, reset, or delete operations. Do not stop services that may
  be shared with another checkout or agent.
- Do not run `git stash`, `git reset`, `git clean`, or `git checkout -- .` in a
  checkout that another session may be using. The stash list is shared by every
  worktree of a repository, so one agent stashing and popping can briefly
  remove everyone else's uncommitted edits. To set work aside, make a temporary
  WIP commit on your own branch.
- Edit files with the editor tools, not `sed -i`. On macOS, `sed -i` leaves
  backup files such as `file.py-E`. They show up as stray untracked files and
  can break packaging tests. For find-and-replace in a shell, use a tool such
  as `sd`, or a short Python script.
- Give each agent its own worktree.
- When you split work between agents, give each one a list of files it may
  change. Tell it to leave everything else alone, and to stop and report, not
  fix, anything outside its list.
- Agents that share one checkout must not commit. The coordinating session
  runs the checks and makes the commits. Agents that each have their own
  worktree commit on their own branch but do not push. The coordinating session
  brings the branches together (rebase them one on another, or cherry-pick),
  runs `make check` and the full tests on the combined result, and only then
  pushes.
- Coordinate ownership of conflict-prone files such as lockfiles, schemas,
  migrations, snapshots, and generated artifacts.
- Serialize or stack changes that update state which cannot be merged safely.
- Never hand-edit files declared as generated; use their generator.
- `pytest-xdist` runs tests in parallel, but it does not isolate external
  resources across worktrees. Give each worktree separate ports, databases,
  caches, containers, and similar resources when tests use them.

### Finish and clean up

After a pull request merges, remove its worktree and local branch.
`make prune-worktrees` lists what is safe to remove; add `ARGS=--apply` to
remove those, one question at a time. Keep only a handful of worktrees open at
once (about five), because each is a full copy with its own installed packages.
Never delete a worktree that has uncommitted or unpushed work.


## Change Guidelines

- Write Google-style docstrings for every function, including private ones, with
  `Args`, `Returns`, `Raises` and an `Examples` section that passes as a doctest
  (mark ones that cannot run with `# doctest: +SKIP`).
- Use the short type hint forms (`list`, `X | None`).
- Use the configured Ruff and ty checks; do not add duplicate tooling.
- Never commit `.env` files or credentials.

# Contributing

Keep contributions self-contained to `xu-hao/aitextbook`. The repository is a plugin only:
one shared skill (`skills/`), a standing rule (`AGENTS.snippet.md`), and native manifests.
Read the
[contributor instructions](https://github.com/xu-hao/aitextbook/blob/main/AGENTS.md) before
changing tracked content.

## Track and isolate work

Create a GitHub issue first, and develop in a dedicated worktree from `origin/main`.
Replace `N` with the issue number:

```sh
git fetch origin
git worktree add /var/tmp/aitextbook-N -b issue-N-short-description origin/main
python3 -m venv /var/tmp/aitextbook-N-venv
. /var/tmp/aitextbook-N-venv/bin/activate
cd /var/tmp/aitextbook-N
python -m pip install -r requirements-check.txt
```

## Run the complete gate

`claude` and `agy` must be on `PATH`. Where `agc` is available, it takes the resource
claims from `agcoord.toml`:

```sh
agc run --label "aitextbook full check" -- bash scripts/check
```

Otherwise run `bash scripts/check`. It runs three stages:

- `python -m pytest -q`: manifest parity, skill frontmatter, links, the standing rule,
  the worked report's tables recomputed from its own code, rendered math, and validator
  orchestration.
- `python scripts/check-plugins.py`: one version across manifests, strict Claude Code
  validation, Antigravity validation of the checkout, and strict validation of an exact
  temporary payload. The validators run with an empty temporary home, so they install
  nothing and leave your client configuration alone.
- `python -m sphinx -W --keep-going -b html docs docs/_build/html`.

CI runs the first and third stages only, because hosted runners have no agent clients.
Codex manifests are checked structurally; no native Codex installation is claimed.

## Change the worked report

Its tables are tested against the Python block in the same file. If you change the model,
recompute the tables, and check the figures quoted in prose and in `SKILL.md` as well.

## Land

Open a pull request containing `Closes #N`. Land it with
`agc land PR_NUMBER --label "aitextbook #N land"` after the gate and any required
independent review pass.

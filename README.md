# aitextbook

A standing-rule plugin that helps humans understand what the AI is building across
Codex, Claude Code, and Antigravity.

When an agent builds a scheduler, an estimator, a protocol, or an engineering design,
`aitextbook` turns AI-authored math, algorithms, and systems design into clear,
first-principles educational technical reports. It asks the agent to teach how the
mechanism works: what it optimizes, why each term of the formula is there, when it must
not act, and where the model is wrong. Precise terminology stays, and every term is
explained inline with verified examples and numbers computed from the code.

## Install

```sh
# Codex
codex plugin marketplace add xu-hao/aitextbook
codex plugin add aitextbook@aitextbook
```

```sh
# Claude Code
claude plugin marketplace add xu-hao/aitextbook
claude plugin install aitextbook@aitextbook
```

```sh
# Antigravity
agy plugin install https://github.com/xu-hao/aitextbook
```

See [Quickstart](docs/quickstart.md) for invocation, `gardenia` setup, and removal.

## The skill

[technical-reports](skills/technical-reports/SKILL.md) covers the objective function and
tradeoffs, terminology taught inline, first-principles step-by-step derivation, worked
scenarios and corner cases, honest model limits, and verification against the
implementation. Read the [worked report](skills/technical-reports/references/worked-report.md)
for an example.

## Recommended standing rule

Add this to a repository's `AGENTS.md`, or to your host's user-level instructions:

```text
To help humans understand what the AI is building, use the installed `aitextbook`
`technical-reports` skill whenever creating or updating a repository's core
mechanism, algorithm, estimator, scheduler, protocol, engineering design, or
mathematical/statistical model. Maintain a dedicated, first-principles educational
technical report under `docs/` that states the objective function and tradeoffs,
preserves precise terminology while explaining each term inline with verified numeric
examples, and documents worked scenarios, corner cases (including when the mechanism
must *not* trigger), and honest model limits.
```

The same text ships as [AGENTS.snippet.md](AGENTS.snippet.md). It requests the skill; it
grants no release or deployment authority.

## Contribute

Create an issue, work in its own worktree, and run `bash scripts/check`. See
[Contributing](docs/contributing.md), [AGENTS.md](AGENTS.md), and the
[changelog](CHANGELOG.md). The [MIT license](LICENSE) covers the repository.

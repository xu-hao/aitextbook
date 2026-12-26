# paideia

Educational technical reports and clear mathematical, algorithmic, and systems exposition
standards for coding agents (Codex, Claude Code, and Antigravity).

*Paideia* (παιδεία) is the Greek word for education. When an agent builds a scheduler, an
estimator, or a protocol, this plugin asks it to also teach how the mechanism works: what
it optimizes, why each term of the formula is there, when it must not act, and where the
model is wrong. Precise terms stay, and each one is explained with a number.

## Install

```sh
# Codex
codex plugin marketplace add xu-hao/paideia
codex plugin add paideia@paideia
```

```sh
# Claude Code
claude plugin marketplace add xu-hao/paideia
claude plugin install paideia@paideia
```

```sh
# Antigravity
agy plugin install https://github.com/xu-hao/paideia
```

See [Quickstart](docs/quickstart.md) for invocation, `gardenia` setup, and removal.

## The skill

[technical-reports](skills/technical-reports/SKILL.md) covers the objective function and
tradeoffs, terminology taught inline, step-by-step derivation, worked scenarios and corner
cases, honest model limits, and verification against the implementation. Read the
[worked report](skills/technical-reports/references/worked-report.md) for an example.

## Recommended standing rule

Add this to a repository's `AGENTS.md`, or to your host's user-level instructions:

```text
Use the installed `paideia` `technical-reports` skill whenever creating or updating a
repository's core mechanism, algorithm, estimator, scheduler, protocol, or
mathematical/statistical model: maintain a dedicated educational technical report under
`docs/` that states the objective function and tradeoffs, preserves every precise
technical term while explaining each term inline in plain engineering language with
concrete numeric examples, and documents worked scenarios, corner cases (including when
the mechanism must *not* trigger), and honest model limits.
```

The same text ships as [AGENTS.snippet.md](AGENTS.snippet.md). It requests the skill; it
grants no release or deployment authority.

## Contribute

Create an issue, work in its own worktree, and run `bash scripts/check`. See
[Contributing](docs/contributing.md), [AGENTS.md](AGENTS.md), and the
[changelog](CHANGELOG.md). The [MIT license](LICENSE) covers the repository.

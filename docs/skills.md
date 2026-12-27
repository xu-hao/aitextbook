# Skill and native packaging

## technical-reports

[technical-reports](https://github.com/xu-hao/aitextbook/blob/main/skills/technical-reports/SKILL.md)
helps humans understand what the AI is building: it applies when an agent creates or
updates a mechanism, algorithm, estimator, scheduler, protocol, engineering design, or
mathematical or statistical model, or is asked to explain one. It asks for a
first-principles report under `docs/` that:

1. states the objective function, tradeoffs, and assumptions first;
2. keeps every precise term and teaches it inline with intuition and a verified numeric
   example at first use;
3. derives each formula from the smallest case, and shows what breaks without each term;
4. works healthy, failure, noise, recovery, cold-start, and must-not-activate scenarios;
5. lists where reality differs from the model and what bounds the damage; and
6. computes its numbers from the implementation, links the report, and checks that it
   renders.

It is not meant for plain wiring, configuration reference, or fixes that change no
behavior. The [worked report](worked-example.md), also shipped with the skill as
[a progressive reference](https://github.com/xu-hao/aitextbook/blob/main/skills/technical-reports/references/worked-report.md),
applies all six to a merge-gate batching decision.

## One payload, three wrappers

| Host | Metadata | Shared content |
| --- | --- | --- |
| Codex | `plugin.json` and `.agents/plugins/marketplace.json` | `skills/*/SKILL.md` |
| Claude Code | `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` | `skills/*/SKILL.md` |
| Antigravity | `.antigravity-plugin/plugin.json` | `skills/*/SKILL.md` |

Every host loads the same skill folder, so there are no per-host copies. The plugin ships
no hooks and no runtime. `CLAUDE.md` is a symlink to the contributor instructions in
`AGENTS.md`, not part of the plugin. The manifests share one name and release version.

The formats follow the
[Codex plugin guide](https://developers.openai.com/plugins/build/plugins),
[Claude Code plugin reference](https://code.claude.com/docs/en/plugins-reference),
and [Antigravity plugin guide](https://antigravity.google/docs/build-plugins).

## Boundaries

The skill is written guidance. Installation does not guarantee that an agent invokes it;
use the standing rule in [Quickstart](quickstart.md). It grants no permission to release
or deploy, and it cannot make a number true: a report is only as verified as the checks
its author ran.

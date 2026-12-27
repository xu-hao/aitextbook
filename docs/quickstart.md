# Quickstart

Use a current Codex, Claude Code, or Antigravity client with plugin support. No Python
install is needed to use the skill.

## Install in your host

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

For a source checkout, replace `xu-hao/aitextbook` with the checkout path in marketplace
registration; Antigravity accepts that directory directly. Reopen the agent if the skill
is not visible.

## Request a report

Ask for ordinary work, such as "Explain how the retry scheduler picks its delay" or
"Change the estimator to forget old results". To name the skill directly:

| Host | Command |
| --- | --- |
| Codex | `$technical-reports` |
| Claude Code | `/aitextbook:technical-reports` |
| Antigravity | `/technical-reports` |

## Add the standing rule

Installing makes the skill available. The standing rule, shipped as the plugin's
`AGENTS.snippet.md`, instructs the agent to help humans understand what the AI is building
by writing educational technical reports with it:

```{literalinclude} ../AGENTS.snippet.md
:language: text
```

### One repository

Paste the rule into the repository's `AGENTS.md`, or your host's project instruction
file.

With [gardenia](https://github.com/xu-hao/gardenia), register the plugin once in the host
configuration, `${XDG_CONFIG_HOME:-~/.config}/gardenia/config.toml`:

```toml
[[plugins]]
name = "aitextbook"
source = "git@github.com:xu-hao/aitextbook.git"
clients = ["codex", "claude", "agy"]
```

Run `gardenia host setup` to install the registered plugin, because `repo init` reads the
rule from the installed copy. Then add `aitextbook` to the `tools` list in the repository's
`gardenia.toml`, keeping the names already there, and run `gardenia repo init`:

```toml
tools = ["agrein", "agroute", "agcoord", "aitextbook"]
```

### Every repository on a host

The rule does not depend on anything in a particular repository, so it can also live in
your user-level instructions. If your `gardenia` version supports host-scoped snippets,
enable them for `aitextbook` there. Otherwise, paste the rule into the host's user-level
instruction file yourself. Use one of the two places, per repository or per host, so the
rule is not loaded twice.

## Inspect and remove

```sh
codex plugin list
claude plugin list
agy plugin list
```

```sh
codex plugin remove aitextbook@aitextbook
claude plugin uninstall aitextbook@aitextbook
agy plugin uninstall aitextbook
```

Clients own updates and caches. Remove the standing rule where you added it.

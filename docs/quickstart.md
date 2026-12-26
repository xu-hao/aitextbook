# Quickstart

Use a current Codex, Claude Code, or Antigravity client with plugin support. No Python
install is needed to use the skill.

## Install in your host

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

For a source checkout, replace `xu-hao/paideia` with the checkout path in marketplace
registration; Antigravity accepts that directory directly. Reopen the agent if the skill
is not visible.

## Request a report

Ask for ordinary work, such as "Explain how the retry scheduler picks its delay" or
"Change the estimator to forget old results". To name the skill directly:

| Host | Command |
| --- | --- |
| Codex | `$technical-reports` |
| Claude Code | `/paideia:technical-reports` |
| Antigravity | `/technical-reports` |

## Add the standing rule

Installing makes the skill available. The standing rule, shipped as the plugin's
`AGENTS.snippet.md`, asks the agent to use it:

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
name = "paideia"
source = "git@github.com:xu-hao/paideia.git"
clients = ["codex", "claude", "agy"]
```

Run `gardenia host setup` to install the registered plugin, because `repo init` reads the
rule from the installed copy. Then add `paideia` to the `tools` list in the repository's
`gardenia.toml`, keeping the names already there, and run `gardenia repo init`:

```toml
tools = ["agrein", "agroute", "agcoord", "paideia"]
```

### Every repository on a host

The rule does not depend on anything in a particular repository, so it can also live in
your user-level instructions. If your `gardenia` version supports host-scoped snippets,
enable them for `paideia` there. Otherwise, paste the rule into the host's user-level
instruction file yourself. Use one of the two places, per repository or per host, so the
rule is not loaded twice.

## Inspect and remove

```sh
codex plugin list
claude plugin list
agy plugin list
```

```sh
codex plugin remove paideia@paideia
claude plugin uninstall paideia@paideia
agy plugin uninstall paideia
```

Clients own updates and caches. Remove the standing rule where you added it.

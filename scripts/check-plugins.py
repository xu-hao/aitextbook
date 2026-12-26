"""Read-only native validation of the checkout and an exact disposable payload."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SKILL_COUNT = 1
# The plugin ships no runtime hooks, so Antigravity must report none.
HOOK_COUNT = 0
MANIFESTS = ("plugin.json", ".claude-plugin/plugin.json", ".antigravity-plugin/plugin.json")
# Every client and XDG location a validator could read or write.
HOME_VARIABLES = {
    "HOME": "",
    "CLAUDE_CONFIG_DIR": ".claude",
    "CODEX_HOME": ".codex",
    "XDG_CACHE_HOME": ".cache",
    "XDG_CONFIG_HOME": ".config",
    "XDG_DATA_HOME": ".local/share",
    "XDG_STATE_HOME": ".local/state",
}


def run(env, *command):
    print("$ " + " ".join(map(str, command)), flush=True)
    result = subprocess.run(
        command, cwd=ROOT, env=env, text=True, capture_output=True, timeout=60
    )
    print(result.stdout, flush=True)
    if result.stderr:
        print(result.stderr, flush=True)
    result.check_returncode()
    return result.stdout


def plugin_version():
    # The release version lives only in the manifests, so they must all agree.
    versions = {
        manifest: json.loads((ROOT / manifest).read_text(encoding="utf-8"))["version"]
        for manifest in MANIFESTS
    }
    if len(set(versions.values())) != 1:
        raise ValueError(f"Plugin manifest versions disagree: {versions}")
    return versions[MANIFESTS[0]]


def validate_agy(env, path, *, strict=False):
    flags = ("--strict", "--json") if strict else ("--json",)
    report = json.loads(run(env, "agy", "plugin", "validate", str(path), *flags))
    # Fail closed even if a client returns exit zero with error findings.
    forbidden = {"error", "warning"} if strict else {"error"}
    if any(finding["severity"] in forbidden for finding in report["findings"]):
        raise ValueError(f"Antigravity reported rejected findings for {path}")
    for component, expected in (("skills", SKILL_COUNT), ("hooks", HOOK_COUNT)):
        count = report["components"][component]
        if type(count) is not int or count != expected:
            raise ValueError(f"Expected {expected} {component} in {path}, got {count!r}")


def main():
    version = plugin_version()
    print(f"Verified {len(MANIFESTS)} plugin manifests at version {version}", flush=True)
    with tempfile.TemporaryDirectory(prefix=f"{ROOT.name}-native-plugin-") as directory:
        # Validators get an empty home, so the real client configuration stays untouched.
        home = Path(directory) / "home"
        home.mkdir()
        env = {**os.environ, **{name: str(home / sub) for name, sub in HOME_VARIABLES.items()}}
        run(env, "claude", "plugin", "validate", str(ROOT), "--strict")
        validate_agy(env, ROOT)

        # The checkout includes portable metadata and contributor instructions that
        # Antigravity intentionally ignores. Check its exact host payload strictly.
        # Copy only these paths: CLAUDE.md -> AGENTS.md stays untouched in the
        # checkout and is never copied as a dangling symlink into the host payload.
        payload = Path(directory) / "payload"
        payload.mkdir()
        shutil.copytree(ROOT / ".antigravity-plugin", payload / ".antigravity-plugin")
        shutil.copytree(ROOT / "skills", payload / "skills")
        shutil.copy2(ROOT / "AGENTS.snippet.md", payload / "AGENTS.snippet.md")
        validate_agy(env, payload, strict=True)
    print("Verified Claude manifests and Antigravity checkout/exact payload; no installs")


if __name__ == "__main__":
    main()

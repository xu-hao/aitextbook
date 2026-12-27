"""Observable package contracts, documented numbers, and native-validator orchestration."""

import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from markdown_it import MarkdownIt
import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SKILLS = {"technical-reports"}
MANIFESTS = ("plugin.json", ".claude-plugin/plugin.json", ".antigravity-plugin/plugin.json")
REPOSITORY = "https://github.com/xu-hao/aitextbook"
CHECK_DEPENDENCIES = {"pytest", "pyyaml", "markdown-it-py", "sphinx", "myst-parser", "furo"}
SKILL_DOCS = sorted((ROOT / "skills").rglob("*.md"))
DOCS = [ROOT / name for name in ("README.md", "CHANGELOG.md")] + sorted((ROOT / "docs").glob("*.md"))
SNIPPET = ROOT / "AGENTS.snippet.md"
WORKED_REPORT = ROOT / "skills" / "technical-reports" / "references" / "worked-report.md"


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def json_keys(node):
    """Yield every object key in a parsed JSON document."""
    if isinstance(node, dict):
        for key, value in node.items():
            yield key
            yield from json_keys(value)
    elif isinstance(node, list):
        for value in node:
            yield from json_keys(value)


@pytest.mark.parametrize("manifest", MANIFESTS)
def test_manifest_contract(manifest):
    data = load_json(ROOT / manifest)
    assert data["name"] == "aitextbook"
    assert re.fullmatch(r"\d+\.\d+\.\d+", data["version"])
    assert isinstance(data["description"], str) and data["description"].strip()
    assert data["author"] == {"name": "aitextbook contributors"}
    assert data["repository"] == REPOSITORY
    # All hosts use their default skills/ discovery, with no divergent override.
    allowed = {"name", "version", "description", "author", "repository"}
    if manifest == "plugin.json":
        assert data["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
        allowed.add("$schema")
    elif manifest.startswith(".antigravity-plugin/"):
        assert data["$schema"] == "https://antigravity.google/schemas/v1/plugin.json"
        assert data["displayName"] == "aitextbook"
        allowed.update(("$schema", "displayName"))
    assert set(data) == allowed


def test_manifests_declare_one_release_version_with_a_changelog_section():
    versions = {manifest: load_json(ROOT / manifest)["version"] for manifest in MANIFESTS}
    assert len(set(versions.values())) == 1, versions
    headings = re.findall(r"(?m)^## (\d+\.\d+\.\d+)\b", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
    assert headings[0] == versions["plugin.json"]


def test_sphinx_release_is_read_from_the_manifest():
    conf = runpy.run_path(str(ROOT / "docs" / "conf.py"))
    manifest = load_json(ROOT / ".claude-plugin" / "plugin.json")
    assert conf["project"] == manifest["name"]
    assert conf["author"] == manifest["author"]["name"]
    assert conf["release"] == manifest["version"]


def test_manifests_declare_no_hooks_or_commands():
    manifests = [
        ROOT / "plugin.json",
        *sorted((ROOT / ".claude-plugin").glob("*.json")),
        *sorted((ROOT / ".antigravity-plugin").glob("*.json")),
        *sorted((ROOT / ".agents").rglob("*.json")),
    ]
    for path in manifests:
        assert not set(json_keys(load_json(path))) & {"hooks", "command"}, path
    assert not (ROOT / "hooks").exists() and not (ROOT / "hooks.json").exists()


def test_check_dependencies_are_declared_for_a_fresh_virtualenv():
    lines = (ROOT / "requirements-check.txt").read_text(encoding="utf-8").splitlines()
    lines = [line.split("#", 1)[0].strip() for line in lines]
    names = {re.split(r"[<>=!~\[ ;]", line, maxsplit=1)[0].lower() for line in lines if line}
    assert names == CHECK_DEPENDENCIES
    readthedocs = yaml.safe_load((ROOT / ".readthedocs.yaml").read_text(encoding="utf-8"))
    assert readthedocs["python"]["install"] == [{"requirements": "requirements-check.txt"}]


@pytest.mark.parametrize("host", ("codex", "claude", "antigravity"))
def test_host_discovers_identical_shared_skills(host):
    plugin_root = ROOT
    if host in {"codex", "claude"}:
        marketplace_path = (
            ".agents/plugins/marketplace.json" if host == "codex"
            else ".claude-plugin/marketplace.json"
        )
        marketplace = load_json(ROOT / marketplace_path)
        assert marketplace["name"] == "aitextbook"
        (entry,) = marketplace["plugins"]
        assert entry["name"] == "aitextbook"
        if host == "codex":
            assert entry["source"] == {"source": "local", "path": "./"}
            assert entry["policy"] == {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}
            assert entry["category"] == "Productivity"
            source = entry["source"]["path"]
        else:
            assert marketplace["owner"] == {"name": "aitextbook contributors"}
            assert isinstance(marketplace["description"], str) and marketplace["description"].strip()
            assert isinstance(entry["description"], str) and entry["description"].strip()
            source = entry["source"]
        plugin_root = (ROOT / source).resolve()
    assert plugin_root == ROOT
    assert {path.parent.name for path in (plugin_root / "skills").glob("*/SKILL.md")} == SKILLS
    assert {path.name for path in (plugin_root / "skills").iterdir()} == SKILLS


@pytest.mark.parametrize("skill", sorted(SKILLS))
def test_skill_frontmatter_is_native_yaml(skill):
    text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    opening, frontmatter, body = text.split("---", 2)
    assert not opening
    metadata = yaml.safe_load(frontmatter)
    assert set(metadata) == {"name", "description"}
    assert metadata["name"] == skill
    assert 0 < len(metadata["description"].strip()) <= 1024
    assert body.strip()


def link_targets(document):
    """Parse actual Markdown links, avoiding false positives from code examples."""
    for token in MarkdownIt().parse(document.read_text(encoding="utf-8")):
        for child in token.children or ():
            target = child.attrGet("href") if child.type == "link_open" else None
            if child.type == "image":
                target = child.attrGet("src")
            if target:
                yield target


def relative_targets(document):
    for target in link_targets(document):
        parsed = urlsplit(target)
        if not parsed.scheme and not parsed.netloc and parsed.path:
            yield (document.parent / unquote(parsed.path)).resolve()


@pytest.mark.parametrize("document", SKILL_DOCS + DOCS, ids=lambda path: str(path.relative_to(ROOT)))
def test_relative_and_repository_links_resolve(document):
    for target in relative_targets(document):
        assert target.is_relative_to(ROOT), f"Link escapes package: {target}"
        assert target.is_file(), f"Broken link from {document} to {target}"
    blob = f"{REPOSITORY}/blob/main/"
    for target in link_targets(document):
        if target.startswith(blob):
            path = ROOT / unquote(urlsplit(target[len(blob):]).path)
            assert path.is_file(), f"Broken repository link from {document} to {target}"


def test_skill_references_are_reachable_from_the_skill():
    folder = ROOT / "skills" / "technical-reports"
    references = set(folder.glob("references/*.md"))
    assert references and references <= set(relative_targets(folder / "SKILL.md"))


def test_documentation_names_no_home_directory_paths():
    for document in SKILL_DOCS + DOCS + [SNIPPET, ROOT / "AGENTS.md"]:
        assert not re.search(r"(/home|/Users)/\w", document.read_text(encoding="utf-8")), document


def test_markdown_link_check_observes_missing_files_and_ignores_code(tmp_path):
    document = tmp_path / "SKILL.md"
    document.write_text("[Missing](references/not%20here.md)\n\n```text\n[x](fake.md)\n```\n")
    targets = list(relative_targets(document))
    assert targets == [tmp_path / "references" / "not here.md"]
    assert not targets[0].exists()


def fences(document, info):
    tokens = MarkdownIt().parse(document.read_text(encoding="utf-8"))
    return [token for token in tokens if token.type == "fence" and token.info == info]


def test_agents_snippet_is_concise_unmarked_and_matches_readme():
    assert SNIPPET.is_file() and not SNIPPET.is_symlink()
    raw = SNIPPET.read_bytes()
    text = raw.decode("utf-8")
    assert text.strip()
    assert text.endswith("\n") and not text.startswith(("\n", " "))
    assert len(text.splitlines()) <= 10 and len(raw) <= 800
    # No marker tags: the managing tool adds its own delimiters when it stamps the body.
    assert "<!--" not in text and "-->" not in text
    (readme,) = fences(ROOT / "README.md", "text")
    assert readme.content.encode("utf-8") == raw


def test_quickstart_includes_canonical_agents_snippet():
    quickstart = ROOT / "docs" / "quickstart.md"
    (include,) = fences(quickstart, "{literalinclude} ../AGENTS.snippet.md")
    assert include.content == ":language: text\n"


def test_contributor_symlink_resolves_to_canonical_instructions():
    link = ROOT / "CLAUDE.md"
    assert link.is_symlink()
    assert link.readlink() == Path("AGENTS.md")


# The worked report must not carry hand-computed numbers: recompute every table it prints
# from the implementation block it ships.


@pytest.fixture(scope="module")
def model():
    (block,) = fences(WORKED_REPORT, "python")
    namespace = {}
    exec(compile(block.content, str(WORKED_REPORT), "exec"), namespace)
    return namespace


def report_tables():
    tables, row = {}, None
    rows = []
    for token in MarkdownIt().enable("table").parse(WORKED_REPORT.read_text(encoding="utf-8")):
        if token.type == "table_open":
            rows = []
        elif token.type == "tr_open":
            row = []
        elif token.type == "inline" and row is not None:
            row.append(token.content.replace("`", ""))
        elif token.type == "tr_close":
            rows.append(row)
            row = None
        elif token.type == "table_close":
            tables[tuple(rows[0])] = rows[1:]
    return tables


def outcomes(text):
    assert set(text) <= {"P", "F"}, text
    return [int(letter == "F") for letter in text]


def decision(model, history, **options):
    return "yes" if model["should_batch"](history, **options) else "no"


def estimate_row(model, history):
    return [f"{model['estimate'](history):.3f}", decision(model, history)]


def expected_runs_row(model, row):
    p = float(row[0])
    with_deduction = model["expected_runs"](p)
    return [row[0], f"{with_deduction:.3f}", f"{model['expected_runs'](p, deduce=False):.3f}",
            "2", "yes" if with_deduction < 2 else "no"]


def constant_row(model, row):
    keep = 0.5 ** (1 / 10)
    threshold_without_deduction = 1 - 0.5 ** 0.5
    assert model["expected_runs"](threshold_without_deduction, deduce=False) == pytest.approx(2)
    assert model["expected_runs"](model["THRESHOLD"]) == pytest.approx(2)
    settled = model["estimate"]([0] * 2000)
    values = {
        "Batching threshold with deduction": f"{model['THRESHOLD']:.3f}",
        "Batching threshold running both": f"{threshold_without_deduction:.3f}",
        "Total-weight asymptote, half-life 10": f"{1 / (1 - keep):.2f}",
        "Kish effective sample size at that asymptote": f"{(1 + keep) / (1 - keep):.2f}",
        "Lowest reachable estimate, half-life 10": f"{settled:.3f}",
    }
    return [row[0], values[row[0]]]


def history_row(model, row):
    history = [] if row[0] == "(empty)" else outcomes(row[0])
    return [row[0], *estimate_row(model, history)]


def onset_row(model, row):
    return [row[0], *estimate_row(model, [0] * 100 + [1] * int(row[0]))]


def recovery_row(model, row):
    return [row[0], *estimate_row(model, [0] * 100 + [1] * 20 + [0] * int(row[0]))]


def pattern_row(model, row):
    pattern = outcomes(row[0])
    cycle = [pattern * 200 + pattern[: length + 1] for length in range(len(pattern))]
    estimates = [model["estimate"](history) for history in cycle]
    (answer,) = {decision(model, history) for history in cycle}
    return [row[0], f"{min(estimates):.3f}", f"{max(estimates):.3f}", answer]


def half_life_row(model, row):
    half_life = None if row[0] == "none" else int(row[0])
    healthy = [0] * 100
    failures = 0
    while model["should_batch"](healthy + [1] * failures, half_life=half_life):
        failures += 1
    passes = 0
    while not model["should_batch"](healthy + [1] * failures + [0] * passes, half_life=half_life):
        passes += 1
    return [row[0], f"{model['estimate'](healthy, half_life):.3f}", str(failures), str(passes)]


TABLES = {
    ("p", "Expected runs, with deduction", "Expected runs, run both", "One at a time", "Batch two?"):
        expected_runs_row,
    ("Quantity", "Value"): constant_row,
    ("History", "Estimate", "Batch two?"): history_row,
    ("Consecutive failures", "Estimate", "Batch two?"): onset_row,
    ("Passes after the failures", "Estimate", "Batch two?"): recovery_row,
    ("Repeating pattern", "Lowest estimate", "Highest estimate", "Batch two?"): pattern_row,
    ("Half-life", "Estimate after 100 passes", "Failures that stop batching", "Passes to resume then"):
        half_life_row,
}
# Prose only, with no computed columns.
PROSE_TABLES = {("Reality gap", "What goes wrong", "What bounds it")}


def test_worked_report_has_no_unverified_table():
    assert set(report_tables()) == set(TABLES) | PROSE_TABLES


@pytest.mark.parametrize("header", sorted(TABLES), ids=lambda header: header[0])
def test_worked_report_table_matches_its_implementation(model, header):
    rows = report_tables()[header]
    assert rows
    assert rows == [TABLES[header](model, row) for row in rows]


def test_worked_mechanism_does_not_activate_with_one_waiting_change(model):
    healthy = [0] * 100
    assert model["should_batch"](healthy)
    assert not model["should_batch"](healthy, waiting=1)


def test_docs_render_the_worked_report_math(tmp_path):
    # A myst build without dollarmath succeeds and prints raw dollar signs, so look at the page.
    subprocess.run(
        [sys.executable, "-m", "sphinx", "-q", "-W", "-b", "html", "-d", str(tmp_path / "doctrees"),
         str(ROOT / "docs"), str(tmp_path / "html")],
        check=True, capture_output=True, text=True, timeout=120,
    )
    page = (tmp_path / "html" / "worked-example.html").read_text(encoding="utf-8")
    article = page.split("<article", 1)[1].split("</article>", 1)[0]
    assert 'class="math notranslate' in article
    assert "$" not in article


FAKE_CLIENT = '''#!/usr/bin/env python3
import json
import os
from pathlib import Path
import sys

host = Path(sys.argv[0]).name
args = sys.argv[1:]
root = Path(args[2])
strict = "--strict" in args
with open(os.environ["AITEXTBOOK_TEST_LOG"], "a") as log:
    homes = {name: os.environ.get(name) for name in (
        "HOME", "CLAUDE_CONFIG_DIR", "CODEX_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME",
        "XDG_STATE_HOME", "XDG_CACHE_HOME")}
    log.write(json.dumps({"host": host, "args": args, "homes": homes}) + "\\n")
case = os.environ["AITEXTBOOK_TEST_CASE"]
if host == "claude":
    assert args == ["plugin", "validate", str(root), "--strict"]
    assert (root / ".claude-plugin" / "marketplace.json").is_file()
    sys.exit(9 if case == "claude-exit" else 0)
assert args[:2] == ["plugin", "validate"]
assert args[-1] == "--json"
if strict:
    assert {p.name for p in root.iterdir()} == {".antigravity-plugin", "skills", "AGENTS.snippet.md"}
    assert (root / "AGENTS.snippet.md").read_bytes() == (Path.cwd() / "AGENTS.snippet.md").read_bytes()
    assert (root / ".antigravity-plugin" / "plugin.json").is_file()
    assert {p.parent.name for p in root.glob("skills/*/SKILL.md")} == {"technical-reports"}
    assert (root / "skills" / "technical-reports" / "references" / "worked-report.md").is_file()
    if case == "strict-exit":
        sys.exit(8)
elif case == "checkout-exit":
    sys.exit(7)
if case == "invalid-json":
    print("invalid JSON")
    sys.exit(0)
findings = [] if strict else [{"severity": "warning", "message": "ignored contributor file"}]
if case == "checkout-error" and not strict:
    findings = [{"severity": "error", "message": "rejected skill"}]
if case == "strict-warning" and strict:
    findings = [{"severity": "warning", "message": "ignored payload field"}]
if case == "strict-error" and strict:
    findings = [{"severity": "error", "message": "rejected payload"}]
count = 1
if (case == "checkout-count" and not strict) or (case == "strict-count" and strict):
    count = 0
hooks_count = 0
if (case == "checkout-hooks-count" and not strict) or (case == "strict-hooks-count" and strict):
    hooks_count = 1
print(json.dumps({"components": {"skills": count, "hooks": hooks_count}, "findings": findings}))
'''


@pytest.fixture
def native_check(tmp_path):
    # Use a disposable package with the real instruction symlink and script.
    package = tmp_path / "aitextbook-test-package"
    package.mkdir()
    for folder in ("skills", ".agents", ".claude-plugin", ".antigravity-plugin", "scripts"):
        shutil.copytree(ROOT / folder, package / folder)
    for file in ("plugin.json", "AGENTS.md", "AGENTS.snippet.md"):
        shutil.copy2(ROOT / file, package / file)
    (package / "CLAUDE.md").symlink_to("AGENTS.md")
    binaries = tmp_path / "bin"
    binaries.mkdir()
    for host in ("claude", "agy"):
        binary = binaries / host
        binary.write_text(FAKE_CLIENT)
        binary.chmod(0o755)
    log = tmp_path / "native-calls.jsonl"

    def run(case, *, without=(), edit=None):
        for name in without:
            (package / name).unlink()
        if edit is not None:
            edit(package)
        env = {
            **os.environ,
            "PATH": str(binaries) + os.pathsep + os.environ["PATH"],
            "TMPDIR": str(tmp_path),
            "AITEXTBOOK_TEST_LOG": str(log),
            "AITEXTBOOK_TEST_CASE": case,
        }
        result = subprocess.run(
            [sys.executable, str(package / "scripts" / "check-plugins.py")],
            cwd=package, env=env, capture_output=True, text=True, timeout=30,
        )
        calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
        # Validation must never rewrite the checkout or leave a temporary payload or home.
        assert (package / "CLAUDE.md").is_symlink()
        assert (package / "CLAUDE.md").read_bytes() == (ROOT / "AGENTS.md").read_bytes()
        assert not list(tmp_path.glob("aitextbook-test-package-native-plugin-*"))
        return result, calls

    return run


def test_native_check_runs_all_hosts_with_disposable_homes(native_check, tmp_path):
    result, calls = native_check("success")
    assert result.returncode == 0, result.stdout + result.stderr
    assert [call["host"] for call in calls] == ["claude", "agy", "agy"]
    assert "--strict" not in calls[1]["args"]
    assert "--strict" in calls[2]["args"]
    assert not Path(calls[2]["args"][2]).exists()
    for call in calls:
        for name, value in call["homes"].items():
            assert value and Path(value).is_relative_to(tmp_path), name
            assert not Path(value).exists(), f"{name} was left behind"


@pytest.mark.parametrize("case,call_count", [
    ("claude-exit", 1), ("checkout-exit", 2), ("checkout-error", 2),
    ("checkout-count", 2), ("checkout-hooks-count", 2), ("invalid-json", 2),
    ("strict-exit", 3), ("strict-warning", 3), ("strict-error", 3),
    ("strict-count", 3), ("strict-hooks-count", 3),
])
def test_native_check_rejects_failed_or_inconsistent_validations(native_check, case, call_count):
    result, calls = native_check(case)
    assert result.returncode != 0
    assert len(calls) == call_count


def test_native_check_rejects_disagreeing_manifest_versions(native_check):
    def disagree(package):
        manifest = package / ".antigravity-plugin" / "plugin.json"
        data = load_json(manifest)
        data["version"] = "9.9.9"
        manifest.write_text(json.dumps(data), encoding="utf-8")

    result, calls = native_check("success", edit=disagree)
    assert result.returncode != 0
    assert "disagree" in result.stderr
    # The version check runs before any host validator is invoked.
    assert calls == []


def test_native_check_fails_without_strict_payload_file_before_strict_validation(native_check):
    result, calls = native_check("success", without=("AGENTS.snippet.md",))
    assert result.returncode != 0
    assert "AGENTS.snippet.md" in result.stderr
    assert [call["host"] for call in calls] == ["claude", "agy"]


def test_no_host_specific_skill_copies():
    canonical = {path.read_bytes() for path in SKILL_DOCS}
    for host_root in (".claude-plugin", ".antigravity-plugin", ".agents"):
        for path in (ROOT / host_root).rglob("*"):
            assert path.name != "skills", f"Duplicate host skill tree: {path}"
            if path.is_file():
                assert path.name != "SKILL.md", f"Duplicate host skill entry: {path}"
                assert path.read_bytes() not in canonical, f"Duplicate host skill copy: {path}"


def test_check_executes_every_required_stage(tmp_path):
    python = tmp_path / "python"
    python.write_text(
        f"#!{sys.executable}\nimport json, os, sys\n"
        "with open(os.environ['CHECK_CALLS'], 'a') as log:\n"
        "    log.write(json.dumps(sys.argv[1:]) + '\\n')\n"
    )
    python.chmod(0o755)
    log = tmp_path / "calls.jsonl"
    subprocess.run(["bash", str(ROOT / "scripts/check")], check=True, env={
        **os.environ, "PATH": str(tmp_path) + os.pathsep + os.environ["PATH"], "CHECK_CALLS": str(log),
    }, capture_output=True, text=True)
    assert [json.loads(line) for line in log.read_text().splitlines()] == [
        ["-m", "pytest", "-q"],
        ["scripts/check-plugins.py"],
        ["-m", "sphinx", "-W", "--keep-going", "-b", "html", "docs", "docs/_build/html"],
    ]

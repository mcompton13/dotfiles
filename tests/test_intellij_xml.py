"""Tests for the IntelliJ settings modify scripts and XML normalization."""

import importlib.util
import os
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from types import ModuleType

import pytest
from intellij_settings import Document, tool_paths
from intellij_settings.errors import SettingsError
from intellij_settings.modify_xml import load
from lxml import etree

REPO_ROOT = Path(__file__).resolve().parents[1]
TOOLS_DIR = REPO_ROOT / "tools"
MODIFIER_DIR = (
    REPO_ROOT / "dotfiles/Library/private_Application Support/JetBrains/IntelliJIdea2026.3/options"
)
GOLDEN_DIR = REPO_ROOT / "tests/golden"
SAMPLE_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<!-- before -->
<?settings preserve?>
<application>
  <!-- Keep unrelated data. -->
  <component name="Unrelated"><option name="existing" value="yes"/></component>
  <component name="RunnerLayoutSettings">
    <runner id="Debug">
      <ViewImpl><option name="ID" value="ExistingView"/></ViewImpl>
    </runner>
  </component>
</application>
<!-- after -->
"""


def test_empty_input_loads_application() -> None:
    document = load(BytesIO(b" \n\t"))
    output = to_bytes(document)

    assert b"<?xml version=" in output


def test_load_preserves_comments_and_processing_instructions() -> None:
    document = load(BytesIO(SAMPLE_XML))
    output = to_bytes(document)

    assert b"<!-- before -->" in output
    assert b"<?settings preserve?>" in output
    assert b"<!-- after -->" in output
    assert etree.fromstring(output).tag == "application"


def test_load_rejects_malformed_xml_and_unexpected_root() -> None:
    malformed = BytesIO(b"<application>")
    with pytest.raises(SettingsError, match="not well-formed XML"):
        load(malformed)

    unexpected_node = BytesIO(b"<project/>")
    with pytest.raises(SettingsError, match="expected <application>"):
        load(unexpected_node)


def test_component_option_and_map_updates_are_unique_and_overwrite_values() -> None:
    document = load(BytesIO(b"<application/>"))
    document.set_component_option("EditorSettings", "lineNumbers", "true")
    document.set_component_option("EditorSettings", "lineNumbers", "false")
    document.ensure_map_entry("EditorSettings", "widgets", "Memory", "true")
    document.ensure_map_entry("EditorSettings", "widgets", "Memory", "false")

    component = document.ensure_component("EditorSettings")
    assert [option.get("value") for option in component.findall("option[@name='lineNumbers']")] == [
        "false"
    ]
    entries = component.findall("option[@name='widgets']/map/entry[@key='Memory']")
    assert len(entries) == 1
    assert entries[0].get("value") == "false"


def test_ambiguous_component_and_option_matches_fail() -> None:
    duplicate_components = load(
        BytesIO(
            b'<application><component name="EditorSettings"/>'
            b'<component name="EditorSettings"/></application>'
        )
    )
    with pytest.raises(SettingsError, match="ambiguous component"):
        duplicate_components.ensure_component("EditorSettings")

    duplicate_options = load(
        BytesIO(
            b'<application><component name="EditorSettings"><option name="lineNumbers"/>'
            b'<option name="lineNumbers"/></component></application>'
        )
    )
    with pytest.raises(SettingsError, match="ambiguous option"):
        duplicate_options.set_component_option("EditorSettings", "lineNumbers", "true")


def test_restore_default_component_option_removes_override_without_creating_component() -> None:
    document = load(
        BytesIO(
            b'<application><component name="EditorSettings"><option name="lineNumbers" '
            b'value="true"/><option name="other" value="kept"/></component></application>'
        )
    )
    document.restore_default_component_option("MissingComponent", "enabled")
    document.restore_default_component_option("EditorSettings", "lineNumbers")

    assert document.root.find("component[@name='MissingComponent']") is None
    assert (
        document.root.find("component[@name='EditorSettings']/option[@name='lineNumbers']") is None
    )
    assert (
        document.root.find("component[@name='EditorSettings']/option[@name='other']").get("value")
        == "kept"
    )


def test_list_items_append_once_and_keep_existing_order() -> None:
    document = load(BytesIO(b"<application/>"))
    listing = document.ensure_child(
        document.ensure_component_option("ToolSettings", "items"), "list"
    )
    second = document.ensure_list_item(listing, "Item", "id", "second")
    first = document.ensure_list_item(listing, "Item", "id", "first")
    document.ensure_list_item(listing, "Item", "id", "second")

    assert [item.find("option").get("value") for item in listing] == ["second", "first"]
    assert second is listing[0]
    assert first is listing[1]


def test_todo_patterns_match_by_prefix_and_reject_ambiguity() -> None:
    document = load(
        BytesIO(
            b'<application><component name="TodoConfiguration">'
            b'<pattern pattern="\\btodo\\b"/><pattern pattern="\\bfixme\\b"/></component></application>'
        )
    )
    todo = editor_modifier().ensure_todo_pattern(document, r"\btodo\b", r"\btodo\b.*")
    assert todo.get("pattern") == r"\btodo\b.*"
    assert len(document.ensure_component("TodoConfiguration").findall("pattern")) == 2

    document.ensure_component("TodoConfiguration").append(
        etree.Element("pattern", pattern=r"\btodo\b2")
    )
    modifier = editor_modifier()
    with pytest.raises(SettingsError, match="ambiguous TODO pattern"):
        modifier.ensure_todo_pattern(document, r"\btodo\b", r"\btodo\b.*")


def test_delete_removes_only_matching_children() -> None:
    document = load(
        BytesIO(
            b'<application><component name="Settings"><entry key="remove"/>'
            b'<entry key="keep"/></component></application>'
        )
    )
    document.delete(document.ensure_component("Settings"), "entry", key="remove")
    assert document.root.find("component/entry[@key='remove']") is None
    assert document.root.find("component/entry[@key='keep']") is not None


def test_write_indents_added_elements() -> None:
    document = load(BytesIO(b"<application>\n</application>"))
    document.set_component_option("EditorSettings", "lineNumbers", "true")

    assert (
        b'<application>\n  <component name="EditorSettings">\n'
        b'    <option name="lineNumbers" value="true"/>\n'
        b"  </component>\n</application>"
    ) in to_bytes(document)


@pytest.mark.parametrize("script", sorted(MODIFIER_DIR.glob("modify_*.xml.py")))
def test_modify_scripts_are_idempotent_well_formed_and_preserve_unrelated_nodes(
    script: Path,
    tmp_path: Path,
) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for executable in ("fish", "node"):
        path = bin_dir / executable
        path.write_text("#!/bin/sh\nexit 0\n")
        path.chmod(0o755)

    first = run_modifier(script, SAMPLE_XML, str(bin_dir))
    assert first.returncode == 0, first.stderr.decode()
    second = run_modifier(script, first.stdout, str(bin_dir))
    assert second.returncode == 0, second.stderr.decode()
    assert second.stdout == first.stdout

    parsed = etree.fromstring(first.stdout)
    assert parsed.find("component[@name='Unrelated']/option[@name='existing']") is not None
    assert b"<!-- Keep unrelated data. -->" in first.stdout
    assert b"<?settings preserve?>" in first.stdout


@pytest.mark.parametrize("script", sorted(MODIFIER_DIR.glob("modify_*.xml.py")))
def test_modify_scripts_accept_empty_input(script: Path, tmp_path: Path) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for executable in ("fish", "node"):
        path = bin_dir / executable
        path.write_text("#!/bin/sh\nexit 0\n")
        path.chmod(0o755)

    result = run_modifier(script, b"", str(bin_dir))

    assert result.returncode == 0, result.stderr.decode()
    assert etree.fromstring(result.stdout).tag == "application"


@pytest.mark.parametrize(
    "input_path",
    sorted(GOLDEN_DIR.glob("*/*.input.xml")),
    ids=lambda path: f"{path.parent.name}/{path.name.removesuffix('.input.xml')}",
)
def test_modify_script_output_matches_golden_file(
    input_path: Path,
    request: pytest.FixtureRequest,
) -> None:
    script = MODIFIER_DIR / f"{input_path.parent.name}.xml.py"
    expected_path = input_path.with_name(input_path.name.replace(".input.", ".expected."))

    result = run_modifier(script, input_path.read_bytes(), "")
    assert result.returncode == 0, result.stderr.decode()

    if request.config.getoption("--update-golden"):
        expected_path.write_bytes(result.stdout + b"\n")
    assert result.stdout.decode() == expected_path.read_text().removesuffix("\n")


def test_modifier_reports_malformed_and_ambiguous_input() -> None:
    script = MODIFIER_DIR / "modify_debugger.xml.py"
    malformed = run_modifier(script, b"<application>", "")
    assert malformed.returncode != 0
    assert b"not well-formed XML" in malformed.stderr

    ambiguous = run_modifier(
        script,
        b'<application><component name="DebuggerSettings"/>'
        b'<component name="DebuggerSettings"/></application>',
        "",
    )
    assert ambiguous.returncode != 0
    assert b"ambiguous component" in ambiguous.stderr


def test_tool_resolvers_fail_loudly_when_unavailable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    write_fake_mise(repo, tmp_path / "shims")
    monkeypatch.setattr(tool_paths.shutil, "which", lambda *_args, **_kwargs: None)

    with pytest.raises(SettingsError, match="node is unavailable"):
        tool_paths.resolve_node(repo)
    with pytest.raises(SettingsError, match="fish is unavailable"):
        tool_paths.resolve_fish()


def test_node_resolver_fails_loudly_when_mise_doctor_fails(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    mise = repo / "mise"
    mise.write_text("#!/bin/sh\nexit 1\n")
    mise.chmod(0o755)

    with pytest.raises(SettingsError, match="could not read the mise shims directory"):
        tool_paths.resolve_node(repo)


def test_node_resolver_requires_chezmoi_working_tree(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CHEZMOI_WORKING_TREE", raising=False)

    with pytest.raises(SettingsError, match="CHEZMOI_WORKING_TREE is not set"):
        tool_paths.resolve_node()


def test_node_resolver_prefers_repository_mise(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    node = tmp_path / "node"
    node.write_text("#!/bin/sh\nexit 0\n")
    node.chmod(0o755)
    write_fake_mise(repo, tmp_path / "shims", node)
    monkeypatch.setattr(tool_paths.shutil, "which", lambda *_args, **_kwargs: None)

    assert tool_paths.resolve_node(repo) == str(node.resolve())


def test_node_resolver_rejects_non_executable_mise_node(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    node = tmp_path / "node"
    node.write_text("#!/bin/sh\nexit 0\n")
    node.chmod(0o644)
    write_fake_mise(repo, tmp_path / "shims", node)
    monkeypatch.setattr(tool_paths.shutil, "which", lambda *_args, **_kwargs: None)

    with pytest.raises(SettingsError, match="node is unavailable"):
        tool_paths.resolve_node(repo)


def test_node_resolver_prefers_mise_shim(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    shim_dir = tmp_path / "shims"
    shim_dir.mkdir()
    shim = shim_dir / "node"
    node = tmp_path / "node"
    node.write_text("#!/bin/sh\nexit 0\n")
    node.chmod(0o755)
    shim.symlink_to(node)
    write_fake_mise(repo, shim_dir, node)

    assert tool_paths.resolve_node(repo) == str(shim)


def test_normalizer_runs_lxml_transform() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "intellij_settings.normalize"],
        check=False,
        capture_output=True,
        env={**os.environ, "PYTHONPATH": str(TOOLS_DIR)},
        input=b'<application><component name="Z"/><component name="A"/></application>',
        timeout=30,
    )

    assert result.returncode == 0, result.stderr.decode()
    assert result.stdout.index(b'name="A"') < result.stdout.index(b'name="Z"')


def test_normalize_rejects_entity_references() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "intellij_settings.normalize"],
        input=b'<!DOCTYPE application [<!ENTITY x "kept">]><application><option>&x;</option></application>',
        capture_output=True,
        env={**os.environ, "PYTHONPATH": "tools"},
        check=False,
    )

    assert result.returncode == 1
    assert b"entity references are not supported" in result.stderr


def test_vim_modifier_owns_shortcut_conflicts_and_preserves_others() -> None:
    module = load_modifier_module("modify_vim_settings")
    ctrl_w = "Y3RybCBwcmVzc2VkIFc="
    other = "b3RoZXI="
    document = load(
        BytesIO(
            b'<application><component name="VimKeySettings"><shortcut-conflicts>'
            b'<shortcut-conflict owner="ide"><text encoding="base64">'
            + ctrl_w.encode()
            + b"</text></shortcut-conflict>"
            b'<shortcut-conflict owner="ide"><text encoding="base64">'
            + other.encode()
            + b"</text></shortcut-conflict>"
            b"</shortcut-conflicts></component></application>"
        )
    )

    module.modify(document)
    module.modify(document)

    conflicts = document.ensure_component("VimKeySettings").findall(
        "shortcut-conflicts/shortcut-conflict"
    )
    owners = {conflict.findtext("text"): conflict.get("owner") for conflict in conflicts}
    assert len(conflicts) == len(module.VIM_OWNED_SHORTCUTS) + 1
    assert owners[ctrl_w] == "vim"
    assert owners[other] == "ide"
    assert [owner for owner in owners.values() if owner == "vim"] == ["vim"] * len(
        module.VIM_OWNED_SHORTCUTS
    )


def test_vim_modifier_enables_state_and_keeps_an_existing_schema_version() -> None:
    module = load_modifier_module("modify_vim_settings")
    existing = load(
        BytesIO(
            b'<application><component name="VimSettings">'
            b'<state version="8" enabled="false"/></component></application>'
        )
    )
    fresh = load(BytesIO(b"<application/>"))

    module.modify(existing)
    module.modify(fresh)

    existing_state = existing.ensure_component("VimSettings").findall("state")
    fresh_state = fresh.ensure_component("VimSettings").findall("state")
    assert [state.attrib["version"] for state in existing_state] == ["8"]
    assert [state.attrib["enabled"] for state in existing_state] == ["true"]
    assert [dict(state.attrib) for state in fresh_state] == [{"version": "7", "enabled": "true"}]


def test_normalize_sorts_attributes_but_keeps_list_item_order() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "intellij_settings.normalize"],
        input=b'<application><list z="1" a="2"><i name="b" k="1"/><i name="a"/></list></application>',
        capture_output=True,
        env={**os.environ, "PYTHONPATH": "tools"},
        check=True,
    )

    assert b'<list a="2" z="1">' in result.stdout
    assert result.stdout.index(b'name="b"') < result.stdout.index(b'name="a"')
    assert b'<i k="1" name="b"/>' in result.stdout


def to_bytes(document: Document) -> bytes:
    output = BytesIO()
    document.write(output)
    return output.getvalue()


def editor_modifier() -> ModuleType:
    return load_modifier_module("modify_editor")


def load_modifier_module(name: str) -> ModuleType:
    script = next(Path("dotfiles").rglob(f"{name}.xml.py"))
    spec = importlib.util.spec_from_file_location(name, script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_modifier(script: Path, content: bytes, path: str) -> subprocess.CompletedProcess[bytes]:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(TOOLS_DIR)
    environment["CHEZMOI_WORKING_TREE"] = str(REPO_ROOT)
    environment["PATH"] = f"{path}{os.pathsep}{environment['PATH']}"
    return subprocess.run(
        [sys.executable, str(script)],
        check=False,
        capture_output=True,
        env=environment,
        input=content,
        timeout=30,
    )


def write_fake_mise(repo: Path, shim_dir: Path, node: Path | None = None) -> None:
    which_output = f"printf '%s\\n' '{node}'" if node else "exit 1"
    mise = repo / "mise"
    mise.write_text(
        "#!/bin/sh\n"
        'for argument in "$@"; do\n'
        '  if [ "$argument" = doctor ]; then\n'
        f'    printf \'%s\' \'{{"dirs": {{"shims": "{shim_dir}"}}}}\'\n'
        "    exit 0\n"
        "  fi\n"
        "done\n"
        f"{which_output}\n"
    )
    mise.chmod(0o755)

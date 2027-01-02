"""Tests that lint Vim configs with the pinned Tree-sitter Vim grammar."""

from pathlib import Path

import pytest
import vimscript_lint
from vimscript_lint import build_parser, find_syntax_errors, main

VALID_SCRIPT = 'let mapleader=" "\nnnoremap <leader>w :w<CR>\n'


@pytest.fixture(autouse=True)
def isolated_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(vimscript_lint, "CACHE_ROOT", tmp_path / "out")


def test_main_passes_silently_when_files_are_valid(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    main([str(write_source(tmp_path, VALID_SCRIPT))])

    assert capsys.readouterr().err == ""


def test_main_reports_errors_from_every_file(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = write_source(tmp_path, "let x = (\n", name="first")
    valid = write_source(tmp_path, VALID_SCRIPT, name="valid")
    last = write_source(tmp_path, "inoremap <Esc>\n", name="last")

    with pytest.raises(SystemExit) as exit_info:
        main([str(first), str(valid), str(last)])

    assert exit_info.value.code == 1
    errors = capsys.readouterr().err
    assert f"{first}:1:5:" in errors
    assert str(valid) not in errors
    assert f"{last}:1:15:" in errors


def test_main_fails_when_grammar_is_not_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(vimscript_lint, "GRAMMAR_TOOL", "github:example/not-installed")

    with pytest.raises(SystemExit) as exit_info:
        main([str(write_source(tmp_path, VALID_SCRIPT))])

    assert exit_info.value.code == 1
    assert "./mise install" in capsys.readouterr().err


def test_build_parser_fails_when_grammar_is_invalid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(vimscript_lint, "find_tool_dir", lambda _tool: tmp_path / "no-grammar")

    with pytest.raises(RuntimeError, match="could not build"):
        build_parser(tmp_path)


def test_every_error_in_a_file_is_reported_with_its_source_line(
    tmp_path: Path, parser: Path
) -> None:
    source = write_source(tmp_path, 'inoremap <Esc>\nlet y = 1\nvmap <leader>d"_dP\nlet x = (\n')

    assert find_syntax_errors(source, parser) == [
        f'{source}:1:15: syntax error: missing "<"\n    inoremap <Esc>',
        f'{source}:3:19: syntax error: missing "<"\n    vmap <leader>d"_dP',
        f"{source}:4:5: syntax error: unexpected input\n    let x = (",
    ]


@pytest.mark.parametrize("script", ["function! Foo()\n  let x = 1\n", "if 1\n  let x = 1\n"])
def test_unterminated_block_is_reported(tmp_path: Path, parser: Path, script: str) -> None:
    assert find_syntax_errors(write_source(tmp_path, script), parser)


@pytest.mark.parametrize(("name", "is_rejected"), [("dot_ideavimrc", False), ("dot_vimrc", True)])
def test_which_key_option_is_allowed_only_for_ideavim(
    tmp_path: Path, parser: Path, name: str, is_rejected: bool
) -> None:
    source = write_source(tmp_path, "set which-key\n", name=name)

    assert bool(find_syntax_errors(source, parser)) is is_rejected


def test_forced_color_does_not_hide_errors(
    tmp_path: Path, parser: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CLICOLOR_FORCE", "1")

    assert find_syntax_errors(write_source(tmp_path, "let x = (\n"), parser)


def test_parser_failure_is_not_mistaken_for_a_valid_file(tmp_path: Path) -> None:
    source = write_source(tmp_path, VALID_SCRIPT)

    with pytest.raises(RuntimeError, match="could not parse"):
        find_syntax_errors(source, tmp_path / "no-parser")


def test_file_that_is_not_utf8_fails_with_its_path(tmp_path: Path, parser: Path) -> None:
    source = tmp_path / "dot_vimrc"
    source.write_bytes(b"\xff")

    with pytest.raises(RuntimeError, match="dot_vimrc is not valid UTF-8"):
        find_syntax_errors(source, parser)


@pytest.fixture(scope="module")
def parser(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_parser(tmp_path_factory.mktemp("parser"))


def write_source(directory: Path, contents: str, name: str = "dot_vimrc") -> Path:
    source = directory / name
    source.write_text(contents, encoding="utf-8")
    return source

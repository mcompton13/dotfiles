#!/usr/bin/env python3
"""Report every syntax error Tree-sitter finds in the given Vim config files."""

import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MISE = str(REPO_ROOT / "mise")
GRAMMAR_TOOL = "tree-sitter-vim"
CLI_TOOL = "tree-sitter"
CACHE_ROOT = REPO_ROOT / "out"
# Matches CST lines such as `3:4  - 3:9      •ERROR` and `0:14 - 0:14  MISSING: "<"`.
ERROR_NODE = re.compile(
    r"^(?P<row>\d+):(?P<column>\d+)\s+-\s+\d+:\d+\s+(?:\w+: )?•?"
    r"(?:ERROR|MISSING: (?P<missing>.+))$",
    re.MULTILINE,
)


def main(source_paths: list[str]) -> None:
    try:
        parser = get_or_build_parser()
        errors = [
            error for path in source_paths for error in find_syntax_errors(Path(path), parser)
        ]
    except (OSError, RuntimeError) as error:
        print(f"Could not lint Vimscript: {error}", file=sys.stderr)
        raise SystemExit(1) from None

    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        raise SystemExit(1)


def get_or_build_parser() -> Path:
    cli_version = find_tool_dir(CLI_TOOL).name
    grammar_version = find_tool_dir(GRAMMAR_TOOL).name
    parser = (
        CACHE_ROOT
        / f"{CLI_TOOL}-{cli_version}"
        / f"{GRAMMAR_TOOL}-{grammar_version}"
        / "vim-parser"
    )
    if not parser.exists():
        parser.parent.mkdir(parents=True, exist_ok=True)
        build_parser(parser.parent)
    return parser


def build_parser(output_dir: Path) -> Path:
    parser = output_dir / "vim-parser"
    result = run(
        ["tree-sitter", "build", "--output", str(parser), str(find_tool_dir(GRAMMAR_TOOL))]
    )
    if result.returncode != 0:
        raise RuntimeError(f"tree-sitter could not build the Vim grammar: {result.stderr.strip()}")
    return parser


def find_tool_dir(tool: str) -> Path:
    result = run([MISE, "where", tool])
    if result.returncode != 0:
        raise RuntimeError(f"run ./mise install to get {tool}: {result.stderr.strip()}")
    return Path(result.stdout.strip())


def find_syntax_errors(source_file: Path, parser: Path) -> list[str]:
    try:
        contents = source_file.read_text(encoding="utf-8")
    except UnicodeError as error:
        raise RuntimeError(f"{source_file} is not valid UTF-8: {error}") from error

    # Only the CST format lists every ERROR and MISSING node.
    result = run(
        ["tree-sitter", "parse", "--lib-path", str(parser), "--lang-name", "vim", "--cst"],
        stdin=normalize_ideavim_options(source_file, contents),
    )
    source_lines = contents.split("\n")
    errors = [
        format_error(source_file, source_lines, match)
        for match in ERROR_NODE.finditer(result.stdout)
    ]
    if result.returncode != 0 and not errors:
        raise RuntimeError(
            f"tree-sitter could not parse {source_file}: {result.stderr.strip()}\n"
            "If the cached grammar is stale or corrupt, run `./mise clean`."
        )
    return errors


def normalize_ideavim_options(source_file: Path, contents: str) -> str:
    # The Vim grammar rejects IdeaVim's hyphenated `set which-key` plugin option.
    if source_file.name != "dot_ideavimrc":
        return contents
    return re.sub(r"^set which-key$", "set whichkey", contents, flags=re.MULTILINE)


def format_error(source_file: Path, source_lines: list[str], match: re.Match[str]) -> str:
    row, column = int(match["row"]), int(match["column"])
    problem = f"missing {match['missing']}" if match["missing"] else "unexpected input"
    return f"{source_file}:{row + 1}:{column + 1}: syntax error: {problem}\n    {source_lines[row]}"


def run(command: list[str], stdin: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        input=stdin,
        capture_output=True,
        encoding="utf-8",
        check=False,
        # Tree-sitter colors its output even when it is piped.
        env={**os.environ, "NO_COLOR": "1"},
    )


if __name__ == "__main__":
    main(sys.argv[1:])

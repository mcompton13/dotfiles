"""Resolve the executables (fish, node) that settings point at, via chezmoi and mise."""

import json
import os
import shutil
import subprocess
from pathlib import Path

from intellij_settings.errors import SettingsError


def resolve_fish() -> str:
    fish = shutil.which("fish")
    if fish is None:
        raise SettingsError("fish is unavailable in PATH")
    return str(Path(fish).resolve())


def resolve_node(repo_root: Path | None = None) -> str:
    repo_root = repo_root or chezmoi_working_tree()
    shim_dir = mise_shim_dir(repo_root)
    shim = shutil.which("node", path=str(shim_dir))
    if shim is not None:
        return str(Path(shim).absolute())

    result = run_mise(repo_root, "which", "node")
    if result.returncode == 0:
        node = result.stdout.strip()
        if node:
            node_path = Path(node)
            if not node_path.is_absolute():
                node_path = repo_root / node_path
            if is_executable_file(node_path) and not is_relative_to(node_path, shim_dir):
                return str(node_path.resolve())

    node = shutil.which("node")
    if node is not None and not is_relative_to(Path(node), shim_dir):
        return str(Path(node).resolve())

    raise SettingsError("node is unavailable from the repository's mise tools and PATH")


def is_executable_file(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def is_relative_to(path: Path, directory: Path) -> bool:
    return path.absolute().is_relative_to(directory.absolute())


def chezmoi_working_tree() -> Path:
    working_tree = os.environ.get("CHEZMOI_WORKING_TREE")
    if not working_tree:
        raise SettingsError("CHEZMOI_WORKING_TREE is not set; run via chezmoi")
    return Path(working_tree)


def mise_shim_dir(repo_root: Path) -> Path:
    result = run_mise(repo_root, "doctor", "--json")
    try:
        return Path(json.loads(result.stdout)["dirs"]["shims"])
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise SettingsError(f"could not read the mise shims directory: {error!r}") from error


def run_mise(repo_root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(repo_root / "mise"), "--cd", str(repo_root), *arguments],
        check=False,
        capture_output=True,
        cwd=repo_root,
        text=True,
    )

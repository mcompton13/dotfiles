"""Tests that render the tracked Starship prompt configuration."""

import json
import os
import pwd
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
DIAGNOSTIC = re.compile(r"WARN|ERROR", re.IGNORECASE)


def test_tracked_config_renders_two_line_prompt_without_diagnostics(
    starship: StarshipHarness,
) -> None:
    result = starship.prompt()

    starship.assert_clean(result)
    starship.assert_two_line_prompt(result)


def test_right_format_renders_status_duration_and_job_indicators(
    starship: StarshipHarness,
) -> None:
    result = starship.prompt(status=1, duration=2000, jobs=2, right=True)

    starship.assert_clean(result)
    visible = starship.visible(result.stdout)
    assert "1✘" in visible
    assert "2s" in visible
    assert "2⧾" in visible


def test_username_aliases_and_ssh_hostname_detection_are_controllable(
    starship: StarshipHarness,
) -> None:
    hidden = starship.module("username", config=starship.username_hidden_config)
    starship.assert_clean(hidden)
    assert not hidden.stdout

    visible = starship.module("username", config=starship.username_visible_config)
    starship.assert_clean(visible)
    assert "starship-test@" in starship.visible(visible.stdout)

    hostname = starship.module("hostname")
    starship.assert_clean(hostname)
    assert not hostname.stdout

    ssh_hostname = starship.module(
        "hostname",
        env_overrides={"SSH_CONNECTION": "127.0.0.1 127.0.0.1 12345 22"},
    )
    starship.assert_clean(ssh_hostname)
    assert ssh_hostname.stdout


def test_java_requires_project_markers_and_renders_deterministic_version(
    starship: StarshipHarness,
) -> None:
    java_home = starship.tmp_path / "java-home"
    java = java_home / "bin/java"
    java.parent.mkdir(parents=True)
    java.write_text(
        "#!/bin/sh\n"
        "printf '%s\\n' 'OpenJDK 64-Bit Server VM (21.0.4+7) for test JRE "
        "(21.0.4), built on 2024-07-16'\n"
    )
    java.chmod(0o755)

    empty = starship.tmp_path / "empty"
    maven = starship.tmp_path / "maven"
    source = starship.tmp_path / "source"
    for directory in (empty, maven, source):
        directory.mkdir()
    (maven / "pom.xml").touch()
    (source / "Example.java").touch()
    java_env = {"JAVA_HOME": str(java_home)}

    no_project = starship.module("java", cwd=empty, env_overrides=java_env)
    starship.assert_clean(no_project)
    assert not no_project.stdout

    for project in (maven, source):
        result = starship.module("java", cwd=project, env_overrides=java_env)
        starship.assert_clean(result)
        assert "21.0" in starship.visible(result.stdout)


def test_python_requires_active_virtual_environment_and_renders_its_version(
    starship: StarshipHarness,
) -> None:
    python_stub = starship.bin_dir / "python"
    python_stub.write_text("#!/bin/sh\nprintf '%s\\n' 'Python 3.11.8'\n")
    python_stub.chmod(0o755)

    project = starship.tmp_path / "project"
    virtual_env = starship.tmp_path / "venv"
    venv_bin = virtual_env / "bin"
    project.mkdir()
    venv_bin.mkdir(parents=True)
    (project / "main.py").touch()
    shutil.copy2(python_stub, venv_bin / "python")

    no_venv = starship.module("python", cwd=project, extra_path=venv_bin)
    starship.assert_clean(no_venv)
    assert not no_venv.stdout

    active_venv = starship.module(
        "python",
        cwd=project,
        extra_path=venv_bin,
        env_overrides={"VIRTUAL_ENV": str(virtual_env)},
    )
    starship.assert_clean(active_venv)
    visible = starship.visible(active_venv.stdout)
    assert "3.11" in visible
    assert "venv" in visible


def test_git_modules_are_absent_outside_repo_and_show_only_branch_when_clean(
    starship: StarshipHarness,
) -> None:
    outside = starship.tmp_path / "outside"
    outside.mkdir()
    for module in ("git_branch", "git_status", "git_state"):
        result = starship.module(module, cwd=outside)
        starship.assert_clean(result)
        assert not result.stdout

    repo = starship.tmp_path / "repo"
    starship.init_git_repo(repo)

    branch = starship.module("git_branch", cwd=repo)
    starship.assert_clean(branch)
    assert "main" in starship.visible(branch.stdout)

    status = starship.module("git_status", cwd=repo)
    starship.assert_clean(status)
    assert not status.stdout

    prompt = starship.prompt(cwd=repo)
    starship.assert_clean(prompt)
    visible = starship.visible(prompt.stdout)
    assert "main" in visible
    assert "△" not in visible

    state = starship.module("git_state", cwd=repo)
    starship.assert_clean(state)
    assert not state.stdout


def test_tracked_changes_untracked_files_and_stash_state(starship: StarshipHarness) -> None:
    repo = starship.tmp_path / "repo"
    starship.init_git_repo(repo)

    (repo / "tracked.txt").write_text("base\nmodified\n")
    modified = starship.module("git_status", cwd=repo)
    starship.assert_clean(modified)
    assert "△" in starship.visible(modified.stdout)

    prompt = starship.prompt(cwd=repo)
    starship.assert_clean(prompt)
    visible = starship.visible(prompt.stdout)
    assert "main" in visible
    assert "△" in visible

    starship.git("-C", str(repo), "add", "tracked.txt")
    staged = starship.module("git_status", cwd=repo)
    starship.assert_clean(staged)
    assert "△" in starship.visible(staged.stdout)
    starship.git("-C", str(repo), "commit", "-m", "staged")

    (repo / "untracked.txt").write_text("untracked\n")
    untracked = starship.module("git_status", cwd=repo)
    starship.assert_clean(untracked)
    assert not starship.visible(untracked.stdout)

    starship.git("-C", str(repo), "add", "untracked.txt")
    starship.git("-C", str(repo), "commit", "-m", "tracked")
    with (repo / "tracked.txt").open("a") as tracked:
        tracked.write("stash me\n")
    starship.git("-C", str(repo), "stash", "push", "-m", "starship-test")

    stashed = starship.module("git_status", cwd=repo)
    starship.assert_clean(stashed)
    assert "≡" in starship.visible(stashed.stdout)

    with (repo / "tracked.txt").open("a") as tracked:
        tracked.write("combined\n")
    combined = starship.module("git_status", cwd=repo)
    starship.assert_clean(combined)
    visible = starship.visible(combined.stdout)
    assert "△" in visible
    assert "≡" in visible


def test_git_status_shows_ahead_behind_diverged_and_synchronized_states(
    starship: StarshipHarness,
) -> None:
    repo = starship.tmp_path / "repo"
    bare = starship.tmp_path / "upstream.git"
    peer = starship.tmp_path / "peer"
    starship.init_git_remote(repo, bare)
    starship.git("clone", "--branch", "main", str(bare), str(peer))
    for local_repo in (repo, peer):
        starship.git("-C", str(local_repo), "config", "user.name", "Starship Test")
        starship.git(
            "-C",
            str(local_repo),
            "config",
            "user.email",
            "starship-test@example.invalid",
        )

    (repo / "ahead.txt").write_text("ahead\n")
    starship.git("-C", str(repo), "add", "ahead.txt")
    starship.git("-C", str(repo), "commit", "-m", "ahead")
    ahead = starship.module("git_status", cwd=repo)
    starship.assert_clean(ahead)
    visible = starship.visible(ahead.stdout)
    assert "↑" in visible
    assert "↓" not in visible

    starship.git("-C", str(repo), "push", "origin", "main")
    starship.git("-C", str(peer), "pull", "--rebase", "origin", "main")
    (peer / "behind.txt").write_text("behind\n")
    starship.git("-C", str(peer), "add", "behind.txt")
    starship.git("-C", str(peer), "commit", "-m", "behind")
    starship.git("-C", str(peer), "push", "origin", "main")
    starship.git("-C", str(repo), "fetch", "origin")

    behind = starship.module("git_status", cwd=repo)
    starship.assert_clean(behind)
    visible = starship.visible(behind.stdout)
    if "↓" not in visible:
        git_status = starship.git("-C", str(repo), "status", "-sb").stdout
        ahead_behind = starship.git(
            "-C", str(repo), "rev-list", "--left-right", "--count", "main...origin/main"
        ).stdout
        pytest.fail(
            f"expected behind indicator in {visible!r}\n"
            f"Git status:\n{git_status}"
            f"ahead/behind counts:\n{ahead_behind}"
        )
    assert "↑" not in visible

    (repo / "diverged.txt").write_text("diverged\n")
    starship.git("-C", str(repo), "add", "diverged.txt")
    starship.git("-C", str(repo), "commit", "-m", "diverged")
    diverged = starship.module("git_status", cwd=repo)
    starship.assert_clean(diverged)
    assert "⇕" in starship.visible(diverged.stdout)

    starship.git("-C", str(repo), "pull", "--no-rebase", "origin", "main")
    starship.git("-C", str(repo), "push", "origin", "main")
    synchronized = starship.module("git_status", cwd=repo)
    starship.assert_clean(synchronized)
    assert not re.search(r"↑|↓|⇕", starship.visible(synchronized.stdout))


def test_git_state_appears_during_deterministic_merge_conflict(
    starship: StarshipHarness,
) -> None:
    repo = starship.tmp_path / "repo"
    starship.init_git_repo(repo)
    starship.git("-C", str(repo), "checkout", "-b", "ours")
    (repo / "tracked.txt").write_text("ours\n")
    starship.git("-C", str(repo), "commit", "-am", "ours")
    starship.git("-C", str(repo), "checkout", "-b", "theirs", "HEAD~1")
    (repo / "tracked.txt").write_text("theirs\n")
    starship.git("-C", str(repo), "commit", "-am", "theirs")
    starship.git("-C", str(repo), "checkout", "ours")

    merge = starship.git("-C", str(repo), "merge", "theirs", check=False)
    assert merge.returncode != 0, "expected the test branches to conflict"
    (repo / "tracked.txt").write_text("resolved\n")
    starship.git("-C", str(repo), "add", "tracked.txt")

    state = starship.module("git_state", cwd=repo)
    starship.assert_clean(state)
    assert "MERGING" in starship.visible(state.stdout)

    prompt = starship.prompt(cwd=repo)
    starship.assert_clean(prompt)
    visible = starship.assert_two_line_prompt(prompt)
    assert "ours MERGING" in visible


def test_git_rebase_progress_appears_in_module_and_full_prompt(
    starship: StarshipHarness,
) -> None:
    repo = starship.tmp_path / "repo"
    starship.init_git_repo(repo)
    starship.git("-C", str(repo), "checkout", "-b", "topic")
    (repo / "first.txt").write_text("first\n")
    starship.git("-C", str(repo), "add", "first.txt")
    starship.git("-C", str(repo), "commit", "-m", "first")
    (repo / "tracked.txt").write_text("topic\n")
    starship.git("-C", str(repo), "commit", "-am", "second")
    starship.git("-C", str(repo), "checkout", "main")
    (repo / "tracked.txt").write_text("main\n")
    starship.git("-C", str(repo), "commit", "-am", "upstream")
    starship.git("-C", str(repo), "checkout", "topic")

    rebase = starship.git(
        "-C",
        str(repo),
        "-c",
        "rebase.backend=merge",
        "rebase",
        "main",
        check=False,
    )
    assert rebase.returncode != 0, "expected the second rebased commit to conflict"
    assert (repo / "first.txt").is_file()
    assert (repo / ".git/rebase-merge/stopped-sha").is_file()
    assert (repo / ".git/rebase-merge/msgnum").read_text().splitlines() == ["2"]
    assert (repo / ".git/rebase-merge/end").read_text().splitlines() == ["2"]

    state = starship.module("git_state", cwd=repo)
    starship.assert_clean(state)
    assert starship.visible(state.stdout).splitlines() == [" REBASING 2/2"]

    branch_result = starship.module("git_branch", cwd=repo)
    starship.assert_clean(branch_result)
    branch = starship.visible(branch_result.stdout).strip()
    assert branch

    prompt = starship.prompt(cwd=repo)
    starship.assert_clean(prompt)
    visible = starship.assert_two_line_prompt(prompt)
    assert f"{branch} REBASING 2/2" in visible


def test_malformed_config_diagnostic_and_add_newline_layout(starship: StarshipHarness) -> None:
    malformed = starship.tmp_path / "malformed.toml"
    malformed.write_text('format = "[broken"\n')

    malformed_result = starship.prompt(config=malformed)
    assert malformed_result.returncode == 0
    assert re.search(r"ERROR|Error parsing", malformed_result.stderr, re.IGNORECASE)

    starship.clear_caches()
    leading_newline = starship.tmp_path / "leading-newline.toml"
    config = starship.starship_config.read_text()
    leading_newline.write_text(
        re.sub(r"^add_newline = false$", "add_newline = true", config, flags=re.MULTILINE)
    )

    result = starship.prompt(config=leading_newline)
    starship.assert_clean(result)
    assert starship.visible(result.stdout).splitlines()[0] == ""


class StarshipHarness:
    """Runs Starship with isolated user and Git configuration."""

    def __init__(self, tmp_path: Path) -> None:
        self.root = Path(__file__).resolve().parents[1]
        self.tmp_path = tmp_path
        self.starship_config = self.root / "dotfiles/dot_config/starship.toml"
        self.starship_version = os.environ["TEST_STARSHIP_VERSION"]
        starship_path = subprocess.run(
            [
                str(self.root / "mise"),
                "exec",
                f"starship@{self.starship_version}",
                "--",
                "which",
                "starship",
            ],
            cwd=self.root,
            check=True,
            capture_output=True,
            text=True,
        )
        self.starship_bin = starship_path.stdout.strip()

        self.home = tmp_path / "home"
        self.bin_dir = tmp_path / "bin"
        self.xdg_config_home = tmp_path / "config"
        self.xdg_cache_home = tmp_path / "cache"
        self.starship_cache = tmp_path / "starship-cache"
        self.git_config = tmp_path / "gitconfig"
        self.username_hidden_config = tmp_path / "username-hidden.toml"
        self.username_visible_config = tmp_path / "username-visible.toml"
        self.username = pwd.getpwuid(os.getuid()).pw_name

        for directory in (
            self.home,
            self.bin_dir,
            self.xdg_config_home,
            self.xdg_cache_home,
            self.starship_cache,
        ):
            directory.mkdir()
        self.git_config.write_text("")
        self._write_username_config(self.username_hidden_config, "")
        self._write_username_config(self.username_visible_config, "starship-test")

    def _write_username_config(self, path: Path, alias: str) -> None:
        config = self.starship_config.read_text()
        config = re.sub(
            r"^aliases = \{.*$",
            f"aliases = {{ {json.dumps(self.username)} = {json.dumps(alias)} }}",
            config,
            flags=re.MULTILINE,
        )
        path.write_text(config)

    def starship(
        self,
        *args: str,
        cwd: Path | None = None,
        config: Path | None = None,
        extra_path: Path | None = None,
        env_overrides: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        path = [str(self.bin_dir), "/usr/bin", "/bin"]
        if extra_path:
            path.insert(0, str(extra_path))
        env = {
            "HOME": str(self.home),
            "USER": "starship-test",
            "LOGNAME": "starship-test",
            "TERM": "xterm-256color",
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": os.pathsep.join(path),
            "XDG_CONFIG_HOME": str(self.xdg_config_home),
            "XDG_CACHE_HOME": str(self.xdg_cache_home),
            "STARSHIP_CONFIG": str(config or self.starship_config),
            "STARSHIP_CACHE": str(self.starship_cache),
            "STARSHIP_LOG": "warn",
            "STARSHIP_SHELL": "fish",
            "COLUMNS": "80",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": str(self.git_config),
            "GIT_OPTIONAL_LOCKS": "0",
        }
        if env_overrides:
            env.update(env_overrides)
        return subprocess.run(
            [self.starship_bin, *args],
            cwd=cwd or self.root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def module(
        self,
        name: str,
        *,
        cwd: Path | None = None,
        config: Path | None = None,
        extra_path: Path | None = None,
        env_overrides: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return self.starship(
            "module",
            name,
            "--terminal-width=80",
            cwd=cwd,
            config=config,
            extra_path=extra_path,
            env_overrides=env_overrides,
        )

    def prompt(
        self,
        *,
        status: int = 0,
        duration: int = 0,
        jobs: int = 0,
        right: bool = False,
        cwd: Path | None = None,
        config: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        args = ["prompt"]
        if right:
            args.append("--right")
        args.extend(
            [
                "--terminal-width=80",
                f"--status={status}",
                f"--pipestatus={status}",
                "--keymap=insert",
                f"--cmd-duration={duration}",
                f"--jobs={jobs}",
            ]
        )
        return self.starship(*args, cwd=cwd, config=config)

    def assert_clean(self, result: subprocess.CompletedProcess[str]) -> None:
        assert result.returncode == 0, result.stderr
        assert not result.stderr, result.stderr

        diagnostics = []
        for cache in (self.xdg_cache_home, self.starship_cache):
            for path in cache.rglob("*"):
                if path.is_file():
                    content = path.read_text(errors="replace")
                    if DIAGNOSTIC.search(content):
                        diagnostics.append(f"{path}:\n{content}")
        assert not diagnostics, "\n".join(diagnostics)

    @staticmethod
    def visible(output: str) -> str:
        return ANSI_ESCAPE.sub("", output).replace("\x02", "")

    def assert_two_line_prompt(self, result: subprocess.CompletedProcess[str]) -> str:
        visible = self.visible(result.stdout)
        lines = visible.splitlines()
        assert len(lines) == 2, f"expected 2 prompt lines, got {len(lines)}:\n{visible!r}"
        assert lines[0], f"expected a non-empty first prompt line:\n{visible!r}"
        return visible

    def git(
        self,
        *args: str,
        cwd: Path | None = None,
        check: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env.update(
            {
                "GIT_CONFIG_GLOBAL": str(self.git_config),
                "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_AUTHOR_NAME": "Starship Test",
                "GIT_AUTHOR_EMAIL": "starship-test@example.invalid",
                "GIT_COMMITTER_NAME": "Starship Test",
                "GIT_COMMITTER_EMAIL": "starship-test@example.invalid",
            }
        )
        result = subprocess.run(
            [
                "git",
                "-c",
                "user.name=Starship Test",
                "-c",
                "user.email=starship-test@example.invalid",
                *args,
            ],
            cwd=cwd or self.root,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if check:
            assert result.returncode == 0, result.stderr
        return result

    def init_git_repo(self, repo: Path) -> None:
        repo.mkdir(parents=True, exist_ok=True)
        self.git("-C", str(repo), "init", "--initial-branch=main")
        (repo / "tracked.txt").write_text("base\n")
        self.git("-C", str(repo), "add", "tracked.txt")
        self.git("-C", str(repo), "commit", "-m", "initial")

    def init_git_remote(self, repo: Path, bare: Path) -> None:
        self.git("init", "--bare", "--initial-branch=main", str(bare))
        self.init_git_repo(repo)
        self.git("-C", str(repo), "remote", "add", "origin", str(bare))
        self.git("-C", str(repo), "push", "--set-upstream", "origin", "main")

    def clear_caches(self) -> None:
        for cache in (self.xdg_cache_home, self.starship_cache):
            shutil.rmtree(cache)
            cache.mkdir()


@pytest.fixture
def starship(tmp_path: Path) -> StarshipHarness:
    return StarshipHarness(tmp_path)

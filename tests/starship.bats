#!/usr/bin/env bats
# Bats supplies test-directory variables and run's status/output (SC2154).
# shellcheck disable=SC2154

setup() {
  ROOT="$(cd "$BATS_TEST_DIRNAME/.." && pwd)"
  STARSHIP_VERSION="${TEST_STARSHIP_VERSION:?run through ./mise run test}"
  STARSHIP_BIN="$("$ROOT/mise" exec starship@"$STARSHIP_VERSION" -- which starship)"
  STARSHIP_CONFIG="$ROOT/dotfiles/dot_config/starship.toml"
  TEST_HOME="$BATS_TEST_TMPDIR/home"
  TEST_BIN_DIR="$BATS_TEST_TMPDIR/bin"
  TEST_XDG_CONFIG_HOME="$BATS_TEST_TMPDIR/config"
  TEST_XDG_CACHE_HOME="$BATS_TEST_TMPDIR/cache"
  TEST_STARSHIP_CACHE="$BATS_TEST_TMPDIR/starship-cache"
  TEST_GIT_CONFIG="$BATS_TEST_TMPDIR/gitconfig"
  TEST_OUTPUT="$BATS_TEST_TMPDIR/output"
  TEST_VISIBLE_OUTPUT="$BATS_TEST_TMPDIR/visible-output"
  TEST_STDERR="$BATS_TEST_TMPDIR/stderr"
  TEST_USERNAME="$(id -un)"

  unset TEST_SSH_CONNECTION TEST_VIRTUAL_ENV TEST_JAVA_HOME TEST_EXTRA_PATH TEST_STARSHIP_CONFIG

  mkdir -p \
    "$TEST_HOME" \
    "$TEST_BIN_DIR" \
    "$TEST_XDG_CONFIG_HOME" \
    "$TEST_XDG_CACHE_HOME" \
    "$TEST_STARSHIP_CACHE"
  : >"$TEST_GIT_CONFIG"

  awk -v username="$TEST_USERNAME" '
    /^aliases = \{/ {
      printf "aliases = { \"%s\" = \"\" }\n", username
      next
    }
    { print }
  ' "$STARSHIP_CONFIG" >"$BATS_TEST_TMPDIR/username-hidden.toml"
  awk -v username="$TEST_USERNAME" '
    /^aliases = \{/ {
      printf "aliases = { \"%s\" = \"starship-test\" }\n", username
      next
    }
    { print }
  ' "$STARSHIP_CONFIG" >"$BATS_TEST_TMPDIR/username-visible.toml"
}

starship_run() {
  local test_path="$TEST_BIN_DIR:/usr/bin:/bin"
  local -a extra_env=()

  if [[ -n "${TEST_EXTRA_PATH-}" ]]; then
    test_path="$TEST_EXTRA_PATH:$test_path"
  fi
  if [[ "${TEST_SSH_CONNECTION+x}" = x ]]; then
    extra_env+=("SSH_CONNECTION=$TEST_SSH_CONNECTION")
  fi
  if [[ "${TEST_VIRTUAL_ENV+x}" = x ]]; then
    extra_env+=("VIRTUAL_ENV=$TEST_VIRTUAL_ENV")
  fi
  if [[ "${TEST_JAVA_HOME+x}" = x ]]; then
    extra_env+=("JAVA_HOME=$TEST_JAVA_HOME")
  fi

  env -i \
    HOME="$TEST_HOME" \
    USER=starship-test \
    LOGNAME=starship-test \
    TERM=xterm-256color \
    LANG=C \
    LC_ALL=C \
    PATH="$test_path" \
    XDG_CONFIG_HOME="$TEST_XDG_CONFIG_HOME" \
    XDG_CACHE_HOME="$TEST_XDG_CACHE_HOME" \
    STARSHIP_CONFIG="${TEST_STARSHIP_CONFIG:-$STARSHIP_CONFIG}" \
    STARSHIP_CACHE="$TEST_STARSHIP_CACHE" \
    STARSHIP_LOG=warn \
    STARSHIP_SHELL=fish \
    COLUMNS=80 \
    GIT_CONFIG_NOSYSTEM=1 \
    GIT_CONFIG_GLOBAL="$TEST_GIT_CONFIG" \
    GIT_OPTIONAL_LOCKS=0 \
    "${extra_env[@]}" \
    "$STARSHIP_BIN" "$@" 2>"$TEST_STDERR"
}

capture_module() {
  starship_run module "$1" --terminal-width=80 >"$TEST_OUTPUT"
}

capture_prompt() {
  starship_run prompt \
    --terminal-width=80 \
    --status="${1:-0}" \
    --pipestatus="${1:-0}" \
    --keymap=insert \
    --cmd-duration="${2:-0}" \
    --jobs="${3:-0}" >"$TEST_OUTPUT"
}

capture_right_prompt() {
  starship_run prompt \
    --right \
    --terminal-width=80 \
    --status="${1:-0}" \
    --pipestatus="${1:-0}" \
    --keymap=insert \
    --cmd-duration="${2:-0}" \
    --jobs="${3:-0}" >"$TEST_OUTPUT"
}

strip_starship_ansi() {
  # sed intentionally feeds tr; rendering assertions check the filtered output.
  # shellcheck disable=SC2312
  sed -E $'s/\x1b\\[[0-9;]*[[:alpha:]]//g' "$1" | tr -d '\002' >"$2"
}

assert_no_starship_diagnostics() {
  if [[ -s "$TEST_STDERR" ]]; then
    cat "$TEST_STDERR" >&2
    return 1
  fi

  if grep -R -Eiq 'WARN|ERROR' "$TEST_XDG_CACHE_HOME" "$TEST_STARSHIP_CACHE" 2>/dev/null; then
    grep -R -Ein 'WARN|ERROR' "$TEST_XDG_CACHE_HOME" "$TEST_STARSHIP_CACHE" >&2
    return 1
  fi
}

assert_prompt_is_two_lines_without_leading_blank() {
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  local line_count first_line

  line_count="$(awk 'END { print NR }' "$TEST_VISIBLE_OUTPUT")"
  [[ "$line_count" -eq 2 ]] || {
    printf 'expected 2 prompt lines, got %s:\n' "$line_count" >&2
    cat -v "$TEST_VISIBLE_OUTPUT" >&2
    return 1
  }
  IFS= read -r first_line <"$TEST_VISIBLE_OUTPUT" || [[ -n "$first_line" ]]
  [[ -n "$first_line" ]]
}

git_test() {
  GIT_CONFIG_GLOBAL="$TEST_GIT_CONFIG" \
    GIT_CONFIG_NOSYSTEM=1 \
    GIT_AUTHOR_NAME='Starship Test' \
    GIT_AUTHOR_EMAIL='starship-test@example.invalid' \
    GIT_COMMITTER_NAME='Starship Test' \
    GIT_COMMITTER_EMAIL='starship-test@example.invalid' \
    git -c user.name='Starship Test' -c user.email='starship-test@example.invalid' "$@"
}

init_git_repo() {
  local repo="$1"
  mkdir -p "$repo"
  git_test -C "$repo" init --initial-branch=main >/dev/null
  printf 'base\n' >"$repo/tracked.txt"
  git_test -C "$repo" add tracked.txt
  git_test -C "$repo" commit -m initial >/dev/null
}

init_git_remote() {
  local repo="$1" bare="$2"
  git_test init --bare --initial-branch=main "$bare" >/dev/null
  init_git_repo "$repo"
  git_test -C "$repo" remote add origin "$bare"
  git_test -C "$repo" push --set-upstream origin main >/dev/null
}

@test "tracked Starship config renders a two-line prompt with no diagnostics" {
  run capture_prompt

  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  assert_prompt_is_two_lines_without_leading_blank
}

@test "tracked right_format renders status duration and job indicators" {
  run capture_right_prompt 1 2000 2

  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '1✘' "$TEST_VISIBLE_OUTPUT" || {
    cat -v "$TEST_VISIBLE_OUTPUT" >&2
    return 1
  }
  grep -Fq '2s' "$TEST_VISIBLE_OUTPUT" || {
    cat -v "$TEST_VISIBLE_OUTPUT" >&2
    return 1
  }
  grep -Fq '2⧾' "$TEST_VISIBLE_OUTPUT" || {
    cat -v "$TEST_VISIBLE_OUTPUT" >&2
    return 1
  }
}

@test "username aliases and SSH hostname detection are controllable" {
  TEST_STARSHIP_CONFIG="$BATS_TEST_TMPDIR/username-hidden.toml"
  run capture_module username
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  [[ ! -s "$TEST_OUTPUT" ]]

  TEST_STARSHIP_CONFIG="$BATS_TEST_TMPDIR/username-visible.toml"
  run capture_module username
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq 'starship-test@' "$TEST_VISIBLE_OUTPUT"

  unset TEST_STARSHIP_CONFIG
  run capture_module hostname
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  [[ ! -s "$TEST_OUTPUT" ]]

  TEST_SSH_CONNECTION='127.0.0.1 127.0.0.1 12345 22'
  run capture_module hostname
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  [[ -s "$TEST_OUTPUT" ]]
}

@test "Java requires project markers and renders a deterministic version" {
  local java_home="$BATS_TEST_TMPDIR/java-home"
  mkdir -p "$java_home/bin"
  cat >"$java_home/bin/java" <<'SH'
#!/bin/sh
printf '%s\n' 'OpenJDK 64-Bit Server VM (21.0.4+7) for test JRE (21.0.4), built on 2024-07-16'
SH
  chmod +x "$java_home/bin/java"
  mkdir -p "$BATS_TEST_TMPDIR/empty" "$BATS_TEST_TMPDIR/maven" "$BATS_TEST_TMPDIR/source"
  TEST_JAVA_HOME="$java_home"

  cd "$BATS_TEST_TMPDIR/empty"
  run capture_module java
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  [[ ! -s "$TEST_OUTPUT" ]]

  touch "$BATS_TEST_TMPDIR/maven/pom.xml"
  cd "$BATS_TEST_TMPDIR/maven"
  run capture_module java
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '21.0' "$TEST_VISIBLE_OUTPUT" || {
    cat -v "$TEST_VISIBLE_OUTPUT" >&2
    cat "$TEST_STDERR" >&2
    return 1
  }

  touch "$BATS_TEST_TMPDIR/source/Example.java"
  cd "$BATS_TEST_TMPDIR/source"
  run capture_module java
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '21.0' "$TEST_VISIBLE_OUTPUT" || {
    cat -v "$TEST_VISIBLE_OUTPUT" >&2
    cat "$TEST_STDERR" >&2
    return 1
  }
}

@test "Python requires an active virtual environment and renders its version" {
  cat >"$TEST_BIN_DIR/python" <<'SH'
#!/bin/sh
printf '%s\n' 'Python 3.11.8'
SH
  chmod +x "$TEST_BIN_DIR/python"
  mkdir -p "$BATS_TEST_TMPDIR/project" "$BATS_TEST_TMPDIR/venv/bin"
  cp -f "$TEST_BIN_DIR/python" "$BATS_TEST_TMPDIR/venv/bin/python"
  chmod +x "$BATS_TEST_TMPDIR/venv/bin/python"
  touch "$BATS_TEST_TMPDIR/project/main.py"
  TEST_EXTRA_PATH="$BATS_TEST_TMPDIR/venv/bin"
  cd "$BATS_TEST_TMPDIR/project"

  run capture_module python
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  [[ ! -s "$TEST_OUTPUT" ]]

  TEST_VIRTUAL_ENV="$BATS_TEST_TMPDIR/venv"
  run capture_module python
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '3.11' "$TEST_VISIBLE_OUTPUT"
  grep -Fq 'venv' "$TEST_VISIBLE_OUTPUT"
}

@test "Git modules are absent outside a repository and show only the branch when clean" {
  mkdir -p "$BATS_TEST_TMPDIR/outside"
  cd "$BATS_TEST_TMPDIR/outside"
  for module in git_branch git_status git_state; do
    run capture_module "$module"
    [[ "$status" -eq 0 ]]
    assert_no_starship_diagnostics
    [[ ! -s "$TEST_OUTPUT" ]]
  done

  init_git_repo "$BATS_TEST_TMPDIR/repo"
  cd "$BATS_TEST_TMPDIR/repo"
  run capture_module git_branch
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq main "$TEST_VISIBLE_OUTPUT"

  run capture_module git_status
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  [[ ! -s "$TEST_OUTPUT" ]]
  run capture_prompt
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq main "$TEST_VISIBLE_OUTPUT"
  if grep -Fq '△' "$TEST_VISIBLE_OUTPUT"; then
    return 1
  fi

  run capture_module git_state
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  [[ ! -s "$TEST_OUTPUT" ]]
}

@test "tracked changes show the triangle, untracked files stay hidden, and stash state renders" {
  local repo="$BATS_TEST_TMPDIR/repo"
  init_git_repo "$repo"
  cd "$repo"

  printf 'modified\n' >>tracked.txt
  run capture_module git_status
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '△' "$TEST_VISIBLE_OUTPUT"
  run capture_prompt
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq main "$TEST_VISIBLE_OUTPUT"
  grep -Fq '△' "$TEST_VISIBLE_OUTPUT"

  git_test add tracked.txt
  run capture_module git_status
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '△' "$TEST_VISIBLE_OUTPUT"
  git_test commit -m staged >/dev/null

  printf 'untracked\n' >untracked.txt
  run capture_module git_status
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  [[ ! -s "$TEST_VISIBLE_OUTPUT" ]]

  git_test add untracked.txt
  git_test commit -m tracked >/dev/null
  printf 'stash me\n' >>tracked.txt
  git_test stash push -m starship-test >/dev/null
  run capture_module git_status
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '≡' "$TEST_VISIBLE_OUTPUT"

  printf 'combined\n' >>tracked.txt
  run capture_module git_status
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '△' "$TEST_VISIBLE_OUTPUT"
  grep -Fq '≡' "$TEST_VISIBLE_OUTPUT"
}

@test "Git status shows ahead behind diverged and synchronized states" {
  local repo="$BATS_TEST_TMPDIR/repo" bare="$BATS_TEST_TMPDIR/upstream.git"
  local peer="$BATS_TEST_TMPDIR/peer"
  mkdir -p "$BATS_TEST_TMPDIR"
  init_git_remote "$repo" "$bare"
  git_test clone --branch main "$bare" "$peer" >/dev/null 2>&1
  git_test -C "$repo" config user.name 'Starship Test'
  git_test -C "$repo" config user.email 'starship-test@example.invalid'
  git_test -C "$peer" config user.name 'Starship Test'
  git_test -C "$peer" config user.email 'starship-test@example.invalid'
  cd "$repo"

  printf 'ahead\n' >ahead.txt
  git_test add ahead.txt
  git_test commit -m ahead >/dev/null
  run capture_module git_status
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '↑' "$TEST_VISIBLE_OUTPUT"
  if grep -Fq '↓' "$TEST_VISIBLE_OUTPUT"; then
    return 1
  fi

  git_test -C "$repo" push origin main >/dev/null
  git_test -C "$peer" pull --rebase origin main >/dev/null
  printf 'behind\n' >"$peer/behind.txt"
  git_test -C "$peer" add behind.txt
  git_test -C "$peer" commit -m behind >/dev/null
  git_test -C "$peer" push origin main >/dev/null
  git_test -C "$repo" fetch origin >/dev/null
  run capture_module git_status
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '↓' "$TEST_VISIBLE_OUTPUT" || {
    cat -v "$TEST_VISIBLE_OUTPUT" >&2
    git_test -C "$repo" status -sb >&2
    git_test -C "$repo" rev-list --left-right --count main...origin/main >&2
    return 1
  }
  if grep -Fq '↑' "$TEST_VISIBLE_OUTPUT"; then
    return 1
  fi

  printf 'diverged\n' >diverged.txt
  git_test add diverged.txt
  git_test commit -m diverged >/dev/null
  run capture_module git_status
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq '⇕' "$TEST_VISIBLE_OUTPUT"

  git_test pull --no-rebase origin main >/dev/null
  git_test push origin main >/dev/null
  run capture_module git_status
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  if grep -Eq '↑|↓|⇕' "$TEST_VISIBLE_OUTPUT"; then
    cat -v "$TEST_VISIBLE_OUTPUT" >&2
    return 1
  fi
}

@test "Git state appears during a deterministic merge conflict" {
  local repo="$BATS_TEST_TMPDIR/repo"
  init_git_repo "$repo"
  git_test -C "$repo" checkout -b ours >/dev/null
  printf 'ours\n' >"$repo/tracked.txt"
  git_test -C "$repo" commit -am ours >/dev/null
  git_test -C "$repo" checkout -b theirs HEAD~1 >/dev/null
  printf 'theirs\n' >"$repo/tracked.txt"
  git_test -C "$repo" commit -am theirs >/dev/null
  git_test -C "$repo" checkout ours >/dev/null
  if git_test -C "$repo" merge theirs >/dev/null 2>&1; then
    printf '%s\n' 'expected the test branches to conflict' >&2
    return 1
  fi
  printf 'resolved\n' >"$repo/tracked.txt"
  git_test -C "$repo" add tracked.txt

  cd "$repo"
  run capture_module git_state
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fq 'MERGING' "$TEST_VISIBLE_OUTPUT"

  run capture_prompt
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  assert_prompt_is_two_lines_without_leading_blank
  grep -Fq 'ours MERGING' "$TEST_VISIBLE_OUTPUT"
}

@test "Git rebase progress appears in the module and full prompt" {
  local repo="$BATS_TEST_TMPDIR/repo" branch
  init_git_repo "$repo"
  git_test -C "$repo" checkout -b topic >/dev/null
  printf 'first\n' >"$repo/first.txt"
  git_test -C "$repo" add first.txt
  git_test -C "$repo" commit -m first >/dev/null
  printf 'topic\n' >"$repo/tracked.txt"
  git_test -C "$repo" commit -am second >/dev/null
  git_test -C "$repo" checkout main >/dev/null
  printf 'main\n' >"$repo/tracked.txt"
  git_test -C "$repo" commit -am upstream >/dev/null
  git_test -C "$repo" checkout topic >/dev/null

  if git_test -C "$repo" -c rebase.backend=merge rebase main >/dev/null 2>&1; then
    printf '%s\n' 'expected the second rebased commit to conflict' >&2
    return 1
  fi
  [[ -f "$repo/first.txt" ]]
  [[ -f "$repo/.git/rebase-merge/stopped-sha" ]]
  grep -Fxq '2' "$repo/.git/rebase-merge/msgnum"
  grep -Fxq '2' "$repo/.git/rebase-merge/end"

  cd "$repo"
  run capture_module git_state
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  grep -Fxq ' REBASING 2/2' "$TEST_VISIBLE_OUTPUT"

  run capture_module git_branch
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  IFS= read -r branch <"$TEST_VISIBLE_OUTPUT" || [[ -n "$branch" ]]
  [[ -n "$branch" ]]

  run capture_prompt
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  assert_prompt_is_two_lines_without_leading_blank
  grep -Fq "$branch REBASING 2/2" "$TEST_VISIBLE_OUTPUT"
}

@test "malformed config is diagnosed and add_newline=true is caught by the layout check" {
  printf 'format = "[broken"\n' >"$BATS_TEST_TMPDIR/malformed.toml"
  TEST_STARSHIP_CONFIG="$BATS_TEST_TMPDIR/malformed.toml"
  run capture_prompt
  [[ "$status" -eq 0 ]]
  grep -Eiq 'ERROR|Error parsing' "$TEST_STDERR"

  find "$TEST_XDG_CACHE_HOME" "$TEST_STARSHIP_CACHE" -type f -delete
  TEST_STARSHIP_CONFIG="$BATS_TEST_TMPDIR/leading-newline.toml"
  sed 's/^add_newline = false$/add_newline = true/' "$STARSHIP_CONFIG" >"$TEST_STARSHIP_CONFIG"
  run capture_prompt
  [[ "$status" -eq 0 ]]
  assert_no_starship_diagnostics
  strip_starship_ansi "$TEST_OUTPUT" "$TEST_VISIBLE_OUTPUT"
  IFS= read -r first_line <"$TEST_VISIBLE_OUTPUT" || [[ -n "$first_line" ]]
  [[ -z "$first_line" ]]
}

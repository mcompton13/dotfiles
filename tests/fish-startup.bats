#!/usr/bin/env bats
# Bats supplies test-directory variables and run's status/output (SC2154).
# shellcheck disable=SC2154

# Pinned in mise.toml [env] so it stays in sync with the other tool versions.
FISH_VERSION="${TEST_FISH_VERSION:?run through ./mise run test}"

setup() {
  ROOT="$(cd "$BATS_TEST_DIRNAME/.." && pwd)"
  FISH_SOURCE="$ROOT/dotfiles/dot_config/private_fish"
  FIXTURES="$BATS_TEST_DIRNAME/fixtures/fish-startup"
  FISH_BIN="$("$ROOT/mise" exec fish@"$FISH_VERSION" -- which fish)"
  FZF_BIN="$("$ROOT/mise" which fzf)"
  ATUIN_BIN="$("$ROOT/mise" which atuin)"
  CHEZMOI_BIN="$("$ROOT/mise" which chezmoi)"
  TEST_HOME="$BATS_TEST_TMPDIR/home"
  TEST_XDG_CONFIG_HOME="$BATS_TEST_TMPDIR/config"
  TEST_XDG_DATA_HOME="$BATS_TEST_TMPDIR/data-home"
  TEST_XDG_DATA_DIRS="$BATS_TEST_TMPDIR/data-dirs"
  TEST_XDG_CACHE_HOME="$BATS_TEST_TMPDIR/cache"
  TEST_XDG_STATE_HOME="$BATS_TEST_TMPDIR/state"
  TEST_CONFIG="$TEST_XDG_CONFIG_HOME/fish"
  TEST_HOMEBREW_PATH="$BATS_TEST_TMPDIR/homebrew/bin"
  TEST_ORBSTACK_PATH="$BATS_TEST_TMPDIR/orbstack/bin"
  TEST_MISE_PREFIX="$BATS_TEST_TMPDIR/mise"
  TEST_EVENT_LOG="$BATS_TEST_TMPDIR/events.log"
  TEST_STARSHIP_LOG="$BATS_TEST_TMPDIR/starship.log"
  TEST_PROJECT_ROOT="$BATS_TEST_TMPDIR/project"
  TEST_PATH="$TEST_HOMEBREW_PATH:/usr/bin:/bin"

  mkdir -p \
    "$TEST_HOME/bin" \
    "$TEST_HOME/.orbstack/shell" \
    "$TEST_HOME/.local/share/mise/shims" \
    "$TEST_CONFIG" \
    "$TEST_XDG_DATA_HOME" \
    "$TEST_XDG_DATA_DIRS/fish/vendor_conf.d" \
    "$TEST_XDG_CACHE_HOME" \
    "$TEST_XDG_STATE_HOME" \
    "$TEST_HOMEBREW_PATH" \
    "$TEST_ORBSTACK_PATH" \
    "$TEST_MISE_PREFIX/bin" \
    "$TEST_PROJECT_ROOT/.mise/installs/demo/1/bin"
  cp -Rf "$FISH_SOURCE/conf.d" "$TEST_CONFIG/"
  cp -Rf "$FISH_SOURCE/functions" "$TEST_CONFIG/"
  cp -Rf "$FISH_SOURCE/completions" "$TEST_CONFIG/"

  cp -f "$FIXTURES/homebrew-bin/"* "$TEST_HOMEBREW_PATH/"
  ln -s "$FZF_BIN" "$TEST_HOMEBREW_PATH/fzf"
  ln -s "$ATUIN_BIN" "$TEST_HOMEBREW_PATH/atuin"
  cp -f "$FIXTURES/home-bin/"* "$TEST_HOME/bin/"
  cp -f "$FIXTURES/mise-prefix-bin/"* "$TEST_MISE_PREFIX/bin/"
  cp -f "$FIXTURES/shims/"* "$TEST_HOME/.local/share/mise/shims/"
  cp -f "$FIXTURES/project-bin/"* "$TEST_PROJECT_ROOT/.mise/installs/demo/1/bin/"
  cp -f "$FIXTURES/conf.d/"* "$TEST_CONFIG/conf.d/"
  cp -f "$FIXTURES/orbstack/init2.fish" "$TEST_HOME/.orbstack/shell/"
  # Proves vendor snippets load only from this controlled XDG_DATA_DIRS path.
  cp -f "$FIXTURES/vendor/"* "$TEST_XDG_DATA_DIRS/fish/vendor_conf.d/"
}

fish_run() {
  env -i \
    HOME="$TEST_HOME" \
    USER=fish-test \
    SHELL=/bin/sh \
    TERM=dumb \
    LANG=C \
    PATH="$TEST_PATH" \
    XDG_CONFIG_HOME="$TEST_XDG_CONFIG_HOME" \
    XDG_DATA_HOME="$TEST_XDG_DATA_HOME" \
    XDG_DATA_DIRS="$TEST_XDG_DATA_DIRS" \
    XDG_CACHE_HOME="$TEST_XDG_CACHE_HOME" \
    XDG_STATE_HOME="$TEST_XDG_STATE_HOME" \
    MISE_FISH_AUTO_ACTIVATE="${TEST_MISE_FISH_AUTO_ACTIVATE-}" \
    TEST_EVENT_LOG="$TEST_EVENT_LOG" \
    TEST_STARSHIP_LOG="$TEST_STARSHIP_LOG" \
    TEST_HOMEBREW_PATH="$TEST_HOMEBREW_PATH" \
    TEST_MISE_PREFIX="$TEST_MISE_PREFIX" \
    TEST_ORBSTACK_PATH="$TEST_ORBSTACK_PATH" \
    PROJECT_ROOT="$TEST_PROJECT_ROOT" \
    "$FISH_BIN" "$@"
}

assert_starship_init_called() {
  local init_command init_count
  IFS= read -r init_command <"$TEST_STARSHIP_LOG"
  [[ "$init_command" = 'init fish --print-full-init' ]]
  init_count="$(wc -l <"$TEST_STARSHIP_LOG")"
  [[ "$init_count" -eq 1 ]]
}

assert_event_before() {
  local first_line second_line
  first_line="$(grep -nFx "$1" "$TEST_EVENT_LOG")"
  second_line="$(grep -nFx "$2" "$TEST_EVENT_LOG")"
  first_line="${first_line%%:*}"
  second_line="${second_line%%:*}"
  [[ "$first_line" -lt "$second_line" ]]
}

assert_event_absent() {
  if grep -Fq "$1" "$TEST_EVENT_LOG"; then
    return 1
  fi
}

assert_single_interactive_activation() {
  local activation_count
  activation_count="$(grep -Fxc 'mise:activate fish' "$TEST_EVENT_LOG" || true)"
  [[ "$activation_count" -eq 1 ]]
}

@test "Fish scripts parse and a broken syntax fixture is rejected" {
  for script in \
    "$FISH_SOURCE"/conf.d/*.fish \
    "$FISH_SOURCE"/functions/*.fish \
    "$FISH_SOURCE"/completions/*.fish; do
    [[ -L "$script" ]] && continue
    run "$FISH_BIN" --no-config -n "$script"
    [[ "$status" -eq 0 ]] || {
      printf 'Fish syntax failed in %s:\n%s\n' "$script" "$output" >&2
      return 1
    }
  done

  if "$FISH_BIN" --no-config -n "$FIXTURES/negative/broken-syntax.fish" \
    >/dev/null 2>&1; then
    printf 'broken Fish syntax fixture was accepted\n' >&2
    return 1
  fi
}

@test "conf.d startup order and baseline PATH are preserved" {
  run fish_run -i "$FIXTURES/checks/path-order.fish"
  [[ "$status" -eq 0 ]]
  assert_event_before 'orbstack-init' 'baseline-complete'
  assert_event_before 'baseline-complete' 'mise:activate fish'
  assert_event_before 'mise:activate fish' 'mise-complete'
  assert_event_before 'mise-complete' 'ordinary-complete'
  assert_single_interactive_activation
}

@test "the PATH-order assertion rejects a broken baseline fixture" {
  cp -f "$FIXTURES/negative/user-paths-appended.fish" \
    "$TEST_CONFIG/conf.d/__user-paths.fish"

  run fish_run -i "$FIXTURES/checks/path-order.fish"
  [[ "$status" -ne 0 ]]
}

@test "enabled interactive mise activation runs once and substitutes the wrapper path" {
  run fish_run -i -c 'mise wrapper-probe'

  [[ "$status" -eq 0 ]]
  assert_single_interactive_activation
  grep -Fqx 'mise:wrapper-probe' "$TEST_EVENT_LOG"
  assert_event_absent 'prefix:wrapper-probe'
}

@test "disabled mise activation does not invoke brew or mise" {
  TEST_MISE_FISH_AUTO_ACTIVATE=0
  run fish_run -i -c 'exit'

  [[ "$status" -eq 0 ]]
  assert_event_absent 'brew:'
  assert_event_absent 'mise:'
}

@test "a duplicate activation fixture is rejected by the activation assertion" {
  cp -f "$FIXTURES/negative/duplicate-mise-activation.fish" \
    "$TEST_CONFIG/conf.d/mise-activate.fish"

  run fish_run -i -c 'exit'
  [[ "$status" -eq 0 ]]
  [[ "$(grep -Fxc 'mise:activate fish' "$TEST_EVENT_LOG" || true)" -eq 2 ]] || {
    cat "$TEST_EVENT_LOG" >&2
    return 1
  }

  if assert_single_interactive_activation; then
    printf 'duplicate mise activation was not detected\n' >&2
    return 1
  fi
}

@test "vendor config loads only from the isolated test tree" {
  # Fish, not the enclosing Bash test, must expand these variables.
  # shellcheck disable=SC2016
  run fish_run -i -c 'printf "%s\n" $__fish_vendor_confdirs $__fish_vendor_funcdirs $__fish_vendor_compdirs'
  [[ "$status" -eq 0 ]]
  grep -Fqx 'vendor-sentinel' "$TEST_EVENT_LOG" || {
    printf 'vendor sentinel did not run: isolated vendor dir was not loaded\n' >&2
    return 1
  }

  # Fish compiles in system vendor dirs (e.g. /usr/local/share/fish/vendor_conf.d)
  # that no environment variable can redirect; a host snippet there would make
  # these tests environment-dependent, so fail loudly instead.
  local dir
  while IFS= read -r dir; do
    [[ -n "$dir" ]] || continue
    [[ "$dir" == "$BATS_TEST_TMPDIR"/* ]] && continue
    if compgen -G "$dir/*.fish" >/dev/null; then
      printf 'host vendor Fish files would affect startup: %s\n' "$dir" >&2
      printf 'Remove them or run the tests on a clean host.\n' >&2
      return 1
    fi
  done <<<"$output"
}

@test "the user-level mise-activate.fish mask shadows the vendor snippet" {
  run fish_run -i -c 'exit'

  [[ "$status" -eq 0 ]]
  assert_single_interactive_activation
}

@test "removing the mise-activate.fish mask lets the vendor snippet activate twice" {
  rm -f "$TEST_CONFIG/conf.d/mise-activate.fish"

  run fish_run -i -c 'exit'

  [[ "$status" -eq 0 ]]
  [[ "$(grep -Fxc 'mise:activate fish' "$TEST_EVENT_LOG" || true)" -eq 2 ]]
}

@test "non-interactive shims take precedence and resolve a project tool" {
  run fish_run "$FIXTURES/checks/project-tool.fish"

  [[ "$status" -eq 0 ]]
  [[ "$(grep -Fxc 'mise:activate fish --shims' "$TEST_EVENT_LOG" || true)" -eq 1 ]]
  assert_event_absent 'brew:'
}

@test "optional OrbStack startup is skipped when missing and failures stay visible" {
  rm -f "$TEST_HOME/.orbstack/shell/init2.fish"
  run fish_run -i -c 'exit'
  [[ "$status" -eq 0 ]]
  assert_event_absent 'orbstack-init'
  run fish_run -i "$FIXTURES/checks/orbstack-skipped.fish"
  [[ "$status" -eq 0 ]]

  cp -f "$FIXTURES/negative/orbstack-init-failure.fish" \
    "$TEST_HOME/.orbstack/shell/init2.fish"
  run fish_run -i -c 'exit'
  [[ "$output" == *orb-init-failure-sentinel-command* ]]
}

@test "interactive Fish sources generated Starship init from PATH" {
  # Fish, not the enclosing Bash test, must expand the generated init's variables.
  # shellcheck disable=SC2016
  run fish_run -i -c 'fish_prompt; printf "\n"; fish_right_prompt; printf "\n%s\n%s\n" "$STARSHIP_SHELL" "$VIRTUAL_ENV_DISABLE_PROMPT"'

  [[ "$status" -eq 0 ]]
  [[ "$output" == *starship-prompt-sentinel* ]]
  [[ "$output" == *starship-right-prompt-sentinel* ]]
  [[ "$output" == *$'\nfish\n1'* ]]
  assert_starship_init_called
}

@test "non-interactive Fish does not invoke Starship" {
  : >"$TEST_STARSHIP_LOG"
  run fish_run -c 'exit'

  [[ "$status" -eq 0 ]]
  [[ ! -s "$TEST_STARSHIP_LOG" ]]
}

@test "missing Starship leaves an existing prompt intact and reports the error" {
  cp -f "$FIXTURES/checks/starship-existing-prompt.fish" \
    "$TEST_CONFIG/conf.d/__00-starship-existing-prompt.fish"
  rm -f "$TEST_HOMEBREW_PATH/starship"

  run fish_run -i -c 'fish_prompt'

  [[ "$status" -eq 0 ]]
  [[ "$output" == *existing-prompt-sentinel* ]]
  [[ "$output" == *"starship: executable not found"* ]]
  [[ ! -e "$TEST_STARSHIP_LOG" ]]
}

@test "vi, Atuin, and fzf bindings remain active" {
  bats_require_minimum_version 1.5.0
  run --separate-stderr fish_run -i "$FIXTURES/checks/bindings.fish"

  [[ "$status" -eq 0 ]] || {
    printf 'Fish bindings check failed (status %s):\n%s\n%s\n' \
      "$status" "$stderr" "$output" >&2
    return 1
  }
  # Interactive initialization emits cursor-control sequences on stdout.
  [[ -z "$stderr" ]]
}

@test "the bindings assertion reports the key map and actual binding on failure" {
  # Fish, not the enclosing Bash test, expands argv.
  # shellcheck disable=SC2016
  run fish_run -i -c 'bind -M insert \cr backward-char; source "$argv[1]"' \
    "$FIXTURES/checks/bindings.fish"

  [[ "$status" -ne 0 ]]
  [[ "$output" == *"Expected _atuin_search for "*" in insert key map; got:"* ]]
  [[ "$output" == *backward-char* ]]
}

@test "Atuin records history except in private mode" {
  # Fish, not the enclosing Bash test, expands the variables in this command.
  # shellcheck disable=SC2016
  run fish_run -i -c 'set -g fish_private_mode 1; _atuin_preexec private-mode-sentinel; test -z "$ATUIN_HISTORY_ID"; or exit 1; set -e fish_private_mode; _atuin_preexec history-recording-sentinel; test -n "$ATUIN_HISTORY_ID"'

  [[ "$status" -eq 0 ]]
}

@test "non-interactive Fish does not initialize fzf or require its executable" {
  rm -f "$TEST_HOMEBREW_PATH/fzf"

  run fish_run -c 'functions -q fzf-file-widget; and exit 1; exit 0'

  [[ "$status" -eq 0 ]]
  [[ -z "$output" ]]
}

@test "missing fzf reports the error and preserves Atuin bindings" {
  rm -f "$TEST_HOMEBREW_PATH/fzf"

  run fish_run -i -c 'functions -q fzf-file-widget; and exit 1; bind \cr | string match -q "*_atuin_search*"; or exit 1; bind -M insert \cr | string match -q "*_atuin_search*"'

  [[ "$status" -eq 0 ]]
  [[ "$output" == 'fzf: executable not found; Fish key bindings were not initialized' ]]
}

@test "vendor mask, removed snippets, README, and fish_variables state remain correct" {
  if grep -Eq '^[[:space:]]*[^#[:space:]]' "$FISH_SOURCE/conf.d/mise-activate.fish"; then
    return 1
  fi
  [[ ! -e "$FISH_SOURCE/conf.d/orbstack.fish" ]]
  [[ ! -e "$FISH_SOURCE/fish_variables" ]]
  [[ -f "$FISH_SOURCE/conf.d/README.md" ]]

  run "$CHEZMOI_BIN" --source "$ROOT" --destination "$TEST_HOME" \
    managed "$TEST_HOME/.config/fish/conf.d/README.md"
  [[ "$status" -eq 0 ]]
  [[ -z "$output" ]]

  TEST_CHEZMOI_SOURCE="$BATS_TEST_TMPDIR/chezmoi-source"
  mkdir -p "$TEST_CHEZMOI_SOURCE/dot_config/private_fish"
  cp -f "$ROOT/dotfiles/.chezmoiignore" "$TEST_CHEZMOI_SOURCE/.chezmoiignore"
  : >"$TEST_CHEZMOI_SOURCE/dot_config/private_fish/fish_variables"
  run "$CHEZMOI_BIN" --source "$TEST_CHEZMOI_SOURCE" --destination "$TEST_HOME" ignored
  [[ "$status" -eq 0 ]]
  [[ "$output" == *".config/fish/fish_variables"* ]]
}

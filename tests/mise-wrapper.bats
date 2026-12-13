#!/usr/bin/env bats

setup() {
  # Bats supplies these paths for each test.
  # shellcheck disable=SC2154
  mkdir -p "$BATS_TEST_TMPDIR/bin" "$BATS_TEST_TMPDIR/mise/bin"
  # shellcheck disable=SC2154
  cp -f "$BATS_TEST_DIRNAME/../dotfiles/bin/executable_mise" "$BATS_TEST_TMPDIR/bin/mise"
  cat >"$BATS_TEST_TMPDIR/bin/brew" <<'SH'
#!/bin/sh
[ "$1" = "--prefix" ] && [ "$2" = "mise" ] || exit 1
printf '%s/mise\n' "$BATS_TEST_TMPDIR"
SH
  cat >"$BATS_TEST_TMPDIR/mise/bin/mise" <<'SH'
#!/bin/sh
if [ "${PATH%%:*}" != "$BATS_TEST_TMPDIR/mise/bin" ]; then
  echo "Shim generation would select the wrapper" >&2
  exit 1
fi
if [ "$1" != "env" ]; then
  printf '%s\n' "$@"
fi
SH
  chmod +x "$BATS_TEST_TMPDIR/bin/mise" "$BATS_TEST_TMPDIR/bin/brew" "$BATS_TEST_TMPDIR/mise/bin/mise"
}

@test "mise wrapper puts the real mise first on PATH for env queries and reshim" {
  run env PATH="$BATS_TEST_TMPDIR/bin:$PATH" mise reshim --force

  [[ "$status" -eq 0 ]]
  [[ "$output" = $'reshim\n--force' ]]
}

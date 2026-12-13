#!/usr/bin/env bats

@test "smartpage removes non-TTY-only arguments before invoking the command" {
  # Bats supplies the test directory.
  # shellcheck disable=SC2154
  run bash "$BATS_TEST_DIRNAME/../dotfiles/bin/executable_smartpage" \
    1 printf ignored '%s\n' forwarded

  [[ "$status" -eq 0 ]]
  [[ "$output" = "forwarded" ]]
}

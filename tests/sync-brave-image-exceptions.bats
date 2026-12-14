#!/usr/bin/env bats

setup() {
  bats_require_minimum_version 1.5.0
  # Bats supplies these paths for each test.
  # shellcheck disable=SC2154
  repo="$BATS_TEST_TMPDIR/repo"
  # shellcheck disable=SC2154
  fixtures="$BATS_TEST_DIRNAME/fixtures/sync-brave-image-exceptions"
  home="$BATS_TEST_TMPDIR/home"
  relative_template='dotfiles/Library/private_Application Support/private_BraveSoftware/private_Brave-Browser/private_Default/modify_private_Preferences'
  template="$repo/$relative_template"
  preferences="$home/Library/Application Support/BraveSoftware/Brave-Browser/Default/Preferences"
  mkdir -p "$repo/.mise/tasks" "$(dirname "$template")" "$(dirname "$preferences")"
  # shellcheck disable=SC2154
  cp -f "$BATS_TEST_DIRNAME/../.mise/tasks/sync-brave-image-exceptions.py" "$repo/.mise/tasks/"
  chmod +x "$repo/.mise/tasks/sync-brave-image-exceptions.py"
  cp -f "$fixtures/curated.tmpl" "$template"
  cp -f "$template" "$BATS_TEST_TMPDIR/original"
  cp -f "$fixtures/preferences.json" "$preferences"
  cp -f "$preferences" "$BATS_TEST_TMPDIR/Preferences.original"
  git -C "$repo" init --quiet
  git -C "$repo" add -- "$relative_template"
  git -C "$repo" -c user.name=Test -c user.email=test@example.invalid \
    -c core.hooksPath=/dev/null commit --quiet -m "Track fixture template"
}

sync_image_exceptions() {
  run env HOME="$home" MISE_PROJECT_ROOT="$repo" usage_dry_run="${1:-false}" \
    python3 "$repo/.mise/tasks/sync-brave-image-exceptions.py"
}

confirm_sync() {
  printf '%s\n' "$1" | env HOME="$home" MISE_PROJECT_ROOT="$repo" usage_dry_run=false \
    python3 "$repo/.mise/tasks/sync-brave-image-exceptions.py"
}

assert_pattern_absent() {
  local result=0
  grep -Fq "$1" "$template" || result=$?
  [[ "$result" -eq 1 ]]
}

prepare_mise_task() {
  local python_version
  python_version="$("$BATS_TEST_DIRNAME/../mise" --cd "$BATS_TEST_DIRNAME/.." current python)"
  python3 - "$repo/mise.toml" "$home" "$python_version" <<'PY'
import json
from pathlib import Path
import sys

destination, home, python_version = sys.argv[1:]
Path(destination).write_text(
    f"[tools]\npython = {json.dumps(python_version)}\n\n"
    f"[env]\nHOME = {json.dumps(home)}\n"
)
PY
}

run_mise_task() {
  run env MISE_TRUSTED_CONFIG_PATHS="$repo" \
    "$BATS_TEST_DIRNAME/../mise" --cd "$repo" run sync-brave-image-exceptions "$@"
}

@test "negative pattern assertions reject matches and unreadable templates" {
  run assert_pattern_absent 'not-in-template'
  [[ "$status" -eq 0 ]]
  run assert_pattern_absent 'example.invalid'
  [[ "$status" -ne 0 ]]
  rm -f "$template"
  run assert_pattern_absent 'not-in-template'
  [[ "$status" -ne 0 ]]
}

@test "mise owns help and rejects unknown flags without running the script" {
  prepare_mise_task
  rm -f "$preferences"
  run_mise_task --help
  [[ "$status" -eq 0 ]]
  [[ "$output" == *'--dry-run'* ]]
  run_mise_task --unknown
  [[ "$status" -ne 0 ]]
  cmp "$template" "$BATS_TEST_TMPDIR/original"
}

@test "mise dry-run supplies the fixture project root and does not write or prompt" {
  prepare_mise_task
  printf 'Local edit.\n' >>"$template"
  cp -f "$template" "$BATS_TEST_TMPDIR/modified"
  run_mise_task --dry-run </dev/null
  [[ "$status" -eq 0 ]]
  [[ "$output" == *'Dry run only'* ]]
  [[ "$output" == *'[*.]new.invalid,*'* ]]
  [[ "$output" != *'uncommitted changes'* ]]
  cmp "$template" "$BATS_TEST_TMPDIR/modified"
}

@test "mise writes by default when the template is clean" {
  prepare_mise_task
  run_mise_task
  [[ "$status" -eq 0 ]]
  grep -Fq '"[*.]new.invalid,*"' "$template"
  cmp "$preferences" "$BATS_TEST_TMPDIR/Preferences.original"
}

@test "running outside mise fails explicitly before touching files" {
  run env -u MISE_PROJECT_ROOT HOME="$home" python3 "$repo/.mise/tasks/sync-brave-image-exceptions.py"
  [[ "$status" -ne 0 ]]
  [[ "$output" == *'Run this script through ./mise run sync-brave-image-exceptions.'* ]]
  cmp "$template" "$BATS_TEST_TMPDIR/original"
}

@test "preview shows only allowed additions without writing source or live profile" {
  sync_image_exceptions true
  [[ "$status" -eq 0 ]]
  [[ "$output" == *'[*.]new.invalid,*'* ]]
  [[ "$output" != *'blocked.invalid'* ]]
  [[ "$output" != *'unset.invalid'* ]]
  [[ "$output" != *'do-not-copy'* ]]
  cmp "$template" "$BATS_TEST_TMPDIR/original"
  cmp "$preferences" "$BATS_TEST_TMPDIR/Preferences.original"
}

@test "default write normalizes new hosts, sorts, deduplicates, and preserves other content" {
  sync_image_exceptions
  [[ "$status" -eq 0 ]]
  cmp "$template" "$fixtures/merged.tmpl"
  cmp "$preferences" "$BATS_TEST_TMPDIR/Preferences.original"
  sync_image_exceptions
  [[ "$status" -eq 0 ]]
  [[ "$output" = 'No changes to image exceptions.' ]]
  cmp "$template" "$fixtures/merged.tmpl"
}

@test "absent live image exceptions do not remove curated sites" {
  printf '{}' >"$preferences"
  sync_image_exceptions
  [[ "$status" -eq 0 ]]
  grep -Fq '"[*.]example.invalid,*"' "$template"
  grep -Fq '"[*.]z.invalid,*"' "$template"
}

@test "existing parent wildcards cover subdomains but not similar domain names" {
  cp -f "$fixtures/parent-wildcard-coverage.json" "$preferences"
  sync_image_exceptions
  [[ "$status" -eq 0 ]]
  assert_pattern_absent 'shop.example.invalid'
  assert_pattern_absent 'https://example.invalid'
  grep -Fq '"[*.]notexample.invalid,*"' "$template"
  [[ "$output" == *'live image exception "https://shop.example.invalid:443,*" is superseded by parent wildcard "[*.]example.invalid,*"'* ]]
  [[ "$output" == *'live image exception "https://deep.shop.example.invalid:443,*" is superseded by parent wildcard "[*.]example.invalid,*"'* ]]
  [[ "$output" != *'live image exception "https://notexample.invalid:443,*" is superseded'* ]]
}

@test "new parent wildcards suppress redundant additions without broadening to a guessed parent" {
  cp -f "$fixtures/new-parent-wildcard.json" "$preferences"
  sync_image_exceptions
  [[ "$status" -eq 0 ]]
  grep -Fq '"[*.]new.invalid,*"' "$template"
  assert_pattern_absent 'shop.new.invalid'
  grep -Fq '"[*.]only.subdomain.invalid,*"' "$template"
  assert_pattern_absent '"[*.]subdomain.invalid,*"'
  [[ "$output" == *'live image exception "https://shop.new.invalid:443,*" is superseded by parent wildcard "[*.]new.invalid,*"'* ]]
}

@test "coverage warnings reach stderr even when dry run has no template changes" {
  bats_require_minimum_version 1.5.0
  printf '{}' >"$preferences"
  sync_image_exceptions
  [[ "$status" -eq 0 ]]
  cp -f "$template" "$BATS_TEST_TMPDIR/sorted"
  cat >"$preferences" <<'JSON'
{"profile":{"content_settings":{"exceptions":{"images":{
  "https://shop.example.invalid:443,*":{"setting":1}
}}}}}
JSON
  run --separate-stderr env HOME="$home" MISE_PROJECT_ROOT="$repo" usage_dry_run=true \
    python3 "$repo/.mise/tasks/sync-brave-image-exceptions.py"
  [[ "$status" -eq 0 ]]
  [[ "$output" = 'No changes to image exceptions.' ]]
  [[ "$stderr" = 'Warning: live image exception "https://shop.example.invalid:443,*" is superseded by parent wildcard "[*.]example.invalid,*"; skipping addition.' ]]
  cmp "$template" "$BATS_TEST_TMPDIR/sorted"
}

@test "existing exact exceptions are preserved and not broadened" {
  sed 's/\[\*\.\]example.invalid,\*/https:\/\/new.invalid:443,*/' \
    "$template" >"$BATS_TEST_TMPDIR/exact"
  cp -f "$BATS_TEST_TMPDIR/exact" "$template"
  run confirm_sync yes
  [[ "$status" -eq 0 ]]
  grep -Fq '"https://new.invalid:443,*"' "$template"
  assert_pattern_absent '"[*.]new.invalid,*"'
}

@test "IP addresses and context-specific patterns remain exact" {
  cp -f "$fixtures/exact-patterns.json" "$preferences"
  sync_image_exceptions
  [[ "$status" -eq 0 ]]
  grep -Fq '"http://192.168.1.1:80,*"' "$template"
  grep -Fq '"http://[::1]:80,*"' "$template"
  grep -Fq '"https://embed.invalid:443,https://top.invalid:443"' "$template"
}

@test "invalid live JSON fails without changing the template" {
  printf 'invalid' >"$preferences"
  sync_image_exceptions
  [[ "$status" -ne 0 ]]
  cmp "$template" "$BATS_TEST_TMPDIR/original"
}

@test "invalid preference shapes fail without changing the template" {
  for json in '[]' '{"profile":[]}' '{"profile":{"content_settings":{"exceptions":{"images":[]}}}}' \
    '{"profile":{"content_settings":{"exceptions":{"images":{"bad":1}}}}}'; do
    printf '%s' "$json" >"$preferences"
    sync_image_exceptions
    [[ "$status" -ne 0 ]]
    cmp "$template" "$BATS_TEST_TMPDIR/original"
  done
}

@test "boolean settings are not treated as image allow permissions" {
  printf '%s' '{"profile":{"content_settings":{"exceptions":{"images":{"https://boolean.invalid,*":{"setting":true}}}}}}' >"$preferences"
  sync_image_exceptions
  [[ "$status" -eq 0 ]]
  assert_pattern_absent 'boolean.invalid'
}

@test "missing live Preferences fails without changing the template" {
  rm -f "$preferences"
  sync_image_exceptions
  [[ "$status" -ne 0 ]]
  cmp "$template" "$BATS_TEST_TMPDIR/original"
}

@test "exception keys are quoted without importing metadata" {
  printf '%s' '{"profile":{"content_settings":{"exceptions":{"images":{"https://quote\"and\\slash.invalid:443,*":{"setting":1}}}}}}' >"$preferences"
  sync_image_exceptions
  [[ "$status" -eq 0 ]]
  run jq -Rse '
    split("\n") |
    map(select(contains(":= append $allowed_image_exceptions")) |
      capture("append \\$allowed_image_exceptions (?<pattern>\".*\")").pattern | fromjson) |
    index("https://quote\"and\\slash.invalid:443,*") != null
  ' "$template"
  [[ "$status" -eq 0 ]]
}

@test "invalid allowlist content fails instead of silently dropping curated settings" {
  printf 'unexpected\n' >>"$template"
  sed 's/append/not-append/' "$template" >"$BATS_TEST_TMPDIR/broken"
  cp -f "$BATS_TEST_TMPDIR/broken" "$template"
  sync_image_exceptions
  [[ "$status" -ne 0 ]]
  [[ "$output" == *'Unexpected content in the image allowlist'* ]]
  cmp "$template" "$BATS_TEST_TMPDIR/broken"
}

@test "missing template markers fail without writing" {
  printf 'No allowlist here.\n' >"$template"
  sync_image_exceptions
  [[ "$status" -ne 0 ]]
  [[ "$output" == *'Expected one image allowlist initializer'* ]]
  run cat "$template"
  [[ "$status" -eq 0 ]]
  [[ "$output" = 'No allowlist here.' ]]
}

@test "unstaged template changes require confirmation and preserve curated edits" {
  printf 'Local edit.\n' >>"$template"
  run confirm_sync yes
  [[ "$status" -eq 0 ]]
  [[ "$output" == *'uncommitted changes'* ]]
  grep -Fq 'Local edit.' "$template"
  grep -Fq '"[*.]new.invalid,*"' "$template"
}

@test "staged template changes require confirmation" {
  printf 'Staged edit.\n' >>"$template"
  git -C "$repo" add -- "$relative_template"
  run confirm_sync y
  [[ "$status" -eq 0 ]]
  [[ "$output" == *'uncommitted changes'* ]]
  grep -Fq 'Staged edit.' "$template"
}

@test "declining or providing no confirmation leaves a modified template untouched" {
  printf 'Local edit.\n' >>"$template"
  cp -f "$template" "$BATS_TEST_TMPDIR/modified"
  run confirm_sync no
  [[ "$status" -ne 0 ]]
  [[ "$output" == *'Cancelled'* ]]
  cmp "$template" "$BATS_TEST_TMPDIR/modified"
  run confirm_sync ""
  [[ "$status" -ne 0 ]]
  cmp "$template" "$BATS_TEST_TMPDIR/modified"
  sync_image_exceptions </dev/null
  [[ "$status" -ne 0 ]]
  [[ "$output" == *'No confirmation received'* ]]
  cmp "$template" "$BATS_TEST_TMPDIR/modified"
}

@test "dry run does not prompt even when the template has uncommitted changes" {
  printf 'Local edit.\n' >>"$template"
  cp -f "$template" "$BATS_TEST_TMPDIR/modified"
  sync_image_exceptions true </dev/null
  [[ "$status" -eq 0 ]]
  [[ "$output" != *'uncommitted changes'* ]]
  cmp "$template" "$BATS_TEST_TMPDIR/modified"
}

@test "untracked template requires confirmation before writing" {
  git -C "$repo" rm --cached --quiet -- "$relative_template"
  run confirm_sync no
  [[ "$status" -ne 0 ]]
  [[ "$output" == *'uncommitted changes'* ]]
  cmp "$template" "$BATS_TEST_TMPDIR/original"
}

@test "Git status failure prevents writing the template" {
  mkdir -p "$BATS_TEST_TMPDIR/bin"
  cat >"$BATS_TEST_TMPDIR/bin/git" <<'SH'
#!/bin/sh
echo "Cannot inspect Git status" >&2
exit 2
SH
  chmod +x "$BATS_TEST_TMPDIR/bin/git"
  run env PATH="$BATS_TEST_TMPDIR/bin:$PATH" HOME="$home" MISE_PROJECT_ROOT="$repo" \
    python3 "$repo/.mise/tasks/sync-brave-image-exceptions.py"
  [[ "$status" -ne 0 ]]
  [[ "$output" == *'Cannot inspect Git status'* ]]
  cmp "$template" "$BATS_TEST_TMPDIR/original"
}

@test "a concurrent template edit is preserved even after confirmation" {
  mkdir -p "$BATS_TEST_TMPDIR/bin"
  cat >"$BATS_TEST_TMPDIR/bin/git" <<'SH'
#!/bin/sh
printf 'Concurrent edit.\n' >>"$6"
printf ' M template\n'
SH
  chmod +x "$BATS_TEST_TMPDIR/bin/git"
  PATH="$BATS_TEST_TMPDIR/bin:$PATH" run confirm_sync yes
  [[ "$status" -ne 0 ]]
  [[ "$output" == *'template changed during sync'* ]]
  cat "$BATS_TEST_TMPDIR/original" >"$BATS_TEST_TMPDIR/concurrent"
  printf 'Concurrent edit.\n' >>"$BATS_TEST_TMPDIR/concurrent"
  cmp "$template" "$BATS_TEST_TMPDIR/concurrent"
}

@test "the repository curated list is sorted and unique" {
  run jq -Rse '
    split("\n") |
    map(select(contains(":= append $allowed_image_exceptions")) |
      capture("append \\$allowed_image_exceptions (?<pattern>\".*\")").pattern | fromjson) |
    . == unique
  ' "$BATS_TEST_DIRNAME/../$relative_template"
  [[ "$status" -eq 0 ]]
}

@test "chezmoi applies every curated image exception while preserving unrelated live rules" {
  run env HOME="$home" chezmoi --source "$BATS_TEST_DIRNAME/.." \
    --destination "$home" apply --force "$preferences"
  [[ "$status" -eq 0 ]]
  run jq -e --rawfile source "$BATS_TEST_DIRNAME/../$relative_template" '
    . as $prefs |
    ($source | split("\n") |
      map(select(contains(":= append $allowed_image_exceptions")) |
        capture("append \\$allowed_image_exceptions (?<pattern>\".*\")").pattern | fromjson)) as $patterns |
    ($patterns | length > 0) and
    all($patterns[]; . as $pattern |
      $prefs.profile.content_settings.exceptions.images[$pattern].setting == 1) and
    .unrelated == "do-not-copy" and
    .profile.content_settings.exceptions.images["https://new.invalid:443,*"].last_modified == "do-not-copy" and
    .profile.content_settings.exceptions.images["https://blocked.invalid:443,*"].setting == 2
  ' "$preferences"
  [[ "$status" -eq 0 ]]
}

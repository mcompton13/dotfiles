# Fish -i script can defer preset bindings until its first interactive reader.
if functions -q __fish_config_interactive
    # Discard the greeting and cursor escape sequences, but keep errors visible.
    __fish_config_interactive >/dev/null; or exit 1
end

function assert_binding --argument-names keymap key expected
    set -l actual (bind -M "$keymap" "$key" 2>&1)
    if test $status -ne 0; or not string match -q "*$expected*" -- $actual
        printf 'Expected %s for %s in %s key map; got:\n%s\n' \
            "$expected" "$key" "$keymap" (string join \n -- $actual) >&2
        return 1
    end
end

if test "$fish_key_bindings" != fish_vi_key_bindings
    printf 'Expected fish_vi_key_bindings; got: %s\n' "$fish_key_bindings" >&2
    exit 1
end
assert_binding default \cr _atuin_search; or exit 1
assert_binding insert \cr _atuin_search; or exit 1
assert_binding default up up-or-search; or exit 1
assert_binding insert up up-or-search; or exit 1
assert_binding default \ct fzf-file-widget; or exit 1
assert_binding insert \ct fzf-file-widget; or exit 1
assert_binding default \ec fzf-cd-widget; or exit 1
assert_binding insert \ec fzf-cd-widget

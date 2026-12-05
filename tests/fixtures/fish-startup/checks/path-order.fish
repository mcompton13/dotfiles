set -l home_index (contains -i -- "$HOME/bin" $PATH)
set -l homebrew_index (contains -i -- "$TEST_HOMEBREW_PATH" $PATH)
set -l orbstack_index (contains -i -- "$TEST_ORBSTACK_PATH" $PATH)
test -n "$home_index"; or exit 1
test -n "$homebrew_index"; or exit 1
test -n "$orbstack_index"; or exit 1
test "$home_index" -lt "$homebrew_index"; or exit 1
test "$orbstack_index" -gt "$homebrew_index"; or exit 1
set -l unique_paths (printf '%s\n' $PATH | sort -u)
test (count $PATH) -eq (count $unique_paths)

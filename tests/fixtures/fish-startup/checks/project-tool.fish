set -l shims "$HOME/.local/share/mise/shims"
set -l shims_index (contains -i -- "$shims" $PATH)
set -l home_index (contains -i -- "$HOME/bin" $PATH)
set -l homebrew_index (contains -i -- "$TEST_HOMEBREW_PATH" $PATH)
test "$shims_index" -lt "$home_index"; or exit 1
test "$home_index" -lt "$homebrew_index"; or exit 1
cd "$PROJECT_ROOT"; or exit 1
test (command -s project-tool) = "$shims/project-tool"; or exit 1
test (project-tool) = selected-project-tool

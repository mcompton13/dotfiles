functions fish_add_path >/dev/null
functions --copy fish_add_path __test_original_fish_add_path
function fish_add_path
    set -l args
    for argument in $argv
        if test "$argument" = /opt/homebrew/bin
            set argument "$TEST_HOMEBREW_PATH"
        end
        set -a args "$argument"
    end
    __test_original_fish_add_path $args
end

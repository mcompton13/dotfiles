if test "$MISE_FISH_AUTO_ACTIVATE" != 0
    if status is-interactive
        set -l mise_prefix (brew --prefix mise)
        or return $status
        "$HOME/bin/mise" activate fish \
            | string replace --all "$mise_prefix/bin/mise" "$HOME/bin/mise" \
            | source
    else
        "$HOME/bin/mise" activate fish --shims | source
    end
end

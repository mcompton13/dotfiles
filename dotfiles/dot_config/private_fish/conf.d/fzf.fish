if status is-interactive
    if not command -q fzf
        printf '%s\n' 'fzf: executable not found; Fish key bindings were not initialized' >&2
    else
        # Don't use fzf for CTRL+R (history search)
        set -gx FZF_CTRL_R_COMMAND ''
        command fzf --fish | source
    end
end

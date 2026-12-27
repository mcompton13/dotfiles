if status is-interactive
    if not command -q atuin
        printf '%s\n' 'atuin: executable not found; Fish history integration was not initialized' >&2
    else
        command atuin init fish --disable-up-arrow | source
    end
end

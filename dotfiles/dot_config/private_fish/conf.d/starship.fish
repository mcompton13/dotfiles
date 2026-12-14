if status is-interactive
    if not command -q starship
        printf '%s\n' 'starship: executable not found; Fish prompt was not initialized' >&2
    else
        command starship init fish --print-full-init | source
    end
end

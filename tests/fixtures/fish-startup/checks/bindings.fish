test "$fish_key_bindings" = fish_vi_key_bindings; or exit 1
bind \cr | string match -q '*_atuin_search*'; or exit 1
bind -M insert \cr | string match -q '*_atuin_search*'; or exit 1
bind \ct | string match -q '*fzf-file-widget*'; or exit 1
bind -M insert \ct | string match -q '*fzf-file-widget*'; or exit 1
bind \ec | string match -q '*fzf-cd-widget*'; or exit 1
bind -M insert \ec | string match -q '*fzf-cd-widget*'

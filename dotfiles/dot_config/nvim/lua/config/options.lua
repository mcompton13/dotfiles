-- Options are automatically loaded before lazy.nvim startup
-- Default options that are always set: https://github.com/LazyVim/LazyVim/blob/main/lua/lazyvim/config/options.lua
-- Add any additional options here

-- show a column at 100 characters as a guide for long lines
vim.opt.colorcolumn = "101"

-- more useful diffs (nvim -d)
--- by ignoring whitespace
vim.opt.diffopt:append("iwhite")
--- and using a smarter algorithm
--- https://vimways.org/2018/the-power-of-diff/
--- https://stackoverflow.com/questions/32365271/whats-the-difference-between-git-diff-patience-and-git-diff-histogram
--- https://luppeng.wordpress.com/2020/10/10/when-to-use-each-of-the-git-diff-algorithms/
vim.opt.diffopt:append("algorithm:histogram")
vim.opt.diffopt:append("indent-heuristic")

-- Don't sync with system keyboard by default
vim.opt.clipboard = ""

-- Show more hidden characters and show tabs nicer
vim.opt.listchars = "tab:→ ,nbsp:␣,extends:»,precedes:«,trail:•"

-- Always draw sign column. prevents buffer moving when adding/deleting sign
vim.opt.signcolumn = "yes"

-- No beeping!
vim.opt.visualbell = true

-- When opening a file with a command (like :e) don't suggest files like these:
vim.opt.wildignore = ".hg,.svn,*~,*.png,*.jpg,*.gif,*.min.js,*.swp,*.o,vendor,dist,_site"

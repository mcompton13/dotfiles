-- Keymaps are automatically loaded on the VeryLazy event
-- Default keymaps that are always set: https://github.com/LazyVim/LazyVim/blob/main/lua/lazyvim/config/keymaps.lua
-- Add any additional keymaps here

-- From https://ofirgall.github.io/learn-nvim/chapters/04-copy-paste-visual.html
vim.keymap.set("x", "<leader>p", '"_dP', { desc = "Replace without yanking" })
-- e.g. <leader>dd deletes the current line without yanking it
vim.keymap.set("n", "<leader>d", '"_d', { desc = "Delete without yanking" })
vim.keymap.set("n", "<leader>D", '"_D', { desc = "Delete until EOL without yanking" })

vim.keymap.set("n", "<leader>c", '"_c', { desc = "Change without yanking" })
vim.keymap.set("n", "<leader>C", '"_C', { desc = "Change until EOL without yanking" })

-- Yank to OS clipboard, e.g. <leader>yy will yank current line to OS clipboard
vim.keymap.set("", "<leader>y", '"+y', { desc = "Yank to OS clipboard" })
vim.keymap.set("", "<leader>Y", '"+y$', { desc = "Yank until EOL to OS clipboard" })
-- Paste from OS clipboard
vim.keymap.set("n", "<leader>p", '"+p', { desc = "Paste after cursor from OS clipboard" })
vim.keymap.set("n", "<leader>P", '"+P', { desc = "Paste before cursor from OS clipboard" })

-- "very magic" (less escaping needed) regexes by default
vim.keymap.set("n", "?", "?\\v")
vim.keymap.set("n", "/", "/\\v")
vim.keymap.set("c", "%s/", "%sm/")

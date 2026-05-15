return {
  -- add base16 themes
  {
    "wincent/base16-nvim",
  },

  -- Configure LazyVim to load gruvbox
  {
    "LazyVim/LazyVim",
    opts = {
      colorscheme = "gruvbox-dark-hard",
    },
    -- Tweak the theme colors
    init = function()
      vim.api.nvim_create_autocmd("VimEnter", {
        group = vim.api.nvim_create_augroup("lazyvim_customize_colors", { clear = true }),
        callback = function()
          -- Make it clearly visible which argument we're at.
          local marked = vim.api.nvim_get_hl(0, { name = "PMenu" })
          vim.api.nvim_set_hl(
            0,
            "LspSignatureActiveParameter",
            { fg = marked.fg, bg = marked.bg, ctermfg = marked.ctermfg, ctermbg = marked.ctermbg, bold = true }
          )

          -- Use contrasting color for Substitute
          local search = vim.api.nvim_get_hl(0, { name = "IncSearch" })
          local special = vim.api.nvim_get_hl(0, { name = "StartifyFile" })

          vim.api.nvim_set_hl(
            0,
            "Substitute",
            { fg = search.fg, bg = special.fg, ctermfg = search.ctermfg, ctermbg = special.ctermbg, bold = true }
          )
        end,
      })
    end,
  },
}

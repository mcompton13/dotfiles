return {
  "folke/flash.nvim",
  keys = {
    -- disable the default flash keymap
    { "s", mode = { "n", "x", "o" }, false },
    { "S", mode = { "n", "o", "x" }, false },

    -- Use <enter> to activate flash
    {
      "<enter>",
      mode = { "n", "x", "o" },
      function()
        require("flash").jump()
      end,
      desc = "Flash",
    },
    -- TODO: Don't need both gj/gJ and gs/gS - Decide on one
    --
    -- Use gj and gJ keymaps instead (think "goto JUMP")
    {
      "gj",
      mode = { "n", "x", "o" },
      function()
        require("flash").jump()
      end,
      desc = "Flash",
    },
    {
      "gJ",
      mode = { "n", "o", "x" },
      function()
        require("flash").treesitter()
      end,
      desc = "Flash Treesitter",
    },
    -- Use gs and gS keymaps instead (think "goto SEARCH")
    {
      "gs",
      mode = { "n", "x", "o" },
      function()
        require("flash").jump()
      end,
      desc = "Flash",
    },
    {
      "gS",
      mode = { "n", "o", "x" },
      function()
        require("flash").treesitter()
      end,
      desc = "Flash Treesitter",
    },
    -- Use <leader>j and <leader>J keymaps instead (think "leader JUMP")
    --    {
    --      "<leader>j",
    --      mode = { "n", "x", "o" },
    --      function()
    --        require("flash").jump()
    --      end,
    --      desc = "Flash",
    --    },
    --    {
    --      "<leader>J",
    --      mode = { "n", "o", "x" },
    --      function()
    --        require("flash").treesitter()
    --      end,
    --      desc = "Flash Treesitter",
    --    },
  },
}

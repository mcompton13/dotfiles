# Fish startup ordering

Fish loads `conf.d` scripts in filename order:

- `__*.fish`: baseline PATH setup.
- `_mise.fish`: mise activation.
- Ordinary names: tool integrations and other configuration.

Baseline paths make commands such as Homebrew and the mise wrapper available
before mise activates. Tool integrations then run with mise's environment and
selected tools available.

Keep `mise-activate.fish` comment-only to mask Homebrew's duplicate activation.

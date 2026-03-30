# regie

macOS workspace manager — launch apps, open terminal tabs, and arrange windows with a single command.

```
regie apply thesis
```

*Regie* (German for "direction", as in theatrical direction) lets you define workspaces in simple YAML configs. It handles launching apps, opening [Kitty](https://sw.kovidgoyal.net/kitty/) tabs with specific commands, positioning windows on screen, and sending keystrokes to running programs.

## Install

```bash
pip install regie
```

## Quick start

Create a workspace:

```bash
regie edit myworkspace
```

This opens `~/.config/regie/workspaces/myworkspace.yaml` in your `$EDITOR`. Define your layout:

```yaml
name: myworkspace
description: "My dev workspace"

steps:
  - open: Safari

  - kitty:
      directory: ~/projects/myapp
      tabs:
        - name: editor
          command: nvim .
        - name: server
          command: npm run dev

  - wait: 2

  - window:
      app: kitty
      position: right-2/3

  - window:
      app: Safari
      position: left-1/3
```

Apply it:

```bash
regie apply myworkspace
```

## Commands

| Command | Description |
|---|---|
| `regie apply <name>` | Apply a workspace layout (also accepts a path to a `.yaml` file) |
| `regie list` | List available workspaces |
| `regie edit <name>` | Create or edit a workspace config in `$EDITOR` |

## Step types

### `open` — launch a macOS application

```yaml
- open: Zotero
```

### `kitty` — launch Kitty with tabs

```yaml
- kitty:
    directory: ~/projects/myapp   # working directory for all tabs
    tabs:
      - name: editor
        command: nvim .
        directory: ~/other/dir    # optional per-tab override
      - name: shell
        command: zsh
```

Each tab is tagged with a `WSM_TAB` environment variable so `send_keys` can target it later.

### `send_keys` — send keystrokes to a Kitty tab

```yaml
- send_keys:
    kitty_tab: editor
    text: ":VimtexCompile\r"     # \r = Enter (use YAML double quotes)
```

### `window` — position and resize a window

```yaml
- window:
    app: kitty
    position: right-2/3
```

Supported positions:

| Position | Description |
|---|---|
| `full` | Full usable screen |
| `left-N/M` | Left N/M of screen (e.g. `left-1/3`) |
| `right-N/M` | Right N/M (e.g. `right-2/3`) |
| `top-N/M` | Top N/M |
| `bottom-N/M` | Bottom N/M |

### `shell` — run a shell command

```yaml
- shell: "echo hello"
```

### `wait` — pause between steps

```yaml
- wait: 3   # seconds
```

## Requirements

- **macOS** (uses AppleScript / System Events for window management)
- **[Kitty](https://sw.kovidgoyal.net/kitty/)** terminal (for the `kitty` and `send_keys` steps)
- **Accessibility permissions**: the terminal you run `regie` from needs access in System Settings > Privacy & Security > Accessibility
- Kitty remote control is enabled automatically via `-o allow_remote_control=socket-only` at launch

## Config location

Workspace configs live in `~/.config/regie/workspaces/*.yaml`.

## License

MIT

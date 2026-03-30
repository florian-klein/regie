# regie — macOS workspace manager

A CLI tool that launches apps, opens Kitty terminal tabs, positions windows, and sends keystrokes — all driven by YAML workspace configs.

## Project structure

```
src/regie/
  __init__.py   — package version
  cli.py        — Click CLI (apply, list, edit commands)
  actions.py    — step handlers (open_app, launch_kitty, kitty_send_keys, set_window_position, run_shell, wait)
  screen.py     — macOS screen detection via NSScreen, position string parsing
```

User configs live in `~/.config/regie/workspaces/*.yaml` (NOT in this repo).

## How to add a new workspace

Create a YAML file in `~/.config/regie/workspaces/<name>.yaml` (or run `regie edit <name>`). The format is:

```yaml
name: <workspace-name>
description: "Short description"

steps:
  - <step>
  - <step>
  ...
```

Steps execute sequentially. Available step types:

### `open` — launch a macOS app
```yaml
- open: Slack
```

### `kitty` — open Kitty terminal with tabs
```yaml
- kitty:
    directory: ~/projects/myapp          # default working directory
    tabs:
      - name: editor                     # tab name (used by send_keys)
        command: nvim .                  # command to run
        directory: ~/other/dir           # optional per-tab directory override
      - name: server
        command: npm run dev
```

### `send_keys` — send keystrokes to a Kitty tab
```yaml
- send_keys:
    kitty_tab: editor                    # matches tab name from kitty step
    text: ":wq\r"                        # use YAML double quotes for \r (Enter), \n, \t
```

### `window` — position and resize a window
```yaml
- window:
    app: kitty                           # macOS app name
    position: right-2/3                  # see position formats below
```
Position formats: `full`, `left-N/M`, `right-N/M`, `top-N/M`, `bottom-N/M` (e.g. `left-1/3`, `right-2/3`).

### `shell` — run a shell command
```yaml
- shell: "curl -s http://localhost:8080/health"
```

### `wait` — pause between steps (seconds)
```yaml
- wait: 3
```

## Example workspaces

### Dev workspace — editor + server + browser
```yaml
name: dev
description: "Full-stack dev environment"

steps:
  - open: Safari

  - kitty:
      directory: ~/projects/myapp
      tabs:
        - name: editor
          command: nvim .
        - name: server
          command: npm run dev
        - name: shell
          command: zsh

  - wait: 2

  - window:
      app: kitty
      position: right-2/3

  - window:
      app: Safari
      position: left-1/3
```

### LaTeX thesis — editor + PDF preview + bibliography
```yaml
name: thesis
description: "Thesis writing — LaTeX + PDF preview + Zotero"

steps:
  - open: Zotero

  - kitty:
      directory: ~/thesis
      tabs:
        - name: editor
          command: nvim thesis.tex
        - name: ai
          command: claude --dangerously-skip-permissions --continue

  - wait: 3

  - window:
      app: kitty
      position: right-2/3

  - send_keys:
      kitty_tab: editor
      text: ":VimtexCompile\r"

  - wait: 5

  - window:
      app: Skim
      position: left-1/3
```

### SSH multi-server — connect to several hosts
```yaml
name: servers
description: "SSH to all production servers with tmux"

steps:
  - kitty:
      tabs:
        - name: us-east
          command: ssh -t us-east tmux a
        - name: eu-west
          command: ssh -t eu-west tmux a
        - name: ap-south
          command: ssh -t ap-south tmux a
```

## Technical notes

- Kitty is launched with `-o allow_remote_control=socket-only` and `--listen-on` a unix socket, so `send_keys` can target tabs via `kitty @` remote control.
- Each Kitty tab is tagged with `--env WSM_TAB=<name>` so `send_keys` can match with `--match env:WSM_TAB=<name>`.
- Window positioning uses AppleScript / System Events. The terminal running `regie` needs Accessibility permissions in System Settings.
- Screen dimensions are read from `NSScreen.mainScreen.visibleFrame` (excludes menu bar and dock) and converted to top-left coordinates.
- The `kitty` step generates a temporary session file, launches Kitty, waits 2s for it to read the file, then deletes it.

## Build & install

```bash
pip install -e .     # editable install for development
pip install .        # regular install
```

The CLI entry point is `regie` (defined in pyproject.toml `[project.scripts]`).

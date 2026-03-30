"""CLI entry point for regie."""

import os
import sys
from pathlib import Path

import click
import yaml

from . import actions
from .screen import get_usable_screen_area, parse_position

CONFIG_DIR = Path.home() / ".config" / "regie" / "workspaces"


def _resolve_config(name_or_path: str) -> Path:
    p = Path(name_or_path)
    if p.exists() and p.suffix in (".yaml", ".yml"):
        return p

    for ext in (".yaml", ".yml"):
        candidate = CONFIG_DIR / f"{name_or_path}{ext}"
        if candidate.exists():
            return candidate

    click.echo(f"Workspace '{name_or_path}' not found.", err=True)
    click.echo(f"Looked in: {CONFIG_DIR}", err=True)
    click.echo(f"Create one with:  regie edit {name_or_path}", err=True)
    sys.exit(1)


@click.group()
def main():
    """regie - macOS workspace manager.

    Define workspace layouts in YAML and apply them with a single command.
    Configs live in ~/.config/regie/workspaces/*.yaml
    """


@main.command()
@click.argument("name")
def apply(name: str):
    """Apply a workspace layout by name (or path to a .yaml file)."""
    config_path = _resolve_config(name)

    with open(config_path) as f:
        config = yaml.safe_load(f)

    ws_name = config.get("name", name)
    click.echo(f"Applying workspace: {ws_name}")

    screen = get_usable_screen_area()
    kitty_socket: str | None = None

    for i, step in enumerate(config.get("steps", []), 1):
        try:
            if "open" in step:
                actions.open_app(step["open"])

            elif "kitty" in step:
                kc = step["kitty"]
                directory = os.path.expanduser(
                    kc.get("directory", config.get("directory", "~"))
                )
                kitty_socket = actions.launch_kitty(
                    tabs=kc["tabs"], directory=directory,
                )

            elif "wait" in step:
                actions.wait(step["wait"])

            elif "window" in step:
                wc = step["window"]
                x, y, w, h = parse_position(wc["position"], screen)
                actions.set_window_position(wc["app"], x, y, w, h)

            elif "send_keys" in step:
                sc = step["send_keys"]
                if "kitty_tab" in sc and kitty_socket:
                    actions.kitty_send_keys(
                        kitty_socket, sc["kitty_tab"], sc["text"],
                    )

            elif "shell" in step:
                actions.run_shell(step["shell"])

            else:
                click.echo(f"  ? Unknown step: {step}", err=True)

        except Exception as e:
            click.echo(f"  x Step {i} failed: {e}", err=True)

    click.echo("Done!")


@main.command("list")
def list_workspaces():
    """List available workspaces."""
    if not CONFIG_DIR.exists():
        click.echo("No workspaces yet. Create one with:  regie edit <name>")
        return

    configs = sorted(CONFIG_DIR.glob("*.y*ml"))
    if not configs:
        click.echo("No workspaces yet. Create one with:  regie edit <name>")
        return

    for f in configs:
        with open(f) as fh:
            cfg = yaml.safe_load(fh) or {}
        click.echo(f"  {f.stem:20s}  {cfg.get('description', '')}")


@main.command()
@click.argument("name")
def edit(name: str):
    """Create or edit a workspace config in $EDITOR."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    path = CONFIG_DIR / f"{name}.yaml"

    if not path.exists():
        path.write_text(
            f"name: {name}\n"
            f'description: ""\n\n'
            f"steps:\n"
            f"  # - open: Safari\n"
            f"  # - kitty:\n"
            f"  #     directory: ~/projects/foo\n"
            f"  #     tabs:\n"
            f"  #       - name: editor\n"
            f"  #         command: nvim .\n"
            f"  # - wait: 2\n"
            f"  # - window:\n"
            f"  #     app: kitty\n"
            f"  #     position: right-2/3\n"
        )

    editor = os.environ.get("EDITOR", "nvim")
    os.execvp(editor, [editor, str(path)])

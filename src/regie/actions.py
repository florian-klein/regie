"""Action handlers for workspace steps."""

import os
import subprocess
import tempfile
import time

import click


def open_app(app_name: str) -> None:
    click.echo(f"  -> Opening {app_name}")
    subprocess.run(["open", "-a", app_name], check=True)


def wait(seconds: float) -> None:
    click.echo(f"  -> Waiting {seconds}s")
    time.sleep(seconds)


def launch_kitty(tabs: list[dict], directory: str) -> str:
    """Launch Kitty with a session file. Returns the remote-control socket path."""
    socket = f"unix:/tmp/regie-kitty-{os.getpid()}"

    fd, session_path = tempfile.mkstemp(suffix=".kitty-session", prefix="regie-")
    try:
        with os.fdopen(fd, "w") as f:
            for i, tab in enumerate(tabs):
                tab_dir = os.path.expanduser(tab.get("directory", directory))
                if i > 0:
                    f.write("\n")
                f.write(f"new_tab {tab['name']}\n")
                f.write(f"cd {tab_dir}\n")
                # Tag each window with WSM_TAB so we can target it later
                f.write(f"launch --env WSM_TAB={tab['name']} -- {tab['command']}\n")

        click.echo(f"  -> Launching kitty ({len(tabs)} tabs)")
        subprocess.Popen([
            "kitty",
            "-o", "allow_remote_control=socket-only",
            "--listen-on", socket,
            "--session", session_path,
        ])
        time.sleep(2)  # let Kitty read the session file before we delete it
    finally:
        try:
            os.unlink(session_path)
        except OSError:
            pass

    return socket


def kitty_send_keys(socket: str, tab_name: str, text: str) -> None:
    """Send keystrokes to a Kitty window matched by its WSM_TAB env var."""
    click.echo(f"  -> Sending keys to kitty tab '{tab_name}'")
    result = subprocess.run(
        [
            "kitty", "@", "--to", socket,
            "send-text",
            "--match", f"env:WSM_TAB={tab_name}",
            text,
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"kitty send-text failed: {result.stderr.strip()}\n"
            "Hint: make sure allow_remote_control is enabled in kitty.conf "
            "(regie sets it via -o, but your config might override it)."
        )


def set_window_position(app_name: str, x: int, y: int, w: int, h: int) -> None:
    """Move and resize an application window via AppleScript / System Events."""
    click.echo(f"  -> Positioning {app_name} at ({x},{y}) {w}x{h}")
    script = f'''
tell application "{app_name}" to activate
delay 0.5
tell application "System Events"
    tell process "{app_name}"
        set position of window 1 to {{{x}, {y}}}
        set size of window 1 to {{{w}, {h}}}
    end tell
end tell
'''
    result = subprocess.run(
        ["osascript", "-e", script], capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Failed to position {app_name}: {result.stderr.strip()}\n"
            "Hint: grant accessibility permissions in "
            "System Settings > Privacy & Security > Accessibility."
        )


def run_shell(command: str) -> None:
    click.echo(f"  -> Running: {command}")
    subprocess.run(command, shell=True, check=True)

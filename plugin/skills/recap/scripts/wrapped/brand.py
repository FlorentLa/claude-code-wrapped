"""Find Claude Code's own logo and mascot on this machine, for the card and the page.

The pictures are Anthropic's and are not part of this tool: they are read from the Claude Code
extension of an editor when one is installed. Without it the card and the page carry no picture.
"""
import base64
import glob
import os

_EDITORS = (".vscode", ".vscode-insiders", ".vscode-server", ".cursor", ".windsurf", ".vscode-oss")
_PICTURES = (("logo", "claude-logo.png", "image/png"), ("mascot", "clawd.svg", "image/svg+xml"))


def find_art(user_home=None):
    """Return {"logo": data URI, "mascot": data URI}, holding only what was found."""
    user_home = os.path.expanduser(user_home or "~")
    folders = []
    for editor in _EDITORS:
        folders += glob.glob(os.path.join(user_home, editor, "extensions", "anthropic.claude-code-*", "resources"))
    art = {}
    for folder in sorted(folders, key=os.path.getmtime, reverse=True):
        for key, name, kind in _PICTURES:
            if key in art:
                continue
            try:
                with open(os.path.join(folder, name), "rb") as fh:
                    art[key] = "data:%s;base64,%s" % (kind, base64.b64encode(fh.read()).decode("ascii"))
            except OSError:
                continue
    return art

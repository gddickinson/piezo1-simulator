"""The command-line route: the ``claude`` executable the user already has.

This is the route that can actually do what "add my own feature" means. It
runs in the repository, so Claude Code reads `INTERFACE.md`, the module it
needs and the tests that hold it, and can write a new tutorial or a new
measurement into the working tree. The viewer sends the question and the
briefing on standard input and shows what comes back.

Two consequences the panel states plainly rather than hiding:

- **it needs Claude Code installed**, and it uses the user's own account, so
  no key is pasted anywhere;
- **it can read this project, and edit it only when allowed.** Run
  non-interactively, ``claude`` refuses every edit nobody has approved, so a
  route that merely promised edits could not make one. The panel has a box for
  it, off by default; ticked, the command runs with ``acceptEdits``.

No key, no token accounting and no model choice live here: the executable
owns all three.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from .base import TIMEOUT_S, Availability, Backend, Reply
from .briefing import SYSTEM_PROMPT

__all__ = ["CliBackend", "project_root", "find_executable"]

#: Environment variable that overrides which executable is run, for a user
#: whose install is not on the viewer's PATH (a GUI launched from the Finder
#: inherits a short PATH) and for the tests, which must never run the real one.
EXECUTABLE_ENV = "PIEZO1_CLAUDE_CLI"

#: Where a Finder-launched app will not look but an install usually is.
EXTRA_PATHS = ("/usr/local/bin", "/opt/homebrew/bin",
               str(Path.home() / ".local" / "bin"),
               str(Path.home() / ".claude" / "local"))


def find_executable() -> str:
    """The ``claude`` executable, or ``""`` if there is none to find."""
    override = os.environ.get(EXECUTABLE_ENV, "").strip()
    if override:
        return override if Path(override).exists() else ""
    found = shutil.which("claude")
    if found:
        return found
    for folder in EXTRA_PATHS:
        candidate = Path(folder) / "claude"
        if candidate.exists():
            return str(candidate)
    return ""


def project_root() -> Path | None:
    """This checkout's root, or ``None`` if the package is installed alone.

    Identified by ``pyproject.toml`` beside the package rather than assumed
    from ``__file__``: a user who pip-installed the package has the modules
    but not the repository, and Claude run there would be reading somebody
    else's working directory.
    """
    root = Path(__file__).resolve().parents[2]
    return root if (root / "pyproject.toml").exists() else None


class CliBackend(Backend):
    """Shell out to Claude Code in this repository."""

    key = "cli"
    label = "Claude Code on this machine"
    summary = ("Runs the `claude` command you already have, in this project's "
               "folder. No API key, your own account, and it can read the "
               "project's files. Tick the box below to let it change them "
               "too, which \"add a tutorial for my paper\" needs. Needs "
               "Claude Code installed.")
    needs_key = False
    sees_repository = True

    def __init__(self, timeout_s: int = TIMEOUT_S) -> None:
        self.timeout_s = timeout_s

    def availability(self) -> Availability:
        executable = find_executable()
        if not executable:
            return Availability(False, (
                "`claude` was not found. Install Claude Code "
                "(https://claude.com/claude-code), or set the "
                f"{EXECUTABLE_ENV} environment variable to its path, then "
                "reopen this panel."))
        root = project_root()
        if root is None:
            return Availability(True, (
                f"Found {executable}. This copy of the package has no "
                "repository beside it, so Claude will answer but cannot read "
                "or change the project's files."))
        return Availability(True, (
            f"Found {executable}. It will run in {root}, where it can read "
            + ("and change this project's files." if self.allow_edits else
               "this project's files but has not been allowed to change "
               "them.")))

    def command(self, executable: str) -> list[str]:
        """What is run. The prompt goes on standard input, not in here, where
        every other process on the machine could read it."""
        command = [executable, "-p", "--append-system-prompt", SYSTEM_PROMPT]
        if self.allow_edits:
            command += ["--permission-mode", "acceptEdits"]
        return command

    def send(self, question: str, briefing: str) -> Reply:
        executable = find_executable()
        if not executable:
            return Reply(error=self.availability().detail, backend=self.key)
        root = project_root()
        prompt = f"{briefing}\n\n# The question\n\n{question}\n"
        try:
            done = subprocess.run(
                self.command(executable), input=prompt,
                cwd=str(root) if root else None,
                capture_output=True, text=True, timeout=self.timeout_s,
                check=False)
        except FileNotFoundError:
            return Reply(error=f"{executable} disappeared between the check "
                               f"and the call.", backend=self.key)
        except subprocess.TimeoutExpired:
            return Reply(error=f"No answer within {self.timeout_s} s. The "
                               f"command was given up on; nothing it had "
                               f"already written to the project was undone.",
                         backend=self.key)
        if done.returncode != 0:
            detail = (done.stderr or done.stdout or "").strip()
            return Reply(error=f"`claude` exited {done.returncode}: "
                               f"{detail or 'no message'}", backend=self.key)
        text = done.stdout.strip()
        if not text:
            return Reply(error="`claude` returned nothing.", backend=self.key)
        return Reply(text=text, backend=self.key)

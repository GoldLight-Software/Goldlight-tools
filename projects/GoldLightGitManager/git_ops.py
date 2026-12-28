"""Small, safe wrapper around the Git command-line client."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Iterable


class GitError(RuntimeError):
    def __init__(self, message: str, output: str = "") -> None:
        super().__init__(message)
        self.output = output


class Git:
    @staticmethod
    def available() -> bool:
        return shutil.which("git") is not None

    @staticmethod
    def run(folder: str | Path, *args: str, timeout: int = 180) -> str:
        root = Path(folder).expanduser().resolve()
        if not root.is_dir():
            raise GitError(f"Folder does not exist: {root}")
        if not Git.available():
            raise GitError("Git was not found. Install Git and make sure it is on PATH.")

        command = ["git", "-C", str(root), *map(str, args)]
        try:
            result = subprocess.run(
                command,
                text=True,
                encoding="utf-8",
                errors="replace",
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=timeout,
                check=False,
                shell=False,
            )
        except subprocess.TimeoutExpired as exc:
            partial = exc.stdout or ""
            if isinstance(partial, bytes):
                partial = partial.decode("utf-8", errors="replace")
            raise GitError(f"Git command timed out after {timeout} seconds.", partial) from exc
        except OSError as exc:
            raise GitError(f"Could not start Git: {exc}") from exc

        output = (result.stdout or "").strip()
        if result.returncode != 0:
            raise GitError(f"Git command failed (exit code {result.returncode}).", output)
        return output

    @staticmethod
    def is_repository(folder: str | Path) -> bool:
        try:
            Git.run(folder, "rev-parse", "--is-inside-work-tree")
            return True
        except GitError:
            return False

    @staticmethod
    def status(folder: str | Path) -> tuple[str, list[str]]:
        branch = Git.run(folder, "branch", "--show-current") or "(detached HEAD)"
        raw = Git.run(folder, "status", "--short", "--untracked-files=all")
        return branch, raw.splitlines() if raw else []

    @staticmethod
    def remote_url(folder: str | Path, name: str = "origin") -> str:
        try:
            return Git.run(folder, "remote", "get-url", name)
        except GitError:
            return ""

    @staticmethod
    def set_remote(folder: str | Path, url: str, name: str = "origin") -> str:
        url = url.strip()
        if not url:
            raise GitError("Enter a repository URL.")
        existing = Git.remote_url(folder, name)
        if existing:
            return Git.run(folder, "remote", "set-url", name, url)
        return Git.run(folder, "remote", "add", name, url)

    @staticmethod
    def init(folder: str | Path) -> str:
        return Git.run(folder, "init")

    @staticmethod
    def stage_all(folder: str | Path) -> str:
        return Git.run(folder, "add", "--all")

    @staticmethod
    def commit(folder: str | Path, message: str) -> str:
        message = message.strip()
        if not message:
            raise GitError("A commit message is required.")
        Git.stage_all(folder)
        return Git.run(folder, "commit", "-m", message)

    @staticmethod
    def push(folder: str | Path) -> str:
        upstream = Git.run(folder, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}") if Git._has_upstream(folder) else ""
        if upstream:
            return Git.run(folder, "push")
        branch = Git.run(folder, "branch", "--show-current")
        if not branch:
            raise GitError("Cannot push while HEAD is detached.")
        if not Git.remote_url(folder):
            raise GitError("No 'origin' remote is configured. Add a GitHub remote first.")
        return Git.run(folder, "push", "--set-upstream", "origin", branch)

    @staticmethod
    def _has_upstream(folder: str | Path) -> bool:
        try:
            Git.run(folder, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
            return True
        except GitError:
            return False

    @staticmethod
    def pull(folder: str | Path) -> str:
        if not Git.remote_url(folder):
            raise GitError("No 'origin' remote is configured.")
        if not Git._has_upstream(folder):
            raise GitError("This branch has no upstream yet. Push it first to set upstream tracking.")
        return Git.run(folder, "pull", "--rebase")

    @staticmethod
    def sync(folder: str | Path) -> str:
        if not Git.remote_url(folder):
            raise GitError("No 'origin' remote is configured. Add a GitHub remote first.")
        if Git._has_upstream(folder):
            Git.run(folder, "fetch", "origin")
            Git.run(folder, "pull", "--rebase")
            return Git.push(folder)
        return Git.push(folder)

    @staticmethod
    def clone(url: str, destination: str | Path) -> str:
        destination = Path(destination).expanduser().resolve()
        if destination.exists() and any(destination.iterdir()):
            raise GitError(f"Destination is not empty: {destination}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        command = ["git", "clone", url.strip(), str(destination)]
        try:
            result = subprocess.run(
                command, text=True, encoding="utf-8", errors="replace",
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                timeout=600, check=False, shell=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise GitError("Clone timed out.", str(exc.stdout or "")) from exc
        if result.returncode != 0:
            raise GitError("Clone failed.", (result.stdout or "").strip())
        return (result.stdout or "").strip()

# GoldLight Tools

A collection of standalone utilities from GoldLight Software.

## Projects

- [GoldLight Git Manager](projects/GoldLightGitManager/README.md) — a Python/Tkinter desktop interface for managing local Git projects and GitHub remotes.

Each application lives in its own folder under `projects/` so it can be developed, packaged, and released independently.

## Principles

- Use the real Git executable; do not reimplement Git.
- Keep every managed project in its own local directory.
- Show the files and operation output clearly.
- Never store GitHub passwords or access tokens in plain text.
- Do not silently commit, push, overwrite, or discard local work.

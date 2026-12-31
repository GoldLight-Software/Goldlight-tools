# GoldLight Tools

A collection of standalone utilities from GoldLight Software.

## Launcher catalog

The GoldLight Software launcher reads [catalog.json](catalog.json) to discover installable tools. Only apps explicitly listed in the catalog are offered for installation; adding a folder to this repository does not automatically make it installable.

- [Catalog manifest](catalog.json)
- [GoldLight Git Manager artwork folder](assets/apps/goldlight-git-manager/)
- [GoldLight Git Manager source](projects/GoldLightGitManager/)

For each app, the catalog lists its version refs, entry point, runtime, files to install, and optional logo/banner paths. Keep app-specific artwork under `assets/apps/<app-id>/`.

## Projects

- [GoldLight Git Manager](projects/GoldLightGitManager/README.md) — a Python/Tkinter desktop interface for managing local Git projects and GitHub remotes.

Each application lives in its own folder under `projects/` so it can be developed, packaged, and released independently.

## Principles

- Use the real Git executable; do not reimplement Git.
- Keep every managed project in its own local directory.
- Show the files and operation output clearly.
- Never store GitHub passwords or access tokens in plain text.
- Do not silently commit, push, overwrite, or discard local work.

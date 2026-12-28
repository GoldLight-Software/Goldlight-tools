# GoldLight Git Manager

A lightweight Python 3 + Tkinter desktop application for managing local project folders and their GitHub repositories.

## Features

- Create a new project folder or add an existing folder.
- Clone a Git repository into its own project folder.
- Detect Git repositories and show the current branch and working-tree status.
- Review changed files.
- Commit all current changes.
- Push, pull, and sync with the remote.
- Commit & Push in one action.
- Add or change the `origin` remote.
- Run Git operations in a background thread so the window remains responsive.
- Keep a local project registry in the user's application-data directory.

## Requirements

- Python 3.10 or newer
- Git installed and available on PATH
- Tkinter (included with most standard Python installations)

No third-party Python packages are required.

## Run

From this directory:

```bash
python main.py
```

On Windows, you can also double-click `run.bat`.

## Local folders

By default, projects are created under:

- Windows: `%USERPROFILE%\GoldLight-Projects\`
- Linux/macOS: `~/GoldLight-Projects/`

Every project gets its own directory. Existing folders can also be imported without moving them.

The project registry is stored separately in the user's application-data directory. It does not contain GitHub credentials.

## GitHub authentication

The app relies on Git's configured credential helper for HTTPS remotes, or the user's SSH key for SSH remotes. Configure authentication using Git/GitHub's normal supported flow before pushing. The app does not ask for or save a GitHub password or personal access token.

## What the buttons do

- **Commit** — stages all changes in the selected project and creates a commit. It asks for a commit message first.
- **Push** — pushes the current branch to its configured upstream. If there is no upstream yet, it sets one on the first push.
- **Pull** — fetches and rebases the current branch on its upstream. Conflicts are reported; the app does not resolve them automatically.
- **Sync Local ↔ GitHub** — fetches, rebases local commits onto the remote when an upstream exists, then pushes. If there is no upstream, it performs the first push with upstream tracking.
- **Commit & Push** — commits current changes, then pushes.

Sync does not automatically create a commit for uncommitted changes. Use **Commit & Push** when you want to send current file changes as a new commit.

## Safety notes

- No force-push button is provided.
- No reset, clean, or automatic conflict-resolution action is provided.
- Git output is shown in the app.
- A failed rebase may leave Git in a conflict state; resolve it with your normal Git tools, then continue or abort the rebase there.

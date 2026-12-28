# GoldLight Git Manager

A lightweight Python 3 + Tkinter desktop application for managing local project folders and their GitHub repositories.

## Features

- Create a new project folder or add an existing folder.
- Clone a Git repository into its own project folder.
- Detect Git repositories and show the current branch and working-tree status.
- Review changed files.
- Commit all current changes.
- Push and pull from the remote.
- Apply a `.patch` or `.diff` file after Git checks that it applies cleanly.
- Commit & Push in one action.
- Add or change the `origin` remote.
- Run Git operations in a background thread so the window remains responsive.
- Keep a local project registry in the user's application-data directory.

## Appearance

- Five selectable themes: Dark, Light, Midnight, Forest, and Solarized.
- The selected theme is saved in the app's local settings and restored on the next launch.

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
- **Pull** — fetches the configured upstream, resets the local branch and tracked files to that remote commit, then removes untracked non-ignored files. This is more destructive than ordinary `git pull`: local uncommitted changes and local-only commits are discarded. Files ignored by `.gitignore` are preserved. The app asks for confirmation first.
- **Apply Patch** — choose a `.patch` or `.diff` file. Git checks it first, then applies it to local files. It does not create a commit or push.
- **Commit & Push** — commits current changes, then pushes.

## Safety notes

- No force-push button is provided.
- Pull uses `reset --hard` and `clean -fd` after confirmation; ignored files are preserved. It never force-pushes or changes the GitHub repository.
- Apply Patch runs `git apply --check` before changing files.
- No automatic conflict-resolution action is provided.
- Git output is shown in the app.
- A failed rebase may leave Git in a conflict state; resolve it with your normal Git tools, then continue or abort the rebase there.

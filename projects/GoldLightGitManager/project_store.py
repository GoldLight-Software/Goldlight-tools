"""Project-folder creation and a small local registry."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path


def data_directory() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    folder = base / "GoldLight-Software" / "GitManager"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def default_projects_directory() -> Path:
    folder = Path.home() / "GoldLight-Projects"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


class ProjectStore:
    def __init__(self) -> None:
        self.registry_path = data_directory() / "projects.json"
        self.projects: list[dict[str, str]] = []
        self.load()

    def load(self) -> None:
        try:
            data = json.loads(self.registry_path.read_text(encoding="utf-8"))
            self.projects = [
                item for item in data
                if isinstance(item, dict) and item.get("name") and item.get("path")
            ]
        except (OSError, json.JSONDecodeError):
            self.projects = []

    def save(self) -> None:
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.registry_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.projects, indent=2), encoding="utf-8")
        temporary.replace(self.registry_path)

    @staticmethod
    def slug(name: str) -> str:
        slug = re.sub(r"[^A-Za-z0-9._-]+", "-", name.strip()).strip(".-_")
        return slug or "New-Project"

    def add(self, name: str, path: str | Path) -> None:
        resolved = str(Path(path).expanduser().resolve())
        for project in self.projects:
            if str(Path(project["path"]).resolve()).casefold() == resolved.casefold():
                project["name"] = name.strip() or Path(resolved).name
                self.save()
                return
        self.projects.append({"name": name.strip() or Path(resolved).name, "path": resolved})
        self.save()

    def create(self, name: str, parent: str | Path | None = None) -> Path:
        name = name.strip()
        if not name:
            raise ValueError("Enter a project name.")
        base = Path(parent).expanduser() if parent else default_projects_directory()
        base.mkdir(parents=True, exist_ok=True)
        destination = base / self.slug(name)
        if destination.exists():
            raise FileExistsError(f"That project folder already exists: {destination}")
        destination.mkdir(parents=True)
        self.add(name, destination)
        return destination

    def remove_from_list(self, path: str) -> None:
        self.projects = [p for p in self.projects if p["path"] != path]
        self.save()

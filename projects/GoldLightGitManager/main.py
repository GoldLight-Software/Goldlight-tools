"""GoldLight Git Manager — Tkinter desktop application."""
from __future__ import annotations

import json
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from pathlib import Path

from git_ops import Git, GitError
from project_store import ProjectStore, data_directory, default_projects_directory


class GitManagerApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("GoldLight Git Manager")
        self.geometry("1040x680")
        self.minsize(820, 560)
        self.store = ProjectStore()
        self.events: queue.Queue = queue.Queue()
        self.selected_path: str | None = None
        self.busy = False
        self.settings_path = data_directory() / "settings.json"
        self.theme_name = self._load_theme()
        self._build_ui()
        self._apply_theme()
        self._refresh_projects()
        self.after(120, self._poll_events)
        self.after(300, self.refresh_selected)

    def _build_ui(self) -> None:
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        sidebar = ttk.Frame(self, padding=12)
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.rowconfigure(1, weight=1)
        ttk.Label(sidebar, text="PROJECTS", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w", pady=(0, 8))
        self.project_list = tk.Listbox(sidebar, width=28, exportselection=False)
        self.project_list.grid(row=1, column=0, sticky="ns")
        self.project_list.bind("<<ListboxSelect>>", self._on_select)
        ttk.Button(sidebar, text="+ New project", command=self.new_project).grid(row=2, column=0, sticky="ew", pady=(10, 4))
        ttk.Button(sidebar, text="Add existing folder", command=self.add_existing).grid(row=3, column=0, sticky="ew", pady=4)
        ttk.Button(sidebar, text="Clone repository", command=self.clone_repository).grid(row=4, column=0, sticky="ew", pady=4)
        ttk.Button(sidebar, text="Remove from list", command=self.remove_project).grid(row=5, column=0, sticky="ew", pady=(4, 0))

        main = ttk.Frame(self, padding=(8, 12, 12, 12))
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(4, weight=1)

        header = ttk.Frame(main)
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        self.project_title = ttk.Label(header, text="Select a project", font=("Segoe UI", 17, "bold"))
        self.project_title.grid(row=0, column=0, sticky="w")
        self.branch_label = ttk.Label(header, text="Branch: —")
        self.branch_label.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.remote_label = ttk.Label(header, text="Remote: —")
        self.remote_label.grid(row=2, column=0, sticky="w", pady=(2, 8))
        ttk.Button(header, text="Refresh", command=self.refresh_selected).grid(row=0, column=1, rowspan=2, padx=8)
        theme_box = ttk.Frame(header)
        theme_box.grid(row=0, column=2, rowspan=2, sticky="e", padx=(8, 0))
        ttk.Label(theme_box, text="Theme").pack(anchor="w")
        self.theme_var = tk.StringVar(value=self.theme_name)
        self.theme_picker = ttk.Combobox(
            theme_box, textvariable=self.theme_var,
            values=("Dark", "Light", "Midnight", "Forest", "Solarized"),
            state="readonly", width=13,
        )
        self.theme_picker.pack()
        self.theme_picker.bind("<<ComboboxSelected>>", self._on_theme_selected)

        remote_bar = ttk.Frame(main)
        remote_bar.grid(row=1, column=0, sticky="ew", pady=(4, 8))
        ttk.Button(remote_bar, text="Set GitHub remote", command=self.set_remote).pack(side="left")
        ttk.Button(remote_bar, text="Initialize Git", command=self.initialize_git).pack(side="left", padx=6)
        ttk.Button(remote_bar, text="Open folder", command=self.open_folder).pack(side="left")

        actions = ttk.LabelFrame(main, text="Git actions", padding=8)
        actions.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        for i in range(5):
            actions.columnconfigure(i, weight=1)
        self.action_buttons = []
        for i, (label, callback) in enumerate([
            ("Commit", self.commit),
            ("Push", self.push),
            ("Pull", self.pull),
            ("Apply Patch", self.apply_patch),
            ("Commit & Push", self.commit_push),
        ]):
            button = ttk.Button(actions, text=label, command=callback)
            button.grid(row=0, column=i, sticky="ew", padx=3, pady=3)
            self.action_buttons.append(button)

        files_frame = ttk.LabelFrame(main, text="Changed files", padding=8)
        files_frame.grid(row=4, column=0, sticky="nsew")
        files_frame.rowconfigure(0, weight=1)
        files_frame.columnconfigure(0, weight=1)
        self.files_list = tk.Listbox(files_frame, height=10, font=("Consolas", 10))
        self.files_list.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(files_frame, orient="vertical", command=self.files_list.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.files_list.configure(yscrollcommand=scroll.set)

        log_frame = ttk.LabelFrame(main, text="Operation output", padding=8)
        log_frame.grid(row=5, column=0, sticky="ew", pady=(8, 0))
        log_frame.columnconfigure(0, weight=1)
        self.output = tk.Text(log_frame, height=7, wrap="word", state="disabled", font=("Consolas", 9))
        self.output.grid(row=0, column=0, sticky="ew")
        self.status = tk.StringVar(value="Ready")
        ttk.Label(main, textvariable=self.status, anchor="w").grid(row=6, column=0, sticky="ew", pady=(8, 0))

    def _load_theme(self) -> str:
        try:
            data = json.loads(self.settings_path.read_text(encoding="utf-8"))
            theme = data.get("theme", "Dark")
            if theme in {"Dark", "Light", "Midnight", "Forest", "Solarized"}:
                return theme
        except (OSError, json.JSONDecodeError, AttributeError):
            pass
        return "Dark"

    def _save_theme(self) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.settings_path.with_suffix(".tmp")
        temporary.write_text(json.dumps({"theme": self.theme_name}, indent=2), encoding="utf-8")
        temporary.replace(self.settings_path)

    def _on_theme_selected(self, _event=None) -> None:
        selected = self.theme_var.get()
        if selected not in {"Dark", "Light", "Midnight", "Forest", "Solarized"}:
            return
        self.theme_name = selected
        self._apply_theme()
        try:
            self._save_theme()
        except OSError as exc:
            self._log(f"Could not save theme preference: {exc}")

    def _apply_theme(self) -> None:
        palettes = {
            "Dark": {
                "bg": "#202124", "panel": "#292a2d", "field": "#17181a",
                "fg": "#e8eaed", "muted": "#aeb4bb", "accent": "#8ab4f8",
                "select": "#355b86", "border": "#414449",
            },
            "Light": {
                "bg": "#f3f4f6", "panel": "#ffffff", "field": "#ffffff",
                "fg": "#202124", "muted": "#5f6368", "accent": "#1a73e8",
                "select": "#cfe2ff", "border": "#d6d9de",
            },
            "Midnight": {
                "bg": "#111827", "panel": "#1b263b", "field": "#0b1220",
                "fg": "#e5edf8", "muted": "#9aabc2", "accent": "#7dd3fc",
                "select": "#244b70", "border": "#33445e",
            },
            "Forest": {
                "bg": "#18251e", "panel": "#22352a", "field": "#101b15",
                "fg": "#e4f1e7", "muted": "#a8c0ad", "accent": "#8bd5a5",
                "select": "#315d43", "border": "#3d5947",
            },
            "Solarized": {
                "bg": "#002b36", "panel": "#073642", "field": "#00212a",
                "fg": "#eee8d5", "muted": "#93a1a1", "accent": "#2aa198",
                "select": "#14545e", "border": "#31545a",
            },
        }
        p = palettes.get(self.theme_name, palettes["Dark"])
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.configure(background=p["bg"])
        style.configure(".", background=p["bg"], foreground=p["fg"], font=("Segoe UI", 9))
        style.configure("TFrame", background=p["bg"])
        style.configure("TLabel", background=p["bg"], foreground=p["fg"])
        style.configure("TButton", background=p["panel"], foreground=p["fg"],
                        bordercolor=p["border"], focusthickness=1, focuscolor=p["accent"],
                        padding=(9, 5))
        style.map("TButton",
                  background=[("active", p["select"]), ("disabled", p["bg"])],
                  foreground=[("disabled", p["muted"])])
        style.configure("TLabelframe", background=p["bg"], foreground=p["fg"],
                        bordercolor=p["border"])
        style.configure("TLabelframe.Label", background=p["bg"], foreground=p["fg"])
        style.configure("TCombobox", fieldbackground=p["field"], background=p["panel"],
                        foreground=p["fg"], arrowcolor=p["fg"], bordercolor=p["border"])
        style.map("TCombobox", fieldbackground=[("readonly", p["field"])],
                  foreground=[("readonly", p["fg"])])
        style.configure("TScrollbar", background=p["panel"], troughcolor=p["bg"],
                        bordercolor=p["bg"], arrowcolor=p["fg"])
        for widget in (getattr(self, "project_list", None),
                       getattr(self, "files_list", None)):
            if widget is not None:
                widget.configure(
                    background=p["field"], foreground=p["fg"],
                    selectbackground=p["select"], selectforeground=p["fg"],
                    highlightbackground=p["border"], highlightcolor=p["accent"],
                    relief="flat", borderwidth=0,
                )
        output = getattr(self, "output", None)
        if output is not None:
            output.configure(
                background=p["field"], foreground=p["fg"],
                insertbackground=p["fg"], selectbackground=p["select"],
                highlightbackground=p["border"], highlightcolor=p["accent"],
                relief="flat", borderwidth=0,
            )

    def _log(self, text: str) -> None:
        self.output.configure(state="normal")
        self.output.insert("end", text.rstrip() + "\n")
        self.output.see("end")
        self.output.configure(state="disabled")

    def _refresh_projects(self) -> None:
        self.project_list.delete(0, "end")
        for project in self.store.projects:
            self.project_list.insert("end", project["name"])
        if self.selected_path:
            index = next((i for i, p in enumerate(self.store.projects) if p["path"] == self.selected_path), None)
            if index is not None:
                self.project_list.selection_set(index)
                self._on_select()
        elif self.store.projects:
            self.project_list.selection_set(0)
            self._on_select()

    def _selected_project(self) -> dict | None:
        if not self.selected_path:
            return None
        return next((p for p in self.store.projects if p["path"] == self.selected_path), None)

    def _on_select(self, _event=None) -> None:
        selection = self.project_list.curselection()
        if not selection:
            return
        project = self.store.projects[selection[0]]
        self.selected_path = project["path"]
        self.project_title.configure(text=project["name"])
        self.refresh_selected()

    def _require_project(self) -> str | None:
        if not self.selected_path:
            messagebox.showinfo("Select a project", "Choose or add a project first.")
            return None
        if not Path(self.selected_path).is_dir():
            messagebox.showerror("Folder missing", "The selected project folder no longer exists.")
            return None
        return self.selected_path

    def refresh_selected(self) -> None:
        if not self.selected_path:
            self.branch_label.configure(text="Branch: —")
            self.remote_label.configure(text="Remote: —")
            self.files_list.delete(0, "end")
            self.files_list.insert("end", "Create a project or add an existing folder to begin.")
            return
        path = self._require_project()
        if not path:
            return
        self.files_list.delete(0, "end")
        if not Git.is_repository(path):
            self.branch_label.configure(text="Branch: Not a Git repository")
            self.remote_label.configure(text="Remote: —")
            self.files_list.insert("end", "This folder has not been initialized with Git.")
            return
        try:
            branch, changes = Git.status(path)
            remote = Git.remote_url(path) or "Not configured"
            self.branch_label.configure(text=f"Branch: {branch}")
            self.remote_label.configure(text=f"Remote: {remote}")
            if changes:
                for line in changes:
                    self.files_list.insert("end", line)
            else:
                self.files_list.insert("end", "Working tree clean")
        except GitError as exc:
            self._show_error(exc)

    def _run_async(self, label: str, operation) -> None:
        if self.busy:
            messagebox.showinfo("Please wait", "Another Git operation is already running.")
            return
        self.busy = True
        self.status.set(label + "…")
        for button in self.action_buttons:
            button.configure(state="disabled")

        def worker():
            try:
                result = operation()
                self.events.put(("success", label, result or "Completed."))
            except Exception as exc:
                self.events.put(("error", label, exc))

        threading.Thread(target=worker, daemon=True).start()

    def _poll_events(self) -> None:
        try:
            while True:
                kind, label, result = self.events.get_nowait()
                self.busy = False
                for button in self.action_buttons:
                    button.configure(state="normal")
                if kind == "success":
                    if label == "Clone repository" and self.store.projects:
                        self.selected_path = self.store.projects[-1]["path"]
                        self._refresh_projects()
                    self.status.set(label + " completed")
                    self._log(f"$ {label}\n{result}")
                    self.refresh_selected()
                else:
                    self.status.set(label + " failed")
                    self._log(f"! {label}: {result}\n{getattr(result, 'output', '')}")
                    self._show_error(result)
        except queue.Empty:
            pass
        self.after(120, self._poll_events)

    def _show_error(self, error) -> None:
        detail = str(error)
        output = getattr(error, "output", "")
        if output:
            detail += "\n\n" + output
        messagebox.showerror("Git Manager", detail)

    def new_project(self) -> None:
        name = simpledialog.askstring("New project", "Project name:")
        if not name:
            return
        try:
            path = self.store.create(name)
            self.selected_path = str(path)
            self._refresh_projects()
            self._log(f"Created project folder: {path}")
        except Exception as exc:
            messagebox.showerror("Could not create project", str(exc))

    def add_existing(self) -> None:
        folder = filedialog.askdirectory(title="Choose an existing project folder")
        if not folder:
            return
        name = simpledialog.askstring("Project name", "Display name:", initialvalue=Path(folder).name)
        if not name:
            return
        self.store.add(name, folder)
        self.selected_path = str(Path(folder).resolve())
        self._refresh_projects()
        self._log(f"Added existing folder: {folder}")

    def clone_repository(self) -> None:
        url = simpledialog.askstring("Clone repository", "GitHub or Git remote URL:")
        if not url:
            return
        name = simpledialog.askstring("Project name", "Name for this project:", initialvalue=url.rstrip("/").split("/")[-1].removesuffix(".git"))
        if not name:
            return
        parent = filedialog.askdirectory(title="Choose parent folder", initialdir=str(default_projects_directory()))
        if not parent:
            return
        destination = Path(parent) / self.store.slug(name)
        self._run_async("Clone repository", lambda: self._clone_and_register(name, url, destination))

    def _clone_and_register(self, name: str, url: str, destination: Path) -> str:
        result = Git.clone(url, destination)
        self.store.add(name, destination)
        return result or f"Cloned into {destination}"

    def set_remote(self) -> None:
        path = self._require_project()
        if not path:
            return
        if not Git.is_repository(path):
            messagebox.showinfo("Initialize Git first", "Use Initialize Git before configuring a remote.")
            return
        url = simpledialog.askstring("GitHub remote", "Repository URL (HTTPS or SSH):", initialvalue=Git.remote_url(path))
        if not url:
            return
        self._run_async("Set GitHub remote", lambda: Git.set_remote(path, url))

    def initialize_git(self) -> None:
        path = self._require_project()
        if not path:
            return
        if Git.is_repository(path):
            messagebox.showinfo("Already initialized", "This folder is already inside a Git repository.")
            return
        if not messagebox.askyesno("Initialize Git", "Initialize a Git repository in this folder?"):
            return
        self._run_async("Initialize Git", lambda: Git.init(path))

    def commit(self) -> None:
        path = self._require_project()
        if not path:
            return
        message = simpledialog.askstring("Commit changes", "Commit message:")
        if not message:
            return
        self._run_async("Commit", lambda: Git.commit(path, message))

    def push(self) -> None:
        path = self._require_project()
        if path:
            self._run_async("Push", lambda: Git.push(path))

    def pull(self) -> None:
        path = self._require_project()
        if not path:
            return
        warning = (
            "Pull will make this local project match the latest commit on its GitHub upstream.\n\n"
            "This will discard uncommitted changes and local commits that are not on GitHub, "
            "and delete untracked, non-ignored files. Files excluded by .gitignore are kept.\n\n"
            "This does not change or delete anything on GitHub. Continue?"
        )
        if not messagebox.askyesno(
            "Warning — Pull will discard local changes",
            warning,
            icon="warning",
            default="no",
            parent=self,
        ):
            return
        self._run_async("Pull", lambda: Git.pull(path))

    def apply_patch(self) -> None:
        path = self._require_project()
        if not path:
            return
        patch_file = filedialog.askopenfilename(
            title="Choose a patch file",
            filetypes=[("Patch files", "*.patch *.diff"), ("All files", "*.*")],
        )
        if not patch_file:
            return
        if not messagebox.askyesno(
            "Apply Patch",
            "Apply this patch to the selected project?\n\n"
            "Git will check whether it applies cleanly first. The patch changes local files "
            "but does not create a commit or push anything.",
        ):
            return
        self._run_async("Apply Patch", lambda: Git.apply_patch(path, patch_file))

    def commit_push(self) -> None:
        path = self._require_project()
        if not path:
            return
        message = simpledialog.askstring("Commit & Push", "Commit message:")
        if not message:
            return

        def operation():
            commit_output = Git.commit(path, message)
            push_output = Git.push(path)
            return "COMMIT:\n" + commit_output + "\n\nPUSH:\n" + push_output

        self._run_async("Commit & Push", operation)

    def open_folder(self) -> None:
        path = self._require_project()
        if not path:
            return
        import os
        import subprocess
        import sys
        if sys.platform == "win32":
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])

    def remove_project(self) -> None:
        project = self._selected_project()
        if not project:
            return
        if not messagebox.askyesno("Remove project", f"Remove '{project['name']}' from the list?\n\nThe folder and its files will NOT be deleted."):
            return
        self.store.remove_from_list(project["path"])
        self.selected_path = None
        self._refresh_projects()
        self.project_title.configure(text="Select a project")
        self.branch_label.configure(text="Branch: —")
        self.remote_label.configure(text="Remote: —")
        self.files_list.delete(0, "end")


if __name__ == "__main__":
    if not Git.available():
        print("Warning: Git was not found on PATH. Install Git to use repository actions.")
    app = GitManagerApp()
    app.mainloop()

import os
import subprocess
import webbrowser
from pathlib import Path

HOME = Path.home()

COMMON_FOLDERS = {
    "desktop": HOME / "Desktop",
    "downloads": HOME / "Downloads",
    "documents": HOME / "Documents",
    "pictures": HOME / "Pictures",
    "screenshots": HOME / "Pictures" / "Screenshots",
    "jarvis": Path(r"D:\jarvis"),
}

SEARCH_ROOTS = [
    HOME / "Desktop",
    HOME / "Downloads",
    HOME / "Documents",
    Path(r"D:\jarvis"),
]

SKIP_DIRS = {"node_modules", ".git", "__pycache__", "venv", ".venv", "dist", "build"}

WORKSPACES = {
    "jarvis": {
        "vscode": r"D:\jarvis",
        "urls": ["http://localhost:5173", "http://127.0.0.1:8000/docs"],
    },
    "study": {
        "vscode": None,
        "urls": ["https://leetcode.com/problemset/", "https://github.com"],
    },
    "coding": {
        "vscode": r"D:\jarvis",
        "urls": ["https://github.com", "https://leetcode.com"],
    },
}


def _scan_dir(root: Path, query_lower: str, matches: list[Path], max_results: int, max_depth: int = 4, depth: int = 0):
    """Fast recursive search using os.scandir() while skipping heavy build folders."""
    if depth > max_depth or len(matches) >= max_results:
        return
    try:
        with os.scandir(root) as entries:
            for entry in entries:
                if len(matches) >= max_results:
                    return
                if entry.is_dir(follow_symlinks=False):
                    if entry.name in SKIP_DIRS or entry.name.startswith("."):
                        continue
                    if query_lower in entry.name.lower():
                        matches.append(Path(entry.path))
                    _scan_dir(Path(entry.path), query_lower, matches, max_results, max_depth, depth + 1)
                elif query_lower in entry.name.lower():
                    matches.append(Path(entry.path))
    except (PermissionError, OSError):
        return


def find_file(query: str, max_results: int = 5) -> str:
    """Searches Desktop, Downloads, Documents, and D:\\jarvis for a file or folder name."""
    cleaned = query.strip()
    if not cleaned:
        return "Please tell me what file or folder name to search for."

    matches: list[Path] = []
    for root in SEARCH_ROOTS:
        if root.exists():
            _scan_dir(root, cleaned.lower(), matches, max_results=max_results)
        if len(matches) >= max_results:
            break

    if not matches:
        return f"No files or folders matching '{cleaned}' were found."

    formatted = [f"{i}. {m.name} ({m.parent})" for i, m in enumerate(matches, start=1)]
    return f"Found {len(matches)} match(es) for '{cleaned}': " + " | ".join(formatted)


def open_folder(folder_name: str) -> str:
    """Opens a common Windows folder in File Explorer."""
    key = folder_name.strip().lower()
    target = COMMON_FOLDERS.get(key)

    if target and target.exists():
        os.startfile(str(target))
        return f"Opened {key} folder."

    # Fallback: search for a matching folder name
    matches: list[Path] = []
    for root in SEARCH_ROOTS:
        if root.exists():
            _scan_dir(root, key, matches, max_results=3)
    for m in matches:
        if m.is_dir():
            os.startfile(str(m))
            return f"Opened folder {m.name}."

    return f"Could not find a folder named '{folder_name}'."


def open_file(query: str) -> str:
    """Finds the first matching file and opens it with its default Windows application."""
    cleaned = query.strip()
    if not cleaned:
        return "Please specify which file to open."

    matches: list[Path] = []
    for root in SEARCH_ROOTS:
        if root.exists():
            _scan_dir(root, cleaned.lower(), matches, max_results=5)

    for m in matches:
        if m.is_file():
            os.startfile(str(m))
            return f"Opening {m.name}."

    return f"Could not find a file matching '{cleaned}'."


def launch_workspace(workspace_name: str) -> str:
    """Launches a predefined coding or study workspace (VS Code + browser tabs)."""
    key = workspace_name.strip().lower()
    ws = WORKSPACES.get(key)
    if not ws:
        available = ", ".join(WORKSPACES.keys())
        return f"Workspace '{workspace_name}' not found. Available workspaces: {available}."

    if ws.get("vscode"):
        subprocess.Popen(["cmd", "/c", "code", ws["vscode"]], shell=False)

    for url in ws.get("urls", []):
        webbrowser.open_new_tab(url)

    return f"Launched {key} workspace."
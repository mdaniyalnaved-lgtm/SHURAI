"""Entry point for both launcher and the portable PyInstaller build."""
import contextlib
import io
import sys

def self_test():
    """No network, no credentials, no user data; exercise imports and Tcl/Tk."""
    from shurai.doctor import main as doctor
    from shurai.ui import App
    import tkinter as tk
    with contextlib.redirect_stdout(io.StringIO()):
        if doctor():
            return 1
    root = tk.Tk()
    try:
        root.withdraw()
        root.update_idletasks()
    finally:
        root.destroy()
    # Use a synthetic scoped workspace in the checkout, not Windows AppData.
    # The actual frozen binary exercises approval, creation, project move and undo.
    import tempfile, threading
    from pathlib import Path
    from shurai.config import Settings
    from shurai.agent import Agent
    from shurai.storage import Store
    with tempfile.TemporaryDirectory(prefix="shurai-test-",dir=Path.cwd()) as tmp:
        base=Path(tmp);scope=base/"workspace";scope.mkdir()
        store=Store(base/"journal.db")
        a=Agent(store,Settings(scope=str(scope),provider="commands"),"",lambda *args:True,threading.Event(),lambda *args:None)
        result=a.run("create a folder called SmokeTest-v1.0.0")
        p=scope/"SmokeTest-v1.0.0"
        if not p.is_dir() or "Created and verified" not in result:return 1
        (p/"pyproject.toml").write_text("[project]")
        preview=a.run("preview projects")
        if "SmokeTest-v1.0.0" not in preview or not p.is_dir():return 1
        result=a.run("group projects")
        destination=scope/"Projects"/"SmokeTest"/p.name
        if p.exists() or not (destination/"pyproject.toml").is_file():return 1
        import re
        token=re.search(r"Undo using: undo ([0-9a-f]{12})",result)
        if not token:return 1
        a.run("undo "+token[1])
        if not (p/"pyproject.toml").is_file() or destination.exists():return 1
    return 0

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        try:
            raise SystemExit(self_test())
        except Exception:
            raise SystemExit(1)
    from shurai.ui import main
    main()

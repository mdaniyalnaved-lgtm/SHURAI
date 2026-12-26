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
    return 0

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        try:
            raise SystemExit(self_test())
        except Exception:
            raise SystemExit(1)
    from shurai.ui import main
    main()

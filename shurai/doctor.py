"""Non-invasive environment check (no API request)."""
import importlib, platform, json, sys
def main():
    print("SHURAI environment check");print(platform.platform());print(sys.version)
    required=["tkinter","httpx","psutil","PIL","docx","pptx","openpyxl","pypdf","reportlab"]
    failures=[]
    for name in required:
        try:importlib.import_module(name);print(f"OK  {name}")
        except ImportError:failures.append(name);print(f"MISSING  {name}")
    try:
        from .system import diagnostics
        print(json.dumps(diagnostics(),indent=2))
    except Exception as e: print("Diagnostics unavailable:",type(e).__name__)
    if platform.system()!="Windows":print("Windows desktop, speech and Credential Manager checks require Windows.")
    else:
        try:
            from keyring.backends.Windows import WinVaultKeyring
            WinVaultKeyring();print("Credential Manager backend import OK (no key accessed)")
        except Exception:print("Credential Manager unavailable: session key only.")
    return int(bool(failures))
if __name__=="__main__":raise SystemExit(main())

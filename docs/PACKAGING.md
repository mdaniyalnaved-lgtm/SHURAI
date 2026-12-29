# Windows distribution

There are two different executables, intentionally distinguished:

| File | Purpose | Needs sibling files? | Python runtime |
| --- | --- | --- | --- |
| `SHURAI.exe` (top level, included) | Native one-click setup/start launcher | Yes: keep the complete extracted folder | Uses installed Python or optionally installs it at setup |
| `dist/SHURAI.exe` (built on Windows) | Frozen portable GUI application | No | Bundled by PyInstaller |

The included native GUI launcher uses three standard Windows system DLLs.
It opens only the sibling run_shurai.bat file, using the application's
own directory rather than the current shell directory. Its source and
cross-build script are in packaging/. It does not itself download or
install anything. The readable setup script prompts separately for package
installation and for the optional WinGet Python install. The launcher is
unsigned and was not executed on Windows. No Windows security settings are
changed; use run_shurai.bat if the executable is blocked.

## Create the actual portable file

On Windows x64, double-click build.bat. The script checks the Python
environment, installs the pinned PyInstaller version, runs unittest, freezes
one windowed EXE and runs its --self-test mode. This smoke mode checks the
packaged dependencies and Tcl/Tk initialization without opening the main UI
or accessing user data, API keys or a local model. If successful, distribute
dist/SHURAI.exe. Smoke testing with an ordinary Windows user account,
on a machine without Python, is still recommended before wide distribution.

The executable is unsigned. For public distribution use a trusted
release channel and consider normal Authenticode code signing; don't
instruct users to bypass OS security.

## Automated Windows build

In a GitHub repository containing this folder's contents (including
.github/workflows/windows-exe.yml), open Actions > Windows standalone
executable > Run workflow. It also runs on version tags. The Windows
runner performs the tests, frozen-app smoke test, and artifact upload.
After a successful run, download the SHURAI-Windows-x64 artifact and extract
the single SHURAI.exe. For v0.2.2, the release workflow publishes the frozen asset only after Windows tests and smoke checks pass; consult the actual Actions run.

## Local intelligence

Neither executable bundles Ollama or a model. These can be installed separately,
with the recommended model downloaded once. Built-in deterministic local
commands do not require them, and there is no automatic paid-cloud fallback.

## Verification status

Linux: source tests and native launcher PE format, import table and
cross-build checked. Windows: first-run prompts, actual launcher execution,
frozen app verification is gated in GitHub Actions. Manual interactive GUI startup and real GPU/Ollama behavior are not validated by that smoke test.

## Windows CI follow-up
The initial v0.2.1 Windows workflow installed its dependencies successfully,
but tests used Python's default temporary directory under AppData, which is
correctly rejected by the scope policy. On main, test fixtures now use an
isolated temporary directory in the checkout; the production scope policy
is unchanged. The original release tag/archive remain intact. See GitHub Actions
for the Windows build and artifact status.

# Python environment explained: Conda, `.venv`, pip and the requirements files

Audience: an IT admin or developer who knows .NET/C# environments well and is new to Python.
Companion documents:

- `README - Python developer workflow.md`: step-by-step tasks (new machine, add a package, rebuild).
- `README - Python command cheat sheet.md`: small, frequently used commands.

## 1. The big picture

| Layer | Location | Purpose | Scope | In git? |
|---|---|---|---|---|
| Conda (Anaconda) | `C:\ProgramData\Anaconda3` | Supplies the Python 3.12 interpreter (and a large pre-installed library set we deliberately do not use) | Whole machine, installed once | No |
| `.venv` | `<solution>\.venv` | Private copy of exactly the packages this solution needs | Per solution, disposable | No (ignored) |
| `requirements.txt` | solution root | Runtime packages, pinned with `==` | Per solution | **Yes, source of truth** |
| `requirements-dev.txt` | solution root | `-r requirements.txt` plus dev tools (mypy, ruff, pytest, pyright, pre-commit, type stubs) | Per solution | **Yes, source of truth** |
| `Rebuild-Venv.ps1` | solution root | Deletes and recreates `.venv` from `requirements-dev.txt` | Per solution | Yes |
| pip cache | `%LOCALAPPDATA%\pip\cache` | Downloaded wheels, reused on later installs | Per user | No |

Rough .NET analogies:

| Python | .NET equivalent |
|---|---|
| Conda / python.exe | Installed SDK / runtime |
| `.venv` | A per-solution restored `packages` folder |
| `requirements*.txt` | `PackageReference` items in the `.csproj` (or a lock file if fully pinned) |
| pip | `dotnet restore` / NuGet client |
| pip cache | `%USERPROFILE%\.nuget\packages` |
| `Rebuild-Venv.ps1` | "delete bin/obj, then restore" |

## 2. How Conda and the `.venv` relate

This solution uses Conda **only as a source of the Python interpreter**. The `.venv` is a standard
`python -m venv` environment, not a conda environment. `.venv\pyvenv.cfg` shows the link:

```
home = C:\ProgramData\Anaconda3
include-system-site-packages = false
version = 3.12.7
```

- `home` points at the base interpreter. The `.venv` does **not** contain its own copy of Python; it has a small
  launcher (`Scripts\python.exe`) that borrows the runtime from `home`.
  If Anaconda is moved, removed or its Python minor version changes, the `.venv` stops working and must be rebuilt.
- The path is absolute, so a `.venv` is **not portable**. Never copy it to another machine; rebuild it there.
- `include-system-site-packages = false` hides everything Anaconda has installed. Only packages installed into the
  `.venv` are importable. That is what makes the environment reproducible from the requirements files.
  It is also why numpy, scipy and pandas exist twice on disk (once in Anaconda, once in the `.venv`).
- Python 3.12 is the required minor version. Visual Studio, the `.pyproj` files, CI (`python-ci.yml`, `copilot-setup-steps.yml`) and `Rebuild-Venv.ps1` all assume it.

## 3. What is inside `.venv`

```
.venv\
  pyvenv.cfg          link back to the base interpreter (see above)
  Scripts\            python.exe, pip.exe, mypy.exe, ruff.exe, pytest.exe ..., activate scripts
  Lib\site-packages\  every installed package (this is the large folder)
  Include\, share\    small; rarely of interest
```

Measured on the reference machine: about **544 MB in about 24,500 files**. Largest items: scipy (~120 MB),
pandas (~63 MB), scikit-learn (~45 MB), numpy (~31 MB), matplotlib (~27 MB), pyright (~19 MB), mypy (~15 MB).
This size is normal for a data-science stack and cannot be reduced meaningfully.

## 4. What happens when someone runs `pip install <package>`

1. pip installs the package **and its dependencies** into the `Lib\site-packages` of the environment whose pip is
   running. Inside the `.venv` that is the `.venv`. Outside it, it is the base Anaconda or user profile (see 7).
2. The downloaded wheel is cached in `%LOCALAPPDATA%\pip\cache`, not in the solution.
3. **pip never edits `requirements.txt` or `requirements-dev.txt`.** Unlike `dotnet add package`, nothing is
   recorded. The files change only when a person edits them (or Dependabot proposes a change, see 8).

Consequences of an "ad hoc" install:

- It exists only in that one `.venv`. Other developers, CI and the next rebuild will not have it.
- A rebuild silently removes it.
- Correct practice: add a pinned line to the requirements file, run the install from the file, commit the change.

Limitation: the files pin only top-level packages. Transitive dependencies (for example numpy's own requirements)
resolve to whatever is current at install time, so two rebuilds on different days can differ slightly.
If that becomes a problem, add a fully pinned lock file (`pip freeze`, `pip-tools` or `uv`).

## 5. Does the `.venv` need to be rebuilt?

Not routinely. Rebuild (`.\Rebuild-Venv.ps1`) when:

- the folder was deleted or is corrupt,
- Visual Studio reports the environment as missing or incorrectly configured,
- Anaconda was upgraded, moved or removed,
- the Python minor version changes (for example 3.12 to 3.13),
- you want to prove the requirements files are complete and that nothing relies on ad hoc installs.

Do **not** rebuild just to add or upgrade a package; edit the requirements file and run
`pip install -r requirements-dev.txt` instead.

## 6. What `Rebuild-Venv.ps1` does

1. Confirms it is in a solution root and that the requirements file exists (default `requirements-dev.txt`).
2. Finds a base Python matching `-RequiredVersion` (default `3.12`): `py` launcher, then `python` on PATH (skipping the
   Windows Store stub), then well-known Anaconda/Miniconda/python.org locations. Or use `-PythonPath`.
3. Stops processes that run from the `.venv` (they lock files), then deletes the folder, retrying up to five times.
4. `python -m venv .venv`, upgrades pip, then `pip install -r requirements-dev.txt` (up to three attempts; retries
   use `--no-cache-dir` in case a cached wheel is corrupt).
5. Verifies: `pip install --dry-run` (detects anything still missing) and `pip check` (detects inconsistent versions).

It prompts before deleting an existing `.venv`; supports `-WhatIf` and `-Confirm:$false`.

## 7. Gotcha: three different "pips"

On the reference machine, plain `python -m pip --version` (outside the `.venv`) reports a pip under
`C:\Users\<user>\AppData\Roaming\Python\Python312\site-packages`: a per-user install layered over Anaconda.
The `.venv` has its own separate pip. Always check which one you are talking to (the cheat sheet shows how), and
prefer the explicit form `.venv\Scripts\python -m pip ...` in scripts and instructions.

Also, `py -0` finds no interpreters here because Anaconda does not register with the Windows `py` launcher.
The rebuild script copes by checking `PATH` and well-known Anaconda paths.

## 8. Related automation in this repo

- `.pre-commit-config.yaml`: the single definition of the checks. Fast hooks run on every commit and the slow
  whole-project ones (mypy, pyright, pytest) on every push, using the repo's `.venv`.
- `.github\workflows\python-ci.yml`: CI builds a `.venv` from the same requirements files and runs that same hook file.
- `.github\workflows\copilot-setup-steps.yml`: builds the same `.venv` and installs the pre-commit hooks for the Copilot
  cloud agent.
- `.github\copilot-instructions.md` and `.github\instructions\*.instructions.md`: the rules Copilot follows.
- `.github\dependabot.yml`: proposes version bumps for the requirements files.
- `.editorconfig`: CRLF line endings, UTF-8, 4-space indent, 120-column Python.

## 9. Size, backups and source control

- `.venv/` is listed in `.gitignore`, so git is already correct.
- The size problem for backups is as much about the **file count (about 24,500)** as the megabytes.
- Recommended: **exclude `.venv\` from file backups, cloud sync and, if policy allows, real-time antivirus scanning.**
  It can be regenerated in minutes from the committed files. Back up the requirements files and `Rebuild-Venv.ps1`.
- Not recommended: sharing one environment across solutions (loses isolation); enabling system site packages (loses
  reproducibility and version pinning); relocating `.venv` outside the repo (breaks the Visual Studio, script, CI and
  pre-commit conventions).

## 10. Key principles

1. The requirements files are the source of truth; the `.venv` is disposable.
2. Never rely on an ad hoc `pip install`; record it in a requirements file.
3. Never copy a `.venv` between machines or folders; rebuild it.
4. Do not back up `.venv`.
5. After changing the base Python (Anaconda update), rebuild the `.venv`.

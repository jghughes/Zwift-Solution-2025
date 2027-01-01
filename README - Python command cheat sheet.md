# Python command cheat sheet

Small, frequently used PowerShell commands. Run from the solution root unless stated otherwise.
The solution's interpreter is `.venv\Scripts\python`.

## 1. Which Python am I using?

```powershell
python --version                        # interpreter first on PATH (here: Anaconda 3.12.x)
where.exe python                        # every python.exe on PATH, in priority order
.venv\Scripts\python --version          # the solution's interpreter
.venv\Scripts\python -c "import sys; print(sys.executable)"
```

Is the interpreter running a venv? (`True` means yes)

```powershell
.venv\Scripts\python -c "import sys; print(sys.prefix != sys.base_prefix)"
.venv\Scripts\python -c "import sys; print('venv:', sys.prefix); print('base:', sys.base_prefix)"
```

Which Python does the `.venv` point to?

```powershell
Get-Content .venv\pyvenv.cfg
```

Beware: the Windows Store stub (`...\WindowsApps\python.exe`) can appear in `where.exe python`. It is not a real
Python; ignore it (Settings > Apps > Advanced app settings > App execution aliases can switch it off).

## 2. Check and update the base interpreter (Conda)

Check the current version and what is available:

```powershell
python --version
conda --version
conda info --base                               # Anaconda install folder
conda search "python>=3.12,<3.13"               # newest 3.12.x patch releases offered (last lines = newest)
```

Compare the `python --version` result with the last line of the search output. Example from the reference machine:
installed 3.12.7, available 3.12.16.

Update. These modify `C:\ProgramData\Anaconda3`, so use an **administrator** PowerShell, and close Visual Studio
and Python processes first:

```powershell
conda update -n base conda                       # update the conda tool itself (safe, do this first)
conda install -n base "python=3.12"              # newest 3.12.x patch release; stays on 3.12
conda update -n base --all                       # everything Conda manages (large; see warning)
```

After any of these, **rebuild the venv**:

```powershell
.\Rebuild-Venv.ps1
```

Warnings:

- Do not run `conda update python` blindly: it can move to a newer minor version (3.13), which breaks the solution's
  3.12 requirement. Pin the minor version as shown.
- Conda is only the supplier of the interpreter. The solution's packages come from the `.venv`, so `conda update --all`
  does not update the solution's libraries and is usually unnecessary.
- If your enterprise manages Anaconda centrally, request the update from whoever owns the installation.
- Changing to a new minor version (for example 3.13) is a project decision: update `RequiredVersion` in
  `Rebuild-Venv.ps1`, the `.pyproj` files, `pyproject.toml`, CI (`python-ci.yml`, `copilot-setup-steps.yml`) and the docs
  together, and test everything.

## 3. pip

Always use the explicit form so you know which pip you are changing:

```powershell
.venv\Scripts\python -m pip --version                   # shows pip version and the folder it belongs to
.venv\Scripts\python -m pip install --upgrade pip       # upgrade pip itself (inside the .venv)
.venv\Scripts\python -m pip list                        # installed packages
.venv\Scripts\python -m pip list --outdated             # installed vs newest available
.venv\Scripts\python -m pip show pandas                 # details, location and dependents of one package
.venv\Scripts\python -m pip check                       # are installed packages mutually consistent?
.venv\Scripts\python -m pip index versions pandas       # all available versions of a package
```

## 4. Install and sync packages

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt      # sync .venv to the requirements files
.venv\Scripts\python -m pip install --dry-run -r requirements-dev.txt   # show what would change; installs nothing
.venv\Scripts\python -m pip install pandas==2.2.3                 # one package (NOT recorded in requirements!)
.venv\Scripts\python -m pip uninstall pandas                      # remove one package (leaves its dependencies)
```

Remember: pip never updates `requirements*.txt`. Edit the file yourself.

## 5. Find out what differs from the requirements files

```powershell
.venv\Scripts\python -m pip freeze > "$env:TEMP\freeze.txt"           # everything installed, including dependencies
.venv\Scripts\python -m pip install --dry-run -r requirements-dev.txt | Select-String "Would install"
```

No "Would install" lines means every requirement is satisfied.

## 6. Pip cache

```powershell
.venv\Scripts\python -m pip cache dir      # where the wheels are cached
.venv\Scripts\python -m pip cache info     # size
.venv\Scripts\python -m pip cache purge    # clear it (rebuilds then re-download everything)
```

## 7. Environment size and health

```powershell
# Size and file count of the .venv
$f = Get-ChildItem .venv -Recurse -File -ErrorAction SilentlyContinue
"{0:N0} MB in {1:N0} files" -f (($f | Measure-Object Length -Sum).Sum / 1MB), $f.Count

# Ten largest packages
Get-ChildItem .venv\Lib\site-packages -Directory | Where-Object Name -notlike '*.dist-info' |
  ForEach-Object { [pscustomobject]@{ Name = $_.Name; MB = [math]::Round((Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1MB, 1) } } |
  Sort-Object MB -Descending | Select-Object -First 10

# Confirm .venv is git-ignored
git check-ignore -v .venv
```

## 8. Rebuild and activate

```powershell
.\Rebuild-Venv.ps1                         # delete and recreate .venv from requirements-dev.txt
.venv\Scripts\Activate.ps1                 # optional: makes plain "python" and "pip" mean the .venv
deactivate                                 # leave the activated venv
```

If activation is blocked by execution policy (first time only, current user):
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
Activation is optional; `.venv\Scripts\python ...` always works and is clearer in scripts.

## 9. Quality checks (same as the hooks and CI)

```powershell
.venv\Scripts\pre-commit run --all-files                          # commit-stage hooks
.venv\Scripts\pre-commit run --all-files --hook-stage pre-push     # push-stage hooks (mypy, pyright, pytest)
.venv\Scripts\pre-commit install                                   # once per clone: commit, commit-message and push hooks
```

The individual tools (these report only; the ruff hooks also rewrite files):

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy .
.venv\Scripts\python -m pyright
.venv\Scripts\python -m pytest
.venv\Scripts\python -m pytest -k name_fragment     # run only matching tests
.venv\Scripts\python Thon.SolutionTools.Nov2026\src\check_import_roots.py
.venv\Scripts\python Thon.SolutionTools.Nov2026\src\check_function_layout.py   # add --report to list every problem
```

## 10. Conda extras

```powershell
conda info                    # install location, channels, versions
conda list                    # packages in Anaconda base (not the .venv)
conda config --show channels  # package sources (enterprise proxies and licensing matter here)
```

## 11. Pip proxy and private index (enterprise)

```powershell
.venv\Scripts\python -m pip config list                  # effective pip settings
.venv\Scripts\python -m pip config debug                 # which config files are consulted
.venv\Scripts\python -m pip install -r requirements-dev.txt --proxy http://proxy.example:8080
```

Persistent settings can go in `%APPDATA%\pip\pip.ini` (per user) or `C:\ProgramData\pip\pip.ini` (all users), for
example `[global]` with `index-url`, `trusted-host` or `proxy`.

# Python developer workflow

How to do the common environment tasks for this solution. Background and reasoning are in
`README - Python environment explained.md`; short one-line commands are in `README - Python command cheat sheet.md`.

All commands are PowerShell, run from the **solution root** (the folder containing `Zwift-Solution-2025.sln`).

## 1. Set up a new machine

1. Install Anaconda (all-users install is expected: `C:\ProgramData\Anaconda3`). This requires administrator rights.
2. Install Visual Studio with the **Python development** workload.
3. Clone the repo.
4. Build the environment:
   ```powershell
   .\Rebuild-Venv.ps1
   ```
   If Python 3.12 is not found automatically:
   ```powershell
   .\Rebuild-Venv.ps1 -PythonPath C:\ProgramData\Anaconda3\python.exe
   ```
5. Enable the commit hooks once per clone:
   ```powershell
   .venv\Scripts\pre-commit install
   ```
6. Open the solution. If Visual Studio does not pick up the environment, right-click **Python Environments** in
   Solution Explorer and choose `.venv`.
7. Smoke test:
   ```powershell
   .venv\Scripts\python -m pytest
   ```

## 2. Daily checks before committing

Same commands CI runs, using the `.venv` tools so versions match the pins:

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy .
.venv\Scripts\python -m pyright
.venv\Scripts\python -m pytest
.venv\Scripts\python Thon.SolutionTools.Nov2026\src\check_import_roots.py
```

## 3. Add a new package

1. Find the version you want:
   ```powershell
   .venv\Scripts\python -m pip index versions <package>
   ```
2. Add one pinned line, alphabetically, to the right file:
   - needed at run time: `requirements.txt`
   - needed only for development (linters, test tools, type stubs): `requirements-dev.txt`

   Example: `rich==13.9.4`
3. Install from the file (this is what records the intent; a bare `pip install rich` records nothing):
   ```powershell
   .venv\Scripts\python -m pip install -r requirements-dev.txt
   ```
4. Run the checks in section 2, then commit the requirements file together with the code that uses the package.

If you only experiment with `pip install <package>` to try something, treat it as temporary: it will vanish on the
next rebuild and your colleagues will not have it.

## 4. Upgrade a package

1. See what is outdated:
   ```powershell
   .venv\Scripts\python -m pip list --outdated
   ```
2. Edit the version in the requirements file (Dependabot also proposes these).
3. `.venv\Scripts\python -m pip install -r requirements-dev.txt`
4. Run the checks in section 2. Upgrade related packages together (for example `numpy`, `pandas`, `scipy`,
   `scikit-learn`, `matplotlib`, and `pandas-stubs`).

## 5. Remove a package

1. Delete its line from the requirements file.
2. Run `.\Rebuild-Venv.ps1`. (`pip uninstall` removes the package but leaves its now-unused dependencies, so a rebuild
   is the clean way.)

## 6. Rebuild the `.venv`

```powershell
.\Rebuild-Venv.ps1                                   # prompts before deleting
.\Rebuild-Venv.ps1 -Confirm:$false                   # no prompt
.\Rebuild-Venv.ps1 -WhatIf                           # show what would happen
.\Rebuild-Venv.ps1 -RequirementsFile requirements.txt   # runtime packages only
```

Close Visual Studio terminals and running Python processes first. The script stops processes that run from the
`.venv`, but an open editor or debugger can still lock files. If delete fails, close Visual Studio and retry.

Rebuild after: Anaconda or Python upgrades, a missing or broken `.venv`, or to prove the requirements are complete.

## 7. Update the base Python (Anaconda)

See the "Check and update the interpreter" section of the cheat sheet. The rule is: **after any change to the base
Python, run `.\Rebuild-Venv.ps1`**. Changing the minor version (3.12 to 3.13) also requires updating `RequiredVersion`
in the script, the `.pyproj` files, `pyproject.toml`, CI and the instructions that say "Python 3.12".

## 8. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| VS says `.venv (Python 3.12 (64-bit))` is missing or incorrectly configured | `.venv` deleted, moved, or base Python changed | `.\Rebuild-Venv.ps1`, then reopen the solution |
| `ModuleNotFoundError` for a package listed in requirements | Wrong interpreter in use (Anaconda or user site, not `.venv`) | Use `.venv\Scripts\python`; check the interpreter selected in VS |
| `ModuleNotFoundError` for a package not in requirements | Someone relied on an ad hoc install | Add it to the requirements file |
| "Could not delete .venv" during rebuild | Files locked by VS, a terminal, mypy/pyright daemon | Close them, retry |
| pip install fails on one package | Network, proxy, or corrupt cache | Rerun (script retries without cache); check proxy/index settings |
| `pip check` reports conflicts | Versions in the requirements files are incompatible | Adjust the pins |
| `.venv` works on one machine but not on a copy | `.venv` was copied (absolute paths inside) | Never copy; rebuild |
| Behaviour differs from a colleague's machine | Floating transitive dependency versions | Compare `pip freeze` output; consider a lock file |

## 9. Backups and sync

Exclude `.venv\` (about 540 MB, about 24,500 files) from backups and file sync. It is regenerated by
`.\Rebuild-Venv.ps1`. Keep backups of `requirements.txt`, `requirements-dev.txt` and `Rebuild-Venv.ps1`
(they are in git).

## 10. Secrets

Never put secrets in requirements, scripts or code. See `README - how to relocate secrets to Azure KeyVault.txt`.

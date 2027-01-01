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
5. Enable the commit, commit-message and push hooks once per clone (this installs the `pre-commit`, `commit-msg` and
   `pre-push` hooks; git
   does not copy hooks when you clone, so every new clone needs it):
   ```powershell
   .venv\Scripts\pre-commit install
   ```
6. Open the solution. If Visual Studio does not pick up the environment, right-click **Python Environments** in
   Solution Explorer and choose `.venv`.
7. Smoke test:
   ```powershell
   .venv\Scripts\python -m pytest
   ```

## 2. Checks before committing and pushing

The hooks in `.pre-commit-config.yaml` run these for you, and CI runs the very same hook file, so there is one
definition of "the checks". To run them by hand:

```powershell
.venv\Scripts\pre-commit run --all-files                          # commit-stage hooks (fast)
.venv\Scripts\pre-commit run --all-files --hook-stage pre-push     # push-stage hooks (slow)
```

| Stage | When it runs | Hooks |
|---|---|---|
| `pre-commit` | every `git commit`, staged files only | private-key, merge-marker and large-file (over 1000 KB) guards, line-ending, final-newline and trailing-whitespace checks (`.py`, `.yml`, `.toml`, `.md`), YAML and TOML syntax, import roots, function layout, `ruff check --fix`, `ruff format` |
| `pre-push` | every `git push`, whole project | `mypy`, `pyright`, `pytest` |
| `commit-msg` | every `git commit`, after you write the message | first line must start with a capitalised word and a space (for example `Update ...`); CI does not run this one |

Note that the ruff, final-newline and trailing-whitespace hooks **rewrite files**, whereas the commands below only report. To run the
individual tools directly, using the `.venv` tools so versions match the pins:

```powershell
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
.venv\Scripts\python -m mypy .
.venv\Scripts\python -m pyright
.venv\Scripts\python -m pytest
.venv\Scripts\python Thon.SolutionTools.Nov2026\src\check_import_roots.py
.venv\Scripts\python Thon.SolutionTools.Nov2026\src\check_function_layout.py
```

`check_import_roots.py` keeps the import-root lists in sync; `check_function_layout.py` enforces the bottom-up
function order within a module (`python.instructions.md`, "Function layout"). Add `--report` to the latter to list every
problem.

## 3. Commit and push sequence

Work is currently committed straight to `master`. For a large or risky change, use a branch and a pull request
instead; CI runs on pull requests too.

1. **Commit.** Commit before you pull: pulling with uncommitted changes can fail or tangle with incoming changes.
   Write a one-line imperative summary that starts with a verb, as in the existing history
   (`Update rider compute item and entry point scripts`, `Add composite curve fit tool and tests`). Keep related
   changes together, and commit a requirements file with the code that uses the package.
2. **Let the commit hook run.** If it fails:
   - If ruff, the final-newline fixer or the trailing-whitespace fixer rewrote files, the commit is rejected on purpose. Stage the rewritten files and commit again.
   - If the commit-message check failed, reword the first line to start with a capitalised imperative verb and commit
     again.
   - If a guard, the import-roots check or the function-layout check failed, fix the cause (for example
     `python Thon.SolutionTools.Nov2026\src\check_import_roots.py --fix`, or move a helper function above its caller)
     and commit again.
3. **Pull, then push.** Git > Pull so you build on the latest `master` (Dependabot and the Copilot cloud agent can also
   push changes). This repo's `pull.rebase` is `false`, so a plain Pull creates a merge commit when `master` has moved;
   use `git pull --rebase` for a linear history. The commit hook does not see a merge commit, only the push hook does,
   which is why it checks the whole project. Then push. The push hook runs `mypy`, `pyright` and `pytest` over the
   whole project, so it takes a while. From Visual Studio, progress and failures appear in Output > Source Control -
   Git. A failure rejects the push; fix it, commit and push again.
4. **Check CI.** Open the Actions tab on GitHub and confirm "Python CI" is green for your push. If it is red, fix it
   forward promptly.
5. **Commits made by Copilot** carry the trailer `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>`.

Rules:

- Never use `--no-verify`. If the hooks cannot run because the `.venv` is missing or broken, run
  `.\Rebuild-Venv.ps1` rather than bypassing them.
- The hook only catches private keys, merge markers and files over 1000 KB. It does **not** catch API tokens or
  connection strings. Keep those in Azure Key Vault (section 11) and make sure GitHub **push protection** is on
  (repository Settings > Code security > Secret scanning > Push protection).
- Hooks are installed per clone. Anything committed without them (for example by a cloud agent, or after deleting
  `.git`) is only checked later by CI.
- Consider a branch protection rule on `master` that requires the "Python CI" check to pass, so a red build cannot be
  merged unnoticed.

## 4. Add a new package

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
4. Run the checks in section 2, then commit the requirements file together with the code that uses the package
   (section 3).

If you only experiment with `pip install <package>` to try something, treat it as temporary: it will vanish on the
next rebuild and your colleagues will not have it.

## 5. Upgrade a package

1. See what is outdated:
   ```powershell
   .venv\Scripts\python -m pip list --outdated
   ```
2. Edit the version in the requirements file (Dependabot also proposes these).
3. `.venv\Scripts\python -m pip install -r requirements-dev.txt`
4. Run the checks in section 2. Upgrade related packages together (for example `numpy`, `pandas`, `scipy`,
   `scikit-learn`, `matplotlib`, and `pandas-stubs`).

## 6. Remove a package

1. Delete its line from the requirements file.
2. Run `.\Rebuild-Venv.ps1`. (`pip uninstall` removes the package but leaves its now-unused dependencies, so a rebuild
   is the clean way.)

## 7. Rebuild the `.venv`

```powershell
.\Rebuild-Venv.ps1                                   # prompts before deleting
.\Rebuild-Venv.ps1 -Confirm:$false                   # no prompt
.\Rebuild-Venv.ps1 -WhatIf                           # show what would happen
.\Rebuild-Venv.ps1 -RequirementsFile requirements.txt   # runtime packages only
```

Close Visual Studio terminals and running Python processes first. The script stops processes that run from the
`.venv`, but an open editor or debugger can still lock files. If delete fails, close Visual Studio and retry.

Rebuild after: Anaconda or Python upgrades, a missing or broken `.venv`, or to prove the requirements are complete.

## 8. Update the base Python (Anaconda)

See the "Check and update the interpreter" section of the cheat sheet. The rule is: **after any change to the base
Python, run `.\Rebuild-Venv.ps1`**. Changing the minor version (3.12 to 3.13) also requires updating `RequiredVersion`
in the script, the `.pyproj` files, `pyproject.toml`, CI (`python-ci.yml` and `copilot-setup-steps.yml`) and the
instructions that say "Python 3.12".

## 9. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| VS says `.venv (Python 3.12 (64-bit))` is missing or incorrectly configured | `.venv` deleted, moved, or base Python changed | `.\Rebuild-Venv.ps1`, then reopen the solution |
| `ModuleNotFoundError` for a package listed in requirements | Wrong interpreter in use (Anaconda or user site, not `.venv`) | Use `.venv\Scripts\python`; check the interpreter selected in VS |
| `ModuleNotFoundError` for a package not in requirements | Someone relied on an ad hoc install | Add it to the requirements file |
| "Could not delete .venv" during rebuild | Files locked by VS, a terminal, mypy/pyright daemon | Close them, retry |
| pip install fails on one package | Network, proxy, or corrupt cache | Rerun (script retries without cache); check proxy/index settings |
| `pip check` reports conflicts | Versions in the requirements files are incompatible | Adjust the pins |
| `.venv` works on one machine but not on a copy | `.venv` was copied (absolute paths inside) | Never copy; rebuild |
| Behavior differs from a colleague's machine | Floating transitive dependency versions | Compare `pip freeze` output; consider a lock file |
| Commit or push says `.venv\Scripts\...exe` not found | `.venv` missing or broken | `.\Rebuild-Venv.ps1`; never `--no-verify` |
| Commit rejected and files show as modified again | ruff rewrote them (`--fix` or format) | Stage the changes and commit again |
| Commits and pushes do not trigger any checks | Hooks not installed in this clone | `.venv\Scripts\pre-commit install` |

## 10. Backups and sync

Exclude `.venv\` (about 540 MB, about 24,500 files) from backups and file sync. It is regenerated by
`.\Rebuild-Venv.ps1`. Keep backups of `requirements.txt`, `requirements-dev.txt` and `Rebuild-Venv.ps1`
(they are in git).

## 11. Secrets

Never put secrets in requirements, scripts or code. See `README - how to relocate secrets to Azure KeyVault.txt`.

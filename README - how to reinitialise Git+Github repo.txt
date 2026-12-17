HOW TO REINITIALISE THE GIT AND GITHUB REPOSITORIES (LAST RESORT)

Originally written April 2024. Revised December 2026 for Visual Studio 2026 and the pre-commit / CI setup.

When a solution is added to source control for the first time, Visual Studio creates a local Git repository and a twin on GitHub. The Git dropdown on the menu bar is where you administer both. The two are meant to be kept in sync: each commit followed by a push saves the changes locally and on GitHub.

The hidden .git folder grows over time, because Git keeps the history of every file it has ever stored. Large binaries and generated files make it grow fastest. A big .git slows down opening, zipping and backing up the solution.

WARNING: REINITIALISING DESTROYS ALL HISTORY AND ALL GITHUB-SIDE SETTINGS. Use it only when the repositories are irreversibly out of sync or corrupted, or when you must replace them from scratch from a saved zip of the solution. It is NOT the normal cure for a big .git folder. Try the lighter options first:

  - git count-objects -vH                    (how big is it, really?)
  - git gc --aggressive --prune=now          (repacks and often shrinks .git a lot)
  - Find large files that were committed by mistake and remove them from history, then run git gc. The pre-commit hook check-added-large-files (limit 1000 KB) now stops new ones getting in.

WHAT YOU LOSE WHEN YOU DELETE THE GITHUB REPOSITORY

  - All commit history, branches, pull requests and issues.
  - Actions history and Actions secrets/variables.
  - Branch protection rules, secret scanning / push protection settings, Dependabot settings in the GitHub UI, and any Copilot settings or memory for the repository.
  - The local pre-commit and pre-push hooks. They live in .git\hooks, so deleting .git deletes them.

The files inside the solution folder that carry the setup (.github\, .editorconfig, .pre-commit-config.yaml, requirements*.txt, pyproject.toml) are NOT deleted by the steps below, but .gitignore and .gitattributes ARE.

BEFORE YOU START

  A. Make a zip backup of the whole solution folder (excluding .venv).
  B. Copy .gitignore and .gitattributes somewhere safe. The repo's .gitignore must keep ignoring .venv/ and .env. If you do not restore it, the fresh repository will not ignore them.
  C. Write down the GitHub-side settings you will need to recreate (secrets, branch protection, push protection).

THE STEPS

Step 1:  In Visual Studio, Git > Manage Remotes > Remotes, and delete the URLs linking the solution to GitHub.
Step 2:  In Visual Studio, Git > Settings > Source Control > Plug-in Selection, and change the selection from Git to None.
Step 3:  Exit Visual Studio. In File Explorer, go to the solution folder and delete the .git folder and the files .gitattributes and .gitignore.
Step 4:  On the GitHub website, open the repository, go to Settings and scroll down to Delete this repository.
Step 5:  Back in Visual Studio, go to Tools > Options > Source Control > Plug-in Selection and change it to Git.
Step 6:  Go to Git > Create Git Repository.
Step 7:  The Create wizard pops up. Create your fresh pair of repositories.
Step 8:  Restore your saved .gitignore (and .gitattributes) over the ones the wizard generated, so .venv/ and .env stay ignored.
Step 9:  Reinstall the hooks, from the solution root, BEFORE the first commit:
             .venv\Scripts\pre-commit install
         (If .venv is missing, run .\Rebuild-Venv.ps1 first.) This installs the commit, commit-message and push hooks.
Step 10: Populate the new repositories. Go to Git > Commit or Stash > Commit All and Push.
Step 11: On GitHub, confirm the "Python CI" workflow runs and passes, then recreate the settings you wrote down in step C: Actions secrets, push protection (Settings > Code security > Secret scanning), and a branch protection rule on master that requires "Python CI".

Normal commit and push practice is in "README - Python developer workflow.md", section 3.


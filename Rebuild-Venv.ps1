<#
.SYNOPSIS
    Deletes and recreates the solution's .venv from requirements-dev.txt.

.DESCRIPTION
    The .venv is disposable. It is rebuilt from the pinned requirements files, which are the
    source of truth. Run this after the .venv is deleted, or when Visual Studio reports that
    the environment ".venv (Python 3.12 (64-bit))" is incorrectly configured or missing.

    Close any running Python processes first. Afterwards, if Visual Studio still shows the
    environment as missing, reopen the solution or right-click Python Environments in
    Solution Explorer and choose the .venv.

.PARAMETER PythonPath
    Full path to the base python.exe to build the venv from. If omitted, the script tries the
    py launcher, then python on PATH, and uses the first one that matches -RequiredVersion.

.PARAMETER RequiredVersion
    Major.minor version of Python the venv must use. Defaults to 3.12.

.PARAMETER RequirementsFile
    Requirements file to install, relative to this script. Defaults to requirements-dev.txt.

.EXAMPLE
    .\Rebuild-Venv.ps1

.EXAMPLE
    .\Rebuild-Venv.ps1 -PythonPath C:\ProgramData\Anaconda3\python.exe -Confirm:$false
#>
[CmdletBinding(SupportsShouldProcess, ConfirmImpact = 'High')]
param(
    [string]$PythonPath,
    [string]$RequiredVersion = '3.12',
    [string]$RequirementsFile = 'requirements-dev.txt'
)

$ErrorActionPreference = 'Stop'

$rootDirPath = $PSScriptRoot
$venvDirPath = Join-Path $rootDirPath '.venv'
$requirementsPath = Join-Path $rootDirPath $RequirementsFile

if (-not (Get-ChildItem -Path $rootDirPath -Filter '*.sln*' -File)) {
    throw "No .sln or .slnx found in '$rootDirPath'. Run this script from the solution root."
}
if (-not (Test-Path -LiteralPath $requirementsPath)) {
    throw "Requirements file not found: $requirementsPath"
}

function Get-PythonVersion([string]$exePath) {
    try {
        $versionText = (& $exePath --version 2>&1 | Out-String)
        if ($versionText -match 'Python (\d+\.\d+)') { return $Matches[1] }
    }
    catch { }
    return $null
}

function Find-BasePython {
    $candidates = [System.Collections.Generic.List[string]]::new()

    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        # The launcher writes to stderr when no Python is installed; that must not be fatal.
        $ErrorActionPreference = 'Continue'
        $fromLauncher = & py "-$RequiredVersion" -c 'import sys; print(sys.executable)' 2>$null
        $launcherSucceeded = $LASTEXITCODE -eq 0
        $ErrorActionPreference = 'Stop'
        if ($launcherSucceeded -and $fromLauncher) { $candidates.Add(([string]$fromLauncher).Trim()) }
    }

    foreach ($command in Get-Command python -All -ErrorAction SilentlyContinue) {
        # The Windows Store stub lives under WindowsApps and does not run real Python.
        if ($command.Source -notlike '*\WindowsApps\*') { $candidates.Add($command.Source) }
    }

    # Common install locations for machines where Python is not on PATH.
    $versionDigits = $RequiredVersion.Replace('.', '')
    $wellKnownPaths = @(
        (Join-Path $env:ProgramData 'Anaconda3\python.exe'),
        (Join-Path $env:ProgramData 'miniconda3\python.exe'),
        (Join-Path $env:USERPROFILE 'anaconda3\python.exe'),
        (Join-Path $env:USERPROFILE 'miniconda3\python.exe'),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python$versionDigits\python.exe"),
        (Join-Path $env:ProgramFiles "Python$versionDigits\python.exe")
    )
    foreach ($path in $wellKnownPaths) {
        if (Test-Path -LiteralPath $path) { $candidates.Add($path) }
    }

    foreach ($candidate in $candidates) {
        if ((Get-PythonVersion $candidate) -eq $RequiredVersion) { return $candidate }
    }
    return $null
}

if ($PythonPath) {
    if (-not (Test-Path -LiteralPath $PythonPath)) { throw "PythonPath not found: $PythonPath" }
    $basePython = $PythonPath
}
else {
    $basePython = Find-BasePython
    if (-not $basePython) {
        throw "No Python $RequiredVersion found. Install it, or pass -PythonPath <full path to python.exe>."
    }
}

$actualVersion = Get-PythonVersion $basePython
if ($actualVersion -ne $RequiredVersion) {
    throw "'$basePython' is Python $actualVersion but $RequiredVersion is required."
}

Write-Host "Solution root : $rootDirPath"
Write-Host "Base Python  : $basePython (Python $actualVersion)"
Write-Host "Requirements : $requirementsPath"
Write-Host "Virtual env  : $venvDirPath"

if (Test-Path -LiteralPath $venvDirPath) {
    if (-not $PSCmdlet.ShouldProcess($venvDirPath, 'Delete the existing .venv and recreate it')) { return }

    Write-Host 'Deleting the existing .venv ...'
    Remove-Item -LiteralPath $venvDirPath -Recurse -Force
}
elseif (-not $PSCmdlet.ShouldProcess($venvDirPath, 'Create .venv')) {
    return
}

Write-Host 'Creating the virtual environment ...'
& $basePython -m venv $venvDirPath
if ($LASTEXITCODE -ne 0) { throw 'python -m venv failed.' }

$venvPython = Join-Path $venvDirPath 'Scripts\python.exe'

Write-Host "Installing $RequirementsFile ..."
& $venvPython -m pip install --disable-pip-version-check -r $requirementsPath
if ($LASTEXITCODE -ne 0) { throw 'pip install failed.' }

Write-Host 'Checking installed packages are consistent ...'
& $venvPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'pip check reported broken dependencies.' }

Write-Host ''
Write-Host "Done. $(& $venvPython --version) is ready at $venvDirPath" -ForegroundColor Green
Write-Host 'If Visual Studio still reports the environment as missing, reopen the solution.'

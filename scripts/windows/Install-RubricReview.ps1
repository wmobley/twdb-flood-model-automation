<#
.SYNOPSIS
Installs the rubric review notebook machine-wide on a DYNAMO VM so every user can run it from their own RDP session.
.DESCRIPTION
Run as Administrator. Everything goes under -Root (default C:\ProgramData\twdb-review):

  miniforge3\   Miniforge (AllUsers, no PATH or Python registration), the pinned artifact from
                configs/windows/modeling-workstation.json, downloaded and SHA256-checked by Install-ModelingWorkstation.ps1.
  repo\         Clone of the repository at -Ref, installed into the environment with pip -e.
  env\          Conda environment from repo\environment.yml.
  Start-RubricReview.cmd and a "TWDB Rubric Review" shortcut on the Public Desktop, with its own icon. A hidden step
                at every sign-in (HKLM Run value TWDBRubricReviewIcon) moves the shortcut to the top-right corner.

Users get read and execute on -Root, nothing more. The launcher copies the notebook into
%USERPROFILE%\twdb-review\ and starts JupyterLab there, so each user's runs and outputs stay in their own profile.
It also creates %USERPROFILE%\twdb-review\models\, the inbox the notebook takes the submission zip from. When the
installed notebook changes, the user's copy is renamed to rubric-fppg-deliverables-review.previous.ipynb.
Re-running updates the repository to -Ref and the environment to the current environment.yml; an existing Miniforge
is kept. Per-user Miniforge installs elsewhere on the machine are not touched.
.EXAMPLE
.\Install-RubricReview.ps1
.EXAMPLE
.\Install-RubricReview.ps1 -Ref main -Bundle C:\Temp\twdb.bundle   # take -Ref from a git bundle (before it is pushed)
#>
#requires -Version 5.1
[CmdletBinding()]
param(
    [string]$Root = (Join-Path $env:ProgramData 'twdb-review'),
    [string]$RepoUrl = 'https://github.com/wmobley/twdb-flood-model-automation.git',
    [string]$Ref = 'main',
    [string]$Bundle = '',        # optional git bundle that contains -Ref
    [string]$WorkstationScript = '',   # default: Install-ModelingWorkstation.ps1 next to this script
    [string]$ManifestPath = ''         # default: ../../configs/windows/modeling-workstation.json from this script
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
# $PSScriptRoot can be empty in parameter defaults under Windows PowerShell 5.1 (seen when launched from a
# Win32_Process-created process), so the script's folder is resolved here instead.
$here = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Definition }
if (-not $WorkstationScript) { $WorkstationScript = Join-Path $here 'Install-ModelingWorkstation.ps1' }
if (-not $ManifestPath) { $ManifestPath = Join-Path $here '..\..\configs\windows\modeling-workstation.json' }

function Write-Step([string]$Message) { Write-Host ("[{0:HH:mm:ss}] {1}" -f (Get-Date), $Message) }

function Invoke-Native {
    param([string]$FilePath, [string[]]$Arguments)
    Write-Step ("> {0} {1}" -f (Split-Path -Leaf $FilePath), ($Arguments -join ' '))
    # Native tools (conda, git) write warnings and progress to stderr. Under 'Stop', Windows PowerShell 5.1 turns
    # each stderr line into a terminating error, so judge them by exit code only.
    $ErrorActionPreference = 'Continue'
    & $FilePath @Arguments 2>&1 | ForEach-Object { Write-Host "    $_" }
    if ($LASTEXITCODE -ne 0) { throw "$(Split-Path -Leaf $FilePath) exited $LASTEXITCODE" }
}

function Assert-Administrator {
    $principal = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
    if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'Run Install-RubricReview.ps1 from an elevated PowerShell (Administrator).'
    }
}

function Install-Miniforge([string]$Directory) {
    if (Test-Path -LiteralPath (Join-Path $Directory 'python.exe')) { Write-Step "Miniforge already at $Directory; kept"; return }
    if (Test-Path -LiteralPath $Directory) { throw "$Directory exists but has no python.exe; remove it or choose another -Root." }
    $manifest = $ManifestPath; $cache = Join-Path $Root 'cache'   # read before dot-sourcing: it declares the same names
    . $WorkstationScript -ManifestPath $manifest   # reuse the reviewed catalog reader and verified download; passing
                                                   # -ManifestPath keeps its $PSScriptRoot default from being evaluated
    $package = (Read-WorkstationManifest $manifest).packages | Where-Object product -EQ 'Miniforge' | Select-Object -First 1
    if (-not $package) { throw 'No Miniforge entry in the workstation catalog.' }
    $artifact = Get-PackageArtifact $package $cache
    Write-Step "Installing Miniforge $($package.version) for all users (SHA256 $($artifact.sha256), signature $($artifact.signature))"
    $process = Start-Process -FilePath $artifact.path -Wait -PassThru -ArgumentList @(
        '/InstallationType=AllUsers', '/AddToPath=0', '/RegisterPython=0', '/S', "/D=$Directory")
    if ($process.ExitCode -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $Directory 'Scripts\conda.exe'))) {
        throw "Miniforge installer exited $($process.ExitCode)"
    }
}

function Get-Git([string]$Conda) {
    $git = Get-Command git -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($git) { return $git.Source }
    $baseGit = Join-Path (Split-Path -Parent (Split-Path -Parent $Conda)) 'Library\bin\git.exe'
    if (-not (Test-Path -LiteralPath $baseGit)) { Invoke-Native $Conda @('install', '-y', '-n', 'base', '-c', 'conda-forge', 'git') }
    return $baseGit
}

function Update-Repository([string]$Git, [string]$Directory) {
    if (-not (Test-Path -LiteralPath (Join-Path $Directory '.git'))) { Invoke-Native $Git @('clone', '--quiet', $RepoUrl, $Directory) }
    Invoke-Native $Git @('-C', $Directory, 'fetch', '--quiet', 'origin')
    if ($Bundle) {
        Invoke-Native $Git @('-C', $Directory, 'fetch', '--quiet', $Bundle, "+refs/heads/${Ref}:refs/remotes/bundle/$Ref")
        $target = "bundle/$Ref"
    } else {
        $target = "origin/$Ref"
    }
    Invoke-Native $Git @('-C', $Directory, 'checkout', '--quiet', '--force', '-B', $Ref, $target)
    return (& $Git -C $Directory rev-parse --short HEAD).Trim()
}

function Update-Environment([string]$Conda, [string]$Directory, [string]$Repo) {
    $spec = Join-Path $Repo 'environment.yml'
    if (Test-Path -LiteralPath (Join-Path $Directory 'python.exe')) {
        Invoke-Native $Conda @('env', 'update', '--quiet', '-p', $Directory, '-f', $spec, '--prune')
    } else {
        Invoke-Native $Conda @('env', 'create', '--quiet', '-p', $Directory, '-f', $spec)
    }
    Invoke-Native (Join-Path $Directory 'python.exe') @('-m', 'pip', 'install', '--quiet', '--no-deps', '--no-build-isolation', '-e', $Repo)
    # The notebook's metadata names this kernel; registering it inside the environment makes it resolve for every user.
    $kernel = (Get-Content -LiteralPath (Join-Path $Repo 'notebooks\rubric-fppg-deliverables-review.ipynb') -Raw |
        ConvertFrom-Json).metadata.kernelspec
    Invoke-Native (Join-Path $Directory 'python.exe') @('-m', 'ipykernel', 'install', '--sys-prefix', '--name', $kernel.name,
        '--display-name', $kernel.display_name)
}

function Write-Launcher([string]$Environment, [string]$Repo) {
    $launcher = Join-Path $Root 'Start-RubricReview.cmd'
    @"
@echo off
rem Opens the rubric review notebook in JupyterLab from your own folder, %USERPROFILE%\twdb-review.
set "TWDB_REPO=$Repo"
set "WORK=%USERPROFILE%\twdb-review"
set "TWDB_OUTPUT_ROOT=%WORK%\run-outputs"
rem Drop the submission zip here; the notebook uses the single zip it finds when LOCAL_MODELS_ZIP is None.
set "TWDB_MODELS_INBOX=%WORK%\models"
if not exist "%TWDB_MODELS_INBOX%" mkdir "%TWDB_MODELS_INBOX%"
rem When the installed notebook changes, the user's copy is kept as .previous.ipynb and the new one takes its place.
set "NB=rubric-fppg-deliverables-review"
set "SHIPPED=$Repo\notebooks\%NB%.ipynb"
fc /b "%SHIPPED%" "%WORK%\.%NB%.shipped.ipynb" >nul 2>&1
if errorlevel 1 (
    if exist "%WORK%\%NB%.ipynb" move /y "%WORK%\%NB%.ipynb" "%WORK%\%NB%.previous.ipynb" >nul
    copy /y "%SHIPPED%" "%WORK%\%NB%.ipynb" >nul
    copy /y "%SHIPPED%" "%WORK%\.%NB%.shipped.ipynb" >nul
)
if not exist "%WORK%\%NB%.ipynb" copy /y "%SHIPPED%" "%WORK%\%NB%.ipynb" >nul
cd /d "%WORK%"
"$Environment\Scripts\jupyter-lab.exe" --notebook-dir="%USERPROFILE%\twdb-review" rubric-fppg-deliverables-review.ipynb
"@ | Set-Content -LiteralPath $launcher -Encoding ASCII
    $shell = New-Object -ComObject WScript.Shell
    $link = $shell.CreateShortcut((Join-Path $env:PUBLIC 'Desktop\TWDB Rubric Review.lnk'))
    $link.TargetPath = $launcher
    $link.WorkingDirectory = $Root
    $link.Description = 'Run the FPPG checklist review notebook (opens JupyterLab in your own twdb-review folder)'
    $link.IconLocation = (Join-Path $Repo 'scripts\windows\rubric-review.ico') + ',0'
    $link.Save()
    return $launcher
}

function Register-IconPosition([string]$Repo) {
    # Each user's desktop keeps its own icon positions, so the shortcut is placed from inside every user's session:
    # a hidden run at each sign-in moves it to the top-right corner (logged to %LOCALAPPDATA%\twdb-review).
    # To stop it: Remove-ItemProperty HKLM:\Software\Microsoft\Windows\CurrentVersion\Run -Name TWDBRubricReviewIcon
    $script = Join-Path $Repo 'scripts\windows\Set-RubricReviewIconPosition.ps1'
    Set-ItemProperty -LiteralPath 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Run' -Name 'TWDBRubricReviewIcon' -Value (
        'powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $script + '"')
    Write-Step 'Registered the sign-in step that places the desktop shortcut top right'
}

function Set-ReadOnlyForUsers([string]$Directory) {
    # Administrators and SYSTEM keep full control; users can read and run, not change the shared install.
    # The explicit, inheritable ACL goes on the root only; everything below is reset to inherit it. (Applying the
    # (OI)(CI) grant recursively with /T strips files to an empty DACL, which locks out everyone.)
    Invoke-Native 'icacls.exe' @($Directory, '/inheritance:r', '/grant:r', '*S-1-5-32-544:(OI)(CI)F', '*S-1-5-18:(OI)(CI)F',
        '*S-1-5-32-545:(OI)(CI)RX', '/Q')
    Invoke-Native 'icacls.exe' @((Join-Path $Directory '*'), '/reset', '/T', '/C', '/Q')
}

if ($MyInvocation.InvocationName -ne '.') {
    try {
        Assert-Administrator
        [void](New-Item -ItemType Directory -Path $Root -Force)
        $miniforge = Join-Path $Root 'miniforge3'; $repo = Join-Path $Root 'repo'; $envDir = Join-Path $Root 'env'
        Install-Miniforge $miniforge
        $conda = Join-Path $miniforge 'Scripts\conda.exe'
        $commit = Update-Repository (Get-Git $conda) $repo
        Write-Step "Repository at $commit"
        Update-Environment $conda $envDir $repo
        $launcher = Write-Launcher $envDir $repo
        Register-IconPosition $repo
        Set-ReadOnlyForUsers $Root
        $python = Join-Path $envDir 'python.exe'
        $ErrorActionPreference = 'Continue'   # Python import warnings on stderr must not end the install here
        $versions = ((& $python -c "import sys, load_balancer, rubric_review, jupyterlab, geopandas; print(sys.version.split()[0], jupyterlab.__version__, geopandas.__version__)" 2>$null) -join ' ').Trim()
        if ($LASTEXITCODE -ne 0 -or -not $versions) { throw "The environment does not import the review packages (exit $LASTEXITCODE)" }
        $ErrorActionPreference = 'Stop'
        $stamp = [ordered]@{installedAt = [DateTime]::UtcNow.ToString('o'); commit = $commit; ref = $Ref; root = $Root
            python = $python; launcher = $launcher; versions = $versions}
        $stamp | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Root 'install.json') -Encoding UTF8
        Write-Step "Done: $($stamp | ConvertTo-Json -Compress)"
        exit 0
    } catch {
        Write-Error $_ -ErrorAction Continue
        exit 2
    }
}

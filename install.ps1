#
# AI Issue Writer - Installer for Windows PowerShell
#
# Usage:
#   .\install.ps1 C:\path\to\your\repo
#   .\install.ps1
#

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

$Files = @(
  ".github/workflows/ai-issue.yml",
  ".github/ai-issue/ai_issue_writer.py",
  ".github/ai-issue/requirements.txt",
  ".ai-issue-config.yml"
)

$script:Copied = 0
$script:Skipped = 0

function Print-Header {
  Write-Host "============================================================"
  Write-Host "  AI Issue Writer - Installer (Windows PowerShell)"
  Write-Host "============================================================"
  Write-Host ""
}

function Get-Target {
  param([string]$Path)

  if ($Path) {
    $script:Target = $Path
  } else {
    Write-Host "No target directory specified."
    $script:Target = Read-Host "Enter the path to your repository (or press Enter for current directory)"
    if (-not $script:Target) {
      $script:Target = "."
    }
  }

  $script:Target = (Resolve-Path $script:Target).Path

  if (-not (Test-Path $script:Target -PathType Container)) {
    Write-Host "Error: Directory does not exist: $script:Target"
    exit 1
  }
}

function Check-Git {
  if (-not (Test-Path "$script:Target/.git" -PathType Container)) {
    Write-Host "Warning: No .git directory found in $script:Target"
    Write-Host "This does not appear to be a git repository."
    $confirm = Read-Host "Continue anyway? (y/N)"
    if ($confirm -ne "y" -and $confirm -ne "yes") {
      Write-Host "Installation cancelled."
      exit 0
    }
  }
}

function Copy-File {
  param([string]$RelPath)

  $src = Join-Path $ScriptDir $RelPath
  $dst = Join-Path $script:Target $RelPath

  if (-not (Test-Path $src -PathType Leaf)) {
    Write-Host "  [WARN] Source not found: $RelPath"
    return
  }

  if (Test-Path $dst -PathType Leaf) {
    Write-Host "  [SKIP] $RelPath (already exists)"
    $script:Skipped++
    return
  }

  $dstDir = Split-Path $dst -Parent
  if (-not (Test-Path $dstDir -PathType Container)) {
    New-Item -ItemType Directory -Path $dstDir -Force | Out-Null
  }

  Copy-Item $src $dst
  Write-Host "  [COPY] $RelPath"
  $script:Copied++
}

function Print-Next-Steps {
  Write-Host ""
  Write-Host "------------------------------------------------------------"
  Write-Host "  Copied: $script:Copied  |  Skipped: $script:Skipped"
  Write-Host "------------------------------------------------------------"
  Write-Host ""

  if ($script:Copied -gt 0) {
    Write-Host "Next steps:"
    Write-Host ""
    Write-Host "  1. Commit and push the new files to your repository:"
    Write-Host "     cd $script:Target"
    Write-Host "     git add .github/ .ai-issue-config.yml"
    Write-Host "     git commit -m `"chore: add AI issue writer workflow`""
    Write-Host "     git push"
    Write-Host ""
    Write-Host "  2. Add the LLM_API_KEY secret to your repository:"
    Write-Host "     Go to: Settings > Secrets and variables > Actions > Repository secrets"
    Write-Host "     Add a new secret named: LLM_API_KEY"
    Write-Host ""
    Write-Host "  3. Edit .ai-issue-config.yml with your project context:"
    Write-Host "     - Set your LLM api_url and model"
    Write-Host "     - Set your GitHub project_id"
    Write-Host "     - Fill in the project_context section"
    Write-Host "     - Adjust the fields list to match your project"
    Write-Host ""
    Write-Host "  4. Ensure your GitHub Project has matching custom fields:"
    Write-Host "     - Epic (Single Select)"
    Write-Host "     - Category (Single Select)"
    Write-Host "     - Priority (Single Select)"
    Write-Host "     - Target Release (Text)"
    Write-Host "     - Status (Single Select - built-in)"
    Write-Host ""
    Write-Host "  5. Test it:"
    Write-Host "     Create an issue and add the 'ai-process' label."
    Write-Host ""
  } else {
    Write-Host "All files already exist. No changes made."
    Write-Host "To reinstall, delete the existing files first."
  }

  Write-Host "============================================================"
}

function Main {
  param([string]$TargetPath)

  Print-Header
  Get-Target $TargetPath
  Write-Host "Target repository: $script:Target"
  Write-Host ""
  Check-Git
  Write-Host ""
  Write-Host "Files to install:"
  Write-Host ""

  foreach ($f in $Files) {
    Copy-File $f
  }

  Print-Next-Steps
}

Main $args[0]

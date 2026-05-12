#!/usr/bin/env bash
#
# AI Issue Writer - Installer for Linux, macOS, and WSL
#
# Usage:
#   bash install.sh /path/to/your/repo
#   bash install.sh
#

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

FILES=(
  ".github/workflows/ai-issue.yml"
  ".github/ai-issue/ai_issue_writer.py"
  ".github/ai-issue/requirements.txt"
  ".ai-issue-config.yml"
)

COPIED=0
SKIPPED=0

print_header() {
  echo "============================================================"
  echo "  AI Issue Writer - Installer (Linux/macOS/WSL)"
  echo "============================================================"
  echo ""
}

get_target() {
  if [ -n "$1" ]; then
    TARGET="$1"
  else
    echo "No target directory specified."
    echo "Enter the path to your repository (or press Enter for current directory):"
    read -r TARGET
    TARGET="${TARGET:-.}"
  fi

  TARGET="$(cd "$TARGET" 2>/dev/null && pwd)" || {
    echo "Error: Directory does not exist: $TARGET"
    exit 1
  }

  if [ ! -d "$TARGET" ]; then
    echo "Error: Path is not a directory: $TARGET"
    exit 1
  fi
}

check_git() {
  if [ ! -d "$TARGET/.git" ]; then
    echo "Warning: No .git directory found in $TARGET"
    echo "This does not appear to be a git repository."
    echo "Continue anyway? (y/N)"
    read -r CONFIRM
    if [ "${CONFIRM,,}" != "y" ] && [ "${CONFIRM,,}" != "yes" ]; then
      echo "Installation cancelled."
      exit 0
    fi
  fi
}

copy_file() {
  local rel_path="$1"
  local src="$SCRIPT_DIR/$rel_path"
  local dst="$TARGET/$rel_path"

  if [ ! -f "$src" ]; then
    echo "  [WARN] Source not found: $rel_path"
    return
  fi

  if [ -f "$dst" ]; then
    echo "  [SKIP] $rel_path (already exists)"
    SKIPPED=$((SKIPPED + 1))
    return
  fi

  mkdir -p "$(dirname "$dst")"
  cp "$src" "$dst"
  echo "  [COPY] $rel_path"
  COPIED=$((COPIED + 1))
}

print_next_steps() {
  echo ""
  echo "------------------------------------------------------------"
  echo "  Copied: $COPIED  |  Skipped: $SKIPPED"
  echo "------------------------------------------------------------"
  echo ""

  if [ "$COPIED" -gt 0 ]; then
    echo "Next steps:"
    echo ""
    echo "  1. Commit and push the new files to your repository:"
    echo "     cd $TARGET"
    echo "     git add .github/ .ai-issue-config.yml"
    echo "     git commit -m \"chore: add AI issue writer workflow\""
    echo "     git push"
    echo ""
    echo "  2. Add the LLM_API_KEY secret to your repository:"
    echo "     Go to: Settings > Secrets and variables > Actions > Repository secrets"
    echo "     Add a new secret named: LLM_API_KEY"
    echo ""
    echo "  3. Edit .ai-issue-config.yml with your project context:"
    echo "     - Set your LLM api_url and model"
    echo "     - Set your GitHub project_id"
    echo "     - Fill in the project_context section"
    echo "     - Adjust the fields list to match your project"
    echo ""
    echo "  4. Ensure your GitHub Project has matching custom fields:"
    echo "     - Epic (Single Select)"
    echo "     - Category (Single Select)"
    echo "     - Priority (Single Select)"
    echo "     - Target Release (Text)"
    echo "     - Status (Single Select - built-in)"
    echo ""
    echo "  5. Test it:"
    echo "     Create an issue and add the 'ai-process' label."
    echo ""
  else
    echo "All files already exist. No changes made."
    echo "To reinstall, delete the existing files first."
  fi

  echo "============================================================"
}

main() {
  print_header
  get_target "$1"
  echo "Target repository: $TARGET"
  echo ""
  check_git
  echo ""
  echo "Files to install:"
  echo ""

  for f in "${FILES[@]}"; do
    copy_file "$f"
  done

  print_next_steps
}

main "$@"

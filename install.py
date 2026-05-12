#!/usr/bin/env python3
"""
AI Issue Writer - Cross-platform Installer

Usage:
    python install.py /path/to/your/repo
    python install.py
"""

import os
import shutil
import sys
from pathlib import Path


SCRIPT_DIR = Path(__file__).parent.resolve()

FILES = [
    ".github/workflows/ai-issue.yml",
    ".github/ai-issue/ai_issue_writer.py",
    ".github/ai-issue/requirements.txt",
    ".ai-issue-config.yml",
]

copied = 0
skipped = 0


def print_header():
    print("=" * 60)
    print("  AI Issue Writer - Installer (Cross-platform)")
    print("=" * 60)
    print()


def get_target(path_arg):
    if path_arg:
        target = Path(path_arg).resolve()
    else:
        print("No target directory specified.")
        target_input = input("Enter the path to your repository (or press Enter for current directory): ").strip()
        target = Path(target_input).resolve() if target_input else Path.cwd()

    if not target.exists():
        print(f"Error: Directory does not exist: {target}")
        sys.exit(1)

    if not target.is_dir():
        print(f"Error: Path is not a directory: {target}")
        sys.exit(1)

    return target


def check_git(target):
    if not (target / ".git").is_dir():
        print(f"Warning: No .git directory found in {target}")
        print("This does not appear to be a git repository.")
        confirm = input("Continue anyway? (y/N): ").strip().lower()
        if confirm not in ("y", "yes"):
            print("Installation cancelled.")
            sys.exit(0)


def copy_file(rel_path, target):
    global copied, skipped
    src = SCRIPT_DIR / rel_path
    dst = target / rel_path

    if not src.is_file():
        print(f"  [WARN] Source not found: {rel_path}")
        return

    if dst.is_file():
        print(f"  [SKIP] {rel_path} (already exists)")
        skipped += 1
        return

    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    print(f"  [COPY] {rel_path}")
    copied += 1


def print_next_steps(target):
    print()
    print("-" * 60)
    print(f"  Copied: {copied}  |  Skipped: {skipped}")
    print("-" * 60)
    print()

    if copied > 0:
        print("Next steps:")
        print()
        print("  1. Commit and push the new files to your repository:")
        print(f"     cd {target}")
        print("     git add .github/ .ai-issue-config.yml")
        print('     git commit -m "chore: add AI issue writer workflow"')
        print("     git push")
        print()
        print("  2. Add the LLM_API_KEY secret to your repository:")
        print("     Go to: Settings > Secrets and variables > Actions > Repository secrets")
        print("     Add a new secret named: LLM_API_KEY")
        print()
        print("  3. Edit .ai-issue-config.yml with your project context:")
        print("     - Set your LLM api_url and model")
        print("     - Set your GitHub project_id")
        print("     - Fill in the project_context section")
        print("     - Adjust the fields list to match your project")
        print()
        print("  4. Ensure your GitHub Project has matching custom fields:")
        print("     - Epic (Single Select)")
        print("     - Category (Single Select)")
        print("     - Priority (Single Select)")
        print("     - Target Release (Text)")
        print("     - Status (Single Select - built-in)")
        print()
        print("  5. Test it:")
        print("     Create an issue and add the 'ai-process' label.")
        print()
    else:
        print("All files already exist. No changes made.")
        print("To reinstall, delete the existing files first.")

    print("=" * 60)


def main():
    path_arg = sys.argv[1] if len(sys.argv) > 1 else None

    print_header()
    target = get_target(path_arg)
    print(f"Target repository: {target}")
    print()
    check_git(target)
    print()
    print("Files to install:")
    print()

    for f in FILES:
        copy_file(f, target)

    print_next_steps(target)


if __name__ == "__main__":
    main()

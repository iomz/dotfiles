set default-list
set shell := ["sh", "-cu"]

# Usage: just tool add yq mise [version] --groups stem|--hosts oxalis
#        just tool add mtr brew|cask|apt|linux-brew [package]
# Add a tool entry, or an OS package to an existing entry, then chezmoi apply.
[positional-arguments]
add *args:
    python3 -I scripts/tools.py add "$@"

# Update pinned mise versions, then chezmoi apply; --include-latest pins "latest".
[positional-arguments]
bump *args:
    python3 -I scripts/tools.py bump "$@"
    git --no-pager diff --stat -- .chezmoidata/tools.toml

# Move a tool between mise and Homebrew on macOS, verifying before removal.
[positional-arguments]
move *args:
    python3 -I scripts/tools.py move "$@"

# Re-sort the inventory into its derived sections after hand edits.
fmt:
    python3 -I scripts/tools.py normalize

# Validate the inventory and preview what chezmoi would change.
check:
    python3 -m unittest tests.test_tool_inventory
    chezmoi diff --no-pager

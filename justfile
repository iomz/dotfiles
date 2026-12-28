set shell := ["sh", "-cu"]

# Scan source files for likely secrets.
secretlint:
    npm run lint:secrets

# Render both helm OS variants and apply the agent sandbox into an isolated home.
test:
    python3 -m unittest discover -s tests -v

# Opt-in real Ubuntu/dash/chezmoi/APM integration; requires Docker and network.
test-integration:
    sh tests/integration/run-agent-sandbox.sh

# Point this checkout at its versioned Git hooks.
install-hooks:
    git config core.hooksPath .githooks

# Tool inventory (.chezmoidata/tools.toml).
mod tool

# Opt-in: apply to a fresh Ubuntu 26.04 container as a host profile; requires Docker.
test-linux-host host="sazanka" platform="":
    sh tests/integration/run-linux-host.sh {{host}} {{platform}}

# GitHub access for private sources goes through gh only: run gh auth login once.
[private]
gh-login:
    @gh auth status >/dev/null 2>&1 || { echo "Not logged in to GitHub: run gh auth login first" >&2; exit 1; }

# Install the APM skills and plugins listed in ~/.apm/apm.yml.
apm-install: gh-login
    #!/bin/sh
    set -eu
    # APM reads private sources such as iomz/brain-vault with this token.
    GITHUB_APM_PAT=$(gh auth token)
    export GITHUB_APM_PAT
    exec apm install -g

# Stops on local changes or another branch; never resets, stashes or forces.
# Refresh the live clone and sync all personal skill links on stem hosts.
skills-pull: gh-login
    python3 -I scripts/skills-pull.py

# Build the temporary OpenCode v2 reader locally on a Mac.
ccs-install:
    python3 -I scripts/install-ccs.py

# Check a candidate release before switching away from the local build.
ccs-check binary:
    python3 -I scripts/check-ccs-opencode.py "{{binary}}"

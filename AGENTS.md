# AGENTS.md

## Repository Purpose

This repository is a public chezmoi source for personal dotfiles.

The repository should contain reproducible configuration and public-safe helper scripts only.
It must not contain credentials, local state, history, caches, or machine-specific secrets.

## Public Dotfiles Safety

- Prefer explicit allowlists over adding whole application directories.
- Inspect files before adding them to chezmoi.
- Never publish auth files, tokens, session data, state databases, history, logs, caches, browser data, or connector credentials.
- Use encrypted templates for secrets.
- Keep generated, vendored, and system-managed content out of Git unless there is a clear reason to own it here.
- For Codex, track repo/global instruction files and personal custom skills only.
  Do not track `~/.codex/config.toml`, hooks, sessions, auth, caches, or `~/.codex/skills/.system`.
  Add plugin marketplaces and plugins to it only through the Codex CLI, from a run script; never edit the file directly.
- Global instructions for Codex and Claude Code share one canonical tool-neutral source, `.chezmoitemplates/AGENTS.md`.
  `private_dot_codex/private_AGENTS.md.tmpl` appends Codex-only rules and `private_dot_claude/CLAUDE.md.tmpl` renders the neutral text at Claude's required user-global path.
  Put tool-specific rules in the matching template, not in the shared file.
- OpenCode also reads `~/.claude/CLAUDE.md`, so keep Claude-only rules out of it.
- For OpenClaw, manage only the marked shared policy section of `~/.openclaw/workspace/AGENTS.md`, on the hosts named in `.chezmoiignore`.
  The workspace owns the rest of that file and everything else under `~/.openclaw`; track none of it, and never edit between the markers.
- For Claude Code, track only `~/.claude/CLAUDE.md`, generated from the canonical shared source.
  `~/.claude/AGENTS.md` is not a user-global instruction location.
  Do not track `~/.claude/settings.json`, skill contents, agents, hooks, plugins, sessions, or caches; APM deploys third-party skills, agents, and hooks there.
  chezmoi's only write to `settings.json` is a run script that sets the `statusLine` keys to the managed wrapper; APM adds and removes its own marketplace and plugin entries there.
  Plugins from Git marketplaces, such as pstack, come through claude.ai's plugin sync; never install a plugin there that APM also deploys, or its hooks run twice.
  claude.ai reads pstack from the `iomz/cursor-plugins` fork, which the daily job fast-forwards from `cursor/plugins`; never commit to the fork.
  `just skills-pull` manages personal skill links in `~/.claude/skills` and `~/.agents/skills` into the `~/.local/share/agent-skills` clone of `iomz/skills`; never link to an editing checkout.
- In the `agent-sandbox` variant, Claude Cloud creates `~/.gitconfig` (commit signing), `~/.claude.json` (login and session state) and its synced skills before chezmoi runs.
  Deploy none of these and no `exact_` Claude directory there, so chezmoi does not replace or delete Cloud's copies.
- On other variants, `~/.claude.json` holds login, IDs and per-project state, so never track the file.
  Set its `mcpServers` entries only through `claude mcp`, from a run script if needed; never edit the file directly.
- Treat `~/.agents/skills` as a shared deployment surface.
  Track nothing there: Codex reads user skills only from this directory, so `just skills-pull` links personal skills here as well as in `~/.claude/skills`, and a same-named copy here blocks the links.
  Keep third-party skills, installer lock files, and package-manager output outside chezmoi.
- If APM manages shared skills, chezmoi may track an inspected public-safe manifest, but never the generated `~/.apm/apm.lock.yaml`, `~/.apm/apm_modules` or deployed copies.
  Manifest entries follow their default branch and the daily `agent-packages-update` job updates them; pin a commit only to hold a package back.

## Chezmoi Rules

- Use `chezmoi add` for new managed files when possible.
- Keep repo-only files such as `README.md`, `docs/`, `LICENSE`, and this `AGENTS.md` ignored by chezmoi so they do not apply into `$HOME`.
- Use source-path names intentionally, for example `dot_config/` for `~/.config/`.

## Working Tree Rules

- Check `git status --short` before edits.
- Treat unrelated dirty files as separate work.
  Do not stage, commit, rewrite, or revert them unless the user explicitly asks.
- For refactors, classify changes by purpose and keep commits small enough to review.
  If existing dirty changes overlap the refactor, inspect the diff and continue only when the intended ownership is clear.

## Host Names

- Write host names in lowercase, as the hosts spell them: `depot`, `sazanka`, `banshee`.
  Never capitalize their first letter, even at the start of a sentence, in a heading or table, or in a commit message or pull request.

## Git Commits

Use Conventional Commits with lowercase type and scope, an imperative subject, and no trailing period, unless repository history clearly uses another strict format.

## Testing

- Run the unit tests (`python3 -m unittest discover -s tests`, about 80 seconds) after every change.
- Run the Linux container test (`sh tests/integration/run-linux-host.sh <host-profile>`) only when a change can break a Linux apply or shell startup in a way the unit tests do not cover.
  That means run scripts and package-install logic, host profiles and groups, template conditions that decide what a Linux host gets, plugin manager or mise activation, the load order of shell startup files, and Neovim configuration.
- Skip it for documentation-only and macOS-only changes, and for self-contained changes verified another way.
  Examples: a package whose name `apt-cache policy` confirms on the target Ubuntu release, or a widget, function, alias or key binding tried in a live shell on a Linux host.
- When unsure, ask before running it.
- Run it once on a pull request's final commit, for a `stem` profile and a leaf profile, not after every commit.
- Start it in the background and keep reviewing and fixing; it gates the merge only.
- Run at most three to five containers at once on the test host.

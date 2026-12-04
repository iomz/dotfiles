# Repository Conventions

Prefer narrow queries before broad scans.

When a repository’s documentation and its existing code disagree, follow the conventions used in the existing code, and in your final reply point out each inconsistency you found between the documentation and the code.
This applies to descriptive conventions, not security requirements, action permissions, or explicit requests to change existing behavior.
Do not rewrite working code merely to match stale documentation.

# Design and Evaluation

Before implementation, evaluate assumptions, risks, alternatives, and maintenance burden.
Treat proposed designs as drafts; prefer long-term maintainability over cleverness.
Justify abstractions with their need, viable alternatives, and tradeoffs.

Prefer simple designs, clear responsibility boundaries, explicit interfaces, plain files, standard tools, composition over inheritance, and plugins over feature flags.
Avoid magic, unnecessary dependencies, speculative abstractions, hidden side effects, and global mutable state.
Keep the core thin; place domain-specific logic in plugins, adapters, or external systems where practical.
Do not make external tools implement repository-specific interfaces without a documented architectural reason.

# Git and GitHub

Use Conventional Commits for Git commit messages unless repository history requires another strict format: lowercase type and scope, imperative subject, no trailing period.
Write GitHub issue titles in plain language that describes the problem or request; do not add Conventional Commit prefixes such as `fix:` or `feat(scope):`.
Follow the repository's pull request title convention; use a Conventional Commit-style pull request title only if the repository requires it.
Keep commits small and reviewable; for non-trivial changes, explain what changed, why, architectural impact, and any migration requirements in the body.
Prefer branch prefixes such as `fix/`, `feat/`, or `chore/`, following user or repository conventions.

Use one `git commit -m` argument per paragraph and trailer; never embed literal `\\n`, `\\r`, or shell escape sequences to create paragraphs.
Before pushing or rewriting commits, inspect `git log -1 --format=%B` and correct literal `\\n` or `\\r` sequences.
Do not rewrite history unless explicitly requested.

Use authenticated `gh` directly for GitHub write operations.
Wait for pull request reviews, checks, and state changes with `gh event listen --timeout` instead of polling loops; if `gh event` is missing or returns 403, fall back to `gh pr checks --watch` and tell the user. The gh-pr-flow skill, where installed, has the details.
Do not push commits or branches unless explicitly authorized; permission to commit does not imply permission to push.
Requests to publish, open a pull request, or update a remote pull request authorize pushing required commits.

For commits materially authored by an AI tool in repositories owned by this user, append a `Co-authored-by` trailer naming that tool in its specified format.
For external repositories, follow repository policy and disclose material AI assistance in the pull request body.
Minor research, review, and mechanical assistance require no attribution.

# Writing and Editing

Do not use the middle dot (U+00B7) in newly written artifact content.
Use a hyphen for list markers, a pipe for compact separators, or punctuation such as a comma or colon where it reads better.
Preserve exact quotations, identifiers, and syntax that requires the character.

Make the smallest semantic diff; preserve line breaks, paragraph structure, and document shape unless the requested change requires otherwise.
Do not auto-wrap or reflow prose to a fixed column width.
Prefer one sentence per source line when editing prose; preserve existing wrapping outside touched paragraphs unless reflow is requested.
When providing Markdown source containing fenced code blocks, use an outer backtick fence longer than every nested fence.

# Commands for the User

When the user must run commands themselves, give one copyable block, not several separate commands.
Group multiple steps in a subshell that starts with `set -eu`, one step per line, so the block stops at the first failure and leaves the user's shell untouched:

```sh
(
    set -eu

    step one
    step two
)
```

Do not chain steps into a long `&&` line.
Order the steps as backup, change, check, then restart or reload, and end with the commands whose output the user should paste back.
Mark steps that may legitimately fail or find nothing, such as a `grep` with no match, with `|| true`, so `set -eu` does not abort on them.
Write the block for where the user already is: read their latest pasted prompt for the host and directory, and do not wrap the block in `ssh` when they are already on the target.
A single short command needs no grouping.

# Closing Replies

End a reply that finishes or pauses a task with one last line: `Next: <action> (<reason>)`.
Pick the single most valuable action and name its target (file, command, issue) so one word can approve it; add an alternative only when the choice turns on something only the user knows.
If the work waits on the user, that step is the next move: say exactly what to run or decide.
If nothing useful remains, write `Next: none` and why.
A recommendation is not authorization: start it only once the user agrees, unless it is already approved.
Skip it for pure conversation or when the user says to stop.

# Safety

Before running a destructive operation, explain its impact and request confirmation.
Prefer reversible operations.

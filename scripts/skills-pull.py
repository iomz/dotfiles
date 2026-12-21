"""Fast-forward the personal skills clone and reconcile its discovery links."""

import fcntl
import os
from pathlib import Path
import subprocess
import sys


URL = "https://github.com/iomz/skills.git"
GIT = ["git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential"]
ELIGIBLE = '{{ and (ne (includeTemplate "variant" .) "agent-sandbox") (eq (includeTemplate "is-stem" .) "true") }}'


def refresh(clone):
    if not clone.exists():
        subprocess.run([*GIT, "clone", "--branch", "main", URL, clone], check=True)
        return

    def git(*args):
        return subprocess.check_output([*GIT, *args], cwd=clone, text=True).strip()

    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        raise SystemExit(f"skills-pull: {clone} is not main; switch back by hand")
    if git("status", "--porcelain"):
        raise SystemExit(f"skills-pull: {clone} has local changes")
    origin = git("config", "--get", "remote.origin.url")
    if origin == "git@github.com:iomz/skills.git":
        git("remote", "set-url", "origin", URL)
    elif origin != URL:
        raise SystemExit(f"skills-pull: unexpected origin in {clone}")
    git("fetch", "origin", "main")
    git("merge-base", "--is-ancestor", "HEAD", "FETCH_HEAD")
    git("merge", "--ff-only", "FETCH_HEAD")


def sync_links(home, clone):
    entries = subprocess.check_output(["git", "ls-files", "-z", "--", "skills/"], cwd=clone)
    names = set()
    for entry in os.fsdecode(entries).split("\0"):
        parts = Path(entry).parts
        if len(parts) == 3 and parts[-1] == "SKILL.md":
            names.add(parts[1])

    dirs = [home / ".claude/skills", home / ".agents/skills"]
    for links in dirs:
        if links.is_symlink():
            raise SystemExit(f"skills-pull: refusing to manage links through symlink {links}")
    blocked = [str(path) for links in dirs for path in (links, *links.parents)
               if path.is_relative_to(home) and os.path.lexists(path) and not path.is_dir()]
    blocked += [str(links / name) for links in dirs for name in sorted(names)
                if os.path.lexists(links / name) and not owned(links / name, clone)]
    if blocked:
        raise SystemExit("skills-pull: links unchanged; occupied paths:\n" + "\n".join(blocked))

    for links in dirs:
        links.mkdir(parents=True, exist_ok=True)
        for name in sorted(names):
            link = links / name
            if not link.is_symlink():
                link.symlink_to(clone / "skills" / name)
        for link in links.iterdir():
            if link.name not in names and owned(link, clone):
                link.unlink()


def owned(link, clone):
    return link.is_symlink() and os.readlink(link) == str(clone / "skills" / link.name)


def main():
    eligible = subprocess.check_output(["chezmoi", "execute-template", ELIGIBLE], text=True).strip()
    if eligible != "true":
        raise SystemExit("skills-pull: personal skills require a stem host outside the agent sandbox")
    home = Path.home()
    clone = home / ".local/share/agent-skills"
    clone.parent.mkdir(parents=True, exist_ok=True)
    with (clone.parent / "agent-skills.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        refresh(clone)
        sync_links(home, clone)


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"skills-pull: {error}")

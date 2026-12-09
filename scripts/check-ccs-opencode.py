"""Check a ccs binary against two synthetic OpenCode v2 projects."""

import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile


def check(binary, home):
    root = home / "data" / "opencode"
    root.mkdir(parents=True)
    with sqlite3.connect(root / "opencode.db") as db:
        db.executescript("""
            CREATE TABLE project (id TEXT, name, worktree);
            CREATE TABLE session_v2 (id, project_id TEXT, title, directory, time_updated, time_created);
            CREATE TABLE session_message (id, session_id, type, data, time_created);
            CREATE TABLE session_part (message_id, session_id, ordinal, type, data, time_created);
        """)
        for i in (1, 2):
            project = str(home / f"project{i}")
            sid = f"ses_fixture{i}"
            db.execute("INSERT INTO project VALUES (?, ?, ?)", (i, f"project{i}", project))
            db.execute("INSERT INTO session_v2 VALUES (?, ?, ?, ?, 2, 1)", (sid, i, "fixture", project))
            db.execute("INSERT INTO session_message VALUES (?, ?, 'user', ?, 1)",
                       (f"user{i}", sid, '{"text":"fixture question"}'))
            db.execute("INSERT INTO session_message VALUES (?, ?, 'assistant', '{}', 2)",
                       (f"reply{i}", sid))
            db.execute("INSERT INTO session_part VALUES (?, ?, 0, 'text', ?, 2)",
                       (f"reply{i}", sid, '{"type":"text","text":"fixture answer"}'))
    env = dict(os.environ, HOME=str(home), OPENCODE_DATA=str(root),
               XDG_DATA_HOME=str(root.parent), XDG_CONFIG_HOME=str(home / "config"),
               CLAUDE_CONFIG_DIR=str(home / ".claude"), CODEX_HOME=str(home / ".codex"),
               CCS_HOSTS="")
    for args in (["list"], ["search", "fixture question"], ["search", "fixture answer"]):
        result = subprocess.check_output([binary, *args, "--host", "local"], env=env, cwd=home, text=True)
        rows = [json.loads(line) for line in result.splitlines() if line]
        ids = {row["session_id"] for row in rows if "session_id" in row}
        if ids != {"ses_fixture1", "ses_fixture2"}:
            sys.exit(f"OpenCode v2 check failed: ccs {' '.join(args)}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        check(sys.argv[1], Path(directory))
    print("OpenCode v2 cross-project list and transcript search passed.")

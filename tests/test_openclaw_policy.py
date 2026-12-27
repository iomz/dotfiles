"""The shared policy section inside an OpenClaw workspace's own AGENTS.md."""

import os
import unittest

from chezmoi_home import CHEZMOI, SOURCE, ChezmoiHome

BEGIN = "<!-- BEGIN CHEZMOI SHARED POLICY -->"
END = "<!-- END CHEZMOI SHARED POLICY -->"
POLICY = ".chezmoitemplates/AGENTS.md"
TARGET = ".openclaw/workspace/AGENTS.md"
LOCAL = """# AGENTS.md - Your Workspace

## Red Lines

- Prefer `trash` over `rm`.
- Literal {{ braces }}, trailing spaces  \nand no template expansion.

## Repository discovery

- Discover repository roots with `ghq root -all`.
"""


def section(policy):
    return f"{BEGIN}\n{policy.strip()}\n{END}"


@unittest.skipUnless(CHEZMOI, "chezmoi required")
class OpenClawPolicyTest(unittest.TestCase):
    def setUp(self):
        self.h = ChezmoiHome(self)
        self.h.configure("oxalis")
        self.target = self.h.home / TARGET
        self.policy = (SOURCE / POLICY).read_text()

    def workspace(self, text=LOCAL):
        self.target.parent.mkdir(parents=True, exist_ok=True)
        self.target.write_bytes(text.encode())
        self.target.chmod(0o600)

    def text(self):
        return self.target.read_bytes().decode()

    def apply(self, check=True):
        return self.h.run("apply", str(self.target), check=check)

    def private_source(self):
        self.h.copy(POLICY, ".chezmoitemplates/tool-selected", ".chezmoitemplates/is-stem",
                    ".chezmoitemplates/selects-binary", ".chezmoitemplates/variant",
                    ".chezmoidata/tools.toml", ".chezmoiignore",
                    "private_dot_openclaw/workspace/modify_private_AGENTS.md")

    def test_first_apply_appends_the_section_and_keeps_local_text(self):
        for local in (LOCAL, LOCAL.rstrip("\n"), LOCAL.replace("\n", "\r\n")):
            with self.subTest(local=local[-12:]):
                self.workspace(local)
                self.apply()
                self.assertTrue(self.text().startswith(local))
                self.assertEqual(self.text()[len(local):].strip("\n"), section(self.policy))
                self.assertEqual(self.target.stat().st_mode & 0o777, 0o600)

    def test_second_apply_does_not_write(self):
        self.workspace()
        self.apply()
        os.utime(self.target, (1, 1))
        before = self.target.stat()
        self.apply()
        after = self.target.stat()
        self.assertEqual((before.st_ino, before.st_mtime_ns), (after.st_ino, after.st_mtime_ns))
        self.assertEqual(self.h.run("diff", str(self.target)).stdout, "")

    def test_policy_update_replaces_the_section_where_it_sits(self):
        self.private_source()
        self.workspace()
        self.apply()
        # The workspace edits its own text on both sides between applies.
        edited = "intro\n" + self.text() + "\n## Added later\n\nlocal\n"
        self.workspace(edited)
        updated = "# Updated\n\nnew rule\n"
        (self.h.source / POLICY).write_text(updated)
        self.apply()
        self.assertEqual(self.text(), edited.replace(section(self.policy), section(updated)))

    def test_bad_markers_fail_and_leave_the_file_unchanged(self):
        good = f"{BEGIN}\nold\n{END}\n"
        cases = {
            "begin only": f"{BEGIN}\nold\n",
            "end only": f"old\n{END}\n",
            "reversed": f"{END}\nold\n{BEGIN}\n",
            "duplicate pair": good + good,
            "duplicate begin": f"{BEGIN}\n{good}",
            "duplicate end": f"{good}{END}\n",
            "misspelled begin": good.replace("<!-- BEGIN", "<!--BEGIN"),
            "misspelled pair": good.replace(" -->", "-->"),
        }
        for name, markers in cases.items():
            with self.subTest(name):
                self.workspace(LOCAL + markers)
                result = self.apply(check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("exactly one ordered pair", result.stderr)
                self.assertEqual(self.text(), LOCAL + markers)

    def test_empty_file_fails(self):
        self.workspace("\n")
        result = self.apply(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("is empty", result.stderr)
        self.assertEqual(self.text(), "\n")

    def test_policy_containing_a_marker_fails(self):
        self.private_source()
        self.workspace()
        (self.h.source / POLICY).write_text(f"# Policy\n{END}\n")
        self.assertNotEqual(self.apply(check=False).returncode, 0)
        self.assertEqual(self.text(), LOCAL)

    def test_missing_workspace_or_file_is_not_created(self):
        for existing in (None, ".openclaw", ".openclaw/workspace"):
            with self.subTest(existing=existing):
                if existing:
                    (self.h.home / existing).mkdir()
                self.assertNotIn(".openclaw", self.h.run("managed").stdout)
                self.h.run("apply", "--force", "--exclude", "scripts")
                self.assertFalse(self.target.exists())
                self.assertEqual((self.h.home / ".openclaw").exists(), existing is not None)

    def test_only_the_selected_host_manages_the_file(self):
        self.workspace()
        managed = [line for line in self.h.run("managed").stdout.splitlines()
                   if line.startswith(".openclaw")]
        self.assertEqual(managed, [".openclaw", ".openclaw/workspace", TARGET])
        for host, variant in (("sazanka", "helm"), ("tinybox", "helm"), (None, "helm"),
                              ("oxalis", "agent-sandbox")):
            with self.subTest(host=host, variant=variant):
                self.h.configure(host, variant)
                self.assertNotIn(".openclaw", self.h.run("managed").stdout)
                self.h.run("apply", "--force", "--exclude", "scripts")
                self.assertEqual(self.text(), LOCAL)

    def test_selection_does_not_depend_on_the_tool_inventory(self):
        self.private_source()
        self.workspace()
        inventory = self.h.source / ".chezmoidata/tools.toml"
        inventory.write_text(inventory.read_text().replace("[tools.openclaw]", "[tools.retired]"))
        self.assertIn(TARGET, self.h.run("managed").stdout)


if __name__ == "__main__":
    unittest.main()

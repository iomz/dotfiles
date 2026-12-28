"""Daily agent package updates and Codex plugin registration, with stub CLIs."""

import json
import plistlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from chezmoi_home import CHEZMOI, SOURCE, ChezmoiHome, stub

JOB = SOURCE / "dot_local/bin/executable_agent-packages-update"
AGENT = "Library/LaunchAgents/io.github.iomz.agent-packages-update.plist"
TIMER = ".config/systemd/user/agent-packages-update.timer"
BUNDLED_CODEX = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex")


class UpdateJobTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="agent-packages-update-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tools = self.root / "tools"
        self.tools.mkdir()
        self.calls = self.root / "calls"
        # Only the stubs and date: an installed gh, apm or codex would run instead.
        (self.tools / "date").symlink_to(shutil.which("date"))
        self.env = {"HOME": str(self.root), "PATH": str(self.tools)}

    def apm(self, body="exit 0"):
        stub(self.tools, "apm", f'echo "token=$GITHUB_APM_PAT" >> "{self.calls}"\n{body}',
             self.calls)

    def run_job(self):
        result = subprocess.run(["/bin/sh", str(JOB)], env=self.env, text=True, capture_output=True)
        calls = self.calls.read_text().splitlines() if self.calls.exists() else []
        return result.returncode, calls

    def test_updates_apm_with_the_gh_token_then_the_fork_then_codex(self):
        stub(self.tools, "gh", "echo test-token", self.calls)
        self.apm()
        stub(self.tools, "codex", calls=self.calls)
        self.assertEqual(self.run_job(), (0, [
            "gh auth token", "apm update -g --yes", "token=test-token",
            "gh repo sync iomz/cursor-plugins", "codex plugin marketplace upgrade",
        ]))

    def test_keeps_a_token_from_the_environment(self):
        stub(self.tools, "gh", "echo gh-token", self.calls)
        self.apm()
        self.env["GITHUB_APM_PAT"] = "preset"
        self.assertEqual(self.run_job(), (0, [
            "apm update -g --yes", "token=preset", "gh repo sync iomz/cursor-plugins",
        ]))

    def test_a_failed_fork_sync_still_upgrades_codex_and_fails_the_job(self):
        stub(self.tools, "gh", "exit 1", self.calls)
        stub(self.tools, "codex", calls=self.calls)
        self.assertEqual(self.run_job(), (1, [
            "gh repo sync iomz/cursor-plugins", "codex plugin marketplace upgrade",
        ]))

    def test_a_failed_apm_update_still_upgrades_codex_and_fails_the_job(self):
        self.apm("exit 3")
        stub(self.tools, "codex", calls=self.calls)
        code, calls = self.run_job()
        self.assertEqual(code, 1)
        self.assertEqual(calls[-1], "codex plugin marketplace upgrade")

    def test_skips_missing_tools(self):
        self.assertEqual(self.run_job(), (0, []))


@unittest.skipUnless(CHEZMOI, "chezmoi required")
class CodexPluginsTest(unittest.TestCase):
    def setUp(self):
        self.h = ChezmoiHome(self)
        tools = self.h.root / "tools"
        tools.mkdir()
        self.calls = self.h.root / "calls"
        self.codex = stub(tools, "codex", calls=self.calls)
        self.h.env["PATH"] = f"{tools}:/usr/bin:/bin"

    def render(self, host, variant="helm"):
        self.h.configure(host, variant)
        return self.h.run("cat", str(self.h.home / "codex-plugins.sh")).stdout

    def test_stem_hosts_install_pstack_with_the_codex_cli(self):
        script = self.h.root / "codex-plugins.sh"
        script.write_text(self.render("sazanka"))
        subprocess.run(["sh", str(script)], env=self.h.env, check=True, capture_output=True)
        self.assertEqual(self.calls.read_text().splitlines(), [
            "codex plugin marketplace add cursor/plugins --sparse .claude-plugin --sparse harness/pstack",
            "codex plugin add pstack@cursor-plugins",
        ])

    def test_script_does_not_depend_on_where_codex_is(self):
        # cmux puts a codex wrapper with a new path in each terminal's PATH.
        first = self.render("sazanka")
        other = self.h.root / "other-tools"
        other.mkdir()
        self.codex.rename(other / "codex")
        self.h.env["PATH"] = f"{other}:/usr/bin:/bin"
        self.assertIn("plugin add", first)
        self.assertEqual(self.render("sazanka"), first)

    def test_leaf_hosts_and_sandboxes_get_no_script(self):
        self.assertEqual(self.render("tinybox").strip(), "")
        with self.assertRaises(subprocess.CalledProcessError):
            self.render("sazanka", "agent-sandbox")

    @unittest.skipIf(BUNDLED_CODEX.exists(), "this machine has the ChatGPT app's Codex CLI")
    def test_without_a_codex_cli_the_script_renders_empty(self):
        self.codex.unlink()
        self.assertEqual(self.render("sazanka").strip(), "")

    def test_opencode_reads_pstack_from_the_codex_plugin_cache(self):
        self.h.configure("sazanka")
        text = self.h.run("cat", str(self.h.home / ".config/opencode/opencode.jsonc")).stdout
        config = json.loads("\n".join(
            line for line in text.splitlines() if not line.lstrip().startswith("//")))
        self.assertEqual(config["skills"],
                         [f"{self.h.home}/.codex/plugins/cache/cursor-plugins/pstack"])


@unittest.skipUnless(CHEZMOI, "chezmoi required")
class UpdateScheduleTest(unittest.TestCase):
    def setUp(self):
        self.h = ChezmoiHome(self)

    def chezmoi(self, os_name, *args, host="sazanka"):
        self.h.configure(host)
        override = json.dumps({"chezmoi": {"os": os_name}})
        return self.h.run("--override-data", override, *args).stdout

    def test_stem_hosts_get_the_job_and_their_os_scheduler(self):
        darwin = self.chezmoi("darwin", "managed").splitlines()
        linux = self.chezmoi("linux", "managed").splitlines()
        for managed in (darwin, linux):
            self.assertIn(".local/bin/agent-packages-update", managed)
        self.assertIn(AGENT, darwin)
        self.assertNotIn(TIMER, darwin)
        self.assertIn(TIMER, linux)
        self.assertNotIn(AGENT, linux)

    def test_leaf_hosts_get_no_job(self):
        for os_name in ("darwin", "linux"):
            with self.subTest(os=os_name):
                managed = self.chezmoi(os_name, "managed", host="tinybox").splitlines()
                for path in (".local/bin/agent-packages-update", AGENT, TIMER):
                    self.assertNotIn(path, managed)
                script = self.chezmoi(os_name, "cat", str(self.h.home / "agent-packages-update.sh"),
                                      host="tinybox")
                self.assertEqual(script.strip(), "")

    def test_launchd_agent_gives_the_job_its_tools(self):
        agent = plistlib.loads(self.chezmoi("darwin", "cat", str(self.h.home / AGENT)).encode())
        self.assertEqual(agent["ProgramArguments"],
                         [f"{self.h.home}/.local/bin/agent-packages-update"])
        path = agent["EnvironmentVariables"]["PATH"].split(":")
        self.assertIn(f"{self.h.home}/.local/share/mise/shims", path)
        self.assertIn(str(BUNDLED_CODEX.parent), path)
        # The Codex run script finds a CLI on the shell's PATH; the job must too.
        for directory in (f"{self.h.home}/.local/bin", "/opt/homebrew/bin"):
            self.assertIn(directory, path)

    def test_systemd_service_gives_the_job_its_tools(self):
        service = self.chezmoi("linux", "cat",
                               str(self.h.home / ".config/systemd/user/agent-packages-update.service"))
        line = next(l for l in service.splitlines() if l.startswith("Environment=PATH="))
        path = line.removeprefix("Environment=PATH=").split(":")
        for directory in ("%h/.local/share/mise/shims", "%h/.local/bin",
                          "/home/linuxbrew/.linuxbrew/bin"):
            self.assertIn(directory, path)

    def run_linux_loader(self, systemctl):
        tools = self.h.root / "tools"
        tools.mkdir()
        calls = self.h.root / "calls"
        stub(tools, "systemctl", systemctl, calls)
        script = self.h.root / "agent-packages-update.sh"
        script.write_text(self.chezmoi("linux", "cat", str(self.h.home / script.name)))
        result = subprocess.run(["sh", str(script)], env=dict(self.h.env, PATH=f"{tools}:/usr/bin:/bin"),
                                text=True, capture_output=True)
        return result, calls.read_text().splitlines()

    def test_linux_enables_the_timer(self):
        result, calls = self.run_linux_loader("exit 0")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(calls, [
            "systemctl --user show-environment",
            "systemctl --user daemon-reload",
            "systemctl --user enable --now agent-packages-update.timer",
        ])

    def test_linux_without_a_user_manager_skips_the_timer(self):
        result, calls = self.run_linux_loader('[ "$2" = show-environment ] && exit 1\nexit 0')
        self.assertEqual(result.returncode, 0)
        self.assertIn("systemctl --user enable --now agent-packages-update.timer", result.stderr)
        self.assertEqual(calls, ["systemctl --user show-environment"])


if __name__ == "__main__":
    unittest.main()

"""The daily vendor binary update job and its schedule, with stub binaries."""

import json
import plistlib
import shutil
import subprocess
import unittest

from chezmoi_home import CHEZMOI, SOURCE, ChezmoiHome, stub

JOB = "dot_local/bin/executable_binary-update.tmpl"
AGENT = "Library/LaunchAgents/io.github.iomz.binary-update.plist"
TIMER = ".config/systemd/user/binary-update.timer"


@unittest.skipUnless(CHEZMOI, "chezmoi required")
class UpdateJobTest(unittest.TestCase):
    def setUp(self):
        self.h = ChezmoiHome(self)
        self.h.copy(".chezmoitemplates/tool-selected")
        self.bin = self.h.home / ".local/bin"
        self.bin.mkdir(parents=True)
        self.calls = self.h.root / "calls"
        self.tools = {
            "alpha": {"darwin": {"binary": {"url": "https://a.example/alpha",
                                            "creates": "~/.local/bin/alpha",
                                            "update": ["alpha", "-U"]}},
                      "groups": ["stem"]},
            "beta": {"darwin": {"binary": {"url": "https://b.example/beta",
                                           "creates": "~/.local/bin/beta",
                                           "update": ["beta", "update", "--yes"]}},
                     "groups": ["stem"]},
            "quiet": {"darwin": {"binary": {"url": "https://q.example/quiet",
                                            "creates": "~/.local/bin/quiet"}},
                      "groups": ["stem"]},
            "leafonly": {"darwin": {"binary": {"url": "https://l.example/leafonly",
                                               "creates": "~/.local/bin/leafonly",
                                               "update": ["leafonly", "-U"]}},
                         "hosts": ["leaf"]},
            "agent": {"darwin": {"script": {"url": "https://s.example/install",
                                            "creates": "~/.local/bin/agent"}},
                      "groups": ["stem"]},
        }

    def run_job(self, host="stem1"):
        data = {"chezmoi": {"os": "darwin", "arch": "arm64", "homeDir": str(self.h.home)},
                "host": host, "tools": self.tools,
                "hosts": {"stem1": {"groups": ["stem"]}, "leaf": {}}}
        job = self.h.root / "binary-update"
        job.write_text(self.h.render((SOURCE / JOB).read_text(), data))
        # Only the stubs and date: an installed tool of the same name would run instead.
        tools = self.h.root / "tools"
        tools.mkdir()
        (tools / "date").symlink_to(shutil.which("date"))
        env = {"HOME": str(self.h.home), "PATH": f"{self.bin}:{tools}"}
        result = subprocess.run(["/bin/sh", str(job)], env=env, text=True, capture_output=True)
        calls = self.calls.read_text().splitlines() if self.calls.exists() else []
        return result.returncode, calls

    def test_runs_each_installed_binarys_update_command(self):
        for name in ("alpha", "beta", "quiet", "leafonly", "agent"):
            stub(self.bin, name, calls=self.calls)
        self.assertEqual(self.run_job(), (0, ["alpha -U", "beta update --yes"]))

    def test_skips_a_binary_that_is_not_installed(self):
        stub(self.bin, "beta", calls=self.calls)
        self.assertEqual(self.run_job(), (0, ["beta update --yes"]))

    def test_a_failed_update_still_runs_the_rest_and_fails_the_job(self):
        stub(self.bin, "alpha", "exit 1", self.calls)
        stub(self.bin, "beta", calls=self.calls)
        self.assertEqual(self.run_job(), (1, ["alpha -U", "beta update --yes"]))


@unittest.skipUnless(CHEZMOI, "chezmoi required")
class UpdateScheduleTest(unittest.TestCase):
    def setUp(self):
        self.h = ChezmoiHome(self)

    def chezmoi(self, os_name, *args, host="sazanka"):
        self.h.configure(host)
        override = json.dumps({"chezmoi": {"os": os_name}})
        return self.h.run("--override-data", override, *args).stdout

    def test_hosts_with_a_binary_get_the_job_and_their_os_scheduler(self):
        # yt-dlp is a stem macOS binary, so only macOS stem hosts select one.
        managed = self.chezmoi("darwin", "managed").splitlines()
        self.assertIn(".local/bin/binary-update", managed)
        self.assertIn(AGENT, managed)
        self.assertNotIn(TIMER, managed)

    def test_hosts_without_a_binary_get_no_job(self):
        for os_name, host in (("linux", "sazanka"), ("darwin", "tinybox")):
            with self.subTest(os=os_name, host=host):
                managed = self.chezmoi(os_name, "managed", host=host).splitlines()
                for path in (".local/bin/binary-update", AGENT, TIMER):
                    self.assertNotIn(path, managed)
                script = self.chezmoi(os_name, "cat", str(self.h.home / "binary-update.sh"),
                                      host=host)
                self.assertEqual(script.strip(), "")

    def test_launchd_agent_runs_the_job_with_local_bin_on_path(self):
        agent = plistlib.loads(self.chezmoi("darwin", "cat", str(self.h.home / AGENT)).encode())
        self.assertEqual(agent["ProgramArguments"], [f"{self.h.home}/.local/bin/binary-update"])
        path = agent["EnvironmentVariables"]["PATH"].split(":")
        self.assertEqual(path[0], f"{self.h.home}/.local/bin")

    def test_the_homebrew_guard_forbids_the_binary_formula(self):
        guard = self.chezmoi("darwin", "cat",
                             str(self.h.home / ".config/zsh/rc.d/00-homebrew-guard.zsh"))
        line = next(l for l in guard.splitlines() if "HOMEBREW_FORBIDDEN_FORMULAE=" in l)
        self.assertIn("yt-dlp", line.split("=", 1)[1].strip("'\"").split())


if __name__ == "__main__":
    unittest.main()

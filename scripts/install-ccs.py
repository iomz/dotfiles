"""Build the pinned ccs reader without replacing a Homebrew binary."""

import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile


scripts = Path(__file__).resolve().parent
revision = "04c542ed08fe6271f366d6fd60f7e262fed4eadc"  # upstream v0.19.0
binary = Path.home() / ".local/bin/ccs"
target = Path.home() / ".local/share/ccs-local/ccs"
if platform.system() != "Darwin":
    sys.exit("ccs-install requires macOS")
if os.path.lexists(binary) and not (binary.is_symlink() and binary.readlink() == target):
    sys.exit(f"Refusing to replace unmanaged path: {binary}")

target.parent.mkdir(parents=True, exist_ok=True)
binary.parent.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=target.parent) as directory:
    source = Path(directory) / "source"
    subprocess.run(["git", "clone", "--quiet", "--depth=1", "--branch", "v0.19.0",
                    "https://github.com/materkey/ccfullsearch.git", source], check=True)
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    if head != revision:
        sys.exit(f"Unexpected upstream revision: {head}")
    subprocess.run(["git", "apply", scripts / "ccs-opencode-v2.patch"], cwd=source, check=True)
    subprocess.run(["mise", "exec", "rust@stable", "--", "cargo", "build", "--locked", "--release",
                    "--target-dir", source / "target"],
                   cwd=source, check=True)
    built = source / "target/release/ccs"
    subprocess.run([sys.executable, scripts / "check-ccs-opencode.py", built], check=True)
    built.replace(target)
if not binary.is_symlink():
    binary.symlink_to(target)
print(f"Installed {binary} -> {target}")

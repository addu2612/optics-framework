from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from optics_framework.helper import autocompletion


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    return tmp_path


@pytest.fixture(scope="module")
def bash():
    path = str(Path(os.environ["ProgramFiles"]) / "Git" / "bin") if sys.platform == "win32" else None
    shell = shutil.which("bash", path=path)
    if shell is None or subprocess.run(
        [shell, "--noprofile", "--norc", "-c", "type mapfile"],
        capture_output=True, timeout=10,
    ).returncode:
        pytest.skip("Bash 4 or newer is required")
    return shell


@pytest.mark.parametrize(("words", "expected"), [
    (["exe"], ["execute"]),
    (["execute", "demo"], ["demo-project"]),
    (["dry-run", "demo"], ["demo-project"]),
    (["generate", "demo"], ["demo-project"]),
    (["execute", "--runner", "py"], ["pytest"]),
    (["dry_run", "--output", "js"], ["jsonl"]),
    (["generate", "--framework", "ro"], ["robot"]),
    (["generate", "--output", "demo.t"], ["demo.txt"]),
    (["generate", "--fr"], ["--framework"]),
    (["execute", "--runner", "pytest", "demo"], ["demo-project"]),
    (["execute", "--runner", "=", "pytest", "demo"], ["demo-project"]),
    (["generate", "--framework=robot", "demo"], ["demo-project"]),
    (["setup", "--li"], ["--list"]),
    (["setup", "--install", "play"], ["playwright"]),
    (["generate", "demo-project", ""], ["--framework", "--output", "--on", "-h", "--help"]),
])
def test_bash_completes_project_paths_and_option_values(home, bash, words, expected):
    (home / "demo-project").mkdir()
    (home / "demo.txt").touch()
    _, script = autocompletion.write_completion_scripts()
    invoke_completion = b"""
optics() {
    printf '%s\\n' "$*" >> engine-queries
    printf 'Available engines:\\n  playwright     (playwright)\\n  selenium       (selenium)\\n'
}
_init_completion() {
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
}
COMP_WORDS=(optics "$@")
COMP_CWORD=$#
_optics_completions
printf '%s\\n' "${COMPREPLY[@]}"
"""
    result = subprocess.run(
        [bash, "--noprofile", "--norc", "-s", "--", *words],
        input=script.read_bytes() + invoke_completion, cwd=home, capture_output=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert result.stdout.decode().splitlines() == expected
    calls = home / "engine-queries"
    assert (calls.read_text().splitlines() if calls.exists() else []) == (
        ["setup --list"] if words[:2] == ["setup", "--install"] else []
    )


def test_sourcing_zsh_completion_does_not_launch_optics(home):
    zsh = shutil.which("zsh")
    if zsh is None:
        pytest.skip("Zsh is required")
    script, _ = autocompletion.write_completion_scripts()
    result = subprocess.run(
        [
            zsh, "-f", "-c",
            'optics() { print -r -- "$*" >>engine-queries; }; '
            'autoload -Uz compinit; compinit -D; source "$1"',
            "zsh", str(script),
        ],
        cwd=home, capture_output=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr.decode()
    assert not (home / "engine-queries").exists()

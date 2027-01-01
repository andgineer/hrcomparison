import subprocess
from pathlib import Path

import pytest

from scripts import release

IDENTITY = {
    "user.name": "t",
    "user.email": "t@example.org",
    "commit.gpgsign": "false",
    "tag.gpgsign": "false",
}


class Repository:
    """A real clone with its own remote, so Git itself decides what succeeds."""

    def __init__(self, folder: Path, branch: str):
        self.folder, self.remote = folder / "clone", folder / "remote.git"
        self.run("init", "-q", "--bare", str(self.remote), cwd=folder)
        self.run("init", "-q", "-b", branch, str(self.folder), cwd=folder)
        for name, value in IDENTITY.items():
            self.run("config", name, value)
        self.run("remote", "add", "origin", str(self.remote))
        self.commit()
        self.run("push", "-q", "origin", branch)

    def run(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(
            ["git", *args], cwd=cwd or self.folder, check=True, capture_output=True, text=True
        ).stdout.strip()

    def commit(self) -> None:
        self.run("commit", "-q", "--allow-empty", "-m", "work")

    def tag(self, *names: str) -> None:
        for name in names:
            self.run("tag", name)
        self.commit()
        self.run("push", "-q", "origin", "HEAD", "--tags")

    def published(self) -> list[str]:
        return self.run("tag", cwd=self.remote).splitlines()


@pytest.fixture
def repository(tmp_path, monkeypatch, request):
    found = Repository(tmp_path, getattr(request, "param", "main"))
    monkeypatch.setattr(release, "ROOT", found.folder)
    monkeypatch.setattr("builtins.input", lambda _: "yes")
    return found


@pytest.mark.parametrize(
    ("kind", "expected"), [("release", "v3.0.0"), ("feature", "v2.10.0"), ("bug", "v2.9.10")]
)
def test_the_next_version_follows_the_highest_release(kind, expected):
    tags = ["v2.9.9", "v2.10.0-rc1", "v2.9.2", "v3", "9.9.9", "other"]
    assert release.next_tag(tags, kind) == expected


@pytest.mark.parametrize("repository", ["main", "master"], indirect=True)
def test_a_release_only_tags_the_pushed_commit(repository):
    repository.tag("v0.9.0", "v0.10.0")
    before = repository.run("rev-parse", "HEAD")
    release.release("bug")
    assert "v0.10.1" in repository.published()
    assert repository.run("rev-parse", "v0.10.1^{commit}", cwd=repository.remote) == before
    assert repository.run("rev-parse", "HEAD") == before


def test_a_new_project_starts_from_zero(repository):
    release.release("feature")
    assert repository.published() == ["v0.1.0"]


def test_a_released_commit_gets_no_second_version(repository):
    release.release("bug")
    with pytest.raises(RuntimeError, match="already released: v0.0.1"):
        release.release("bug")
    assert repository.published() == ["v0.0.1"]


def test_a_failed_push_can_be_repeated(repository):
    hook = repository.remote / "hooks/pre-receive"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8", newline="\n")
    hook.chmod(0o755)
    with pytest.raises(subprocess.CalledProcessError):
        release.release("bug")
    hook.unlink()
    release.release("bug")
    assert repository.published() == ["v0.0.1"]


def test_declining_and_dry_runs_create_no_tag(repository, monkeypatch, capsys):
    release.release("bug", dry_run=True)
    monkeypatch.setattr("builtins.input", lambda _: "no")
    release.release("bug")
    assert capsys.readouterr().out.count("v0.0.1") == 2
    assert repository.run("tag") == ""


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda repo: (repo.folder / "new.py").touch(), "Commit and push"),
        (lambda repo: repo.run("switch", "-q", "-c", "feature"), "from main or master"),
        (lambda repo: repo.commit(), "must match origin/main"),
    ],
)
def test_only_the_pushed_state_of_the_main_branch_is_released(repository, change, message):
    change(repository)
    with pytest.raises(RuntimeError, match=message):
        release.release("bug")
    assert repository.published() == []

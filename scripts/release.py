import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RELEASE_BRANCHES = ("main", "master")
RELEASE_TAG = re.compile(r"v(\d+)\.(\d+)\.(\d+)")


def git(*args: str) -> str:
    command = ["git", *args]
    return subprocess.check_output(command, cwd=ROOT, text=True).strip()  # noqa: S603


def release_versions(tags: list[str]) -> list[tuple[int, ...]]:
    return [
        tuple(map(int, match.groups())) for tag in tags if (match := RELEASE_TAG.fullmatch(tag))
    ]


def next_tag(tags: list[str], kind: str) -> str:
    major, minor, patch = max(release_versions(tags), default=(0, 0, 0))
    return {
        "release": f"v{major + 1}.0.0",
        "feature": f"v{major}.{minor + 1}.0",
        "bug": f"v{major}.{minor}.{patch + 1}",
    }[kind]


def release(kind: str, *, dry_run: bool = False) -> None:
    if git("status", "--porcelain"):
        raise RuntimeError("Commit and push all changes before setting a version tag")
    branch = git("branch", "--show-current")
    if branch not in RELEASE_BRANCHES:
        raise RuntimeError(f"Create releases from {' or '.join(RELEASE_BRANCHES)}")
    if not dry_run:
        git("fetch", "--quiet", "origin", branch, "--tags")
    if git("rev-parse", "HEAD") != git("rev-parse", f"origin/{branch}"):
        raise RuntimeError(f"Local {branch} must match origin/{branch} before releasing")
    here = git("tag", "--points-at", "HEAD").splitlines()
    if release_versions(here):
        raise RuntimeError(f"This commit is already released: {', '.join(here)}")
    tag = next_tag(git("tag", "--list").splitlines(), kind)
    print(f"Next release: {tag}")
    if dry_run or input("Tag and push this release? [y/N] ").lower() not in {"y", "yes"}:
        return
    git("tag", "-a", tag, "-m", f"Release {tag}")
    try:
        git("push", "origin", f"refs/tags/{tag}")
    except subprocess.CalledProcessError:
        # A tag left here would make the next attempt report this commit as released.
        git("tag", "-d", tag)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Tag the current commit as the next release")
    parser.add_argument("kind", choices=["release", "feature", "bug"])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        release(args.kind, dry_run=args.dry_run)
    except (RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

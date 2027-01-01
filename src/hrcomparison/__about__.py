"""The installed version, or the Git version of the checkout an editable install runs from."""

import json
import re
import subprocess
from importlib.metadata import PackageNotFoundError, distribution, version
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import url2pathname

DISTRIBUTION = "hrcomparison"
DESCRIBE = (
    "git",
    "describe",
    "--dirty",
    "--tags",
    "--long",
    "--abbrev=7",
    "--match",
    "v[0-9]*.[0-9]*.[0-9]*",
)
DESCRIPTION = re.compile(
    r"v(?P<tag>[\d.]+)-(?P<distance>\d+)-(?P<commit>g[0-9a-f]+)(?P<dirty>-dirty)?",
)


def source_checkout() -> Path | None:
    try:
        direct_url = distribution(DISTRIBUTION).read_text("direct_url.json")
    except PackageNotFoundError:
        return None
    if not direct_url:
        return None
    origin = json.loads(direct_url)
    if not origin.get("dir_info", {}).get("editable"):
        return None
    return Path(url2pathname(urlparse(origin.get("url", "")).path))


def checkout_version(checkout: Path) -> str | None:
    """None when Git, the repository or a release tag is missing, as in a shallow clone."""
    try:
        result = subprocess.run(  # noqa: S603
            DESCRIBE,
            cwd=checkout,
            capture_output=True,
            text=True,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except OSError:
        return None
    found = DESCRIPTION.fullmatch(result.stdout.strip())
    if not found:
        return None
    if found["distance"] == "0" and not found["dirty"]:
        return found["tag"]
    return f"{found['tag']}+{found['commit']}{'.dirty' if found['dirty'] else ''}"


def current_version() -> str:
    # An editable install records its version once, while its code follows the checkout.
    checkout = source_checkout()
    followed = checkout_version(checkout) if checkout else None
    if followed:
        return followed
    try:
        return version(DISTRIBUTION)
    except PackageNotFoundError:
        # The package imports this module, and it also runs from sources that are not installed.
        return "0.0.0"


__version__ = current_version()

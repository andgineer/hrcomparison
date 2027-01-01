from pathlib import Path

import yaml

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def _jobs(workflow: str) -> dict:
    return yaml.safe_load((WORKFLOWS / workflow).read_text(encoding="utf-8"))["jobs"]


def test_a_release_is_published_only_by_a_tag_and_only_after_the_gate():
    workflow = yaml.safe_load((WORKFLOWS / "pip_publish.yml").read_text(encoding="utf-8"))
    jobs = workflow["jobs"]

    # YAML 1.1 reads the key `on` as true.
    assert workflow[True] == {"push": {"tags": ["v*.*.*"]}}
    assert jobs["publish"]["needs"] == "checks"
    gate = jobs["checks"]["steps"][0]["env"]["TEST_WORKFLOW"]
    assert (WORKFLOWS / gate).is_file()


def test_a_release_build_sees_the_tags_and_reuses_the_pushed_one():
    steps = _jobs("pip_publish.yml")["publish"]["steps"]

    def inputs(action: str) -> dict:
        return next(s["with"] for s in steps if s.get("uses", "").startswith(action))

    assert inputs("actions/checkout@")["fetch-depth"] == 0
    assert inputs("softprops/action-gh-release@")["tag_name"] == "${{ github.ref_name }}"

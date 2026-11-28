import json

from conftest import ROOT


def test_manifests_use_the_same_version():
    pi = json.loads((ROOT / "package.json").read_text())
    claude = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
    assert pi["version"] == claude["version"]

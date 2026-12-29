"""The plugin and marketplace manifests, read once for every test that needs them."""

import json
import os

FOLDER = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".claude-plugin"))


def read_manifest(name):
    with open(os.path.join(FOLDER, name), encoding="utf-8") as file:
        return json.load(file)


MARKETPLACE = read_manifest("marketplace.json")
PLUGIN = read_manifest("plugin.json")

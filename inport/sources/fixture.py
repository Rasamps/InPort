"""Reads a saved /v1/vessels response from disk - for testing without a network."""

import json

from .openwaters import feature_to_vessel


class FixtureSource:
    name = "fixture"

    def __init__(self, path):
        self.path = path

    def fetch(self):
        with open(self.path) as f:
            payload = json.load(f)
        vessels = [feature_to_vessel(feat) for feat in payload.get("features", [])]
        return [v for v in vessels if v is not None]

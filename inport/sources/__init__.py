from .base import Source, SourceError
from .openwaters import OpenWatersSource
from .fixture import FixtureSource


def make_source(cfg, fixture_path=None):
    if fixture_path:
        return FixtureSource(fixture_path)
    if cfg.SOURCE == "openwaters":
        return OpenWatersSource(
            bbox=cfg.BBOX,
            url=cfg.OPENWATERS_URL,
            max_age=f"{cfg.MAX_AGE_HOURS}h",
            token=cfg.OPENWATERS_TOKEN,
            user_agent=cfg.USER_AGENT,
        )
    raise ValueError(f"Unknown source {cfg.SOURCE!r}")

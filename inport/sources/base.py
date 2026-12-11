"""Every data source turns its input into a list of Vessel records.

Swapping Open Waters for a local receiver later only means adding a new source
with the same fetch() signature; filtering, tracking and the display don't change.
"""

from typing import List, Protocol

from ..models import Vessel


class SourceError(RuntimeError):
    pass


class Source(Protocol):
    name: str

    def fetch(self) -> List[Vessel]:
        """Return every vessel currently in the harbour box."""
        ...

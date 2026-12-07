"""What one command works with: the open store, the packaged data, the settings and today."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date

from receipts.catalog.loader import load_catalog, load_graph
from receipts.domain.catalog import Catalog
from receipts.domain.skills import SkillGraph
from receipts.settings import Settings
from receipts.store.store import Store


@dataclass(frozen=True, slots=True)
class Session:
    """The store and the data a use case reads and writes."""

    store: Store
    graph: SkillGraph
    catalog: Catalog
    settings: Settings
    today: date


@contextmanager
def open_session(settings: Settings, today: date) -> Iterator[Session]:
    """Open the store at the settings' path with the packaged data, and close it afterwards."""
    with Store.open(settings.db_path) as store:
        yield Session(store, load_graph(), load_catalog(), settings, today)

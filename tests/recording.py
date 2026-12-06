"""A mapping that remembers which keys were looked up."""

from collections.abc import Iterator, Mapping


class RecordingEnv(Mapping[str, str]):
    """An environment that remembers which variables were looked up."""

    def __init__(self, values: Mapping[str, str]) -> None:
        self._values = values
        self.reads: set[str] = set()

    def __getitem__(self, key: str) -> str:
        self.reads.add(key)
        return self._values[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)

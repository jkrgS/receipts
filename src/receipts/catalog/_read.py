"""The readers' shared helpers and error; private to the `catalog` package."""

import json
import tomllib
from collections.abc import Callable, Hashable, Iterable, Mapping

from pydantic import TypeAdapter, ValidationError

from receipts.domain.skills import Skill
from receipts.errors import ReceiptsError


class CatalogError(ReceiptsError):
    """Packaged data that breaks a rule; there is no hint, because the user can't edit it."""


def read_file[T](
    file: str, adapter: TypeAdapter[T], parse: Callable[[str], object], text: str
) -> T:
    """Parse the text and validate it; failures name the file."""
    try:
        return adapter.validate_python(parse(text))
    except (json.JSONDecodeError, tomllib.TOMLDecodeError) as error:
        raise CatalogError(f"{file}: {error}") from error
    except ValidationError as error:
        problems = [
            f"{where}: {problem['msg']}"
            if (where := ".".join(map(str, problem["loc"])))
            else problem["msg"]
            for problem in error.errors()
        ]
        raise CatalogError(f"{file}: {'; '.join(problems)}") from error


def require_unique(file: str, label: str, entries: Iterable[tuple[Hashable, str]]) -> None:
    """Raise when two entries share a value, naming the second entry."""
    seen = set[Hashable]()
    for value, name in entries:
        if value in seen:
            raise CatalogError(f"{file}: '{name}' repeats the {label} {value!r}")
        seen.add(value)


def find_skill(file: str, where: str, by_name: Mapping[str, Skill], name: str) -> Skill:
    """Return the skill named exactly `name`, or raise naming the file and where."""
    if (skill := by_name.get(name)) is None:
        raise CatalogError(f"{file}: {where}: '{name}' is not a skill")
    return skill

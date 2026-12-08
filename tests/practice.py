"""Maya's practice code, as the spec's flow tests commit it."""

UTIL = """\
def add(a: int, b: int) -> int:
    return a + b


def greet(name: str) -> str:
    return f"Hello, {name}!"


def is_even(number: int) -> bool:
    return number % 2 == 0
"""

MAIN = """\
from fastapi import FastAPI

app = FastAPI()


@app.get("/items")
def list_items() -> list[str]:
    return ["a", "b"]


@app.post("/items")
def create_item(name: str) -> str:
    return name
"""

# Three typed functions in a file of their own: new code that earns python:1 again.
MATH = """\
def double(number: int) -> int:
    return number * 2


def triple(number: int) -> int:
    return number * 3


def square(number: int) -> int:
    return number * number
"""

# Five conventional commit subjects, the proof of git:1.
COMMIT_SUBJECTS = (
    "feat: add the util module",
    "fix(api): handle an empty body",
    "docs: describe the project",
    "refactor!: rename the entry point",
    "chore(deps): bump the lockfile",
)

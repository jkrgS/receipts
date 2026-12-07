from textwrap import dedent

import pytest

from tests.evidence.detectors.cases import find_symbols

HEAD = (
    "from typing import Annotated\n"
    "from fastapi import FastAPI, Depends, Request\n"
    "from pydantic import BaseModel\n"
    "app = FastAPI()\n"
)
MODEL = HEAD + "class Item(BaseModel):\n    name: str\n"
POST_ITEM = dedent(
    """\
    @app.post('/')
    def make(item: Item): ...
    """
)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            MODEL + "@app.post('/')\ndef make(item: Item): ...\n", ["make"], id="local-model"
        ),
        pytest.param(
            HEAD + "class Item(pydantic.BaseModel): ...\n" + POST_ITEM,
            ["make"],
            id="dotted-base",
        ),
        pytest.param(
            MODEL + "@app.post('/')\ndef make(item: Annotated[Item, Body()]): ...\n",
            ["make"],
            id="annotated-with-other-metadata",
        ),
        pytest.param(
            MODEL + "@app.post('/')\ndef make(q: str, *, item: Item): ...\n",
            ["make"],
            id="keyword-only",
        ),
        pytest.param(
            MODEL + "@app.post('/')\nasync def make(item: Item): ...\n", ["make"], id="async"
        ),
        pytest.param(
            HEAD + "from .schemas import Item\n" + POST_ITEM,
            ["make"],
            id="imported-relatively",
        ),
        pytest.param(
            HEAD + "from . import Item\n" + POST_ITEM,
            ["make"],
            id="imported-from-the-package",
        ),
        pytest.param(
            HEAD + "from myapp.models import Item\n" + POST_ITEM,
            ["make"],
            id="imported-from-a-third-party-package",
        ),
        pytest.param(
            HEAD + "from myapp.models import Thing as Item\n" + POST_ITEM,
            ["make"],
            id="imported-under-another-name",
        ),
        pytest.param(
            MODEL + "@app.post('/')\ndef make(item: Item = Body(...)): ...\n",
            [],
            id="has-a-default",
        ),
        pytest.param(
            MODEL + "@app.post('/')\ndef make(item: Item | None = None): ...\n",
            [],
            id="default-none",
        ),
        pytest.param(
            HEAD
            + dedent(
                """\
                from sqlalchemy.orm import Session
                @app.get('/')
                def f(db: Annotated[Session, Depends(get_session)]): ...
                """
            ),
            [],
            id="annotated-dependency",
        ),
        pytest.param(
            MODEL + "@app.post('/')\ndef make(item: Item = Depends(f)): ...\n",
            [],
            id="default-depends",
        ),
        pytest.param(
            HEAD + "@app.get('/')\ndef f(request: Request, n: int, s: str): ...\n",
            [],
            id="not-models",
        ),
        pytest.param(
            HEAD
            + dedent(
                """\
                from datetime import date
                @app.get('/')
                def f(d: date): ...
                """
            ),
            [],
            id="standard-library-type",
        ),
        pytest.param(
            HEAD + "@app.post('/')\ndef f(m: BaseModel): ...\n", [], id="the-base-class-itself"
        ),
        pytest.param(
            "class Item: ...\n" + HEAD + "@app.post('/')\ndef f(item: Item): ...\n",
            [],
            id="a-class-that-is-not-a-model",
        ),
        pytest.param(
            MODEL + "@app.post('/')\ndef f(items: list[Item]): ...\n",
            [],
            id="annotation-names-a-list",
        ),
        pytest.param(MODEL + "def make(item: Item): ...\n", [], id="not-a-route"),
        pytest.param(
            "from pydantic import BaseModel\nclass Item(BaseModel): ...\n" + POST_ITEM,
            [],
            id="no-fastapi-import",
        ),
    ],
)
def test_request_model(source: str, expected: list[str]) -> None:
    assert find_symbols("fastapi.request_model", "main.py", source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("@app.get('/')\ndef f(db=Depends(get_db)): ...\n", ["f"], id="default"),
        pytest.param(
            "@app.get('/')\ndef f(db: Session = Depends(get_db)): ...\n", ["f"], id="typed-default"
        ),
        pytest.param(
            "@app.get('/')\ndef f(db: Annotated[Session, Depends(get_db)]): ...\n",
            ["f"],
            id="annotated",
        ),
        pytest.param(
            "@app.get('/')\ndef f(*, user=fastapi.Depends(me)): ...\n",
            ["f"],
            id="keyword-only-dotted",
        ),
        pytest.param("@app.get('/')\nasync def f(db=Depends(get_db)): ...\n", ["f"], id="async"),
        pytest.param("@app.get('/')\ndef f(q: str, n: int = 1): ...\n", [], id="no-dependency"),
        pytest.param(
            "@app.get('/')\ndef f(db: Annotated[Session, Body()]): ...\n", [], id="other-metadata"
        ),
        pytest.param("def f(db=Depends(get_db)): ...\n", [], id="not-a-route"),
        pytest.param("@app.get('/')\ndef f():\n    x = Depends(g)\n", [], id="not-a-parameter"),
        pytest.param("@app.get('/')\ndef f(db=Provide(get_db)): ...\n", [], id="another-call"),
    ],
)
def test_depends(source: str, expected: list[str]) -> None:
    assert find_symbols("fastapi.depends", "main.py", "import fastapi\n" + source) == expected


def test_depends_needs_a_fastapi_import() -> None:
    assert (
        find_symbols("fastapi.depends", "main.py", "@app.get('/')\ndef f(db=Depends(g)): ...\n")
        == []
    )

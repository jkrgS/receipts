import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("import chromadb\n", ["<module>"], id="chromadb"),
        pytest.param("import faiss\n", ["<module>"], id="faiss"),
        pytest.param("from lancedb import connect\n", ["<module>"], id="lancedb"),
        pytest.param("from qdrant_client import QdrantClient\n", ["<module>"], id="qdrant"),
        pytest.param("import pgvector\n", ["<module>"], id="pgvector"),
        pytest.param(
            "from pgvector.psycopg import register_vector\n", ["<module>"], id="submodule"
        ),
        pytest.param("import chromadb as c\n", ["<module>"], id="alias"),
        pytest.param("def f():\n    import faiss\n", ["f"], id="import-in-a-function"),
        pytest.param(
            "def retrieve(q):\n    v = embed(q)\n    return db.search(v)\n",
            ["retrieve"],
            id="retrieve-and-embed",
        ),
        pytest.param(
            "def retrieve_docs(q):\n    return c.embeddings.create(input=q)\n",
            ["retrieve_docs"],
            id="dotted-embeddings-call",
        ),
        pytest.param(
            "async def get_retriever(q):\n    return await m.embed_query(q)\n",
            ["get_retriever"],
            id="async-and-holds-the-name",
        ),
        pytest.param(
            "class R:\n    def retrieve_context(self, q):\n        return self.embedder.embed(q)\n",
            ["retrieve_context"],
            id="method",
        ),
        pytest.param(
            "def retrieve(q):\n    def inner():\n        return embed(q)\n    return inner()\n",
            ["retrieve"],
            id="embedding-in-a-nested-function",
        ),
        pytest.param(
            "import faiss\ndef retrieve(q):\n    return embed(q)\n",
            ["<module>", "retrieve"],
            id="import-and-function",
        ),
        pytest.param("def retrieve(q):\n    return db.search(q)\n", [], id="no-embedding-call"),
        pytest.param("def embed(q):\n    return [1]\n", [], id="embedder-alone"),
        pytest.param("def fetch(q):\n    return embed(q)\n", [], id="not-a-retrieval-name"),
        pytest.param("def Retrieve(q):\n    return embed(q)\n", [], id="name-in-another-case"),
        pytest.param("def retrieve(q):\n    return embedding\n", [], id="embedding-never-called"),
        pytest.param("def f(q):\n    return retrieve(embed(q))\n", [], id="a-caller-is-not-it"),
        pytest.param("import numpy\n", [], id="another-import"),
        pytest.param("import faissx\n", [], id="longer-module-name"),
        pytest.param("from .faiss import x\n", [], id="relative-import"),
        pytest.param("# import faiss\n", [], id="comment"),
        pytest.param("import chromadb\ndef f(:\n", [], id="does-not-parse"),
    ],
)
def test_retrieval(source: str, expected: list[str]) -> None:
    assert find_symbols("rag.retrieval", "app/rag.py", source) == expected


def test_a_retrieval_function_spans_its_decorators_and_body() -> None:
    source = "x = 1\n@cache\ndef retrieve(q):\n    return embed(q)\n"

    assert find_spans("rag.retrieval", "app/rag.py", source) == [(2, 4)]


def test_a_vector_store_import_spans_the_statement() -> None:
    source = "x = 1\nfrom qdrant_client import (\n    QdrantClient,\n)\n"

    assert find_spans("rag.retrieval", "app/rag.py", source) == [(2, 4)]

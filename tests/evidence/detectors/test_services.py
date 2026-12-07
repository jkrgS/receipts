import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("import jwt\ntoken = jwt.encode(p, k)\n", ["<module>"], id="encode"),
        pytest.param("import jwt\ndef f(t):\n    return jwt.decode(t, k)\n", ["f"], id="decode"),
        pytest.param("from jose import jwt\nx = jwt.encode(p, k)\n", ["<module>"], id="jose"),
        pytest.param(
            "import jose\nx = jose.jwt.decode(t, k)\n", ["<module>"], id="dotted-from-jose"
        ),
        pytest.param(
            "import jwt\na = jwt.encode(p, k)\nb = jwt.decode(a, k)\n", ["<module>"] * 2, id="both"
        ),
        pytest.param("import jwt\nx = jwt.get_unverified_header(t)\n", [], id="another-function"),
        pytest.param("import jwt\nx = mjwt.encode(p, k)\n", [], id="longer-name"),
        pytest.param("x = jwt.encode(p, k)\n", [], id="no-import"),
        pytest.param("import json\nx = jwt.encode(p, k)\n", [], id="another-import"),
        pytest.param("import jwt\nx = jwt.encode\n", [], id="not-called"),
    ],
)
def test_jwt(source: str, expected: list[str]) -> None:
    assert find_symbols("jwt.encode_decode", "auth.py", source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("import redis\nr = redis.Redis()\n", ["<module>"], id="dotted-redis"),
        pytest.param("import redis\nr = redis.StrictRedis(host='h')\n", ["<module>"], id="strict"),
        pytest.param(
            "import redis\nr = redis.from_url('redis://h')\n", ["<module>"], id="from-url"
        ),
        pytest.param(
            "from redis import Redis\nr = Redis(host='h')\n", ["<module>"], id="imported-name"
        ),
        pytest.param(
            "import redis\nr = redis.Redis.from_url('u')\n", ["<module>"], id="class-from-url"
        ),
        pytest.param(
            "import redis.asyncio as redis\ndef f():\n    return redis.Redis()\n",
            ["f"],
            id="asyncio",
        ),
        pytest.param("import redis\nr = redis.ConnectionPool()\n", [], id="another-class"),
        pytest.param("import redis\nr = MyRedis()\n", [], id="longer-name"),
        pytest.param("import redis\nr.get('k')\n", [], id="a-method-call"),
        pytest.param("r = Redis()\n", [], id="no-import"),
        pytest.param("import redisx\nr = redisx.Redis()\n", [], id="another-package"),
    ],
)
def test_redis(source: str, expected: list[str]) -> None:
    assert find_symbols("redis.client", "cache.py", source) == expected


def test_a_client_call_spans_its_lines() -> None:
    source = "import redis\nr = redis.Redis(\n    host='h',\n)\n"

    assert find_spans("redis.client", "cache.py", source) == [(2, 4)]
